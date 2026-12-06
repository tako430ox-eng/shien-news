"""若い人が、頼れる人がいなくて困ったとき（pages/wakamono/、2026-12-06）。根拠表は docs/wakamono.md。"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import make_wakamono  # noqa: E402


class TestWakamono(unittest.TestCase):
    def setUp(self):
        self.m = make_wakamono
        self.text = make_wakamono.render()["index.html"]

    def section(self, sid):
        t = self.text
        start = t.index(f'id="{sid}"')
        return t[start:t.index("</section>", start)]

    def test_files_match_generator(self):
        f = ROOT / "pages" / "wakamono" / "index.html"
        self.assertEqual(f.read_text(encoding="utf-8"), self.text, "pages/wakamono/ が古い：python scripts/make_wakamono.py を実行")

    def test_head_sources_and_forbidden(self):
        base = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["base_url"]
        t = self.text
        self.assertIn(f'<link rel="canonical" href="{base}wakamono/">', t)
        self.assertIn("<!--survey:wakamono-->", t)
        self.assertIn("専門家の監修を受けたものではありません", t)
        self.assertNotIn("{up}", t)
        for w in ("親に知られません", "親に知られずに", "受給できます", "noindex", "localStorage", "sessionStorage", "fetch(", "XMLHttpRequest"):
            self.assertNotIn(w, t, w)
        self.assertNotRegex(t, r'<(script|img|iframe)[^>]+src=')
        self.assertLess(t.index('id="kinkyu"'), t.index('<main id="main"'))
        for _, url, checked in self.m.SRC.values():
            self.assertTrue(url.startswith("https://"))
            self.assertRegex(checked, r"^\d{4}-\d{2}-\d{2}$")

    def test_choices_and_sections(self):
        t = self.text
        tool = t[t.index('id="tool"'):t.index("</section>", t.index('id="tool"'))]
        picks = re.findall(r'<a href="#(\w+)" data-pick="(\w+)">', tool)
        self.assertEqual([p for p, _ in picks], ["ie", "gakuhi", "hataraku", "hikikomori"])
        for href, key in picks:
            self.assertEqual(href, key)
            sec = self.section(key)
            self.assertEqual(sec.count('<div class="today">'), 1, key)
            self.assertIn(f'id="say_{key}"', sec)
            self.assertLessEqual(sec.count("btn primary"), 1, key)
        kinkyu = t[t.index('id="kinkyu"'):t.index('<main id="main"')]
        for must in ('href="tel:110"', 'href="tel:119"', 'href="tel:0120078310"', 'href="tel:0120189783"', 'href="tel:189"'):
            self.assertIn(must, kinkyu)

    def test_facts_as_checked(self):
        g = self.section("gakuhi")
        for must in ("4月頃と9月頃", "1年を通して受け付けています", "<b>入学してから3か月以内</b>", "<b>申し込んだ月の分から</b>", "施設へ入所するなどして避難した", "返さなくてよい給付型奨学金"):
            self.assertIn(must, g)
        # 2026-12-06 外部レビュー：「いつでも」は期限がないように読める（JASSO：進学前の事由は進学後3か月以内）
        self.assertNotIn("いつでも申し込めます", g)
        h = self.section("hataraku")
        for must in ("15歳から49歳", "<b>無料</b>", "家族だけでも相談できます", "179か所", "働くことは、相談の条件ではありません"):
            self.assertIn(must, h)
        self.assertIn("<b>誰からでも</b>", self.section("hikikomori"))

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
        self.assertIn("pages/wakamono/", watch["used_by"])
        for key in ("cfaSoudan", "saposuteNet", "hikikomori", "kyufuQa"):
            self.assertIn(self.m.SRC[key][1], urls, key)
        self.assertIn("wakamono/", [path for _, items in build.SITE_MENU for path, _ in items])  # 2026-12-06 メニューはトップと同じまとまりに分けた
        tools = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["tools"]
        tool = [t for t in tools if t["url"].endswith("/wakamono/")][0]
        self.assertLessEqual(len(tool["route_desc"]), 14)
        self.assertIn(tool["route_icon"], build.Site.ROUTE_ICONS)


    def test_gaps_20261206_review(self):
        """12/6 内部レビューの流れの抜け：夜に帰れない10代（189）、18歳以上の家族からの暴力、高校生の学費。"""
        t = self.text
        kinkyu = t[t.index('id="kinkyu"'):t.index('<main id="main"')]
        night = kinkyu[:kinkyu.index('id="nerubasho"') + 2000]
        self.assertIn('href="tel:189"', night)
        self.assertIn("親に連絡されると危ない", kinkyu)
        self.assertIn('href="../hanarete/#kazoku"', kinkyu)
        self.assertIn('href="../hanarete/#kazoku"', self.section("ie"))
        g = self.section("gakuhi")
        for must in ("高等学校等就学支援金", "11万8,800円", "45万7,200円", "高校生等奨学給付金", "7月1日", "令和8年度からは住民税がかかる世帯でも", "7月2日以降は月割り", "締め切りではありません", "国籍・在留資格"):
            self.assertIn(must, g)


if __name__ == "__main__":
    unittest.main()
