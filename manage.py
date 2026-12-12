"""Server maintenance. Load the app only after selecting the correct volume."""

import argparse
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import zipfile
from bouffe.paths import data_directory

root = Path(__file__).resolve().parent


def check_settings():
    password = os.getenv("BOUFFE_PASSWORD")
    if not password or not password.strip():
        raise SystemExit("Configure BOUFFE_PASSWORD in the private .env file.")
    credentials = [password] + [
        value
        for name, value in os.environ.items()
        if name.startswith("BOUFFE_") and name.endswith("_TOKEN") and value
    ]
    if len(credentials) != len(set(credentials)):
        raise SystemExit("Use a different credential for each enabled role.")


def check_database(directory):
    db_path = directory / "library.sqlite"
    if not db_path.is_file() or not (directory / "assets").is_dir():
        raise SystemExit(
            "Missing cookbook data. Check the mounted volume and project name."
        )
    con = sqlite3.connect(db_path.resolve().as_uri() + "?mode=rw", uri=True)
    try:
        con.execute("SELECT doc FROM records LIMIT 1")
        if con.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise SystemExit("SQLite integrity check failed.")
        con.execute("BEGIN IMMEDIATE")
        con.rollback()
    finally:
        con.close()
    with tempfile.TemporaryFile(dir=directory / "assets"):
        pass


def verify(blob):
    # Run only in a dedicated process. No app import may use the live volume here.
    with tempfile.TemporaryDirectory() as folder:
        os.environ["BOUFFE_DATA"] = folder
        import app

        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            expected = json.loads(archive.read("library.json"))
            if "planner" not in expected or "shopping" not in expected:
                raise SystemExit(
                    "Use a full cookbook export including the planner and shopping list."
                )
            manifest = json.loads(archive.read("checksums.json"))
        app.restore(io.BytesIO(blob))
        check_database(Path(folder))
        expected["planner"] = app.Planner.model_validate(
            expected["planner"]
        ).model_dump()
        expected["shopping"] = app.ShoppingList.model_validate(
            expected["shopping"]
        ).model_dump()
        with zipfile.ZipFile(io.BytesIO(app.export().body)) as restored:
            recovered = json.loads(restored.read("library.json"))
            hashes = json.loads(restored.read("checksums.json"))
        if recovered != expected:
            raise SystemExit("Library contents differ after a test restore.")
        files = {k: v for k, v in manifest.items() if k.startswith("assets/")}
        if files != {k: v for k, v in hashes.items() if k.startswith("assets/")}:
            raise SystemExit("Restored assets differ from the backup.")
        print(
            "Verified restore of",
            len(recovered["records"]),
            "entries,",
            len(recovered["history"]),
            "revisions and",
            len(files),
            "assets.",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["serve", "install", "empty", "backup", "verify", "check"]
    )
    action = parser.parse_args().action
    directory = data_directory()
    if action == "verify":
        verify(sys.stdin.buffer.read())
        return
    if action in ("install", "empty", "serve"):
        check_settings()
    if action in ("install", "empty"):
        if directory.exists() and any(directory.iterdir()):
            raise SystemExit(
                "The target volume is not empty. Check the project name. No data replaced."
            )
        if action == "install":
            blob = sys.stdin.buffer.read()
            subprocess.run([sys.executable, __file__, "verify"], input=blob, check=True)
        import app

        if action == "install":
            app.restore(io.BytesIO(blob))
        check_database(directory)
        return
    check_database(directory)
    if action == "serve":
        os.execv(
            sys.executable,
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app:app",
                "--host",
                os.getenv("BOUFFE_BIND", "127.0.0.1"),
                "--port",
                "8077",
                "--no-proxy-headers",
            ],
        )
    if action == "backup":
        if sys.stdout.isatty():
            raise SystemExit(
                "Redirect backup bytes to a private file or run sh backup.sh."
            )
        import app

        sys.stdout.buffer.write(app.export().body)
    elif action == "check":
        print("Database and asset directory ready.")


if __name__ == "__main__":
    main()
