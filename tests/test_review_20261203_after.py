"""2026-12-03 公開後レビュー（main 577c375）の指摘のうち、ブラウザなしで確かめられるもの。
はみ出しそのものは scripts/design_audit.cjs（ブラウザ）で測る。"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestInputDoesNotWidenPage(unittest.TestCase):
    """指摘 1：日付・市区町村の入力欄の最小幅が、文字2倍・幅320px でページを押し広げていた。"""

    def test_inputs_can_shrink(self):
        css = (ROOT / "assets/site.css").read_text(encoding="utf-8")
        rule = re.search(r'\.choose \.field input\[type="date"\], \.choose \.field input\[type="text"\] \{([^}]*)\}', css)
        self.assertIsNotNone(rule)
        self.assertIn("min-width: 0", rule.group(1))


class TestAuditCoversLargeTextAndNewsPages(unittest.TestCase):
    """指摘 1・3：点検に「幅320px・文字2倍」とページ全体の幅、新着の一覧ページを足す。"""

    def setUp(self):
        self.audit = (ROOT / "scripts/design_audit.cjs").read_text(encoding="utf-8")

    def test_large_text_and_page_width(self):
        self.assertIn("[320, 32]", self.audit)
        self.assertIn("scrollWidth", self.audit)

    def test_news_pages_are_default_targets(self):
        for page in ("'news.html'", "'talk.html'", "'other.html'"):
            self.assertIn(page, self.audit)


if __name__ == "__main__":
    unittest.main()
