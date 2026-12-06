"""2026-12-06 内部レビュー（docs/review-20261206-full.md）の中・軽の指摘のうち、家賃・失業・生活費・生活保護・病気の5ページで直したもの。"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class TestReviewFull20261206F1(unittest.TestCase):
    def test_b1_01_say_apply_for_seikatsuhogo(self):
        self.assertIn("「今日困っています。生活保護を申請したいです」", read("pages/shitsugyo/index.html"))
        b = read("pages/byouki/index.html")
        self.assertNotIn("生活保護の相談をしたいです", b)
        self.assertEqual(b.count("生活保護を申請したいです"), 2)

    def test_b1_03_tomatta_links_madoguchi(self):
        s = read("pages/seikatsuhogo/index.html")
        t = s[s.index('<h2 id="tomatta-h">'):]
        self.assertIn('href="#madoguchi"', t[:400])

    def test_b1_04_after_application_goes_to_seikatsuhogo(self):
        for rel in ("pages/seikatsuhi/index.html", "pages/shitsugyo/index.html"):
            s = read(rel)
            self.assertIn('href="../seikatsuhogo/#tomatta"', s, rel)
            self.assertNotIn("生活保護や住居確保給付金の申請のあとで止まったときは", s, rel)

    def test_b1_05_corner_link_in_notyet(self):
        s = read("pages/shitsugyo/index.html")
        sec = s[s.index('<h2 id="notyet">'):s.index('<h2 id="money">')]
        self.assertIn("https://www.mhlw.go.jp/general/seido/chihou/kaiketu/soudan.html", sec)

    def test_b1_07_yachin_sick_step(self):
        y = read("pages/yachin/index.html")
        self.assertIn('if (has("reason", "sick")) {', y)
        self.assertIn('<a href="../byouki/">病気やけがで働けないとき', y)

    def test_b1_08_next_steps_links(self):
        for rel in ("pages/yachin/index.html", "pages/shitsugyo/index.html", "pages/seikatsuhi/index.html",
                    "pages/seikatsuhogo/index.html", "pages/byouki/index.html"):
            s = read(rel)
            self.assertIn('href="../tatenaoshi/"', s, rel)
            self.assertIn('href="../shigoto/"', s, rel)

    def test_b1_09_byouki_8008(self):
        s = read("pages/byouki/index.html")
        k = s[s.index('id="kinkyu"'):s.index('<main')]
        self.assertIn('href="tel:%238008"', k)

    def test_b1_10_noscript_hides_exit_help(self):
        y = read("pages/yachin/index.html")
        ns = y[y.index("<noscript>"):y.index("</noscript>")]
        self.assertIn("#exitHelp { display: none; }", ns)

    def test_b1_13_no_dougu_link_text(self):
        self.assertNotIn("家賃が払えないときの道具", read("pages/shitsugyo/index.html"))

    def test_a4_seikatsuhogo_law_link_and_notice(self):
        s = read("pages/seikatsuhogo/index.html")
        self.assertIn("https://www.mhlw.go.jp/web/t_doc?dataId=82048000&amp;dataType=0", s)
        self.assertNotIn("japaneselawtranslation", s)
        self.assertIn("理由を書いた書面で知らされると、法律に書かれています（生活保護法第24条）", s)
        self.assertNotIn("japaneselawtranslation", read("pages/yachin/index.html"))

    def test_a5_byouki_wording(self):
        s = read("pages/byouki/index.html")
        self.assertIn("令和7年度末の予定を含めて41地域", s)
        self.assertIn("治療が長く続く人（「重度かつ継続」）", s)
        self.assertIn("月曜が祝日のときは、次の平日が19時まで", s)
        self.assertNotIn("年金事務所での相談は予約制です", s)
        self.assertNotIn("としています（厚生労働省）。</p>", s.split("1年の上限")[1][:80])

    def test_a3_04_menjo_screening(self):
        s = read("pages/seikatsuhi/index.html")
        self.assertIn("世帯主と配偶者の所得も審査", s)
        self.assertIn("納付猶予は50歳未満", s)

    def test_a2_1_kaijo(self):
        s = read("pages/shitsugyo/index.html")
        self.assertIn("給付制限が解除され", s)
        self.assertIn("https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/0000160564_00045.html", s)

    def test_c07_c10_yachin_privacy(self):
        y = read("pages/yachin/index.html")
        self.assertIn('<meta name="referrer" content="no-referrer">', y)
        self.assertIn("(needDv() ? '<p class=\"small\">Google にログインしていると", y)

    def test_a1_yachin_tenkyo_and_appeal(self):
        y = read("pages/yachin/index.html")
        self.assertNotIn("敷金、前家賃、家具・家電の購入は対象外です。", y)
        self.assertIn("たとえば浜松市は", y)
        self.assertIn("決定した機関によって申し立て先が違うことがあるので", y)


if __name__ == "__main__":
    unittest.main()
