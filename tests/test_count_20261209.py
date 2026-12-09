"""ページが開かれた回数を数える仕組み（2026-12-09 コタローさん「アクセス解析も入れれるならいれましょう」、GoatCounter を選択）と、
支援を「人に知られたくないこと」として扱わない言い方（同日の方針）。

- config/site.json の analytics.goatcounter_code が空のあいだは、何も入れない。説明も「入れていません」のまま。
- 書いたときだけ、全部のページに assets/count.js と、その送り先1つだけを許す CSP が入り、説明の文が入れ替わる。
- 送るのはページの場所と、来たサイトの名前だけ。Cookie・端末への保存・画像での送信を使わない。
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402
import quick_exit  # noqa: E402


def built(code):
    site = build.Site(ROOT / "data")
    site.cfg = dict(site.cfg, analytics={"goatcounter_code": code})
    out = Path(tempfile.mkdtemp()) / "site"
    site.build(out)
    return out


class TestCount(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.off, cls.on = built(""), built("rei-code")
        cls.pages = sorted(p.relative_to(cls.on).as_posix() for p in cls.on.rglob("*.html"))

    def read(self, root, rel):
        return (root / rel).read_text(encoding="utf-8")

    def test_off_adds_nothing_and_keeps_the_promise(self):
        self.assertFalse((self.off / "assets" / "count.js").exists())
        for rel in self.pages:
            text = self.read(self.off, rel)
            self.assertNotIn("count.js", text, rel)
            self.assertNotIn("goatcounter", text, rel)
            self.assertNotIn("<!--count:", text, rel)
            self.assertIn("connect-src 'none'", text, rel)
        self.assertIn("広告もアクセス解析も入れていません", self.read(self.off, "hajimete.html"))
        self.assertIn("アクセス解析や広告のプログラムも入れていません", self.read(self.off, "unei.html"))
        self.assertIn("アクセス解析や広告のプログラムも入れていません", self.read(self.off, "about.html"))
        self.assertNotIn('id="kazu"', self.read(self.off, "unei.html"))

    def test_on_every_page_counts_and_csp_opens_only_that_endpoint(self):
        for rel in self.pages:
            text = self.read(self.on, rel)
            up = "../" * rel.count("/")
            self.assertEqual(text.count(f'<script src="{up}assets/count.js" defer></script>'), 1, rel)
            csp = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]*)">', text).group(1)
            self.assertIn("connect-src https://rei-code.goatcounter.com/count;", csp, rel)
            self.assertIn("img-src 'self' data:;", csp, rel)
            self.assertRegex(csp, r"script-src 'self'( 'sha256-[A-Za-z0-9+/=]+')*;", rel)  # ほかの会社のスクリプトは許さない
            self.assertEqual(len(re.findall(r"https://[a-z0-9.-]+", csp)), 1, rel)
            self.assertNotIn("<!--count:", text, rel)

    def test_script_sends_only_path_and_referrer_host(self):
        js = self.read(self.on, "assets/count.js")
        self.assertIn('location.hostname !== "tako430ox-eng.github.io"', js)
        self.assertIn('"https://rei-code.goatcounter.com/count?p="', js)
        self.assertIn("location.pathname", js)
        self.assertIn("u.origin", js)
        self.assertIn("navigator.doNotTrack", js)
        self.assertIn("globalPrivacyControl", js)
        for banned in ("cookie", "localStorage", "sessionStorage", "location.href", "location.search", "location.hash",
                       "document.title", "screen", "new Image", "fetch(", "XMLHttpRequest", "userAgent"):
            self.assertNotIn(banned, js, banned)

    def test_on_explains_what_where_why(self):
        unei = self.read(self.on, "unei.html")
        sec = unei[unei.index('<h2 id="kazu">'):unei.index("<h2>正しいページの見分け方</h2>")]
        for must in ("送るもの", "送らないもの", "送り先", "GoatCounter", "rei-code.goatcounter.com", "直す順番を決めるため",
                     "Cookie", "数えられたくないとき", "Do Not Track", "最長8時間", "https://www.goatcounter.com/privacy"):
            self.assertIn(must, sec, must)
        for rel in ("unei.html", "hajimete.html", "about.html"):
            text = self.read(self.on, rel)
            self.assertNotIn("解析も入れていません", text, rel)
            self.assertNotIn("解析や広告のプログラムも入れていません", text, rel)
            self.assertNotIn("ほかの会社のサーバーには接続しません", text, rel)
            self.assertIn("#kazu", text, rel)

    def test_bad_code_stops_the_build(self):
        for bad in ("Rei", "a.b", "https://x.goatcounter.com", "a b", "-a"):
            with self.assertRaises(ValueError, msg=bad):
                build.count_endpoint({"analytics": {"goatcounter_code": bad}})


class TestWording(unittest.TestCase):
    """支援を調べること・使うことを、隠すこととして書かない。「すぐ閉じる」は身を守る道具として説明する。"""

    def test_quick_exit_is_explained_as_safety(self):
        self.assertIn("安全のために、すぐ閉じたいとき", quick_exit.NOTE_H)
        self.assertIn("画面を見られると危ない相手", quick_exit.NOTE)
        for f in ("hajimete.html", "unei.html", "yachin/index.html"):
            self.assertIn("画面を見られると危ない相手がそばに来たときのためのボタンです", (ROOT / "pages" / f).read_text(encoding="utf-8"), f)

    def test_no_page_frames_support_as_something_to_hide(self):
        for f in sorted((ROOT / "pages").rglob("*.html")):
            text = f.read_text(encoding="utf-8")
            for banned in ("人に見られたくない", "人に見られそうなときに", "親族に知られたくない", "知られたくない親族", "郵便を見られたくない"):
                self.assertNotIn(banned, text, f"{f.relative_to(ROOT)}：{banned}")

    def test_first_visit_page_says_using_support_is_a_right(self):
        html = (ROOT / "pages" / "hajimete.html").read_text(encoding="utf-8")
        sec = html[html.index('<h2 id="kenri">'):html.index("<h2>このサイトがすること・しないこと</h2>")]
        self.assertIn("生活保護の申請は国民の権利です。生活保護を必要とする可能性はどなたにもあるものですので、ためらわずにご相談ください。", sec)
        self.assertIn("https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/seikatsuhogo/seikatsuhogopage.html", sec)
        self.assertIn("当サイトの考えです", sec)


if __name__ == "__main__":
    unittest.main()
