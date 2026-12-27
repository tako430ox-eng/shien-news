"""検索とAIからの見つけやすさ（2026-12-26、別のアプリ向けの指示文が今のサイトに使えるかをコタローさんが尋ねた件。docs/search-ai-20261226.md）。

- どのページも、プログラムを動かさない仕組みが本文の範囲と題名を読める：main が1つ、h1 が1つ、title・description・canonical がある。
- 家賃編の本文も main の中にある（12/26 まで、このページだけ main がなかった）。
- お酒・ギャンブルのページは中身をプログラムで出すので、動かないとき用の案内に、何があるかと相談先を書いておく。
- 回数を数えているあいだ、どのページも「解析は使っていません」と言わない（お酒・ギャンブルのページに 12/9 から残っていた）。
- ホスト直下の robots.txt は、検索用のクローラーと、人が頼んだときに読みに来る仕組みを断らない。サイトマップの場所を書く。
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402

# 検索の結果や、人が頼んだときの答えに使われるもの（各社の資料の名前。docs/search-ai-20261226.md）。断ると見つからなくなる。
SEARCH_AGENTS = ("Googlebot", "Bingbot", "OAI-SearchBot", "ChatGPT-User", "Claude-SearchBot", "Claude-User",
                 "PerplexityBot", "Perplexity-User")


def built(code):
    site = build.Site(ROOT / "data")
    site.cfg = dict(site.cfg, analytics={"goatcounter_code": code})
    out = Path(tempfile.mkdtemp()) / "site"
    site.build(out)
    return out


def robots_groups(text):
    """robots.txt を「クローラーの名前の組 → 決まりの行」に分ける。"""
    groups, agents, rules, in_rules = [], [], [], False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, value = (s.strip() for s in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if in_rules:
                groups.append((agents, rules))
                agents, rules, in_rules = [], [], False
            agents.append(value.lower())
        elif key in ("allow", "disallow"):
            in_rules = True
            rules.append((key, value))
    if agents:
        groups.append((agents, rules))
    return groups


def blocked(text, agent):
    """その名前のクローラーが、サイトの全部を断られているか。名前の組があればそれを、なければ * の組を使う。"""
    groups = robots_groups(text)
    own = [r for a, r in groups if agent.lower() in a]
    rules = own[0] if own else next((r for a, r in groups if "*" in a), [])
    return ("disallow", "/") in rules and not any(k == "allow" for k, _ in rules)


class TestSearchAi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.off, cls.on = built(""), built("rei-code")
        cls.pages = sorted(p.relative_to(cls.on).as_posix() for p in cls.on.rglob("*.html"))

    def read(self, root, rel):
        return (root / rel).read_text(encoding="utf-8")

    def test_every_page_has_one_main_one_h1_and_head_basics(self):
        self.assertGreater(len(self.pages), 30)
        for rel in self.pages:
            text = self.read(self.on, rel)
            self.assertEqual(len(re.findall(r"<main[\s>]", text)), 1, rel)
            self.assertEqual(text.count("</main>"), 1, rel)
            self.assertEqual(len(re.findall(r"<h1[\s>]", text)), 1, rel)
            self.assertRegex(text, r"<title>[^<]+</title>", rel)
            self.assertRegex(text, r'<meta name="description" content="[^"]{20,}">', rel)
            self.assertRegex(text, r'<link rel="canonical" href="https://[^"]+">', rel)
            self.assertNotIn("noindex", text, rel)

    def test_yachin_body_is_inside_main(self):
        text = (ROOT / "pages/yachin/index.html").read_text(encoding="utf-8")
        start, end = text.index('<main id="main">'), text.index("</main>")
        self.assertLess(text.index("</header>"), start)
        self.assertLess(end, text.index("<footer>"))
        for sec in ("safety", "situation", "first", "plan", "candidates", "after", "memo"):
            at = text.index(f'<section id="{sec}"')
            self.assertTrue(start < at < end, sec)
        # 囲みを足しても間隔が変わらないための決まり（印刷のときの間隔が、あとに書いた決まりで上書きされない順に置く）
        self.assertLess(text.index(".page > main { display: grid; gap: var(--page-gap); }"), text.index("@media print"))
        self.assertIn(".page, .page > main { gap: 18px; }", text)
        self.assertIn(".hero + main > #safety {", text)
        self.assertNotIn(".hero + #safety", text)

    def test_sake_gamble_says_what_it_is_without_script(self):
        text = (ROOT / "pages/sake-gamble/index.html").read_text(encoding="utf-8")
        nos = text[text.index("<noscript>"):text.index("</noscript>")]
        for must in ("このページにあるもの", "体調や身の安全が心配なときの案内", "地域の依存症の相談窓口・医療機関の探し方",
                     "診断されていなくても、本人が一緒でなくても", "相談で伝えることを選んで作るメモ",
                     "https://www.ncasa-japan.jp/api/map/index", "https://www.mhlw.go.jp/mamorouyokokoro/soudan/tel/index.html",
                     "../seikatsuhi/#shakkin", "../seikatsuhi/#shokuhi", "119"):
            self.assertIn(must, nos, must)
        # 厚労省に相談した前提（診断・治療・予防を目的としない）から外れる言葉を、ここにも書かない（docs/sake-gamble.md）
        for banned in ("回復", "治療でき", "治し", "再発", "効果", "改善"):
            self.assertNotIn(banned, nos, banned)
        seikatsuhi = (ROOT / "pages/seikatsuhi/index.html").read_text(encoding="utf-8")
        for sec in ("shakkin", "shokuhi"):
            self.assertIn(f'id="{sec}"', seikatsuhi, sec)

    def test_no_page_denies_counting_while_counting(self):
        deny = re.compile(r"解析[^。<]{0,20}(使って|入れて)いません")
        for rel in self.pages:
            on = self.read(self.on, rel)
            self.assertIn("count.js", on, rel)
            self.assertIsNone(deny.search(on), rel)
            self.assertNotIn("<!--count:", on, rel)
        on, off = self.read(self.on, "sake-gamble/index.html"), self.read(self.off, "sake-gamble/index.html")
        self.assertIn('数えています（<a href="../unei.html#kazu">数え方</a>）', on)
        self.assertIn("入力した内容は運営者に送られません。アクセス解析や広告も使っていません。", off)
        # 公開前のブラウザのテスト（tests/multitab.browser.cjs）が、このページで禁じている語。12/26 の最初の版はここで公開が止まった
        for banned in ("サイトのデータ", "Cookie", "閲覧データ"):
            self.assertNotIn(banned, on, banned)
            self.assertNotIn(banned, off, banned)
        self.assertIn('id="kazu"', self.read(self.on, "unei.html"))

    def test_host_robots_keeps_search_and_user_fetch_open(self):
        text = (ROOT / "host-root/robots.txt").read_text(encoding="utf-8")
        self.assertIn("Sitemap: https://tako430ox-eng.github.io/shien-news/sitemap.xml", text)
        for agent in SEARCH_AGENTS:
            self.assertFalse(blocked(text, agent), agent)

    def test_robots_reader_itself(self):
        sample = "User-agent: GPTBot\nUser-agent: ClaudeBot\nDisallow: /\n\nUser-agent: *\nAllow: /\n"
        self.assertTrue(blocked(sample, "GPTBot"))
        self.assertTrue(blocked(sample, "ClaudeBot"))
        self.assertFalse(blocked(sample, "OAI-SearchBot"))
        self.assertTrue(blocked("User-agent: *\nDisallow: /\n", "Googlebot"))


if __name__ == "__main__":
    unittest.main()
