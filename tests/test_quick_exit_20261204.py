"""家賃編の「すぐ閉じる」の説明が、実際の動きより多くを約束しないことを確かめる（2026-12-04）。

- JavaScript が動かないとき、「すぐ閉じる」は天気予報のページへのリンクとして働くだけで、以前に保存した内容は消えない。
- JavaScript が動いても、保存データの削除に失敗することがある（失敗しても画面は離れる）。
記録：docs/review-20261204-quick-exit.md
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
YACHIN = (ROOT / "pages/yachin/index.html").read_text(encoding="utf-8")


def between(text, start, end):
    i = text.index(start)
    return text[i:text.index(end, i)]


class TestQuickExitWording(unittest.TestCase):
    def test_static_help_does_not_promise_deletion(self):
        # #exitHelp は JavaScript の有無にかかわらず表示されるので、削除を言い切らない
        help_ = between(YACHIN, 'id="exitHelp"', "</p>")
        self.assertNotIn("内容を消して、天気予報", help_)
        self.assertIn("天気予報のページに移り", help_)
        self.assertIn("保存した内容を消します。ただし、ブラウザの設定などによっては残ることがあります", help_)
        self.assertIn("閲覧履歴に残る", help_)

    def test_noscript_says_saved_data_stays(self):
        nos = between(YACHIN, "<noscript>", "</noscript>")
        self.assertIn("天気予報のページに移るだけです", nos)
        self.assertIn("以前この端末に保存した内容は消えません", nos)

    def test_dv_message_does_not_promise_deletion(self):
        js = between(YACHIN, "if (dvHere) {", "if (s.night || s.food)")
        self.assertNotIn("内容を消して、天気予報", js)
        self.assertIn("保存した内容を消します。ただし、ブラウザの設定などによっては残ることがあります", js)

    def test_no_other_place_promises_deletion(self):
        self.assertNotRegex(YACHIN, r"保存した内容を消して")

    def test_exit_always_navigates(self):
        # 消す処理で何かが失敗しても、finally で必ず移動する
        handler = between(YACHIN, '$("quickExit").addEventListener("click"', "\n  });")
        self.assertIn("ev.preventDefault();", handler)
        self.assertRegex(handler, re.compile(r"finally \{\s*try \{ window\.location\.replace\(\"https://tenki\.jp/\"\); \}"))
        self.assertIn('window.location.href = "https://tenki.jp/"', handler)
        self.assertLess(handler.index("ev.preventDefault();"), handler.index("try {"))


if __name__ == "__main__":
    unittest.main()
