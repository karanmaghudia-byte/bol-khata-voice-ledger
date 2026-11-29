"""End-to-end through the HTTP API using real audio files (16 kHz WAV), no typed text.
The audio is synthetic text-to-speech (tests/make_audio.py), so it shows the pipeline works, not accuracy on real voices."""
import os, sys, tempfile
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "app"))
os.environ["BOLKHATA_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
os.environ.setdefault("MODEL_DIR", os.path.join(HERE, "..", "models"))
import pytest
import server

client = server.app.test_client()
A = lambda n: open(os.path.join(HERE, "audio", n + ".wav"), "rb").read()
have_model = server.get_model("hi") is not None
pytestmark = pytest.mark.skipif(not have_model, reason="speech model not installed")

def say(name):
    r = client.post("/api/stt?lang=hi", data=A(name), content_type="audio/wav")
    assert r.status_code == 200, r.data
    return r.get_json()["text"]

def test_full_voice_flow():
    d = client.post("/api/parse", json={"text": say("e1")}).get_json()
    assert d["intent"] == "credit" and d["amount"] == 150 and d["name"].startswith("शर्मा")
    assert "150" in d["readback"]
    # nothing saved before the spoken yes
    assert client.get("/api/ledger").get_json()["recent"] == []
    # wrong amount corrected by voice: "नहीं दो सौ"
    r = client.post(f"/api/draft/{d['draft_id']}/reply", json={"text": say("n1")}).get_json()
    assert r["amount"] == 200 and not r["saved"]
    assert client.get("/api/ledger").get_json()["recent"] == []
    # spoken yes saves exactly once
    r = client.post(f"/api/draft/{d['draft_id']}/reply", json={"text": say("y1")}).get_json()
    assert r["saved"] and r["balance"]["balance"] == 200
    assert client.post(f"/api/draft/{d['draft_id']}/reply", json={"text": say("y1")}).status_code == 404
    assert len(client.get("/api/ledger").get_json()["recent"]) == 1
    # payment, then spoken balance question
    p = client.post("/api/parse", json={"text": say("p1")}).get_json()
    assert p["intent"] == "payment" and p["amount"] == 100
    client.post(f"/api/draft/{p['draft_id']}/reply", json={"text": say("y1")})
    q = client.post("/api/parse", json={"text": say("q1")}).get_json()
    assert q["intent"] == "query" and q["balance"]["balance"] == 100
    assert "100" in q["say"]

def test_bad_audio():
    r = client.post("/api/stt?lang=hi", data=b"not audio")
    assert r.status_code == 400


def test_tts_voice_roundtrip():
    """The read-back is spoken by the offline Hindi voice; feed that audio back into the recogniser to check it is intelligible."""
    import subprocess, tempfile
    if server.tts_wav("हाँ") is None:
        pytest.skip("voice not installed")
    r = client.post("/api/tts", json={"text": "शर्मा जी, 150 रुपये, उधार। सही है?"})
    assert r.status_code == 200 and r.data[:4] == b"RIFF"
    src = tempfile.mktemp(suffix=".wav"); dst = tempfile.mktemp(suffix=".wav")
    open(src, "wb").write(r.data)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-ar", "16000", "-ac", "1", dst], check=True)
    text, err = server.transcribe(open(dst, "rb").read(), "hi")
    assert err is None and "शर्मा" in text and "उधार" in text and "सौ" in text, text
