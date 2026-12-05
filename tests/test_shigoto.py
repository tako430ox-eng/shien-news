"""仕事を探す・学び直すのページ（pages/shigoto/、2026-12-05）。生成元と一致し、誤案内しやすい所の決まりを守っている。

決まりの理由は docs/shigoto.md。
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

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
        self.assertIn("受講を始める日の2週間前まで", k)
        self.assertIn("<b>1年以内</b>", k)
        self.assertNotRegex(k, r'<details[^>]*>(?:(?!</details>).)*2週間前', "期限を畳んだ中に置かない")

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
        self.assertIn('<h2 id="denwa">', t)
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

    def test_memo_is_local_only(self):
        """相談メモは画面の中だけ。送らない・保存しない。スクリプトがないときは書き出す項目の一覧が見える。"""
        t = self.text
        script = t[t.index("<script>"):]
        for w in ("localStorage", "sessionStorage", "indexedDB", "fetch(", "XMLHttpRequest", "sendBeacon", "document.cookie", "location.search"):
            self.assertNotIn(w, script, w)
        memo = self.section("memo")
        self.assertIn('<div id="memoForm" class="choose" hidden>', memo)
        self.assertIn('<ul id="memoPlain">', memo)
        self.assertNotRegex(memo, r'id="memoPlain"[^>]*hidden')
        self.assertIn("どこにも送らず、保存もしません", memo)
        # 最初から選んだ状態にしない（C1）
        self.assertNotIn("checked", memo)
        # 必須の欄を作らない
        self.assertNotIn("required", memo)

    def test_after_consultation_and_training_checks(self):
        """2026-12-05 GPT の着手仕様との照合で足した：相談のあとの場面、日付の種類、訓練前の両立の確認。"""
        t = self.text
        ato = t[t.index('<h2 id="ato">'):t.index("<h2>家族や友人と一緒に使うとき</h2>")]
        for h in ("訓練や講座を勧められた", "返事を待っている", "書類がそろわない", "別の窓口を案内された", "不採用だった・合わなかった", "決定に納得できない", "希望や生活の条件が変わった"):
            self.assertIn(h, ato)
        self.assertIn("自分で決めた確認の日", ato)
        self.assertIn("案内されたことは、受け付けてもらえると決まったことではありません", ato)
        self.assertIn("出席の条件と、育児・介護・体のことと両立できるか", self.section("kunren"))
        self.assertIn("職業紹介はしていません", t)
        self.assertIn("ほかのページにも引き継がれません", t)

    def test_hidden_sections_only_by_script(self):
        self.assertNotRegex(self.text, r'<section class="situation[^"]*"[^>]*hidden')

    def test_linked_from_menu_top_and_shitsugyo(self):
        import build
        self.assertIn(("shigoto/", "仕事を探す・学び直す"), build.SITE_MENU[0][1])
        tools = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["tools"]
        self.assertEqual(tools[-1]["url"].rsplit("/", 2)[-2], "shigoto")
        self.assertLessEqual(len(tools[-1]["route_desc"]), 14)
        self.assertIn(tools[-1]["route_icon"], build.Site.ROUTE_ICONS)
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
