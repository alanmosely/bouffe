"""Fictional leak samples, kept in pieces so the source itself is publishable."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bouffe.paths import data_directory
from bouffe_client import configure_client
from tools import privacy


class PrivacyTests(unittest.TestCase):
    def test_client_credentials_stay_with_their_server(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
            os.environ, {}, clear=True
        ):
            path = Path(tmp) / "client.json"
            path.write_text(
                '{"BOUFFE_URL":"https://example.org","BOUFFE_READ_TOKEN":"sample"}'
            )
            os.environ["BOUFFE_URL"] = "https://other.example.org"
            configure_client(path)
            self.assertNotIn("BOUFFE_READ_TOKEN", os.environ)
            del os.environ["BOUFFE_URL"]
            configure_client(path)
            self.assertEqual(os.environ["BOUFFE_READ_TOKEN"], "sample")

    def test_sensitive_content(self):
        for value in [
            "ghp_" + "x" * 32,
            "BOUFFE_PLAN_TOKEN=" + "a" * 32,
            "http://" + "192." + "168.1.5",
            "https://machine." + "ts.net",
            "test@" + "mail.invalid",
            "C:" + "/Us" + "ers/" + "Test/path",
            "https://user:pass" + "@host.invalid",
            "-----BEGIN " + "PRIVATE KEY-----",
            "bin\0ary",
        ]:
            with self.assertRaises(ValueError) as exc:
                privacy.check_file("README.md", value)
            self.assertNotIn(value, str(exc.exception))
        privacy.check_file("README.md", "http://127.0.0.1 user@example.org")
        with patch.object(privacy, "local_terms", return_value=("fictional",)):
            with self.assertRaises(ValueError):
                privacy.check_file("README.md", "Fictional")

    def test_private_paths_and_env(self):
        for name in [
            ".private/file",
            ".ENV",
            ".bouffe-data",
            "data/test",
            "../file",
            "file.sqlite-wal",
            "file.zip",
            "C:/file",
        ]:
            with self.assertRaises(ValueError):
                privacy.check_file(name, "")
        privacy.check_file(
            ".env.example",
            "# password\nBOUFFE_PASSWORD=\nBOUFFE_READ_TOKEN=\nBOUFFE_IMPORT_TOKEN=\n",
        )
        with self.assertRaises(ValueError):
            privacy.check_file(".env.example", "BOUFFE_PASSWORD=demo")

    def test_index_check_uses_blobs(self):
        files = [privacy.MANIFEST, "z.txt"]
        listing = "\n".join(files).encode()
        index = b"".join(
            f"100644 {i} 0\t{name}\0".encode() for i, name in enumerate(files)
        )
        data = b"".join(
            f"{i} blob {len(blob)}\n".encode() + blob + b"\n"
            for i, blob in enumerate([listing, b"bad\0data"])
        )
        with patch.object(privacy, "git", side_effect=[index, listing, data]):
            with self.assertRaisesRegex(ValueError, "Binary"):
                privacy.check_tree()
        with patch.object(privacy, "git", side_effect=[index, listing.splitlines()[0]]):
            with self.assertRaisesRegex(ValueError, "manifest"):
                privacy.check_tree()

    def test_data_location(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
            os.environ, BOUFFE_DATA=""
        ):
            root = Path(tmp)
            self.assertEqual(data_directory(root), root / "data")
            library = root / "cookbook"
            (root / ".bouffe-data").write_text(str(library), encoding="utf-8-sig")
            with self.assertRaises(RuntimeError):
                data_directory(root)
            library.mkdir()
            (library / "library.sqlite").touch()
            self.assertEqual(data_directory(root), library)
            os.environ["BOUFFE_DATA"] = tmp
            self.assertEqual(data_directory(root), root)
