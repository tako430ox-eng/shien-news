"""2026-12-06 外部レビュー「サイトレビューと改善事項」（基準 bc1fffd）R1〜R4・F1〜F3 の反映。記録は docs/review-20261206-site.md。"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "pages"


def html(path):
    return (PAGES / path / "index.html").read_text(encoding="utf-8")


def section(t, sid, end="</section>"):
    s = t.index(f'id="{sid}"')
    return t[s:t.index(end, s)]


class TestSeidoR1toR4(unittest.TestCase):
    def test_r1_rousai_by_cause_not_time(self):
        t = section(html("byouki"), "kyugyo")
        self.assertNotIn("仕事中・通勤中の病気やけがは、傷病手当金ではなく労災保険の対象です", t)
        self.assertNotIn("仕事中・通勤中の病気やけが：", t)
        self.assertIn("仕事中に起きたというだけでは決まりません", t)
        self.assertIn("仕事との関係が分からないとき", t)

    def test_r2_shougai_nenkin_adjustment(self):
        t = html("byouki")
        for sid in ("kyugyo", "nagaku"):
            s = section(t, sid)
            self.assertIn("差額だけ", s, sid)
            self.assertIn("<b>返す</b>", s, sid)
            self.assertIn("障害基礎年金だけ", s, sid)
        self.assertNotIn("併給できません", t)

    def test_r3_foreign_not_shinsaseikyu_but_options(self):
        t = html("seikatsuhogo")
        g = t[t.index('<details class="more" id="gaikoku">'):]
        g = g[:g.index("</details>")]
        self.assertIn("審査請求の対象にならない扱い", g)
        for must in ("理由を福祉事務所に聞いて", "法テラス", 'href="../gaikoku/"'):
            self.assertIn(must, g)
        self.assertIn('href="#gaikoku"', section(t, "tomatta"))
        self.assertIn("00ta8829", t)
        self.assertIn("seikatsuhogo/#gaikoku", html("sasaeru/seikatsuhogo"))

    def test_r4_houterasu_deduction(self):
        t = section(html("hanarete"), "houritsu")
        self.assertIn("1年以内に払うことになる費用", t)
        self.assertIn("差し引いた額が300万円以下なら無料", t)
        self.assertIn("<b>資力に関わらず</b>", t)


class TestKeiroF1toF3(unittest.TestCase):
    def test_f1_text_route_in_denwa(self):
        for p in ("korei", "shogai", "gaikoku"):
            t = html(p)
            d = t[t.index('id="denwa"><summary><h2>'):]
            d = d[:d.index("</ul>")]
            self.assertIn("頼める人もいないとき", d, p)
            self.assertIn("https://comarigoto.jp/", d, p)
        for p in ("korei", "shogai"):
            d = html(p)
            d = d[d.index('id="denwa"><summary><h2>'):]
            self.assertIn("0120-773-776", d[:d.index("</ul>")], p)
            self.assertIn("sumakoma.mhlw.go.jp", d[:d.index("</ul>")], p)
        g = html("gaikoku")
        g = g[g.index('id="denwa"><summary><h2>'):]
        self.assertIn("comarigoto.jp/language.html", g[:g.index("</ul>")])
        self.assertIn("受付時間は、案内に書かれていません", g[:g.index("</ul>")])

    def test_f2_shogai_main_button_is_hellowork(self):
        h = section(html("shogai"), "hataraku")
        m = re.search(r'<a class="btn primary" href="([^"]+)"[^>]*>([^<]+)</a>', h)
        self.assertIn("koyou/hellowork.html", m.group(1))
        self.assertIn("ハローワーク", m.group(2))
        self.assertNotIn("byouki/#nagaku", h)
        self.assertIn("障害者就業・生活支援センターの一覧", h)

    def test_f3_wakamono_unsure_school(self):
        t = section(html("wakamono"), "gakuhi")
        self.assertIn("どの制度の対象か分からないとき", t)
        self.assertIn("今の学校で使える学費の支援", t)


if __name__ == "__main__":
    unittest.main()
