"""2026-12-06 外部レビュー3点（外国語の相談時間・今夜の寝場所のリンク先・家計急変の期限）。記録は docs/review-20261206.md。"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "pages"


def html(path):
    return (PAGES / path / "index.html").read_text(encoding="utf-8")


def kinkyu(t):
    s = t.index('id="kinkyu"')
    return t[s:t.index("</div>", s)]


class TestReview20261206(unittest.TestCase):
    def test_yorisoi_foreign_hours_everywhere(self):
        """よりそいホットラインの「2を押す」を書くところには、外国語は10時〜22時と、運営元の予定表を添える。"""
        for f in sorted(PAGES.rglob("*.html")):
            t = f.read_text(encoding="utf-8")
            if "yachin" in f.parts:
                continue  # 家賃編は 11/21 の照合で「外国語の電話相談は毎日10時〜22時」と書き済み（スクリプト内の文）
            for m in re.finditer(r"<b>2</b>を押", t):
                ctx = t[max(0, m.start() - 400):m.end() + 400]
                self.assertIn("10時から22時", ctx, f"{f}: 2を押す案内の近くに外国語の時間がない")
                self.assertIn("since2011.net/yorisoi/n2/", ctx, f"{f}: 運営元の予定表へのリンクがない")
        g = html("gaikoku")
        self.assertEqual(len(re.findall(r"<b>2</b>を押", g)), 2)
        self.assertNotIn("ページに書かれていません", g)
        self.assertNotRegex(kinkyu(g), r"0120-279-338</a>（24時間")
        kok = g[g.index('id="kokoro"'):g.index("</section>", g.index('id="kokoro"'))]
        self.assertNotIn("（無料、24時間）", kok)

    def test_nerubasho_not_sent_to_food(self):
        """緊急欄で寝場所にふれるページは、生活費ページの寝場所（#nerubasho）へもつなぐ。#shokuhi だけにしない。"""
        checked = 0
        for d in sorted(p for p in PAGES.iterdir() if (p / "index.html").exists()):
            t = (d / "index.html").read_text(encoding="utf-8")
            if 'id="kinkyu"' not in t or d.name == "seikatsuhi":
                continue
            k = kinkyu(t)
            if "seikatsuhi/#shokuhi" in k:
                checked += 1
                self.assertIn("seikatsuhi/#nerubasho", k, d.name)
                for m in re.finditer(r'<a href="[^"]*seikatsuhi/#shokuhi">([^<]*)</a>', k):
                    self.assertIn("食べ物", m.group(1), d.name)
        self.assertGreaterEqual(checked, 4)
        for name in ("tatenaoshi", "korei", "kosodate", "shogai", "byouki"):
            k = kinkyu(html(name))
            self.assertIn("seikatsuhi/#nerubasho", k, name)
            self.assertIn("seikatsuhi/#shokuhi", k, name)

    def test_kakei_kyuhen_deadline(self):
        t = html("wakamono")
        self.assertNotIn("いつでも申し込めます", t)
        self.assertIn("<b>入学してから3か月以内</b>", t)
        self.assertIn("jasso.go.jp/shogakukin/moshikomi/rinji/kakei_kyuhen/", t)


if __name__ == "__main__":
    unittest.main()
