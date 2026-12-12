"""Cookbook queries and explicit meal plan edits. Uses only the standard library."""

import sys, os, json, argparse, sqlite3, urllib.request
from pathlib import Path
from search import matches
from bouffe_client import configure_client, request
from bouffe.paths import data_directory
import re
import datetime

p = argparse.ArgumentParser()
p.add_argument(
    "action", choices=["search", "list", "show", "pending", "plan", "preview", "apply"]
)
p.add_argument(
    "--family",
    action="store_true",
    help="Include private preferences and recipe ratings with plan",
)
p.add_argument("--confirm", help="Apply exactly the reviewed preview digest")
p.add_argument("terms", nargs="*")
p.add_argument(
    "--tag", action="append", default=[], help="Require a whole tag, repeat to combine"
)
p.add_argument(
    "--ingredient",
    action="append",
    default=[],
    help="Search ingredient lines and aliases",
)
p.add_argument("--max-minutes", type=int, help="Maximum stated total time")
p.add_argument("--favourite", action="store_true")
args = p.parse_args()
configure_client()
if args.action in {"plan", "preview", "apply"}:
    if (
        len(args.terms) != 1
        or (args.family and args.action != "plan")
        or (args.confirm and args.action != "apply")
    ):
        p.error("Use plan DATE [--family], preview FILE or apply FILE --confirm DIGEST")
    if args.tag or args.ingredient or args.max_minutes is not None or args.favourite:
        p.error("Recipe filters cannot be used to select dinners.")
    if not os.getenv("BOUFFE_URL"):
        if os.getenv("BOUFFE_DATA"):
            p.error("Set BOUFFE_URL for the server hosting this data directory.")
        os.environ["BOUFFE_URL"] = "http://127.0.0.1:8077"
    scope = (
        "PLAN_WRITE"
        if args.action == "apply" or not os.getenv("BOUFFE_PLAN_TOKEN")
        else "PLAN"
    )
    try:
        if args.action == "plan":
            date = datetime.date.fromisoformat(args.terms[0])
            monday = date - datetime.timedelta(days=date.weekday())
            result = request(
                "/api/v1/plan?week="
                + monday.isoformat()
                + ("&family=true" if args.family else ""),
                scope,
            )
        else:
            body = json.loads(Path(args.terms[0]).read_text(encoding="utf-8-sig"))
            if not isinstance(body, dict) or set(body) != {"week", "rev", "changes"}:
                p.error("Supply a JSON object with week, rev and changes.")
            if args.action == "apply":
                if not args.confirm:
                    p.error("Review a preview first and pass --confirm DIGEST to save.")
                body["confirm"] = args.confirm
            result = request(
                "/api/v1/plan/" + args.action, scope, json.dumps(body).encode()
            )
        result["url"] = (
            os.environ["BOUFFE_URL"].rstrip("/") + "/plan?week=" + result["week"]
        )
        sys.stdout.reconfigure(encoding="utf8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError) as error:
        p.error(str(error))
    sys.exit(0)
if args.family or args.confirm:
    p.error("Use --family with plan and --confirm with apply.")
if args.action == "show" and len(args.terms) != 1:
    p.error("show requires one recipe ID")
if args.action == "show" and not re.fullmatch("[a-f0-9]{16}", args.terms[0]):
    p.error("Use the recipe ID returned by list or search")
url = os.getenv("BOUFFE_URL", "").rstrip("/")
if url:
    if args.action == "pending":
        p.error("Drafts are private to editors. Use a local checkout.")
    try:
        if args.action == "show":
            docs = [request("/api/v1/recipes/" + args.terms[0], "READ")]
        else:
            docs = request("/api/v1/recipes", "READ")
    except ValueError as error:
        p.error(str(error))
else:
    path = data_directory() / "library.sqlite"
    c = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    query, values = (
        ("SELECT doc FROM records WHERE id=?", args.terms)
        if args.action == "show"
        else ("SELECT doc FROM records", [])
    )
    docs = [json.loads(x[0]) for x in c.execute(query, values)]
    c.close()
    url = (os.getenv("BOUFFE_LINK_URL") or "http://127.0.0.1:8077").rstrip("/")
if args.action == "show" and (not docs or docs[0]["status"] != "saved"):
    p.error("No saved recipe with that ID")
sys.stdout.reconfigure(encoding="utf8")
for d in docs:
    if (d["status"] == "draft") != (args.action == "pending"):
        continue
    a = d["candidate"]
    if args.action == "show" and args.terms != [d["id"]]:
        continue
    if not matches(
        d,
        args.terms if args.action == "search" else [],
        args.tag,
        args.ingredient,
        args.max_minutes,
        args.favourite,
    ):
        continue
    link = url + ("/review/" if d["status"] == "draft" else "/recipe/") + d["id"]
    print(
        json.dumps(
            (
                dict(d, url=link)
                if args.action == "show"
                else dict(
                    id=d["id"],
                    title=(a["recipe"] or {}).get("title") or a["source"].get("title"),
                    tags=d["tags"],
                    total_time=(a["recipe"] or {}).get("total_time"),
                    extra_time=(a["recipe"] or {}).get("extra_time"),
                    serves=(a["recipe"] or {}).get("yield"),
                    author=a["source"].get("author"),
                    url=link,
                    source=a["source"]["original_url"],
                )
            ),
            ensure_ascii=False,
        )
    )
