"""外国語の労働相談（2026-12-07 確認、公式表の対象時点は2026年10月）。

番号・曜日の期待値は生成元を読まず、公式表から独立に記録する。
監視テストのHTMLは抽出範囲の検証用の合成例で、公式HTMLの保存ではない。
根拠と資料間の違いは docs/gaikoku.md を参照。
"""
import json
import re
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import make_gaikoku  # noqa: E402
import watch  # noqa: E402

FOREIGNER = "https://www.check-roudou.mhlw.go.jp/soudan/foreigner.html"
HOTLINE = "https://www.check-roudou.mhlw.go.jp/lp/hotline/"

# インドネシア語の昼は一時休止中のため、発信可能な番号の期待値に入れない。
DAY = {
    "英語": ("月〜金", "0570-001-701"),
    "中国語": ("月〜金", "0570-001-702"),
    "ポルトガル語": ("月〜金", "0570-001-703"),
    "スペイン語": ("月〜金", "0570-001-704"),
    "タガログ語": ("月〜金", "0570-001-705"),
    "ベトナム語": ("月〜金", "0570-001-706"),
    "ミャンマー語": ("火・水・金", "0570-001-707"),
    "ネパール語": ("月〜金", "0570-001-708"),
    "韓国語": ("火〜金", "0570-001-709"),
    "タイ語": ("火・木", "0570-001-712"),
    "カンボジア語（クメール語）": ("水", "0570-001-716"),
    "モンゴル語": ("金", "0570-001-718"),
}
NIGHT = {
    "日本語": ("毎日", "0120-811-610"),
    "英語": ("毎日", "0120-531-401"),
    "中国語": ("毎日", "0120-531-402"),
    "ポルトガル語": ("月〜土", "0120-531-403"),
    "スペイン語": ("木・金・土", "0120-531-404"),
    "タガログ語": ("火・水・土", "0120-531-405"),
    "ベトナム語": ("火・水・金・土・日", "0120-531-406"),
    "ミャンマー語": ("水・日", "0120-531-407"),
    "ネパール語": ("水・日", "0120-531-408"),
    "韓国語": ("木・日", "0120-613-801"),
    "タイ語": ("木・日", "0120-613-802"),
    "インドネシア語": ("木・日", "0120-613-803"),
    "カンボジア語（クメール語）": ("月・土", "0120-613-804"),
    "モンゴル語": ("月・土", "0120-613-805"),
}


class Element:
    def __init__(self, tag, attrs=()):
        self.tag, self.attrs, self.children = tag, dict(attrs), []

    def all(self, tag=None):
        if tag is None or self.tag == tag:
            yield self
        for child in self.children:
            if isinstance(child, Element):
                yield from child.all(tag)

    def text(self):
        return "".join(c.text() if isinstance(c, Element) else c for c in self.children)


class PageParser(HTMLParser):
    """検証に使う小さなDOM。HTML内のdt/ddとリンクの対応を保持する。"""
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.root = Element("document")
        self.stack = [self.root]
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        node = Element(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}:
            self.stack.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, text):
        self.stack[-1].children.append(text)

    def by_id(self, sid):
        matches = [n for n in self.root.all() if n.attrs.get("id") == sid]
        if len(matches) != 1:
            raise AssertionError(f"id={sid} は1個必要: {len(matches)}")
        return matches[0]


def normalized_days(text):
    text = re.sub(r"曜(?:日)?", "", text)
    return text.replace("～", "〜").replace("、", "・").replace(" ", "")


def weekdays(text):
    """曜日の範囲と列挙を同じ集合にする。余分な開設日も見逃さない。"""
    text = normalized_days(text)
    week = "月火水木金土日"
    if "毎日" in text:
        return set(week)
    result = set()
    for start, end in re.findall(r"([月火水木金土日])(?:〜([月火水木金土日]))?", text):
        result.update(week[week.index(start):week.index(end) + 1] if end else start)
    return result


class TestGaikokuLabor(unittest.TestCase):
    def setUp(self):
        self.html = make_gaikoku.render()["index.html"]
        self.dom = PageParser(self.html)
        self.section = self.dom.by_id("roudou")
        self.day = self.dom.by_id("roudou-day")
        self.night = self.dom.by_id("roudou-night")

    def language_rows(self, node):
        terms, values = list(node.all("dt")), list(node.all("dd"))
        self.assertEqual(len(terms), len(values))
        rows = {t.text().strip(): d for t, d in zip(terms, values)}
        self.assertEqual(len(rows), len(terms), "言語名が重複している")
        return rows

    def assert_contacts(self, rows, expected):
        for language, (days, number) in expected.items():
            with self.subTest(language=language, number=number):
                row = rows[language]
                self.assertIn(number, row.text())
                tels = [a.attrs.get("href") for a in row.all("a") if a.attrs.get("href", "").startswith("tel:")]
                self.assertEqual(tels, ["tel:" + number.replace("-", "")])
                actual_days = row.text().split(number, 1)[0]
                self.assertEqual(weekdays(actual_days), weekdays(days), actual_days)

    def test_day_contacts_match_each_language(self):
        rows = self.language_rows(self.day)
        self.assertEqual(set(rows), set(DAY) | {"インドネシア語"})
        self.assert_contacts(rows, DAY)
        self.assertNotIn("tel:0120811610", [a.attrs.get("href") for a in self.day.all("a")])

    def test_indonesian_day_is_suspended_and_routes_to_night(self):
        row = self.language_rows(self.day)["インドネシア語"]
        self.assertRegex(row.text(), r"休止|休み")
        self.assertNotIn('href="tel:0570001715"', self.html)
        self.assertIn("#roudou-night", [a.attrs.get("href") for a in row.all("a")])
        self.assert_contacts(self.language_rows(self.night), {"インドネシア語": NIGHT["インドネシア語"]})

    def test_night_contacts_match_each_language(self):
        rows = self.language_rows(self.night)
        self.assertEqual(set(rows), set(NIGHT))
        self.assert_contacts(rows, NIGHT)
        self.assertIn("言葉", self.section.text())
        self.assertIn("曜日", self.section.text())

    def test_day_hours_and_call_charges_are_separate_from_free_hotline(self):
        day = re.sub(r"\s+", "", self.day.text())
        self.assertRegex(day, r"10時.{0,10}15時")
        self.assertRegex(day, r"固定電話.{0,20}180秒.{0,20}9\.35円")
        self.assertRegex(day, r"携帯電話.{0,20}30秒.{0,20}22円")
        self.assertRegex(day, r"税込|税.*含")
        self.assertRegex(day, r"有料|お金.*かか|料金.*かか|通話料")
        self.assertRegex(day, r"12時.{0,15}13時.{0,12}(休|除)")
        self.assertNotIn("20秒", day)
        self.assertNotIn("11円", day)

    def test_night_hours_free_call_and_year_end_closure(self):
        night = self.night.text()
        self.assertRegex(night, r"17時.{0,10}22時")
        self.assertRegex(night, r"9時.{0,10}21時")
        self.assertIn("祝日", night)
        self.assertIn("無料", night)
        for node in (self.day, self.night):
            with self.subTest(section=node.attrs["id"]):
                self.assertRegex(node.text(), r"12月29日.{0,10}1月3日.{0,15}(休|除)")
        self.assertRegex(self.section.text(), r"日本語.{0,20}13|13.{0,20}日本語")

    def test_consultation_text_and_local_navigation(self):
        say = self.dom.by_id("say_roudou").text()
        self.assertIn("仕事", say)
        self.assertRegex(say, r"言葉|語")
        self.assertIn("相談", say)
        for sentence in filter(None, say.split("。")):
            self.assertLessEqual(len(sentence), 40, sentence)
        self.assertNotIn("在留資格", say)
        for a in self.section.all("a"):
            href = a.attrs.get("href", "")
            if href.startswith("#"):
                self.dom.by_id(href[1:])
        ids = [n.attrs["id"] for n in self.dom.root.all() if "id" in n.attrs]
        self.assertEqual(len(ids), len(set(ids)))

    def test_hotline_role_privacy_and_day_holiday_uncertainty_are_explicit(self):
        night = re.sub(r"\s+", "", self.night.text())
        self.assertIn("専門の相談員", night)
        self.assertRegex(night, r"会社.{0,15}指導.{0,15}できません")
        self.assertIn("名前を言わなくても相談できます", night)
        self.assertNotIn("録音", night)  # 2026-12-07 通話の録音は公式ページで確かめられなかったので書かない（docs/gaikoku.md）
        self.assertRegex(self.day.text(), r"祝日.{0,30}確認できません")

    def test_source_dates_watch_registration_and_evidence(self):
        config = json.loads((ROOT / "config" / "watch.json").read_text(encoding="utf-8"))
        urls = [p["url"] for p in config["pages"]]
        for key, url in (("hotline", FOREIGNER), ("hotlineAbout", HOTLINE)):
            self.assertEqual(make_gaikoku.SRC[key][1:], (url, "2026-12-07"))
            self.assertEqual(urls.count(url), 1)
        self.assertIn("2026年10月", make_gaikoku.SRC["hotline"][0])
        evidence = (ROOT / "docs" / "gaikoku.md").read_text(encoding="utf-8")
        for value in (FOREIGNER, HOTLINE, "2026-12-07", "インドネシア語", "9.35", "22"):
            self.assertIn(value, evidence)
        self.assertNotIn("労働基準監督署などの外国人向け労働相談：今回確かめていない", evidence)


# 表の外の段落・注記も検出対象。公式ページのDOMを仮定しない合成例。
WATCH_HTML = """<!doctype html><html lang="ja"><body>
<h1>外国人労働者向け相談機関</h1><p>2026年10月現在</p>
<h2>外国人労働者向け相談ダイヤル</h2>
<p>10時〜15時、12時〜13時を除く。固定電話は180秒ごとに9.35円（税込）、携帯電話は30秒ごとに22円（税込）。</p>
<table><tr><th>言語</th><th>開設曜日</th><th>電話番号</th></tr>{day}</table>
<ul><li>年末・年始（12月29日〜1月3日まで）は除く。</li>
<li>インドネシア語の相談窓口は現在一時的に休止しています。ほっとラインをご利用ください。</li></ul>
<h2>労働条件相談ほっとライン</h2>
<p>平日17時〜22時、土日・祝日9時〜21時。固定電話・携帯電話から無料で相談できます。</p>
<table><tr><th>言語</th><th>開設曜日</th><th>電話番号</th></tr>{night}</table>
<p>年末・年始（12月29日〜1月3日まで）は除く。</p>
<h2>外国人労働者相談コーナー</h2><p>労働条件について外国語で相談できます。</p>
</body></html>""".format(
    day="".join(f"<tr><td>{language}</td><td>{days}</td><td>{number}</td></tr>" for language, (days, number) in {**DAY, "インドネシア語": ("火・木", "0570-001-715")}.items()),
    night="".join(f"<tr><td>{language}</td><td>{days}</td><td>{number}</td></tr>" for language, (days, number) in NIGHT.items()),
)


class TestGaikokuLaborWatch(unittest.TestCase):
    def setUp(self):
        config = json.loads((ROOT / "config" / "watch.json").read_text(encoding="utf-8"))
        self.page = next(p for p in config["pages"] if p["url"] == FOREIGNER)
        self.ignore = config["ignore"]

    def capture(self, html):
        return watch.capture(html.encode("utf-8"), {"Content-Type": "text/html; charset=utf-8"}, FOREIGNER, self.page, self.ignore)

    def test_table_and_outside_notes_remain_body_content(self):
        _, blocks = self.capture(WATCH_HTML)
        text = "\n".join(b["text"] for b in blocks if b["zone"] == "body" and not b["noise"])
        for value in ("9.35円", "30秒", "22円", "12月29日", "1月3日", "一時的に休止", "0570-001-701", "0120-531-406"):
            self.assertIn(value, text)

    def test_changes_to_charges_schedules_numbers_and_notes_are_reported(self):
        before, _ = self.capture(WATCH_HTML)
        changes = (
            ("9.35円", "10円"),
            ("30秒ごとに22円", "30秒ごとに25円"),
            ("12時〜13時", "12時〜14時"),
            ("0570-001-701", "0570-001-799"),
            ("火・水・金・土・日", "火・水・土・日"),
            ("12月29日〜1月3日", "12月28日〜1月4日"),
            ("現在一時的に休止しています", "相談を再開しました"),
            ("<li>インドネシア語の相談窓口は現在一時的に休止しています。ほっとラインをご利用ください。</li>", ""),
        )
        for old, new in changes:
            with self.subTest(change=old):
                self.assertIn(old, WATCH_HTML)
                after, blocks = self.capture(WATCH_HTML.replace(old, new))
                difference = watch.describe_change(before, after, blocks)
                self.assertIsNotNone(difference)
                self.assertIn("body", difference["zones"])


if __name__ == "__main__":
    unittest.main()
