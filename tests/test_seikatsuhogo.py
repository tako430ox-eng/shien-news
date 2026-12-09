"""生活保護を申請したいとき（pages/seikatsuhogo/、2026-12-05）。

生成元と一致し、誤案内しやすい所の決まり（受けられると断定しない、書類がなくても申請できる、
110番・119番は緊急の案内の中、何も送らず保存しない）を守り、ほかのページから来られることを確かめる。
"""
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from html_helpers import Document, disclosure_parts, element

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402
import make_seikatsuhogo  # noqa: E402


class TestSeikatsuhogo(unittest.TestCase):
    def setUp(self):
        self.m = make_seikatsuhogo
        self.text = make_seikatsuhogo.render()["index.html"]

    def sec(self, sid):
        t = self.text
        start = t.index(f'id="{sid}"')
        return t[start:t.index("</section>", start)]

    def test_files_match_generator(self):
        f = ROOT / "pages" / "seikatsuhogo" / "index.html"
        self.assertEqual(f.read_text(encoding="utf-8"), self.text, "pages/seikatsuhogo/ が古い：python scripts/make_seikatsuhogo.py を実行")

    def test_search_fields_sources_and_words(self):
        base = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["base_url"]
        t = self.text
        self.assertIn(f'<link rel="canonical" href="{base}seikatsuhogo/">', t)
        self.assertRegex(t, r'<meta name="description" content="[^"]{40,}">')
        self.assertIn("出典と確認日", t)
        self.assertIn("<!--survey:seikatsuhogo-->", t)
        self.assertIn("専門家の監修を受けたものではありません", t)
        # 受けられると断定しない。申請代行をうたわない。何も保存せず、送らない
        for w in ("受給できます", "必ず受けられ", "受けられます。", "申請代行", "申請サポート", "noindex",
                  "localStorage", "sessionStorage", "fetch(", "XMLHttpRequest", "sendBeacon"):
            self.assertFalse(w in t, w)
        self.assertNotRegex(t, r'<(script|img|iframe)[^>]+src=')
        for _, url, checked in self.m.SRC.values():
            self.assertTrue(url.startswith("https://"))
            self.assertRegex(checked, r"^\d{4}-\d{2}-\d{2}$")

    def test_sources_are_watched(self):
        watched = {p["url"] for p in json.loads((ROOT / "config" / "watch.json").read_text(encoding="utf-8"))["pages"]}
        for name, url, _ in self.m.SRC.values():
            self.assertIn(url, watched, name)

    def test_safety_first_and_calls_in_notice(self):
        t = self.text
        start = t.index('<div class="urgent-folds" id="kinkyu">')
        self.assertLess(start, t.index('<main id="main"'))
        self.assertLess(start, t.index('<nav class="jumps-wrap"'))  # 2026-12-07：畳んだ行が近道より上
        notice = t[start:t.index("</div>", start)]
        life = notice[notice.index('<span class="fold-h">命の危険があるとき'):]
        self.assertTrue(life.split("<li>")[1].startswith('暴力などの危険が迫り、警察にすぐ来てほしいとき：<a href="tel:110">110番</a>'))
        self.assertIn('けがや急病で、救急車が必要なとき：<a href="tel:119">119番</a>', life)
        for tel in ('href="tel:110"', 'href="tel:119"'):
            self.assertEqual(t.count(tel), 1)
        self.assertNotIn('class="calls"', t)

    def test_apply_section(self):
        s = self.sec("kyou")
        self.assertEqual(s.count('<div class="today">'), 1)
        self.assertEqual(s.count("btn primary"), 1)
        self.assertIn('<p id="say_shinsei">生活保護を申請したいです。申請書をください。</p>', s)
        self.assertIn("必要な書類がそろっていなくても、申請できます（厚生労働省）", s)
        self.assertIn("生活保護法施行規則", s)
        self.assertIn("申請書がなくても申請できます", s)

    def test_worries_link_to_items(self):
        s = self.sec("shinpai")
        # 2026-12-07 本人の指示：選ぶと下の説明へ飛ぶ形をやめ、押すとその場で説明が開く行にした。id は行そのもの。行の2行目に要点。
        rows = [n for n in Document(s).nodes if "data-disclosure" in n.attrs]
        links = [n.attrs.get("id") for n in rows]
        self.assertEqual(links, ["hataraite", "mochiie", "kuruma", "sumai", "ikenai", "mibun", "shinzoku", "gaikoku"])  # 12/6 進めない理由：窓口に行けない・身分証や口座がない
        for row in rows:
            ident = row.attrs["id"]
            self.assertEqual(row.children[0].tag, "h3", ident)
            self.assertTrue(row.children[0].has_class("disclosure-heading"), ident)
            visible, body = disclosure_parts(s, ident)
            key = element(s, ident + "-key")
            self.assertTrue(key.has_class("more-key"), ident)
            self.assertIn(key.html, visible, ident)
            self.assertNotIn("<details", body, ident)
            self.assertFalse(any("data-disclosure" in n.attrs for n in Document(body).nodes), ident)
            # JSなしでの本文は見える。閉じた初期状態はブラウザ回帰テストで確かめる。
            self.assertNotIn("hidden", row.attrs, ident)
        self.assertNotIn('class="links choices"', s)
        self.assertIn("必要な書類がそろっていなくても、申請できます。", disclosure_parts(s, "mibun")[0])
        # 扶養照会：照会しない例と、最後は福祉事務所が判断すること
        self.assertIn("10年程度", s)
        self.assertIn("最後に判断するのは福祉事務所", s)
        # 在留資格で判定しない
        self.assertIn("在留資格で受けられるかどうかを判断しません", s)

    def test_after_and_stopped(self):
        ato = self.sec("ato")
        self.assertIn("原則14日以内", ato)
        self.assertIn("最長30日", ato)
        self.assertIn("臨時特例つなぎ資金貸付", ato)
        self.assertIn("返す必要があります", ato)
        stop = self.sec("tomatta")
        for must in ("30日たっても通知がない", "3か月以内", "1年", "都道府県知事", "あなたが決めます", 'href="../yachin/#after"'):
            self.assertIn(must, stop)
        mado = self.sec("madoguchi")
        self.assertIn('id="say_madoguchi"', mado)
        self.assertIn("当サイトの判断です", mado)

    def test_additional_payment_is_separate_from_new_application(self):
        t = self.text
        row_node = element(t, "tsuika")
        self.assertIn("data-disclosure", row_node.attrs)
        start = row_node.start
        self.assertLess(t.index('id="tomatta"'), start)
        self.assertLess(start, t.index('id="hoka"'))
        self.assertNotIn("追加給付", self.sec("kyou"))
        row = row_node.html
        self.assertIn("今は生活保護を受けていない人は、申出が要ります", disclosure_parts(t, "tsuika")[0])
        for required in ("2013年8月から2026年3月まで", "今は生活保護を受けていない世帯は、申出が要ります",
                         "2026年8月1日から2027年7月31日（土）", "当時生活保護を受けていた自治体", "当時の世帯主",
                         "それぞれの自治体", "必着", "消印有効", "取り寄せる前", 'href="tel:0120179445"', "詐欺を疑い",
                         'href="https://www.mhlw.go.jp/stf/newpage_75020.html"'):
            self.assertIn(required, row)

    def test_jumps_and_end(self):
        t = self.text
        nav = t[t.index('<nav class="jumps-wrap"'):t.index("</nav>", t.index('<nav class="jumps-wrap"'))]
        self.assertEqual(nav.count('class="btn primary"'), 1)
        for href in re.findall(r'href="#([^"]+)"', t):
            self.assertIn(f'id="{href}"', t, href)
        self.assertLess(t.index('class="guide-end"'), t.index("<!--survey:"))


class TestSeikatsuhogoLinks(unittest.TestCase):
    """ほかのページ・メニュー・トップから来られる。"""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.out = cls.tmp / "site"
        build.Site(ROOT / "data").build(cls.out)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_linked_from_pages(self):
        for rel, href in (("seikatsuhi/index.html", "../seikatsuhogo/"), ("shitsugyo/index.html", "../seikatsuhogo/"),
                          ("yachin/index.html", "../seikatsuhogo/"), ("sasaeru/seikatsuhogo/index.html", "../../seikatsuhogo/")):
            t = (self.out / rel).read_text(encoding="utf-8")
            self.assertIn(f'href="{href}"', t, rel)

    def test_menu_home_and_sitemap(self):
        t = (self.out / "seikatsuhogo" / "index.html").read_text(encoding="utf-8")
        self.assertIn('<a href="../seikatsuhogo/" aria-current="page">生活保護を申請したい</a>', t)  # 2026-12-06 メニューはトップの入口と同じ短い名前
        self.assertIn('property="og:image"', t)  # 共有の画像（share_meta）
        self.assertIn("Content-Security-Policy", t)
        home = (self.out / "index.html").read_text(encoding="utf-8")
        self.assertIn('seikatsuhogo/"><span class="route-ico">', home)
        self.assertIn("seikatsuhogo/", (self.out / "sitemap.xml").read_text(encoding="utf-8"))


class TestBlockers20261206(unittest.TestCase):
    """12/6 進めない理由：窓口に行けない・身分証や口座がない（docs/review-20261206-public.md）"""
    def test_ikenai_mibun(self):
        import make_seikatsuhogo, make_tatenaoshi, make_seikatsuhi
        t = make_seikatsuhogo.render()["index.html"] if hasattr(make_seikatsuhogo, "render") else ""
        t = t or (ROOT / "pages" / "seikatsuhogo" / "index.html").read_text(encoding="utf-8")
        for must in ('id="ikenai"', "口頭で申請", 'id="say_ikenai"', 'id="mibun"', "窓口で受け取れる", 'id="say_mibun"'):
            self.assertIn(must, t, must)
        tn = (ROOT / "pages" / "tatenaoshi" / "index.html").read_text(encoding="utf-8")
        self.assertIn("保証人を付けることを条件にせず", tn)
        # 12/6 本人が貼った外部AIの指摘：適用の条件（認定保証業者×住宅確保要配慮者）と、審査・入居の約束ではないこと、一覧と聞く先
        for must in ("認定保証業者", "住宅確保要配慮者", "入居できることを約束する制度ではありません", "jutakukentiku_house_fr7_000064.html", 'id="say_hosho"'):
            self.assertIn(must, tn, must)
        sh = (ROOT / "pages" / "seikatsuhi" / "index.html").read_text(encoding="utf-8")
        self.assertIn("本人確認書類", sh)
        self.assertIn("seikatsuhogo/#ikenai", sh)


if __name__ == "__main__":
    unittest.main()
