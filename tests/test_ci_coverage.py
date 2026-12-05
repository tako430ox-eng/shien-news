"""CI がテストを黙って飛ばさないことを確かめる（2026-12-05）。

tests/office_search.dom.cjs（失業編の窓口検索）は 12/2 に足されたが、どの workflow にも書かれておらず、
CI では一度も走らないまま公開が続いていた。手元では部品 linkedom がないと8件とも失敗し、
ページの不具合と見分けにくかった。同じことが起きないよう、tests/*.cjs が全部 CI で走るかを確かめる。
"""
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
WF = ROOT / ".github" / "workflows"


def node_test_lines(text):
    return [line for line in text.splitlines() if "node --test" in line]


def covered(lines, name):
    for line in lines:
        if "tests/*.cjs" in line or f"tests/{name}" in line:
            return True
    return False


class TestCiCoverage(unittest.TestCase):
    def setUp(self):
        self.cjs = sorted(p.name for p in (ROOT / "tests").glob("*.cjs"))
        self.assertIn("office_search.dom.cjs", self.cjs)

    def test_pull_request_runs_every_node_test(self):
        lines = node_test_lines((WF / "test.yml").read_text(encoding="utf-8"))
        missing = [n for n in self.cjs if not covered(lines, n)]
        self.assertEqual(missing, [], "test.yml で走らない node のテスト")

    def test_publish_runs_every_node_test_before_deploy(self):
        text = (WF / "update.yml").read_text(encoding="utf-8")
        lines = node_test_lines(text)
        missing = [n for n in self.cjs if not covered(lines, n)]
        self.assertEqual(missing, [], "update.yml（公開）で走らない node のテスト")
        # 窓口検索のテストは、公開用の包みそのもののページを、サイトを作ったコミットのテストで確かめ、
        # 通らなければ公開しない（別の時点の main を取り直すと、テストした版と公開する版がずれうる）
        self.assertIn("\n  deploy:\n    needs: [update, office-search-test]\n", text)
        job = text.split("\n  office-search-test:\n", 1)[1].split("\n  deploy:\n", 1)[0]
        self.assertIn("needs: update", job)
        self.assertIn("ref: ${{ needs.update.outputs.built_sha }}", job)
        self.assertIn("name: github-pages", job)
        self.assertIn("OFFICE_PAGE: built-site/shitsugyo/index.html", job)
        self.assertNotIn("ref: main", job)
        self.assertIn("built_sha: ${{ steps.built.outputs.sha }}", text)

    def test_dom_library_is_installed_from_lockfile(self):
        pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(pkg["devDependencies"]["linkedom"], "0.18.12")
        lock = json.loads((ROOT / "package-lock.json").read_text(encoding="utf-8"))
        self.assertEqual(lock["packages"]["node_modules/linkedom"]["version"], "0.18.12")
        for wf in ("test.yml", "update.yml"):
            text = (WF / wf).read_text(encoding="utf-8")
            self.assertIn("npm ci --ignore-scripts", text, wf)
            self.assertNotRegex(text, r"npm (install|i) ", wf)

    def test_outside_code_never_runs_with_write_permission(self):
        # npm で入れた部品は、書き込みの権限を持つ update / deploy の仕事では入れない
        text = (WF / "update.yml").read_text(encoding="utf-8")
        jobs = re.split(r"\n  (?=[a-z-]+:\n)", text.split("\njobs:\n", 1)[1])
        for job in jobs:
            name = job.split(":", 1)[0].strip()
            if "npm ci" in job:
                self.assertEqual(name, "office-search-test")
                self.assertIn("contents: read", job)
                self.assertNotIn("write", job.split("steps:", 1)[0])
                self.assertIn("persist-credentials: false", job)


if __name__ == "__main__":
    unittest.main()
