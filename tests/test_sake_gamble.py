"""お酒・ギャンブルの困りごと（相談の準備）ページの約束を確かめる（2026-12-04）。

正本は pages/sake-gamble/index.html。根拠と判断は docs/sake-gamble.md。
実ブラウザでの確認（外部通信なし、保存の初期オフ、印刷、記録を消して閉じる）は
PR の説明に記録した。ここでは、書き換えで約束が崩れないかを静的に確かめる。
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "pages/sake-gamble/index.html").read_text(encoding="utf-8")
SCRIPT = re.search(r"<script>(.*?)</script>", PAGE, re.S).group(1)


def between(text, start, end):
    i = text.index(start)
    return text[i:text.index(end, i)]


class TestSakeGamblePage(unittest.TestCase):
    def test_single_inline_script_and_no_inline_handlers(self):
        # サイトの CSP は build.py が script ブロックのハッシュで許す。属性のイベントは許さない
        self.assertEqual(PAGE.count("<script"), 1)
        self.assertNotRegex(PAGE, r"<[^>]+\son(click|load|submit|change|input)=")
        self.assertNotIn("<script src=", PAGE)
        self.assertNotRegex(PAGE, r"\beval\(|new Function")

    def test_site_shell(self):
        self.assertIn("<!--site-menu-->", PAGE)
        self.assertIn('href="https://tako430ox-eng.github.io/shien-news/sake-gamble/"', PAGE)
        self.assertNotIn("noindex", PAGE)
        self.assertIn("くらしの助け舟", PAGE)

    def test_no_external_requests_or_tracking_params(self):
        self.assertNotIn("oai_link_source", PAGE)
        self.assertNotRegex(PAGE, r"\bfetch\(|XMLHttpRequest|sendBeacon|WebSocket")
        self.assertNotRegex(PAGE, r'<(img|iframe|script)[^>]+src="https?://|<link rel="stylesheet" href="https?://')

    def test_not_a_treatment_or_assessment_tool(self):
        # 医療機器の境目（docs/sake-gamble.md）：判定・点数・治療をうたわない
        title = between(PAGE, "<title>", "</title>")
        self.assertNotIn("回復", title)
        self.assertIn("相談の準備", title)
        for word in ("AUDIT", "PGSI", "点数", "スコア", "依存度", "重症度", "診断します", "治療します"):
            self.assertNotIn(word, PAGE, word)
        self.assertIn("病気の診断・治療・予防のためのものではありません", PAGE)  # ガイドライン 8(1) の表示の例に合わせる
        self.assertNotIn("回復を", PAGE)
        self.assertNotIn("再発予防", PAGE)
        # 体調の分岐は「見たい案内を選ぶ」もので、医学的な選別（トリアージ）と読まれる言い方をしない
        self.assertNotIn("体調を確認", PAGE)
        # 最初の画面で試す人のやる気を削がない（コタローさん 2026-12-04）。効果をうたう文も足さない
        self.assertNotIn("役に立つかどうかは、まだ確かめていません", PAGE)
        self.assertIn("選んだ内容から、体調や危険の程度を判断することはありません", PAGE)

    def test_emergency_and_youth_lines(self):
        self.assertIn("幻覚", PAGE)
        self.assertIn("0120-279-338", PAGE)   # よりそいホットライン（24時間）
        self.assertIn("0120-0-78310", PAGE)   # 24時間子供SOSダイヤル
        self.assertIn("0120-99-7777", PAGE)   # チャイルドライン
        # 生活費ページと同じ条件（厚生労働省「まもろうよ こころ」2026-12-04 確認）
        self.assertIn('tel:0120279226', PAGE)  # よりそい 福島県から
        self.assertIn('tel:05036550279', PAGE)  # よりそい 050 の IP 電話から
        self.assertIn("一部のIP電話などからはつながらない場合があります", PAGE)
        self.assertIn("https://childline.or.jp/tel/", PAGE)

    def test_forced_colors_show_checked_state(self):
        # 強制カラーでは影と背景色が消える。チェックボックスの選択を線と「✓」で示す
        css = between(PAGE, "@media (forced-colors: active)", "@media print")
        self.assertIn('.app .opt input[type="checkbox"]:checked + span::before', css)
        self.assertIn('content: "✓"', css)
        self.assertNotIn("forced-color-adjust: none", PAGE)

    def test_storage_is_opt_in(self):
        self.assertIn("const KEY='recovery-step-records-v1';", SCRIPT)
        self.assertRegex(SCRIPT, r"save:\s*false")

    def test_quick_exit_always_navigates(self):
        handler = between(SCRIPT, "const quickExit=", "\n")
        # 2026-12-07：はじめに画面全体（見出し・削除の確認の窓も）を隠してから、記録を消す
        self.assertTrue(handler.startswith("const quickExit=e=>{e.preventDefault();hideAll();try{"))
        hide = between(SCRIPT, "const hideAll=", "\n")
        self.assertIn("document.body.style.display='none'", hide)
        self.assertIn("d.close()", hide)
        self.assertIn("localStorage.removeItem(KEY)", handler)
        self.assertIn("finally{try{window.location.replace('https://tenki.jp/');}", handler)
        self.assertIn("window.location.href='https://tenki.jp/'", handler)
        # 削除確認の画面の中にも閉じるボタンがある
        dialog = between(PAGE, '<dialog id="delete-dialog"', "</dialog>")
        self.assertIn("js-quick-exit", dialog)

    def test_never_ask_to_clear_whole_site_data(self):
        # tako430ox-eng.github.io は運営者の別の道具と保存場所（オリジン）を共有する。
        # サイトデータ全体の削除を勧めると、別の道具の保存データまで消えるおそれがある（2026-12-05）
        # 12/5 の時点では言い回しの完全一致だけを見ていたため、家賃編の「このサイトのデータを消してください」を見逃した。
        # 言い回しの揺れ（データを消す／削除する、サイトデータ、Cookie）まで含めて、正本と生成元の両方を見る
        ask = re.compile(r"(サイト|Cookie|クッキー)[^。」]{0,8}データ[^。」]{0,12}(消|削除)|サイトデータ")
        files = sorted((ROOT / "pages").glob("**/*.html")) + sorted((ROOT / "scripts").glob("make_*.py"))
        for page in files:
            text = page.read_text(encoding="utf-8")
            self.assertNotRegex(text, ask, str(page.relative_to(ROOT)))
            self.assertNotIn("localStorage.clear", text, str(page.relative_to(ROOT)))

    def test_whole_site_data_pattern_catches_known_wordings(self):
        ask = re.compile(r"(サイト|Cookie|クッキー)[^。」]{0,8}データ[^。」]{0,12}(消|削除)|サイトデータ")
        for bad in ("ブラウザの設定で履歴とこのサイトのデータを消してください", "サイトデータ削除", "Cookie と他のサイトデータを削除"):
            self.assertRegex(bad, ask)

    def test_other_tab_deletion_is_not_written_back(self):
        # 別のタブで記録が消されたら、読み込んでいた記録を書き戻さない（2026-12-05、2つのタブで再現）
        self.assertIn("window.addEventListener('storage',", SCRIPT)
        persist = between(SCRIPT, "function persist(){", "\n")
        # 2026-12-05 再レビュー M1：削除の世代が変わっていても書かない（tests/multitab.browser.cjs の M1 が交差した順序で確かめる）
        self.assertTrue(persist.startswith("function persist(){if(state.save){if(deletedElsewhere()||epochChanged()){dropDeletedElsewhere();"))
        self.assertIn("state.records=state.records.filter(r=>!state.storedIds.has(r.id))", SCRIPT)
        # 1件だけの削除や、別のタブでの追加も取り込む：保存の前に保存データと突き合わせる（2026-12-05、2つのタブで再現）
        self.assertIn("function mergeWithStored(current)", SCRIPT)
        self.assertIn("records=mergeWithStored(cur)", persist)

    def test_other_tabs_multitab_guards(self):
        # 2026-12-05 外部レビュー指摘1・3・4・8。動きは tests/multitab.browser.cjs が本物のブラウザで確かめる
        toggle = between(SCRIPT, "main.querySelector('#save-toggle')", "\n")
        self.assertIn("raw=localStorage.getItem(KEY)", toggle)  # オンにする前に保存データを読む
        self.assertIn("上書きせず", toggle)
        self.assertIn("function syncMemoOutput()", SCRIPT)
        self.assertIn("bind();syncMemoOutput();}", SCRIPT)  # 作り直すたびに印刷用もそろえる
        self.assertIn("function rerenderKeepingInput()", SCRIPT)
        self.assertIn("state.deletedHere.has(x.id)", between(SCRIPT, "function mergeWithStored(", "\n"))

    def test_119_example_is_separate_from_clinic_example(self):
        # 指摘6：119で読む文と、医療機関に相談するときの文を分ける。119の例は厚生労働省の案内（まず「救急です」、住所は市町村名から）に沿う
        medical = between(SCRIPT, "function medical(){", "\n")
        self.assertIn("${call119()}", medical)
        self.assertIn("<h3>医療機関に電話で相談するときの例</h3>", medical)
        self.assertNotIn("<h3>電話で伝える例</h3>", medical)
        self.assertLess(medical.index("${call119()}"), medical.index("医療機関に電話で相談するときの例"))
        self.assertIn("${call119()}", between(SCRIPT, "function urgent(){", "\n"))
        c119 = between(SCRIPT, "function call119(){", "\n")
        self.assertIn("「救急です。住所は", c119)
        self.assertIn("市区町村名から", c119)
        self.assertIn("kakarikata.mhlw.go.jp/kakaritsuke/urgency.html", SCRIPT)
        # 再レビュー M5：症状を固定しない。置き換える部分を示し、病名を決めさせない。選んだ内容で文を変えない（引数も分岐もない）
        self.assertNotIn("お酒をやめた人が、けいれんしています", c119)
        self.assertIn("［だれが］、［いま、どうなっているか］", c119)
        self.assertIn("置き換えて", c119)
        self.assertIn("病名を決める必要はありません", c119)
        self.assertTrue(c119.startswith("function call119(){return '"))
        self.assertNotIn("state.", c119)

    def test_noscript_does_not_promise_deletion(self):
        nos = between(PAGE, "<noscript>", "</noscript>")
        self.assertIn("天気予報のページに移るだけです", nos)
        self.assertIn("保存した記録は消えません", nos)

    def test_home_choices_not_preselected(self):
        # C1：最初の画面のラジオは選ばれていない状態で始める
        self.assertIn("state.roleSet?state.role:''", SCRIPT)
        self.assertIn('id="setup-status"', SCRIPT)

    def test_in_menu_and_linked_from_seikatsuhi(self):
        build = (ROOT / "scripts/build.py").read_text(encoding="utf-8")
        self.assertIn('("sake-gamble/", "お酒・ギャンブルの困りごと")', build)  # 2026-12-06 メニューはトップの入口と同じ短い名前
        seikatsu = (ROOT / "pages/seikatsuhi/index.html").read_text(encoding="utf-8")
        self.assertIn('href="../sake-gamble/"', seikatsu)

    def test_sources_are_watched(self):
        watched = {p["url"] for p in json.loads((ROOT / "config/watch.json").read_text(encoding="utf-8"))["pages"]}
        urls = set(re.findall(r"url:'([^']+)'", SCRIPT))
        self.assertTrue(urls)
        self.assertEqual(urls - watched, set())


if __name__ == "__main__":
    unittest.main()
