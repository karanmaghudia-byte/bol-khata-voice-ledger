# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Karan Maghudia
"""Bol Khata server: speech-to-text (offline Vosk), draft/confirm flow and the udhaar ledger."""
import io
import json
import os
import secrets
import threading
import wave

from flask import Flask, jsonify, request, send_from_directory

import bolparse
import store

app = Flask(__name__, static_folder="static", static_url_path="")
MODEL_DIR = os.environ.get("MODEL_DIR", "/models")
MODEL_NAMES = {"hi": "vosk-model-small-hi-0.22", "en": "vosk-model-small-en-in-0.4"}
_models = {}
_model_lock = threading.Lock()
DRAFTS = {}  # in memory only; an unconfirmed draft is never written to disk


def get_model(lang):
    path = os.path.join(MODEL_DIR, MODEL_NAMES.get(lang, MODEL_NAMES["hi"]))
    if not os.path.isdir(path):
        return None
    with _model_lock:
        if lang not in _models:
            from vosk import Model, SetLogLevel
            SetLogLevel(-1)
            _models[lang] = Model(path)
        return _models[lang]


def transcribe(wav_bytes, lang):
    model = get_model(lang)
    if model is None:
        return None, "speech model not installed"
    from vosk import KaldiRecognizer
    try:
        w = wave.open(io.BytesIO(wav_bytes))
    except wave.Error:
        return None, "audio must be 16 kHz mono WAV"
    if w.getnchannels() != 1 or w.getsampwidth() != 2:
        return None, "audio must be 16 kHz mono 16-bit WAV"
    rec = KaldiRecognizer(model, w.getframerate())
    while True:
        data = w.readframes(4000)
        if not data:
            break
        rec.AcceptWaveform(data)
    return json.loads(rec.FinalResult()).get("text", ""), None


def tts_wav(text):
    """Offline Hindi read-back: the Indic Tiny TTS female voice, or eSpeak NG if that model is not installed. Returns WAV bytes, or None."""
    import espeak_tts
    import neural_tts
    with _model_lock:
        return neural_tts.synth_wav(text) or espeak_tts.synth_wav(text)


def readback(d):
    name = d["name"] or "?"
    amt = d["amount"]
    if d["intent"] == "credit":
        return f"{name}, {amt} रुपये, उधार। सही है?"
    owed = store.balance(d["name"])["balance"] if d["name"] else 0
    if amt > owed:  # payment is more than what is owed: say so before the owner confirms
        return f"{name}, {amt} रुपये, जमा। ध्यान दीजिए, बाकी सिर्फ {max(owed, 0)} रुपये है। सही है?"
    return f"{name}, {amt} रुपये, जमा। सही है?"


def balance_say(name, b):
    if b["balance"] < 0:
        return f"{name} का {-b['balance']} रुपये एडवांस जमा है।"
    return f"{name} का बाकी {b['balance']} रुपये है।"


def public(draft_id, d):
    return {"draft_id": draft_id, "intent": d["intent"], "name": d["name"], "amount": d["amount"],
            "missing": d["missing"], "readback": readback(d) if not d["missing"] else None}


def ask_for(missing):
    if "name" in missing and "amount" in missing:
        return "किसका और कितना? नाम और रकम फिर से बोलिए।"
    if "name" in missing:
        return "किसके नाम? नाम बोलिए।"
    if "amount" in missing:
        return "कितने रुपये? रकम बोलिए।"
    if "intent" in missing:
        return "उधार या जमा? फिर से बोलिए।"
    return "फिर से बोलिए।"


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/health")
def health():
    return jsonify({"ok": True, "models": {k: os.path.isdir(os.path.join(MODEL_DIR, v)) for k, v in MODEL_NAMES.items()}, "voice": tts_wav("हाँ") is not None})


@app.post("/api/stt")
def stt():
    lang = request.args.get("lang", "hi")
    text, err = transcribe(request.get_data(), lang)
    if err:
        return jsonify({"error": err, "text": ""}), 503 if "model" in err else 400
    return jsonify({"text": text})


@app.post("/api/tts")
def tts():
    text = (request.get_json(silent=True) or {}).get("text", "")[:300]
    if not text.strip():
        return jsonify({"error": "no text"}), 400
    wav = tts_wav(text)
    if wav is None:
        return jsonify({"error": "speech voice not installed"}), 503
    return app.response_class(wav, mimetype="audio/wav")


@app.post("/api/parse")
def parse_text():
    """Turn a transcript into a draft (credit/payment) or answer a balance question. Nothing is saved here."""
    text = (request.get_json(silent=True) or {}).get("text", "")
    p = bolparse.parse(text)
    if p["intent"] == "query":
        if p["missing"]:
            return jsonify({"intent": "query", "ask": ask_for(p["missing"]), "missing": p["missing"]})
        b = store.balance(p["name"])
        known = b["credit"] or b["paid"]
        say = (balance_say(p["name"], b) if known else f"{p['name']} का कोई हिसाब नहीं मिला।")
        return jsonify({"intent": "query", "name": p["name"], "balance": b, "say": say})
    if p["missing"]:
        return jsonify({"intent": p["intent"], "missing": p["missing"], "ask": ask_for(p["missing"]), "name": p["name"], "amount": p["amount"]})
    draft_id = secrets.token_urlsafe(8)
    DRAFTS[draft_id] = p
    return jsonify(public(draft_id, p))


@app.post("/api/draft/<draft_id>/reply")
def reply(draft_id):
    """Spoken answer to the read-back: yes saves, 'no' (with optional new amount/name) changes the draft."""
    d = DRAFTS.get(draft_id)
    if d is None:
        return jsonify({"error": "no such draft (already saved or discarded)"}), 404
    text = (request.get_json(silent=True) or {}).get("text", "")
    yn = bolparse.yes_no(text)
    if yn["answer"] == "yes":
        DRAFTS.pop(draft_id, None)  # single use: a second yes cannot save again
        bal = store.add(d["name"], d["intent"], d["amount"])
        say = "सेव हो गया। " + balance_say(d["name"], bal)
        return jsonify({"saved": True, "entry": {"name": d["name"], "kind": d["intent"], "amount": d["amount"]}, "balance": bal, "say": say})
    if yn["answer"] == "no":
        changed = False
        if yn.get("amount"):
            d["amount"] = yn["amount"]; changed = True
        if yn.get("name"):
            d["name"] = yn["name"]; changed = True
        if not changed:
            DRAFTS.pop(draft_id, None)
            return jsonify({"saved": False, "discarded": True, "say": "ठीक है, रद्द। पूरा फिर से बोलिए।"})
        return jsonify({"saved": False, **public(draft_id, d)})
    return jsonify({"saved": False, "unclear": True, "say": "हाँ या नहीं बोलिए।", "readback": readback(d), "draft_id": draft_id})


@app.post("/api/draft/<draft_id>/discard")
def discard(draft_id):
    DRAFTS.pop(draft_id, None)
    return jsonify({"discarded": True})


@app.get("/api/ledger")
def ledger():
    return jsonify({"customers": store.customers(), "recent": store.recent()})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
