"""病気やけがで働けないときのページ（pages/byouki/、2026-12-06）。

生成元と一致し、誤案内しやすい所の決まりを守っていることを確かめる（決まりは scripts/make_byouki.py の先頭と docs/byouki.md）。
"""
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from html_helpers import element

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build  # noqa: E402
import make_byouki  # noqa: E402

SITUATIONS = ["kyugyo", "iryouhi", "nagaku", "shunyu", "wakaranai"]


class TestByouki(unittest.TestCase):
    def setUp(self):
        self.m = make_byouki
        self.text = make_byouki.render()["index.html"]

    def section(self, sid):
        t = self.text
        start = t.index(f'id="{sid}"')
        return t[start:t.index("</section>", start)]

    def say(self, sid):
        return re.search(rf'<p id="say_{sid}">(.*?)</p>', self.text).group(1)

    def test_files_match_generator(self):
        f = ROOT / "pages" / "byouki" / "index.html"
        self.assertEqual(f.read_text(encoding="utf-8"), self.text, "pages/byouki/ が古い：python scripts/make_byouki.py を実行")

    def test_search_fields_sources_and_words(self):
        base = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["base_url"]
        t = self.text
        self.assertIn(f'<link rel="canonical" href="{base}byouki/">', t)
        self.assertRegex(t, r'<meta name="description" content="[^"]{40,}">')
        self.assertIn("出典と確認日", t)
        self.assertIn("<!--survey:byouki-->", t)
        self.assertIn("専門家の監修を受けたものではありません", t)
        self.assertIn("病気の診断や治療の助言はしません", t)
        for w in ("申請代行", "申請サポート", "受給できます", "受けられます。", "必ず受け取れます", "もらえます",
                  "noindex", "localStorage", "sessionStorage", "fetch(", "XMLHttpRequest"):
            self.assertFalse(w in t, w)
        self.assertNotRegex(t, r'<(script|img|iframe)[^>]+src=')
        self.assertLess(t.index('id="kinkyu"'), t.index('<main id="main"'))
        for _, url, checked in self.m.SRC.values():
            self.assertTrue(url.startswith("https://"))
            self.assertRegex(checked, r"^\d{4}-\d{2}-\d{2}$")
        # 出典の一覧に同じ URL を2度出さない（生活保護制度のページは医療扶助の確認と1つにまとめた）
        urls = [u for _, u, _ in self.m.SRC.values() if "e-gov" not in u]
        self.assertEqual(len(urls), len(set(urls)))

    def test_no_diagnosis_input_or_personalised_advice(self):
        """病名や症状を入力させない。選ぶのは困りごと（お金・医療費・期間・収入）だけ（医療機器に当たらない整理）。"""
        t = self.text
        for w in ("<input", "<textarea", "<select", "を入力してください", "診断します", "あなたの病気"):
            self.assertFalse(w in t, w)
        self.assertIn("病名や症状を入力する必要はありません", t)
        # 伝える文に病名を入れさせない
        for sid in SITUATIONS:
            self.assertNotRegex(self.say(sid), r"病名|症状|診断")

    def test_five_choices_link_to_sections(self):
        t = self.text
        tool = t[t.index('id="tool"'):t.index("</section>", t.index('id="tool"'))]
        picks = re.findall(r'<a href="#(\w+)" data-pick="(\w+)">', tool)
        self.assertEqual([p for p, _ in picks], SITUATIONS)
        for href, key in picks:
            self.assertEqual(href, key)
            self.assertIn(f'<section class="situation stack" id="{key}"', t)
        self.assertIn('data-pick="wakaranai">分からない・いくつも当てはまる', tool)
        self.assertIn('href="#denwa">', tool)
        denwa = element(t, "denwa")
        self.assertIn("data-disclosure", denwa.attrs)
        self.assertEqual(denwa.children[0].tag, "h2")

    def test_each_situation_has_today_and_say(self):
        for sid in SITUATIONS:
            sec = self.section(sid)
            self.assertEqual(sec.count('<div class="today">'), 1, sid)
            self.assertIn(f'id="say_{sid}"', sec)
            self.assertLessEqual(sec.count("btn primary"), 1, sid)

    def test_say_text_has_only_the_chosen_situation(self):
        self.assertIn("傷病手当金", self.say("kyugyo"))
        self.assertIn("医療費", self.say("iryouhi"))
        self.assertIn("障害年金", self.say("nagaku"))
        for sid in ("iryouhi", "nagaku", "shunyu", "wakaranai"):
            self.assertNotIn("傷病手当金", self.say(sid), sid)
        for sid in ("kyugyo", "iryouhi", "shunyu", "wakaranai"):
            self.assertNotIn("障害年金", self.say(sid), sid)

    def test_emergency_first_119_then_7119(self):
        """急病の人が来うるページ：近道の1行目から緊急の案内へ。「命の危険があるとき」の最初が119番、次に ♯7119（全国一律でないと書く）。"""
        t = self.text
        # 2026-12-07：近道の1行は、畳んだ行になった。「命の危険があるとき」の行が先頭で、2行目に救急車を最初に出す
        self.assertIn('<span class="fold-h">命の危険があるとき</span><span class="fold-sub">救急車', t)
        self.assertLess(t.index('<span class="fold-h">命の危険があるとき'), t.index('<span class="fold-h">今夜寝る場所がない'))
        notice = t[t.index('id="kinkyu"'):t.index("</div>", t.index('id="kinkyu"'))]
        items = re.findall(r"<li>(.*?)</li>", notice)
        self.assertIn('href="tel:119"', items[0])
        self.assertIn('href="tel:%237119"', items[1])
        self.assertIn("実施していない地域もあります", items[1])
        self.assertIn("119番に電話してください", items[1])
        # 見出しのすぐ下に 110・119 の欄を置かない（2026-12-05 ほかのページとそろえた形）
        hero = t[t.index('<header class="hero'):t.index("</header>")]
        self.assertNotIn("tel:", hero)

    def test_eligibility_is_not_decided_here(self):
        t = self.text
        self.assertIn("受けられるかどうかを決めるのは日本年金機構です", self.section("nagaku"))
        self.assertIn("労災に当たるかどうかを決めるのは労働基準監督署です", self.section("kyugyo"))
        self.assertIn("病名ではなく、障害の状態で決まります", self.section("nagaku"))
        # 高額療養費の上限額は年齢・所得で違い、令和8年8月に見直されるので、額を書かない
        iryou = self.section("iryouhi")
        self.assertIn("上限額は年齢や所得で違います", iryou)
        self.assertNotRegex(iryou, r"\d[\d,]*円")
        # 国保の傷病手当金は任意給付。「ない」と言い切らない
        self.assertIn("出ない場合があります", self.section("kyugyo"))
        self.assertNotIn("国民健康保険には傷病手当金はありません", t)

    def test_key_cautions_are_present(self):
        k = self.section("kyugyo")
        self.assertIn("退職日に出勤すると、退職後の分は受けられません", k)
        self.assertIn("その翌日から2年</b>で時効", k)
        self.assertIn("通算1年6か月", k)
        n = self.section("nagaku")
        self.assertIn("さかのぼって申請しても、障害基礎年金の条件には数えられません", n)
        self.assertIn("令和18年3月末日", n)
        self.assertIn("障害者手帳がなくても", n)

    def test_links_to_other_pages(self):
        t = self.text
        for href in ("../shitsugyo/#hatarakenai", "../shitsugyo/#notyet", "../seikatsuhi/#tarinai", "../seikatsuhi/#shokuhi",
                     "../seikatsuhi/#nerubasho", "../shigoto/", "../yachin/", "../sasaeru/denwa/", "../yachin/#after",
                     "../seikatsuhogo/#kyou", "../seikatsuhogo/#tomatta"):
            self.assertIn(f'href="{href}"', t, href)

    def test_other_pages_link_here(self):
        for rel in ("pages/shitsugyo/index.html", "pages/seikatsuhi/index.html", "pages/shigoto/index.html", "pages/tatenaoshi/index.html"):
            body = (ROOT / rel).read_text(encoding="utf-8")
            body = body[:body.index("<script")]  # スクリプトが動かなくても届く
            self.assertIn('href="../byouki/"', body, rel)
        # 家賃編は 2026-12-07 のコタローさんの依頼で、ほかの困りごとの長いリンク列をトップページへのリンク1つにした。
        # 病気のページへは、トップページとメニューから届く
        y = (ROOT / "pages/yachin/index.html").read_text(encoding="utf-8")
        other = y[y.index('id="otherPages"'):]
        other = other[:other.index("</p>")]
        self.assertEqual(other.count("<a "), 1)
        self.assertIn('<a href="../">', other)

    def test_hidden_sections_only_by_script_and_nothing_sent_or_saved(self):
        self.assertNotRegex(self.text, r'<section class="situation[^"]*"[^>]*hidden')
        script = self.text[self.text.index("<script>"):]
        for w in ("localStorage", "sessionStorage", "fetch", "XMLHttpRequest", "sendBeacon", "document.cookie"):
            self.assertNotIn(w, script)
        self.assertIn("__BYOUKI_TEST__", script)


class TestByoukiInSite(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.out = self.tmp / "site"
        build.Site(ROOT / "data").build(self.out)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_menu_top_route_sitemap_and_csp(self):
        page = (self.out / "byouki" / "index.html").read_text(encoding="utf-8")
        self.assertIn('http-equiv="Content-Security-Policy"', page)
        self.assertIn('aria-current="page">病気やけがで働けないとき', page)
        self.assertIn('property="og:image"', page)
        index = (self.out / "index.html").read_text(encoding="utf-8")
        routes = re.findall(r'<a class="route" href="([^"]+)">', index)
        self.assertTrue(any(r.endswith("/byouki/") for r in routes))
        self.assertEqual(routes[:3], [r for r in routes if r.rsplit("/", 2)[-2] in ("yachin", "shitsugyo", "seikatsuhi")])
        sec = index[index.index('class="routes"'):index.index("</ul>", index.index('class="routes"'))]
        bed = sec[sec.rindex('<a class="route"'):]
        for ng in ("診断", "治療", "治す"):
            self.assertNotIn(ng, bed)
        self.assertIn("byouki/", (self.out / "sitemap.xml").read_text(encoding="utf-8"))
        tool = next(t for t in json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["tools"] if t["url"].endswith("/byouki/"))
        self.assertLessEqual(len(tool["route_desc"]), 14)
        self.assertIn(tool["route_icon"], build.Site.ROUTE_ICONS)
        self.assertIn("byouki/", [path for _, items in build.SITE_MENU for path, _ in items])  # 2026-12-06 メニューはトップと同じまとまりに分けた

    def test_watch_covers_sources(self):
        watch = json.loads((ROOT / "config" / "watch.json").read_text(encoding="utf-8"))
        urls = {p["url"] for p in watch["pages"]}
        self.assertIn("scripts/make_byouki.py", watch["used_by"])
        for key, (_, url, _) in make_byouki.SRC.items():
            if "laws.e-gov.go.jp" in url:
                continue  # 法令ページはスクリプトで本文を出すので、監視しても本文の変化を拾えない（docs/byouki.md）
            self.assertIn(url, urls, key)


if __name__ == "__main__":
    unittest.main()
