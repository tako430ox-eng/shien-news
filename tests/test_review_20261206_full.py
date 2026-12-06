"""2026-12-06 内部レビュー（docs/review-20261206-full.md）で直した重大4件の文が、公開する元に入っていること。
「すぐ閉じる」→「戻る」の動きは tests/multitab.browser.cjs の C-01 で本物のブラウザで確かめる。"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class TestReviewFull20261206(unittest.TestCase):
    def test_c01_same_page_links_do_not_add_history(self):
        for rel in ("pages/hanarete/index.html", "pages/yachin/index.html", "scripts/make_hanarete.py"):
            s = read(rel)
            self.assertIn("内部レビュー C-01", s, rel)
            self.assertIn("history.replaceState(history.state", s, rel)

    def test_c02_dv_and_fuyo_shokai(self):
        h = read("pages/hanarete/index.html")
        self.assertIn("相手に連絡や問い合わせをされると危ないこと", h)
        self.assertNotIn("暴力のことを話すかどうかは、あなたが決めてかまいません", h.split("seikatsuhogo/#shinzoku")[0][-400:])
        self.assertIn("https://www.mhlw.go.jp/content/000746078.pdf", h)
        s = read("pages/seikatsuhogo/index.html")
        self.assertIn("夫婦や親子の間でも問い合わせを控える取り扱い", s)
        self.assertIn("相手に連絡されると危ないことは伝えてください", s)

    def test_b2_02_sake_gamble_urgent_has_110_and_dv(self):
        s = read("pages/sake-gamble/index.html")
        urgent = s[s.index("function urgent()"):s.index("function urgent()") + 4000]
        self.assertIn('href="tel:110"', urgent)
        self.assertIn('href="tel:0120279889"', urgent)

    def test_a6_01_korei_nontaxable_pensions(self):
        self.assertIn("遺族年金・障害年金など税のかからない年金は、この合計に入れません", read("pages/korei/index.html"))


if __name__ == "__main__":
    unittest.main()
