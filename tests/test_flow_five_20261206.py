"""2026-12-06 5つの状況でたどる確認（docs/flow-five-cases-20261206.md）で足した次の一歩が、生成元と公開ページに残っているか。"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def page(p):
    return (ROOT / "pages" / p).read_text(encoding="utf-8")


class TestFlowFive(unittest.TestCase):
    def test_yachin_during(self):
        t = page("yachin/index.html")
        self.assertIn('["during", "支援を受けている（延長したい・収入が増えた・活動がつらい・もうすぐ終わる）"]', t)
        self.assertIn("支給の最後の月の末日までに", t)
        self.assertIn("../seikatsuhi/#shokuhi", t)
        self.assertIn("../shitsugyo/#say_kaisha_d", t)
        self.assertIn("city.shinjuku.lg.jp/fukushi/fukushi01_002056_00002.html", t)

    def test_byouki(self):
        t = page("byouki/index.html")
        self.assertIn("保険の手続きがまだで、薬が切れそうなとき", t)
        self.assertIn('href="../seikatsuhogo/#ikenai"', t)
        self.assertIn("できればメールでやりとりしたいです", t)

    def test_dv_paths(self):
        self.assertIn("暴力から避難していて、住民票を移せないとき", page("kosodate/index.html"))
        h = page("hanarete/index.html")
        self.assertIn("住民票のある町へ行くのが危ないとき", h)
        self.assertIn("「すぐ閉じる」がないものがあります", h)
        self.assertIn('href="../seikatsuhi/#shokuhi"', h)
        self.assertNotIn("<textarea", h)  # /hanarete/ の決まり：入力欄なし
        self.assertIn('href="../hanarete/"', page("seikatsuhi/index.html"))

    def test_gaikoku_and_hogo(self):
        g = page("gaikoku/index.html")
        self.assertIn("仕事をやめさせられた（先に読んでください）", g)
        self.assertIn("https://www.mhlw.go.jp/content/000592865.pdf", g)
        self.assertLess(g.index("仕事をやめさせられた（先に読んでください）"), g.index("借金の取り立てや、あやしいお金の貸し借り"))
        self.assertIn("「まだ働けるでしょう」と言われたときも、申請はできます", page("seikatsuhogo/index.html"))
        self.assertIn("今日・明日の食べ物やお金もないときは", page("shitsugyo/index.html"))


if __name__ == "__main__":
    unittest.main()


class TestFlowFiveRest(unittest.TestCase):
    """同じ日の続き：残りの抜け（退職日からの期限の日付、障害年金の不服、退職後の傷病手当金、寮、外国籍ページの長い文）。"""

    def test_yachin_leave_day_not_saved(self):
        t = page("yachin/index.html")
        self.assertIn('id="leaveDay"', t)
        self.assertIn("この日付は保存しません", t)
        self.assertNotIn("state.leaveDay", t)  # 保存する state に入れない

    def test_byouki_rest(self):
        t = page("byouki/index.html")
        self.assertIn("受けられなかった・決定に納得できないとき", t)
        self.assertIn("社会保険審査官", t)
        self.assertIn("もう辞めたあとに申請するとき", t)

    def test_gaikoku_rest(self):
        t = page("gaikoku/index.html")
        self.assertIn("会社の寮を出るように言われたとき", t)
        self.assertIn('href="tel:0120531401"', t)
        self.assertNotIn("タブレットを使って韓国語・ポルトガル語", t)
