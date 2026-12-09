"""「すぐ閉じる」を、暴力・若い人以外の相談のページにも置いた（2026-12-06 本人の決定「置いてください」）。

部品は scripts/quick_exit.py。家賃編（.exit-bar）とお酒・ギャンブル（記録を消して閉じる）は別の形がすでにあるので、重ねて置かない。
「すぐ閉じる」→「戻る」の動きは tests/multitab.browser.cjs で本物のブラウザで確かめる。"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["seikatsuhi", "seikatsuhogo", "byouki", "shitsugyo", "kosodate", "korei", "gaikoku", "shogai", "tatenaoshi", "shigoto",
         "hanarete", "wakamono", "sasaeru", "sasaeru/denwa", "sasaeru/oya-yachin", "sasaeru/seikatsuhogo", "sasaeru/shitsugyo-yachin",
         "sasaeru/taikyo"]


def read(p: str) -> str:
    return (ROOT / "pages" / p / "index.html").read_text(encoding="utf-8")


class TestQuickExitAll(unittest.TestCase):
    def test_every_guide_page_is_covered(self):
        """pages/ の案内のページは、ここに挙げたものと、別の形を持つ家賃編・お酒とギャンブルだけ（新しいページを足したら気づく）。"""
        found = sorted(p.parent.relative_to(ROOT / "pages").as_posix() for p in (ROOT / "pages").rglob("index.html"))
        self.assertEqual(found, sorted(PAGES + ["yachin", "sake-gamble"]))

    def test_dock_and_note(self):
        for p in PAGES:
            with self.subTest(page=p):
                t = read(p)
                self.assertEqual(t.count('id="quickExit"'), 1)
                self.assertIn('<body class="has-exit-dock">', t)
                # スクリプトなしでも、リンクとして必ず移る。行き先に今のページのアドレスを渡さない
                self.assertIn('<a class="exit-btn" id="quickExit" href="https://tenki.jp/" rel="noreferrer" aria-describedby="konseki">すぐ閉じる</a>', t)
                self.assertEqual(t.count('id="konseki"'), 1)
                note = t[t.index('id="konseki"'):][:400]  # 暴力から離れたあとのページは囲み、ほかは1段落
                self.assertIn("閲覧履歴", note)
                self.assertIn("消えません", note)
                self.assertNotIn("履歴を消します", t)
                # スクリプトが動くときは、今のページの履歴を置き換える。ページ内のリンクは履歴を増やさない
                self.assertEqual(t.count('window.location.replace("https://tenki.jp/")'), 1)
                # URLに残すのはリンクのhref（エスケープ表現を保持）。要素検索だけdecodeする。
                self.assertEqual(t.count('history.replaceState(history.state, "", a.getAttribute("href"))'), 1)
                self.assertNotIn("history.pushState", t)

    def test_no_double_bar(self):
        """家賃編とお酒・ギャンブルには、すでにある形だけ（新しい帯を重ねない）。"""
        for p in ("yachin", "sake-gamble"):
            t = read(p)
            self.assertNotIn('class="exit-dock"', t)
            self.assertNotIn("has-exit-dock", t)
            self.assertEqual(t.count('<div class="exit-bar">'), 1)

    def test_shigoto_says_saved_memo_stays(self):
        """仕事を探すページの「すぐ閉じる」は保存した相談メモを消さない。そのことを説明に書く。"""
        note = re.search(r'id="konseki">(.*?)</p>', read("shigoto"), re.S).group(1)
        self.assertIn("このページで保存した相談メモも消えません", note)
        self.assertIn("「保存した内容を消す」", note)

    def test_other_pages_no_longer_say_missing(self):
        self.assertNotIn("このページには「すぐ閉じる」がありません", read("seikatsuhi"))
        self.assertNotIn("「すぐ閉じる」がないものがあります", read("hanarete"))


if __name__ == "__main__":
    unittest.main()
