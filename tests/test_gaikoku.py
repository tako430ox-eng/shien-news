"""外国籍・日本語が苦手な人が困ったとき（pages/gaikoku/、2026-12-06）。根拠表は docs/gaikoku.md。"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import make_gaikoku  # noqa: E402


class TestGaikoku(unittest.TestCase):
    def setUp(self):
        self.m = make_gaikoku
        self.text = make_gaikoku.render()["index.html"]

    def section(self, sid):
        t = self.text
        start = t.index(f'id="{sid}"')
        return t[start:t.index("</section>", start)]

    def test_files_match_generator(self):
        f = ROOT / "pages" / "gaikoku" / "index.html"
        self.assertEqual(f.read_text(encoding="utf-8"), self.text, "pages/gaikoku/ が古い：python scripts/make_gaikoku.py を実行")

    def test_head_sources_and_forbidden(self):
        base = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["base_url"]
        t = self.text
        self.assertIn(f'<link rel="canonical" href="{base}gaikoku/">', t)
        self.assertIn("<!--survey:gaikoku-->", t)
        self.assertIn("<!--site-menu-->", t)
        self.assertIn("専門家の監修を受けたものではありません", t)
        body = t
        for w in ("申請代行", "受給できます", "給付金がもらえます", "受け取れます。", "支給されます。", "受けられます。", "noindex", "localStorage", "sessionStorage", "fetch(", "XMLHttpRequest"):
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
        self.assertEqual([p for p, _ in picks], ["doko", "roudou", "houritsu", "seikatsu", "kokoro"])
        for href, key in picks:
            self.assertEqual(href, key)
            sec = self.section(key)
            self.assertEqual(sec.count('<div class="today">'), 1, key)
            self.assertIn(f'id="say_{key}"', sec)
            self.assertLessEqual(sec.count("btn primary"), 1, key)
        self.assertIn('href="#denwa">電話や外出が難しいとき', tool)

    def test_residence_initial_filing_and_closed_office(self):
        d = self.section("doko")
        self.assertIn("相談しただけでは、申請したことになりません", d)
        self.assertIn("在留カードに書いてある期限の日", d)
        self.assertIn("オンラインでは申請できません", d)
        self.assertIn("12月29日から1月3日", d)
        self.assertIn("早めに確認して、申請してください", d)
        self.assertIn('href="https://www.moj.go.jp/isa/about/region/index.html?language=jpn"', d)
        self.assertIn('href="https://www.moj.go.jp/isa/support/portal/12_00227.html"', d)

    def test_pending_residence_card_and_later_documents(self):
        d = self.section("doko")
        self.assertIn("特例期間", d)
        self.assertIn("期限までに市区町村の窓口", d)
        self.assertIn("特定在留カードのマイナンバーカード機能", d)
        self.assertIn('href="https://www.moj.go.jp/isa/10_00270.html"', d)
        self.assertIn("自分でオンライン申請をした人へ", d)
        self.assertIn("電子証明書の期限が切れて、追加の書類をオンラインで出せない", d)
        self.assertIn("申請を受け付けた入管の窓口か、郵送で出します", d)
        self.assertIn("提出先と提出期限は、入管からの連絡で確認してください", d)
        self.assertIn('href="https://www.moj.go.jp/isa/applications/online/online-QA.html"', d)
        self.assertNotIn("あとから書類を足せるかは", d)
        self.assertIn("期限のおよそ3か月前から", d)
        self.assertIn("口座も、在留期間の期限の日までに届け出ないと", d)

    def test_contacts_as_checked(self):
        """電話番号・時間・言葉は、公式のページで確かめた形のまま。"""
        d = self.section("doko")
        for must in ('href="tel:0570011000"', "午前9時〜午後5時", "名前を言わなくても相談できます"):
            self.assertIn(must, d)
        h = self.section("houritsu")
        for must in ('href="tel:0570078377"', 'href="tel:05037545430"', "月曜〜金曜の9時〜17時", "録音されます"):
            self.assertIn(must, h)
        self.assertIn("<b>2</b>を押す", self.section("kokoro"))

    def test_no_judgement_on_status(self):
        """在留資格で受けられるかどうかを判断しない。生活保護の扱いは /seikatsuhogo/#gaikoku に任せる。"""
        s = self.section("seikatsu")
        self.assertIn("受けられるかどうかを決めません", s)
        self.assertIn('href="../seikatsuhogo/#gaikoku"', s)

    def test_plain_japanese(self):
        """やさしい日本語：伝える文は短い文に分ける（一文 40字以内を目安）。"""
        for sid in ("doko", "roudou", "houritsu", "seikatsu", "kokoro"):
            say = re.search(rf'<p id="say_{sid}">(.*?)</p>', self.text).group(1)
            for sentence in filter(None, say.split("。")):
                self.assertLessEqual(len(sentence), 40, sentence)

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
        self.assertIn("pages/gaikoku/", watch["used_by"])
        for key in ("fresc", "frescTop", "houterasuFn", "portal", "hotline", "hotlineAbout"):
            self.assertIn(self.m.SRC[key][1], urls, key)
        self.assertIn("gaikoku/", [path for _, items in build.SITE_MENU for path, _ in items])  # 2026-12-06 メニューはトップと同じまとまりに分けた
        tools = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["tools"]
        tool = [t for t in tools if t["url"].endswith("/gaikoku/")][0]
        self.assertLessEqual(len(tool["route_desc"]), 14)
        self.assertIn(tool["route_icon"], build.Site.ROUTE_ICONS)


if __name__ == "__main__":
    unittest.main()
