"""削除の世代の値に、時刻を入れない（2026-12-28）。

家賃編・お酒とギャンブル・仕事の3ページは、消す操作のたびに「削除の世代」の値を新しくし、
消したあとも端末（localStorage の …-epoch-v1 のキー）に残す。消す前の内容を知っていた別の画面が
書き戻しても、世代が違うので使わない、という仕組み（docs/review-20261205-rereview.md の M1）。

2026-12-28 の公開より前は、この値が「作った時刻を36進にした8文字＋乱数8文字」で、
「すぐ閉じる」などを押した時刻が、端末に残る値から読めた。値は同じか違うかを比べるだけで、
時刻の部分はどこも使っていなかったので、乱数だけ（16進の16文字。長さは前の形と同じ）にした。
乱数がいつも同じ値を返す環境でも世代が進むように、いまの世代が16進の16文字のときは、乱数をそれに足す
（前半・後半の8文字ずつを別々の数として、素数 4294967291 で割った余りで足す）。

ここでは、値を作る所が時計を読んでいないことを、プログラムの文字で確かめる。
実際に作られる値は、tests/test_yachin.cjs・test_sake_gamble.cjs・test_shigoto.cjs（ブラウザを使わずにページのスクリプトを動かす、
テスト用の小さな実行環境で、時計を止めて作る）と、tests/multitab.browser.cjs（時計を止めたブラウザ）が確かめる。
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 値を作る所（randomEpoch の先頭から、newEpoch の次の関数の手前まで）
MAKERS = {
    "pages/yachin/index.html": ("function randomEpoch(prev) {", "function epochOf("),
    "pages/shigoto/index.html": ("function randomEpoch(prev) {", "function liveRaw("),
    "scripts/make_shigoto.py": ("function randomEpoch(prev) {", "function liveRaw("),
    "pages/sake-gamble/index.html": ("function randomEpoch(prev){", "function tombOf("),
}
# 時計を読む書き方
CLOCK = re.compile(r"\bDate\b|\bperformance\b|getTime|timeStamp|timeOrigin|toISOString|toLocale")
# 読む側の確かめ（3ページとも同じ）。前の形の値も、新しい形の値も、これに合う
READABLE = r"/^[a-z0-9]{1,40}$/"
OLD_FORM_SAMPLE = "my66p9nkxjo3gtwb"   # 前の形（時刻8文字＋乱数8文字）
NEW_FORM_SAMPLE = "0123456789abcdef"  # 新しい形（16進の16文字）
# 足し算の法（割る数）。素数でないと、乱数がいつも同じ値を返す環境で、短い回数で同じ世代に戻る値がある
EPOCH_P = 4294967291
# 足してよい「いまの世代」の形。前の形の値（時刻入り）は、これに合わないので足されない
CHAINABLE = "/^[0-9a-f]{16}$/"


def maker(rel: str) -> str:
    text = (ROOT / rel).read_text(encoding="utf-8")
    start, end = MAKERS[rel]
    assert text.count(start) == 1, f"{rel}: {start} が1つでない"
    i = text.index(start)
    return text[i:text.index(end, i)]


class TestEpochValueHasNoClock(unittest.TestCase):
    def test_the_code_that_makes_the_value_does_not_read_the_clock(self):
        for rel in MAKERS:
            code = maker(rel)
            self.assertIn("function newEpoch(", code, rel)
            self.assertNotRegex(code, CLOCK, f"{rel}: 世代の値を作る所が時計を読んでいる（押した時刻が端末に残る）")
            # ブラウザの乱数の部品が先、使えないときだけ Math.random
            self.assertIn("getRandomValues", code, rel)
            self.assertIn("Math.random", code, rel)
            self.assertLess(code.index("getRandomValues"), code.index("Math.random"), rel)
            # 時刻と乱数をつないだ前の作り方が、残っていない
            self.assertNotIn("toString(36)", code, rel)

    def test_only_a_value_in_the_new_form_is_added_to(self):
        # いまの世代に足すのは、新しい形（16進の16文字）のときだけ。前の形の値を足すと、その中の時刻が新しい値に持ち越される
        pattern = re.compile(r"^[0-9a-f]{16}$")
        self.assertNotRegex(OLD_FORM_SAMPLE, pattern)
        self.assertRegex(NEW_FORM_SAMPLE, pattern)
        for rel in MAKERS:
            code = maker(rel)
            self.assertEqual(code.count(CHAINABLE), 1, rel)
            # 足し算で読むのは prev だけで、16進として読む
            self.assertEqual(len(re.findall(r"parseInt\(", code)), 1, rel)
            self.assertRegex(code, r"parseInt\(prev\.slice\([^)]*\),\s*16\)", rel)
            # 同じ値は書かない、という念のための確かめが残っている
            self.assertRegex(code, r"if\s*\(v\s*===\s*cur\)\s*return null", rel)

    def test_the_modulus_is_a_prime_below_two_to_the_32(self):
        # 素数なら、足す数（1〜P-1）が毎回同じでも、P 回足すまで同じ値に戻らない。
        # 2の32乗より小さいので、前半・後半の8文字ずつに収まり、足した数は倍精度の数で正確に計算できる
        self.assertLess(EPOCH_P, 2 ** 32)
        self.assertTrue(all(EPOCH_P % d for d in range(2, int(EPOCH_P ** 0.5) + 2)), "P が素数でない")
        for rel in MAKERS:
            code = maker(rel)
            self.assertRegex(code, r"\bP\s*=\s*%d\b" % EPOCH_P, rel)
            # 足す数は 1〜P-1（0 を足すと世代が変わらない）。足したあとは P で割った余り
            self.assertRegex(code, r"r\s*=\s*r\s*%\s*\(P\s*-\s*1\)\s*\+\s*1", rel)
            self.assertRegex(code, r"%\s*P\s*\+\s*r\)\s*%\s*P", rel)

    def test_the_value_is_only_made_in_one_place(self):
        # 世代のキーに書くのは newEpoch だけ（ほかの所で別の作り方の値を書いていない）
        for rel in MAKERS:
            text = (ROOT / rel).read_text(encoding="utf-8")
            writes = re.findall(r"setItem\(EPOCH_KEY\b", text)
            self.assertEqual(len(writes), 1, rel)
            self.assertIn("setItem(EPOCH_KEY", maker(rel), rel)

    def test_readers_accept_the_old_form_and_the_new_form(self):
        # 読む側は変えていない。前の形の値が端末に残っていても、そのまま読める（読めないと「世代なし」になり、消した内容が戻りうる）
        pattern = re.compile(r"^[a-z0-9]{1,40}$")
        self.assertRegex(OLD_FORM_SAMPLE, pattern)
        self.assertRegex(NEW_FORM_SAMPLE, pattern)
        for rel, count in (("pages/yachin/index.html", 1), ("pages/shigoto/index.html", 2), ("pages/sake-gamble/index.html", 2)):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertEqual(text.count(READABLE), count, rel)

    def test_key_names_are_unchanged(self):
        # キーの名前を変えると、端末に残っている世代が読まれなくなる（世代なしに戻る）
        for rel, key in (("pages/yachin/index.html", "yachin-tsugi-no-ippo-epoch-v1"),
                         ("pages/shigoto/index.html", "shigoto-memo-epoch-v1"),
                         ("pages/sake-gamble/index.html", "recovery-step-epoch-v1")):
            self.assertIn(key, (ROOT / rel).read_text(encoding="utf-8"), rel)


if __name__ == "__main__":
    unittest.main()
