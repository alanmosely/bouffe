"""Per-application pairing state and request permissions."""

from collections import defaultdict
import os
import re
import secrets
from threading import Lock
import time
from urllib.parse import urlparse
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from .storage import Store, sha


def require(ok, msg="Access denied"):
    if not ok:
        raise HTTPException(403, msg)


def local(r):
    return (
        r.client.host in ("127.0.0.1", "::1", "testclient")
        and r.url.hostname in ("127.0.0.1", "localhost", "testserver", "::1")
        and not r.headers.get("x-forwarded-for")
    )


def key_for(scope):
    return os.getenv("BOUFFE_" + scope.upper() + "_TOKEN", "")


def next_scope(header):
    for scope in ["read", "import", "plan", "plan_write"]:
        t = key_for(scope)
        if t and secrets.compare_digest(header.encode(), ("Bearer " + t).encode()):
            return scope
    return ""


def register(app: FastAPI, store: Store):
    db = store.db

    attempts = defaultdict(list)
    pair = {}
    pair_lock = Lock()

    def create_pair():
        with pair_lock:
            pair.update(
                code=str(secrets.randbelow(90000000) + 10000000),
                expires=time.time() + 600,
            )
            return {"code": pair["code"]}

    @app.middleware("http")
    async def access(r: Request, next):
        p = r.url.path
        if int(r.headers.get("content-length", "0")) > 14000000:
            return JSONResponse({"detail": "File too large"}, 413)
        if p.startswith("/api/"):
            if r.method != "GET" and (
                r.headers.get("sec-fetch-site") == "cross-site"
                or (
                    r.headers.get("origin")
                    and urlparse(r.headers["origin"]).netloc != r.headers["host"]
                )
            ):
                return JSONResponse({"detail": "Invalid origin"}, 403)
            token = r.headers.get("authorization", "")
            scope = (
                "editor" if local(r) and os.getenv("BOUFFE_DESKTOP", "1") == "1" else ""
            )
            if not scope and r.cookies.get("bouffe"):
                with db() as c:
                    if c.execute(
                        "SELECT 1 FROM sessions WHERE key=? AND expires>?",
                        (sha(r.cookies["bouffe"].encode()), time.time()),
                    ).fetchone():
                        scope = "editor"
            if token:
                scope = next_scope(token)
            r.state.scope = scope
            can_import = (
                p == "/api/v1/imports"
                or re.fullmatch("/api/v1/imports/[a-f0-9]+/assets", p)
            ) and r.method == "POST"
            can_read = r.method == "GET" and (
                p == "/api/v1/recipes" or p.startswith("/api/v1/recipes/")
            )
            can_plan = (r.method, p) in {
                ("GET", "/api/v1/plan"),
                ("POST", "/api/v1/plan/preview"),
            }
            public = p in (
                "/api/pair",
                "/api/v1/prompt",
                "/api/v1/schema",
                "/api/health",
            )
            if not (
                public
                or scope == "editor"
                or scope == "read"
                and can_read
                or scope == "import"
                and can_import
                or scope in ("plan", "plan_write")
                and can_plan
                or scope == "plan_write"
                and (r.method, p) == ("POST", "/api/v1/plan/apply")
            ):
                return JSONResponse({"detail": "Pair this device first"}, 401)
        res = await next(r)
        res.headers.update(
            {
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Content-Security-Policy": "default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'",
                "Cache-Control": (
                    "private, no-store" if p.startswith("/api/") else "no-cache"
                ),
            }
        )
        return res

    @app.get("/api/code")
    def code():
        return create_pair()

    @app.post("/api/pair")
    def login(r: Request, body: dict):
        now = time.time()
        a = attempts[r.client.host] = [
            x for x in attempts[r.client.host] if now - x < 300
        ]
        require(len(a) < 10, "Please try again in five minutes")
        a.append(now)
        supplied = str(body.get("code", "")).encode()
        pw = os.getenv("BOUFFE_PASSWORD", "")
        with pair_lock:
            if pair.get("expires", 0) > now and secrets.compare_digest(
                supplied, pair["code"].encode()
            ):
                pair.clear()
            else:
                require(
                    pw and secrets.compare_digest(supplied, pw.encode()),
                    "Incorrect or expired code",
                )
        a.clear()
        t = secrets.token_urlsafe(32)
        with db() as c:
            c.execute(
                "INSERT INTO sessions VALUES (?,?)", (sha(t.encode()), now + 2592000)
            )
        res = JSONResponse({"ok": True})
        res.set_cookie(
            "bouffe",
            t,
            max_age=2592000,
            httponly=True,
            samesite="strict",
            secure=r.url.scheme == "https"
            or r.headers.get("x-forwarded-proto") == "https",
        )
        return res

    @app.post("/api/logout")
    def logout(r: Request):
        with db() as c:
            c.execute(
                "DELETE FROM sessions WHERE key=?",
                (sha(r.cookies.get("bouffe", "").encode()),),
            )
        res = JSONResponse({"ok": True})
        res.delete_cookie("bouffe")
        return res
