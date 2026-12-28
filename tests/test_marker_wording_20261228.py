"""消す操作で端末に残る印（削除の世代のキー）のことを、画面の説明に書く（2026-12-28）。

- 家賃編、お酒・ギャンブル、仕事の3ページは、消す操作のたびに、削除の世代のキー（…-epoch-v1）を
  端末に書く。保存していなくても書く（docs/review-20261205-rereview.md の追記）。
  お酒・ギャンブルは、保存がオンの間に記録を1件消すと、別のキー（…-deleted-v1）に目印を書く。
- それまで、はじめての方へ、運営者のページ、仕事のページ、入口のページは、端末に残るのは保存の操作を
  したときだけ、と読める書き方だった。
- 見ること：
  - 4つのページに、印が残ること、書いた内容は入らないことが書いてある。作ったサイトにも出る。
  - 残るのは保存したときだけ、という文が、書いた内容の話だと分かる形になっている。
  - 印は画面に出ない、と言い切らない（ブラウザの設定の画面に、このサイトの名前が出ることがある）。
  - 保存場所を使うのが、作ったサイトの中で、説明に名前のある3ページだけ。キーの名前が、決めたものだけ。
  - 運営者のページの「印が残る操作」に名前のある操作と、ページのスクリプトで世代を作る所が、
    ページごとにそろう。世代を作る所を変えたら、ここが落ちる。説明の「印が残る操作」も直す。
  - 1件だけ消したときの目印を書く所と消す所が、説明と合う。
  - 印を消すために、このサイトのデータをブラウザで消すことを勧めない（同じ場所に、ほかの道具のデータもある。
    消すと、世代もなくなる）。
- 見ないこと（文字の照合では拾えない）：
  - 残るのは保存したときだけ、という言い切りを、別の言い方で足したとき。「残ります」のあとに、
    打ち消しや条件を続けたとき。
  - 名前を組み立てて書くキー。window["local" + "Storage"] のような書き方。
  - 「記録を消して」「履歴を消して」のように、データという語を使わない勧め。
- 画面の文を、そのままの文字で照らす所がある（下の MARK などと、運営者のページの語）。文を変えるときは、
  このテストと tests/test_shigoto.py の同じ文を一緒に直す。
- スクリプトの呼び出しは、// の行コメントを外してから数える。/* */ と HTML のコメントは外さない。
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
NOT_CONTENT = "書いた内容は入りません"
# 印が「残ります」まで書いてある（残らない、と書き換えたら落ちる）
STAYS = re.compile(r"消したことを示す短い印[^。]{0,40}残ります")
# このサイトのデータをブラウザで消す勧め（名詞と、消す・削除の動詞の組）
ASK_TO_CLEAR = re.compile(
    r"(サイト|Cookie|クッキー|閲覧|履歴)[^。」]{0,12}(データ|情報|保存内容|ストレージ|キャッシュ)[^。」]{0,12}(消去|消す|消し|消せ|削除)"
    r"|サイトデータ|閲覧データ"
)
STORAGE = re.compile(r"(local|session)Storage|indexedDB|document\.cookie")
# 3ページが使うのは localStorage だけ。ほかの置き場所に書き始めたら、説明も見直す
OTHER_STORAGE = re.compile(r"sessionStorage|indexedDB|document\.cookie")
THREE = ["sake-gamble/index.html", "shigoto/index.html", "yachin/index.html"]
# 3ページが端末に書くキーの名前。足したら、運営者のページの説明（#nyuryoku の箇条）も見直す
KEYS = {
    "pages/yachin/index.html": ["yachin-tsugi-no-ippo-epoch-v1", "yachin-tsugi-no-ippo-v1"],
    "pages/shigoto/index.html": ["shigoto-memo-epoch-v1", "shigoto-memo-v1"],
    "pages/sake-gamble/index.html": ["recovery-step-deleted-v1", "recovery-step-epoch-v1", "recovery-step-records-v1"],
}


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def text_of(html):
    """タグを外した文字（見出しや箇条をまたいで語を探すため）。"""
    return re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", html))


def code(text):
    """// から行末までのコメントを外す（URL の // は残す）。"""
    return re.sub(r"(?m)(?<![:\"'/])//[^\n]*$", "", text)


def shirushi():
    """運営者のページの、印の箇条だけ（タグを外した文字）。箇条の順を変えても同じ中身になる。"""
    m = re.search(r'(?s)<li id="shirushi">.*?\n</li>', read("pages/unei.html"))
    assert m, "運営者のページに id=\"shirushi\" の箇条がない"
    return text_of(m.group(0))


def between(text, start, end):
    i = text.index(start)
    return text[i:text.index(end, i)]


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
                t = text_of(read(rel))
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
        self.assertNotRegex(read("pages/hajimete.html"), r"(?<!書いた内容が)端末に残るのは[^。]{0,80}だけ")
        self.assertIn("書いた内容を端末に残せるのは", read("pages/unei.html"))
        self.assertNotRegex(read("pages/unei.html"), r"(?<!書いた内容を)端末に残せるのは")
        self.assertIn("書いたメモなどがこの端末に残るのは", read("host-root/index.html"))
        shigoto = read("pages/shigoto/index.html")
        self.assertIn("書いた内容は、どこにも送りません。この端末に残すのも、", shigoto)
        self.assertNotIn("この端末に残すのは、", shigoto)

    def test_pages_say_saving_is_not_needed_for_the_marker(self):
        # 保存していない人にも印が付く。そこが抜けると、保存した人だけの話に読める
        for rel in ("pages/hajimete.html", "pages/unei.html"):
            self.assertIn("保存していなくても残ります", text_of(read(rel)), rel)
        self.assertRegex(text_of(read("host-root/index.html")), r"保存していなくても、消したことを示す短い印[^。]{0,20}残ります")
        # 保存していない人が印を残すのは、主に「すぐ閉じる」と「記録を消して閉じる」。消す操作に入ると書く
        self.assertRegex(text_of(read("pages/hajimete.html")), r"「すぐ閉じる」と、[^。]{0,40}「記録を消して閉じる」も、消す操作です")

    def test_pages_do_not_say_the_marker_is_never_shown(self):
        # 印は、このサイトの画面には出ない。ブラウザの設定の画面には、データを保存しているサイトとして
        # このサイトの名前が出ることがある（Chromium で確かめた）。どの画面にも出ない、と言い切らない
        for rel in self.PAGES:
            with self.subTest(page=rel):
                self.assertNotRegex(text_of(read(rel)), r"(ふつうの|どの)画面(に|にも)は?出ません")
        for rel in ("pages/hajimete.html", "pages/unei.html", "pages/shigoto/index.html"):
            self.assertIn("このサイトの画面には出ません", text_of(read(rel)), rel)
        self.assertIn("ブラウザの設定の画面に、データを保存しているサイトとして、このサイトのアドレスが出ることがあります", shirushi())

    def test_explanation_does_not_tell_to_clear_site_data(self):
        for rel in self.PAGES:
            with self.subTest(page=rel):
                self.assertNotRegex(text_of(read(rel)), ASK_TO_CLEAR)

    def test_unei_keeps_the_anchor_and_the_facts(self):
        self.assertEqual(read("pages/unei.html").count('id="shirushi"'), 1)
        part = shirushi()
        self.assertIn("保存していなくても残ります", part)
        self.assertIn("どのページで消す操作をしたかが分かります", part)
        # 時刻を入れなくなった日と、前に付いた印には日時が入っていること。入らない、とだけ書かない
        self.assertIn("2026年12月28日に、印に日時が入らないように直しました", part)
        self.assertIn("押した日時の入った印が残っていることがあります", part)
        # 替わるのは、消す操作をしたページの印だけ
        self.assertIn("印はページごとに別です", part)
        self.assertRegex(part, r"そのページで、上の「印が残る操作」をすると、日時の入らない印に替わります")
        # シークレットモードでは、画面を閉じると印も残らない（MDN の localStorage の説明と、Chromium で確かめた）
        self.assertIn("その画面をすべて閉じると、印も残りません", part)


class TestExplanationMatchesTheScripts(BuiltSite):
    def test_only_three_built_pages_use_storage_and_keys_are_known(self):
        users = sorted(
            p.relative_to(self.out).as_posix()
            for p in self.out.rglob("*")
            if p.suffix in (".html", ".js") and STORAGE.search(p.read_text(encoding="utf-8"))
        )
        self.assertEqual(users, THREE, "保存場所を使うページが変わった。運営者のページの「ほかのページは何も残しません」と印の説明を見直す")
        self.assertNotRegex(read("host-root/index.html"), STORAGE)
        for p in sorted(self.out.rglob("*")):
            if p.suffix in (".html", ".js"):
                self.assertNotRegex(p.read_text(encoding="utf-8"), OTHER_STORAGE, p.relative_to(self.out).as_posix() + "：localStorage のほかの置き場所を使っている。運営者のページの説明も見直す")
        for rel, keys in KEYS.items():
            found = sorted(set(re.findall(r"""["']([a-z0-9-]+-v\d+)["']""", read(rel))))
            self.assertEqual(found, keys, rel + "：端末に書くキーが変わった。運営者のページの説明（入力した内容について）も見直す")

    def test_operations_named_on_unei_are_where_the_marker_is_made(self):
        # 運営者のページの一覧：ページごとに、操作の名前がそろう（別のページへ付け替えたら落ちる）
        ops = between(shirushi(), "印が残る操作：", "1件だけ消したときの印：")
        segs = [s for s in ops[len("印が残る操作："):].split("。") if s]
        want = {
            "家賃が払えないとき": {"「全部消す」", "「すぐ閉じる」"},
            "仕事を探す・学び直す": {"「保存した内容を消す」"},
            "お酒・ギャンブルの困りごと": {"「この道具の記録をすべて削除」", "「記録を消して閉じる」"},
        }
        self.assertEqual(len(segs), len(want), segs)
        for page, names in want.items():
            seg = [s for s in segs if s.startswith("「" + page + "」のページの")]
            self.assertEqual(len(seg), 1, page)
            self.assertEqual(set(re.findall(r"「[^」]+」", seg[0])) - {"「" + page + "」"}, names, page)
        self.assertTrue([s for s in segs if "お酒・ギャンブルの困りごと" in s][0].endswith("、保存をオフにしたとき"))

        hint = "運営者のページの「印が残る操作」も直す"
        # 家賃編：世代を作るのは、clearAll（「全部消す」の確かめのあと）と、「すぐ閉じる」の2つだけ
        y = code(read("pages/yachin/index.html"))
        self.assertEqual(between(y, "function clearAll()", "\n  }\n").count("newEpoch()"), 2, "家賃編：clearAll。" + hint)
        self.assertEqual(between(y, '$("quickExit").addEventListener("click"', "\n  });\n").count("newEpoch()"), 2, "家賃編：すぐ閉じる。" + hint)
        self.assertEqual(len(re.findall(r"(?<!function )newEpoch\(", y)), 4, "家賃編：ほかの所で世代を作っている。" + hint)
        self.assertEqual(len(re.findall(r"(?<!function )clearAll\(\)", y)), 1)
        self.assertRegex(y, r'\$\("clearYes"\)\.addEventListener\("click", function \(\) \{[^\n]*clearAll\(\);')
        self.assertRegex(y, r'id="clearBtn"[^>]*>全部消す<')
        self.assertRegex(y, r'id="quickExit"[^>]*>[^<]*すぐ閉じる')

        # 仕事：世代を作るのは deleteSaved だけ。押せるのは「保存した内容を消す」の2つのボタン。「すぐ閉じる」は世代を作らない
        # （作ったページを読む。生成元と同じ中身であることは tests/test_shigoto.py が見る）
        m = code(read("pages/shigoto/index.html"))
        self.assertEqual(between(m, "function deleteSaved()", "\n  }\n").count("newEpoch()"), 2, "仕事：deleteSaved。" + hint)
        self.assertEqual(len(re.findall(r"(?<!function )newEpoch\(", m)), 2, "仕事：ほかの所で世代を作っている。" + hint)
        self.assertEqual(sorted(re.findall(r'\$\("(\w+)"\)\.addEventListener\("click", deleteSaved\)', m)), ["resumeDelete", "saveDelete"])
        # deleteSaved の名前が出るのは、作る所のほかに、2つのボタンと、テスト用の受け口（deleteSaved: deleteSaved）だけ
        self.assertEqual(len(re.findall(r"(?<!function )deleteSaved\b", m)), 4)
        self.assertEqual(m.count("deleteSaved: deleteSaved"), 1)
        for ident in ("resumeDelete", "saveDelete"):
            self.assertRegex(m, rf'id="{ident}"[^>]*>保存した内容を消す<')

        # お酒・ギャンブル：世代を作るのは wipeStored（「すべて削除」と、保存をオフにしたとき）と、「記録を消して閉じる」
        s = code(read("pages/sake-gamble/index.html"))
        self.assertEqual(between(s, "function wipeStored(){", "return r;}").count("newEpoch(browserStorage)"), 2, "お酒・ギャンブル：wipeStored。" + hint)
        self.assertEqual(between(s, "const quickExit=e=>{", "document.querySelectorAll('.js-quick-exit')").count("newEpoch(browserStorage)"), 2, "お酒・ギャンブル：記録を消して閉じる。" + hint)
        self.assertEqual(len(re.findall(r"(?<!function )newEpoch\(", s)), 4, "お酒・ギャンブル：ほかの所で世代を作っている。" + hint)
        self.assertEqual(len(re.findall(r"(?<!function )wipeStored\(\)", s)), 2)
        self.assertRegex(s, r"#save-toggle'\)\?\.addEventListener\('change',[^\n]*?state\.save=false;[^\n]*?wipeStored\(\)")
        self.assertRegex(s, r"getElementById\('confirm-delete'\)\.onclick=[^\n]*?wipeStored\(\)")
        self.assertRegex(s, r'id="delete-all"[^>]*>この道具の記録をすべて削除')
        self.assertRegex(s, r'id="quick-exit"[^>]*>記録を消して閉じる')

    def test_single_delete_marker_matches_the_explanation(self):
        # 説明：お酒・ギャンブルで、保存がオンの間に「この記録を削除」を押すと、別の印が1件につき1つ残る。
        # そのページの「印が残る操作」をすると消えて、16文字の印が残る
        part = between(shirushi(), "1件だけ消したときの印：", "印から分かること：")
        self.assertRegex(part, r"「お酒・ギャンブルの困りごと」のページで、保存をオンにしている間に「この記録を削除」を押すと")
        self.assertIn("消した記録1件につき1つ残ります", part)
        self.assertIn("記録の中身や日付は入りません", part)
        self.assertRegex(part, r"上の「印が残る操作」のどれかをすると、この印は消えて、16文字の印が残ります")

        hint = "運営者のページの「1件だけ消したときの印」も直す"
        s = code(read("pages/sake-gamble/index.html"))
        self.assertIn(">この記録を削除<", s)
        # 目印を書くのは、1件消すボタンの中だけ。保存から来た記録のときだけ書く
        self.assertEqual(len(re.findall(r"(?<!function )addTombs\(browserStorage", s)), 2, "お酒・ギャンブル：目印を書く所。" + hint)
        one = between(s, "main.querySelectorAll('[data-delete-record]')", "\n")
        self.assertEqual(one.count("addTombs(browserStorage"), 2, hint)
        self.assertIn("stored=state.storedIds.has(id)", one)
        self.assertIn("!stored||addTombs(browserStorage,[id])", one)
        # 目印を消すのは、wipeStored と「記録を消して閉じる」（どちらも、世代を作る所）
        self.assertEqual(s.count("localStorage.removeItem(TOMB_KEY)"), 2, hint)
        self.assertIn("localStorage.removeItem(TOMB_KEY)", between(s, "function wipeStored(){", "return r;}"))
        self.assertIn("localStorage.removeItem(TOMB_KEY)", between(s, "const quickExit=e=>{", "document.querySelectorAll('.js-quick-exit')"))


if __name__ == "__main__":
    unittest.main()
