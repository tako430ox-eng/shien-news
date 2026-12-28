"""「すぐ閉じる」のあとの履歴の説明が、確かめた動きとそろっていることを見る（2026-12-28）。

確かめた動き（パソコン版の Chromium 159。docs/review-20261207-quick-exit.md の 6）：
- スクリプトで移ると（location.replace）、押したページの履歴の出方が、使い方で変わる。
  - 初めて開いたページで、そのまま押す：履歴の一覧と検索に出ない。出るのは、行き先の天気予報のページの行だけ。
    記録は残っていて、アドレス欄の候補に、行き先の題名つきで出る。天気予報のページの行を消すと、押したページの記録もなくなる。
  - 場面を選んだあと・ページの中のリンクを押したあと：押したページの行が、本当の題名で一覧に出る。
  - 読み込み直したあと・前にも同じページを開いていたとき：押したページの行が、行き先の題名で一覧に出る。
  - あとの2つは、天気予報のページの行を消しても、押したページの行と記録が残る。
- スクリプトが動かないときは、ただのリンクで移るので、押したページも一覧に出る。
ほかのブラウザやスマホでは確かめていないので、画面には、ブラウザや使い方によって、と書く。

見ること：
- 履歴の消し方を案内しているページ（家賃編の2か所、暴力から離れたあと、若い人）と、サイト全体の説明（はじめての方へ、運営者）に、
  同じ説明がある（文の正本は scripts/quick_exit.py の history_after_exit）。作ったサイトでも見る。
- 手で書いた3つの要素（家賃編の #exitRireki、はじめての方への箇条、運営者の #rireki）は、中身が決めた文とちょうど同じ。
- 「すぐ閉じる」の説明で、このページだけを履歴から消す、と案内するのは、スクリプトが動かないときの文だけ。
  履歴を消すよう案内するページには、この説明がある。
- 説明のもとになる作り：3つの形のスクリプトが、location.replace で移る。変えたら、ブラウザで確かめ直して、説明も直す。
- 説明が、確かめた範囲を超えない（どのブラウザでも、と書かない。履歴が消える、記録が残らない、と書かない）。
見ないこと：ブラウザの実際の動き（確かめ方は tests/manual/history_after_exit.cjs。GitHub 上では走らせない）。
暴力を選んだときの案内が、画面に出ること（tests/test_yachin.cjs が見る）。
共通の説明（#konseki）の文（tests/test_quick_exit_20261207.py が見る）。
"""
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

PAGE = quick_exit.HISTORY_AFTER_EXIT
SITE = quick_exit.HISTORY_AFTER_EXIT_SITE
FIX = "（直すときは scripts/quick_exit.py の history_after_exit と、手で書いている pages/yachin/index.html の2か所、pages/hajimete.html、pages/unei.html をそろえる）"
MANUAL = "（ブラウザでの確かめ直しは node tests/manual/history_after_exit.cjs <作ったサイト>。記録は docs/review-20261207-quick-exit.md の 6）"
# 家賃編の開く行の段落で、正本の文のあとに続ける文
YACHIN_TAIL = ("履歴の消し方は、ブラウザによって違います。"
               "履歴に残したくないときは、ブラウザのシークレットモード（プライベートブラウズ）で開き、見終わったら、その画面をすべて閉じてください。")
# 運営者のページで、正本の文のあとに続ける、確かめた範囲
UNEI_RANGE = ("パソコン版の Chromium（Chrome のもとになっているブラウザ）で、2026年12月28日に確かめました。"
              "ページを初めて開いて、そのまま押したときは、一覧に出たのは天気予報のページの行だけでした。"
              "場面を選んだあと、読み込み直したあと、前にも同じページを開いていたときは、押したページの行も一覧に出ました。"
              "このときは、天気予報のページの行を消しても、押したページの行が残りました。"
              "ほかのブラウザやスマホでは、確かめていません。")
# 消える・残らない・出ない、という言い切りと、どのブラウザでも、という言い方
PROMISE = re.compile(r"(記録|履歴)(は|も|が)(消え|残りません|残らな|なくなり)|消えます|消せます|残りません|候補に(は)?出ません|出なくなります|どのブラウザでも|すべてのブラウザ|必ず")


def text_of(html):
    return re.sub(r"<[^>]+>", "", html)


def element(html, start, tag):
    """start（開始タグの中の文字）を含む要素を、同じ名前のタグの入れ子を数えて切り出す。"""
    i = html.index(start)
    i = html.rindex("<" + tag, 0, i + len(tag) + 1)  # start が開始タグの頭から始まるときも、その要素を取る
    depth = 0
    for m in re.finditer(rf"<(/?){tag}\b[^>]*>", html[i:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return html[i:i + m.end()]
    raise AssertionError(f"{start} の要素が閉じていない")


class TestWordingOfTheSource(unittest.TestCase):
    """文の正本が、確かめた範囲を超えないこと。"""

    def test_the_sentences(self):
        self.assertEqual(
            PAGE,
            "履歴を消すときは、このサイトの行と、天気予報のページの行を、全部消してください。"
            "「すぐ閉じる」で移ったあとは、ブラウザや使い方によって、このページが、履歴の一覧に出ないことや、天気予報のページの名前で出ることがあります。"
            "一覧に出ないときも、記録は残っています。"
            "検索の言葉やアドレスを入れる欄に文字を打つと、候補にこのページが出ることがあります。",
            "文を変えるときは、確かめた動きと照らす" + MANUAL + FIX)
        self.assertEqual(PAGE.count("このページ"), 2)
        self.assertEqual(SITE, PAGE.replace("このページ", "押したページ"))

    def test_hedged_and_does_not_promise(self):
        for s in (PAGE, SITE):
            with self.subTest(s=s[-20:]):
                # 天気予報のページの行だけ、このサイトの行だけでは、記録が残ることがある（確かめた動き）。両方を消すよう案内する
                self.assertIn("このサイトの行と、天気予報のページの行を、全部消してください。", s)
                self.assertIn("ブラウザや使い方によって", s)   # 確かめたのはパソコン版の Chromium だけ。同じブラウザでも、使い方で変わる
                self.assertIn("出ることがあります", s)
                self.assertIn("記録は残っています", s)
        for name, s in (("正本", PAGE), ("正本（サイト全体）", SITE), ("家賃編の続きの文", YACHIN_TAIL), ("運営者のページの確かめた範囲", UNEI_RANGE)):
            with self.subTest(name=name):
                m = PROMISE.search(s)
                self.assertIsNone(m, f"{name}に、言い切りがある：{m.group(0) if m else ''}")


class TestPagesCarryTheExplanation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = {p: (ROOT / "pages" / p).read_text(encoding="utf-8")
                   for p in ("yachin/index.html", "hanarete/index.html", "wakamono/index.html", "hajimete.html", "unei.html")}
        cls.tmp = Path(tempfile.mkdtemp())
        out = cls.tmp / "site"
        build.Site(ROOT / "data").build(out)
        cls.built = {f.relative_to(out).as_posix(): f.read_text(encoding="utf-8") for f in out.rglob("*.html")}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_yachin_both_places(self):
        """家賃編は、「すぐ閉じる」の説明を2か所に持つ（開く行の中と、暴力を選んだときの案内）。片方だけ直さない。"""
        y = self.src["yachin/index.html"]
        row = element(y, 'id="exitHelpRow"', "details")
        # 開く行の中の段落は、正本の文と、続きの2文。ほかの文を足したり、段落の形を変えたりしたら、ここも直す
        self.assertEqual(element(y, 'id="exitRireki"', "p"), '<p class="small" id="exitRireki">' + PAGE + YACHIN_TAIL + "</p>", "開く行の中の段落" + FIX)
        # 帯の説明として読み上げられる段落（#exitHelp）は、長くしない。履歴の消し方は、次の段落に書く
        help_ = element(y, 'id="exitHelp"', "p")
        self.assertIn("このページを開いたことは、ブラウザの閲覧履歴に残ります。</p>", help_)
        self.assertNotRegex(help_, "アドレス|候補|天気予報のページの行")
        self.assertLess(row.index('id="exitHelp"'), row.index('id="exitRireki"'))
        # 暴力を選んだときの案内は、2つの段落。1つ目は、押すと何が起きるかと、保存を押さないこと。2つ目が、履歴の説明
        dv = y[y.index("相手にこのページを見られそうなときは"):]
        first, rest = dv.split("</span>');", 1)
        self.assertTrue(first.endswith("「戻る」を押すと、前に見たページが開くことがあります。「この端末に保存」は押さないでください。"), "暴力を選んだときの案内" + FIX)
        self.assertNotRegex(first, "アドレス|候補|天気予報のページの行")
        second = [ln for ln in rest.split("</span>');", 1)[0].split("\n") if ln.strip() and not ln.strip().startswith("//")]
        self.assertEqual([ln.strip() for ln in second],
                         ["parts.push('<span class=\"small\">このページを開いたことは、ブラウザの閲覧履歴に残ります。" + PAGE],
                         "暴力を選んだときの案内の、履歴の段落（コメントにしたり、条件の中に入れたりしない）" + FIX)
        self.assertEqual(y.count(PAGE), 2, "家賃編に、正本の文が2か所" + FIX)

    def test_hanarete_and_wakamono(self):
        h = element(self.src["hanarete/index.html"], '<div class="notice" id="konseki">', "div")
        self.assertIn("<li>" + PAGE + "</li>", h, FIX)
        # 履歴の消し方の箇条のすぐ下に置く
        self.assertRegex(h, r"履歴からこのページを消してください（方法はブラウザによって違います）。</li>\s*<li>" + re.escape(PAGE))
        w = element(self.src["wakamono/index.html"], 'id="kinkyu"', "div")
        self.assertRegex(w, r"使ったあとで履歴を消してください（当サイトの判断です）。</p>\s*<p>" + re.escape(PAGE) + "</p>", FIX)

    def test_site_wide_pages(self):
        for p in ("hajimete.html", "unei.html"):
            with self.subTest(page=p):
                s = self.src[p]
                self.assertEqual(s.count(SITE), 1, FIX)
                self.assertNotIn(PAGE, s)  # このページ、ではなく、押したページ
        # はじめての方へ：「すぐ閉じる」の箇条（#konseki）のすぐ下に、正本の文だけの箇条
        self.assertRegex(self.src["hajimete.html"], r'<li id="konseki">[^\n]*</li>\n<li>' + re.escape(SITE) + r"</li>\n", FIX)
        # 運営者のページ：同じ場所に、正本の文と、確かめた範囲
        u = self.src["unei.html"]
        self.assertEqual(element(u, 'id="rireki"', "li"), '<li id="rireki">' + SITE + UNEI_RANGE + "</li>", "運営者のページの箇条" + FIX)
        self.assertRegex(u, r'<li id="konseki">[^\n]*</li>\n<li id="rireki">')

    def test_built_site(self):
        """作ったサイトにも、同じ説明が出る。ほかのページには出ない（置く場所を決めている）。"""
        self.assertGreaterEqual(len(self.built), 30)
        want = {"yachin/index.html": (PAGE, 2), "hanarete/index.html": (PAGE, 1), "wakamono/index.html": (PAGE, 1),
                "hajimete.html": (SITE, 1), "unei.html": (SITE, 1)}
        for path, t in self.built.items():
            with self.subTest(page=path):
                s, n = want.get(path, (None, 0))
                plain = text_of(t)
                got = plain.count(PAGE) + plain.count(SITE)
                if s is None:
                    self.assertEqual(got, 0, f"{path} に、履歴の説明がある。置く所を増やすなら、このテストの want と、docs/review-20261207-quick-exit.md の 6 に足す")
                else:
                    self.assertEqual(got, n, FIX)
                    self.assertEqual(plain.count(s), n, FIX)

    def test_only_the_noscript_text_says_this_page_only(self):
        """このページだけを履歴から消す、という案内は、スクリプトが動かないときの文（<noscript>）にだけ置く。
        スクリプトが動くとき、押したページは、履歴の一覧に出ないことがある。"""
        for path, t in self.built.items():
            with self.subTest(page=path):
                outside = re.sub(r"<noscript>.*?</noscript>", "", t, flags=re.S)
                m = re.search(r"履歴から[^。]{0,12}このページだけ|このページだけを?[^。]{0,8}履歴から", outside)
                if m:
                    self.fail(f"{path} の、<noscript> の外に、このページだけを履歴から消す、という案内がある：{m.group(0)}" + FIX)
        y = self.src["yachin/index.html"]
        nos = y[y.index("<noscript>"):y.index("</noscript>")]
        self.assertIn("履歴からこのページだけを消すこともできます", nos)

    def test_pages_that_tell_to_delete_history_carry_the_explanation(self):
        """履歴を消すよう案内するページには、この説明を置く（発信履歴は別）。新しいページに案内を足したときに、気づけるように。"""
        advised = []
        for path, t in sorted(self.built.items()):
            plain = text_of(re.sub(r"<noscript>.*?</noscript>", "", t, flags=re.S))
            m = re.search(r"(?<!発信)履歴(を|から[^。]{0,16}を?)消(し|す)", plain)
            if not m:
                continue
            advised.append(path)
            with self.subTest(page=path):
                self.assertTrue(PAGE in plain or SITE in plain,
                                f"{path} は、履歴を消すよう案内している（{m.group(0)}）のに、「すぐ閉じる」のあとの履歴の説明がない" + FIX)
        self.assertEqual(advised, ["hajimete.html", "hanarete/index.html", "unei.html", "wakamono/index.html", "yachin/index.html"],
                         "履歴を消すよう案内するページが変わった。docs/review-20261207-quick-exit.md の 6 の、置いた所も直す")


class TestBasisInTheScripts(unittest.TestCase):
    """説明のもとになる作り。変えたら、ブラウザで確かめ直して（tests/manual/history_after_exit.cjs）、説明も直す。"""

    def test_scripts_leave_by_replace(self):
        msg = "「すぐ閉じる」の移り方を変えたら、履歴の一覧やアドレス欄の候補の出方が変わる。確かめ直して、説明を直す" + MANUAL + FIX
        # ふつうは置き換えて移り（replace）、それが失敗したときだけ、ふつうに移る（href）
        leave = r'window\.location\.replace\("https://tenki\.jp/"\);\s*\}\s*catch\s*\(\w+\)\s*\{\s*window\.location\.href\s*=\s*"https://tenki\.jp/"'
        y = (ROOT / "pages/yachin/index.html").read_text(encoding="utf-8")
        handler = y[y.index('$("quickExit").addEventListener("click"'):]
        handler = handler[:handler.index("\n  });")]
        self.assertEqual(len(re.findall(leave, handler)), 1, msg)
        self.assertEqual(handler.count("window.location."), 2, msg)
        self.assertEqual(len(re.findall(leave, quick_exit.EXIT_SCRIPT)), 1, msg)
        self.assertEqual(quick_exit.EXIT_SCRIPT.count("window.location."), 2, msg)
        # 画面の下の帯と、キーボードで最初に届くリンクの両方に、同じ処理を付けている
        self.assertRegex(quick_exit.EXIT_SCRIPT, r'\["quickExit", "quickExitTop"\]\.forEach\(function \(id\) \{\s*var \w+ = document\.getElementById\(id\);\s*if \(\w+\) \w+\.addEventListener\("click", leave\)', msg)
        s = (ROOT / "pages/sake-gamble/index.html").read_text(encoding="utf-8")
        q = s[s.index("const quickExit=e=>"):]
        q = q[:q.index("\n")]
        self.assertRegex(q, r"location\.replace\('https://tenki\.jp/'\)[^}]*\}\s*catch[^{]*\{[^}]*location\.href='https://tenki\.jp/'", msg)
        self.assertEqual(q.count("location."), 2, msg)

    def test_plain_link_without_script(self):
        """スクリプトが動かないときは、ただのリンク（ふつうに移るので、押したページも履歴の一覧に出る）。"""
        y = (ROOT / "pages/yachin/index.html").read_text(encoding="utf-8")
        self.assertIn('id="quickExit" href="https://tenki.jp/" rel="noreferrer" aria-describedby="exitHelp"', y)
        self.assertIn('id="quickExit" href="https://tenki.jp/" rel="noreferrer" aria-describedby="konseki"', quick_exit.EXIT_DOCK)


if __name__ == "__main__":
    unittest.main()
