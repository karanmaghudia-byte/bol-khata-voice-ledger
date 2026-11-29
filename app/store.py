# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Karan Maghudia
"""SQLite storage for confirmed entries only. No audio and no transcripts are stored."""
import os
import sqlite3
import threading
import time

DB_PATH = os.environ.get("BOLKHATA_DB", "/data/bolkhata.db")
_lock = threading.Lock()


def _conn():
    d = os.path.dirname(DB_PATH)
    try:
        os.makedirs(d, exist_ok=True)
        c = sqlite3.connect(DB_PATH)
    except (OSError, sqlite3.Error):
        c = sqlite3.connect(":memory:")  # read-only filesystem: keep working for the session
        _MEM.append(c)
    c.execute("CREATE TABLE IF NOT EXISTS entries (id INTEGER PRIMARY KEY, name TEXT, kind TEXT, amount INTEGER, ts REAL)")
    return c


_MEM = []


def _key(name: str) -> str:
    from bolparse import norm
    return norm(name).replace(" जी", "").replace(" ji", "").strip()


def add(name, kind, amount):
    with _lock:
        c = _conn()
        c.execute("INSERT INTO entries(name, kind, amount, ts) VALUES (?,?,?,?)", (name, kind, int(amount), time.time()))
        c.commit()
        return balance(name, c)


def balance(name, c=None):
    c = c or _conn()
    k = _key(name)
    credit = pay = 0
    for n, kind, a in c.execute("SELECT name, kind, amount FROM entries"):
        if _key(n) == k:
            if kind == "credit":
                credit += a
            else:
                pay += a
    return {"credit": credit, "paid": pay, "balance": credit - pay}


def customers():
    with _lock:
        c = _conn()
        seen = {}
        for n, kind, a in c.execute("SELECT name, kind, amount FROM entries ORDER BY id"):
            k = _key(n)
            d = seen.setdefault(k, {"name": n, "balance": 0})
            d["balance"] += a if kind == "credit" else -a
        return list(seen.values())


def recent(limit=8):
    with _lock:
        c = _conn()
        rows = c.execute("SELECT name, kind, amount, ts FROM entries ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [{"name": n, "kind": k, "amount": a, "ts": t} for n, k, a, t in rows]
