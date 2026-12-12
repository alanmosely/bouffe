import os, sys, copy, io, json, zipfile, tempfile, secrets, unittest, importlib.util
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from fastapi import HTTPException
from demo import examples
from search import matches


class Portability(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        env = patch.dict(os.environ, BOUFFE_DATA=str(self.folder), BOUFFE_DESKTOP="1")
        env.start()
        self.addCleanup(env.stop)
        spec = importlib.util.spec_from_file_location(
            "isolated_app", Path(__file__).resolve().parents[1] / "app.py"
        )
        self.server = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.server)
        self.client = TestClient(self.server.app)
        self.entries = examples()

    def add(self, kind="recipe"):
        with self.server.db() as db:
            return self.server.save(db, self.server.entry(self.entries[kind], "saved"))

    def test_contract(self):
        for a in self.entries.values():
            self.server.check(a)
        for name, mutate, path in [
            ("archive", lambda d: d["source"].pop("archive_date"), "source"),
            ("recipe", lambda d: d["recipe"].update(steps=[]), "steps"),
            ("partial", lambda d: d.update(issues=[]), "issues"),
            ("recipe", lambda d: d["recipe"].update(alternative_methods=True), "steps"),
            (
                "archive",
                lambda d: d["source"].update(
                    original_url="https://alice:pass@example.org/"
                ),
                "source",
            ),
        ]:
            data = copy.deepcopy(self.entries[name])
            mutate(data)
            with self.assertRaises(HTTPException) as raised:
                self.server.check(data)
            self.assertIn(path, raised.exception.detail)

    def test_independent_planner_edits(self):
        key = self.add()["id"]
        url = "/api/planner"

        def edit(kind, status=200, **payload):
            result = self.client.patch(url, json=dict(kind=kind, **payload))
            self.assertEqual(result.status_code, status, result.text)
            return result.json()

        for name in ["Sam", "Pat"]:
            edit("profile", before=None, after=dict(name=name))
        original = self.client.get(url).json()["people"][0]
        meal = dict(date="2027-03-20", note="Tea")
        edit("dinner", before=None, after=meal)
        changes = [
            dict(person=name, before=None, after=dict(reaction="again"))
            for name in ["Sam", "Pat"]
        ]
        edit("ratings", recipe=key, changes=changes[:1])
        edit("ratings", 409, recipe=key, changes=changes[::-1])
        state = edit("ratings", recipe=key, changes=changes[1:])
        self.assertEqual(state["rev"], 5)
        edit("profile", 409, before=original, after=None)
        state = edit("profile", before=original, after=dict(name="Sam", likes=["Tea"]))
        self.assertTrue(all(key in p["ratings"] for p in state["people"]))
        edit("dinner", before=None, after=dict(date="2027-03-21", note="Soup"))
        edit("dinner", 409, before=None, after=meal)
        edit("dinner", 422, before=meal, after=dict(date="2027-03-20"))
        edit("dinner", 422, before=meal, after=dict(date="2027-03-21", note="Pie"))
        edit("ratings", 422, recipe=key, changes=changes[:1] * 2)
        state = edit("dinner", before=meal, after=None)
        self.assertEqual(state["rev"], 8)
        self.assertEqual([m["note"] for m in state["meals"]], ["Soup"])
        edit("dinner", 409, before=meal, after=None)
        edit(
            "ratings",
            recipe=key,
            changes=[dict(person="Sam", before=dict(reaction="again"), after=None)],
        )
        self.assertFalse(self.client.get(url).json()["people"][0]["ratings"])

    def test_week_review_ignores_ratings_but_checks_meals_and_recipes(self):
        recipe = self.add()
        key = recipe["id"]
        week = "2027-03-15"
        meal = dict(date=week, recipe=key)
        plan = dict(people=[dict(name="Sam")], meals=[meal])
        url = "/api/planner"
        self.assertEqual(self.client.put(url, json=plan).status_code, 200)
        review = dict(week=week, meals=[meal], recipes={key: recipe["rev"]})
        shopping = dict(rev=0, items=[], review=review)
        plan.update(rev=1)
        plan["people"][0]["ratings"] = {key: dict(reaction="loved")}
        self.assertEqual(self.client.put(url, json=plan).status_code, 200)
        result = self.client.put("/api/shopping", json=shopping)
        self.assertEqual(result.json(), dict(rev=1, items=[]))
        self.assertEqual(self.client.get("/api/shopping").json(), result.json())
        shopping["rev"] = 1
        review["recipes"][key] += 1
        self.assertEqual(
            self.client.put("/api/shopping", json=shopping).status_code, 409
        )
        review["recipes"][key] -= 1
        review["meals"] = []
        self.assertEqual(
            self.client.put("/api/shopping", json=shopping).status_code, 409
        )

    def test_ratings_and_plan_preview(self):
        entry = self.add()
        key = entry["id"]
        rating = {"reaction": "loved", "note": "Without onions"}
        person = {"name": "Sam", "likes": ["Tomatoes"], "ratings": {key: rating}}
        saved = {
            "rev": 0,
            "people": [person],
            "meals": [
                {"date": "2027-01-02", "note": "Leftovers"},
                {"date": "2027-01-05", "note": "Keep me"},
            ],
        }
        editor = "/api/planner"
        root = "/api/v1/plan"
        url = root + "?week=2026-12-28"
        self.assertEqual(self.client.put(editor, json=saved).status_code, 200)
        saved = self.client.get(editor).json()
        self.assertEqual(
            self.client.put(
                editor,
                json=dict(
                    saved, people=[dict(person, ratings={key: {"reaction": "unsure"}})]
                ),
            ).status_code,
            422,
        )
        self.assertEqual(
            self.client.put(
                editor, json=dict(saved, people=[{"name": "Sam"}])
            ).status_code,
            409,
        )
        self.assertNotIn(
            "Without onions", self.client.get("/api/v1/recipes/" + key).text
        )
        with zipfile.ZipFile(
            io.BytesIO(self.client.get("/api/export?key=" + key).content)
        ) as z:
            self.assertNotIn(b"Without onions", z.read("library.json"))
        meal = {
            "date": "2026-12-31",
            "recipe": key,
            "original": 2,
            "target": 4,
            "note": "Extra lemon",
        }
        patch_data = {
            "week": "2026-12-28",
            "rev": saved["rev"],
            "changes": [meal, {"date": "2026-12-30", "note": "Soup"}],
        }

        def headers(token):
            return {"Authorization": "Bearer " + token}

        with patch.dict(
            os.environ,
            BOUFFE_PLAN_TOKEN="viewer",
            BOUFFE_PLAN_WRITE_TOKEN="planner",
            BOUFFE_READ_TOKEN="reader",
            BOUFFE_IMPORT_TOKEN="importer",
        ):
            for t in ["reader", "importer", "bogus"]:
                self.assertEqual(
                    self.client.get(
                        url + "&family=true", headers=headers(t)
                    ).status_code,
                    401,
                )
                self.assertEqual(
                    self.client.post(
                        root + "/preview", json=patch_data, headers=headers(t)
                    ).status_code,
                    401,
                )
            for t in ["viewer", "planner"]:
                h = headers(t)
                self.assertEqual(self.client.get(editor, headers=h).status_code, 401)
                self.assertEqual(
                    self.client.patch(editor, json={}, headers=h).status_code, 401
                )
                self.assertEqual(
                    self.client.put(editor, json=saved, headers=h).status_code, 401
                )
                self.assertEqual(
                    self.client.get("/api/shopping", headers=h).status_code, 401
                )
                self.assertEqual(
                    self.client.get("/api/v1/recipes", headers=h).status_code, 401
                )
                week = self.client.get(url, headers=h).json()
                self.assertNotIn("people", week)
                self.assertEqual(len(week["days"]), 7)
                self.assertNotIn("Keep me", str(week))
                self.assertEqual(
                    self.client.get(url + "&family=true", headers=h).json()["people"],
                    [person],
                )
            preview = root + "/preview"
            apply = root + "/apply"
            for invalid in [
                [meal, meal],
                [dict(meal, target=0)],
                [dict(meal, date="2027-01-04")],
                [dict(meal, batch=2)],
                [{"date": "2026-12-30", "remove": True}],
            ]:
                self.assertEqual(
                    self.client.post(
                        preview, json=dict(patch_data, changes=invalid)
                    ).status_code,
                    422,
                )
            proposal = self.client.post(
                preview, json=patch_data, headers=headers("viewer")
            ).json()
            self.assertFalse(proposal["applied"])
            self.assertEqual(self.client.get(editor).json(), saved)
            approved = dict(patch_data, confirm=proposal["confirm"])
            self.assertEqual(
                self.client.post(
                    apply, json=approved, headers=headers("viewer")
                ).status_code,
                401,
            )
            self.assertEqual(
                self.client.post(
                    apply, json=dict(approved, changes=[meal]), headers=h
                ).status_code,
                409,
            )
            self.assertEqual(
                self.client.post(apply, json=approved, headers=h).status_code, 200
            )
            self.assertEqual(
                self.client.post(apply, json=approved, headers=h).status_code, 409
            )
            updated = self.client.get(editor).json()
            self.assertEqual(updated["people"], [person])
            self.assertEqual(updated["meals"][:2], saved["meals"])
            self.assertEqual(updated["meals"][2]["target"], 4)
            change = dict(
                patch_data,
                rev=updated["rev"],
                changes=[{"date": meal["date"], "remove": True}],
            )
            digest = self.client.post(preview, json=change).json()["confirm"]
            self.client.put(
                "/api/records/" + key, json={"rev": entry["rev"], "notes": "Changed"}
            ).raise_for_status()
            self.assertEqual(
                self.client.post(apply, json=dict(change, confirm=digest)).status_code,
                409,
            )
            change["confirm"] = self.client.post(preview, json=change).json()["confirm"]
            self.client.post(apply, json=change).raise_for_status()
            self.assertIsNone(self.client.get(url).json()["days"][meal["date"]])
        full = self.client.get("/api/export").content
        with self.server.db() as db:
            db.execute("DELETE FROM records")
            db.execute("DELETE FROM history")
            db.execute("DELETE FROM planner")
        self.server.restore(io.BytesIO(full))
        self.assertEqual(self.client.get(editor).json()["people"], [person])

    def test_private_planner(self):
        entry = self.add()
        endpoint = "/api/planner"
        state = self.client.get(endpoint).json()
        self.assertEqual(state, {"rev": 0, "meals": [], "people": []})
        state["people"] = [{"name": "Pat", "likes": ["Pear", "Pear"]}]
        meal = {"date": "2026-12-31", "recipe": entry["id"], "original": 4, "target": 2}
        state["meals"] = [meal, {"date": "2027-01-01", "note": "Leftovers"}]
        with patch.dict(
            os.environ, BOUFFE_READ_TOKEN="reader", BOUFFE_IMPORT_TOKEN="writer"
        ):
            for token in ["reader", "writer"]:
                h = {"Authorization": "Bearer " + token}
                self.assertEqual(self.client.get(endpoint, headers=h).status_code, 401)
                self.assertEqual(
                    self.client.put(endpoint, headers=h, json=state).status_code, 401
                )
        for invalid in [
            [meal, meal],
            [dict(meal, date="2026-02-29")],
            [dict(meal, target=0)],
            [{"date": "2026-01-01"}],
        ]:
            self.assertEqual(
                self.client.put(endpoint, json=dict(state, meals=invalid)).status_code,
                422,
            )
        stored = self.client.put(endpoint, json=state).json()
        self.assertEqual(stored["people"][0]["likes"], ["Pear"])
        self.assertEqual(self.client.put(endpoint, json=state).status_code, 409)
        self.assertEqual(
            self.client.put(
                "/api/shopping?plan_rev=0", json={"rev": 0, "items": []}
            ).status_code,
            409,
        )
        with zipfile.ZipFile(
            io.BytesIO(self.client.get("/api/export?key=" + entry["id"]).content)
        ) as z:
            self.assertNotIn("planner", json.loads(z.read("library.json")))
        full = self.client.get("/api/export").content
        with self.server.db() as db:
            db.execute("DELETE FROM records")
            db.execute("DELETE FROM planner")
        self.server.restore(io.BytesIO(full))
        self.assertEqual(self.client.get(endpoint).json(), stored)

    def test_shopping_access_edits_and_restore(self):
        entry = self.add()
        other = TestClient(self.server.app)
        endpoint = "/api/shopping"
        data = {
            "items": [
                {
                    "id": "a",
                    "text": "2 lemons",
                    "recipe": entry["id"],
                    "portion": "2 glasses",
                }
            ],
            "rev": 0,
        }
        with patch.dict(
            os.environ, BOUFFE_READ_TOKEN="reader", BOUFFE_IMPORT_TOKEN="writer"
        ):
            for token in ["reader", "writer"]:
                h = {"Authorization": "Bearer " + token}
                self.assertEqual(other.get(endpoint, headers=h).status_code, 401)
                self.assertEqual(
                    other.put(endpoint, headers=h, json=data).status_code, 401
                )
        v = self.client.put(endpoint, json=data)
        v.raise_for_status()
        self.assertEqual(other.get(endpoint).json(), v.json())
        self.assertEqual(other.put(endpoint, json=data).status_code, 409)
        dup = dict(rev=1, items=data["items"] * 2)
        self.assertEqual(other.put(endpoint, json=dup).status_code, 422)
        full = self.client.get("/api/export").content
        single = self.client.get("/api/export?key=" + entry["id"]).content
        with zipfile.ZipFile(io.BytesIO(single)) as z:
            self.assertNotIn("shopping", json.loads(z.read("library.json")))
        with self.server.db() as db:
            db.execute("DELETE FROM records")
            db.execute("DELETE FROM shopping")
        self.server.restore(io.BytesIO(full))
        self.assertEqual(other.get(endpoint).json(), v.json())

    def test_restore_earlier_candidate_preserves_notes_and_allows_undo(self):
        d = self.add()
        current = self.client.put(
            "/api/records/" + d["id"],
            json={
                "rev": d["rev"],
                "candidate": self.entries["archive"],
                "notes": "Less sugar",
                "favourite": True,
            },
        )
        current.raise_for_status()
        path = "/api/history/" + d["id"] + "/restore/"
        self.assertEqual(self.client.post(path + "1", json={"rev": 1}).status_code, 409)
        restored = self.client.post(path + "1", json={"rev": 2}).json()
        self.assertEqual(restored["candidate"], d["candidate"])
        self.assertEqual(restored["notes"], "Less sugar")
        self.assertTrue(restored["favourite"])
        undone = self.client.post(path + "2", json={"rev": 3}).json()
        self.assertEqual(undone["candidate"], self.entries["archive"])
        self.assertEqual(len(self.client.get("/api/history/" + d["id"]).json()), 3)

    def test_malformed_import_and_notes(self):
        for body in [{}, {"source": None}, {"source": []}]:
            result = self.client.post(
                "/api/v1/imports",
                json=body,
                headers={"Idempotency-Key": secrets.token_hex(8)},
            )
            self.assertEqual(result.status_code, 422)
        saved = self.add()
        self.assertEqual(
            self.client.put(
                "/api/records/" + saved["id"], json={"rev": 1, "notes": "a" * 32001}
            ).status_code,
            422,
        )

    def test_search(self):
        d = self.add("archive")
        self.assertTrue(matches(d, ["menthe"], ["drinks"], ["citron"], 5))
        self.assertFalse(matches(d, max_minutes=4))
        self.assertEqual(
            len(
                self.client.get(
                    "/api/v1/recipes?tag=drinks&ingredient=citron&max_minutes=5"
                ).json()
            ),
            1,
        )
        self.assertFalse(matches(d, tags=["drinks", "chicken"]))
        d["candidate"]["recipe"]["extra_time"] = "Chill before serving"
        self.assertFalse(matches(d, max_minutes=60))
        d["candidate"]["recipe"]["ingredients"][0]["items"].append("1 courgette")
        self.assertTrue(matches(d, ingredients=["zucchini"]))

    def test_revision_and_single_export(self):
        d = self.add()
        self.add("note")
        key = d["id"]
        path = "/api/v1/imports/" + key + "/assets"
        files = {"file": ("source.txt", b"Local source", "text/plain")}
        self.assertEqual(
            self.client.post(path, files=files, headers={"If-Match": "0"}).status_code,
            409,
        )
        r = self.client.post(path, files=files, headers={"If-Match": str(d["rev"])})
        r.raise_for_status()
        output = self.client.get("/api/export?key=" + key)
        with zipfile.ZipFile(io.BytesIO(output.content)) as z:
            docs = json.loads(z.read("library.json"))
            self.assertEqual(docs["records"], [r.json()])
            self.assertEqual(docs["history"], [d])
            self.assertEqual(
                json.loads(z.read("schema-org/" + key + ".json"))["totalTime"], "PT5M"
            )
            self.assertEqual(z.read("assets/" + r.json()["capture"]), b"Local source")
        with self.assertRaisesRegex(ValueError, "empty"):
            self.server.restore(io.BytesIO(output.content))

    def test_app_factory_separates_households(self):
        self.add()
        other_store = self.server.Store(self.folder / "other")
        other = TestClient(self.server.create_app(other_store))
        self.assertEqual(other.get("/api/library").json()["records"], [])
        code = self.client.get("/api/code").json()["code"]
        self.assertEqual(other.post("/api/pair", json={"code": code}).status_code, 403)
        self.assertEqual(
            self.client.post("/api/pair", json={"code": code}).status_code, 200
        )
        with zipfile.ZipFile(io.BytesIO(other.get("/api/export").content)) as archive:
            self.assertEqual(json.loads(archive.read("library.json"))["records"], [])

    def test_readiness_does_not_recreate_database(self):
        with patch.object(self.server, "base", self.folder):
            self.assertEqual(self.client.get("/api/health").status_code, 503)
            (self.folder / "dist").mkdir()
            (self.folder / "dist/index.html").write_text("web app")
            with patch.dict(os.environ, BOUFFE_DESKTOP="0"):
                self.assertEqual(self.client.get("/api/health").json(), {"ready": True})
                path = self.folder / "library.sqlite"
                path.rename(self.folder / "offline.sqlite")
                self.assertEqual(self.client.get("/api/health").status_code, 503)
                self.assertFalse(path.exists())

    def test_maintenance_commands(self):
        import subprocess

        base = Path(__file__).resolve().parents[1]
        dest = self.folder / "destination"

        def run(action, blob=b"", ok=True, **settings):
            env = dict(
                os.environ, BOUFFE_DATA=str(dest), BOUFFE_PASSWORD="example-only"
            )
            env.update(settings)
            result = subprocess.run(
                [sys.executable, base / "manage.py", action],
                env=env,
                input=blob,
                capture_output=True,
            )
            self.assertEqual(result.returncode == 0, ok, result.stderr[-500:])
            return result.stdout

        entry = self.add()
        full = self.client.get("/api/export").content
        partial = self.client.get("/api/export?key=" + entry["id"]).content
        run("check", ok=False)
        run("empty", ok=False, BOUFFE_PLAN_TOKEN="example-only")
        run("install", partial, ok=False)
        run("install", full[:200], ok=False)
        self.assertFalse(dest.exists())
        run("install", full)
        run("install", full, ok=False)
        run("empty", ok=False)
        run("check")
        snapshot = run("backup")
        run("verify", snapshot)
        with zipfile.ZipFile(io.BytesIO(snapshot)) as z:
            self.assertEqual(json.loads(z.read("library.json"))["records"], [entry])

    def test_restore_and_tamper(self):
        self.add()
        self.add("archive")
        expected = self.client.get("/api/library").json()["records"]
        output = self.client.get("/api/export").content
        with self.server.db() as db:
            db.execute("DELETE FROM records")
        altered = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(output)) as z, zipfile.ZipFile(
            altered, "w"
        ) as dest:
            for name in z.namelist():
                dest.writestr(
                    name, z.read(name) + (b" " if name == "library.json" else b"")
                )
        with self.assertRaisesRegex(ValueError, "Checksum"):
            self.server.restore(altered)
        self.assertEqual(self.client.get("/api/library").json()["records"], [])
        self.server.restore(io.BytesIO(output))
        with zipfile.ZipFile(io.BytesIO(output)) as before, zipfile.ZipFile(
            io.BytesIO(self.client.get("/api/export").content)
        ) as after:
            self.assertEqual(before.read("library.json"), after.read("library.json"))
            self.assertEqual(
                json.loads(before.read("checksums.json")),
                json.loads(after.read("checksums.json")),
            )
        self.assertEqual(self.client.get("/api/library").json()["records"], expected)

    def test_replacement_keeps_household_notes(self):
        old = self.add()
        key = old["id"]
        saved = self.client.put(
            "/api/records/" + key,
            json={"rev": old["rev"], "notes": "Use less mint", "favourite": True},
        ).json()
        draft = self.client.post(
            "/api/v1/imports",
            json=self.entries["archive"],
            headers={"Idempotency-Key": secrets.token_hex()},
        ).json()
        payload = {
            "accept": True,
            "rev": 1,
            "candidate": self.entries["archive"],
            "replace": key,
            "replace_rev": old["rev"],
        }
        path = "/api/records/" + draft["id"]
        self.assertEqual(self.client.put(path, json=payload).status_code, 409)
        payload["replace_rev"] = saved["rev"]
        updated = self.client.put(path, json=payload).json()
        self.assertEqual(
            (updated["id"], updated["notes"], updated["favourite"]),
            (key, "Use less mint", True),
        )
        self.assertEqual(self.client.get("/api/history/" + key).json(), [saved])
