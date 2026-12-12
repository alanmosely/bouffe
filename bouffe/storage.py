"""SQLite transaction boundaries and content-addressed assets."""

import datetime
import hashlib
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from fastapi import HTTPException


class Store:
    def __init__(self, directory: Path):
        self.data = directory
        self.assets = directory / "assets"
        self.assets.mkdir(exist_ok=True, parents=True)
        with self.db() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY, doc TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS history(id TEXT, rev INTEGER, doc TEXT, PRIMARY KEY(id,rev));
            CREATE TABLE IF NOT EXISTS jobs(key TEXT PRIMARY KEY, digest TEXT, id TEXT);
            CREATE TABLE IF NOT EXISTS sessions(key TEXT PRIMARY KEY, expires INTEGER);
            CREATE TABLE IF NOT EXISTS shopping(singleton INTEGER PRIMARY KEY CHECK(singleton=1), doc TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS planner(singleton INTEGER PRIMARY KEY CHECK(singleton=1), doc TEXT NOT NULL);
            """)

    @contextmanager
    def db(self):
        con = sqlite3.connect(self.data / "library.sqlite", timeout=10)
        try:
            with con:
                yield con
        finally:
            con.close()

    def get_asset(self, blob, ext):
        name = sha(blob) + ext
        path = self.assets / name
        if not path.exists():
            path.write_bytes(blob)
        return name


def sha(b):
    return hashlib.sha256(b).hexdigest()


def enc(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":"))


def load(c, key):
    row = c.execute("SELECT doc FROM records WHERE id=?", (key,)).fetchone()
    if not row:
        raise HTTPException(404, "Entry not found")
    return json.loads(row[0])


def save(c, d):
    d["updated"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    d["rev"] = d.get("rev", 0) + 1
    c.execute(
        "INSERT INTO records VALUES (?,?) ON CONFLICT(id) DO UPDATE SET doc=excluded.doc",
        (d["id"], enc(d)),
    )
    return d


def all_docs(c):
    return [
        json.loads(x[0])
        for x in c.execute("SELECT doc FROM records ORDER BY rowid DESC")
    ]
