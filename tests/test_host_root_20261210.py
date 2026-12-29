"""ホストのトップ（host-root/index.html、https://tako430ox-eng.github.io/ ）の入口が、本サイトのトップとそろっているか。

2026-12-10 に作り直した（docs/host-root.md）。入口は本サイトのトップと同じ3つのまとまり・同じ順・同じ名前で並べる。
新しいページを足したのに host-root を直し忘れると、ここで知らせる。
"""
import base64
import hashlib
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402

HTML = (ROOT / "host-root" / "index.html").read_text(encoding="utf-8")
BODY = HTML[HTML.index("<body"):]


class TestHostRoot(unittest.TestCase):
    def setUp(self):
        cfg = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))
        slug = lambda t: t["url"].rstrip("/").rsplit("/", 1)[-1]
        self.title = {slug(t): t.get("route_title") or t["guide_title"] for t in cfg["tools"]}
        self.sister_urls = {st["url"] for st in cfg.get("sister_sites", [])}

    def test_groups_order_and_names_match_top(self):
        sec = BODY[BODY.index('<section class="routes-sec"'):]
        sec = sec[:sec.index("</section>")]
        headings = re.findall(r'<h3 class="group-h"[^>]*>(.*?)</h3>', sec)
        lists = re.findall(r'<ul class="rows">(.*?)</ul>', sec, re.S)
        groups = build.Site.ROUTE_GROUPS
        self.assertEqual(len(headings), len(groups))
        self.assertEqual(len(lists), len(groups))
        self.assertEqual(headings[0], "困っているとき")
        placed = {s for _, _, slugs in groups for s in slugs}
        for (heading, key, slugs), got_h, ul in zip(groups, headings, lists):
            if heading:
                self.assertEqual(got_h, heading)
            want = [s for s in slugs if s in self.title]
            if key == "also":  # 表にない新しい入口は、トップと同じく2つ目の末尾
                want += [s for s in self.title if s not in placed]
            got = re.findall(r'<a class="row" href="/shien-news/([^"/]+)/">.*?<span class="row-title">(.*?)</span>', ul, re.S)
            self.assertEqual([s for s, _ in got], want, got_h)
            for s, name in got:
                self.assertEqual(name, self.title[s], s)

    def test_first_group_open_others_fold(self):
        # 1つ目は開いたまま。2つ目・3つ目は押すと開く行で、見出し（h3）は行の外に出す（見出しの一覧に3つとも出る）
        self.assertEqual(len(re.findall(r'<details class="fold" id="[a-z]+-list">', BODY)), 2)
        for gid in ("jijou", "korekara"):
            self.assertIn(f'<h3 class="group-h" id="{gid}" data-opens="{gid}-list">', BODY)
            self.assertIn(f'<a href="#{gid}">', BODY)  # 上の1文からの近道
            self.assertIn(f'<details class="fold" id="{gid}-list">', BODY)
        self.assertNotRegex(BODY, r"<summary>\s*<h[1-6]")

    def test_urgent_before_routes_and_supporter_link_on_top(self):
        urgent = BODY.index('href="/shien-news/seikatsuhi/#kinkyu"')
        lead = BODY.index('<p class="lead">')
        self.assertLess(lead, urgent)
        self.assertLess(urgent, BODY.index('<section class="routes-sec"'))
        self.assertIn('href="/shien-news/sasaeru/"', BODY[lead:urgent])  # 支える人は畳んだ中だけにしない

    def test_quick_exit(self):
        self.assertIn('<div class="exit-dock"><a class="exit-btn" href="https://tenki.jp/" rel="noreferrer" aria-describedby="konseki">すぐ閉じる</a></div>', BODY)
        self.assertIn('id="konseki"', BODY)
        self.assertIn("閲覧履歴）は消えません", BODY)

    def test_csp_allows_only_the_inline_script(self):
        csp = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)"', HTML).group(1)
        scripts = re.findall(r"<script>(.*?)</script>", HTML, re.S)
        self.assertEqual(len(scripts), 1)
        digest = base64.b64encode(hashlib.sha256(scripts[0].encode("utf-8")).digest()).decode()
        self.assertIn(f"script-src 'sha256-{digest}';", csp)
        self.assertIn("connect-src 'none'", csp)
        self.assertNotIn("unsafe-inline'; script", csp)

    def test_no_outside_resources_and_no_counting(self):
        # 外の画像・書体・スクリプトを読み込まない。行き先は本サイトと、すぐ閉じるの天気予報と、
        # 運営者が作っている別のサイト（config/site.json の sister_sites。2026-12-29 から行が直接移る。tests/test_michisaki_20261228.py）だけ
        self.assertEqual(set(re.findall(r'(?:href|src)="(https?://[^"]+)"', BODY)), {"https://tenki.jp/"} | self.sister_urls)
        self.assertEqual(re.findall(r'\bsrc="https?://[^"]+"', BODY), [])
        self.assertNotIn("goatcounter", HTML.lower())
        self.assertNotIn("sendBeacon", HTML)
        # このページでは数えていないこと、本サイトの数え方の説明へのリンク
        self.assertIn("この入口のページでは、開かれた回数を数えていません。", BODY)
        self.assertIn('href="/shien-news/unei.html#kazu"', BODY)
        self.assertNotIn("だけを、Cookie", BODY)

    def test_unei_describes_this_page_as_it_is(self):
        """運営者のページの「正しいページの見分け方」は、この入口のページに何が載っているかを書いている。
        2026-12-10 に入口のページを作り直したあとも、サイト名とリンクだけ、という古い説明が残っていた（2026-12-28 に直した）。
        入口のページの作りを大きく変えたら、運営者のページの説明も直す。"""
        unei = (ROOT / "pages" / "unei.html").read_text(encoding="utf-8")
        sec = unei[unei.index("<h2>正しいページの見分け方</h2>"):]
        sec = sec[:sec.index("<h2>", 10)]
        self.assertIn("このサイトの紹介と、このサイトのページへの入口を載せています", sec)
        self.assertNotIn("リンクだけ", sec)
        self.assertIn("このサイトでできること", BODY)  # 紹介
        self.assertGreaterEqual(len(re.findall(r'href="/shien-news/[^"]*"', BODY)), 15)  # 入口

    def test_history_note_next_to_saving(self):
        self.assertIn("ページを開いた記録（閲覧履歴）は、保存しなくても残ります。", BODY)

    def test_link_to_what_stays_on_the_device_has_a_target(self):
        # 端末に残るものの説明は、運営者のページの「入力した内容について」へつなぐ（2026-12-28）。行き先があることも見る
        self.assertIn('href="/shien-news/unei.html#nyuryoku">入力した内容について</a>', BODY)
        unei = (ROOT / "pages" / "unei.html").read_text(encoding="utf-8")
        self.assertIn('<h2 id="nyuryoku">入力した内容について</h2>', unei)

    def test_search_signals_kept(self):
        self.assertIn('<meta name="google-site-verification" content="EjISdqvj7YWJeLN8qAVdxuy7Nn1ccS1G4GB2V6EGLdQ">', HTML)
        self.assertIn('<link rel="canonical" href="https://tako430ox-eng.github.io/">', HTML)
        self.assertEqual(re.findall(r"<h1[^>]*>(.*?)</h1>", BODY), ["くらしの助け舟"])


if __name__ == "__main__":
    unittest.main()
