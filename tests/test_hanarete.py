"""暴力から離れたあと、暮らしを立て直すとき（pages/hanarete/、2026-12-06）。根拠表と安全の判断は docs/hanarete.md。"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import make_hanarete  # noqa: E402


class TestHanarete(unittest.TestCase):
    def setUp(self):
        self.m = make_hanarete
        self.text = make_hanarete.render()["index.html"]

    def section(self, sid):
        t = self.text
        start = t.index(f'id="{sid}"')
        return t[start:t.index("</section>", start)]

    def test_files_match_generator(self):
        f = ROOT / "pages" / "hanarete" / "index.html"
        self.assertEqual(f.read_text(encoding="utf-8"), self.text, "pages/hanarete/ が古い：python scripts/make_hanarete.py を実行")

    def test_head_sources(self):
        base = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["base_url"]
        t = self.text
        self.assertIn(f'<link rel="canonical" href="{base}hanarete/">', t)
        self.assertIn("<!--site-menu-->", t)
        self.assertIn("専門家の監修を受けたものではありません", t)
        self.assertNotIn("{up}", t)
        self.assertNotRegex(t, r'<(script|img|iframe)[^>]+src=')
        self.assertLess(t.index('id="kinkyu"'), t.index('<main id="main"'))
        for _, url, checked in self.m.SRC.values():
            self.assertTrue(url.startswith("https://"))
            self.assertRegex(checked, r"^\d{4}-\d{2}-\d{2}$")

    def test_leaves_no_trace(self):
        """閲覧の痕跡を増やさない：保存・入力・コピー・アンケート・外部送信を置かない。"""
        t = self.text
        for w in ("localStorage", "sessionStorage", "indexedDB", "document.cookie", "fetch(", "XMLHttpRequest", "sendBeacon",
                  "<input", "<textarea", "<form", "clipboard", 'class="copy"', "survey:"):
            if w == "clipboard":
                continue  # 共通スクリプトに関数はあるが、コピーのボタン（.copy）がないので使われない
            self.assertNotIn(w, t, w)
        self.assertNotIn('class="copy-row"', t)

    def test_quick_exit(self):
        """すぐ閉じる：リンクとして必ず移る（スクリプトなしでも）、スクリプトは履歴を置き換える。履歴が消えるとは言わない。"""
        t = self.text
        self.assertIn('<a class="exit-btn" id="quickExit" href="https://tenki.jp/" rel="noreferrer"', t)
        self.assertIn('location.replace("https://tenki.jp/")', t)
        k = t[t.index('id="konseki"'):t.index("</div>", t.index('id="konseki"'))]
        self.assertIn("閲覧履歴に残ります", k)
        # 2026-12-07 から、公開する全部のページに「すぐ閉じる」がある（build.py の check_exit が確かめる）。
        # 「トップ・新着の一覧・運営者のページにはない」という古い文を残さない（2026-12-28 に直した）
        self.assertIn("このサイトのほかのページにも、画面の下に「すぐ閉じる」があります", k)
        self.assertNotIn("ページにはありません", k)
        # 家賃とお酒・ギャンブルの2つのページだけは、押すとそのページの保存も消す（消えると言い切らない）。
        # 閲覧履歴は、どのページでも消えない。「記録を消して閉じる」という名前を、履歴が消えると読ませない
        self.assertIn("「家賃が払えない」と「お酒・ギャンブルの困りごと」の2つのページだけは、そのページで保存した内容を消してから移ります", k)
        self.assertIn("ただし、ブラウザの設定などによっては残ることがあります。どのページでも、閲覧履歴は消えません。", k)
        # ボタンの名前が違うのは、お酒・ギャンブルだけ。どちらかの名前が変わったら、上の文も直す
        self.assertIn("お酒・ギャンブルのページでは、ボタンの名前が「記録を消して閉じる」です", k)
        sake = (ROOT / "pages" / "sake-gamble" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="quick-exit" href="https://tenki.jp/" rel="noreferrer">記録を消して閉じる', sake)
        yachin = (ROOT / "pages" / "yachin" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="quickExit" href="https://tenki.jp/" rel="noreferrer" aria-describedby="exitHelp">すぐ閉じる</a>', yachin)
        self.assertNotRegex(t, r"履歴(も|を)?消します|履歴が消え")
        self.assertIn('<meta name="referrer" content="no-referrer">', t)

    def test_choices_and_sections(self):
        t = self.text
        tool = t[t.index('id="tool"'):t.index("</section>", t.index('id="tool"'))]
        picks = re.findall(r'<a href="#(\w+)" data-pick="(\w+)">', tool)
        self.assertEqual([p for p, _ in picks], ["sodan", "jusho", "okane", "houritsu", "kodomo", "kazoku"])
        for href, key in picks:
            self.assertEqual(href, key)
            sec = self.section(key)
            self.assertEqual(sec.count('<div class="today">'), 1, key)
            self.assertIn(f'id="say_{key}"', sec)
        kinkyu = t[t.index('id="kinkyu"'):t.index('<main id="main"')]
        for must in ('href="tel:110"', 'href="tel:119"', 'href="tel:0120279889"', 'href="tel:%238008"'):
            self.assertIn(must, kinkyu)

    def test_facts_as_checked(self):
        j = self.section("jusho")
        for must in ("はじめに", "住民票がある市区町村", "1年", "1か月前"):
            self.assertIn(must, j)
        h = self.section("houritsu")
        for must in ('href="tel:0120079714"', "資力に関わらず", "300万円以下なら無料", "5,500円", "11,000円", "2024年4月", "1年"):
            self.assertIn(must, h)
        self.assertIn("暴力があったことを証明するものではなく", self.section("okane"))
        self.assertIn("区域外就学", self.section("kodomo"))

    def test_mynumber_and_insurance_privacy(self):
        """12/6 公開版レビュー 重大1：住民票だけでなく、マイナンバーと健康保険の情報を見せない扱いを、住所とお金の両方から案内する。
        全員に同じ届出を義務づけない（支援措置で届出不要の例がある）。被害の詳しい中身を話すよう求めない。"""
        j, o = self.section("jusho"), self.section("okane")
        for must in ("最初に", "不開示の措置", "住民票を移したかどうかには関わりません", 'href="tel:0120950178"', "代理人", "#okane"):
            self.assertIn(must, j, must)
        for must in ("情報を見せない設定", "資格確認書", "本人と相談して", "自動では引き継がれない", "届出が要らない例", "送り先"):
            self.assertIn(must, o, must)
        self.assertIn("居場所を知られたくありません", self.text[self.text.index('id="say_okane"'):])
        self.assertNotRegex(self.text, r"必ず(届け出|申し出|申請)")
        self.assertIn("どこまで詳しく話すかは、あなたが決めてかまいません", self.text)
        for key in ("mynumber", "mynaDial", "kenpoFlag", "kenpoFlag2020", "iwata"):
            self.assertIn(key, self.m.SRC)

    def test_internal_links_exist(self):
        for path, frag in set(re.findall(r'href="\.\./([^"#]*)(#[^"]*)?"', self.text)):
            if path == "" or path.startswith("assets/") or path == "news.html":  # news.html は build.py が作る
                continue
            f = ROOT / "pages" / path / "index.html" if path.endswith("/") else ROOT / "pages" / path
            self.assertTrue(f.exists(), path)
            if frag:
                self.assertIn(f'id="{frag[1:]}"', f.read_text(encoding="utf-8"), path + frag)

    def test_watched_and_listed(self):
        import build
        watch = json.loads((ROOT / "config" / "watch.json").read_text(encoding="utf-8"))
        urls = {p["url"] for p in watch["pages"]}
        self.assertIn("pages/hanarete/", watch["used_by"])
        for key in ("dvShien", "hogoMeirei", "houterasu", "shugaku"):
            self.assertIn(self.m.SRC[key][1], urls, key)
        self.assertIn("hanarete/", [path for _, items in build.SITE_MENU for path, _ in items])  # 2026-12-06 メニューはトップと同じまとまりに分けた
        tools = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["tools"]
        tool = [t for t in tools if t["url"].endswith("/hanarete/")][0]
        self.assertLessEqual(len(tool["route_desc"]), 14)
        self.assertIn(tool["route_icon"], build.Site.ROUTE_ICONS)


    def test_kazoku_non_spouse(self):
        """配偶者以外の家族からの暴力（12/6 内部レビュー B2-07）。"""
        k = self.section("kazoku")
        for must in ('href="tel:%239110"', 'href="tel:0570003110"', "相手に連絡や問い合わせをされると危ない", "これらに準ずる行為", 'href="tel:189"'):
            self.assertIn(must, k)
        self.assertNotIn('class="copy"', k)
        kinkyu = self.text[self.text.index('id="kinkyu"'):self.text.index('<main id="main"')]
        self.assertIn('href="#kazoku"', kinkyu)


if __name__ == "__main__":
    unittest.main()
