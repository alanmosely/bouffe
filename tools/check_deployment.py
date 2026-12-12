"""Exercise the public source package in a disposable Docker Compose project."""

import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
from urllib.request import urlopen
from zipfile import ZipFile
from release import build


def main():
    archive = build()
    with tempfile.TemporaryDirectory(prefix="bouffe-release-") as folder:
        root = Path(folder)
        with ZipFile(archive) as source:
            source.extractall(root)
        env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith(("BOUFFE_", "COMPOSE_"))
        }
        project = "bouffetest" + secrets.token_hex(8)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        env.update(COMPOSE_PROJECT_NAME=project, BOUFFE_PORT=str(port))

        def run(*args, **kwargs):
            return subprocess.run(args, cwd=root, env=env, check=True, **kwargs)

        run(sys.executable, "demo.py", "demo-data")
        env["BOUFFE_DATA"] = str(root / "demo-data")
        with (root / "bouffe-backup.zip").open("wb") as target:
            run(sys.executable, "manage.py", "backup", stdout=target)
        del env["BOUFFE_DATA"]
        # A host with an exhausted default pool can supply a free private test subnet.
        if subnet := os.getenv("BOUFFE_TEST_SUBNET"):
            import ipaddress

            network = ipaddress.ip_network(subnet)
            (root / "compose.override.yaml").write_text(
                f"networks:\n  default:\n    ipam:\n      config:\n        - subnet: {network}\n",
                encoding="utf8",
            )
        shell = os.getenv("BOUFFE_TEST_SHELL", "sh")
        try:
            run(shell, "install.sh", "--check")
            run(shell, "install.sh")
            with urlopen(f"http://127.0.0.1:{port}/api/health", timeout=10) as response:
                if not json.load(response)["ready"]:
                    raise RuntimeError("Readiness check failed")
            run(shell, "backup.sh")
            [backup] = (root / "backups").glob("*.zip")
            with ZipFile(root / "bouffe-backup.zip") as before, ZipFile(
                backup
            ) as after:
                if json.loads(before.read("checksums.json")) != json.loads(
                    after.read("checksums.json")
                ):
                    raise RuntimeError("Restore did not round-trip the demo")
            print("Source distribution, installer and verified backup passed")
        finally:
            if not (root / ".env").exists():
                env["BOUFFE_PASSWORD"] = "cleanup-only"
            run("docker", "compose", "-p", project, "down", "--volumes", "--rmi", "all")


if __name__ == "__main__":
    main()
