"""子育て中・ひとり親で生活が苦しいときのページ（pages/kosodate/、2026-12-06）。根拠表は docs/kosodate.md。"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import make_kosodate  # noqa: E402


class TestKosodate(unittest.TestCase):
    def setUp(self):
        self.m = make_kosodate
        self.text = make_kosodate.render()["index.html"]

    def section(self, sid):
        t = self.text
        start = t.index(f'id="{sid}"')
        return t[start:t.index("</section>", start)]

    def test_files_match_generator(self):
        f = ROOT / "pages" / "kosodate" / "index.html"
        self.assertEqual(f.read_text(encoding="utf-8"), self.text, "pages/kosodate/ が古い：python scripts/make_kosodate.py を実行")

    def test_head_sources_and_forbidden(self):
        base = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["base_url"]
        t = self.text
        self.assertIn(f'<link rel="canonical" href="{base}kosodate/">', t)
        self.assertIn("<!--survey:kosodate-->", t)
        self.assertIn("<!--site-menu-->", t)
        self.assertIn("専門家の監修を受けたものではありません", t)
        body = t.replace("「必ず手当がもらえる」", "")
        for w in ("申請代行", "受給できます", "もらえます", "支給されます。", "必ず手当", "noindex", "localStorage", "sessionStorage", "fetch(", "XMLHttpRequest"):
            self.assertNotIn(w, body, w)
        self.assertNotRegex(t, r'<(script|img|iframe)[^>]+src=')
        self.assertLess(t.index('id="kinkyu"'), t.index('<main id="main"'))
        for _, url, checked in self.m.SRC.values():
            self.assertTrue(url.startswith("https://"))
            self.assertRegex(checked, r"^\d{4}-\d{2}-\d{2}$")

    def test_choices_and_sections(self):
        t = self.text
        tool = t[t.index('id="tool"'):t.index("</section>", t.index('id="tool"'))]
        picks = re.findall(r'<a href="#(\w+)" data-pick="(\w+)">', tool)
        self.assertEqual([p for p, _ in picks], ["hitorioya", "gakko", "youikuhi", "hataraku", "seikatsu"])
        for href, key in picks:
            self.assertEqual(href, key)
            sec = self.section(key)
            self.assertEqual(sec.count('<div class="today">'), 1, key)
            self.assertIn(f'id="say_{key}"', sec)
            self.assertLessEqual(sec.count("btn primary"), 1, key)
        self.assertIn('href="#denwa">電話や外出が難しいとき', tool)

    def test_amounts_have_time_and_conditions(self):
        """手当の額は時点（令和8年4月からの見込額）と所得の制限を同じ所に書く。就学援助は市区町村で基準が違うと書く。"""
        h = self.section("hitorioya")
        self.assertIn("令和8年4月からの見込額", h)
        self.assertIn("48,050円", h)
        self.assertIn("所得による制限があります", h)
        self.assertIn("窓口の審査で決まります", h)
        g = self.section("gakko")
        self.assertIn("認める基準は市区町村ごとに違います", g)
        k = self.section("hataraku")
        self.assertIn("条件があります", k)

    def test_youikuhi_center_details(self):
        y = self.section("youikuhi")
        for must in ('href="tel:0120965419"', "携帯電話からは使えません", 'href="tel:0339804108"', "日曜・振替休日は休み", "弁護士ではない"):
            self.assertIn(must, y)

    def test_say_only_chosen_situation(self):
        say = lambda sid: re.search(rf'<p id="say_{sid}">(.*?)</p>', self.text).group(1)
        self.assertNotIn("養育費", say("hitorioya"))
        self.assertNotIn("離婚", say("gakko"))
        for sid in ("gakko", "youikuhi", "hataraku", "seikatsu"):
            self.assertNotIn("ひとりで", say(sid), sid)

    def test_internal_links_exist(self):
        for path, frag in set(re.findall(r'href="\.\./([^"#]*)(#[^"]*)?"', self.text)):
            if path == "" or path.startswith("assets/") or path == "news.html":  # news.html は build.py が作る
                continue
            f = ROOT / "pages" / path / "index.html" if path.endswith("/") else ROOT / "pages" / path
            self.assertTrue(f.exists(), path)
            if frag:
                self.assertIn(f'id="{frag[1:]}"', f.read_text(encoding="utf-8"), path + frag)

    def test_child_allowance_move_and_separation(self):
        n = self.text.split("<h4>児童手当の受け取り</h4>", 1)[1].split("</li>", 1)[0]
        self.assertIn("前の市区町村に届けた転出予定日の翌日から15日以内", n)
        self.assertNotIn("転入した日の翌日から15日以内", self.text)
        self.assertRegex(n, r"離婚の話し合いなどで父母が別居|父母が離婚の話し合いなどで別居")
        self.assertIn("単身赴任などで一時的に別居", n)
        self.assertIn("主に子どもの生活費を支えている人", n)
        self.assertIn("住民票を移せないとき", n)

    def test_ongoing_allowance_route_from_safety_guide(self):
        other = (ROOT / "pages" / "hanarete" / "index.html").read_text(encoding="utf-8")
        okane = other.split('id="okane"', 1)[1].split("</section>", 1)[0]
        self.assertIn('href="../kosodate/#hitorioya"', okane)
        self.assertIn('href="../kosodate/#teate-koshin"', okane)
        self.assertIn("案内の郵便が安全に受け取れない", okane)
        renewal = self.text.split('id="teate-koshin"', 1)[1].split("</section>", 1)[0]
        self.assertIn("住民票と違う市区町村で受けている人", renewal)
        self.assertIn("案内の受け取り方", renewal)
        self.assertIn("役所から届く案内の封筒を、開けて確かめてください", renewal)

    def test_watched_and_listed(self):
        import build
        watch = json.loads((ROOT / "config" / "watch.json").read_text(encoding="utf-8"))
        urls = {p["url"] for p in watch["pages"]}
        self.assertIn("pages/kosodate/", watch["used_by"])
        for key in ("fuyou", "fuyouGaiyo", "center", "centerList", "kunren", "youikuhi", "youikuhiCfa", "shugaku", "portal", "jidouteMove", "jidouteSeparate"):
            self.assertIn(self.m.SRC[key][1], urls, key)
        self.assertIn("kosodate/", [path for _, items in build.SITE_MENU for path, _ in items])  # 2026-12-06 メニューはトップと同じまとまりに分けた
        tools = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["tools"]
        tool = [t for t in tools if t["url"].endswith("/kosodate/")][0]
        self.assertLessEqual(len(tool["route_desc"]), 14)
        self.assertIn(tool["route_icon"], build.Site.ROUTE_ICONS)


    def test_high_school_20261206(self):
        """高校生の子の学費（12/6 内部レビュー B2-16）。"""
        t = self.text
        g = t[t.index('id="gakko"'):t.index("</section>", t.index('id="gakko"'))]
        for must in ("高等学校等就学支援金", "所得の制限がなく", "高校生等奨学給付金", "7月1日", "令和8年度からは住民税がかかる世帯でも", "7月2日以降は月割り", "締め切りではありません", "国籍・在留資格"):
            self.assertIn(must, g)


if __name__ == "__main__":
    unittest.main()
