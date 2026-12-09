"""仕事を探す・学び直すのページ（pages/shigoto/、2026-12-05）。生成元と一致し、誤案内しやすい所の決まりを守っている。

決まりの理由は docs/shigoto.md。
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

from html_helpers import element, without_more_bodies

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import make_shigoto  # noqa: E402


class TestShigoto(unittest.TestCase):
    def setUp(self):
        self.m = make_shigoto
        self.text = make_shigoto.render()["index.html"]

    def section(self, sid):
        t = self.text
        start = t.index(f'id="{sid}"')
        end = t.index("</section>", start)
        return t[start:end]

    def test_files_match_generator(self):
        f = ROOT / "pages" / "shigoto" / "index.html"
        self.assertEqual(f.read_text(encoding="utf-8"), self.text, "pages/shigoto/ が古い：python scripts/make_shigoto.py を実行")

    def test_search_fields_sources_and_words(self):
        base = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["base_url"]
        t = self.text
        self.assertIn(f'<link rel="canonical" href="{base}shigoto/">', t)
        self.assertRegex(t, r'<meta name="description" content="[^"]{40,}">')
        self.assertIn("出典と確認日", t)
        self.assertIn("<!--survey:shigoto-->", t)
        self.assertIn("<!--site-menu-->", t)
        self.assertIn("専門家の監修を受けたものではなく", t)
        self.assertNotRegex(t, r'<(script|img|iframe)[^>]+src=')
        self.assertLess(t.index('id="kinkyu"'), t.index('<main id="main"'))
        self.assertNotIn("{up}", t)
        for _, url, checked in self.m.SRC.values():
            self.assertTrue(url.startswith("https://"))
            self.assertRegex(checked, r"^\d{4}-\d{2}-\d{2}$")

    def test_no_promises(self):
        """就職・収入・受講・給付を約束しない。言い切りの語を使わない。"""
        t = self.text
        for w in ("必ず就職", "就職できます", "受給できます", "もらえます", "収入が増え", "年収", "稼げ", "おすすめの資格", "向いている仕事は",
                  "申請代行", "noindex"):
            self.assertNotIn(w, t.replace("「必ず就職できる」", ""), w)
        self.assertIn("就職・収入・受講・給付を約束するものではありません", t)
        self.assertIn("受講できるかと、給付金を受けられるかは、別々に決まります", t)
        self.assertIn("勧められたことは、受講や給付金が決まったことではありません", t)

    def test_free_is_qualified_and_10man_has_conditions(self):
        t = self.text
        # 「無料」の職業訓練には、何が無料か（受講料）とテキスト代の自己負担を必ず添える
        k = self.section("kunren")
        self.assertIn("受講料は原則無料です。<b>テキスト代は自己負担</b>です", k)
        for m in re.finditer("月10万円", t):
            near = t[m.start():m.start() + 200]
            self.assertTrue("条件" in t[max(0, m.start() - 40):m.start()] or "収入" in near, "月10万円の近くに条件がない")
        # 教育訓練給付の期限（2週間前・1年以内）は畳まずに出す
        self.assertIn("受講を始める日の原則2週間前まで", k)
        self.assertIn("<b>原則1年以内</b>", k)
        # 原則の期限のすぐ隣に、延ばせる場合と相談先を置く（2026-12-05 公開版レビュー R1）
        i = k.index("<b>原則1年以内</b>")
        near = k[i:i + 400]
        self.assertIn("延ばせます", near)
        self.assertIn("自分で対象外と決めず", near)
        j = k.index("修了した日の翌日から<b>1か月以内</b>")
        near = k[j:j + 250]
        self.assertIn("過ぎてしまったときも、すぐハローワークに相談", near)
        self.assertIn("6か月ごと", k)
        # 「どの期限も2年まで」とまとめない：2年の時効は一般教育訓練の支給申請に限って書く
        self.assertEqual(k.count("2年の時効"), 1)
        self.assertIn("一般教育訓練の給付金は、申請期限を過ぎても", k)
        self.assertNotRegex(k, r'<details[^>]*>(?:(?!</details>).)*2週間前', "期限を畳んだ中に置かない")
        self.assertIn("受講を始める日の原則2週間前まで", without_more_bodies(k), "期限を畳んだ中に置かない")

    def test_rest_and_no_conditions(self):
        """段階6の注意：仕事や学び直しを支援の条件にしない。休むことも選べる。"""
        t = self.text
        self.assertIn("まだ決まっていない・今は休みたい", t)
        self.assertIn("仕事や学び直しを、ほかの案内を使う条件にしていません", t)
        self.assertIn("選び直すこと、途中で休むことは、失敗ではありません", t)

    def test_five_choices_link_to_sections(self):
        t = self.text
        tool = t[t.index('id="tool"'):t.index("</section>", t.index('id="tool"'))]
        picks = re.findall(r'<a href="#(\w+)" data-pick="(\w+)">', tool)
        self.assertEqual([p for p, _ in picks], ["keiken", "heikou", "kunren", "hatarakikata", "mada"])
        for href, key in picks:
            self.assertEqual(href, key)
            self.assertIn(f'<section class="situation stack" id="{key}"', t)
        self.assertIn('href="#denwa">電話や外出が難しいとき', tool)
        self.assertIn('href="#memo">', tool)
        denwa = element(t, "denwa")
        self.assertIn("data-disclosure", denwa.attrs)
        self.assertEqual(denwa.children[0].tag, "h2")
        self.assertIn('<h2 id="ato">', t)

    def test_each_situation_has_today_and_say(self):
        for sid in ("keiken", "heikou", "kunren", "hatarakikata", "mada"):
            sec = self.section(sid)
            self.assertEqual(sec.count('<div class="today">'), 1, sid)
            self.assertIn(f'id="say_{sid}"', sec)
            self.assertLessEqual(sec.count("btn primary"), 1, sid)

    def test_say_text_has_only_the_chosen_situation(self):
        say = lambda sid: re.search(rf'<p id="say_{sid}">(.*?)</p>', self.text).group(1)
        for sid in ("keiken", "heikou", "hatarakikata", "mada"):
            self.assertNotIn("訓練", say(sid), sid)
        for sid in ("keiken", "heikou", "kunren", "hatarakikata", "mada"):
            for w in ("病気", "障害", "子ども", "借金", "生活保護"):
                self.assertNotIn(w, say(sid), sid)

    def test_memo_is_not_sent_and_saved_only_on_request(self):
        """相談メモは送らない。端末に残すのは「この端末に保存」を押したときだけ（2026-12-05 コタローさんが選んだ）。
        スクリプトがないときは書き出す項目の一覧が見える。"""
        t = self.text
        script = t[t.index("<script>"):]
        for w in ("sessionStorage", "indexedDB", "fetch(", "XMLHttpRequest", "sendBeacon", "document.cookie", "location.search", "localStorage.clear", "eval(", "new Function"):
            self.assertNotIn(w, script, w)
        # localStorage はこのページのキーと、削除の世代（中身のない乱数。2026-12-05 再レビュー M1）だけ。メモを書くのは save() の中の1か所だけ
        self.assertEqual(set(re.findall(r'localStorage\.(\w+)\(', script)), {"getItem", "setItem", "removeItem"})
        self.assertEqual(set(re.findall(r'localStorage\.\w+\((\w+)', script)), {"KEY", "EPOCH_KEY"})
        self.assertIn('var EPOCH_KEY = "shigoto-memo-epoch-v1";', script)
        self.assertIn('var KEY = "shigoto-memo-v1";', script)
        self.assertEqual(script.count("localStorage.setItem(KEY"), 1)
        save_fn = script[script.index("function save(force)"):script.index("function openSaved()")]
        self.assertIn("localStorage.setItem(KEY", save_fn)
        # 開いたときに自動で読み込まない（続きを開くを押したときだけ）
        tail = script[script.rindex("syncMemo();"):]
        self.assertNotIn("openSaved()", tail)
        memo = self.section("memo")
        self.assertIn('<div id="memoForm" class="choose" hidden>', memo)
        self.assertIn('<ul id="memoPlain">', memo)
        self.assertNotRegex(memo, r'id="memoPlain"[^>]*hidden')
        self.assertIn("この端末に残すのは、下の「この端末に保存」を押したときだけです", memo)
        self.assertIn("印刷した紙、コピーした先、閲覧履歴は、ここでは消えません", memo)
        self.assertNotIn("保存もしません", t)
        self.assertNotIn("checked", memo)
        self.assertNotIn("required", memo)
        # 状態は7つ、日付の種類は4つ
        self.assertEqual(len(re.findall(r'name="a_status"', memo)), 7)
        self.assertEqual(len(re.findall(r'name="a_kind"', memo)), 4)

    def test_hidden_sections_only_by_script(self):
        self.assertNotRegex(self.text, r'<section class="situation[^"]*"[^>]*hidden')

    def test_linked_from_menu_top_and_shitsugyo(self):
        import build
        self.assertIn("shigoto/", [path for _, items in build.SITE_MENU for path, _ in items])  # 2026-12-06 メニューはトップと同じまとまりに分けた
        tools = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["tools"]
        # 2026-12-06：後ろに入口が足されても（暮らしを立て直す など）、仕事を探すの入口が残っていることを確かめる
        tool = [t for t in tools if t["url"].rsplit("/", 2)[-2] == "shigoto"][0]
        self.assertLessEqual(len(tool["route_desc"]), 14)
        self.assertIn(tool["route_icon"], build.Site.ROUTE_ICONS)
        self.assertIn('<a href="../shigoto/">仕事を探す・学び直す</a>', (ROOT / "pages" / "shitsugyo" / "index.html").read_text(encoding="utf-8"))

    def test_sources_are_watched(self):
        watched = {p["url"] for p in json.loads((ROOT / "config" / "watch.json").read_text(encoding="utf-8"))["pages"]}
        # ハローワークインターネットサービスのトップはお知らせで毎日変わるので監視しない（docs/shigoto.md）
        skip = {"https://www.hellowork.mhlw.go.jp/"}
        for name, url, _ in self.m.SRC.values():
            if url in skip:
                continue
            self.assertIn(url, watched, name)


if __name__ == "__main__":
    unittest.main()


class TestRereview20261205(unittest.TestCase):
    def test_top_jump_names_violence_like_other_pages(self):
        # 再レビュー L2：上部の近道に「暴力」も出す（失業・生活費・支える人へと同じく、下の欄に110番の案内がある）
        text = make_shigoto.render()["index.html"]
        # 2026-12-07：近道の1行は畳んだ行になった。「暴力」は、命の危険の行の2行目に出す
        self.assertRegex(text, r'<span class="fold-h">命の危険があるとき</span><span class="fold-sub">[^<]*暴力から逃げたいとき')
        kinkyu = text[text.index('id="kinkyu"'):]
        self.assertIn('href="tel:110"', kinkyu[:kinkyu.index("</div>")])
