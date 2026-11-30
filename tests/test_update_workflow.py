"""実際の保存スクリプトをローカルの Git と取得失敗だけで確かめる。"""
import http.server
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parent.parent


class MissingSource(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(404)
        self.end_headers()

    def log_message(self, *args):
        pass


@unittest.skipUnless(shutil.which("git") and shutil.which("bash"), "Git and Bash required")
class TestUpdateWorkflow(unittest.TestCase):
    def test_total_outage_persists_across_new_checkouts_and_becomes_reportable(self):
        with tempfile.TemporaryDirectory() as tmp, http.server.HTTPServer(("127.0.0.1", 0), MissingSource) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.addCleanup(thread.join, 5)
            self.addCleanup(server.shutdown)
            root = Path(tmp)
            origin, seed = root / "origin.git", root / "seed"

            def cmd(cwd, *args, env=None):
                return subprocess.run(args, cwd=cwd, env=env, text=True, encoding="utf-8",
                                      capture_output=True, check=True, timeout=20).stdout

            cmd(root, "git", "init", "--bare", "--initial-branch=main", str(origin))
            cmd(root, "git", "clone", str(origin), str(seed))
            for dirname in ["scripts", "config"]:
                shutil.copytree(ROOT / dirname, seed / dirname, ignore=shutil.ignore_patterns("__pycache__"))
            (seed / "data").mkdir()
            items = (ROOT / "data/items.json").read_bytes()
            (seed / "data/items.json").write_bytes(items)
            (seed / "data/health.json").write_text('{"sources":{}}', encoding="utf-8")
            cmd(seed, "git", "add", ".")
            cmd(seed, "git", "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid",
                "commit", "-qm", "seed")
            cmd(seed, "git", "push", "origin", "main")
            sources = json.loads((seed / "config/sources.json").read_text(encoding="utf-8"))["sources"]
            override = {src["id"]: {"url": f"http://127.0.0.1:{server.server_port}/missing"} for src in sources}
            for failure in range(1, 4):
                attempt = root / f"run{failure}"
                cmd(root, "git", "clone", str(origin), str(attempt))
                output = root / f"output{failure}"
                env = {**os.environ, "SHIEN_SLEEP": "0", "SHIEN_SOURCE_OVERRIDE": json.dumps(override),
                       "GITHUB_OUTPUT": str(output), "NO_PROXY": "127.0.0.1"}
                cmd(attempt, "bash", "scripts/update_and_save.sh", env=env)
                self.assertEqual(output.read_text().strip(), "all_failed=true")
                health = json.loads(cmd(root, "git", "--git-dir", str(origin), "show", "main:data/health.json"))
                self.assertEqual({k: v["failures"] for k, v in health["sources"].items()},
                                 {s["id"]: failure for s in sources})
                self.assertEqual((attempt / "data/items.json").read_bytes(), items)
                report = cmd(attempt, "python", "scripts/health_report.py")
                self.assertEqual(bool(report), failure == 3)
                if report:
                    self.assertIn("3回つづけて失敗", report)
