"""消す操作で端末に残る印（削除の世代のキー）のことを、画面の説明に書く（2026-12-28）。

- 家賃編、お酒・ギャンブル、仕事の3ページは、消す操作のたびに、削除の世代のキー（…-epoch-v1）を
  端末に書く。保存していなくても書く（docs/review-20261205-rereview.md の追記）。
  お酒・ギャンブルは、保存がオンの間に記録を1件消すと、別のキー（…-deleted-v1）に目印を書く。
- それまで、はじめての方へ、運営者のページ、仕事のページ、入口のページは、端末に残るのは保存の操作を
  したときだけ、と読める書き方だった。
- 見ること：
  - 4つのページの、印の箇条・段落に、印が残ること、選んだ内容や書いた内容は入らないことが書いてある。
    作ったサイトにも出る。
  - 残るのは保存したときだけ、という文が、書いた内容の話だと分かる形になっている（4ページを同じ形で見る）。
  - はじめての方へ、運営者、入口の3ページに、保存していなくても残る、と書いてある。
  - 印の箇条・段落の中で、このサイトの画面、のほかは、出ない・見えない、と言い切らない
    （ブラウザの設定の画面に、このサイトのアドレスが出ることがある）。
  - シークレットモードの文が、条件ごと、運営者のページとはじめての方へにある。
  - 運営者のページの印の箇条が、見える所・開く行の見出しの下の要点・畳んだ中に分かれていて、
    それぞれに決めた文がある。
  - 作ったサイトで、スクリプトが保存場所を使うのが、説明に名前のある3ページだけ。
    3ページが保存場所へ書く呼び出し（setItem の1つ目の引数）と、キーの名前を決める行が、決めたものだけ。
  - 運営者のページの「印が残る操作」に名前のある操作と、ページのスクリプトで世代を作る所が、
    ページごとにそろう。世代を作る所を変えたら、ここが落ちる。説明の「印が残る操作」も直す。
  - 1件だけ消したときの目印を書く呼び出しと消す行が、決めた所にある
    （動きは tests/multitab.browser.cjs の「1件削除の目印」が見る）。
  - 印を消すために、このサイトのデータをブラウザで消すことを勧めない（同じ場所に、ほかの道具のデータもある。
    消すと、世代もなくなる）。
- 見ないこと（文字の照合では拾えない）：
  - 残るのは保存したときだけ、という言い切りを、別の言い方で足したとき。「残ります」のあとに、
    打ち消しや条件を続けたとき。
  - 出ない・見えない、の別の言い方（表示されない、分からない、など）。
  - window["local" + "Storage"] のような別名で書く形。document['cookie'] のような書き方。
    下の OTHER_STORAGE に名前のない置き場所。
  - 目印を書く条件を、文字の残る形で変える書き換え（動きのテストが見る）。
  - 「記録を消して」「履歴を消して」のように、データという語を使わない勧め。
- 画面の文を、そのままの文字で照らす所がある（下の MARK などと、運営者のページの語）。文を変えるときは、
  このテストも一緒に直す。
- スクリプトの呼び出しは、// の行コメントを外してから数える。/* */ と HTML のコメントは外さない。
  保存場所を使うページの照合は、コメントを外さずに、<script> の中身と on… の属性と .js を読む
  （コメントに localStorage と書いても落ちる。// を外すと、文字列の中の // の後ろを見逃すため）。
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402

MARK = "消したことを示す短い印"
NOT_CONTENT = "選んだ内容や書いた内容は入りません"
# 印が「残ります」まで書いてある（残らない、と書き換えたら落ちる）
STAYS = re.compile(r"消したことを示す短い印[^。]{0,60}残ります")
# このサイトのデータをブラウザで消す勧め（名詞と、消す・削除の動詞の組）
ASK_TO_CLEAR = re.compile(
    r"(サイト|Cookie|クッキー|閲覧|履歴)[^。」]{0,12}(データ|情報|保存内容|ストレージ|キャッシュ)[^。」]{0,12}(消去|消す|消し|消せ|削除)"
    r"|サイトデータ|閲覧データ"
)
# 3ページが使うのは localStorage だけ。ほかの置き場所に書き始めたら、説明も見直す
OTHER_STORAGE = re.compile(
    r"sessionStorage|indexedDB|document\.cookie|cookieStore|\bcaches\.|navigator\.storage|openDatabase|serviceWorker"
)
STORAGE = re.compile(r"localStorage|" + OTHER_STORAGE.pattern)
THREE = ["sake-gamble/index.html", "shigoto/index.html", "yachin/index.html"]
# 3ページが端末に書くキー。名前を決める行と、保存場所へ書く呼び出し（setItem の1つ目の引数）。
# 足したら、運営者のページの説明（#nyuryoku の箇条）も見直す
KEYDEFS = {
    "pages/yachin/index.html": {"KEY": "yachin-tsugi-no-ippo-v1", "EPOCH_KEY": "yachin-tsugi-no-ippo-epoch-v1"},
    "pages/shigoto/index.html": {"KEY": "shigoto-memo-v1", "EPOCH_KEY": "shigoto-memo-epoch-v1"},
    "pages/sake-gamble/index.html": {
        "KEY": "recovery-step-records-v1",
        "EPOCH_KEY": "recovery-step-epoch-v1",
        "TOMB_KEY": "recovery-step-deleted-v1",
    },
}
WRITES = {
    "pages/yachin/index.html": ["EPOCH_KEY", "KEY"],
    "pages/shigoto/index.html": ["EPOCH_KEY", "KEY"],
    "pages/sake-gamble/index.html": ["EPOCH_KEY", "KEY", "TOMB_KEY", "k"],
}
SECRET = (
    "シークレットモード（プライベートブラウズ）で開いたときは、その画面をすべて閉じると、印も残りません。"
    "ほかのサイトを開いているシークレットモードの画面も含みます。"
)
SETTINGS = "ブラウザの設定の画面に、このサイトのアドレスが出ることがあります"
ONLY_SAVING = r"(?<!書いた内容が)(?<!書いた内容を)(?<!書いたメモなどがこの)端末に(残る|残せる|残す)のは[^。]{0,80}だけ"


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def text_of(html):
    """タグを外した文字（見出しや箇条をまたいで語を探すため）。"""
    return re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", html))


def code(text):
    """// から行末までのコメントを外す（URL の // は残す）。"""
    return re.sub(r"(?m)(?<![:\"'/])//[^\n]*$", "", text)


def scripts_of(text, suffix=".html"):
    """スクリプトとして動く所だけ：.js は全部、HTML は <script> の中身と on… の属性。本文の文字は入れない。"""
    if suffix == ".js":
        return text
    return "\n".join(re.findall(r"(?s)<script\b[^>]*>(.*?)</script>", text) + re.findall(r"""\son\w+\s*=\s*("[^"]*"|'[^']*')""", text))


def element_at(html, start, tag):
    """start から始まる <tag> の要素を、入れ子を数えて、閉じるタグまで切り出す。"""
    depth = 0
    for m in re.finditer(rf"<(/?){tag}\b[^>]*>", html[start:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return html[start:start + m.end()]
    raise AssertionError(f"<{tag}> が閉じていない")


def block(rel):
    """印の文が入っている箇条・段落だけ（タグつき）。ほかの箇条の文に引っぱられないようにする。
    運営者のページは id="shirushi" の箇条（中の箇条も含む）。ほかは「消したことを示す短い印」のある li か p。"""
    html = read(rel)
    if rel == "pages/unei.html":
        i = html.find('<li id="shirushi">')
        assert i >= 0, '運営者のページに id="shirushi" の箇条がない'
        return element_at(html, i, "li")
    m = re.search(r"(?s)<(li|p)\b[^>]*>(?:(?!</?\1\b).)*?" + MARK + r"(?:(?!</\1>).)*</\1>", html)
    assert m, rel + "：印の文（消したことを示す短い印）の入った箇条・段落がない"
    return m.group(0)


def shirushi_parts():
    """運営者のページの印の箇条を、見える所・開く行の見出しの下の要点・畳んだ中、の3つの文字に分ける。
    4つ目は、畳んだ中の箇条を、頭の名前（「：」の前）で引ける形にしたもの（箇条の順を変えても同じ中身になる）。"""
    li = block("pages/unei.html")
    assert li.count("<details") == 1, "運営者のページ：印の箇条の開く行（details）は1つ"
    visible, rest = li.split("<details", 1)
    assert re.match(r' class="more"><summary>', rest), "運営者のページ：開く行は details.more で、開いた形（open）にしない（docs/design-standard.md の C6）"
    summary, folded = rest.split("</summary>", 1)
    key = re.search(r'(?s)<span class="more-key">(.*?)</span>', summary)
    assert key, "運営者のページ：開く行の見出しの下の要点（span.more-key）がない"
    bullets = dict(text_of(b).split("：", 1) for b in re.findall(r"(?s)<li>(.*?)</li>", folded) if "：" in text_of(b))
    return text_of(visible), text_of(key.group(1)), text_of(folded), bullets


def bullet(name):
    b = shirushi_parts()[3]
    assert name in b, f"運営者のページ：畳んだ中に「{name}：」で始まる箇条がない。名前を変えたら、このテストも直す"
    return b[name]


def between(text, start, end):
    """start から end の手前まで。見つからないときは、何を探したかを知らせる。"""
    i = text.find(start)
    assert i >= 0, f"「{start}」が見つからない。関数や見出しの名前を変えたら、このテストの切り出しも直す"
    j = text.find(end, i)
    assert j >= 0, f"「{start}」のあとに「{end}」が見つからない。順や名前を変えたら、このテストの切り出しも直す"
    return text[i:j]


class BuiltSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls._tmp.name) / "site"
        build.Site(ROOT / "data").build(cls.out)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()


class TestMarkerIsExplained(BuiltSite):
    PAGES = ("pages/hajimete.html", "pages/unei.html", "pages/shigoto/index.html", "host-root/index.html")

    def test_four_pages_say_a_marker_stays_and_has_no_content(self):
        for rel in self.PAGES:
            with self.subTest(page=rel):
                t = text_of(block(rel))
                self.assertRegex(t, STAYS)
                self.assertIn(NOT_CONTENT, t)

    def test_built_site_shows_the_explanation(self):
        for rel in ("hajimete.html", "unei.html", "shigoto/index.html"):
            with self.subTest(page=rel):
                t = text_of((self.out / rel).read_text(encoding="utf-8"))
                self.assertRegex(t, STAYS)
                self.assertIn(NOT_CONTENT, t)

    def test_pages_do_not_say_only_saving_leaves_something(self):
        # 残るのは保存したときだけ、と言えるのは、書いた内容についてだけ
        self.assertIn("書いた内容が端末に残るのは", read("pages/hajimete.html"))
        self.assertIn("書いた内容を端末に残せるのは", read("pages/unei.html"))
        self.assertIn("書いたメモなどがこの端末に残るのは", read("host-root/index.html"))
        shigoto = read("pages/shigoto/index.html")
        self.assertIn("書いた内容は、どこにも送りません。この端末に残すのも、", shigoto)
        self.assertNotIn("この端末に残すのは、", shigoto)
        # 4ページを同じ形で見る（あるページの前の言い方を、別のページに足しても落ちる）
        for rel in self.PAGES:
            with self.subTest(page=rel):
                self.assertNotRegex(text_of(read(rel)), ONLY_SAVING)

    def test_pages_say_saving_is_not_needed_for_the_marker(self):
        # 保存していない人にも印が付く。そこが抜けると、保存した人だけの話に読める
        for rel in ("pages/hajimete.html", "pages/unei.html"):
            self.assertIn("保存していなくても残ります", text_of(block(rel)), rel)
        # 入口のページは、文の全体を見る（消す操作をしても、のように、頭を変えたら落ちる）
        self.assertIn(
            "そのページで消す操作をすると、保存していなくても、消したことを示す短い印がこの端末に残ります（選んだ内容や書いた内容は入りません）。",
            text_of(block("host-root/index.html")),
        )
        # 保存していない人が印を残すのは、主に「すぐ閉じる」と「記録を消して閉じる」。消す操作に入ると書く
        self.assertRegex(text_of(block("pages/hajimete.html")), r"「すぐ閉じる」と、[^。]{0,40}「記録を消して閉じる」も、消す操作です")
        # 仕事のページは、文の全体を見る（間に、保存していたときだけ、のような条件を足したら落ちる）
        self.assertIn(
            "を押してください。消すと、消したことを示す短い印がこのブラウザに残ります（選んだ内容や書いた内容は入りません。このサイトの画面には出ません）。",
            text_of(block("pages/shigoto/index.html")),
        )

    def test_blocks_do_not_say_the_marker_is_never_shown(self):
        # 印は、このサイトの画面には出ない。ブラウザの設定の画面には、データを保存しているサイトとして
        # このサイトのアドレスが出ることがある（Chromium で確かめた）。印の箇条・段落の中で、
        # このサイトの画面、のほかは、出ない・見えない、と言い切らない
        for rel in self.PAGES:
            with self.subTest(page=rel):
                t = text_of(block(rel))
                self.assertNotRegex(t, r"(?<!このサイトの)画面(に|には|にも)出ません")
                self.assertNotRegex(t, r"出ることはありません|見ることはできません|残ることはありません|残りませんので")
        for rel in ("pages/hajimete.html", "pages/unei.html", "pages/shigoto/index.html"):
            self.assertIn("このサイトの画面には出ません", text_of(block(rel)), rel)
        # 出ない、のすぐ後ろに、設定の画面のことを書く（はじめての方へ、運営者の見える所）。運営者のページは、畳んだ中にも
        self.assertIn(
            "保存していなくても残ります。印に、選んだ内容や書いた内容は入りません。印は、このサイトの画面には出ません。" + SETTINGS + "。",
            text_of(block("pages/hajimete.html")),
        )
        visible, key, folded, _ = shirushi_parts()
        self.assertIn("印は、このサイトの画面には出ません。" + SETTINGS + "。", visible)
        self.assertIn("ブラウザの設定の画面に、データを保存しているサイトとして、このサイトのアドレスが出ることがあります", bullet("印から分かること"))

    def test_secret_mode_sentence_keeps_its_condition(self):
        # シークレットモードで開いたときは、と条件まで見る（ふつうの画面でも閉じれば残らない、と読める形にしない）。
        # MDN の localStorage の説明と、Chromium で確かめた。ほかのサイトのシークレットの画面が残っていると、印は残る
        visible, key, folded, _ = shirushi_parts()
        self.assertIn(SECRET, visible, "運営者のページ")
        self.assertIn(SECRET, text_of(block("pages/hajimete.html")), "はじめての方へ")

    def test_explanation_does_not_tell_to_clear_site_data(self):
        for rel in self.PAGES:
            with self.subTest(page=rel):
                self.assertNotRegex(
                    text_of(read(rel)), ASK_TO_CLEAR,
                    "このサイトのデータをブラウザで消す勧めに見える文がある。勧めでない文なら、言い方を変えるか、ASK_TO_CLEAR を直す",
                )

    def test_unei_visible_part_key_points_and_fold(self):
        self.assertEqual(read("pages/unei.html").count('id="shirushi"'), 1)
        visible, key, folded, bullets = shirushi_parts()
        # 畳まずに見せる所（docs/review-20261205-rereview.md の「運営者のページの作り」）
        for s in (
            "（英数字16文字）",
            "保存していなくても残ります。選んだ内容や書いた内容は入りません。印は、このサイトの画面には出ません。" + SETTINGS + "。",
        ):
            self.assertIn(s, visible, "運営者のページ：畳まずに見せる所")
        # 開く行の見出しの下の要点：開かなくても読める。日付の条件がある補足は、ここに要点を書く（C6）
        for s in (
            "家賃のページの「すぐ閉じる」と、お酒・ギャンブルのページの「記録を消して閉じる」でも残ります",
            "2026年12月28日に直す前の画面で付いた印には、押した日時が入っています",
        ):
            self.assertIn(s, key, "運営者のページ：開く行の見出しの下の要点")
        self.assertEqual(
            sorted(bullets), sorted(["印が残る操作", "1件だけ消したときの印", "印から分かること", "日時の入った印"]),
            "運営者のページ：畳んだ中の箇条",
        )
        seen = bullet("印から分かること")
        self.assertIn("ブラウザの開発者向けの機能を使うと、印を見ることができます", seen)
        self.assertIn("どのページで消す操作をしたかが分かります", seen)
        # 時刻を入れなくなった日と、前に付いた印には日時が入っていること。入らない、とだけ書かない
        old = bullet("日時の入った印")
        self.assertIn("2026年12月28日に、印に日時が入らないように直しました", old)
        self.assertIn("直す前に開いた画面で消す操作をした端末には、押した日時の入った印が残っていることがあります", old)
        # 替わるのは、消す操作をしたページの印だけ。そのとき、そのページで保存した内容は消える
        self.assertIn("印はページごとに別です", old)
        self.assertIn("そのページで、上の「印が残る操作」をすると、日時の入らない印に替わります（そのページで保存した内容は消えます）", old)


class TestExplanationMatchesTheScripts(BuiltSite):
    def test_only_three_built_pages_use_storage(self):
        users, others = [], []
        for p in sorted(self.out.rglob("*")):
            if p.suffix in (".html", ".js"):
                s = scripts_of(p.read_text(encoding="utf-8"), p.suffix)
                rel = p.relative_to(self.out).as_posix()
                if STORAGE.search(s):
                    users.append(rel)
                if OTHER_STORAGE.search(s):
                    others.append(rel)
        self.assertEqual(
            users, THREE,
            "スクリプトが保存場所を使うページが変わった（コメントの中の名前も数える）。運営者のページの「ほかのページは何も残しません」と印の説明を見直す",
        )
        self.assertEqual(others, [], "localStorage のほかの置き場所を使っている。運営者のページの説明も見直す")
        self.assertNotRegex(scripts_of(read("host-root/index.html")), STORAGE, "入口のページは、端末に何も残さない")

    def test_keys_and_write_calls_are_the_known_ones(self):
        hint = "運営者のページの説明（入力した内容について）も見直す"
        for rel in KEYDEFS:
            with self.subTest(page=rel):
                c = code(read(rel))
                # キーの名前を決める行（data-…="…-v2" のような、キーでない文字には引っぱられない）
                self.assertEqual(
                    dict(re.findall(r"""\b([A-Z_]*KEY)\s*=\s*["'`]([^"'`]+)["'`]""", c)), KEYDEFS[rel],
                    rel + "：キーの名前を決める行が変わった。" + hint,
                )
                # 保存場所へ書く呼び出し。名前を文字で書いた所、組み立てた所が増えたら落ちる
                self.assertEqual(
                    sorted(re.findall(r"\.setItem\(\s*([^,]+?)\s*,", c)), WRITES[rel],
                    rel + "：保存場所へ書く所が変わった。" + hint,
                )
                self.assertNotRegex(
                    c, r"localStorage\s*\[|localStorage\.(?!getItem\b|setItem\b|removeItem\b)\w+",
                    rel + "：getItem・setItem・removeItem のほかの形で保存場所を使っている。" + hint,
                )

    def test_operations_named_on_unei_are_where_the_marker_is_made(self):
        # 運営者のページの一覧：ページごとに、操作の名前がそろう（別のページへ付け替えたら落ちる）
        segs = [s for s in bullet("印が残る操作").split("。") if s]
        want = {
            "家賃が払えないとき": {"「全部消す」", "「すぐ閉じる」"},
            "仕事を探す・学び直す": {"「保存した内容を消す」"},
            "お酒・ギャンブルの困りごと": {"「この道具の記録をすべて削除」", "「記録を消して閉じる」"},
        }
        self.assertEqual(len(segs), len(want), segs)
        for seg in segs:
            # 名前のほかの語（「すぐ閉じる」では残りません、のような打ち消し）を足したら落ちる
            self.assertRegex(seg, r"^「[^」]+」のページの「[^」]+」(と「[^」]+」)?(、保存をオフにしたとき)?$", "運営者のページ：「印が残る操作」の箇条の形")
        for page, names in want.items():
            seg = [s for s in segs if s.startswith("「" + page + "」のページの")]
            self.assertEqual(len(seg), 1, page)
            self.assertEqual(set(re.findall(r"「[^」]+」", seg[0])) - {"「" + page + "」"}, names, page)
        self.assertTrue(
            [s for s in segs if "お酒・ギャンブルの困りごと" in s][0].endswith("、保存をオフにしたとき"),
            "運営者のページ：お酒・ギャンブルの箇条は、保存をオフにしたとき、で終わる",
        )

        hint = "運営者のページの「印が残る操作」も直す"
        # 家賃編：世代を作るのは、clearAll（「全部消す」の確かめのあと）と、「すぐ閉じる」の2つだけ
        y = code(read("pages/yachin/index.html"))
        self.assertEqual(between(y, "function clearAll()", "\n  }\n").count("newEpoch()"), 2, "家賃編：clearAll。" + hint)
        self.assertEqual(between(y, '$("quickExit").addEventListener("click"', "\n  });\n").count("newEpoch()"), 2, "家賃編：すぐ閉じる。" + hint)
        self.assertEqual(len(re.findall(r"(?<!function )newEpoch\(", y)), 4, "家賃編：ほかの所で世代を作っている。" + hint)
        self.assertEqual(len(re.findall(r"(?<!function )clearAll\(\)", y)), 1, "家賃編：clearAll を呼ぶ所が増えた（「全部消す」の確かめのあと、の1つだけ）。" + hint)
        self.assertRegex(y, r'\$\("clearYes"\)\.addEventListener\("click", function \(\) \{[^\n]*clearAll\(\);', "家賃編：clearAll を呼ぶのは、確かめの「消す」。" + hint)
        self.assertRegex(y, r'id="clearBtn"[^>]*>全部消す<', "家賃編：ボタンの名前。" + hint)
        self.assertRegex(y, r'id="quickExit"[^>]*>[^<]*すぐ閉じる', "家賃編：ボタンの名前。" + hint)

        # 仕事：世代を作るのは deleteSaved だけ。押せるのは「保存した内容を消す」の2つのボタン。「すぐ閉じる」は世代を作らない
        # （作ったページを読む。生成元と同じ中身であることは tests/test_shigoto.py が見る）
        m = code(read("pages/shigoto/index.html"))
        self.assertEqual(between(m, "function deleteSaved()", "\n  }\n").count("newEpoch()"), 2, "仕事：deleteSaved。" + hint)
        self.assertEqual(len(re.findall(r"(?<!function )newEpoch\(", m)), 2, "仕事：ほかの所で世代を作っている。" + hint)
        self.assertEqual(
            sorted(re.findall(r'\$\("(\w+)"\)\.addEventListener\("click", deleteSaved\)', m)), ["resumeDelete", "saveDelete"],
            "仕事：deleteSaved を呼ぶボタン。" + hint,
        )
        # deleteSaved の名前が出るのは、作る所のほかに、2つのボタンと、テスト用の受け口（deleteSaved: deleteSaved）だけ
        self.assertEqual(len(re.findall(r"(?<!function )deleteSaved\b", m)), 4, "仕事：deleteSaved を呼ぶ所が増えた。" + hint)
        self.assertEqual(m.count("deleteSaved: deleteSaved"), 1, "仕事：テスト用の受け口。" + hint)
        for ident in ("resumeDelete", "saveDelete"):
            self.assertRegex(m, rf'id="{ident}"[^>]*>保存した内容を消す<', "仕事：ボタンの名前。" + hint)

        # お酒・ギャンブル：世代を作るのは wipeStored（「すべて削除」と、保存をオフにしたとき）と、「記録を消して閉じる」
        s = code(read("pages/sake-gamble/index.html"))
        self.assertEqual(between(s, "function wipeStored(){", "return r;}").count("newEpoch(browserStorage)"), 2, "お酒・ギャンブル：wipeStored。" + hint)
        self.assertEqual(between(s, "const quickExit=e=>{", "document.querySelectorAll('.js-quick-exit')").count("newEpoch(browserStorage)"), 2, "お酒・ギャンブル：記録を消して閉じる。" + hint)
        self.assertEqual(len(re.findall(r"(?<!function )newEpoch\(", s)), 4, "お酒・ギャンブル：ほかの所で世代を作っている。" + hint)
        self.assertEqual(len(re.findall(r"(?<!function )wipeStored\(\)", s)), 2, "お酒・ギャンブル：wipeStored を呼ぶ所が増えた。" + hint)
        self.assertRegex(s, r"#save-toggle'\)\?\.addEventListener\('change',[^\n]*?state\.save=false;[^\n]*?wipeStored\(\)", "お酒・ギャンブル：保存をオフにしたとき。" + hint)
        self.assertRegex(s, r"getElementById\('confirm-delete'\)\.onclick=[^\n]*?wipeStored\(\)", "お酒・ギャンブル：すべて削除の確かめ。" + hint)
        self.assertRegex(s, r'id="delete-all"[^>]*>この道具の記録をすべて削除', "お酒・ギャンブル：ボタンの名前。" + hint)
        self.assertRegex(s, r'id="quick-exit"[^>]*>記録を消して閉じる', "お酒・ギャンブル：ボタンの名前。" + hint)

    def test_single_delete_marker_matches_the_explanation(self):
        # 説明：お酒・ギャンブルで、保存がオンの間に「この記録を削除」を押すと、別の印が1件につき1つ残る。
        # そのページの「印が残る操作」をすると消えて、16文字の印が残る
        part = bullet("1件だけ消したときの印")
        self.assertRegex(part, r"「お酒・ギャンブルの困りごと」のページで、保存をオンにしている間に「この記録を削除」を押すと")
        self.assertIn("消した記録1件につき1つ残ります", part)
        self.assertIn("記録の中身や日付は入りません", part)
        self.assertIn("そのページで、上の「印が残る操作」のどれかをすると、この印は消えて、16文字の印が残ります", part)

        hint = "運営者のページの「1件だけ消したときの印」も直す（動きは tests/multitab.browser.cjs の「1件削除の目印」が見る）"
        s = code(read("pages/sake-gamble/index.html"))
        self.assertIn(">この記録を削除<", s)
        # 目印を書くのは、1件消すボタンの中の2つの呼び出しだけ。保存から来た記録のときだけ書く
        self.assertEqual(len(re.findall(r"(?<!function )addTombs\(", s)), 2, "お酒・ギャンブル：目印を書く所。" + hint)
        one = between(s, "main.querySelectorAll('[data-delete-record]')", "\n")
        self.assertIn("stored=state.storedIds.has(id)", one, hint)
        self.assertIn("let marked=!stored||addTombs(browserStorage,[id]);", one, hint)
        self.assertIn("if(!marked)marked=addTombs(browserStorage,[id]);", one, hint)
        # 目印を消すのは、wipeStored と「記録を消して閉じる」（どちらも、世代を作る所）
        self.assertEqual(s.count("localStorage.removeItem(TOMB_KEY)"), 2, hint)
        self.assertIn("localStorage.removeItem(TOMB_KEY)", between(s, "function wipeStored(){", "return r;}"), hint)
        self.assertIn("localStorage.removeItem(TOMB_KEY)", between(s, "const quickExit=e=>{", "document.querySelectorAll('.js-quick-exit')"), hint)


if __name__ == "__main__":
    unittest.main()
