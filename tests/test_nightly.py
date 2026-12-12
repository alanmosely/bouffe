import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.nightly import snapshot


class NightlyTests(unittest.TestCase):
    def test_verified_rotation(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            first = directory / "bouffe-nightly-2000-01-01.zip"
            recent = directory / "bouffe-nightly-2000-01-02.zip"
            manual = directory / "bouffe-manual.zip"
            for path in [first, recent, manual]:
                path.write_bytes(b"old")

            def run(command, **kwargs):
                if command[-1] == "backup":
                    kwargs["stdout"].write(b"new")
                else:
                    self.assertEqual(command[-1], "verify")
                    self.assertEqual(kwargs["stdin"].read(), b"new")
                    if fail:
                        raise subprocess.CalledProcessError(1, command)

            with patch("tools.nightly.subprocess.run", side_effect=run):
                fail = True
                with self.assertRaises(subprocess.CalledProcessError):
                    snapshot(directory, ["test"], 2)
                self.assertEqual(set(directory.iterdir()), {first, recent, manual})
                fail = False
                today = snapshot(directory, ["test"], 2)
                self.assertEqual(set(directory.iterdir()), {today, recent, manual})
                self.assertEqual(today.read_bytes(), b"new")
                fail = True
                with self.assertRaises(subprocess.CalledProcessError):
                    snapshot(directory, ["test"], 1)
                self.assertEqual(set(directory.iterdir()), {today, recent, manual})
                self.assertEqual(today.read_bytes(), b"new")
                with self.assertRaises(ValueError):
                    snapshot(directory, ["test"], 0)
