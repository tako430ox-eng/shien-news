"""消す操作で端末に残る印（削除の世代のキー）のことを、画面の説明に書く（2026-12-28）。

- 家賃編、お酒・ギャンブル、仕事の3ページは、消す操作のたびに、削除の世代のキー（…-epoch-v1）を
  端末に書く。保存していなくても書く（docs/review-20261205-rereview.md の追記）。
- それまで、はじめての方へ、運営者のページ、仕事のページ、入口のページは、端末に残るのは保存の操作を
  したときだけ、と読める書き方だった。
- 見ること：
  - 4つのページに、印の説明がある。作ったサイトにも出る。
  - 書いた内容のことだと分かる書き方になっている（端末に残るのは保存したときだけ、と言い切らない）。
  - 印を書くページが、説明に名前のある3ページだけ。
  - 運営者のページの「印が残る操作」に名前のある操作と、ページのスクリプトで世代を作る所がそろう。
    世代を作る所を足したら、ここが落ちる。説明の「印が残る操作」も直す。
  - 印を消すために、このサイトのデータをブラウザで消すことを勧めない（同じ場所に、ほかの道具のデータもある。
    消すと、世代もなくなる）。
- 見ないこと：言い回しの細部（説明を直すたびにサイトの更新を止めないため、要の語だけを見る）。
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


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def text_of(html):
    """タグを外した文字（見出しや箇条をまたいで語を探すため）。"""
    return re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", html))


class TestMarkerIsExplained(unittest.TestCase):
    PAGES = ("pages/hajimete.html", "pages/unei.html", "pages/shigoto/index.html", "host-root/index.html")

    def test_four_pages_say_a_marker_stays_and_has_no_content(self):
        for rel in self.PAGES:
            with self.subTest(page=rel):
                t = text_of(read(rel))
                self.assertIn(MARK, t)
                self.assertIn(NOT_CONTENT, t)

    def test_built_site_shows_the_explanation(self):
        out = Path(self.enterContext(tempfile.TemporaryDirectory())) / "site"
        build.Site(ROOT / "data").build(out)
        for rel in ("hajimete.html", "unei.html", "shigoto/index.html"):
            with self.subTest(page=rel):
                t = text_of((out / rel).read_text(encoding="utf-8"))
                self.assertIn(MARK, t)
                self.assertIn(NOT_CONTENT, t)

    def test_pages_do_not_say_only_saving_leaves_something(self):
        # 残るのは保存したときだけ、と言えるのは、書いた内容についてだけ
        self.assertIn("書いた内容が端末に残るのは", read("pages/hajimete.html"))
        self.assertNotRegex(read("pages/hajimete.html"), r"(?<!書いた内容が)端末に残るのは")
        self.assertIn("書いた内容を端末に残せるのは", read("pages/unei.html"))
        self.assertNotRegex(read("pages/unei.html"), r"(?<!書いた内容を)端末に残せるのは")
        self.assertIn("書いたメモなどがこの端末に残るのは", read("host-root/index.html"))
        shigoto = read("pages/shigoto/index.html")
        self.assertIn("書いた内容は、どこにも送りません。この端末に残すのも、", shigoto)
        self.assertNotIn("この端末に残すのは、", shigoto)

    def test_explanation_does_not_tell_to_clear_site_data(self):
        for rel in self.PAGES:
            with self.subTest(page=rel):
                for banned in ("サイトのデータ", "サイトデータ", "閲覧データ"):
                    self.assertNotIn(banned, read(rel))

    def test_unei_keeps_the_anchor_and_the_date(self):
        unei = read("pages/unei.html")
        self.assertEqual(unei.count('id="shirushi"'), 1)
        part = text_of(unei[unei.index('id="shirushi"'):unei.index('id="konseki"')])
        self.assertIn("保存していなくても残ります", part)
        # 前の作りで付いた印には、押した日時が入っている。入らない、とだけ書かない
        self.assertIn("前の作りで付いた印には、押した日時も入っています", part)
        self.assertIn("どのページで消す操作をしたかが分かります", part)


class TestExplanationMatchesTheScripts(unittest.TestCase):
    def test_only_the_three_pages_write_a_marker(self):
        found = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "pages").rglob("*.html") if "-epoch-v1" in p.read_text(encoding="utf-8"))
        self.assertEqual(found, ["pages/sake-gamble/index.html", "pages/shigoto/index.html", "pages/yachin/index.html"])
        self.assertNotIn("-epoch-v1", read("host-root/index.html"))

    def test_operations_named_on_unei_are_where_the_marker_is_made(self):
        unei = read("pages/unei.html")
        part = text_of(unei[unei.index('id="shirushi"'):unei.index('id="konseki"')])
        for name in ("「全部消す」", "「すぐ閉じる」", "「保存した内容を消す」", "「この道具の記録をすべて削除」", "「記録を消して閉じる」", "保存をオフにしたとき"):
            self.assertIn(name, part)

        # 家賃編：世代を作るのは、clearAll（「全部消す」の確かめのあと）と、「すぐ閉じる」の2つだけ
        y = read("pages/yachin/index.html")
        self.assertEqual(len(re.findall(r"(?<!function )newEpoch\(\)", y)), 4)
        clear = y[y.index("function clearAll()"):]
        self.assertIn("newEpoch()", clear[:clear.index("\n  }\n")])
        self.assertEqual(len(re.findall(r"(?<!function )clearAll\(\)", y)), 1)
        self.assertRegex(y, r'\$\("clearYes"\)\.addEventListener\("click", function \(\) \{[^\n]*clearAll\(\);')
        quick = y[y.index('$("quickExit").addEventListener("click"'):]
        self.assertIn("newEpoch()", quick[:quick.index("\n  });\n")])
        self.assertRegex(y, r'id="clearBtn"[^>]*>全部消す<')
        self.assertRegex(y, r'id="quickExit"[^>]*>[^<]*すぐ閉じる')

        # 仕事：世代を作るのは deleteSaved だけ。押せるのは「保存した内容を消す」の2つのボタン。「すぐ閉じる」は世代を作らない
        m = read("scripts/make_shigoto.py")
        self.assertEqual(len(re.findall(r"(?<!function )newEpoch\(\)", m)), 2)
        dele = m[m.index("function deleteSaved()"):]
        self.assertEqual(dele[:dele.index("\n  }\n")].count("newEpoch()"), 2)
        self.assertEqual(sorted(re.findall(r'\$\("(\w+)"\)\.addEventListener\("click", deleteSaved\)', m)), ["resumeDelete", "saveDelete"])
        # deleteSaved の名前が出るのは、作る所のほかに、2つのボタンと、テスト用の受け口（deleteSaved: deleteSaved）だけ
        self.assertEqual(len(re.findall(r"(?<!function )deleteSaved\b", m)), 4)
        self.assertEqual(m.count("deleteSaved: deleteSaved"), 1)
        for ident in ("resumeDelete", "saveDelete"):
            self.assertRegex(m, rf'id="{ident}"[^>]*>保存した内容を消す<')

        # お酒・ギャンブル：世代を作るのは wipeStored（「すべて削除」と、保存をオフにしたとき）と、「記録を消して閉じる」
        s = read("pages/sake-gamble/index.html")
        self.assertEqual(len(re.findall(r"(?<!function )newEpoch\(browserStorage\)", s)), 4)
        self.assertEqual(len(re.findall(r"(?<!function )newEpoch\(", s)), 4)
        wipe = s[s.index("function wipeStored(){"):]
        self.assertEqual(wipe[:wipe.index("return r;}")].count("newEpoch(browserStorage)"), 2)
        self.assertEqual(len(re.findall(r"(?<!function )wipeStored\(\)", s)), 2)
        self.assertRegex(s, r"#save-toggle'\)\?\.addEventListener\('change',[^\n]*?state\.save=false;[^\n]*?wipeStored\(\)")
        self.assertRegex(s, r"getElementById\('confirm-delete'\)\.onclick=[^\n]*?wipeStored\(\)")
        self.assertRegex(s, r'id="delete-all"[^>]*>この道具の記録をすべて削除')
        self.assertRegex(s, r'id="quick-exit"[^>]*>記録を消して閉じる')


if __name__ == "__main__":
    unittest.main()
