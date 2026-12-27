"""「すぐ閉じる」を公開する全部のページに置き、説明・キーボード・送り元の指定をそろえた（2026-12-07、docs/review-20261207-quick-exit.md）。

外部の報告書（基準 main 178e02b）の照合結果：
- 設置範囲：相談の20ページに加えて、トップ・新着・分野別・はじめての方へ・運営者などにも置く（公開する HTML の全部）。
- ① お酒・ギャンブル：押した直後に画面全体（見出し・削除の確認の窓も）を隠す。
- ② 説明に「このサイトで保存した内容は消えない」「戻るで前に見たページが開くことがある」を足す。
- ③ キーボードで最初に届く場所に同じリンクを置く。
- ④ 送り元を渡さない指定を、全部のページにそろえる。
動きは tests/quick_exit.browser.cjs が本物のブラウザで確かめる。ここは置き忘れと言い過ぎを見張る。"""
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402
import quick_exit  # noqa: E402

REF = '<meta name="referrer" content="no-referrer">'
BACK = "「戻る」を押すと、前に見たページが開くことがあります。"
OWN = {"yachin/index.html", "sake-gamble/index.html"}  # 保存も消す、別の形


class TestQuickExitEverywhere(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.out = cls.tmp / "site"
        build.Site(ROOT / "data").build(cls.out)
        vfile = build.load_json(ROOT / "config" / "site.json", {}).get("google_site_verification_file", "")
        cls.pages = {f.relative_to(cls.out).as_posix(): f.read_text(encoding="utf-8")
                     for f in cls.out.rglob("*.html") if f.name != vfile}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_every_published_page_has_one_exit(self):
        self.assertGreaterEqual(len(self.pages), 30)
        for must in ("index.html", "news.html", "about.html", "talk.html", "hajimete.html", "unei.html", "t/housing.html"):
            self.assertIn(must, self.pages)
        for path, t in self.pages.items():
            with self.subTest(page=path):
                self.assertEqual(t.count('<div class="exit-dock">') + t.count('<div class="exit-bar">'), 1)
                self.assertIn(REF, t)
                if path not in OWN:
                    self.assertIn('<a class="exit-btn" id="quickExit" href="https://tenki.jp/" rel="noreferrer" aria-describedby="konseki">すぐ閉じる</a>', t)
                    self.assertEqual(t.count('id="konseki"'), 1)
                    self.assertEqual(t.count('window.location.replace("https://tenki.jp/")'), 1)

    def test_first_link_in_body_is_exit(self):
        """キーボードで最初に届くリンクが「すぐ閉じる」（家賃編は帯そのものが先頭、ほかは先頭に置いたリンク）。"""
        for path, t in self.pages.items():
            with self.subTest(page=path):
                body = t[t.index("<body"):]
                first = re.search(r"<a\b[^>]*>", body).group(0)
                self.assertIn('href="https://tenki.jp/"', first)
                self.assertIn('rel="noreferrer"', first)
                if path != "yachin/index.html":
                    self.assertIn('class="skip', first)

    def test_note_says_what_stays(self):
        """説明は「移る」「閲覧履歴と保存した内容は消えない」「戻るで前のページが開くことがある」。消えると言わない。"""
        for path, t in self.pages.items():
            if path in OWN:
                continue
            with self.subTest(page=path):
                i = t.index('id="konseki"')
                note = re.sub(r"<[^>]+>", "", t[i:i + 900])
                self.assertIn("天気予報のページに移ります", note)
                self.assertIn("閲覧履歴）と、このサイトで保存した内容は消えません", note)
                self.assertIn(BACK, note)
                self.assertNotIn("履歴を消します", t)

    def test_pages_that_delete_say_only_their_own(self):
        y = self.pages["yachin/index.html"]
        h = y[y.index('id="exitHelp"'):][:700]
        self.assertIn("このページで選んだ内容と、このページがこの端末に保存した内容を消します", h)
        self.assertIn("ほかのページで保存した内容（仕事のページの相談メモ、お酒・ギャンブルのページの記録）は消えません", h)
        self.assertIn(BACK, h)
        # 家賃編は、同じ説明を、暴力を選んだときに出る案内にも別の文字列で持っている。
        # 2026-12-07 に #exitHelp だけを直し、こちらが古いまま残っていた（2026-12-28 に直した）。片方だけ直さない
        dv = y[y.index("相手にこのページを見られそうなときは"):][:400]
        self.assertIn("このページで選んだ内容と、このページがこの端末に保存した内容を消します", dv)
        self.assertIn("ほかのページで保存した内容（仕事のページの相談メモ、お酒・ギャンブルのページの記録）は消えません", dv)
        self.assertIn(BACK, dv)
        self.assertNotIn("選んだ内容と、この端末に保存した内容を消します", y)
        s = self.pages["sake-gamble/index.html"]
        self.assertIn("ほかのページで保存した内容（家賃のページの入力、仕事のページの相談メモ）は消えません。" + BACK, s)
        # 保存がオンのときの知らせも、消える、と言い切らない（2026-12-28 に直した）
        self.assertNotIn("保存した記録も消えます", s)
        self.assertIn("保存した記録も消します（ブラウザの設定などによっては残ることがあります）", s)

    def test_pages_that_explain_the_two_deleting_pages_agree(self):
        """はじめての方へ・運営者・暴力から離れたあとの3ページは、保存も消す2つのページのことを、同じ文で書く（2026-12-28）。
        消える、と言い切らない。お酒・ギャンブルだけボタンの名前が違うことも書く。
        入口の名前は config/site.json から取る。名前を変えたら、3ページの文も直す。"""
        cfg = build.load_json(ROOT / "config" / "site.json", {})
        name = {t["url"].rstrip("/").rsplit("/", 1)[-1]: t.get("route_title") or t["guide_title"] for t in cfg["tools"]}
        shared = (f"「{name['yachin']}」と「{name['sake-gamble']}」の2つのページだけは、そのページで保存した内容を消してから移ります"
                  "（お酒・ギャンブルのページでは、ボタンの名前が「記録を消して閉じる」です）。"
                  "ただし、ブラウザの設定などによっては残ることがあります。")
        for path in ("hajimete.html", "unei.html", "hanarete/index.html"):
            with self.subTest(page=path):
                self.assertIn(shared, re.sub(r"<[^>]+>", "", self.pages[path]))
        # もとになる事実：名前が違うのは、お酒・ギャンブルだけ
        self.assertIn('id="quick-exit" href="https://tenki.jp/" rel="noreferrer">記録を消して閉じる', self.pages["sake-gamble/index.html"])
        self.assertIn('aria-describedby="exitHelp">すぐ閉じる</a>', self.pages["yachin/index.html"])

    def test_generated_pages_allow_the_script_by_hash(self):
        """build.py が作るページの中のスクリプトは、ハッシュで許す（'unsafe-inline' は使わない）。"""
        for path in ("index.html", "news.html", "about.html", "hajimete.html", "unei.html"):
            t = self.pages[path]
            csp = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]*)">', t).group(1)
            script_src = csp.split("script-src", 1)[1].split(";", 1)[0]
            self.assertNotIn("unsafe-inline", script_src)
            for h in build.script_hashes(t):
                self.assertIn(f"'sha256-{h}'", script_src)
            self.assertGreaterEqual(len(build.script_hashes(t)), 1)

    def test_build_stops_when_a_page_has_no_exit(self):
        with self.assertRaises(ValueError):
            build.check_exit("x.html", "<html><head></head><body><p>なにもない</p></body></html>")
        with self.assertRaises(ValueError):  # 帯はあるが、送り元を渡さない指定がない
            build.check_exit("x.html", f'<body>{quick_exit.EXIT_DOCK}</body>')
        build.check_exit("x.html", f'{REF}<body>{quick_exit.EXIT_DOCK}</body>')

    def test_sake_gamble_hides_everything_first(self):
        s = (ROOT / "pages" / "sake-gamble" / "index.html").read_text(encoding="utf-8")
        self.assertIn("const quickExit=e=>{e.preventDefault();hideAll();try{", s)
        self.assertEqual(s.count("js-quick-exit"), 4)  # 先頭のリンク、帯、削除の確認の窓、スクリプト

    def test_menu_counts_the_dock(self):
        """上に出たままの行を外す判定に、ほかのページの帯（.exit-dock）も数える。"""
        self.assertIn('document.querySelector(".exit-bar, .exit-dock")', (ROOT / "assets" / "menu.js").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
