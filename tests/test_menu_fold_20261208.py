"""上部メニューを、まとまりごとに押すと開く行に畳む（2026-12-08 コタローさんの依頼「メニューもかなり増えてきたので畳んでください」）。

決まり（docs/design-standard.md の C7）：まとまりは details と summary（スクリプトなしで開閉でき、キーボードでも使える）。
今いるページのまとまりだけを最初から開く。どのまとまりにも入らないページでは、1つ目の「困っているとき」を開く。
並び・名前は変えない（tests/test_menu_20261206.py）。
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402


def groups(depth, current):
    html = build.menu_html(depth, current)
    return html, re.findall(r'<details class="site-menu-group"( open)?><summary><span class="site-menu-h">([^<]+)</span></summary><ul>(.*?)</ul></details>', html)


class TestMenuFold(unittest.TestCase):
    def test_each_group_is_a_fold_row(self):
        html, gs = groups(0, "")
        self.assertEqual([title for _, title, _ in gs], [title for title, _ in build.SITE_MENU])
        self.assertEqual(html.count("<details"), len(build.SITE_MENU))
        self.assertEqual(html.count("</details>"), len(build.SITE_MENU))
        # 項目は1つも落とさない
        self.assertEqual(html.count("<li>"), sum(len(items) for _, items in build.SITE_MENU))

    def test_only_current_group_open(self):
        for depth, current, want in [
            (0, "", "新着とこのサイト"),
            (0, "news.html", "新着とこのサイト"),
            (1, "yachin/index.html", "困っているとき"),
            (1, "byouki/", "困っているとき"),
            (1, "kosodate/", "こんな事情・立場のときも"),
            (2, "sasaeru/denwa/", "こんな事情・立場のときも"),
            (1, "shigoto/", "仕事・これからの暮らし"),
        ]:
            _, gs = groups(depth, current)
            self.assertEqual([title for is_open, title, _ in gs if is_open], [want], current)
            body = next(b for is_open, _, b in gs if is_open)
            self.assertIn("aria-current=", body, current)

    def test_page_outside_menu_opens_first_group(self):
        _, gs = groups(1, "t/kurashi.html")
        self.assertEqual([title for is_open, title, _ in gs if is_open], [build.SITE_MENU[0][0]])

    def test_css_keeps_tap_size_and_print(self):
        css = (ROOT / "assets" / "menu.css").read_text(encoding="utf-8")
        self.assertIn(".site-menu-group > summary {", css)
        self.assertRegex(css, r"\.site-menu-group > summary \{[^}]*min-height: 52px")
        self.assertIn(".site-menu-group > summary:focus-visible", css)
        self.assertIn("@media print { .menu-btn, .site-menu { display: none !important; }", css)


if __name__ == "__main__":
    unittest.main()
