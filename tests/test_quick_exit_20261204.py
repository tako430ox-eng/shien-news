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
        self.assertIn("閲覧履歴に残ります", help_)  # 2026-12-28 文を分けた。履歴の消し方は、次の段落（#exitRireki）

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


class TestOtherTabs(unittest.TestCase):
    # 2026-12-05 外部レビュー指摘2・5。動きは tests/multitab.browser.cjs が本物のブラウザで確かめる
    def test_cleared_elsewhere_is_not_written_back(self):
        save = between(YACHIN, "  function save() {", "\n  }")
        # 2026-12-05 再レビュー M1：別のタブで消されて削除の世代が変わったときも、書き戻さない
        self.assertIn('if (linked && (storedNow() === null || epochNow() !== linkedEp)) { clearedElsewhere(); return; }', save)
        self.assertLess(save.index("clearedElsewhere"), save.index("localStorage.setItem"))
        self.assertIn('window.addEventListener("storage"', YACHIN)
        self.assertIn('new BroadcastChannel("yachin-quick-exit")', YACHIN)
        handler = between(YACHIN, '$("quickExit").addEventListener("click"', "\n  });")
        self.assertIn('exitChannel.postMessage("exit")', handler)

    def test_help_points_to_this_page_not_site_data(self):
        help_, nos = between(YACHIN, 'id="exitHelp"', "</div>"), between(YACHIN, "<noscript>", "</noscript>")
        for part in (help_, nos):
            self.assertNotIn("サイトのデータ", part)
            self.assertIn("「全部消す」", part)
        # スクリプトが動かないとき、「すぐ閉じる」はただのリンクなので、このページは履歴の一覧に出る
        self.assertIn("履歴からこのページだけを消", nos)
        # スクリプトが動くときは、履歴の一覧にこのページが出ないことや、天気予報のページの名前で出ることがある（2026-12-28）。
        # このページだけを消す、とは案内しない。履歴の一覧から、このサイトの行と、天気予報のページの行の両方を、残さず消す、と案内する
        # （文と置き場所は tests/test_history_after_exit_20261228.py が見る）
        self.assertNotIn("このページだけを消", help_)
        self.assertIn("このサイトの行と、天気予報のページの行を、残さず消してください", help_)


if __name__ == "__main__":
    unittest.main()
