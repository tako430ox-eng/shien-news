"""緊急の案内を、押すと開く行に畳む（2026-12-07 本人の指示、scripts/urgent_fold.py、docs/design-standard.md の C15）。"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import urgent_fold  # noqa: E402

PAGES = sorted(p for p in (ROOT / "pages").rglob("index.html")
               if p.parent.name not in ("yachin", "sake-gamble"))  # この2つは別の形（緊急タイル、.calls）


class TestUrgentFold(unittest.TestCase):
    def kinkyu(self, t: str) -> str:
        m = re.search(r'<div class="urgent-folds" id="kinkyu">\n(.*?)</div>\n', t, re.S)
        self.assertTrue(m)
        return m.group(1)

    def test_every_page_is_folded_above_the_jumps(self):
        self.assertEqual(len(PAGES), 18)
        for p in PAGES:
            t = p.read_text(encoding="utf-8")
            self.assertNotIn('<div class="notice" id="kinkyu">', t, p)
            self.assertNotIn("urgent-jump", t, p)
            self.assertEqual(t.count('id="kinkyu"'), 1, p)
            header, folds, nav, main = (t.index(x) for x in ("</header>", 'id="kinkyu"', '<nav class="jumps-wrap"', '<main id="main"'))
            self.assertTrue(header < folds < nav < main, p)

    def test_rows_closed_named_and_complete(self):
        for p in PAGES:
            k = self.kinkyu(p.read_text(encoding="utf-8"))
            rows = re.findall(r'<details class="urgent-fold"(?: id="[^"]+")?><summary><span class="fold-h">([^<]+)</span>(?:<span class="fold-sub">([^<]+)</span>)?</summary>\n(.*?)\n</details>', k, re.S)
            self.assertGreaterEqual(len(rows), 2, p)
            self.assertEqual(len(rows), k.count("<details"), p)
            self.assertNotIn(" open", re.sub(r">[^<]*<", "><", k), p)  # 最初は閉じている
            self.assertNotIn("notice-h", k, p)
            # 110番・119番は、どのページでも行の中にある（見出しの下に番号を並べない。2026-12-05）
            bodies = "".join(r[2] for r in rows)
            for tel in ('href="tel:110"', 'href="tel:119"'):
                self.assertGreaterEqual(bodies.count(tel), 1, p)
            for head, sub, body in rows:
                self.assertNotRegex(head + sub, r"1[01][09]番", p)
                if 'href="tel:110"' in body and 'href="tel:119"' in body:
                    # 命の危険の行：中身の種類を2行目に出す（畳んでも、暴力・死にたいほどつらい人が自分の行だと分かるように）
                    self.assertIn("警察", sub, p)
                    self.assertIn("救急車", sub, p)
                    if "死にたい" in body:
                        self.assertIn("死にたいほどつらいとき", sub, p)
                    if "tel:0120279889" in body and "暴力" not in head:
                        self.assertIn("暴力から逃げたいとき", sub, p)

    def test_link_targets_are_rows_not_hidden(self):
        """#nerubasho は行そのもの（畳んだ中に置くと、スクリプトのないときに行き先が見えない）。"""
        for p in PAGES:
            t = p.read_text(encoding="utf-8")
            if 'id="nerubasho"' in t:
                self.assertIn('<details class="urgent-fold" id="nerubasho">', t, p)

    def test_script_opens_rows(self):
        for p in PAGES:
            t = p.read_text(encoding="utf-8")
            for must in ('t.id === "kinkyu"', 'window.addEventListener("hashchange", fromHash)', '"beforeprint"'):
                self.assertIn(must, t, p)

    def test_fold_rejects_unexpected_shapes(self):
        with self.assertRaises(AssertionError):
            urgent_fold.fold_safety('<p>前置き</p><p class="notice-h">a</p><p>b</p>')
        with self.assertRaises(AssertionError):
            urgent_fold.fold_safety('<p class="notice-h">a</p><div>b</div>')
        self.assertEqual(urgent_fold.sub_line('<a href="tel:110">110番</a>'), "")


if __name__ == "__main__":
    unittest.main()
