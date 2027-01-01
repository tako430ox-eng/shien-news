"""古くなる文と、確認日の古い出典を拾う scripts/freshness.py のテスト（2027-01-02）。

出典の見張りは、公式ページが変わったときしか知らせない。過ぎた期限や年度の限られた文、
長く確かめていない出典を拾う一覧が、黙って空にならないことを確かめる。
"""
import datetime as dt
import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import freshness as f  # noqa: E402

D = dt.date


class TestClassify(unittest.TestCase):
    def test_deadline_is_listed_before_and_just_after_it_passes(self):
        self.assertEqual(f.classify("日付", D(2027, 1, 4), "までに届けば", D(2027, 1, 2)), "近い")
        self.assertEqual(f.classify("日付", D(2027, 1, 4), "までに届けば", D(2027, 1, 20)), "過ぎたばかり")
        self.assertIsNone(f.classify("日付", D(2027, 1, 4), "までに届けば", D(2026, 10, 1)))

    def test_old_dates_of_law_changes_are_not_listed(self):
        self.assertIsNone(f.classify("日付", D(2025, 4, 1), "以降なら原則1か月", D(2027, 1, 2)))
        self.assertIsNone(f.classify("年度", D(2026, 3, 31), "から始まりました", D(2027, 1, 2)))

    def test_page_stamps_are_not_listed(self):
        self.assertIsNone(f.classify("日付", D(2026, 12, 28), "更新）。制度の", D(2027, 1, 2)))

    def test_check_dates_and_figures_are_listed_when_old(self):
        self.assertIsNone(f.classify("日付", D(2026, 12, 28), "に確認）。", D(2027, 1, 2)))
        self.assertEqual(f.classify("日付", D(2026, 12, 28), "に確認）。", D(2027, 4, 5)), "確認が古い")
        self.assertIsNone(f.classify("年月", D(2026, 10, 31), "時点、厚生労働省", D(2027, 1, 2)))
        self.assertEqual(f.classify("年月", D(2025, 4, 30), "現在、厚生労働省", D(2027, 1, 2)), "数字が古い")

    def test_fiscal_year_is_listed_near_its_end_and_after(self):
        self.assertIsNone(f.classify("年度", D(2027, 3, 31), "からは所得の制限がなく", D(2026, 12, 1)))
        self.assertEqual(f.classify("年度", D(2027, 3, 31), "からは所得の制限がなく", D(2027, 1, 2)), "近い")
        self.assertEqual(f.classify("年度", D(2027, 3, 31), "の額は", D(2027, 9, 1)), "年度が過ぎた")

    def test_weekday_pins_the_year(self):
        m = f.RE_WEEKDAY.search("1月2日（土）は配達がありません")
        self.assertEqual(f.weekday_date(m, D(2027, 1, 2)), D(2027, 1, 2))
        self.assertIsNone(f.weekday_date(f.RE_WEEKDAY.search("1月2日（水）"), D(2027, 1, 2)))

    def test_era_years(self):
        m = f.RE_DAY.search("令和9年1月4日（月）までに")
        self.assertEqual(f.year_of(m), 2027)
        m = f.RE_DAY.search("2027年（令和9年）1月4日（月）までに")
        self.assertEqual((f.year_of(m), m.group("m"), m.group("d")), (2027, "1", "4"))


class TestOkList(unittest.TestCase):
    def test_until_brings_the_sentence_back(self):
        item = {"context": "ミチサキについての説明は、2026年12月28日に、"}
        ok = [{"text": "ミチサキについての説明は", "until": "2027-03-29"}]
        self.assertTrue(f.is_ok(item, ok, D(2027, 3, 28)))
        self.assertFalse(f.is_ok(item, ok, D(2027, 3, 29)))

    def test_due_reminder_comes_back_even_when_the_date_is_no_longer_listed(self):
        # 別の目の点検の指摘：until の日には、日付が「過ぎたばかり」の枠を外れていて、文が出てこなかった
        ok = [{"text": "ミチサキについての説明は、2026年12月28日に", "why": "読み直す", "until": "2027-03-29"}]
        day = D(2027, 3, 29)
        items = f.dated(day)
        self.assertFalse(any(ok[0]["text"] in i["context"] for i in items))
        back = f.due(ok, day, items)
        self.assertEqual([i["state"] for i in back], ["見直す日が来た"])
        self.assertIn("/shigoto/", back[0]["pages"])
        self.assertEqual(f.due(ok, D(2027, 3, 28), f.dated(D(2027, 3, 28))), [])
        self.assertEqual(f.due([{"text": "どのページにもない文", "why": "x", "until": "2027-01-01"}], day, items), [])

    def test_config_is_well_formed(self):
        ok = json.loads((ROOT / "config" / "freshness.json").read_text(encoding="utf-8"))["ok"]
        for o in ok:
            self.assertTrue(o["text"].strip() and o["why"].strip(), o)
            if "until" in o:
                D.fromisoformat(o["until"])


class TestPages(unittest.TestCase):
    def test_sources_are_found_on_every_page_kind(self):
        srcs = f.sources()
        self.assertGreater(len(srcs), 250)
        pages = {p for s in srcs for p in s["pages"]}
        for name in ("/yachin/", "/sake-gamble/", "/shitsugyo/", "/sasaeru/taikyo/"):
            self.assertIn(name, pages)
        for s in srcs:
            self.assertRegex(s["date"], r"^\d{4}-\d\d-\d\d$")
        self.assertEqual(srcs, sorted(srcs, key=lambda s: (s["date"], s["url"])))

    def test_source_lists_do_not_leak_into_the_sentences(self):
        # 出典の題名の「◯年◯月◯日更新」は、本文の日付として拾わない
        for i in f.dated(D(2027, 1, 2)):
            self.assertNotRegex(i["context"], r'u: "https?://')

    def test_far_future_scan_still_finds_dated_sentences(self):
        # 拾う仕組みが壊れて一覧が空になっても気づけるように：年度の入った文は、その年度が過ぎれば必ず出る
        self.assertTrue(any(re.search(r"年度", i["match"]) for i in f.dated(D(2030, 1, 1))))

    def test_workflow_and_docs_mention_the_scan(self):
        self.assertIn("scripts/freshness.py", (ROOT / ".github" / "workflows" / "watch.yml").read_text(encoding="utf-8"))
        self.assertIn("scripts/freshness.py", (ROOT / "docs" / "operations.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
