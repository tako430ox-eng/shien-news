"""2026-12-03 第3版のデザイン試作の移植を確かめる。

見た目と導線を既存の生成元（scripts/build.py・make_shitsugyo.py・make_sasaeru.py）と pages/yachin/index.html に移したこと、
試作の React・埋め込みフォント・試作用 CSP を持ち込んでいないこと、既存の案内（緊急・期限・アンケート・約束）を失っていないことを確かめる。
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
import make_sasaeru  # noqa: E402
import make_seikatsuhi  # noqa: E402
import make_shigoto  # noqa: E402
import make_shitsugyo  # noqa: E402

YACHIN = (ROOT / "pages" / "yachin" / "index.html").read_text(encoding="utf-8")


def js_string(name: str) -> str:
    m = re.search(r'var ' + name + r' = "([^"]*)";', YACHIN)
    assert m, name
    return m.group(1)


class TestNotCarriedOver(unittest.TestCase):
    """試作の React・埋め込みフォント・試作用 CSP・解析を持ち込まない。"""

    def test_no_prototype_runtime(self):
        texts = {"yachin": YACHIN, **{"shitsugyo/" + k: v for k, v in make_shitsugyo.render().items()},
                 **{"sasaeru/" + k: v for k, v in make_sasaeru.render().items()}}
        for name, t in texts.items():
            for bad in ("react", "font-src data:", "unsafe-inline' 'unsafe-eval", "base64,", "Kurashi Body", "googletagmanager", "gtag("):
                self.assertNotIn(bad, t, name)
            self.assertNotIn('class="sign-path"', t, name)
        for css in ("site.css", "menu.css"):
            t = (ROOT / "assets" / css).read_text(encoding="utf-8")
            self.assertNotIn("url(data:font", t)
            self.assertNotIn("@import", t)


class TestHome(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        out = self.tmp / "site"
        build.Site(ROOT / "data").build(out)
        self.index = (out / "index.html").read_text(encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_three_routes_first(self):
        t = self.index
        routes = re.findall(r'<a class="route" href="([^"]+)">', t)
        self.assertEqual([r.rsplit("/", 2)[-2] for r in routes], ["yachin", "shitsugyo", "seikatsuhi", "seikatsuhogo", "byouki", "kosodate", "korei", "gaikoku", "shogai", "hanarete", "wakamono", "sasaeru", "sake-gamble", "shigoto", "tatenaoshi"])
        # 2026-12-06：入口を3つのまとまりに（1つ目は見出しなし、家賃・失業・生活費の順は変えない）
        self.assertEqual(re.findall(r'<h3 class="routes-h"[^>]*>([^<]+)</h3>', t), ["こんな事情・立場のときも", "仕事・これからの暮らし"])
        self.assertLess(t.index("/byouki/"), t.index('class="routes-h"'))
        # 2026-12-06：病気やけがで働けないときを11番目に（年金だけでは暮らせないの後ろ）（末尾に足すだけ。並びの整理は別の作業）
        # 2026-12-06：生活保護を申請したいときを8つ目に（後ろに足す）
        # 2026-12-05：仕事を探す・学び直すを6つ目に（急ぎの入口の順は変えない）
        # 2026-12-05：お酒・ギャンブルの入口を5つ目に。医療機器に当たらない整理のため、効果や治療をうたう語を入口に使わない
        sec = t[t.index('class="routes"'):t.index('id="help"')]
        for ng in ("回復", "治す", "治療", "再発", "克服", "依存症"):
            self.assertNotIn(ng, sec)
        # 2026-12-04：生活費の入口を足して4つ。緊急の1行 → 入口 → 困ったときの相談先 → 新着 の順
        order = [t.index('class="urgent-line"'), t.index('class="routes"'), t.index('id="help"'), t.index('id="news"')]
        self.assertEqual(order, sorted(order))
        # 2026-12-06 コタローさんの決定：番号が最初から出る生活費ページの緊急欄へ（家賃編の #safety はチェックを入れるまで番号が出なかった）
        self.assertIn("seikatsuhi/#kinkyu", t[order[0]:order[1]])
        # アイコンはページの中の線画。外部の画像やフォントを読まない
        self.assertNotRegex(t, r'<img[^>]+src="https?://')
        # 約束と相談先を残す（2026-12-03 の点検で、試作では消えていた）
        for must in ("個人の情報も集めません", "出典を付けています", "まもろうよ こころ", "法テラス", "あなたはひとりじゃない", "このサイトを紹介する方へ",
                     'name="google-site-verification"'):
            self.assertIn(must, t)
        self.assertIn("<h1>困りごとから、<br><em>次の一歩</em>を探す。</h1>", t)


class TestGuides(unittest.TestCase):
    """失業編・支える人へ：パンくず、110番・119番、近道、終わりの戻り先。生成元と生成物の両方。"""

    def pages(self):
        out = {"shitsugyo/" + k: v for k, v in make_shitsugyo.render().items()}
        out.update({"sasaeru/" + k: v for k, v in make_sasaeru.render().items()})
        return out

    def test_generated_files_match_sources(self):
        for rel, text in self.pages().items():
            self.assertEqual((ROOT / "pages" / rel).read_text(encoding="utf-8"), text, rel)

    def test_calls_moved_to_notice(self):
        """2026-12-05 コタローさん：失業・生活費・仕事を探す・支える人へは、110番・119番の欄を冒頭に置かない。
        消すと電話番号のリンクがページからなくなるので、緊急の案内の「命の危険があるとき」の箇条に、同じ条件の文で置く。"""
        pages = {"shitsugyo": make_shitsugyo.render()["index.html"],
                 "seikatsuhi": make_seikatsuhi.render()["index.html"],
                 "shigoto": make_shigoto.render()["index.html"]}
        # 2026-12-05 コタローさんの依頼（このページも同じ形にする）：支える人へ（入口と5つの場面。同じ部品から出る）も同じ形にした
        pages.update({"sasaeru/" + k.removesuffix("index.html"): v for k, v in make_sasaeru.render().items()})
        for name, t in pages.items():
            self.assertEqual((ROOT / "pages" / name.rstrip("/") / "index.html").read_text(encoding="utf-8"), t, name)
            self.assertNotIn('class="calls"', t, name)
            self.assertNotIn("このページのいちばん上", t, name)
            start = t.index('<div class="urgent-folds" id="kinkyu">')
            notice = t[start:t.index("</div>", start)]
            life = notice[notice.index('<span class="fold-h">命の危険があるとき'):]
            for must in ('暴力などの危険が迫り、警察にすぐ来てほしいとき：<a href="tel:110">110番</a>',
                         'けがや急病で、救急車が必要なとき：<a href="tel:119">119番</a>'):
                self.assertIn(must, life, name)
            for tel in ('href="tel:110"', 'href="tel:119"'):
                self.assertEqual(t.count(tel), 1, name)
            # 2026-12-07：その欄は大見出しのすぐ下の畳んだ行（近道のボタンより上）。近道の「…の相談先 ↓」の1行は外した
            self.assertLess(start, t.index('<nav class="jumps-wrap"'), name)
            self.assertNotIn("urgent-jump", t, name)

    def test_jumps_and_end(self):
        for rel, t in self.pages().items():
            nav = t[t.index('<nav class="jumps-wrap"'):t.index("</nav>", t.index('<nav class="jumps-wrap"'))]
            self.assertNotIn("urgent-jump", nav, rel)  # 2026-12-07：緊急の案内は、近道の上の畳んだ行（#kinkyu）になった
            self.assertLess(t.index('<div class="urgent-folds" id="kinkyu">'), t.index('<nav class="jumps-wrap"'), rel)
            self.assertEqual(nav.count('class="btn primary"'), 1, rel)  # 主な操作は1つ
            for href in re.findall(r'href="#([^"]+)"', nav):
                self.assertIn(f'id="{href}"', t, rel)
            self.assertIn('<nav class="crumbs" aria-label="現在の場所">', t, rel)
            self.assertIn('class="guide-end"', t, rel)
            self.assertLess(t.index('class="guide-end"'), t.index("<!--survey:"), rel)  # アンケートの目印は残す

    def test_lead_keeps_deadlines(self):
        t = make_shitsugyo.render()["index.html"]
        lead = t[t.index('<p class="lead">'):t.index("</p>", t.index('<p class="lead">'))]
        self.assertIn("14日・20日", lead)
        self.assertIn('id="todayOut" class="today" aria-live="polite" tabindex="-1"', t)
        self.assertIn('href="#todayOut">今日やることを見る ↓', t)


class TestRent(unittest.TestCase):
    """家賃編：退去の本人向けの入口、電話も外出も難しい人の入口、「すぐ閉じる」の説明、緊急の囲みの赤い線。"""

    def test_side_links_point_to_existing_sections(self):
        side = YACHIN[YACHIN.index('<div class="side-links">'):YACHIN.index("</div>", YACHIN.index('<div class="side-links">'))]
        # 2026-12-07 本人の指示：下へ飛ぶリンク2本は、押すとその場で開く行（details.fold）にした。残る近道は「今日やること」だけ。
        self.assertEqual(re.findall(r'href="(#\w+)"', side), ["#first"])
        self.assertIn('<details class="fold" id="evictFold"><summary><h2 id="evict-h"', YACHIN)
        self.assertIn('<details class="fold" id="noCallFold">', YACHIN)
        self.assertIn('<details class="fold" id="exitHelpRow">', YACHIN)
        self.assertLess(YACHIN.index('id="evictFold"'), YACHIN.index('<section id="situation"'))
        self.assertIn('id="evict"', YACHIN)
        self.assertIn('id="noCallEntry"', YACHIN)
        self.assertLess(YACHIN.index('<div class="side-links">'), YACHIN.index('<section id="first"'))
        self.assertNotIn("sasaeru/taikyo", side)  # 本人の入口は、支える人向けのページに送らない

    def test_evict_fallback_matches_script_constants(self):
        sec = YACHIN[YACHIN.index('<section id="evict"'):YACHIN.index("</section>", YACHIN.index('<section id="evict"'))]
        self.assertIn(js_string("LAW_NOTE"), sec)
        self.assertIn(js_string("EVICT_SCRIPT"), sec)
        self.assertIn('href="tel:0570078374"', sec)
        self.assertIn("その場ではサインしないでください", sec)
        self.assertIn("function renderEvict()", YACHIN)
        self.assertIn("renderEvict();", YACHIN)

    def test_quick_exit_explained_outside_bar(self):
        self.assertIn('id="quickExit" href="https://tenki.jp/" rel="noreferrer" aria-describedby="exitHelp"', YACHIN)
        help_ = YACHIN[YACHIN.index('id="exitHelp"'):YACHIN.index("</p>", YACHIN.index('id="exitHelp"'))]
        for must in ("危ない相手がそばに来たとき", "天気予報", "閲覧履歴に残ります"):  # 2026-12-28 文を分けた（残るので… → 残ります。）
            self.assertIn(must, help_)
        bar = YACHIN[YACHIN.index('<div class="exit-bar">'):YACHIN.index("</div></div>", YACHIN.index('<div class="exit-bar">'))]
        self.assertNotIn("閲覧履歴", bar)  # 長い説明は帯に入れない

    def test_urgent_frame_red(self):
        port = YACHIN[YACHIN.index("第3版のデザイン試作から移した見た目"):YACHIN.index("</style>")]
        self.assertIn(".urgent { display: block; background: var(--c-surface); border: 1px solid var(--c-line-strong); border-left: 6px solid var(--c-warn);", port)
        self.assertNotRegex(port, r"\.urgent[^{]*\{[^}]*border-left-color: var\(--c-primary\)")

    def test_checked_tile_mark_visible(self):
        """選んだ緊急の行の ✓ は、赤い四角の上で面の色（明るい表示は白、暗い表示は濃い色）。
        古い .tiles の指定（文字も --c-warn）が残ると、四角と ✓ が同じ色になって見えない（2026-12-03 の点検）。"""
        port = YACHIN[YACHIN.index("第3版のデザイン試作から移した見た目"):YACHIN.index("</style>")]
        rules = re.findall(r"\.tiles \.opt input:checked \+ span::before \{([^}]*)\}", port)
        normal = [r for r in rules if "Highlight" not in r]
        self.assertEqual(len(normal), 1)
        self.assertIn("background: var(--c-warn)", normal[0])
        self.assertIn("color: var(--c-surface)", normal[0])
        self.assertLess(port.index(normal[0]), port.index("@media (forced-colors: active)"))
        # 移した部分より前の古い指定は、移した部分の指定で上書きされる前提（同じ詳細度で後に書く）
        self.assertIn(".tiles .opt input:checked + span::before { content: \"✓\"; color: var(--c-warn); }", YACHIN[:YACHIN.index("第3版のデザイン試作から移した見た目")])


class TestStickyBar(unittest.TestCase):
    """文字を大きくして上の行が高くなったら固定を外す（本文を読める高さを優先）。"""

    def test_menu_js_and_css(self):
        js = (ROOT / "assets" / "menu.js").read_text(encoding="utf-8")
        css = (ROOT / "assets" / "menu.css").read_text(encoding="utf-8")
        self.assertIn('root.classList.toggle("topbar-free", h > Math.min(112, vh * 0.2) || h + low > vh * 0.25);', js)
        self.assertIn("html.topbar-free .topbar { position: static; }", css)
        self.assertIn("html.topbar-free { scroll-padding-top: 16px; }", css)
        self.assertNotIn("fetch(", js)
        self.assertNotIn("localStorage", js)


if __name__ == "__main__":
    unittest.main()
