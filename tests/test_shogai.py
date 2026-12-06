"""障害や難病があって、仕事や暮らしに困ったとき（pages/shogai/、2026-12-06）。根拠表は docs/shogai.md。"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import make_shogai  # noqa: E402


class TestShogai(unittest.TestCase):
    def setUp(self):
        self.m = make_shogai
        self.text = make_shogai.render()["index.html"]

    def section(self, sid):
        t = self.text
        start = t.index(f'id="{sid}"')
        return t[start:t.index("</section>", start)]

    def test_files_match_generator(self):
        f = ROOT / "pages" / "shogai" / "index.html"
        self.assertEqual(f.read_text(encoding="utf-8"), self.text, "pages/shogai/ が古い：python scripts/make_shogai.py を実行")

    def test_head_sources_and_forbidden(self):
        base = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["base_url"]
        t = self.text
        self.assertIn(f'<link rel="canonical" href="{base}shogai/">', t)
        self.assertIn("<!--survey:shogai-->", t)
        self.assertIn("<!--site-menu-->", t)
        self.assertIn("専門家の監修を受けたものではありません", t)
        self.assertNotIn("{up}", t)
        for w in ("申請代行", "受給できます", "受け取れます。", "支給されます。", "noindex", "localStorage", "sessionStorage", "fetch(", "XMLHttpRequest"):
            self.assertNotIn(w, t, w)
        self.assertNotRegex(t, r'<(script|img|iframe)[^>]+src=')
        self.assertLess(t.index('id="kinkyu"'), t.index('<main id="main"'))
        for _, url, checked in self.m.SRC.values():
            self.assertTrue(url.startswith("https://"))
            self.assertRegex(checked, r"^\d{4}-\d{2}-\d{2}$")

    def test_choices_and_sections(self):
        t = self.text
        tool = t[t.index('id="tool"'):t.index("</section>", t.index('id="tool"'))]
        picks = re.findall(r'<a href="#(\w+)" data-pick="(\w+)">', tool)
        self.assertEqual([p for p, _ in picks], ["madoguchi", "techou", "hataraku", "kurashi", "okane"])
        for href, key in picks:
            self.assertEqual(href, key)
            sec = self.section(key)
            self.assertEqual(sec.count('<div class="today">'), 1, key)
            self.assertIn(f'id="say_{key}"', sec)
            self.assertLessEqual(sec.count("btn primary"), 1, key)
        kinkyu = t[t.index('id="kinkyu"'):t.index('<main id="main"')]
        for must in ('href="tel:110"', 'href="tel:119"', 'href="tel:0120279338"', 'href="tel:0120279889"'):
            self.assertIn(must, kinkyu)

    def test_no_overlap_with_byouki(self):
        """障害年金・医療費は /byouki/ に任せ、ここでは書き直さない（請求の時期などを書かない）。"""
        o = self.section("okane")
        self.assertIn('href="../byouki/#nagaku"', o)
        self.assertIn('href="../byouki/#iryouhi"', o)
        for w in ("1年6か月", "初診日", "65歳の誕生日"):
            self.assertNotIn(w, self.text, w)

    def test_facts_as_checked(self):
        k = self.section("kurashi")
        for must in ("0円", "9,300円", "37,200円", "本人と配偶者"):
            self.assertIn(must, k)
        h = self.section("hataraku")
        for must in ("手帳の有無は問いません", "340か所、令和8年4月1日現在", "24か月", "雇用契約を結ばずに", "3年間"):
            self.assertIn(must, h)
        self.assertIn("376", self.section("techou"))
        self.assertIn("働くことは、支援を受ける条件ではありません", h)

    def test_internal_links_exist(self):
        for path, frag in set(re.findall(r'href="\.\./([^"#]*)(#[^"]*)?"', self.text)):
            if path == "" or path.startswith("assets/") or path == "news.html":  # news.html は build.py が作る
                continue
            f = ROOT / "pages" / path / "index.html" if path.endswith("/") else ROOT / "pages" / path
            self.assertTrue(f.exists(), path)
            if frag:
                self.assertIn(f'id="{frag[1:]}"', f.read_text(encoding="utf-8"), path + frag)

    def test_watched_and_listed(self):
        import build
        watch = json.loads((ROOT / "config" / "watch.json").read_text(encoding="utf-8"))
        urls = {p["url"] for p in watch["pages"]}
        self.assertIn("pages/shogai/", watch["used_by"])
        for key in ("techou", "nanbyou", "hutan", "shuroukei", "nakapotsu"):
            self.assertIn(self.m.SRC[key][1], urls, key)
        self.assertIn("shogai/", [path for _, items in build.SITE_MENU for path, _ in items])  # 2026-12-06 メニューはトップと同じまとまりに分けた
        tools = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["tools"]
        tool = [t for t in tools if t["url"].endswith("/shogai/")][0]
        self.assertLessEqual(len(tool["route_desc"]), 14)
        self.assertIn(tool["route_icon"], build.Site.ROUTE_ICONS)


if __name__ == "__main__":
    unittest.main()
