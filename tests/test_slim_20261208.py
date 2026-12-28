"""無駄取り（2026-12-08、コタローさんの依頼：削る・省く・畳むで、ページを短くする）。scripts/slim.py の、押すと開く行（fold_rows）とページの下の行（fold_foot）。

確かめること：畳んでも文・連絡先が減っていない、id は行に付いている、行の中に畳んだ欄がない、
#… で来たとき・印刷の前に開く仕組み（EXIT_SCRIPT）がそのページにある、ページの下の無償の説明が行の中に残っている。
見出しのある本文行は summary の外に見出しを置き、JavaScript が動かないときは全文を出す。
ブラウザの役割・開閉状態とフォーカスは、別のブラウザ回帰テストで検査する。
"""
import importlib
import re
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path

from html_helpers import Document, disclosure_parts, element, without_more_bodies

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import slim  # noqa: E402
from disclosure import heading_disclosures  # noqa: E402

MODULES = [p.stem for p in sorted((ROOT / "scripts").glob("make_*.py")) if "ROWS = " in p.read_text(encoding="utf-8")]


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def text_of(html: str) -> str:
    p = _Text()
    p.feed(html)
    return re.sub(r"\s+", "", "".join(p.out))


SAMPLE = """<main id="main" class="prose">
<h2 id="a">一つ目</h2>
<p>中身A <a href="tel:188">188</a></p>
<h3>小見出し</h3>
<p>中身A2</p>
<h2>二つ目の見出し</h2>
<p>中身B</p>
<!--row-end-->
<p>行に入れない文</p>
<p class="small">このページは、専門家の監修を受けたものではありません。</p>
</main>
<footer class="foot">
 <p>このページは無償で提供しています。手数料を求める業者には注意してください。<a href="tel:188">188</a></p>
</footer>"""


class TestSlimUnit(unittest.TestCase):
    def test_fold_rows_keeps_text_and_moves_id(self):
        out = slim.fold_rows(SAMPLE, [("a", "一つ目"), ("b", "二つ目")], {"a": "要点"})
        for ident, title in (("a", "一つ目"), ("b", "二つ目の見出し")):
            row = element(out, ident)
            self.assertEqual(row.tag, "div")
            self.assertIn("data-disclosure", row.attrs)
            self.assertTrue(row.has_class("more-sec"))
            self.assertEqual(row.children[0].tag, "h2")
            self.assertEqual(row.children[0].inner, title)
            self.assertTrue(row.children[0].has_class("disclosure-heading"))
            self.assertNotIn("<summary", row.html)
        key = element(out, "a-key")
        self.assertEqual(key.tag, "p")
        self.assertTrue(key.has_class("more-key"))
        self.assertEqual(key.inner, "要点")
        self.assertNotIn("row-end", out)
        self.assertEqual(text_of(out).replace("要点", ""), text_of(SAMPLE))
        self.assertIn("小見出し", disclosure_parts(out, "a")[1])  # 下の段の見出しは行の中に残る
        self.assertNotIn("行に入れない文", disclosure_parts(out, "b")[1])

    def test_visible_text_helper_keeps_the_full_nested_panel_boundary(self):
        page = '<h2>見出し</h2><div class="more-body"><div>内側</div><p>本文の後半</p></div><p>常時表示</p>'
        outside = without_more_bodies(page)
        self.assertEqual(outside, '<h2>見出し</h2><p>常時表示</p>')

    def test_existing_headed_rows_keep_all_content_and_native_disclosures(self):
        body = '<div><p>内部の箱</p></div><p><a href="tel:188">188</a> 後半の説明</p>'
        native = '<details class="more" id="native"><summary>補足<span class="more-key">期限</span></summary><div class="more-body">本文</div></details>'
        page = ('<details class="more" id="first"><summary><h3>条件を<b>確かめる</b></h3>'
                '<span class="more-key">14日以内</span></summary><div class="more-body">' + body + '</div></details>'
                '<details class="more more-sec" id="second"><summary><h2>次の見出し</h2></summary><div class="more-body">次の本文</div></details>'
                + native)
        out = heading_disclosures(page)
        self.assertEqual(text_of(out), text_of(page))
        self.assertEqual(disclosure_parts(out, "first")[1], body)
        self.assertEqual(disclosure_parts(out, "second")[1], "次の本文")
        self.assertIn("14日以内", disclosure_parts(out, "first")[0])
        self.assertIn(native, out)
        self.assertEqual(heading_disclosures(out), out)

    def test_fold_rows_stops_on_missing_or_nested(self):
        with self.assertRaises(AssertionError):
            slim.fold_rows(SAMPLE, [("zz", "ない見出し")])
        nested = SAMPLE.replace("<p>中身B</p>", "<details><summary>x</summary>y</details>")
        with self.assertRaises(AssertionError):
            slim.fold_rows(nested, [("b", "二つ目")])
        with self.assertRaises(AssertionError):
            slim.fold_rows(SAMPLE, [("a", "一つ目")], {"b": "行のない要点"})

    def test_heading_conversion_does_not_silently_skip_formatted_or_unsupported_rows(self):
        page = '<details class="more" id="a"><summary>\n<h2>見出し</h2></summary><div class="more-body">本文</div></details>'
        self.assertEqual(disclosure_parts(heading_disclosures(page), "a")[1], "本文")
        with self.assertRaises(AssertionError):
            heading_disclosures(page.replace('<h2>', '<h2 class="future-shape">'))
        with self.assertRaises(AssertionError):
            heading_disclosures(page + '<p id="a-panel">既存の行き先</p>')

    def test_fold_foot(self):
        out = slim.fold_foot(SAMPLE)
        self.assertIn('<details class="foot-more"><summary>無償です。手数料を求める業者に注意</summary><p>このページは無償で提供しています。', out)
        self.assertEqual(text_of(out).replace("無償です。手数料を求める業者に注意", ""), text_of(SAMPLE))


def rows_of(m, rel):
    """そのページの (行の一覧, 要点)。支える人へ（make_sasaeru）はページごとに持つ。"""
    if hasattr(m, "PAGE_ROWS"):
        path = "sasaeru/" + rel[:-len("index.html")]
        return m.PAGE_ROWS.get(path, []), m.PAGE_ROW_KEYS.get(path, {})
    return m.ROWS, m.ROW_KEYS


class TestSlimPages(unittest.TestCase):
    def test_modules_found(self):
        self.assertGreaterEqual(len(MODULES), 9, MODULES)
        self.assertIn("make_sasaeru", MODULES)

    def test_rows_on_every_page(self):
        for name in MODULES:
            m = importlib.import_module(name)
            for rel, page in m.render().items():
                rows, keys = rows_of(m, rel)
                for hid, text in rows:
                    row = element(page, hid)
                    self.assertIn("data-disclosure", row.attrs, (name, rel, hid))
                    self.assertTrue(row.has_class("more"), (name, rel, hid))
                    self.assertIn(row.children[0].tag, ("h2", "h3", "h4"), (name, hid))
                    self.assertTrue(row.children[0].has_class("disclosure-heading"), (name, hid))
                    self.assertIn(text, row.children[0].inner, (name, hid))
                    visible, body = disclosure_parts(page, hid)
                    self.assertNotIn("<details", body, (name, hid))  # 行の中に畳んだ欄を入れない（C6）
                    self.assertFalse(any("data-disclosure" in n.attrs for n in Document(body).nodes), (name, hid))
                    self.assertEqual(page.count(f'id="{hid}"'), 1, (name, hid))
                    # 緊急の案内は、ここで畳んだ行の中に入れない（C6。大見出しの下の緊急の行 C15 は別）
                    for urgent in ("今夜寝る場所がない", "今日・明日の食べ物", "今日の食べ物", "tel:110", "tel:119"):
                        self.assertNotIn(urgent, body, (name, hid, urgent))
                    if hid in keys:
                        key = element(page, hid + "-key")
                        self.assertEqual(key.tag, "p", (name, hid))
                        self.assertTrue(key.has_class("more-key"), (name, hid))
                        self.assertEqual(key.inner, keys[hid], (name, hid))
                        self.assertIn(key.html, visible, (name, hid))
                # #… で来たとき・印刷の前に開く（quick_exit.py の EXIT_SCRIPT）
                self.assertIn("main details.more", page, (name, rel))
                self.assertIn("[data-disclosure]", page, (name, rel))
                self.assertNotIn("row-end", page, (name, rel))

    def test_foot_keeps_free_note(self):
        for name in MODULES:
            m = importlib.import_module(name)
            for rel, page in m.render().items():
                foot = page[page.index("<footer"):page.index("</footer>")]
                self.assertEqual(foot.count('<details class="foot-more">'), 1, (name, rel))
                more = foot[foot.index('<details class="foot-more">'):]
                more = more[:more.index("</details>")]
                self.assertIn("このページは無償で提供しています。", more, (name, rel))
                self.assertIn("出典と確認日", foot, (name, rel))

    def test_pages_on_disk_match(self):
        for name in MODULES:
            m = importlib.import_module(name)
            for rel, page in m.render().items():
                self.assertEqual((m.OUT / rel).read_text(encoding="utf-8"), page, (name, rel))


class TestSlimBuiltSite(unittest.TestCase):
    """3本目：トップ・新着の一覧・家賃編。作ったサイトで確かめる。"""

    @classmethod
    def setUpClass(cls):
        import subprocess
        import tempfile
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "site"
        subprocess.run([sys.executable, str(ROOT / "scripts/build.py"), "--out", str(cls.out)], check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def page(self, rel):
        return (self.out / rel).read_text(encoding="utf-8")

    def test_long_lists_fold_older_items_without_dropping(self):
        import json
        sys.path.insert(0, str(ROOT / "scripts"))
        for rel in ("talk.html", "other.html"):
            t = self.page(rel)
            cards = t.count('<li class="card')
            if 'id="older"' not in t:
                self.assertLessEqual(cards, 60, rel)  # 少ないときは畳まない
                continue
            m = re.search(r'<details class="more more-sec" id="older"><summary>もっと前のお知らせ（(\d+)件）を見る</summary>', t)
            self.assertTrue(m, rel)
            older = t[m.end():t.index("</details>", m.end())]
            self.assertEqual(older.count('<li class="card'), int(m.group(1)), rel)
            shown = t[:m.start()].count('<li class="card')
            self.assertGreaterEqual(shown, 30, rel)
            self.assertEqual(shown + int(m.group(1)), cards, rel)
            # 同じ日の分は、開いている側と畳んだ側に分けない
            last_open = re.findall(r'<h2 class="day">([^<]+)</h2>', t[:m.start()])[-1]
            self.assertNotIn(f'<h2 class="day">{last_open}</h2>', older, rel)
            self.assertIn("main details.more", t, rel)  # 印刷の前に開く

    def test_help_list_points_to_top_once(self):
        for rel in ("news.html", "talk.html", "other.html", "about.html"):
            t = self.page(rel)
            sec = t[t.index('<section class="box help" id="help">'):]
            sec = sec[:sec.index("</section>")]
            self.assertEqual(sec.count('<li class="tool">'), 1, rel)
            self.assertIn("困りごとから、相談先と次の一歩を探す（くらしの助け舟のトップ）", sec, rel)
            self.assertIn("110番・119番", sec, rel)
        # 分野のページは、その分野の相談ページを出す（今までどおり）
        self.assertIn('<li class="tool">', self.page("t/housing.html"))

    def test_top_news_intro_is_brief_but_keeps_caveats(self):
        t = self.page("index.html")
        news = t[t.index('id="news"'):]
        intro = news[:news.index("</p>")]
        for must in ("国の機関の公式ページから1日2回", "見出しは公式のまま", "各機関の掲載日", "間違うことがあります"):
            self.assertIn(must, intro)
        self.assertNotIn("分けています", intro)
        self.assertIn("分けています", self.page("news.html"))  # 分け方の説明は一覧に残す

    def test_survey_block_keeps_promises(self):
        t = self.page("kosodate/index.html")
        sv = t[t.index('<section class="survey'):]
        sv = sv[:sv.index("</section>")]
        for must in ("感想のアンケートに答える（任意・1分）", "このページで選んだ内容やメモは送られません", "名前や連絡先は聞きません", "unei.html#kansou"):
            self.assertIn(must, sv)
        self.assertIn("運営者に届くのは、送信したアンケートの答えだけです", self.page("unei.html"))

    def test_yachin_foot(self):
        t = self.page("yachin/index.html")
        foot = t[t.rindex("<footer"):]
        self.assertIn("入力した内容を運営者へ送信する機能はありません。", foot[:foot.index("<details")])  # 約束は開いたまま
        more = foot[foot.index('<details class="foot-more">'):]
        more = more[:more.index("</details>")]
        for must in ("このページは無償で提供しています。", "お金を求める人に注意してください。", 'href="tel:188"'):
            self.assertIn(must, more)
        self.assertIn("details.fold, details.foot-more", t)  # 印刷の前に開く



class TestSlimBody(unittest.TestCase):
    """2026-12-08（4本目）：失業編の年金・給付制限・解雇の説明と、家賃編の2つの欄を行に。期限は行の見出しに出す。"""

    @classmethod
    def setUpClass(cls):
        cls.s = (ROOT / "pages" / "shitsugyo" / "index.html").read_text(encoding="utf-8")
        cls.y = (ROOT / "pages" / "yachin" / "index.html").read_text(encoding="utf-8")

    def row(self, text, id_):
        return disclosure_parts(text, id_)

    def test_shitsugyo_rows_show_deadlines_outside_panel(self):
        for id_, key, inside in (
            ("nenkin-1go", "退職日の翌日から14日以内", "市区町村の国民年金の窓口に届け出てください"),  # 2026-12-28 電子申請の案内を外した
            ("nenkin-3go", "扶養に入った日から14日以内", "第3号被保険者の届出"),
            ("nenkin-tsugi", "間が空くとき", "国民年金の手続きが要ります"),
            ("nenkin-haigusha", "配偶者も", "国民年金（第1号）の手続きが必要です"),
            ("hw-65", "受け取り方と条件が違います", "30日分か50日分"),
            ("seigen", "3か月", "申し出には期限があります"),
            ("notyet-kaiko", "30日前に予告", "30日分以上の平均賃金"),
            ("notyet-soudan", "予約は不要", "総合労働相談コーナーの一覧"),
        ):
            summary, body = self.row(self.s, id_)
            self.assertIn(key, summary, id_)
            self.assertIn(inside, body, id_)
            self.assertNotIn("<details", body, "行の中に畳んだ欄を入れない")
            self.assertFalse(any("data-disclosure" in n.attrs for n in Document(body).nodes), id_)

    def test_shitsugyo_keeps_must_read_lines_open(self):
        main = self.s[self.s.index('<main id="main"'):self.s.index("</main>")]
        outside = without_more_bodies(main)
        for must in ("その場で署名しないでください", "原則1か月", "失業している日が通算7日になるまで",
                     "払うのが難しいときは、早めに免除を申請できます", "不正受給", "離職した日の翌日から1年"):
            self.assertIn(must, outside, must)

    def test_shitsugyo_training_deadline_visible_and_source_in_row(self):
        summary, body = self.row(self.s, "seigen")
        self.assertIn("5年間に2回以上の人などは3か月", summary)
        self.assertIn("申し出に期限があります", summary)
        self.assertIn('href="https://www.mhlw.go.jp/content/001441564.pdf#page=2"', body)
        for w in ("2025年4月1日以降に始めた", "辞める前の1年以内", "途中でやめた訓練は除く", "重責解雇）は対象外",
                  "最初の認定日まで", "始めた日のすぐあとの認定日まで", "受け取れないことがあります", "領収書"):
            self.assertIn(w, body)
        self.assertNotIn("受け取れなくなります", body)

    def test_shitsugyo_insured_period_is_not_employment_tenure(self):
        section = self.s.split('id="hellowork"', 1)[1].split('id="hw-65"', 1)[0]
        for term in ("（被保険者期間）が通算12か月", "契約の更新を望んだのに更新されなかった人", "通算6か月", "11日以上", "80時間以上", "勤めた月数と同じにならない"):
            self.assertIn(term, section)

    def test_yachin_rows(self):
        summary, body = self.row(self.y, "noCallEntryRow")
        self.assertIn("電話も外出もむずかしく、頼める人もいないとき", summary)
        self.assertIn('id="noCallEntry"', body)
        summary, body = self.row(self.y, "supporterTip")
        self.assertIn("隣で支える人へ", summary)
        self.assertIn('href="../sasaeru/"', body)
        self.assertIn("details.fold", self.y[self.y.index('"beforeprint"'):][:300], "印刷の前に行を開く")

    def test_yachin_when_question_only_for_jobloss(self):
        """2026-12-08 コタローさん了承：「いつごろ」の質問は「仕事を辞めた・失った」を選んだ人にだけ出す。ほかの質問は減らさない。"""
        self.assertIn('{ id: "when", onlyIf: ["reason", "jobloss"], q: "仕事を失ったのはいつごろですか"', self.y)
        self.assertEqual(self.y.count("onlyIf: ["), 1)
        self.assertIn("if (d && q.onlyIf) { d.hidden = !qShown(q);", self.y)
        self.assertIn("if (d && !d.hidden && !state.a[q.id]) { d.open = true; return; }", self.y)
        self.assertIn("details.q[hidden] { display: none; }", self.y)
        self.assertIn('(has("reason", "jobloss") && unset("when"))', self.y)
        block = self.y[self.y.index("var QUESTIONS = ["):self.y.index("function has(")]
        self.assertEqual(len(re.findall(r'\{ id: "\w+",', block)), 10)
        self.assertIn('{ id: "outlook", q: "これから収入が戻る見込みはありますか"', block)


if __name__ == "__main__":
    unittest.main()
