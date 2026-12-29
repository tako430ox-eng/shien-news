"""運営者が作っている別のサイト「ミチサキ」への案内（2026-12-28 運営者の依頼：新しく作ったサイトを足す。docs/michisaki.md）。

ミチサキは、くらしの助け舟のページではない。ミチサキには「すぐ閉じる」がなく、入れた内容がブラウザに残る。
2026-12-28 は、トップと入口のページ（host-root）の行を、当サイトの中の案内（/shigoto/#kuraberu）へ行く形で公開した。
2026-12-29 に運営者が、行から直接ミチサキへ移る形を選んだ（移る前に注意を読めなくなることを示したうえでの選択）。
このため、ミチサキへ移るリンクは、トップの行、入口のページの行、案内の中のボタン（開く前に知っておくことの下）の3つ。
行は、説明と右端の印で、別のサイトだと分かるようにする。開く前に知っておくことと消し方は、案内の節に残し、
行のあるページ（トップは行のすぐ下の小さな1行、入口のページは、押すと開く質問の欄）から、そこへ行けるようにする。
ここでは、(1) どこに出て、どこに出ないか、(2) ミチサキへ移るリンクがその3つだけか、(3) 書き方が違う設定で build が止まるか、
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
GOOD_ROW = f'<a class="route route-sister" href="{URL}" rel="noopener">'            # トップの行
GOOD_ENTRANCE_ROW = f'<a class="row" href="{URL}" rel="noreferrer">'                # 入口のページの行（そのページには、送り元を渡さない指定がないので rel で止める）
NOTE_TEXT = "別のサイト「ミチサキ」を開く前に知っておくことと、使ったあとの消し方"   # トップの行のすぐ下の小さな1行（案内の節へ）
NOTE_HTML = 'を開く前に知っておくことと、<span class="nw">使ったあとの消し方</span>'   # 狭い幅で「消し方」が語の途中で折れないよう、まとめてある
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
            "route_desc が長い": dict(route_desc="別のサイト「ミチサキ」へ移ります"),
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
        self.assertNotIn("route-note", site.guides_html())   # 行のすぐ下の小さな1行も出ない

    def test_row_text_is_escaped(self):
        row = site_with(name='ミ<"&', route_title='a<b>"&', route_desc='別のサイト ミ<"&').sister_rows(MICHI["group"])
        self.assertIn("a&lt;b&gt;&quot;&amp;", row)
        self.assertIn("別のサイト ミ&lt;&quot;&amp;", row)
        self.assertNotIn("<b>", row)
        # 行のすぐ下の小さな1行にも、名前が字のまま入らない
        note = site_with(name='ミ<"&', route_desc='別のサイト ミ<"&').sister_notes(MICHI["group"])
        self.assertIn("別のサイト「ミ&lt;&quot;&amp;」", note)
        self.assertNotIn('ミ<"&', note)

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

    def test_top_row_is_last_in_its_group_and_goes_straight_to_the_other_site(self):
        t = self.index
        i = t.index(f'id="routes-{MICHI["group"]}"')
        ul = t[i:t.index("</ul>", i)]
        rows = re.findall(r'<li><a class="route[^"]*" href="([^"]+)"', ul)
        self.assertEqual([r.rstrip("/").rsplit("/", 1)[-1] for r in rows[:-1]], ["shigoto", "tatenaoshi"])
        self.assertEqual(rows[-1], URL)
        row = ul[ul.rindex("<li>"):]
        self.assertIn(GOOD_ROW, row)
        self.assertNotIn("target=", row)   # 同じ画面で開く（「戻る」で戻れる）
        self.assertIn(f'<span class="route-title">{MICHI["route_title"]}</span>', row)
        self.assertIn(f'<span class="route-desc">{MICHI["route_desc"]}</span>', row)
        self.assertIn(build.Site.ROUTE_ICONS[MICHI["route_icon"]], row)
        # 行だけで、別のサイトへ移ると分かる：説明に「別のサイト」と名前、右端は外へ出る印（進む矢印ではない）
        self.assertIn("別のサイト", MICHI["route_desc"])
        self.assertIn(MICHI["name"], MICHI["route_desc"])
        self.assertTrue(row.rstrip().endswith(build.Site.ROUTE_OUT + "</a></li>"), row[-200:])
        self.assertNotIn(build.Site.ROUTE_ARROW, row)
        self.assertNotEqual(build.Site.ROUTE_OUT, build.Site.ROUTE_ARROW)
        # 印は絵だけ（読み上げない、Tab で止まらない）。大きさと線の指定は、進む矢印と同じ名前から受ける
        self.assertEqual(build.Site.ROUTE_OUT.split("<path")[0], build.Site.ROUTE_ARROW.split("<path")[0])
        self.assertTrue(build.Site.ROUTE_OUT.startswith('<svg class="route-arrow" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'))
        self.assertEqual(t.count(build.Site.ROUTE_OUT), len(SISTERS))   # このサイトのページへの行には、外へ出る印を付けない
        # このサイトのページへの入口の数え方は変わらない（別のサイトへの行は別の名前で数え分ける）
        self.assertEqual(len(re.findall(r'<a class="route" href="[^"]+">', t)), len([x for x in CFG["tools"] if x.get("guide_title")]))
        self.assertEqual(len(re.findall(r'<a class="route route-sister"', t)), len(SISTERS))

    def test_top_has_a_small_line_right_under_the_group_that_leads_to_the_cautions(self):
        # 行から直接移るので、開く前に知っておくことと消し方への道を、行のあるまとまりのすぐ下に置く（行の行き先は変えない）
        t = self.index
        i = t.index(f'id="routes-{MICHI["group"]}"')
        end_ul = t.index("</ul>", i) + len("</ul>")
        note = f'<p class="small route-note"><a href="{INTRO}">別のサイト「ミチサキ」{NOTE_HTML}</a></p>'
        self.assertEqual(text_of(note), NOTE_TEXT)   # 読む字は、リンクの文字で行き先の中身が分かる1文
        self.assertEqual(t[end_ul:].lstrip()[:len(note)], note)
        self.assertEqual(t.count("route-note"), len(SISTERS))
        between = t[end_ul:t.index('<ul class="checks"')]   # 行のまとまりと約束のあいだにあるのは、この1行だけ。別のサイトへは移らない
        self.assertEqual(between.strip(), note)
        self.assertEqual(links(between), [])
        # 押せる高さを取る（1行のときも 44px 以上）
        css = (ROOT / "assets" / "site.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"\.route-note a \{[^}]*display: inline-block;[^}]*padding-block: 10px;")
        # まとめた語にも、リンクの下線が続く（.nw は inline-block で、何もしないと、そこだけ下線が消える）。
        # nowrap にはしない（幅 320px・文字2倍で横にはみ出す。scripts/design_audit.cjs が知らせる）
        self.assertRegex(css, r"\.route-note \.nw \{ text-decoration: inherit; \}")
        # 約束の2行は、どのサイトの約束かを字で言う（すぐ上に、別のサイトへ移る行があるため）
        checks = t[t.index('<ul class="checks"'):]
        checks = checks[:checks.index("</ul>")]
        self.assertLess(t.index(note), t.index('<ul class="checks"'))
        self.assertEqual(re.findall(r"<li>(.{6})", checks), ["このサイトは", "このサイトの"])

    def test_links_to_the_other_site_are_only_the_top_row_and_the_introduction(self):
        found = {rel: links(page) for rel, page in self.pages.items() if links(page)}
        self.assertEqual(found, {"index.html": [GOOD_ROW], INTRO_REL: [GOOD_BUTTON]})
        # リンクでなくても、アドレスが出るのは、トップの行、案内、運営者のページ（見分けるためのアドレスの表示）だけ
        shown = {rel: page.lower().count("michisaki") for rel, page in self.pages.items() if "michisaki" in page.lower()}
        self.assertEqual(shown, {"index.html": 1, INTRO_REL: 1, "unei.html": 1})
        # スクリプトやスタイルから差し込むこともしない
        for f in self.out.rglob("*"):
            if f.suffix in (".js", ".css", ".json", ".xml", ".txt", ".webmanifest"):
                self.assertNotIn("michisaki", f.read_text(encoding="utf-8").lower(), str(f.relative_to(self.out)))

    def test_where_the_other_site_is_mentioned_and_what_leads_to_the_introduction(self):
        named = sorted(rel for rel, page in self.pages.items() if "ミチサキ" in page)
        self.assertEqual(named, ["hajimete.html", "index.html", INTRO_REL, "unei.html"])
        to_intro = {rel: len(re.findall(rf'<a\b[^>]*href="[^"]*#{INTRO_ID}"', page)) for rel, page in self.pages.items()}
        self.assertEqual({rel: n for rel, n in to_intro.items() if n},
                         {"index.html": 1, "hajimete.html": 1, "unei.html": 1, INTRO_REL: 3})   # トップは、行のすぐ下の小さな1行（行そのものは直接移る）。案内のページの中は、3つの場面から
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
        for rel in ("index.html", INTRO_REL):
            self.assertIn('<meta name="referrer" content="no-referrer">', self.pages[rel], rel)
            self.assertNotIn("<base", self.pages[rel].lower(), rel)   # リンクの開き方や行き先を、まとめて変える指定を入れない（同じ画面で開く）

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

    def test_row_is_last_in_third_group_and_goes_straight_to_the_other_site(self):
        body = self.html[self.html.index("<body"):]
        i = body.index('<details class="fold" id="korekara-list">')
        fold = body[i:body.index("</details>", i)]
        rows = re.findall(r'<li><a class="row" href="([^"]+)"', fold)
        self.assertEqual(rows, ["/shien-news/shigoto/", "/shien-news/tatenaoshi/", URL])
        row = fold[fold.rindex("<li>"):]
        self.assertIn(GOOD_ENTRANCE_ROW, row)
        self.assertNotIn("target=", row)
        title = re.search(r'<span class="row-title">(.*?)<span class="row-sub">(.*?)</span></span><svg', row, re.S)
        self.assertEqual(title.group(1), MICHI["route_title"])
        self.assertEqual(text_of(title.group(2)), MICHI["route_desc"])   # 折れる所を決める span は入っていてよい
        self.assertIn(build.Site.ROUTE_ICONS[MICHI["route_icon"]], row)
        # 右端は、トップの行と同じ、外へ出る印。このページのほかの行には付けない
        out_path = re.search(r'<path d="([^"]+)"/>', build.Site.ROUTE_OUT).group(1)
        self.assertIn(f'<svg class="row-arrow" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="{out_path}"/></svg></a></li>', row)
        self.assertEqual(self.html.count(out_path), 1)
        # 畳んでいるあいだに見える名前の並びにも入れる
        self.assertIn(f'暮らしを立て直す、{MICHI["route_title"]}</span>', fold)
        # 説明の行は、名前の下に別の行で出す
        self.assertRegex(self.html, r"\.row-sub \{[^}]*display: block")

    def test_entrance_has_one_link_to_the_other_site_and_tells_where_the_cautions_are(self):
        self.assertEqual(links(self.html), [GOOD_ENTRANCE_ROW])
        self.assertEqual(self.html.lower().count("michisaki"), 1)
        self.assertNotIn("<base", self.html.lower())  # 相対のリンクの行き先を、まとめて変える指定を入れない
        # 行から直接移るので、同じページの、押すと開く質問の欄（div.faq）に、行の名前で探せる質問を1つ置く：
        # 別のサイトであること、残って次に開いた人に見えること、注意と消し方の場所（本サイトの中だと分かるリンクの文字）
        faq = self.html[self.html.index('<div class="faq">'):]
        faq = faq[:faq.index("</section>")]
        q = f'<summary>「{MICHI["route_title"]}」を押すと、どこへ移りますか</summary>'
        self.assertEqual(faq.count(q), 1)
        i = faq.index(q)
        answer = faq[i:faq.index("</details>", i)]
        intro_path = INTRO[len("https://tako430ox-eng.github.io"):]
        for phrase in ("運営者が作っている別のサイト「ミチサキ」に移ります", "くらしの助け舟のページではありません", "「すぐ閉じる」がありません",
                       "結果を見たときなどに、この端末のブラウザの中に残り", "次に同じブラウザでミチサキを開いた人に見えます", "運営者には送られません",
                       f'本サイトの<a href="{intro_path}">「仕事を探す・学び直す」のページの「仕事ごとの準備を比べたいとき」</a>に書いています'):
            self.assertIn(phrase, answer, phrase)
        self.assertEqual(self.html.count("ミチサキ"), answer.count("ミチサキ") + 1)   # ほかは、行の説明の1回だけ
        # となりの質問の「保存の操作をしたときだけ」は、本サイトの話だと字で言う（ミチサキは、保存しなくても結果を出すと残る）
        self.assertIn("本サイトで、書いたメモなどがこの端末に残るのは、一部のページで保存の操作をしたときだけです。", faq)
        # 質問は開いたときだけ読める形（details）で、見出しの字に行の名前がある
        self.assertRegex(faq, r"<details>\s*" + re.escape(q))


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
        self.assertIn("消し方", key)   # 行から直接移った人が、あとから消し方を探す所でもある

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
        self.assertIn(f'トップと入口のページの「{MICHI["route_title"]}」の行は、ミチサキに直接移ります', sec)   # 行がどこへ行くかを、ここにも書く
        self.assertIn("次に同じブラウザでミチサキを開いた人に見えます", sec)   # 残ることを書く所では、次に開いた人に見えることまで書く
        self.assertIn("開く前に知っておくことと、残った内容の消し方は", sec)
        # 正しいページの見分け方：くらしの助け舟のアドレスの説明は変えない。ミチサキのことは混ぜない
        addr = self.section(self.unei, "<h2>正しいページの見分け方</h2>")
        self.assertIn("くらしの助け舟の正しいアドレスは、<b>https://tako430ox-eng.github.io/shien-news/</b> で始まるものだけです。", addr)
        self.assertNotIn("ミチサキ", addr)
        self.assertIn("運営者が作っている別のサイトへ移る行も1つあります", addr)   # 入口のページの説明（そのページから、別のサイトへ移る行がある）

    def test_hajimete_mentions_it_outside_the_list_and_points_to_the_introduction(self):
        t = self.hajimete
        self.assertEqual(links(t), [])
        i = t.index("ミチサキ")
        para = t[t.rindex("<p>", 0, i):t.index("</p>", i)]
        self.assertEqual(t.count("ミチサキ"), para.count("ミチサキ"))   # 書くのは、この1段落だけ
        for phrase in ("運営者が作っている別のサイト", "くらしの助け舟のページではありません",
                       f'トップの「{MICHI["route_title"]}」の行を押すと、ミチサキに直接移ります', "ミチサキには「すぐ閉じる」がなく",
                       "ブラウザの中に残り", "次に同じブラウザでミチサキを開いた人に見えます",
                       "開く前に知っておくことと、残った内容の消し方は", f'href="{INTRO_REL[:-len("index.html")]}#{INTRO_ID}"'):
            self.assertIn(phrase, para, phrase)


if __name__ == "__main__":
    unittest.main()
