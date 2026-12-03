"""情報源の不調の知らせ（scripts/notify_health.sh）を、GitHub の操作を記録用の代用品に替えて確かめる。

2026-12-03 公開後レビュー 2：報告の作成に失敗したとき、空の報告を「不調なし」と取り違えて、
開いている Issue を正常扱いに書き替えていた。"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent

FAKE_GH = r'''#!/usr/bin/env bash
printf '%s\n' "$*" >> "$GH_LOG"
case "$1 $2" in
  "issue list") [ "${GH_FAIL_LIST:-}" = 1 ] && exit 1; printf '%s\n' "${GH_OPEN_ISSUE:-}" ;;
  "issue view") printf '%s\n' "${GH_OLD_BODY:-}" ;;
esac
'''

BAD = {"name": "厚生労働省", "url": "https://example.invalid/", "failures": 3, "last_error": "404"}


@unittest.skipUnless(shutil.which("bash"), "Bash required")
class TestNotifyHealth(unittest.TestCase):
    def run_notify(self, health, open_issue="", old_body="", fail_list=False):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        work, bindir = tmp / "work", tmp / "bin"
        shutil.copytree(ROOT / "scripts", work / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        (work / "data").mkdir()
        (work / "data/health.json").write_text(health if isinstance(health, str) else json.dumps(health, ensure_ascii=False),
                                               encoding="utf-8")
        bindir.mkdir()
        (bindir / "gh").write_text(FAKE_GH, encoding="utf-8")
        (bindir / "gh").chmod(0o755)
        log, output = tmp / "gh.log", tmp / "output"
        log.touch()
        env = {**os.environ, "PATH": f"{bindir}{os.pathsep}{os.environ['PATH']}", "GH_LOG": str(log),
               "GITHUB_OUTPUT": str(output), "GH_OPEN_ISSUE": open_issue, "GH_OLD_BODY": old_body,
               "GH_FAIL_LIST": "1" if fail_list else ""}
        proc = subprocess.run(["bash", "scripts/notify_health.sh"], cwd=work, env=env, text=True,
                              capture_output=True, timeout=60)
        return proc, log.read_text(encoding="utf-8").splitlines(), output.read_text(encoding="utf-8").strip(), work

    def test_report_failure_does_not_mark_open_issue_healthy(self):
        proc, calls, out, work = self.run_notify("{broken", open_issue="7")
        self.assertEqual(proc.returncode, 0)  # 公開は続ける。run は公開の仕事の最後で異常終了にする
        self.assertEqual(out, "notify_failed=true")
        self.assertEqual(calls, [])  # Issue を一切さわらない（正常化の書き替えをしない）
        self.assertFalse((work / "health_ok.md").exists())
        self.assertIn("::error::", proc.stdout)

    def test_issue_list_failure_does_not_create_duplicate(self):
        proc, calls, out, _ = self.run_notify({"sources": {"a": BAD}}, fail_list=True)
        self.assertEqual(out, "notify_failed=true")
        self.assertFalse(any(c.startswith("issue create") for c in calls))

    def test_healthy_with_open_issue_marks_it_healthy(self):
        proc, calls, out, work = self.run_notify({"sources": {"a": {**BAD, "failures": 0}}}, open_issue="7")
        self.assertEqual(out, "notify_failed=false")
        self.assertIn("issue edit 7 --body-file health_ok.md", calls)
        self.assertIn("3回以上つづけて取れていない情報源はありません", (work / "health_ok.md").read_text(encoding="utf-8"))

    def test_healthy_without_issue_does_nothing(self):
        proc, calls, out, _ = self.run_notify({"sources": {}})
        self.assertEqual(out, "notify_failed=false")
        self.assertEqual([c for c in calls if not c.startswith("issue list")], [])

    def test_failing_source_creates_issue(self):
        proc, calls, out, _ = self.run_notify({"sources": {"a": BAD}})
        self.assertEqual(out, "notify_failed=false")
        self.assertTrue(any(c.startswith("issue create") for c in calls))

    def test_new_failing_source_updates_and_comments(self):
        proc, calls, out, _ = self.run_notify({"sources": {"a": BAD}}, open_issue="7", old_body="前の本文")
        self.assertEqual(out, "notify_failed=false")
        self.assertIn("issue edit 7 --body-file health_report.md", calls)
        self.assertIn("issue comment 7 --body-file health_new.md", calls)


class TestWorkflowUsesNotifyScript(unittest.TestCase):
    def test_workflow_wiring(self):
        wf = (ROOT / ".github/workflows/update.yml").read_text(encoding="utf-8")
        self.assertIn("run: bash scripts/notify_health.sh", wf)
        self.assertNotIn("health_report.md || true", wf)
        self.assertIn("notify_failed: ${{ steps.notify.outputs.notify_failed }}", wf)
        deploy = wf[wf.index("  deploy:"):]
        self.assertLess(deploy.index("actions/deploy-pages"), deploy.index("needs.update.outputs.notify_failed == 'true'"))
        # 全情報源が失敗したときに公開しない段は、知らせの段のあとに残っている
        self.assertLess(wf.index("bash scripts/notify_health.sh"), wf.index("steps.collect.outputs.all_failed == 'true'"))


if __name__ == "__main__":
    unittest.main()
