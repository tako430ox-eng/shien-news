"""2026-12-05 生活再建の流れ（失業＋家賃＋生活費）の中断箇所を補った変更の検査。記録は docs/flow-20261205.md。"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


class TestFlow20261205(unittest.TestCase):
    def test_rent_page_leads_to_job_loss_tool_anchor_that_exists(self):
        yachin = read("pages/yachin/index.html")
        self.assertIn('href="../shitsugyo/#tool"', yachin)
        self.assertIn('id="tool"', read("pages/shitsugyo/index.html"))
        # 期限の根拠を出典に載せた
        for url in ("https://www.nenkin.go.jp/service/kokunen/kanyu/20140710-04.html",
                    "https://www.kyoukaikenpo.or.jp/benefit/voluntary_continuation/",
                    "https://www.mhlw.go.jp/stf/newpage_21539.html"):
            self.assertIn(url, yachin)

    def test_job_loss_page_covers_not_yet_consulted_and_redirected(self):
        s = read("pages/shitsugyo/index.html")
        tomatta = s[s.index('id="tomatta"'):s.index('id="say"')]
        self.assertIn("まだ相談できていない・電話や外出が難しい", tomatta)
        self.assertIn("別の窓口を案内された", tomatta)
        self.assertIn('href="../sasaeru/denwa/"', tomatta)
        self.assertIn("https://sumakoma.mhlw.go.jp/first-time_users/", tomatta)
        # すまこま。の返事の時期を約束しない
        self.assertIn("返事がいつ来るかは案内に書かれていません", tomatta)
        money = s[s.index('id="money"'):s.index('id="tomatta"')]
        self.assertIn('href="../seikatsuhi/"', money)
        # 生活費の相談の項目から、家賃と生活費のページへ行ける（画面のスクリプトの中）
        self.assertRegex(s, r'jiritsu: \[\["#say_jiritsu_d", "電話で言う文"\], \["\.\./yachin/", [^\]]+\], \["\.\./seikatsuhi/", [^\]]+\]\]')

    def test_living_cost_page_does_not_defer_retirement_deadlines(self):
        s = read("pages/seikatsuhi/index.html")
        self.assertRegex(s, r"14日・20日の期限があるので、生活費の相談と並行して")

    def test_new_internal_links_resolve(self):
        for rel in ("pages/sasaeru/denwa/index.html", "pages/seikatsuhi/index.html", "pages/shitsugyo/index.html"):
            self.assertTrue((ROOT / rel).exists(), rel)


if __name__ == "__main__":
    unittest.main()
