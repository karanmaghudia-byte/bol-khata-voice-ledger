import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
from bolparse import parse, yes_no

CASES = [
    ("शर्मा जी ने डेढ़ सौ रुपये का सामान लिया उधार", "credit", "शर्मा जी"[:5], 150),
    ("रमेश ने दो सौ रुपये उधार लिए", "credit", "रमेश", 200),
    ("गीता ने पाँच सौ पचास रुपये का सामान उधार लिया", "credit", "गीता", 550),
    ("शर्मा जी ने सौ रुपये दिए", "payment", "शर्मा", 100),
    ("Sharma ji ne dedh sau ka saman liya udhaar", "credit", "Sharma", 150),
    ("ramesh ne 250 jama kiye", "payment", "Ramesh", 250),
    ("सुरेश ने ढाई हज़ार रुपये उधार लिए", "credit", "सुरेश", 2500),
    ("रवि को सवा सौ का उधार दिया", "credit", "रवि", 125),
    ("पूजा ने साढ़े तीन सौ जमा किए", "payment", "पूजा", 350),
    ("शर्मा जी का कितना बाकी है", "query", "शर्मा", None),
    ("Ramesh ka kitna baaki hai", "query", "Ramesh", None),
]

def test_cases():
    for text, intent, name, amount in CASES:
        p = parse(text)
        assert p["intent"] == intent, (text, p)
        assert p["name"].startswith(name), (text, p)
        assert p["amount"] == amount, (text, p)
        assert not p["missing"], (text, p)

def test_missing_fields():
    assert "amount" in parse("शर्मा जी ने उधार लिया")["missing"]
    assert "name" in parse("दो सौ रुपये उधार")["missing"]
    assert "intent" in parse("शर्मा जी दो सौ")["missing"]
    assert "speech" in parse("")["missing"]

def test_yes_no():
    assert yes_no("हाँ")["answer"] == "yes"
    assert yes_no("सही है")["answer"] == "yes"
    assert yes_no("नहीं")["answer"] == "no"
    r = yes_no("नहीं दो सौ")
    assert r["answer"] == "no" and r["amount"] == 200
    assert yes_no("कुछ और")["answer"] == "unclear"
