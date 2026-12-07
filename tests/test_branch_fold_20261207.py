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
