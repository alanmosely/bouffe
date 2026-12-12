import unittest, os, tempfile, secrets, importlib, json, copy
from pathlib import Path
from fastapi.testclient import TestClient


class LibraryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        os.environ.update(
            BOUFFE_DATA=cls.temp.name,
            BOUFFE_DESKTOP="0",
            BOUFFE_READ_TOKEN=secrets.token_hex(16),
            BOUFFE_IMPORT_TOKEN=secrets.token_hex(16),
            BOUFFE_PASSWORD=secrets.token_hex(16),
        )
        cls.app = importlib.import_module("app")
        cls.reader = TestClient(
            cls.app.app,
            headers={"Authorization": "Bearer " + os.environ["BOUFFE_READ_TOKEN"]},
        )
        cls.agent = TestClient(
            cls.app.app,
            headers={"Authorization": "Bearer " + os.environ["BOUFFE_IMPORT_TOKEN"]},
        )
        cls.editor = TestClient(cls.app.app)
        cls.editor.post(
            "/api/pair", json={"code": os.environ["BOUFFE_PASSWORD"]}
        ).raise_for_status()
        cls.fixture = json.loads(
            Path("examples/recipe.json").read_text(encoding="utf8")
        )

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_review_permissions_and_retries(self):
        path = "/api/v1/imports"
        h = {"Idempotency-Key": "example"}
        r = self.agent.post(path, json=self.fixture, headers=h)
        r.raise_for_status()
        key = r.json()["id"]
        self.assertEqual(
            self.agent.post(path, json=self.fixture, headers=h).json()["id"], key
        )
        changed = copy.deepcopy(self.fixture)
        changed["recipe"]["title"] = "Second version"
        self.assertEqual(
            self.agent.post(path, json=changed, headers=h).status_code, 409
        )
        self.assertEqual(self.reader.get("/api/v1/recipes").json(), [])
        self.assertEqual(self.agent.get("/api/library").status_code, 401)
        for client in [self.agent, self.reader]:
            self.assertEqual(
                client.put(
                    "/api/records/" + key, json={"accept": True, "rev": 1}
                ).status_code,
                401,
            )
        self.editor.put(
            "/api/records/" + key,
            json={"candidate": self.fixture, "accept": True, "rev": 1},
        ).raise_for_status()
        self.assertEqual(len(self.reader.get("/api/v1/recipes?q=lemon").json()), 1)
        self.assertEqual(
            self.editor.put(
                "/api/records/" + key, json={"notes": "stale", "rev": 1}
            ).status_code,
            409,
        )
        self.assertEqual(
            self.editor.post(
                path + "/" + key + "/assets",
                files={"file": ("capture.txt", b"example", "text/plain")},
            ).status_code,
            403,
        )

    def test_invalid_payloads(self):
        for change in [
            {"schema_version": 2},
            {"recipe": None},
            {"extraction_status": "unavailable"},
            {
                "source": dict(
                    self.fixture["source"], original_url="file:///tmp/example"
                )
            },
        ]:
            r = self.agent.post(
                "/api/v1/imports",
                json=dict(self.fixture, **change),
                headers={"Idempotency-Key": secrets.token_hex(8)},
            )
            self.assertEqual(r.status_code, 422)

    def test_draft_is_not_a_recipe(self):
        body = dict(
            self.fixture,
            recipe=None,
            extraction_status="unavailable",
            issues=["No capture"],
        )
        r = self.agent.post(
            "/api/v1/imports", json=body, headers={"Idempotency-Key": "missing"}
        )
        key = r.json()["id"]
        self.assertEqual(
            self.editor.put(
                "/api/records/" + key, json={"rev": 1, "accept": True}
            ).status_code,
            422,
        )
        self.assertEqual(self.reader.get("/api/v1/recipes/" + key).status_code, 403)

    def test_pair_once(self):
        new = TestClient(self.app.app)
        self.assertEqual(new.get("/api/library").status_code, 401)
        code = self.editor.get("/api/code").json()
        new.post("/api/pair", json=code).raise_for_status()
        self.assertEqual(new.post("/api/pair", json=code).status_code, 403)
        new.post("/api/logout").raise_for_status()
        self.assertEqual(new.get("/api/library").status_code, 401)
