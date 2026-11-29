"""Behaviour checks through the HTTP API with typed text (no audio, no speech model needed).
They cover correction, cancellation, missing fields, overpayment, duplicate yes and persistence across a restart."""
import os, sys, tempfile
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "app"))
DB = os.path.join(tempfile.mkdtemp(), "b.db")
os.environ["BOLKHATA_DB"] = DB
os.environ.setdefault("MODEL_DIR", os.path.join(HERE, "..", "models"))
import server, store

c = server.app.test_client()
P = lambda t: c.post("/api/parse", json={"text": t}).get_json()
R = lambda i, t: c.post(f"/api/draft/{i}/reply", json={"text": t})

def test_name_correction_then_save():
    d = P("शर्मा जी ने डेढ़ सौ रुपये का सामान लिया उधार")
    r = R(d["draft_id"], "नहीं गुप्ता जी").get_json()
    assert r["name"] == "गुप्ता जी" and r["amount"] == 150 and not r["saved"]
    s = R(d["draft_id"], "हाँ").get_json()
    assert s["saved"] and s["entry"]["name"] == "गुप्ता जी"

def test_overpayment_is_flagged_and_balance_spoken_as_advance():
    d = P("गुप्ता जी ने पांच सौ रुपये दिए")
    assert "ध्यान" in d["readback"]
    s = R(d["draft_id"], "हाँ").get_json()
    assert s["balance"]["balance"] < 0 and "एडवांस" in s["say"] and "-" not in s["say"]

def test_missing_fields_ask_again_and_save_nothing():
    n = len(c.get("/api/ledger").get_json()["recent"])
    assert P("शर्मा जी उधार")["missing"] == ["amount"]
    assert P("दो सौ रुपये उधार")["missing"] == ["name"]
    assert len(c.get("/api/ledger").get_json()["recent"]) == n

def test_cancel_and_duplicate_yes():
    d = P("वर्मा जी ने सौ रुपये उधार लिए")
    assert R(d["draft_id"], "शायद").get_json()["unclear"]
    assert R(d["draft_id"], "नहीं").get_json()["discarded"]
    assert R(d["draft_id"], "हाँ").status_code == 404
    e = P("वर्मा जी ने सौ रुपये उधार लिए")
    assert R(e["draft_id"], "हाँ").get_json()["saved"]
    assert R(e["draft_id"], "हाँ").status_code == 404
    assert c.get("/api/ledger").get_json()["customers"]

def test_unknown_customer_balance():
    assert "कोई हिसाब नहीं" in P("मोहन जी का कितना बाकी है")["say"]

def test_persists_in_database_file():
    """Entries are in the SQLite file, so a restarted server (new process, empty draft memory) sees them."""
    import sqlite3
    before = c.get("/api/ledger").get_json()["customers"]
    server.DRAFTS.clear()  # what a restart loses: pending drafts only
    n = sqlite3.connect(store.DB_PATH).execute("select count(*) from entries").fetchone()[0]
    assert n >= 3 and c.get("/api/ledger").get_json()["customers"] == before
