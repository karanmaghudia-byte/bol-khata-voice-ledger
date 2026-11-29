# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Karan Maghudia
"""Rule-based parser for spoken udhaar entries (Hindi in Devanagari, Hinglish in Roman, English).

Turns a transcript into one of: credit (udhaar given), payment (money received),
query (balance question) or unknown, plus a customer name and an amount.
No network, no keys. Everything is a plain lookup so behaviour is predictable.
"""
import re
import unicodedata

HI_UNITS = """एक दो तीन चार पाँच/पांच छह/छः/छे/छ सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह/पन्द्रह सोलह सत्रह अठारह उन्नीस
बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस/अट्ठाइस उनतीस तीस इकतीस बत्तीस तैंतीस/तेंतीस चौंतीस/चौतीस पैंतीस/पैतीस
छत्तीस सैंतीस/सेंतीस अड़तीस उनतालीस/उनचालीस चालीस इकतालीस बयालीस तैंतालीस/तेंतालीस चौवालीस/चवालीस पैंतालीस/पैतालीस छियालीस सैंतालीस/सेंतालीस
अड़तालीस उनचास पचास इक्यावन बावन तिरपन/तिरेपन चौवन पचपन छप्पन सत्तावन अट्ठावन/अठावन उनसठ साठ इकसठ बासठ तिरसठ चौंसठ/चौसठ पैंसठ/पैसठ
छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उनासी/उन्यासी अस्सी इक्यासी बयासी
तिरासी/तिरेसी चौरासी पचासी छियासी सत्तासी अट्ठासी/अठासी नवासी नब्बे इक्यानवे बानवे तिरानवे चौरानवे पंचानवे छियानवे सत्तानवे अट्ठानवे/अठानवे
निन्यानवे/निन्यानबे""".split()

EN_UNITS = ("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
            "seventeen eighteen nineteen").split()
EN_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
ROMAN_UNITS = {"ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "chhe": 6, "che": 6, "chah": 6,
               "saat": 7, "aath": 8, "nau": 9, "das": 10, "gyarah": 11, "barah": 12, "terah": 13, "chaudah": 14,
               "pandrah": 15, "solah": 16, "satrah": 17, "atharah": 18, "unnis": 19, "bees": 20, "pachis": 25,
               "tees": 30, "chalis": 40, "pachas": 50, "saath": 60, "sattar": 70, "assi": 80, "nabbe": 90}

NUM = {}
for i, group in enumerate(HI_UNITS, start=1):
    for w in group.split("/"):
        NUM[w] = i
for i, w in enumerate(EN_UNITS, start=1):
    NUM[w] = i
NUM.update(EN_TENS)
NUM.update(ROMAN_UNITS)
HUNDRED = {"सौ", "सो", "sau", "so", "hundred"}
THOUSAND = {"हज़ार", "हजार", "hazar", "hazaar", "thousand"}
LAKH = {"लाख", "lakh", "lac"}
HALF_WORDS = {"डेढ़": 1.5, "डेढ": 1.5, "dedh": 1.5, "ढाई": 2.5, "adhai": 2.5, "dhai": 2.5, "सवा": 1.25, "sava": 1.25}
SADHE = {"साढ़े", "साढे", "sadhe"}

CREDIT = {"उधार", "उधारी", "उधर", "udhaar", "udhar", "udhari", "credit", "खाते", "khate", "khaate"}
CREDIT_SOFT = {"लिया", "लिए", "लिये", "ले", "liya", "liye", "le", "took", "taken"}
PAYMENT = {"जमा", "jama", "वापस", "wapas", "vapas", "चुकाए", "चुकाये", "चुका", "chukaye", "chuka", "paid", "pay",
           "लौटाए", "लौटाये", "लौटा", "returned", "return", "payment", "भुगतान"}
PAYMENT_SOFT = {"दिए", "दिये", "दिया", "दी", "diye", "diya", "diy", "gave", "given", "de", "दे"}
QUERY = {"बाकी", "बाक़ी", "baaki", "baki", "bakaya", "बकाया", "कितना", "कितने", "kitna", "kitne", "balance", "बैलेंस", "owe", "owes"}
YES = {"हाँ", "हां", "हा", "haan", "han", "ha", "yes", "सही", "sahi", "ठीक", "theek", "thik", "correct", "ok", "okay", "जी"}
NO = {"नहीं", "नही", "nahi", "nahin", "no", "गलत", "galat", "wrong"}
MARKERS = {"ने", "ne", "का", "ka", "की", "ki", "के", "ke", "को", "ko", "से", "se", "ka?"}
HONORIFICS = {"जी", "ji", "भाई", "bhai", "भैया", "bhaiya", "आंटी", "aunty", "अंकल", "uncle", "दीदी", "didi"}
FILLER = {"रुपये", "रुपए", "रुपया", "rupees", "rupaye", "rupiya", "rs", "₹", "का", "के", "की", "सामान", "saman", "samaan", "में", "mein",
          "aaj", "आज", "फिर", "से", "है", "hai", "हैं", "तो", "ek", "एक"}


def norm(text: str) -> str:
    t = unicodedata.normalize("NFC", text or "")
    t = t.replace("\u093c", "")  # nukta
    t = t.replace("\u0901", "\u0902")  # chandrabindu -> anusvara
    t = re.sub(r"[.,!?।]", " ", t)
    return re.sub(r"\s+", " ", t).strip().lower()


def _normkey(w: str) -> str:
    return norm(w)


_NUM_NORM = {_normkey(k): v for k, v in NUM.items()}
_HUND = {_normkey(w) for w in HUNDRED}
_THOU = {_normkey(w) for w in THOUSAND}
_LAKH = {_normkey(w) for w in LAKH}
_HALF = {_normkey(k): v for k, v in HALF_WORDS.items()}
_SADHE = {_normkey(w) for w in SADHE}


def _is_numtok(t: str) -> bool:
    return (t.isdigit() or t in _NUM_NORM or t in _HUND or t in _THOU or t in _LAKH or t in _HALF or t in _SADHE)


def parse_amount(tokens):
    """Return (amount, start_index, end_index) for the first run of number tokens, or (None, -1, -1)."""
    i = 0
    n = len(tokens)
    while i < n and not _is_numtok(tokens[i]):
        i += 1
    if i == n:
        return None, -1, -1
    start = i
    total, cur = 0.0, 0.0
    seen = False
    while i < n and (_is_numtok(tokens[i])):
        t = tokens[i]
        if t.isdigit():
            cur += int(t)
        elif t in _HALF:
            cur += _HALF[t]
        elif t in _SADHE:
            if i + 1 < n and (tokens[i + 1] in _NUM_NORM):
                cur += _NUM_NORM[tokens[i + 1]] + 0.5
                i += 1
            else:
                cur += 0.5
        elif t in _NUM_NORM:
            cur += _NUM_NORM[t]
        elif t in _HUND:
            cur = (cur or 1) * 100
        elif t in _THOU:
            total += (cur or 1) * 1000
            cur = 0
        elif t in _LAKH:
            total += (cur or 1) * 100000
            cur = 0
        seen = True
        i += 1
    if not seen:
        return None, -1, -1
    amount = int(round(total + cur))
    return (amount if amount > 0 else None), start, i


def _has(tokens, vocab):
    v = {_normkey(w) for w in vocab}
    return any(t in v for t in tokens)


def extract_name(tokens, amount_span):
    stop = {_normkey(w) for w in FILLER | MARKERS | HONORIFICS | CREDIT | CREDIT_SOFT | PAYMENT | PAYMENT_SOFT | QUERY | YES | NO}
    marks = {_normkey(w) for w in MARKERS}
    head = []
    for idx, t in enumerate(tokens):
        if t in marks:
            break
        if amount_span[0] <= idx < amount_span[1]:
            break
        if t in stop and t not in {_normkey("ji"), _normkey("जी")}:
            continue
        if _is_numtok(t):
            break
        head.append(t)
    head = head[:3]
    if head and head[0] in {_normkey(w) for w in HONORIFICS}:
        head = head[1:]
    return " ".join(head).strip()


def display_name(name: str) -> str:
    return " ".join(w.capitalize() if w.isascii() else w for w in name.split())


def parse(text: str) -> dict:
    t = norm(text)
    tokens = t.split()
    out = {"text": text, "intent": "unknown", "name": "", "amount": None, "missing": []}
    if not tokens:
        out["missing"] = ["speech"]
        return out
    amount, s, e = parse_amount(tokens)
    out["amount"] = amount
    span = (s, e) if amount is not None else (len(tokens), len(tokens))
    name = extract_name(tokens, span)
    out["name"] = display_name(name)
    q = _has(tokens, QUERY)
    credit = _has(tokens, CREDIT)
    pay_hard = _has(tokens, {"जमा", "jama", "वापस", "wapas", "vapas", "चुकाए", "चुकाये", "चुका", "chukaye", "chuka", "paid", "लौटाए", "लौटाये", "लौटा", "returned", "भुगतान", "payment"})
    pay_soft = _has(tokens, PAYMENT_SOFT)
    credit_soft = _has(tokens, CREDIT_SOFT)
    if q and amount is None:
        out["intent"] = "query"
    elif pay_hard:
        out["intent"] = "payment"
    elif credit:
        out["intent"] = "credit"
    elif pay_soft and not credit_soft:
        out["intent"] = "payment"
    elif credit_soft:
        out["intent"] = "credit"
    if out["intent"] in ("credit", "payment"):
        if not out["name"]:
            out["missing"].append("name")
        if not amount:
            out["missing"].append("amount")
    elif out["intent"] == "query":
        if not out["name"]:
            out["missing"].append("name")
    else:
        out["missing"].append("intent")
    return out


def yes_no(text: str) -> dict:
    """Classify a confirmation reply: yes, no (with optional spoken correction) or unclear."""
    tokens = norm(text).split()
    if not tokens:
        return {"answer": "unclear"}
    no = _has(tokens, NO)
    yes = _has(tokens, YES) and not no
    if no:
        amount, s, e = parse_amount(tokens)
        rest = [t for i, t in enumerate(tokens) if t not in {_normkey(w) for w in NO}]
        name = ""
        if amount is None:
            name = extract_name(rest, (len(rest), len(rest)))
        return {"answer": "no", "amount": amount, "name": display_name(name) if name else ""}
    if yes:
        return {"answer": "yes"}
    return {"answer": "unclear"}
