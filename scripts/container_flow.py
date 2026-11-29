# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Karan Maghudia
"""Runs the spoken flow against a running container over HTTP, using the synthetic test audio in tests/audio.
This shows the packaged app loads its speech models and the pipeline works. It does not measure accuracy on real voices."""
import json, os, sys, urllib.request

BASE = os.environ.get("BASE", "http://localhost:3000")
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "audio")

def call(path, data=None, ctype=None):
    req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": ctype} if ctype else {})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read(), r.headers.get("Content-Type", "")

def js(path, obj=None):
    body, _ = call(path, json.dumps(obj).encode() if obj is not None else None, "application/json" if obj is not None else None)
    return json.loads(body)

def say(name):
    wav = open(os.path.join(HERE, name + ".wav"), "rb").read()
    body, _ = call("/api/stt?lang=hi", wav, "audio/wav")
    text = json.loads(body)["text"]
    print("heard", name, "->", text, flush=True)
    return text

def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg, flush=True)
    if not cond:
        sys.exit(1)

page, ctype = call("/")
check(b"Bol Khata" in page and "text/html" in ctype, "main page loads and shows the app")
h = js("/api/health")
print("health:", h)
check(h.get("ok") and all(h["models"].values()), "speech models present in the container")
check(h.get("voice") is True, "offline Hindi read-back voice works in the container")
d = js("/api/parse", {"text": say("e1")})
check(d["intent"] == "credit" and d["amount"] == 150, "spoken credit entry understood (150)")
check(js("/api/ledger")["recent"] == [], "nothing saved before the spoken yes")
r = js(f"/api/draft/{d['draft_id']}/reply", {"text": say("n1")})
check(r["amount"] == 200 and not r["saved"], "spoken correction to 200")
r = js(f"/api/draft/{d['draft_id']}/reply", {"text": say("y1")})
check(r["saved"] and r["balance"]["balance"] == 200, "spoken yes saves, balance 200")
p = js("/api/parse", {"text": say("p1")})
check(p["intent"] == "payment" and p["amount"] == 100, "spoken payment understood (100)")
js(f"/api/draft/{p['draft_id']}/reply", {"text": say("y1")})
q = js("/api/parse", {"text": say("q1")})
check(q["intent"] == "query" and q["balance"]["balance"] == 100, "spoken balance question answers 100")
wav, ctype = call("/api/tts", json.dumps({"text": "शर्मा जी, 150 रुपये, उधार। सही है?"}).encode(), "application/json")
check(len(wav) > 1000 and wav[:4] == b"RIFF", "read-back audio returned")
print("container speech flow passed")
