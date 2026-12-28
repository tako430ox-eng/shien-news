"""「すぐ閉じる」のあとの履歴の説明が、確かめた動きとそろっていることを見る（2026-12-28）。

確かめた動き（パソコン版の Chromium 159。docs/review-20261207-quick-exit.md の 6）：
- スクリプトで移ると（location.replace）、押したページの履歴の出方が、使い方で変わる。
  - 初めて開いたページで、そのまま押す：履歴の一覧と検索に出ない。出るのは、行き先の天気予報のページの行だけ。
    記録は残っていて、アドレス欄の候補に、行き先の題名つきで出る。天気予報のページの行を消すと、押したページの記録もなくなる。
  - 場面を選んだあと・同じページの中を移るリンクを押したあと：押したページの行が、本当の題名で一覧に出る。
  - 読み込み直したあと：押したページの行が、行き先の題名で一覧に出る。前にも同じページを開いていたときも、そう出ることがある
    （前の回も、開いてそのまま押していたときは、出ない）。
  - 行が出るときは、天気予報のページの行を消しても、押したページの行と記録が残る。
- スクリプトが動かないときは、ただのリンクで移るので、押したページも一覧に出る。
ほかのブラウザやスマホでは確かめていないので、画面には、ブラウザや使い方によって、と書く。

見ること：
- 履歴の消し方を案内しているページ（家賃編の2か所、暴力から離れたあと、若い人）と、サイト全体の説明（はじめての方へ、運営者）に、
  同じ説明がある（文の正本は scripts/quick_exit.py の history_after_exit）。作ったサイトでも見る。
- 手で書いた要素（家賃編の #exitHelp と #exitRireki、暴力を選んだときの案内の2つの段落、はじめての方への箇条、
  運営者の #rireki と #rirekiHani）と、共通の説明（quick_exit.NOTE）、共通の説明を使わずに手で書いている「すぐ閉じる」の説明
  （暴力から離れたあとの #konseki の1つ目の箇条、若い人・はじめての方へ・運営者の #konseki）は、中身が決めた文とちょうど同じ。
  言い切りの文や、片方の行だけを消す案内を足したら、落ちる。
- 「すぐ閉じる」の説明で、このページだけを履歴から消す、と案内するのは、スクリプトが動かないときの文だけ。
  履歴を消すよう案内するページには、この説明がある（案内を見つける形は、言葉の網。拾わない言い方がありうる）。
- 説明のもとになる作り：3つの形のスクリプトが、location.replace で移る。変えたら、ブラウザで確かめ直して、説明も直す。
- 説明が、確かめた範囲を超えない（どのブラウザでも、と書かない。履歴が消える、記録が残らない、と書かない）。
見ないこと：ブラウザの実際の動き（確かめ方は tests/manual/history_after_exit.cjs。GitHub 上では走らせない）。
暴力を選んだときの案内が、画面に出ること（tests/test_yachin.cjs が見る）。
説明が画面に見えること（家賃編の開く行だけは、コメントや hidden、表示を消す決まりがないことを見る。ほかの隠し方は見ていない）。
説明のとなりに、別の箇条や段落を足した形（人の目で見る）。暴力から離れたあとの #konseki の、2つ目からの箇条に足した文（人の目で見る）。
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
FIX = ("（直すときは scripts/quick_exit.py の history_after_exit と、手で書いている pages/yachin/index.html の2か所、pages/hajimete.html、pages/unei.html、"
       "このテストの決めた文、tests/test_yachin.cjs をそろえる）")
MANUAL = "（ブラウザでの確かめ直しは node tests/manual/history_after_exit.cjs <作ったサイト>。記録は docs/review-20261207-quick-exit.md の 6）"
# 家賃編の「すぐ閉じる」の説明として結ばれた段落（#exitHelp）。ボタンの説明として読み上げられるので、履歴の消し方は、次の段落に書く
YACHIN_HELP = ("画面の下の「すぐ閉じる」は、暴力をふるう人など、画面を見られると危ない相手がそばに来たときのためのボタンです。"
               "押すと天気予報のページに移り、このページで選んだ内容と、このページがこの端末に保存した内容を消します。"
               "ただし、ブラウザの設定などによっては残ることがあります。次に開いたときに残っていたら、下の「全部消す」を押してください。"
               "ほかのページで保存した内容（仕事のページの相談メモ、お酒・ギャンブルのページの記録）は消えません。"
               "「戻る」を押すと、前に見たページが開くことがあります。このページを開いたことは、ブラウザの閲覧履歴に残ります。")
# 家賃編の開く行の段落（#exitRireki）で、正本の文のあとに続ける文
YACHIN_TAIL = ("履歴の消し方は、ブラウザによって違います。"
               "履歴に残したくないときは、ブラウザのシークレットモード（プライベートブラウズ）で開き、見終わったら、その画面をすべて閉じてください。")
# 家賃編の、暴力を選んだときの案内の、1つ目の段落（押すと何が起きるかと、保存を押さないこと）
YACHIN_DV_FIRST = ("相手にこのページを見られそうなときは、画面の下の「すぐ閉じる」を押してください。"
                   "天気予報のページに移り、このページで選んだ内容と、このページがこの端末に保存した内容を消します。"
                   "ただし、ブラウザの設定などによっては残ることがあります。"
                   "ほかのページで保存した内容（仕事のページの相談メモ、お酒・ギャンブルのページの記録）は消えません。"
                   "「戻る」を押すと、前に見たページが開くことがあります。「この端末に保存」は押さないでください。")
# 暴力から離れたあとのページで、正本の文のあとに続ける文
HANARETE_TAIL = "履歴の消し方は、ブラウザによって違います。"
# 運営者のページで、説明の箇条のすぐ下に置く、確かめた範囲
UNEI_RANGE = ("上の履歴の出方は、パソコン版の Chromium（Chrome のもとになっているブラウザ）で、2026年12月28日に確かめました。"
              "ページを初めて開いて、そのまま押したときは、一覧に出たのは天気予報のページの行だけでした。"
              "相談のページで場面を選んだあと、同じページの中を移るリンク（「場面を選ぶ ↓」など）を押したあと、読み込み直したあとは、押したページの行も一覧に出ました。"
              "このときは、天気予報のページの行を消しても、押したページの行が残りました。"
              "前にも同じページを開いていたときは、押したページの行が出ることも、出ないこともありました。"
              "ほかのブラウザやスマホ、本物の天気予報のページでは、確かめていません。")
# 全部のページに共通の説明（各ページの #konseki）。変えるときは、docs/review-20261207-quick-exit.md の 5 の決まりと照らす
COMMON_NOTE = ("暴力をふるう人など、画面を見られると危ない相手がそばに来たときのためのボタンです。"
               "画面の下の「すぐ閉じる」を押すと、天気予報のページに移ります。"
               "このページを開いた記録（閲覧履歴）と、このサイトで保存した内容は消えません。"
               "「戻る」を押すと、前に見たページが開くことがあります。")
# 共通の説明を使わず、同じ役目の文を手で書いているページ（「すぐ閉じる」の説明として結ばれた要素）。決めた文のまま
HANARETE_NOTE = ("画面の下の「すぐ閉じる」を押すと、天気予報のページに移ります。"
                 "このページを開いた記録（閲覧履歴）と、このサイトで保存した内容は消えません。"
                 "「戻る」を押すと、前に見たページが開くことがあります。")
WAKAMONO_NOTE = HANARETE_NOTE   # 若い人のページは、段落（<p id="konseki">）。文は同じ
SITE_NOTE = ("どのページにも、画面の下に「すぐ閉じる」があります。"
             "暴力をふるう人など、画面を見られると危ない相手がそばに来たときのためのボタンです。"
             "押すと、天気予報のページに移ります。"
             "このページを開いた記録（閲覧履歴）と、このサイトで保存した内容は消えません。"
             "「戻る」を押すと、前に見たページが開くことがあります。"
             "「家賃が払えない」と「お酒・ギャンブルの困りごと」の2つのページだけは、そのページで保存した内容を消してから移ります"
             "（お酒・ギャンブルのページでは、ボタンの名前が「記録を消して閉じる」です）。"
             "ただし、ブラウザの設定などによっては残ることがあります。")
NOTE_MSG = ("「すぐ閉じる」の説明として読まれる文。言い切りや、履歴の消し方を足さない（消し方は、history_after_exit の文で書く）。"
            "直したなら、docs/review-20261207-quick-exit.md の 5 の決まりと照らし、このテストの決めた文も直す")
# 消える・残らない・出ない、という言い切りと、どのブラウザでも、という言い方
PROMISE = re.compile(r"(記録|履歴)(は|も|が)(消え|残りません|残らな|なくなり)|消えます|消せます|残りません|候補に(は)?出ません|出なくなります|どのブラウザでも|すべてのブラウザ|必ず|だけ(を)?消|消せば|十分|足ります|分かりません")
# 履歴を消すよう案内している文（発信履歴は別）。新しいページに案内を足したときに、気づくための形
# 言葉の網なので、拾わない言い方がありうる（履歴のことを書く文を足したときは、人が読む）。打ち消しの文（履歴を消しません、など）にも当たる
ADVISES = re.compile(r"(?<!発信)履歴(を|は|も|の|から)[^。]{0,16}?(消(し|す|せ|去)|削除|クリア)"
                     r"|(開いた|見た|ブラウザの|閲覧の|閲覧した)記録[^。]{0,10}(消(し|す|せ|去)|削除)"
                     r"|(?<!発信)履歴(が|に)残[^。]{0,14}(。[^。]{0,14})?(消(し|す|せ|去)|削除)")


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
            "履歴を消すときは、履歴の一覧から、このサイトの行と、天気予報のページの行を、残さず消してください。"
            "「すぐ閉じる」で移ったあとは、ブラウザや使い方によって、このページが、一覧に、このページの名前で出ることも、天気予報のページの名前で出ることも、出ないこともあります。"
            "一覧に出ないときも、記録は残っています。"
            "検索の言葉やアドレスを入れる欄に文字を打つと、候補にこのページが出ることがあります。",
            "文を変えるときは、確かめた動きと照らす" + MANUAL + FIX)
        # サイト全体の説明は、このページ、を、押したページ（2回目からは、そのページ）にした形
        self.assertEqual(
            SITE,
            "履歴を消すときは、履歴の一覧から、このサイトの行と、天気予報のページの行を、残さず消してください。"
            "「すぐ閉じる」で移ったあとは、ブラウザや使い方によって、押したページが、一覧に、そのページの名前で出ることも、天気予報のページの名前で出ることも、出ないこともあります。"
            "一覧に出ないときも、記録は残っています。"
            "検索の言葉やアドレスを入れる欄に文字を打つと、候補にそのページが出ることがあります。",
            "文を変えるときは、確かめた動きと照らす" + MANUAL + FIX)
        self.assertEqual(SITE, quick_exit.history_after_exit("押したページ", "そのページ"))

    def test_hedged_and_does_not_promise(self):
        for s in (PAGE, SITE):
            with self.subTest(s=s[-20:]):
                # 天気予報のページの行だけ、このサイトの行だけでは、記録が残ることがある（確かめた動き）。両方を、残さず消すよう案内する
                self.assertIn("履歴の一覧から、このサイトの行と、天気予報のページの行を、残さず消してください。", s)
                # 全部消す、とは書かない（履歴をまるごと消す、と読める。家賃編のボタンの名前「全部消す」とも重なる）
                self.assertNotIn("全部", s)
                self.assertIn("ブラウザや使い方によって", s)   # 確かめたのはパソコン版の Chromium だけ。同じブラウザでも、使い方で変わる
                self.assertIn("出ないこともあります", s)
                self.assertIn("記録は残っています", s)
        for name, s in (("正本", PAGE), ("正本（サイト全体）", SITE), ("家賃編の続きの文", YACHIN_TAIL), ("暴力から離れたあとの続きの文", HANARETE_TAIL),
                        ("運営者のページの確かめた範囲", UNEI_RANGE)):
            with self.subTest(name=name):
                m = PROMISE.search(s)
                self.assertIsNone(m, f"{name}に、言い切りがある：{m.group(0) if m else ''}。"
                                     "言い切りでない文（確かめた事実の言い方など）が当たったときは、このテストの PROMISE を直す")

    def test_common_note_is_as_decided(self):
        """全部のページに共通の説明は、決めた文のまま（言い切りや、履歴の消し方を足さない）。"""
        self.assertEqual(quick_exit.NOTE, COMMON_NOTE,
                         "共通の説明は、全部のページの「すぐ閉じる」の説明になる。変えるときは、docs/review-20261207-quick-exit.md の 5 の決まりと照らし、"
                         "このテストの COMMON_NOTE も直す。履歴の消し方を足すなら、history_after_exit の文とそろえる")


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

    def assertFound(self, pattern, text, msg):
        """正規表現が見つからないとき、相手の文字を全部は出さず、知らせだけを出す。"""
        if not re.search(pattern, text):
            self.fail(msg)

    def test_yachin_both_places(self):
        """家賃編は、「すぐ閉じる」の説明を2か所に持つ（開く行の中と、暴力を選んだときの案内）。片方だけ直さない。"""
        y = self.src["yachin/index.html"]
        row = element(y, 'id="exitHelpRow"', "details")
        # 「すぐ閉じる」の説明として結ばれた段落（#exitHelp）は、決めた文のまま。言い切りや、履歴の消し方を足さない
        self.assertEqual(element(y, 'id="exitHelp"', "p"), '<p class="small exit-help" id="exitHelp">' + YACHIN_HELP + "</p>",
                         "家賃編の #exitHelp の文が、決めた文と違う。直したなら、このテストの YACHIN_HELP と、暴力を選んだときの案内（YACHIN_DV_FIRST）もそろえる")
        # 開く行の中の次の段落は、正本の文と、続きの2文。ほかの文を足したり、段落の形を変えたりしたら、ここも直す
        self.assertEqual(element(y, 'id="exitRireki"', "p"), '<p class="small" id="exitRireki">' + PAGE + YACHIN_TAIL + "</p>", "開く行の中の段落" + FIX)
        self.assertLess(row.index('id="exitHelp"'), row.index('id="exitRireki"'))
        # 開く行の見出しの横の答え（閉じたままでも見える）は、移ることと、閲覧履歴が残ること
        self.assertIn('<span class="q-ans">天気予報のページに移ります。閲覧履歴は残ります</span></summary>', row,
                      "家賃編の開く行の、見出しの横の答えが、決めた文と違う（一覧に出ない、消える、と書かない）")
        # 開く行の中を、コメントや hidden で隠さない。新しい段落に、表示を消す決まりを付けない
        self.assertNotIn("<!--", row, "家賃編の開く行（#exitHelpRow）の中に、コメントがある。説明が画面から消えていないか")
        self.assertNotRegex(row, r"<[^>]*\shidden\b", "家賃編の開く行（#exitHelpRow）の中に、hidden がある")
        for rule in re.findall(r"#exitRireki\b[^{]*\{([^}]*)\}", y):
            self.assertNotRegex(rule, r"display|visibility|opacity|font-size\s*:\s*0|height\s*:\s*0", "#exitRireki に、表示を消す決まりがある")
        # 暴力を選んだときの案内は、2つの段落。1つ目は、押すと何が起きるかと、保存を押さないこと。2つ目が、履歴の説明
        head = "parts.push('<span class=\"small\">相手にこのページを見られそうなときは"
        if head not in y:
            self.fail("暴力を選んだときの案内の、1つ目の段落の頭が見つからない。頭の言い回しを直したなら、このテストの YACHIN_DV_FIRST と、この行の目印（head）を直す")
        dv = y[y.index(head):]
        first, rest = dv.split("</span>');", 1)
        self.assertEqual(first, "parts.push('<span class=\"small\">" + YACHIN_DV_FIRST,
                         "暴力を選んだときの案内の、1つ目の段落が、決めた文と違う。直したなら、このテストの YACHIN_DV_FIRST と、#exitHelp（YACHIN_HELP）もそろえる")
        second = [ln for ln in rest.split("</span>');", 1)[0].split("\n") if ln.strip() and not ln.strip().startswith("//")]
        self.assertEqual([ln.strip() for ln in second],
                         ["parts.push('<span class=\"small\">このページを開いたことは、ブラウザの閲覧履歴に残ります。" + PAGE],
                         "暴力を選んだときの案内の、履歴の段落（コメントにしたり、条件の中に入れたりしない）" + FIX)
        self.assertEqual(y.count(PAGE), 2, "家賃編に、正本の文が2か所" + FIX)

    def test_hanarete_and_wakamono(self):
        h = element(self.src["hanarete/index.html"], '<div class="notice" id="konseki">', "div")
        self.assertIn("<li>" + PAGE + HANARETE_TAIL + "</li>", h, FIX)
        # 履歴の箇条（残さない機能を使う、まで）のすぐ下に置く。上の箇条では、このページを消す、とは案内しない（消す行は、下の箇条が言う）
        self.assertFound(r"履歴を残さない機能（プライベートブラウズなど）を使ってください。</li>\s*<li>" + re.escape(PAGE), h,
                         "暴力から離れたあと：履歴の箇条のすぐ下に、説明の箇条がない（作る元は scripts/make_hanarete.py の KONSEKI）。"
                         "上の箇条の終わりの文（…を使ってください。）も見ている。そこを直したなら、この行の形も直す" + FIX)
        w = element(self.src["wakamono/index.html"], 'id="kinkyu"', "div")
        self.assertFound(r"使ったあとで履歴を消してください（当サイトの判断です）。</p>\s*<p>" + re.escape(PAGE) + "</p>", w,
                         "若い人：履歴の段落のすぐ下に、説明の段落がない（作る元は scripts/make_wakamono.py の SAFETY）" + FIX)

    def test_handwritten_quick_exit_notes_are_as_decided(self):
        """共通の説明（quick_exit.NOTE）を使わず、同じ役目の文を手で書いている4ページ。「すぐ閉じる」の説明として読まれる文は、決めた文のまま。"""
        h = element(self.src["hanarete/index.html"], '<div class="notice" id="konseki">', "div")
        first = re.search(r"<ul>\s*<li>(.*?)</li>", h, flags=re.S)
        if not first:
            self.fail("暴力から離れたあと：#konseki の箇条書きが見つからない（作る元は scripts/make_hanarete.py の KONSEKI）")
        self.assertEqual(first.group(1), HANARETE_NOTE, "暴力から離れたあと：#konseki の1つ目の箇条（作る元は scripts/make_hanarete.py の KONSEKI）。" + NOTE_MSG)
        self.assertEqual(element(self.src["wakamono/index.html"], '<p id="konseki">', "p"), '<p id="konseki">' + WAKAMONO_NOTE + "</p>",
                         "若い人：#konseki の段落（作る元は scripts/make_wakamono.py）。" + NOTE_MSG)
        for p in ("hajimete.html", "unei.html"):
            with self.subTest(page=p):
                self.assertEqual(element(self.src[p], '<li id="konseki">', "li"), '<li id="konseki">' + SITE_NOTE + "</li>", f"{p} の #konseki の箇条。" + NOTE_MSG)

    def test_site_wide_pages(self):
        for p in ("hajimete.html", "unei.html"):
            with self.subTest(page=p):
                s = self.src[p]
                self.assertEqual(s.count(SITE), 1, FIX)
                self.assertNotIn(PAGE, s)  # このページ、ではなく、押したページ
        # はじめての方へ：「すぐ閉じる」の箇条（#konseki）のすぐ下に、正本の文だけの箇条
        self.assertFound(r'<li id="konseki">[^\n]*</li>\n<li>' + re.escape(SITE) + r"</li>\n", self.src["hajimete.html"],
                         "はじめての方へ：「すぐ閉じる」の箇条（#konseki）のすぐ下に、正本の文だけの箇条がない" + FIX)
        # 運営者のページ：同じ場所に、正本の文の箇条と、確かめた範囲の箇条
        u = self.src["unei.html"]
        self.assertEqual(element(u, 'id="rireki"', "li"), '<li id="rireki">' + SITE + "</li>", "運営者のページの、説明の箇条" + FIX)
        self.assertEqual(element(u, 'id="rirekiHani"', "li"), '<li id="rirekiHani">' + UNEI_RANGE + "</li>",
                         "運営者のページの、確かめた範囲の箇条。書くのは、確かめたことだけ。直したなら、このテストの UNEI_RANGE も直す" + MANUAL)
        self.assertFound(r'<li id="konseki">[^\n]*</li>\n<li id="rireki">[^\n]*</li>\n<li id="rirekiHani">[^\n]*</li>\n<li id="shirushi">', u,
                         "運営者のページ：#konseki、#rireki、#rirekiHani、#shirushi の順に並んでいない")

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
        """このページ（だけ）を履歴から消す、という案内は、スクリプトが動かないときの文（<noscript>）にだけ置く。
        スクリプトが動くとき、このページの行だけを消しても、記録が残ることがある。"""
        for path, t in self.built.items():
            with self.subTest(page=path):
                outside = re.sub(r"<noscript>.*?</noscript>", "", t, flags=re.S)
                m = re.search(r"履歴から[^。]{0,12}このページ(だけ)?を?消|このページ(だけ)?を?[^。]{0,8}履歴から", outside)
                if m:
                    self.fail(f"{path} の、<noscript> の外に、このページを履歴から消す、という案内がある：{m.group(0)}。"
                              "消す行は、このサイトの行と、天気予報のページの行の両方" + FIX)
        y = self.src["yachin/index.html"]
        nos = y[y.index("<noscript>"):y.index("</noscript>")]
        self.assertIn("履歴からこのページだけを消すこともできます", nos)

    def test_pages_that_tell_to_delete_history_carry_the_explanation(self):
        """履歴を消すよう案内するページには、この説明を置く（発信履歴は別）。新しいページに案内を足したときに、気づけるように。"""
        advised = []
        for path, t in sorted(self.built.items()):
            plain = text_of(re.sub(r"<noscript>.*?</noscript>", "", t, flags=re.S))
            m = ADVISES.search(plain)
            if not m:
                continue
            advised.append(path)
            with self.subTest(page=path):
                self.assertTrue(PAGE in plain or SITE in plain,
                                f"{path} は、履歴を消すよう案内している（{m.group(0)}）のに、「すぐ閉じる」のあとの履歴の説明がない。"
                                "案内でない文が当たったときは、このテストの ADVISES を直す" + FIX)
        self.assertEqual(advised, ["hajimete.html", "hanarete/index.html", "unei.html", "wakamono/index.html", "yachin/index.html"],
                         "履歴を消すよう案内するページが変わった。docs/review-20261207-quick-exit.md の 6 の、置いた所も直す"
                         "（案内でない文が当たったときは、このテストの ADVISES を直す）")

    def test_advises_pattern(self):
        """上の見張りの形が、言い方を変えた案内も拾い、案内でない文は拾わないこと。"""
        for s in ("あとで履歴を消してください", "履歴からこのページの行を、消してください", "あとでブラウザの閲覧履歴を削除してください",
                  "履歴は、あとで消してください", "あとで、開いた記録を消してください", "ブラウザの記録を消去してください", "このサイトを見た記録を消してください",
                  "あとで閲覧の記録を削除してください", "履歴が残るので、あとで消しておいてください",
                  "このページを開いたことは、履歴に残ります。心配なときは、あとで消しておいてください"):
            with self.subTest(s=s):
                self.assertRegex(s, ADVISES)
        for s in ("かけたあとで発信履歴を消すか、ほかの電話を使う", "このページを開いた記録（閲覧履歴）と、このサイトで保存した内容は消えません",
                  "履歴を残さない機能（プライベートブラウズなど）を使ってください", "履歴書を書く", "このページを開いたことは、ブラウザの閲覧履歴に残ります"):
            with self.subTest(s=s):
                self.assertNotRegex(s, ADVISES)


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
