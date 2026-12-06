"""2026-12-06 内部レビュー（docs/review-20261206-full.md）の中・軽の指摘のうち、
/shogai/・/shigoto/・/tatenaoshi/・/sake-gamble/ で直したもの。"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class TestShogai(unittest.TestCase):
    def setUp(self):
        self.s = read("pages/shogai/index.html")

    def test_a5_01_jippi(self):
        self.assertIn("グループホームの家賃も別です", self.s)
        self.assertIn("サービスの利用料の上限（市町村民税が非課税の世帯は0円。食費や家賃などは別）", self.s)

    def test_a5_02_shuro_sentaku(self):
        self.assertIn("原則として先に<b>就労選択支援</b>", self.s)

    def test_a5_06_ip_and_b2_03_text_emergency(self):
        self.assertIn('href="tel:05036550279"', self.s)
        self.assertIn("110番アプリシステム", self.s)
        self.assertIn("Net119緊急通報システム", self.s)
        self.assertIn("前もって登録が必要", self.s)
        self.assertIn("https://www.fdma.go.jp/mission/enrichment/kyukyumusen_kinkyutuhou/net119.html", self.s)

    def test_a5_09_b2_18_techou(self):
        self.assertNotIn("都道府県などと医師です", self.s)
        self.assertIn("児童相談所か知的障害者更生相談所", self.s)
        self.assertIn("<b>診断書を頼む前に</b>", self.s)


class TestShigoto(unittest.TestCase):
    def setUp(self):
        self.s = read("pages/shigoto/index.html")

    def test_a3_05_rate_up_only_tokutei_senmon(self):
        self.assertIn("特定一般と専門実践は、修了後に資格を取って就職するなどの条件を満たすと割合が上がります（一般は上がりません", self.s)

    def test_a3_01_shien_kyufukin(self):
        self.assertIn("教育訓練支援給付金", self.s)
        self.assertIn("令和9年3月31日", self.s)

    def test_a3_02_tsuika_deadline(self):
        self.assertIn("修了したときの申請とは<b>別に申請</b>", self.s)

    def test_a3_06_previous_receipt(self):
        self.assertIn("3年以内に教育訓練給付金を受けたことがある人は、支給されません", self.s)
        self.assertIn("過去6年以内にこの給付金を受けていない", self.s)

    def test_b3_12_dv_line(self):
        kinkyu = self.s[self.s.index('id="kinkyu"'):]
        kinkyu = kinkyu[:kinkyu.index("</div>")]
        self.assertIn('href="tel:0120279889"', kinkyu)


class TestTatenaoshi(unittest.TestCase):
    def test_a7_06_denominator(self):
        s = read("pages/tatenaoshi/index.html")
        self.assertNotIn("全国の自治体の", s)
        self.assertEqual(s.count("調べた906自治体のうち"), 3)


class TestSakeGamble(unittest.TestCase):
    def setUp(self):
        self.s = read("pages/sake-gamble/index.html")

    def test_b2_20_money_links(self):
        help_ = self.s[self.s.index("function help()"):self.s.index("function help()") + 6000]
        for frag in ("../seikatsuhi/#shakkin", "../seikatsuhi/#shokuhi", "../seikatsuhi/#nerubasho"):
            self.assertIn(frag, help_)
        tip = self.s[self.s.index("money:['お金の判断も"):][:400]
        self.assertIn("../seikatsuhi/#shakkin", tip)

    def test_b2_29_no_down_arrow_on_screen_switch(self):
        self.assertNotIn("体調や身の安全が心配なとき ↓", self.s)


if __name__ == "__main__":
    unittest.main()
