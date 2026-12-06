"""年金だけでは暮らせないとき（pages/korei/、2026-12-06）。根拠表は docs/korei.md。"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import make_korei  # noqa: E402


class TestKorei(unittest.TestCase):
    def setUp(self):
        self.m = make_korei
        self.text = make_korei.render()["index.html"]

    def section(self, sid):
        t = self.text
        start = t.index(f'id="{sid}"')
        return t[start:t.index("</section>", start)]

    def test_files_match_generator(self):
        f = ROOT / "pages" / "korei" / "index.html"
        self.assertEqual(f.read_text(encoding="utf-8"), self.text, "pages/korei/ が古い：python scripts/make_korei.py を実行")

    def test_head_sources_and_forbidden(self):
        base = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["base_url"]
        t = self.text
        self.assertIn(f'<link rel="canonical" href="{base}korei/">', t)
        self.assertIn("<!--survey:korei-->", t)
        self.assertIn("<!--site-menu-->", t)
        self.assertIn("専門家の監修を受けたものではありません", t)
        body = t.replace("「必ず給付金がもらえる」", "")
        for w in ("申請代行", "受給できます", "給付金がもらえます", "受け取れます。", "支給されます。", "必ず給付金が", "noindex", "localStorage", "sessionStorage", "fetch(", "XMLHttpRequest"):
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
        self.assertEqual([p for p, _ in picks], ["kyufukin", "kaigo", "sumai", "wakaranai"])
        for href, key in picks:
            self.assertEqual(href, key)
            sec = self.section(key)
            self.assertEqual(sec.count('<div class="today">'), 1, key)
            self.assertIn(f'id="say_{key}"', sec)
            self.assertLessEqual(sec.count("btn primary"), 1, key)
        self.assertIn('href="#denwa">電話や外出が難しいとき', tool)

    def test_kyufukin_conditions_and_time(self):
        """給付金は条件（世帯全員が非課税・所得の基準）・時点・請求の翌月分からを、同じ段に書く。"""
        k = self.section("kyufukin")
        for must in ("同じ世帯の全員が住民税（市町村民税）非課税", "926,500円以下", "924,100円以下", "令和8年10月時点",
                     "請求した月の翌月分から", 'href="tel:0570054092"', 'href="tel:0355392216"', "代筆"):
            self.assertIn(must, k)
        self.assertIn("当たらないことが多いと考えられます（条件から見た当サイトの判断です", self.section("sumai"))

    def test_scam_warning(self):
        self.assertIn("口座の番号を求める電話や訪問には注意", self.text)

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
        self.assertIn("pages/korei/", watch["used_by"])
        for key in ("kyufukinSeido", "kyufukinFaq", "kyufukinNenkin"):
            self.assertIn(self.m.SRC[key][1], urls, key)
        self.assertIn("korei/", [path for _, items in build.SITE_MENU for path, _ in items])  # 2026-12-06 メニューはトップと同じまとまりに分けた
        tools = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["tools"]
        tool = [t for t in tools if t["url"].endswith("/korei/")][0]
        self.assertLessEqual(len(tool["route_desc"]), 14)
        self.assertIn(tool["route_icon"], build.Site.ROUTE_ICONS)


if __name__ == "__main__":
    unittest.main()
