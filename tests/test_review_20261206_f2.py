"""2026-12-06 内部レビュー（docs/review-20261206-full.md）の中・軽の指摘のうち、
子育て・年金・若い人・外国籍・暴力から離れたあとの5ページで直したものが、公開する元に入っていること。"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def page(name):
    return (ROOT / "pages" / name / "index.html").read_text(encoding="utf-8")


def kinkyu(t):
    i = t.index('id="kinkyu"')
    return t[i:t.index("</div>", i)]


class TestReviewFull20261206F2(unittest.TestCase):
    def test_hanarete(self):
        h = page("hanarete")
        self.assertIn("医療費のお知らせ（医療費通知）", h)          # C-03
        self.assertIn("スマホの発信履歴に残ります", h)              # B2-05
        self.assertIn("本籍地の市区町村にも申し出られます", h)      # A7-3
        self.assertNotIn("暴力だけでなく、自由・名誉・財産", h)      # A7-4
        self.assertIn("プラス相談箱", h)                            # A7-7
        self.assertIn("毎週日曜15時〜21時", h)
        self.assertIn('tel:05036550279', kinkyu(h))                  # B2-28

    def test_kosodate(self):
        k = page("kosodate")
        self.assertIn('href="tel:189"', kinkyu(k))                   # C-05
        self.assertIn("親子のための相談LINE", kinkyu(k))
        self.assertIn("前の市区町村に届けた転出予定日の翌日から15日以内", k)             # A6-02
        self.assertIn("児童手当を私が受け取る手続き", k)
        self.assertIn("生計を同じくしていない子ども", k)             # A6-07
        self.assertNotIn("生計が別になった", k)
        y = k[k.index('id="youikuhi"'):]
        self.assertLess(y.index("tel:0339804108"), y.index("tel:0120965419"))  # B2-27
        self.assertIn("高校生の子どものとき", k)                     # B2-16

    def test_korei(self):
        k = page("korei")
        self.assertIn("年金やお金を勝手に使われるとき", kinkyu(k))   # A6-04
        self.assertIn("3か月以内に請求すれば", k)                    # A6-06
        self.assertIn("<dt>いつの分から</dt>", k)
        w = k[k.index('id="wakaranai"'):]
        self.assertIn("地域包括支援センターの探し方", w)            # B2-21

    def test_wakamono(self):
        w = page("wakamono")
        self.assertIn("発信履歴に残ります", kinkyu(w))               # C-06 / B2-09
        self.assertIn("閲覧履歴に残ることがあります", w)
        self.assertIn("施設へ入所するなどして避難した", w)            # A6-03
        self.assertNotIn("児童養護施設などにいた人", w)               # A6-08
        self.assertIn("高校生のとき", w)                              # B2-08
        self.assertNotIn("こども家庭庁の案内）か", w)                 # B2-30
        self.assertIn('tel:05036550279', kinkyu(w))                   # B2-28

    def test_gaikoku(self):
        g = page("gaikoku")
        self.assertNotIn("27の言葉", g)                               # A7-1
        self.assertIn("電話のお金はかかります", g)                    # A7-2
        self.assertIn("seikatsuhi/#nerubasho", kinkyu(g))             # B2-12
        self.assertIn("<b>14日以内</b>に出入国在留管理庁に届け出ます", g)  # B2-13
        self.assertIn("在留カードがない", g)                          # B2-14
        self.assertEqual(len(re.findall(r"tel:05036550279", g)), 2)   # B2-28


if __name__ == "__main__":
    unittest.main()
