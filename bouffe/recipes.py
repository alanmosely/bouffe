"""Cookbook queries, review, attachments and recipe revisions."""

import datetime
import io
import json
import os
import re
from fastapi import FastAPI, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, Response
from PIL import Image, ImageOps
from search import aliases, matches, total_minutes
from .access import local, require
from .contract import check, entry, prompt, schema
from .storage import Store, all_docs, enc, load, save, sha


def public_base(r):
    return (os.getenv("BOUFFE_PHONE_URL") if not local(r) else "") or str(r.base_url)


def register(app: FastAPI, store: Store):
    db, assets, get_asset = store.db, store.assets, store.get_asset

    @app.get("/api/v1/schema")
    def contract():
        return schema

    @app.get("/api/v1/prompt")
    def instruction(url: str = ""):
        return Response(
            prompt.replace("{{SCHEMA}}", enc(schema)).replace("{{URL}}", url[:4000]),
            media_type="text/plain",
        )

    @app.get("/api/library")
    def library(r: Request):
        with db() as c:
            docs = all_docs(c)
            return {
                "records": docs,
                "search": {
                    d["id"]: {"aliases": aliases(d), "minutes": total_minutes(d)}
                    for d in docs
                },
                "desktop": local(r),
                "phone": os.getenv("BOUFFE_PHONE_URL", ""),
            }

    @app.get("/api/v1/recipes")
    def read(
        r: Request,
        q: str = "",
        tag: list[str] = Query(default=[]),
        ingredient: list[str] = Query(default=[]),
        max_minutes: int | None = Query(default=None, ge=0),
        favourite: bool = False,
    ):
        with db() as c:
            return [
                dict(x, url=public_base(r).rstrip("/") + "/recipe/" + x["id"])
                for x in all_docs(c)
                if x["status"] == "saved"
                and matches(x, q.split(), tag, ingredient, max_minutes, favourite)
            ]

    @app.get("/api/v1/recipes/{key}")
    def show(key: str):
        with db() as c:
            d = load(c, key)
            require(d["status"] == "saved")
            return d

    @app.post("/api/v1/imports")
    def submit(r: Request, body: dict):
        token = r.headers.get("Idempotency-Key", "")
        if not token or len(token) > 200:
            raise HTTPException(422, "Supply an Idempotency-Key")
        digest = sha(json.dumps(body, sort_keys=True).encode())
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            old = c.execute(
                "SELECT digest,id FROM jobs WHERE key=?", (token,)
            ).fetchone()
            if old:
                if digest != old[0]:
                    raise HTTPException(409, "Key already used for a different import")
                key = old[1]
            else:
                d = entry(body, agent=r.state.scope == "import")
                d["submitted"] = d["candidate"]["source"]["original_url"]
                key = save(c, d)["id"]
                c.execute("INSERT INTO jobs VALUES (?,?,?)", (token, digest, key))
        return {"id": key, "review": public_base(r).rstrip("/") + "/review/" + key}

    @app.post("/api/v1/imports/{key}/assets")
    async def attach(key: str, r: Request, file: UploadFile):
        b = await file.read(12000001)
        if len(b) > 12000000:
            raise HTTPException(413, "Choose a file below 12 MB")
        if file.content_type in ("text/plain", "text/html"):
            field, ext = "capture", ".txt"
        else:
            field, ext = "photo", ".webp"
            try:
                im = Image.open(io.BytesIO(b))
                if im.width * im.height > 36000000:
                    raise ValueError()
                im.thumbnail((1500, 1500))
                buf = io.BytesIO()
                ImageOps.exif_transpose(im).convert("RGB").save(buf, "WEBP", quality=85)
                b = buf.getvalue()
            except Exception:
                raise HTTPException(422, "Choose a photo or a text or HTML capture")
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            d = load(c, key)
            editor = r.state.scope == "editor"
            require(
                editor
                or (d["status"] == "draft" and d.get("agent") and not d.get(field))
            )
            if d["status"] == "saved":
                require("if-match" in r.headers)
                if r.headers.get("if-match") != str(d["rev"]):
                    raise HTTPException(
                        409, "Review the latest revision before attaching a file"
                    )
                c.execute(
                    "INSERT INTO history VALUES (?,?,?)", (d["id"], d["rev"], enc(d))
                )
            if field == "photo":
                d.pop("photo_source", None)
            d[field + "_saved_at"] = datetime.datetime.now(
                datetime.timezone.utc
            ).isoformat()
            d[field] = get_asset(b, ext)
            return save(c, d)

    @app.get("/api/assets/{name}")
    def asset(name: str):
        require(re.fullmatch(r"[0-9a-f]{64}\.(webp|txt)", name))
        if not (assets / name).is_file():
            raise HTTPException(404, "This saved file is missing")
        return FileResponse(
            assets / name,
            media_type="text/plain" if name.endswith(".txt") else "image/webp",
        )

    @app.get("/api/history/{key}")
    def history(key: str):
        with db() as c:
            return [
                json.loads(x[0])
                for x in c.execute(
                    "SELECT doc FROM history WHERE id=? ORDER BY rev DESC", (key,)
                )
            ]

    @app.post("/api/history/{key}/restore/{revision}")
    def restore_revision(key: str, revision: int, body: dict):
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            current = load(c, key)
            require(current["status"] == "saved")
            if current["rev"] != body.get("rev"):
                raise HTTPException(
                    409, "This entry changed. Review its latest version first."
                )
            row = c.execute(
                "SELECT doc FROM history WHERE id=? AND rev=?", (key, revision)
            ).fetchone()
            if not row:
                raise HTTPException(404, "Earlier version not found")
            earlier = json.loads(row[0])
            require(earlier["status"] == "saved")
            check(earlier["candidate"])
            c.execute(
                "INSERT INTO history VALUES (?,?,?)",
                (key, current["rev"], enc(current)),
            )
            for field in [
                "candidate",
                "photo",
                "capture",
                "photo_source",
                "photo_saved_at",
                "capture_saved_at",
                "submitted",
            ]:
                if field in earlier:
                    current[field] = earlier[field]
                else:
                    current.pop(field, None)
            return save(c, current)

    @app.delete("/api/drafts/{key}")
    def discard(key: str):
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            require(load(c, key)["status"] == "draft")
            c.execute("DELETE FROM history WHERE id=?", (key,))
            c.execute("DELETE FROM records WHERE id=?", (key,))
            c.execute("DELETE FROM jobs WHERE id=?", (key,))
        return {"ok": True}

    @app.put("/api/records/{key}")
    def change(key: str, body: dict):
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            d = load(c, key)
            if body.get("rev") != d["rev"]:
                raise HTTPException(409, "This entry changed. Reload and try again.")
            target = body.get("replace")
            if target:
                require(d["status"] == "draft")
                prev = load(c, target)
                require(prev["status"] == "saved")
                if body.get("replace_rev") != prev["rev"]:
                    raise HTTPException(409, "Review the latest revision first")
                require(
                    body.get("accept") and "candidate" in body,
                    "Replacement requires an accepted candidate",
                )
                c.execute("DELETE FROM history WHERE id=?", (key,))
                c.execute("DELETE FROM records WHERE id=?", (key,))
                c.execute("UPDATE jobs SET id=? WHERE id=?", (target, key))
                d = {
                    **prev,
                    **{
                        f: d[f]
                        for f in [
                            "capture",
                            "photo",
                            "capture_saved_at",
                            "photo_saved_at",
                        ]
                        if f in d
                    },
                }
                if d.get("photo") != prev.get("photo"):
                    d.pop("photo_source", None)
                before = prev
            else:
                before = d.copy()
            if "candidate" in body:
                d["candidate"] = check(body["candidate"])
            if body.get("accept") or d["status"] == "saved":
                if d["candidate"]["extraction_status"] != "complete":
                    raise HTTPException(422, "Resolve missing content before saving.")
                d["status"] = "saved"
            if (
                target
                or ("candidate" in body and before["candidate"] != d["candidate"])
                or (before["status"] == "draft" and body.get("accept"))
            ):
                c.execute(
                    "INSERT INTO history VALUES (?,?,?)",
                    (before["id"], before["rev"], enc(before)),
                )
            if "favourite" in body:
                d["favourite"] = bool(body["favourite"])
            if "notes" in body:
                if not isinstance(body["notes"], str) or len(body["notes"]) > 32000:
                    raise HTTPException(
                        422, "Kitchen notes must be text of up to 32,000 characters"
                    )
                d["notes"] = body["notes"]
            if "tags" in body:
                if not isinstance(body["tags"], list):
                    raise HTTPException(422, "Tags must be a list")
                d["tags"] = [str(t)[:90] for t in body["tags"][:100] if str(t).strip()]
            return save(c, d)
