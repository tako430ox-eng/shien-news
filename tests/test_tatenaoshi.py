"""暮らしを立て直す・続けるときのページ（pages/tatenaoshi/、2026-12-06）。

生成元と一致すること、/shigoto/ と同じ決まり（働くことを条件にしない・効果を約束しない・休むことも並べる）、
地域で行っていない事業はそう書くこと、出典と監視の対応を確かめる。根拠表は docs/tatenaoshi.md。
"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import make_tatenaoshi  # noqa: E402


class TestTatenaoshi(unittest.TestCase):
    def setUp(self):
        self.m = make_tatenaoshi
        self.text = make_tatenaoshi.render()["index.html"]

    def section(self, sid):
        t = self.text
        start = t.index(f'id="{sid}"')
        return t[start:t.index("</section>", start)]

    def test_files_match_generator(self):
        f = ROOT / "pages" / "tatenaoshi" / "index.html"
        self.assertEqual(f.read_text(encoding="utf-8"), self.text, "pages/tatenaoshi/ が古い：python scripts/make_tatenaoshi.py を実行")

    def test_head_sources_and_forbidden(self):
        base = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["base_url"]
        t = self.text
        self.assertIn(f'<link rel="canonical" href="{base}tatenaoshi/">', t)
        self.assertRegex(t, r'<meta name="description" content="[^"]{40,}">')
        self.assertIn("<!--survey:tatenaoshi-->", t)
        self.assertIn("<!--site-menu-->", t)
        self.assertIn("専門家の監修を受けたものではありません", t)
        for w in ("申請代行", "受給できます", "受けられます。", "立て直せます", "必ず立て直", "改善します", "noindex",
                  "localStorage", "sessionStorage", "fetch(", "XMLHttpRequest"):
            self.assertNotIn(w, t.replace("「必ず家計が立て直せる」", ""), w)
        self.assertNotRegex(t, r'<(script|img|iframe)[^>]+src=')
        self.assertLess(t.index('id="kinkyu"'), t.index('<main id="main"'))
        for _, url, checked in self.m.SRC.values():
            self.assertTrue(url.startswith("https://"))
            self.assertRegex(checked, r"^\d{4}-\d{2}-\d{2}$")

    def test_choices_and_sections(self):
        t = self.text
        tool = t[t.index('id="tool"'):t.index("</section>", t.index('id="tool"'))]
        picks = re.findall(r'<a href="#(\w+)" data-pick="(\w+)">', tool)
        self.assertEqual([p for p, _ in picks], ["kakei", "sumai", "tsunagari", "yasumu", "wakaranai"])
        for href, key in picks:
            self.assertEqual(href, key)
            sec = self.section(key)
            self.assertEqual(sec.count('<div class="today">'), 1, key)
            self.assertIn(f'id="say_{key}"', sec)
            self.assertLessEqual(sec.count("btn primary"), 1, key)
        self.assertIn('href="#denwa">電話や外出が難しいとき', tool)
        # 休むことも、ほかの希望と同じ並びに置く（/shigoto/ の決まり）
        self.assertIn('data-pick="yasumu">休みながら、相談を続けたい', tool)

    def test_not_conditional_on_work(self):
        t = self.text
        self.assertIn("働くことが決まっていなくても", t)
        self.assertIn("休むことも立て直しの一つです", self.section("yasumu"))
        say = re.search(r'<p id="say_yasumu">(.*?)</p>', t).group(1)
        for w in ("仕事", "働", "就労"):
            self.assertNotIn(w, say)

    def test_optional_programs_say_not_everywhere(self):
        """家計改善支援・就労準備支援・子どもの学習・生活支援は任意の事業。実施率と「行っていない地域」を書く（令和7年6月時点、厚生労働省）。"""
        kakei = self.section("kakei")
        self.assertIn("地域によっては行っていません", kakei)
        self.assertIn("88%", kakei)
        tsu = self.section("tsunagari")
        self.assertIn("84%", tsu)
        self.assertIn("66%", tsu)
        self.assertEqual(tsu.count("地域によっては行っていません"), 2)

    def test_internal_links_exist(self):
        for href in set(re.findall(r'href="\.\./([^"#]*)(#[^"]*)?"', self.text)):
            path, frag = href
            f = ROOT / "pages" / path / "index.html" if path.endswith("/") else ROOT / "pages" / path
            if path in ("", "news.html") or path.startswith("assets/"):  # news.html は build.py が作る
                continue
            self.assertTrue(f.exists(), path)
            if frag:
                self.assertIn(f'id="{frag[1:]}"', f.read_text(encoding="utf-8"), href)

    def test_watched_sources(self):
        watch = json.loads((ROOT / "config" / "watch.json").read_text(encoding="utf-8"))
        urls = {p["url"] for p in watch["pages"]}
        self.assertIn("pages/tatenaoshi/", watch["used_by"])
        for key in ("konkyu", "chirashi", "jisseki", "mlitKyoju", "mlitHojin", "notalone", "kokoroMadoguchi",
                    "kokoroDial", "mhCenter", "hokenjo"):
            self.assertIn(self.m.SRC[key][1], urls, key)

    def test_kokoro_has_contacts(self):
        """こころの不調の欄に、電話と探し方のリンクがある（2026-12-08 本人の指摘）。"""
        html = (ROOT / "pages" / "tatenaoshi" / "index.html").read_text(encoding="utf-8")
        i = html.index("こころの不調が続くとき")
        part = html[i:html.index("病気やけがで働けないとき</h4>", i)]
        self.assertIn('href="tel:0570064556"', part)
        self.assertIn("地域ごとに違います", part)
        for key in ("kokoroDial", "mhCenter", "hokenjo"):
            self.assertIn(self.m.SRC[key][1], part, key)
        self.assertIn('href="#kinkyu"', part)
        # 命の危険の電話番号は緊急の欄だけに置く（2026-12-05 本人の指示）
        self.assertNotIn("0120279338", part)


if __name__ == "__main__":
    unittest.main()
