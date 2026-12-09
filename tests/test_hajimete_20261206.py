"""初めての人向けの案内ページ（2026-12-06 コタローさんの依頼「初見の人に向けてこのサイトを解説する案内文を作ってください」）。

pages/hajimete.html は手で書いた静的ページなので、入口が増えたり名前が変わったりしたときに取り残されないよう、
トップの入口（config/site.json の tools と Site.ROUTE_GROUPS）とのずれをここで知らせる。
"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402

PAGE = ROOT / "pages" / "hajimete.html"


class TestHajimete(unittest.TestCase):
    def setUp(self):
        self.html = PAGE.read_text(encoding="utf-8")
        cfg = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))
        self.title = {t["url"].rstrip("/").rsplit("/", 1)[-1]: t.get("route_title") or t["guide_title"] for t in cfg["tools"]}

    def test_lists_every_route_in_top_order_with_top_name(self):
        got = re.findall(r'<li><a href="([a-z-]+)/">([^<]+)</a></li>', self.html)
        want = [(s, self.title[s]) for _, _, slugs in build.Site.ROUTE_GROUPS for s in slugs if s in self.title]
        self.assertEqual(got, want)
        for heading, _, _ in build.Site.ROUTE_GROUPS:
            if heading:
                self.assertIn(f"<h3>{heading}</h3>", self.html)

    def test_linked_from_top_menu_and_unei(self):
        self.assertIn(("hajimete.html", "はじめての方へ"), [i for _, items in build.SITE_MENU for i in items])
        src = (ROOT / "scripts" / "build.py").read_text(encoding="utf-8")
        self.assertIn('<a href="hajimete.html">はじめての方へ</a></p>', src)
        unei = (ROOT / "pages" / "unei.html").read_text(encoding="utf-8")
        self.assertIn('href="hajimete.html"', unei)
        self.assertIn('<h2 id="nyuryoku">', unei)

    def test_promises_match_unei(self):
        unei = (ROOT / "pages" / "unei.html").read_text(encoding="utf-8")
        # 運営者ページにある約束だけを書く（食い違わないように）
        # 2026-12-09：解析と広告の文は、数える仕組みの有無で入れ替わる（目印 <!--count:…-->。tests/test_count_20261209.py が確かめる）
        for phrase in ["<!--count:unei-->", "3つのページ", "閲覧履歴", "コタロー", "代わりに"]:
            self.assertIn(phrase, unei, phrase)
        for phrase in ["<!--count:short-->", "運営者へ送る機能はありません", "3つのページ", "閲覧履歴", "コタロー", "代わりに", "110", "119"]:
            self.assertIn(phrase, self.html, phrase)
        self.assertNotIn("非常口", self.html)
        self.assertIn("<!--site-menu-->", self.html)


if __name__ == "__main__":
    unittest.main()
