"""2026-12-07 本人の指示「押したら畳んでいた文が開く仕様に…他のページも同様の仕様であれば直して統一」：
困りごとを一つ選ぶ10ページは、最初は全部の場面を畳み、選ぶとその場面だけを開く。スクリプトなしでは全部開いたまま。"""
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
PAGES = ["byouki", "gaikoku", "hanarete", "korei", "kosodate", "seikatsuhi", "shigoto", "shogai", "tatenaoshi", "wakamono"]


class TestBranchFold(unittest.TestCase):
    def test_scenes_fold_at_start_only_with_script(self):
        for name in PAGES:
            t = (ROOT / "pages" / name / "index.html").read_text(encoding="utf-8")
            secs = re.findall(r'<section class="situation stack"[^>]*>', t)
            self.assertGreaterEqual(len(secs), 4, name)
            self.assertFalse([s for s in secs if "hidden" in s], f"{name}：HTML では場面を隠さない（スクリプトなしで読めるように）")
            self.assertIn("else foldAll();", t, name)
            self.assertIn('allBtn.textContent = "すべての案内を開く";', t, name)
            self.assertIn("if (sid0) { showOnly(sid0, false);", t, name)  # 場面の中の #… で来たら、その場面を開く
            self.assertIn('window.addEventListener("beforeprint"', t, name)
            self.assertIn('id="showAll"', t, name)


if __name__ == "__main__":
    unittest.main()


class TestYachinFold(unittest.TestCase):
    """家賃編（2026-12-07 本人の指示「ここも同じ仕様に変えてください」「この選択欄も畳んでください」）。"""

    def setUp(self):
        self.t = (ROOT / "pages" / "yachin" / "index.html").read_text(encoding="utf-8")

    def test_no_call_text_is_the_same_in_both_places(self):
        top = re.search(r'<p class="small" id="noCallTop">(.*?)</p>', self.t, re.S).group(1)
        low = re.search(r'<p class="small" id="noCallEntry"><strong>[^<]+</strong>\u3000(.*?)</p>', self.t, re.S).group(1)
        self.assertEqual(top, low)

    def test_rows_start_closed_and_exit_help_keeps_its_words(self):
        rows = re.findall(r'<details class="fold"[^>]*>', self.t)
        # 2026-12-08：「今日やること」の中のメール相談の文（#noCallEntryRow）と「隣で支える人へ」（#supporterTip）も行にした
        self.assertEqual(len(rows), 5)
        self.assertFalse([r for r in rows if " open" in r])
        row = self.t[self.t.index('id="exitHelpRow"'):]
        row = row[:row.index("</details>")]
        self.assertIn('id="exitHelp"', row)
        self.assertIn("閲覧履歴は残ります", row[:row.index("</summary>")])  # 畳んでも見える所に、残るものを書く
        self.assertIn("#exitHelpRow { display: none; }", self.t[self.t.index("<noscript>"):self.t.index("</noscript>")])

    def test_all_questions_fold(self):
        self.assertIn("var INLINE_Q = [];", self.t)
