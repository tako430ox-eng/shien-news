"""上部メニューの並びと名前が、トップの入口とそろっているか（2026-12-06 コタローさんの依頼「このメニューの欄も整理整頓してください」）。

メニュー（scripts/build.py の SITE_MENU）は、トップの3つのまとまり（Site.ROUTE_GROUPS）と同じ順・同じまとまりで、
名前はトップの入口と同じ短い名前（config/site.json の route_title）にする。新しいページを足したのに片方だけ直すと、ここで知らせる。
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402


class TestMenuMatchesTop(unittest.TestCase):
    def setUp(self):
        cfg = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))
        self.title = {t["url"].rstrip("/").rsplit("/", 1)[-1]: t.get("route_title") or t["guide_title"] for t in cfg["tools"]}

    def test_groups_and_order_match_top(self):
        menu = build.SITE_MENU
        self.assertEqual(len(menu), len(build.Site.ROUTE_GROUPS) + 1)  # 最後は「新着とこのサイト」
        for (heading, _, slugs), (mh, items) in zip(build.Site.ROUTE_GROUPS, menu):
            if heading:
                self.assertEqual(mh, heading)
            got = [p.rstrip("/") for p, _ in items if p.endswith("/")]
            self.assertEqual(got, [s for s in slugs if s in self.title], mh)

    def test_every_route_in_menu_with_top_name(self):
        pages = {p.rstrip("/"): label for _, items in build.SITE_MENU for p, label in items if p.endswith("/")}
        self.assertEqual(set(pages), set(self.title))
        for slug, label in pages.items():
            self.assertEqual(label, self.title[slug], slug)

    def test_labels_short(self):
        # 幅 320px・標準の文字の大きさで1行に収まる長さ（2026-12-06 の測定で 13 字まで1行）
        for _, items in build.SITE_MENU:
            for _, label in items:
                self.assertLessEqual(len(label), 13, label)


if __name__ == "__main__":
    unittest.main()
