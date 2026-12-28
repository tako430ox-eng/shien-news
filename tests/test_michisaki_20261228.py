"""運営者が作っている別のサイト「ミチサキ」への案内（2026-12-28 運営者の依頼：新しく作ったサイトを足す。docs/michisaki.md）。

ミチサキは、くらしの助け舟のページではない。ミチサキには「すぐ閉じる」がなく、入れた内容がブラウザに残るので、
トップと入口のページ（host-root）の行は、ミチサキそのものではなく、当サイトの中の案内（/shigoto/#kuraberu）へ行く。
ミチサキへ移るリンクは、サイト全体で、その案内の中の1つだけ（開く前に知っておくことの下）。
ここでは、(1) どこに出て、どこに出ないか、(2) ミチサキへ移るリンクがその1つだけか、(3) 書き方が違う設定で build が止まるか、
(4) ミチサキについて書いた文に、要ることが入っているか、を確かめる。
(4) は、要る言葉を字のとおりに探している。文を直すときは、ここの言葉も一緒に直す（確かめた日は、どの日付でも通る）。
"""
import html as html_lib
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402
import make_shigoto  # noqa: E402

CFG = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))
SISTERS = CFG["sister_sites"]
MICHI = next(st for st in SISTERS if st["name"] == "ミチサキ")
URL = MICHI["url"]
INTRO = MICHI["intro"]
INTRO_PAGE, _, INTRO_ID = INTRO.partition("#")
INTRO_REL = INTRO_PAGE[len(CFG["base_url"]):] + "index.html"   # 作ったサイトの中での、案内のページの場所
# ミチサキへ移るリンクは、どの書き方でも拾う（アドレスの途中まで・http・引用符の違い・大文字・文字参照）
ANY_LINK = re.compile(r"<a\b[^>]*\bhref\s*=\s*[\"']?[^\"'> ]*michisaki[^>]*>", re.I)
GOOD_BUTTON = f'<a class="btn" href="{URL}" rel="noopener" aria-describedby="kuraberu-chui">'
DATE = r"20\d\d年\d{1,2}月\d{1,2}日"


def links(page: str) -> list[str]:
    return ANY_LINK.findall(html_lib.unescape(page))


def text_of(page: str) -> str:
    return re.sub(r"<[^>]+>", "", page)


def site_with(**changes) -> build.Site:
    site = build.Site(ROOT / "data")
    site.cfg = dict(site.cfg, sister_sites=[dict(MICHI, **changes)])
    return site


class TestSisterSiteConfig(unittest.TestCase):
    def test_shape(self):
        self.assertEqual(build.Site(ROOT / "data").sister_sites(), SISTERS)   # 今の設定は、build の検査を通る
        self.assertRegex(URL, r"^https://[a-z0-9.-]+/$")
        src = (ROOT / "pages" / INTRO_REL).read_text(encoding="utf-8")
        self.assertIn(f'id="{INTRO_ID}"', src, "案内の節がページにない")

    def test_not_listed_as_a_page_of_this_site(self):
        # くらしの助け舟のページの一覧（入口の tools、メニュー、相談先の欄）には入れない。案内の節も入れない
        self.assertNotIn(URL, [t["url"] for t in CFG["tools"]])
        menu = json.dumps(build.SITE_MENU, ensure_ascii=False)
        self.assertNotIn("ミチサキ", menu)
        self.assertNotIn(INTRO_ID, menu)
        links_cfg = json.dumps(CFG["help_links"], ensure_ascii=False)
        self.assertNotIn("michisaki", links_cfg)
        self.assertNotIn(INTRO_ID, links_cfg)

    def test_build_stops_on_a_wrong_entry_and_says_which(self):
        wrong = {
            "route_desc に別のサイトと書いていない": dict(route_desc="ミチサキで比べる"),
            "route_desc に名前がない": dict(route_desc="別のサイトの案内"),
            "route_desc が長い": dict(route_desc="別のサイト「ミチサキ」の案内です"),
            "route_title が長い": dict(route_title="仕事ごとの準備の時間を比べる"),
            "route_title がない": dict(route_title=""),
            "route_icon が知らない名前": dict(route_icon="rocket"),
            "url が https でない": dict(url="http://example.com/"),
            "url がスクリプト": dict(url="javascript:alert(1)"),
            "url に空白": dict(url="https://example.com/ a"),
            "url がない": dict(url=""),
            "intro が当サイトのページでない": dict(intro="https://example.com/#kuraberu"),
            "intro に節の id がない": dict(intro=INTRO_PAGE),
            "intro がミチサキそのもの": dict(intro=URL),
            "group が知らない記号": dict(group="nexst"),
            "name がない": dict(name=""),
            "name が文字でない": dict(name=3),
        }
        for label, change in wrong.items():
            with self.subTest(label):
                with self.assertRaises(ValueError) as cm:
                    site_with(**change).guides_html()
                self.assertIn("sister_sites", str(cm.exception))
        for label, value in {"一覧でない": dict(MICHI), "文字": "ミチサキ", "なし": None, "同じ名前が2つ": [MICHI, MICHI], "項目が文字": ["ミチサキ"]}.items():
            with self.subTest(label):
                site = build.Site(ROOT / "data")
                site.cfg = dict(site.cfg, sister_sites=value)
                with self.assertRaises(ValueError) as cm:
                    site.guides_html()
                self.assertIn("sister_sites", str(cm.exception))

    def test_no_entry_means_no_row(self):
        site = build.Site(ROOT / "data")
        site.cfg = dict(site.cfg, sister_sites=[])
        self.assertNotIn("route-sister", site.guides_html())

    def test_row_text_is_escaped(self):
        row = site_with(name='ミ<"&', route_title='a<b>"&', route_desc='別のサイト ミ<"&').sister_rows(MICHI["group"])
        self.assertIn("a&lt;b&gt;&quot;&amp;", row)
        self.assertIn("別のサイト ミ&lt;&quot;&amp;", row)
        self.assertNotIn("<b>", row)

    def test_shigoto_generator_checks_the_address_too(self):
        self.assertEqual(make_shigoto.sister_url("ミチサキ"), URL)
        for sites in ([], [dict(MICHI, name="別の名前")], "ミチサキ", [dict(MICHI, url="http://example.com/")],
                      [dict(MICHI, url="javascript:alert(1)")], [dict(MICHI, url="")], [{"name": "ミチサキ"}]):
            with self.subTest(sites=sites), self.assertRaises(ValueError) as cm:
                make_shigoto.sister_url("ミチサキ", sites)
            self.assertIn("sister_sites", str(cm.exception))


class TestSisterSiteOnBuiltPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.out = cls.tmp / "site"
        build.Site(ROOT / "data").build(cls.out)
        cls.index = (cls.out / "index.html").read_text(encoding="utf-8")
        cls.pages = {str(f.relative_to(cls.out)): f.read_text(encoding="utf-8") for f in cls.out.rglob("*.html")}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_top_row_is_last_in_its_group_and_leads_to_the_introduction(self):
        t = self.index
        i = t.index(f'id="routes-{MICHI["group"]}"')
        ul = t[i:t.index("</ul>", i)]
        rows = re.findall(r'<li><a class="route[^"]*" href="([^"]+)"', ul)
        self.assertEqual([r.rstrip("/").rsplit("/", 1)[-1] for r in rows[:-1]], ["shigoto", "tatenaoshi"])
        self.assertEqual(rows[-1], INTRO)
        row = ul[ul.rindex("<li>"):]
        self.assertIn(f'<a class="route route-sister" href="{INTRO}">', row)
        self.assertIn(f'<span class="route-title">{MICHI["route_title"]}</span>', row)
        self.assertIn(f'<span class="route-desc">{MICHI["route_desc"]}</span>', row)
        self.assertIn(build.Site.ROUTE_ICONS[MICHI["route_icon"]], row)
        # このサイトのページへの入口の数え方は変わらない（案内への行は別の名前で数え分ける）
        self.assertEqual(len(re.findall(r'<a class="route" href="[^"]+">', t)), len([x for x in CFG["tools"] if x.get("guide_title")]))
        self.assertEqual(len(re.findall(r'<a class="route route-sister"', t)), len(SISTERS))

    def test_the_only_link_to_the_other_site_is_in_the_introduction(self):
        found = {rel: links(page) for rel, page in self.pages.items() if links(page)}
        self.assertEqual(found, {INTRO_REL: [GOOD_BUTTON]})
        # リンクでなくても、アドレスが出るのは、案内と、運営者のページ（見分けるためのアドレスの表示）だけ
        shown = {rel: page.count("michisaki") for rel, page in self.pages.items() if "michisaki" in page.lower()}
        self.assertEqual(shown, {INTRO_REL: 1, "unei.html": 1})
        # スクリプトやスタイルから差し込むこともしない
        for f in self.out.rglob("*"):
            if f.suffix in (".js", ".css", ".json", ".xml", ".txt", ".webmanifest"):
                self.assertNotIn("michisaki", f.read_text(encoding="utf-8").lower(), str(f.relative_to(self.out)))

    def test_where_the_other_site_is_mentioned_and_what_leads_to_the_introduction(self):
        named = sorted(rel for rel, page in self.pages.items() if "ミチサキ" in page)
        self.assertEqual(named, ["hajimete.html", "index.html", INTRO_REL, "unei.html"])
        to_intro = {rel: len(re.findall(rf'<a\b[^>]*href="[^"]*#{INTRO_ID}"', page)) for rel, page in self.pages.items()}
        self.assertEqual({rel: n for rel, n in to_intro.items() if n},
                         {"index.html": 1, "hajimete.html": 1, "unei.html": 1, INTRO_REL: 3})   # 案内のページの中は、3つの場面から
        # このサイトのページの一覧（メニュー、はじめての方への入口の一覧）には入れない
        for rel, page in self.pages.items():
            for nav in re.findall(r"<nav\b.*?</nav>", page, re.S):
                self.assertNotIn(f"#{INTRO_ID}", nav, rel)
                self.assertNotIn("ミチサキ", nav, rel)
        h = self.pages["hajimete.html"]
        for ul in re.findall(r"<ul>.*?</ul>", h, re.S):
            self.assertNotIn("ミチサキ", ul)
            self.assertNotIn(f"#{INTRO_ID}", ul)

    def test_pages_do_not_tell_the_destination_where_the_visitor_came_from(self):
        # 全ページに、送り元を渡さない指定がある（すぐ閉じるのため）。ミチサキへ移るリンクにも効く
        self.assertIn('<meta name="referrer" content="no-referrer">', self.pages[INTRO_REL])

    def test_not_in_sitemap_or_feed(self):
        for name in ("sitemap.xml", "feed.xml", "items.json"):
            text = (self.out / name).read_text(encoding="utf-8")
            self.assertNotIn("ミチサキ", text, name)
            self.assertNotIn(f"#{INTRO_ID}", text, name)

    def test_csp_does_not_name_the_other_site(self):
        for rel, page in self.pages.items():
            for csp in re.findall(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)"', page):
                self.assertNotIn("michisaki", csp, rel)
                self.assertNotIn("workers.dev", csp, rel)


class TestSisterSiteOnEntrance(unittest.TestCase):
    def setUp(self):
        self.html = (ROOT / "host-root" / "index.html").read_text(encoding="utf-8")

    def test_row_is_last_in_third_group_and_leads_to_the_introduction(self):
        body = self.html[self.html.index("<body"):]
        i = body.index('<details class="fold" id="korekara-list">')
        fold = body[i:body.index("</details>", i)]
        rows = re.findall(r'<li><a class="row" href="([^"]+)"', fold)
        intro_path = INTRO[len("https://tako430ox-eng.github.io"):]
        self.assertEqual(rows, ["/shien-news/shigoto/", "/shien-news/tatenaoshi/", intro_path])
        row = fold[fold.rindex("<li>"):]
        title = re.search(r'<span class="row-title">(.*?)<span class="row-sub">(.*?)</span></span><svg', row, re.S)
        self.assertEqual(title.group(1), MICHI["route_title"])
        self.assertEqual(text_of(title.group(2)), MICHI["route_desc"])   # 折れる所を決める span は入っていてよい
        self.assertIn(build.Site.ROUTE_ICONS[MICHI["route_icon"]], row)
        # 畳んでいるあいだに見える名前の並びにも入れる
        self.assertIn(f'暮らしを立て直す、{MICHI["route_title"]}</span>', fold)
        # 説明の行は、名前の下に別の行で出す
        self.assertRegex(self.html, r"\.row-sub \{[^}]*display: block")

    def test_entrance_never_leaves_for_the_other_site_directly(self):
        self.assertEqual(links(self.html), [])
        self.assertNotIn("michisaki", self.html.lower())
        self.assertNotIn("<base", self.html.lower())  # 相対のリンクの行き先を、まとめて変える指定を入れない


class TestSisterSiteWording(unittest.TestCase):
    def setUp(self):
        self.unei = (ROOT / "pages" / "unei.html").read_text(encoding="utf-8")
        self.shigoto = (ROOT / "pages" / INTRO_REL).read_text(encoding="utf-8")
        self.hajimete = (ROOT / "pages" / "hajimete.html").read_text(encoding="utf-8")
        t = self.shigoto
        start = f'<div class="more more-sec" id="{INTRO_ID}" data-disclosure>'
        self.assertIn(start, t)
        i = t.index(start)
        self.row = t[i:t.index('<div class="more more-sec"', i + 10)]

    def section(self, page: str, start: str) -> str:
        self.assertIn(start, page)
        i = page.index(start)
        m = re.search(r"<h2[ >]|</main>", page[i + len(start):])
        return page[i:i + len(start) + m.start()]

    def test_introduction_tells_the_cautions_before_the_link(self):
        row = self.row
        self.assertEqual(links(row), [GOOD_BUTTON])
        link_at = row.index(GOOD_BUTTON)
        label = text_of(row[link_at:row.index("</a>", link_at)])
        self.assertEqual(label, "ミチサキを開く（別のサイトに移ります）")   # リンクの文字で行き先が分かる
        before = row[:link_at]
        for phrase in ("当サイトの運営者が作っている別のサイト", "求人を探したり、応募したりするサイトではありません",
                       "「すぐ閉じる」のボタンがありません", "その端末のブラウザの中に残ります", "何も入れなくても",
                       "運営者には送られません", "シークレットモード（プライベートブラウズ）の画面で、このページを開き直してください",
                       "いま見ている画面のまま開きます", "残った内容を消せます"):
            self.assertIn(phrase, before, phrase)
        # 注意の箇条を、リンクの説明として結ぶ（読み上げや Tab で、注意を通らずにリンクへ着く人のため）
        self.assertEqual(before.count('<ul id="kuraberu-chui">'), 1)
        # 畳んでいても見える2行目に、別のサイトの案内だと出す
        key = re.search(rf'<p class="more-key" id="{INTRO_ID}-key">([^<]+)</p>', self.shigoto).group(1)
        self.assertIn("別のサイト", key)
        self.assertIn("ミチサキ", key)

    def test_introduction_tells_every_step_of_deleting_right_after_the_link(self):
        row = self.row
        i = row.index("<h3>使ったあとに、残った内容を消す</h3>")
        self.assertGreater(i, row.index(GOOD_BUTTON))
        self.assertLess(i, row.index("数値の見方</h3>"))   # 消し方を、数値の見方より先に
        steps = re.findall(r"<li>(.*?)</li>", row[row.index("<ol>", i):row.index("</ol>", i)], re.S)
        self.assertEqual(len(steps), 4)
        self.assertIn("「保存した道筋」を押します", steps[0])
        self.assertIn("「道筋を探す」", steps[0])
        self.assertIn("「データ管理」を押します", steps[1])
        self.assertIn("「データを消去する」を押します", steps[2])
        self.assertIn("「消去する」を押します", steps[3])
        self.assertIn("はじめて消えます", steps[3])
        after = row[row.index("</ol>", i):row.index("数値の見方</h3>")]
        for phrase in ("書き出したファイル", "外の AI サービスに送った内容", "コピーした文", "閲覧履歴", "書き出しは使わないでください"):
            self.assertIn(phrase, after, phrase)

    def test_introduction_tells_how_to_read_the_numbers(self):
        for phrase in ("数値は目安です", "「目安（仮定）」", "誤りが残っていたり", "人による照合はしていません", "公式の案内で確かめてください",
                       "試験の日を待つ期間", "生活費", "収入が減る分", "給付金などで負担が軽くなる分も入っていません",
                       'href="../seikatsuhi/"', 'href="#kunren"', "個別の求人の条件ではありません", "採用されるかどうかを表すものではありません",
                       "ミチサキの説明", "新しいタブ"):
            self.assertIn(phrase, self.row, phrase)
        self.assertRegex(self.row, DATE + "に")   # 確かめた日を書く
        # 数値は写さない（ミチサキの側で変わる）。確かめた日のほかに数字を書かない
        self.assertNotRegex(re.sub(DATE, "", text_of(self.row)), r"[0-9０-９]")
        self.assertNotIn("出典つき", self.row)  # 出典のない仮の数字もあるので、出典つきとは言わない

    def test_introduction_is_not_a_source_and_only_three_scenes_point_to_it(self):
        t = self.shigoto
        src = t[t.index("出典と確認日"):]
        self.assertNotIn("michisaki", src[:src.index("</details>")])  # 制度の出典ではない
        for sid in ("keiken", "heikou", "kunren"):
            j = t.index(f'<section class="situation stack" id="{sid}"')
            sec = t[j:t.index("</section>", j)]
            self.assertIn(f'<a href="#{INTRO_ID}">', sec, sid)
            self.assertEqual(links(sec), [], sid)
        for sid in ("hatarakikata", "mada"):  # 働き方の相談・休みたい人の場面では勧めない
            j = t.index(f'<section class="situation stack" id="{sid}"')
            self.assertNotIn(f"#{INTRO_ID}", t[j:t.index("</section>", j)], sid)

    def test_unei_explains_the_other_site_and_its_address(self):
        sec = self.section(self.unei, '<h2 id="hoka">運営者が作っている別のサイト</h2>')
        for phrase in ("くらしの助け舟とは別に", "ミチサキには当てはまりません", "「すぐ閉じる」のボタンがありません",
                       "その端末のブラウザの中に残ります", "運営者には送られません", "数値は目安です", "人による照合はしていません",
                       "Cloudflare", "ミチサキの説明", f"<b>{URL}</b>", "別の運営者のページです",
                       f'href="{INTRO_REL[:-len("index.html")]}#{INTRO_ID}"'):
            self.assertIn(phrase, sec, phrase)
        self.assertRegex(sec, DATE + "に")
        self.assertEqual(links(self.unei), [])   # このページからは直接移らない。注意のある案内へ
        # 正しいページの見分け方：くらしの助け舟のアドレスの説明は変えない。ミチサキのことは混ぜない
        addr = self.section(self.unei, "<h2>正しいページの見分け方</h2>")
        self.assertIn("くらしの助け舟の正しいアドレスは、<b>https://tako430ox-eng.github.io/shien-news/</b> で始まるものだけです。", addr)
        self.assertNotIn("ミチサキ", addr)

    def test_hajimete_mentions_it_outside_the_list_and_points_to_the_introduction(self):
        t = self.hajimete
        self.assertEqual(links(t), [])
        self.assertEqual(t.count("ミチサキ"), 1)
        i = t.index("ミチサキ")
        para = t[t.rindex("<p>", 0, i):t.index("</p>", i)]
        for phrase in ("運営者が作っている別のサイト", "くらしの助け舟のページではありません", "「すぐ閉じる」がなく",
                       "ブラウザの中に残ります", f'href="{INTRO_REL[:-len("index.html")]}#{INTRO_ID}"'):
            self.assertIn(phrase, para, phrase)


if __name__ == "__main__":
    unittest.main()
