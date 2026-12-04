"""2026-12-04 公開後レビュー（外部AI、確認コミット b70f40e）の指摘のうち、直したものを確かめる。
記録：docs/review-20261204-after.md

- R01 生活費ページから家賃編・失業編へのリンクが「{../}yachin/」になっていた → 全ページの内部リンクの行き先とアンカーを確かめる。
- R03 貸付自粛制度を「借入れをできなくする」と言い切っていた。
- R05 法テラスの受付時間から「祝日・年末年始を除く」が落ちていた。
- R06 「毎月の生活費が足りない」で、相談先を探すボタンと伝える文が説明の後ろにあった。
- R08 コピーの結果が、押したボタンから離れた上の欄に出ていた。
"""
import re
import shutil
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402

SEIKATSUHI = (ROOT / "pages/seikatsuhi/index.html").read_text(encoding="utf-8")


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "a" and a.get("name"):
            self.ids.add(a["name"])
        if tag in ("a", "link") and a.get("href") is not None:
            self.hrefs.append(a["href"])


def parse(path):
    p = _Links()
    p.feed(path.read_text(encoding="utf-8"))
    return p


class TestInternalLinks(unittest.TestCase):
    """組み立てたサイトの全 HTML で、サイト内リンクの行き先のファイルとアンカーがあることを確かめる（R01）。"""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        build.Site(ROOT / "data").build(cls.tmp)
        cls.pages = sorted(cls.tmp.rglob("*.html"))
        cls.parsed = {p: parse(p) for p in cls.pages}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def target(self, page, href):
        u = urlsplit(href)
        if u.scheme or u.netloc:
            return None, None
        if not u.path:
            return page, unquote(u.fragment)
        t = (page.parent / unquote(u.path)).resolve()
        if u.path.endswith("/") or t.is_dir():
            t = t / "index.html"
        return t, unquote(u.fragment)

    def test_no_template_braces_in_links(self):
        for p, parsed in self.parsed.items():
            for h in parsed.hrefs:
                self.assertNotRegex(h, r"[{}]", f"{p.relative_to(self.tmp)}: {h}")

    def test_internal_links_resolve(self):
        self.assertGreater(len(self.pages), 10)
        bad = []
        for p, parsed in self.parsed.items():
            for h in parsed.hrefs:
                t, frag = self.target(p, h)
                if t is None:
                    continue
                rel = p.relative_to(self.tmp)
                if not str(t).startswith(str(self.tmp.resolve())):
                    bad.append(f"{rel}: {h}（サイトの外）")
                    continue
                if not t.exists():
                    bad.append(f"{rel}: {h}（ファイルがない）")
                    continue
                if frag and t.suffix == ".html":
                    ids = self.parsed[t].ids if t in self.parsed else parse(t).ids
                    if frag not in ids:
                        bad.append(f"{rel}: {h}（アンカーがない）")
        self.assertEqual(bad, [])

    def test_seikatsuhi_links_to_rent_and_job_pages(self):
        page = self.tmp / "seikatsuhi" / "index.html"
        hrefs = self.parsed[page].hrefs
        self.assertGreaterEqual(hrefs.count("../yachin/"), 2)
        self.assertGreaterEqual(hrefs.count("../shitsugyo/"), 2)


def section(sid):
    start = SEIKATSUHI.index(f'id="{sid}"')
    return SEIKATSUHI[start:SEIKATSUHI.index("</section>", start)]


class TestSeikatsuhiReview(unittest.TestCase):
    def test_r03_self_exclusion_is_not_promised_to_stop_all_loans(self):
        s = section("shakkin")
        self.assertNotIn("借入れをできなくする", SEIKATSUHI)
        self.assertIn("すべての借入れを止められるとは限りません", s)
        self.assertIn("登録の前に結んだ契約では借りられることがあります", s)
        self.assertIn("3か月は取り消せません", s)
        self.assertIn("https://www.j-fsa.or.jp/personal/trouble/way/", SEIKATSUHI)
        self.assertIn("https://www.zenginkyo.or.jp/pcic/selfcontrol/", SEIKATSUHI)

    def test_r05_houterasu_hours_keep_exclusions(self):
        s = section("shakkin")
        i = s.index("0570-078374")
        self.assertIn("祝日・年末年始を除く", s[i:i + 120])
        self.assertIn("03-6745-5600", s[i:i + 200])

    def test_r04_night_shelter_has_after_hours_route(self):
        notice = SEIKATSUHI[SEIKATSUHI.index('id="kinkyu"'):SEIKATSUHI.index("</div>", SEIKATSUHI.index('id="kinkyu"'))]
        bed = notice[notice.index('id="nerubasho"'):notice.index("命の危険")]
        self.assertIn("役所が閉まっている時間は、役所の代表番号に同じことを伝えます", bed)
        self.assertIn("自治体によって違います", bed)

    def test_r06_tarinai_puts_button_and_words_before_explanations(self):
        s = section("tarinai")
        today = s[s.index('<div class="today">'):s.index("</div>", s.index("</dl>"))]
        self.assertEqual(today.count("<dt>"), 1, "今日やることの枠の要点は相談先だけ")
        btn, say = s.index("btn primary"), s.index('id="say_tarinai"')
        self.assertLess(btn, say)
        for later in ("話す前に", "相談できること", "家計改善支援", "どの場合も相談できます"):
            self.assertLess(say, s.index(later), later)
        # 説明は畳まない（design-standard C6）
        self.assertNotIn("<details", s)

    def test_r08_copy_result_is_shown_next_to_the_button(self):
        for rel in ("pages/seikatsuhi/index.html", "pages/shitsugyo/index.html", "pages/sasaeru/denwa/index.html"):
            t = (ROOT / rel).read_text(encoding="utf-8")
            rows = re.findall(r'<p class="copy-row" hidden>(.*?)</p>', t)
            self.assertTrue(rows, rel)
            for r in rows:
                self.assertIn('<span class="copy-msg" role="status"></span>', r, rel)
            self.assertIn('querySelector(".copy-msg")', t, rel)
            self.assertNotRegex(t, r'(status|st)\.textContent = "コピーしました', rel)


if __name__ == "__main__":
    unittest.main()
