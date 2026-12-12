"""Portable cookbook ZIP, per-entry Markdown, Schema.org and restore."""

import io
import json
import re
import zipfile
from fastapi.responses import Response
from search import total_minutes
from .contract import check
from .planning import Planner, planner, store_planner
from .shopping import ShoppingList, shopping, store_shopping
from .storage import Store, all_docs, enc, load, sha


def markdown(d):
    a = d["candidate"]
    s = a["source"]
    rec = a["recipe"] or {}
    title = rec.get("title") or s.get("title") or "Untitled"
    lines = [
        "# " + title,
        "",
        " · ".join(
            filter(
                None,
                [
                    s.get("author"),
                    s.get("publisher"),
                    s.get("original_url"),
                    s.get("archive_url"),
                    s.get("archive_date"),
                ],
            )
        ),
        a.get("reference_or_note") or "",
        " · ".join(filter(None, [rec.get("yield"), rec.get("total_time")])),
    ]
    for k in ["ingredients", "steps"]:
        for group in rec.get(k, []):
            lines += ["", "## " + (group["heading"] or k.title()), ""]
            lines += [
                ("- " if k == "ingredients" else f"{i}. ") + v
                for i, v in enumerate(group["items"], 1)
            ]
    if rec.get("extra_time"):
        lines += ["", "## Allow extra time", rec["extra_time"]]
    if rec.get("source_notes"):
        lines += ["", "## Source notes", rec["source_notes"]]
    if a.get("issues"):
        lines += ["", "## Import notes", *a["issues"]]
    return "\n".join(lines + ["", "## Notes", d["notes"]])


class Archive:
    def __init__(self, store: Store):
        self.store = store

    def export(self, key: str | None = None):
        buf = io.BytesIO()
        with self.store.db() as c, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            c.execute("BEGIN")
            docs = [load(c, key)] if key else all_docs(c)
            hist = [
                json.loads(x[0])
                for x in c.execute(
                    "SELECT doc FROM history WHERE ? IS NULL OR id=?", (key, key)
                )
            ]
            manifest = {}

            def put(n, b):
                z.writestr(n, b)
                manifest[n] = sha(b)

            library = dict(version=1, records=docs, history=hist)
            if not key:
                library["shopping"] = shopping(c)
                library["planner"] = planner(c)
            put("library.json", enc(library).encode())
            for d in docs:
                put("entries/" + d["id"] + ".md", markdown(d).encode())
                a = d["candidate"]
                r = a["recipe"]
                if d["status"] == "saved" and r:
                    s = a["source"]
                    recipe = {
                        "@context": "https://schema.org",
                        "@type": "Recipe",
                        "name": r["title"],
                        "recipeIngredient": [
                            line for g in r["ingredients"] for line in g["items"]
                        ],
                        "recipeInstructions": [
                            {
                                "@type": "HowToSection",
                                "name": g["heading"] or "Method",
                                "itemListElement": [
                                    {"@type": "HowToStep", "text": line}
                                    for line in g["items"]
                                ],
                            }
                            for g in r["steps"]
                        ],
                    }
                    if s.get("original_url"):
                        recipe["url"] = s["original_url"]
                    if s.get("author"):
                        recipe["author"] = s["author"]
                    if s.get("publisher"):
                        recipe["publisher"] = {
                            "@type": "Organization",
                            "name": s["publisher"],
                        }
                    if r.get("yield"):
                        recipe["recipeYield"] = r["yield"]
                    if total_minutes(d) is not None:
                        recipe["totalTime"] = f"PT{total_minutes(d)}M"
                    put("schema-org/" + d["id"] + ".json", enc(recipe).encode())
            for n in {
                d[k] for d in docs + hist for k in ("capture", "photo") if d.get(k)
            }:
                put("assets/" + n, (self.store.assets / n).read_bytes())
            z.writestr("checksums.json", enc(manifest))
        return Response(
            buf.getvalue(),
            media_type="application/zip",
            headers={
                "Content-Disposition": 'attachment; filename="bouffe'
                + ("-" + key if key else "")
                + '.zip"'
            },
        )

    def restore(self, path):
        with zipfile.ZipFile(path) as z, self.store.db() as c:
            c.execute("BEGIN IMMEDIATE")
            if (
                c.execute("SELECT count(*) FROM records").fetchone()[0]
                or c.execute("SELECT 1 FROM history LIMIT 1").fetchone()
                or c.execute("SELECT 1 FROM shopping LIMIT 1").fetchone()
                or c.execute("SELECT 1 FROM planner LIMIT 1").fetchone()
            ):
                raise ValueError("Restore to an empty library")
            manifest = json.loads(z.read("checksums.json"))
            if len(z.namelist()) != len(manifest) + 1 or set(z.namelist()) != set(
                manifest
            ) | {"checksums.json"}:
                raise ValueError("Incomplete backup manifest")
            for k, h in manifest.items():
                if sha(z.read(k)) != h:
                    raise ValueError("Checksum mismatch " + k)
            lib = json.loads(z.read("library.json"))
            if lib["version"] != 1 or "library.json" not in manifest:
                raise ValueError("Unsupported backup")
            if "shopping" in lib:
                store_shopping(c, ShoppingList.model_validate(lib["shopping"]))
            if "planner" in lib:
                store_planner(c, Planner.model_validate(lib["planner"]))
            for hist in (False, True):
                records = lib["history" if hist else "records"]
                for d in records if hist else reversed(records):
                    check(d["candidate"])
                    if not re.fullmatch("[a-f0-9]{16}", d["id"]):
                        raise ValueError("Bad ID")
                    for f, ext in [("photo", ".webp"), ("capture", ".txt")]:
                        if d.get(f):
                            n = d[f]
                            b = z.read("assets/" + n)
                            if sha(b) + ext != n:
                                raise ValueError("Invalid asset hash")
                            self.store.get_asset(b, ext)
                    if hist:
                        c.execute(
                            "INSERT INTO history VALUES(?,?,?)",
                            (d["id"], d["rev"], enc(d)),
                        )
                    else:
                        c.execute("INSERT INTO records VALUES(?,?)", (d["id"], enc(d)))
