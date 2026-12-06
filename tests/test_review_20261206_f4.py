"""2026-12-06 内部レビュー（docs/review-20261206-full.md）の F4：支える人へ・運営者ページ・新着系の直し。"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "pages"


def page(rel):
    return (PAGES / rel / "index.html").read_text(encoding="utf-8")


class TestSasaeru(unittest.TestCase):
    def test_b3_09_shinitai_has_numbers(self):
        for rel in ("sasaeru", "sasaeru/oya-yachin", "sasaeru/shitsugyo-yachin", "sasaeru/taikyo", "sasaeru/denwa", "sasaeru/seikatsuhogo"):
            t = page(rel)
            i = t.index("「死にたい」と言われた")
            seg = t[i:i + 900]
            self.assertIn('href="tel:0120279338"', seg, rel)
            self.assertIn("119番か110番", seg, rel)

    def test_b3_01_other_troubles(self):
        hub = page("sasaeru")
        self.assertIn('id="hoka"', hub)
        for slug in ("sake-gamble", "korei", "hanarete", "byouki", "seikatsuhi", "shigoto", "tatenaoshi"):
            self.assertIn(f'href="../{slug}/"', hub, slug)
        for rel in ("sasaeru/oya-yachin", "sasaeru/shitsugyo-yachin", "sasaeru/taikyo", "sasaeru/denwa", "sasaeru/seikatsuhogo"):
            self.assertIn('href="../../sasaeru/#hoka"', page(rel), rel)
        self.assertIn('href="../../korei/"', page("sasaeru/oya-yachin"))

    def test_b3_04_05_seikatsuhogo(self):
        t = page("sasaeru/seikatsuhogo")
        self.assertNotIn("相談の予約をして付き添います", t)
        self.assertIn("予約の日を待たずに行ってもかまいません", t)
        self.assertIn('href="../../seikatsuhogo/#tomatta"', t)
        self.assertNotIn('yachin/#after', t)
        self.assertNotIn("japaneselawtranslation", t)  # A4-2：直接開くと条文が出なかった

    def test_b3_07_denwa_without_consent(self):
        t = page("sasaeru/denwa")
        self.assertIn("本人の名前や詳しい事情は言わずに", t)
        self.assertIn("あとで本人に伝えてください", t)

    def test_b3_08_taikyo_self(self):
        self.assertIn("本人が自分でかけるときの文", page("sasaeru/taikyo"))

    def test_c04_dv_chat_hours(self):
        t = page("sasaeru/taikyo")
        self.assertNotIn("チャット（外国語は24時間）", t)
        self.assertIn("チャットは12時〜22時", t)
        self.assertIn("受付時間は窓口ごとに違います", t)

    def test_a4_6_kinkyu_koguchi(self):
        t = page("sasaeru/oya-yachin")
        self.assertNotIn("高齢者の世帯も対象に含まれます", t)
        self.assertIn("療養や介護が必要な65歳以上の人がいる世帯", t)

    def test_footer_news_link(self):
        t = page("sasaeru")
        self.assertIn('<a href="../news.html">支援の新着の一覧</a>', t)


class TestUneiAndNews(unittest.TestCase):
    def test_b3_03_storage_buttons_match_pages(self):
        u = (PAGES / "unei.html").read_text(encoding="utf-8")
        for label, rel in (("全部消す", "yachin"), ("保存した内容を消す", "shigoto"), ("この道具の記録をすべて削除", "sake-gamble")):
            self.assertIn(label, u)
            self.assertIn(label, page(rel), rel)
        self.assertIn('<a href="news.html">支援の新着の一覧</a>', u)
        self.assertNotIn("このページの名前で", u)

    def test_b3_02_and_b3_15_build(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([sys.executable, str(ROOT / "scripts" / "build.py"), "--out", d], check=True, capture_output=True)
            news = (Path(d) / "news.html").read_text(encoding="utf-8")
            self.assertIn('href="t/housing.html"', news)
            about = (Path(d) / "about.html").read_text(encoding="utf-8")
            self.assertIn('<h1 class="h1">新着のしくみと出典</h1>', about)


if __name__ == "__main__":
    unittest.main()
