"""2026-11-30 外部レビューの指摘 4・5・6（更新・見張り・知らせ方）を確かめる。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import health_report  # noqa: E402
import watch  # noqa: E402


def src(name, url, failures):
    return {"name": name, "url": url, "failures": failures, "last_error": "404"}


class TestHealthIssueNotice(unittest.TestCase):
    """指摘 6：開いている Issue があっても、別の情報源の新しい障害を知らせる。"""

    A = src("厚生労働省", "https://a.example/", 3)
    B = src("こども家庭庁", "https://b.example/", 3)

    def test_new_source_joins_open_issue(self):
        old = health_report.report([self.A])
        bad = [{**self.A, "failures": 4}, self.B]
        notice = health_report.new_notice(bad, old)
        self.assertIn("こども家庭庁", notice)
        self.assertNotIn("厚生労働省", notice)  # 前から載っている A は知らせ直さない
        self.assertIn("こども家庭庁", health_report.report(bad))  # 本文も今の状態にする

    def test_no_notice_when_nothing_new(self):
        old = health_report.report([self.A, self.B])
        self.assertEqual(health_report.new_notice([{**self.A, "failures": 9}], old), "")  # A が続き、B が直った

    def test_source_failing_again_after_recovery_is_new(self):
        old = "今は、3回以上つづけて取れていない情報源はありません"
        self.assertIn("厚生労働省", health_report.new_notice([self.A], old))

    def test_cli_writes_nothing_when_healthy(self):
        out = subprocess.run([sys.executable, str(ROOT / "scripts/health_report.py")], capture_output=True, text=True,
                             encoding="utf-8", check=True).stdout
        health = json.loads((ROOT / "data/health.json").read_text(encoding="utf-8"))
        self.assertEqual(bool(out), any(h.get("failures", 0) >= 3 for h in health["sources"].values()))


class TestWatchBudget(unittest.TestCase):
    """指摘 5：時間の上限の前に止まり、見られなかったページを報告に書く。そのページの基準には触らない。"""

    def test_stops_before_job_limit_and_reports_unchecked_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            pages = [{"url": f"https://example.go.jp/{i}", "what": f"ページ{i}"} for i in range(5)]
            (tmp / "w.json").write_text(json.dumps({"used_by": "test", "ignore": [], "pages": pages}, ensure_ascii=False), encoding="utf-8")
            old = {"pages": {pages[4]["url"]: {"checked": "前回", "snapshot": {"keep": True}}}}
            (tmp / "s.json").write_text(json.dumps(old), encoding="utf-8")
            ticks = iter(range(0, 10000, 100))  # 1回聞くごとに100秒進む時計
            with patch.dict(os.environ, {"SHIEN_SLEEP": "0"}), \
                    patch.object(watch, "fetch", side_effect=RuntimeError("timed out")):
                changes = watch.run(tmp / "w.json", tmp / "s.json", tmp / "r.md", budget=250, clock=lambda: next(ticks))
            skipped = [c for c in changes if c["type"] == "not_checked"]
            self.assertEqual(len(skipped), 1)
            self.assertEqual([p["url"] for p in skipped[0]["pages"]], [p["url"] for p in pages[2:]])
            report = (tmp / "r.md").read_text(encoding="utf-8")
            self.assertIn("今回確かめていません", report)
            self.assertIn("https://example.go.jp/4", report)
            state = json.loads((tmp / "s.json").read_text(encoding="utf-8"))
            self.assertEqual(state["pages"][pages[4]["url"]], old["pages"][pages[4]["url"]])  # 見ていないページの基準はそのまま
            self.assertIn("unreachable_since", state["pages"][pages[0]["url"]])

    def test_known_403_pages_are_quiet_only_while_403(self):
        """2026-12-21：見張りから毎回 403 のページ（blocked_403）は、403 のあいだだけ知らせない。404 などは知らせる。"""
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            pages = [{"url": "https://example.go.jp/a", "what": "断られるページ", "blocked_403": "理由"},
                     {"url": "https://example.go.jp/b", "what": "ふつうのページ"}]
            (tmp / "w.json").write_text(json.dumps({"pages": pages}), encoding="utf-8")
            for err, expect in (("HTTP Error 403: Forbidden", ["https://example.go.jp/b"]),
                                ("HTTP Error 404: Not Found", ["https://example.go.jp/a", "https://example.go.jp/b"])):
                with patch.dict(os.environ, {"SHIEN_SLEEP": "0"}), \
                        patch.object(watch, "fetch", side_effect=RuntimeError("取得できませんでした: x: " + err)):
                    changes = watch.run(tmp / "w.json", tmp / "s.json", tmp / "r.md")
                self.assertEqual([c["url"] for c in changes if c["type"] == "unreachable"], expect)
            state = json.loads((tmp / "s.json").read_text(encoding="utf-8"))
            self.assertIn("unreachable_since", state["pages"]["https://example.go.jp/a"])  # 読めていないことは状態に残す

    def test_default_budget_leaves_room_before_the_job_limit(self):
        wf = (ROOT / ".github/workflows/watch.yml").read_text(encoding="utf-8")
        self.assertIn("timeout-minutes: 30", wf)
        self.assertLessEqual(watch.DEFAULT_BUDGET + 70, 27 * 60)  # 最後の1ページ（最長約65秒）と準備・Issue の時間を残す
        self.assertIn("needs.watch.result != 'success'", wf)  # 見張りが止まったときの知らせ


class TestUpdateRetestsPublishedTree(unittest.TestCase):
    """指摘 4：保存のあとの作業ツリーで、公開の前にもう一度テストする。"""

    def test_retest_runs_after_save_and_before_build(self):
        wf = (ROOT / ".github/workflows/update.yml").read_text(encoding="utf-8")
        save = wf.index("bash scripts/update_and_save.sh")
        retest = wf.index("公開する作業ツリーで、もう一度テスト")
        build = wf.index("python scripts/build.py --out site")
        self.assertLess(save, retest)
        self.assertLess(retest, build)
        block = wf[retest:build]
        self.assertIn("node --test tests/test_yachin.cjs tests/test_shitsugyo.cjs", block)
        self.assertIn("python -m unittest discover -s tests", block)


if __name__ == "__main__":
    unittest.main()
