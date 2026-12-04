"""2026-12-03 コタローさんの依頼：サイト名（当時「くらしの非常口」、2026-12-04 に「くらしの助け舟」へ変更）で検索したとき、支える人へではなくトップが出るように。
検索エンジンがどのページを出すかはサイトからは決められない。ここでは、トップがサイト名をいちばん強く名乗り、
どのページからもサイト名の付いたリンクでトップ（正規のURL）へ向かうことを確かめる。"""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRAND = "くらしの助け舟"


class TestTopNamesTheSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "site"
        subprocess.run([sys.executable, str(ROOT / "scripts/build.py"), "--out", str(cls.out)],
                       check=True, cwd=ROOT, capture_output=True)
        cls.pages = sorted(cls.out.rglob("*.html"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def text(self, rel):
        return (self.out / rel).read_text(encoding="utf-8")

    def test_top_title_starts_with_brand(self):
        top = self.text("index.html")
        self.assertRegex(top, rf"<title>{BRAND}｜")
        self.assertIn(f'<meta property="og:title" content="{BRAND}｜', top)
        self.assertIn(f'<meta name="description" content="{BRAND}は、', top)
        self.assertIn('<link rel="canonical" href="https://tako430ox-eng.github.io/shien-news/">', top)

    def test_other_pages_keep_brand_at_end(self):
        # トップ以外は内容が先、サイト名は後ろ（トップと同じ名乗り方で競わない）
        for f in self.pages:
            rel = f.relative_to(self.out).as_posix()
            if rel == "index.html" or rel.startswith("google"):
                continue
            title = re.search(r"<title>([^<]*)</title>", f.read_text(encoding="utf-8")).group(1)
            self.assertFalse(title.startswith(BRAND), rel)

    def test_every_page_has_site_name(self):
        for f in self.pages:
            if f.name.startswith("google"):
                continue
            self.assertIn(f'<meta property="og:site_name" content="{BRAND}">', f.read_text(encoding="utf-8"),
                          f.relative_to(self.out).as_posix())

    def test_brand_links_to_canonical_top(self):
        # 看板の「くらしの助け舟」は、トップの正規の形（…/shien-news/）へのリンク。index.html は付けない
        for f in self.pages:
            rel = f.relative_to(self.out).as_posix()
            if rel == "index.html" or f.name.startswith("google"):
                continue
            text = f.read_text(encoding="utf-8")
            m = re.search(r'<a class="brand" href="([^"]*)">([^<]*)</a>', text)
            self.assertIsNotNone(m, rel)
            self.assertEqual(m.group(2), BRAND, rel)
            self.assertFalse(m.group(1).endswith("index.html"), rel)
            self.assertEqual((f.parent / m.group(1)).resolve(), self.out.resolve(), rel)

    def test_menu_names_top_with_brand(self):
        self.assertIn(f">トップ（{BRAND}）</a>", self.text("news.html"))


if __name__ == "__main__":
    unittest.main()
