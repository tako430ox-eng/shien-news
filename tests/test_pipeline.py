"""取得・解析・分類・サイト生成・変更監視のテスト。ネットワークは使わず、手元の見本ページを小さなサーバーで配る。

実行: python -m unittest discover -s tests -v
"""
import hashlib
import http.server
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import unittest
from copy import deepcopy
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

from html_helpers import Document, disclosure_parts, element, more_bodies, without_more_bodies

ROOT = Path(__file__).resolve().parent.parent
FX = ROOT / "tests" / "fixtures"
sys.path.insert(0, str(ROOT / "scripts"))

import lib  # noqa: E402
import build  # noqa: E402
import update  # noqa: E402
import watch  # noqa: E402

RULES = json.loads((ROOT / "config" / "rules.json").read_text(encoding="utf-8"))
SOURCES = {s["id"]: s for s in json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))["sources"]}


def parse_fixture(sid, name):
    s = SOURCES[sid]
    raw = (FX / name).read_bytes()
    return lib.parse_html_list(lib.decode(raw, {}), s["url"], s["item_href"], s.get("strip_prefixes", []), s.get("exclude_href"))


class TestDates(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(str(lib.find_date("2026年11月12日（木）掲載")), "2026-11-12")
        self.assertEqual(str(lib.find_date("令和8年11月12日")), "2026-11-12")
        self.assertEqual(str(lib.find_date("令和元年5月1日")), "2019-05-01")
        self.assertEqual(str(lib.find_date("２０２６年１１月３日")), "2026-11-03")  # 全角数字
        self.assertEqual(str(lib.find_date("2026/11/12")), "2026-11-12")
        self.assertIsNone(lib.find_date("日付なし"))
        self.assertIsNone(lib.find_date("2026年13月40日"))


class TestHtmlLists(unittest.TestCase):
    def test_mhlw_day_headings(self):
        items = parse_fixture("mhlw", "mhlw_newinfo.html")
        urls = [i["url"] for i in items]
        # header/footer/nav/script の中は読まない
        self.assertNotIn("https://www.mhlw.go.jp/stf/newpage_00001.html", urls)
        self.assertNotIn("https://www.mhlw.go.jp/stf/newpage_99999.html", urls)
        self.assertEqual(len(items), 6)
        first = items[1]
        self.assertTrue(first["title"].startswith("【テスト用の架空の見出し】住居確保給付金"))
        self.assertFalse(first["title"].endswith("NEW"))
        self.assertEqual(first["date"], "2026-11-13")
        self.assertEqual(first["category"], "報道発表")
        # 次の日付見出しのあとは、その日付になる
        self.assertEqual(items[2]["date"], "2026-11-12")
        self.assertEqual(items[2]["url"], "https://www.mhlw.go.jp/stf/newpage_77378.html")
        # 見出しの中に日付があっても（議事録の開催日）、掲載日を取り違えない
        self.assertEqual(items[3]["date"], "2026-11-12")
        self.assertTrue(items[3]["title"].startswith("2026年10月26日"))

    def test_cfa_date_inside_link(self):
        items = parse_fixture("cfa", "cfa_news.html")
        self.assertEqual(len(items), 4)  # 「次へ」は除外
        self.assertEqual(items[0]["date"], "2026-11-12")
        self.assertTrue(items[0]["title"].startswith("みて かんじて"))
        self.assertTrue(items[0]["title"].endswith("にて開催"))  # 見出しの中の「令和8年12月19日」を掲載日と取り違えない
        self.assertEqual(items[1]["date"], "2026-11-10")
        self.assertEqual(items[1]["category"], "報道発表")

    def test_isa_shift_jis_and_date_before(self):
        items = parse_fixture("isa", "isa_newslist.html")
        self.assertEqual(len(items), 3)  # 年別一覧へのリンクと、日付のないメニューのリンクは除外
        self.assertEqual(items[0]["date"], "2026-11-11")
        self.assertEqual(items[0]["category"], "調達・採用情報")
        self.assertEqual(items[1]["title"], "生活オリエンテーション動画（ショート版）を配信しています！")


class TestFeeds(unittest.TestCase):
    def test_rss2(self):
        items = lib.parse_feed((FX / "digital.xml").read_text(encoding="utf-8"))
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["date"], "2026-11-12")
        self.assertEqual(items[0]["category"], "意見募集")

    def test_rss1(self):
        items = lib.parse_feed((FX / "rss1.rdf").read_text(encoding="utf-8"))
        self.assertEqual(items, [{"title": "テストの見出し", "url": "https://example.go.jp/a", "date": "2026-11-12", "category": ""}])


class TestNoticeParsing(unittest.TestCase):
    """同じリンク先でも、別の新着を解析時に捨てない。すべて架空の見本。"""

    def test_rss_guid_is_retained_for_shared_urls(self):
        xml = '''<rss version="2.0"><channel>
          <item><title>医療費助成の対象施設を掲載しました</title>
            <link>https://example.go.jp/pmh</link><guid>medical-1</guid>
            <pubDate>Mon, 16 Nov 2026 15:00:00 +0900</pubDate></item>
          <item><title>PIAひな形を掲載しました</title>
            <link>https://example.go.jp/pmh</link><guid>pia-1</guid>
            <pubDate>Fri, 20 Nov 2026 15:00:00 +0900</pubDate></item>
        </channel></rss>'''
        items = lib.parse_feed(xml)
        self.assertEqual([i["entry_id"] for i in items], ["medical-1", "pia-1"])
        self.assertEqual([i["date"] for i in items], ["2026-11-16", "2026-11-20"])

    def test_atom_id_alternate_and_publication_are_order_independent(self):
        links = [
            '<link rel="alternate" href="https://example.go.jp/notice"/>',
            '<link rel="self" href="https://example.go.jp/feed/entry"/>',
            '<link rel="enclosure" href="https://example.go.jp/file.pdf"/>',
        ]
        dates = ['<updated>2026-11-24T23:30:00Z</updated>',
                 '<published>2026-11-15T15:30:00Z</published>']
        for link_order in (links, list(reversed(links))):
            for date_order in (dates, list(reversed(dates))):
                with self.subTest(links=link_order, dates=date_order):
                    xml = ('<feed xmlns="http://www.w3.org/2005/Atom"><entry>'
                           '<id>urn:notice:medical-1</id><title>医療費助成の案内</title>'
                           + ''.join(link_order + date_order) + '</entry></feed>')
                    item = lib.parse_feed(xml)[0]
                    self.assertEqual(item["entry_id"], "urn:notice:medical-1")
                    self.assertEqual(item["url"], "https://example.go.jp/notice")
                    self.assertEqual(item["date"], "2026-11-16")

    def test_html_shared_url_keeps_titles_and_publication_days(self):
        html = '''<main><p>2026年11月24日</p>
          <a href="/notice">医療費助成の案内です</a>
          <a href="/notice">PIAひな形の案内です</a>
          <a href="/notice">医療費助成の案内です</a>
          <p>2026年11月23日</p><a href="/notice">医療費助成の案内です</a>
        </main>'''
        items = lib.parse_html_list(html, "https://example.go.jp/news", r"/notice$")
        self.assertEqual(len(items), 3)
        self.assertEqual({(i["title"], i["date"]) for i in items}, {
            ("医療費助成の案内です", "2026-11-24"),
            ("PIAひな形の案内です", "2026-11-24"),
            ("医療費助成の案内です", "2026-11-23"),
        })

    def test_html_only_normalization_duplicates_are_removed(self):
        html = '''<p>2026年11月24日</p>
          <a href="/notice">医療費助成 第１回 の案内</a>
          <a href="/notice">医療費助成 第1回   の案内</a>
          <a href="/notice">医療費助成 第2回 の案内</a>'''
        items = lib.parse_html_list(html, "https://example.go.jp/news", r"/notice$")
        self.assertEqual(len(items), 2)


class TestNoticeIdentity(unittest.TestCase):
    """取得・移行の契約を、固定時刻・一時データで検証する。外部通信なし。"""

    NOW = datetime.fromisoformat("2026-11-25T09:00:00+09:00")
    PMH = "https://example.go.jp/pmh"
    MEDICAL = "医療費助成のオンライン資格確認の対象施設を掲載しました"
    PIA = "PMHにおけるPIAひな形を掲載しました"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.sources = [deepcopy(SOURCES["digital"])]
        self.env = patch.dict(os.environ, {"SHIEN_SLEEP": "0", "SHIEN_SOURCE_OVERRIDE": "{}"})
        self.env.start()
        self.addCleanup(self.env.stop)

    def entry(self, title=None, *, guid=None, url=None, date="2026-11-24", category=""):
        row = {"title": title or self.MEDICAL, "url": url or self.PMH,
               "date": date, "category": category}
        if guid is not None:
            row["entry_id"] = guid
        return row

    def old_item(self, title=None, *, history=None, **changes):
        title = title or self.MEDICAL
        item = {"id": "old-url-id", "source": "digital", "source_name": "デジタル庁",
                "title": title, "url": self.PMH, "published": "2026-11-24", "category": "",
                "first_seen": "2026-11-24T08:00:00+09:00", "last_seen": "2026-11-24T19:00:00+09:00",
                "publish": "auto", **lib.classify(title, RULES)}
        if history is not None:
            item["title_history"] = list(history)
        item.update(changes)
        return item

    def write_store(self, items, **extra):
        lib.save_json(self.tmp / "items.json", {"updated": "2026-11-24T19:00:00+09:00",
                                               "items": items, **extra})

    def read_store(self):
        return json.loads((self.tmp / "items.json").read_text(encoding="utf-8"))

    def collect(self, records, *, today=None):
        """recordsの値を例外にすると、その情報源の取得失敗を再現する。"""
        if isinstance(records, list):
            records = {"digital": records}
        sources_path = self.tmp / "sources.json"
        lib.save_json(sources_path, {"sources": self.sources})

        def mocked(src):
            result = records[src["id"]]
            if isinstance(result, Exception):
                raise result
            return deepcopy(result)

        with patch.object(update, "collect", side_effect=mocked), patch.object(update, "now_jst", return_value=self.NOW):
            return update.run(sources_path, self.tmp, today=today or self.NOW.date())

    def test_pmh_announcements_keep_independent_topics_and_ids(self):
        notices = [self.entry(guid="medical-1", date="2026-11-16"),
                   self.entry(self.PIA, guid="pia-1", date="2026-11-20")]
        self.assertEqual(self.collect(notices)["new"], 2)
        items = {i["title"]: i for i in self.read_store()["items"]}
        self.assertEqual(len(items), 2)
        self.assertNotEqual(items[self.MEDICAL]["id"], items[self.PIA]["id"])
        self.assertEqual(items[self.MEDICAL]["topics"], ["health"])
        self.assertEqual(items[self.PIA]["topics"], [])
        before = {i["id"]: i for i in items.values()}
        self.assertEqual(self.collect(list(reversed(notices)))["new"], 0)
        self.assertEqual({i["id"]: i for i in self.read_store()["items"]}, before)

    def test_twenty_procurement_titles_do_not_create_title_history_cycles(self):
        notices = [self.entry(f"一般競争入札：架空の調達案件{i:02d}を掲載しました", guid=f"procurement-{i}",
                              url="https://example.go.jp/procurement") for i in range(20)]
        self.assertEqual(self.collect(notices)["new"], 20)
        before = {i["id"]: i for i in self.read_store()["items"]}
        for batch in (list(reversed(notices)), notices + notices, notices):
            self.assertEqual(self.collect(batch)["new"], 0)
            items = self.read_store()["items"]
            self.assertEqual({i["id"]: i for i in items}, before)
            self.assertTrue(all(not i.get("title_history") for i in items))

    def test_native_id_correction_updates_metadata_without_new_item(self):
        old = self.entry(guid="stable-entry", date="2026-11-23", category="お知らせ")
        self.collect([old])
        first = self.read_store()["items"][0]
        fixed = self.entry(self.MEDICAL + "（訂正）", guid="stable-entry", date="2026-11-24",
                           category="調達", url="https://example.go.jp/pmh-corrected")
        self.assertEqual(self.collect([fixed])["new"], 0)
        item = self.read_store()["items"][0]
        self.assertEqual(item["id"], first["id"])
        self.assertEqual(item["first_seen"], first["first_seen"])
        self.assertEqual(item["title"], fixed["title"])
        self.assertEqual(item["published"], fixed["date"])
        self.assertEqual(item["url"], fixed["url"])
        self.assertEqual(item["category"], "調達")
        self.assertTrue(item["excluded"])
        self.assertEqual(item["title_history"], [old["title"]])
        self.collect([fixed, fixed])
        self.assertEqual(self.read_store()["items"], [item])

    def test_fallback_distinguishes_day_and_title_without_guessing_corrections(self):
        notices = [self.entry(date="2026-11-23"), self.entry(date="2026-11-24"),
                   self.entry(self.MEDICAL + "（更新）", date="2026-11-24")]
        self.assertEqual(self.collect(notices)["new"], 3)
        self.assertEqual(self.collect(list(reversed(notices)))["new"], 0)
        self.assertEqual(len(self.read_store()["items"]), 3)
        self.assertTrue(all(not i.get("title_history") for i in self.read_store()["items"]))

    def test_url_guid_does_not_merge_distinct_announcements(self):
        notices = [self.entry(guid=self.PMH), self.entry(self.PIA, guid=self.PMH)]
        self.assertEqual(self.collect(notices)["new"], 2)
        self.assertEqual(self.collect(list(reversed(notices)))["new"], 0)
        self.assertEqual(len(self.read_store()["items"]), 2)

    def test_fallback_duplicates_use_normalized_title(self):
        first = self.entry("医療費助成 第１回 の案内")
        duplicate = self.entry("医療費助成 第1回   の案内")
        self.assertEqual(self.collect([first, duplicate, first])["new"], 1)
        initial_id = self.read_store()["items"][0]["id"]
        self.assertEqual(self.collect([duplicate, first])["new"], 0)
        items = self.read_store()["items"]
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["id"], initial_id)
        self.assertFalse(items[0].get("title_history"))

    def test_missing_date_is_deduplicated_without_inventing_publication_date(self):
        notice = self.entry(date=None)
        self.collect([notice, notice])
        self.collect([notice])
        items = self.read_store()["items"]
        self.assertEqual(len(items), 1)
        self.assertIsNone(items[0]["published"])

    def test_identical_native_ids_are_scoped_to_source(self):
        self.sources.append({**SOURCES["digital"], "id": "other", "name": "別の情報源"})
        shared = self.entry(guid="1")
        result = self.collect({"digital": [shared], "other": [shared]})
        self.assertEqual(result["new"], 2)
        items = self.read_store()["items"]
        self.assertEqual({i["source"] for i in items}, {"digital", "other"})
        self.assertEqual(len({i["id"] for i in items}), 2)

    def test_conflicting_native_id_fails_source_without_partial_writes(self):
        valid = self.entry(guid="stable-entry")
        self.collect([valid])
        before = self.read_store()["items"]
        self.sources.append({**SOURCES["digital"], "id": "other", "name": "別の情報源"})
        # 衝突行の前にも新規行を置き、途中まで保存されないことを確かめる。
        conflict = self.entry(self.PIA, guid="stable-entry")
        batch = [self.entry("給付金の案内を掲載しました", guid="new-before-error"), valid, conflict]
        result = self.collect({"digital": batch, "other": [self.entry(guid="other-1")]})
        self.assertFalse(result["sources"]["digital"]["ok"])
        self.assertTrue(result["sources"]["other"]["ok"])
        self.assertEqual([i for i in self.read_store()["items"] if i["source"] == "digital"], before)
        self.assertEqual(result["new"], 1)

    def test_same_native_id_with_different_dates_is_a_batch_conflict(self):
        result = self.collect([self.entry(guid="reused", date="2026-11-23"),
                               self.entry(guid="reused", date="2026-11-24")])
        self.assertFalse(result["sources"]["digital"]["ok"])
        self.assertEqual(self.read_store()["items"], [])

    def test_clean_legacy_record_keeps_id_dates_and_manual_publish(self):
        original = self.old_item(publish="review")
        self.write_store([original])
        self.assertEqual(self.collect([self.entry(guid="medical-1")])["new"], 0)
        item = self.read_store()["items"][0]
        self.assertEqual(item["id"], original["id"])
        self.assertEqual(item["first_seen"], original["first_seen"])
        self.assertEqual(item["published"], original["published"])
        self.assertEqual(item["publish"], "review")
        self.assertTrue(item.get("identity_key"))
        self.assertEqual(self.collect([self.entry(guid="medical-1")])["new"], 0)
        self.assertEqual(self.read_store()["items"], [item])

    def test_contaminated_legacy_history_is_archived_without_fabricated_dates(self):
        original = self.old_item(self.PIA, history=[self.MEDICAL, self.PIA] * 13 + [self.MEDICAL],
                                 published="2026-11-16")
        self.write_store([original])
        # 現在のフィードにはPIAだけ残り、医療費助成の公表日を確認できない場合。
        current = self.entry(self.PIA, guid="pia-1", date="2026-11-20")
        self.collect([current])
        store = self.read_store()
        self.assertEqual(store["legacy_items"], [original])
        self.assertEqual(len(store["items"]), 1)
        pia = store["items"][0]
        self.assertEqual(pia["title"], self.PIA)
        self.assertEqual(pia["published"], "2026-11-20")
        self.assertNotEqual(pia["id"], original["id"])
        self.assertFalse(pia.get("title_history"))
        self.assertIn(self.PMH, store["shared_urls"])
        self.assertEqual(self.collect([current])["new"], 0)
        self.assertEqual(self.read_store(), store)

    def test_524_legacy_changes_are_preserved_once_and_not_reexpanded(self):
        titles = [f"一般競争入札：架空の調達案件{i:02d}を掲載しました" for i in range(20)]
        original = self.old_item(titles[-1], history=[titles[i % 20] for i in range(524)],
                                 url="https://example.go.jp/procurement", published="2026-11-12")
        self.write_store([original])
        current = [self.entry(t, guid=f"procurement-{i}", url=original["url"]) for i, t in enumerate(titles)]
        self.collect(current)
        first = self.read_store()
        self.assertEqual(first["legacy_items"], [original])
        self.assertEqual(len(first["items"]), 20)
        self.assertEqual({i["published"] for i in first["items"]}, {"2026-11-24"})
        self.assertTrue(all(not i.get("title_history") for i in first["items"]))
        self.assertEqual(self.collect(list(reversed(current)))["new"], 0)
        self.assertEqual(self.read_store(), first)

    def test_failed_fetch_does_not_partially_migrate_legacy_data(self):
        original = self.old_item(self.PIA, history=[self.MEDICAL])
        self.write_store([original])
        result = self.collect({"digital": RuntimeError("fixture failure")})
        self.assertFalse(result["sources"]["digital"]["ok"])
        store = self.read_store()
        self.assertEqual(store["items"], [original])
        self.assertEqual(store.get("legacy_items", []), [])

    def test_notes_and_deadlines_are_byte_for_byte_unchanged(self):
        original = self.old_item(self.PIA, history=[self.MEDICAL])
        self.write_store([original])
        files = {
            "notes.json": {"notes": [{"url": self.PMH, "text": "人が確認した説明", "checked": "2026-11-20"}]},
            "deadlines.json": {"deadlines": [{"url": self.PMH, "title": "人が確認した手続き", "who": "対象者",
                                               "deadline": "2026-12-28", "checked": "2026-11-20",
                                               "source_name": "確認元"}]},
        }
        for name, data in files.items():
            lib.save_json(self.tmp / name, data)
        before = {name: (self.tmp / name).read_bytes() for name in files}
        self.collect([self.entry(self.PIA, guid="pia-1")])
        self.assertEqual({name: (self.tmp / name).read_bytes() for name in files}, before)

    def test_shared_url_warning_survives_retention_of_one_announcement(self):
        old = self.entry(guid="older", date="2026-08-01")
        recent = self.entry(self.PIA, guid="recent", date="2026-11-24")
        self.collect([old, recent])
        self.assertEqual(len(self.read_store()["items"]), 2)
        self.collect([recent], today=datetime.fromisoformat("2026-12-01").date())
        store = self.read_store()
        self.assertEqual(len(store["items"]), 1)
        self.assertIn(self.PMH, store["shared_urls"])

    def test_distinct_notices_reach_topic_page_public_json_and_atom(self):
        notices = [self.entry("医療費助成の申請案内を掲載しました", guid="medical-apply"),
                   self.entry("医療費助成の相談窓口を掲載しました", guid="medical-consult")]
        self.collect(notices)
        items = self.read_store()["items"]
        out = self.tmp / "site"
        build.Site(self.tmp).build(out)
        public = json.loads((out / "items.json").read_text(encoding="utf-8"))["items"]
        self.assertEqual({i["id"] for i in public}, {i["id"] for i in items})
        topic = (out / "t" / "health.html").read_text(encoding="utf-8")
        atom = (out / "feed.xml").read_text(encoding="utf-8")
        for item in items:
            self.assertIn(item["title"], topic)
            self.assertIn(item["title"], atom)
            self.assertIn(f'urn:shien-news:{item["id"]}', atom)
        self.assertEqual(atom.count("<entry>"), 2)

    def test_entry_id_can_appear_and_disappear_without_duplicates(self):
        self.collect([self.entry()])
        iid = self.read_store()["items"][0]["id"]
        for entry in (self.entry(guid="stable"), self.entry(), self.entry(guid="stable")):
            self.assertEqual(self.collect([entry])["new"], 0)
            items = self.read_store()["items"]
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]["id"], iid)
            self.assertEqual(items[0]["entry_id"], "stable")

    def test_native_correction_overlapping_fallback_is_held_without_merging_manual_data(self):
        self.collect([self.entry(guid="stable")])
        corrected = self.MEDICAL + "（訂正）"
        self.collect([self.entry(corrected)])  # ID欠落中は別件か訂正かを断定できない
        before = self.read_store()["items"]
        before[0]["publish"] = "review"
        self.write_store(before)
        for published in ("2026-11-24", None):
            result = self.collect([self.entry(corrected, guid="stable", date=published)])
            self.assertFalse(result["sources"]["digital"]["ok"])
            self.assertEqual(result["new"], 0)
            self.assertEqual(self.read_store()["items"], before)
        self.assertEqual(len({i["title"] for i in before}), 2)

    def test_missing_date_on_known_native_entry_keeps_publication_date(self):
        self.collect([self.entry(guid="stable", date="2026-11-16")])
        before = self.read_store()["items"][0]
        self.collect([self.entry(guid="stable", date=None)])
        self.assertEqual(self.read_store()["items"], [before])
        self.assertEqual(self.collect([self.entry(date="2026-11-16")])["new"], 0)
        self.assertEqual(self.read_store()["items"], [before])

    def test_distinct_native_ids_with_identical_metadata_remain_distinct(self):
        entries = [self.entry(guid="one"), self.entry(guid="two"), self.entry()]
        self.assertEqual(self.collect(entries)["new"], 2)
        before = self.read_store()["items"]
        self.assertEqual(self.collect(list(reversed(entries)))["new"], 0)
        self.assertEqual(self.read_store()["items"], before)
        # IDがなければどちらに対応するか不明。3件目を作らず情報源の更新を保留する。
        self.assertFalse(self.collect([self.entry()])["sources"]["digital"]["ok"])
        self.assertEqual(self.read_store()["items"], before)

    def test_html_category_conflict_is_not_lost_before_validation(self):
        rows = ['<p>調達情報</p><a href="/notice">医療費助成システムのお知らせ</a>',
                '<p>お知らせ</p><a href="/notice">医療費助成システムのお知らせ</a>']
        for ordered in (rows, list(reversed(rows))):
            html = '<p>2026年11月24日</p>' + ''.join(ordered)
            entries = lib.parse_html_list(html, "https://example.go.jp/news", r"/notice$")
            self.assertEqual(len(entries), 2)
            self.assertFalse(self.collect(entries)["sources"]["digital"]["ok"])
            self.assertEqual(self.read_store()["items"], [])

    def test_subset_source_config_does_not_remove_other_sources_default_topics(self):
        other = self.old_item("年次報告を掲載しました", id="isa-item", source="isa", topics=["foreign"])
        self.write_store([other])
        self.collect([self.entry(guid="medical")])
        self.assertEqual(next(i for i in self.read_store()["items"] if i["id"] == "isa-item"), other)

    def test_archived_manual_review_decision_is_not_automatically_undone(self):
        self.write_store([self.old_item(self.PIA, history=[self.MEDICAL], publish="review")])
        self.collect([self.entry(self.PIA, guid="pia")])
        self.assertEqual(self.read_store()["items"][0]["publish"], "review")

    def test_mixed_id_duplicates_do_not_discard_conflicting_categories(self):
        entries = [self.entry(guid="stable", category="調達"), self.entry(category="お知らせ")]
        self.assertFalse(self.collect(entries)["sources"]["digital"]["ok"])
        self.assertEqual(self.read_store()["items"], [])
        entries = [self.entry(guid="stable"), self.entry(category="調達")]
        self.assertEqual(self.collect(entries)["new"], 1)
        self.assertTrue(self.read_store()["items"][0]["excluded"])


class TestClassify(unittest.TestCase):
    def c(self, t, cat=""):
        return lib.classify(t, RULES, cat)

    def test_topics_and_kinds(self):
        r = self.c("住居確保給付金の支給要件の見直しについて")
        self.assertIn("housing", r["topics"])
        self.assertIn("money", r["topics"])
        self.assertEqual(r["kind"], "change")
        self.assertEqual(self.c("第5回ひとり親家庭支援ワーキンググループの開催について")["kind"], "discussion")
        self.assertEqual(self.c("生活保護の申請を装った詐欺にご注意ください")["kind"], "warning")
        self.assertIn("foreign", self.c("生活オリエンテーション動画（ショート版）を配信しています")["topics"])
        # 会議・調査は「話し合い」の種類になる（2026-11-13 の本番データの例）
        for t in ["第13回自殺総合対策の推進に関する有識者会議資料", "第26回成年後見制度利用促進専門家会議　開催案内",
                  "補償金・優生手術等一時金認定審査部会（第21回）の議事要旨を掲載しました", "育成就労に関する二国間取決め（協力覚書）",
                  "令和８年度に実施した出入国在留管理行政に係る関係者ヒアリングの結果概要を掲載しました。"]:
            self.assertIn(self.c(t)["kind"], ("discussion", "survey"), t)
        self.assertEqual(self.c("生活保護の申請を装った詐欺にご注意ください")["kind"], "warning")
        # 2026-11-13 の本番取得で見つかった誤り：システムの「障害」を障害の分野にしていた
        self.assertNotIn("disability", self.c("Microsoft365の大規模障害について")["topics"])
        self.assertTrue(self.c("マイクロソフト社の障害によりメール不着等となる事象について")["excluded"])
        self.assertIn("disability", self.c("障害者の就労支援について")["topics"])
        # 「取組開始から8年目」のような言い回しを「制度の変更」にしない（2026-11-13 の本番データの例）
        self.assertNotEqual(self.c("応援サポーターが登場　取組開始から8年目")["kind"], "change")
        self.assertEqual(self.c("令和８年１０月１日付け永住許可に関するガイドラインを改定しました。")["kind"], "change")
        # 2026-11-26 外部レビュー 9：劇の公演は行事、窓口（分室）の開設は相談窓口のお知らせ
        self.assertEqual(self.c("みて かんじて つながる劇体験～優良児童劇等公演事業～令和8年12月19日（土）鳥取県琴浦町にて開催")["kind"], "event")
        self.assertEqual(self.c("【福岡出入国在留管理局】「天神分室」開設のお知らせ（PDF：157KB）")["kind"], "consult")
        # 2026-12-02 外部レビュー：美術展・写真展・競技大会・フォーラムは行事、ワクチンの「議論のまとめ」は話し合い
        for t in ["第45回「肢体不自由児・者の美術展／デジタル写真展」が行われます",
                  "「第46回全国障害者技能競技大会（アビリンピック）」を12月４日～６日に開催します",
                  "社会総がかりで取り組むいじめ・不登校対策に向けた全国フォーラムの開催について掲載しました"]:
            self.assertEqual(self.c(t)["kind"], "event", t)
        self.assertEqual(self.c("おたふくかぜワクチンについての議論のまとめ")["kind"], "discussion")

    def test_excluded(self):
        self.assertTrue(self.c("上野厚生労働大臣 閣議後記者会見のお知らせ")["excluded"])
        self.assertTrue(self.c("第137回社会保障審議会介護保険部会 議事録")["excluded"])
        self.assertTrue(self.c("採用に関するお知らせを更新しました", "調達・採用情報")["excluded"])
        self.assertFalse(self.c("児童扶養手当のオンライン申請の受付を開始しました")["excluded"])

    def test_unrelated_has_no_topic(self):
        self.assertEqual(self.c("原子力災害対策特別措置法第20条第2項の規定に基づく食品の出荷制限の解除")["topics"], [])


class FixtureServer:
    def __enter__(self):
        handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=str(self.dir), **k)  # noqa: E731
        handler.log_message = lambda *a: None
        self.dir = Path(tempfile.mkdtemp())
        for f in FX.iterdir():
            shutil.copy(f, self.dir / f.name)
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        return self

    def url(self, name):
        return f"http://127.0.0.1:{self.port}/{name}"

    def __exit__(self, *a):
        self.httpd.shutdown()
        self.httpd.server_close()
        shutil.rmtree(self.dir)


class TestEndToEnd(unittest.TestCase):
    """見本ページを配るサーバーから取得 → 保存 → サイト生成まで通す。"""

    def setUp(self):
        os.environ["SHIEN_SLEEP"] = "0"
        os.environ.pop("NO_PROXY", None)
        os.environ["no_proxy"] = "127.0.0.1,localhost"
        self.tmp = Path(tempfile.mkdtemp())
        for n in ("notes.json", "deadlines.json"):
            shutil.copy(ROOT / "data" / n, self.tmp / n)

    def tearDown(self):
        shutil.rmtree(self.tmp)
        os.environ.pop("SHIEN_SOURCE_OVERRIDE", None)

    def test_update_and_build(self):
        with FixtureServer() as srv:
            ov = {
                "mhlw": {"url": srv.url("mhlw_newinfo.html"), "item_href": "/stf/"},
                "cfa": {"url": srv.url("cfa_news.html"), "item_href": "/(press|policies)/"},
                "isa": {"url": srv.url("isa_newslist.html"), "item_href": "/isa/"},
                "digital": {"url": srv.url("missing.xml")},  # 404 → 失敗として記録されるはず
            }
            os.environ["SHIEN_SOURCE_OVERRIDE"] = json.dumps(ov)
            s1 = update.run(ROOT / "config" / "sources.json", self.tmp)
            self.assertTrue(s1["sources"]["mhlw"]["ok"])
            self.assertFalse(s1["sources"]["digital"]["ok"])
            self.assertEqual(s1["new"], 6 + 4 + 3)
            # 2回目は新着ゼロ（重複しない）
            s2 = update.run(ROOT / "config" / "sources.json", self.tmp)
            self.assertEqual(s2["new"], 0)
            health = json.loads((self.tmp / "health.json").read_text(encoding="utf-8"))
            self.assertEqual(health["sources"]["digital"]["failures"], 2)
            self.assertEqual(health["sources"]["mhlw"]["failures"], 0)

        out = self.tmp / "site"
        site = build.Site(self.tmp)
        site.build(out)
        index = (out / "index.html").read_text(encoding="utf-8")
        # 関係の薄いもの（採用・会見・議事録）は出さない
        self.assertNotIn("閣議後記者会見", index)
        self.assertNotIn("採用選考", index)
        self.assertNotIn("議事録", index)
        # 関係のあるものは出す。公式へのリンクと出典つき
        self.assertIn("住居確保給付金の支給要件の見直し", index)
        self.assertIn("出典：厚生労働省ホームページ", index)
        # useful_kinds を書かない今の設定では、話し合いと行事（group: other）以外はすべて役立つ欄に出す。
        # 見本のこども家庭庁の劇の公演（2026-11-26 外部レビュー 9 で行事に分けた）は「そのほか」に出し、役立つ欄には出さない
        self.assertIn("生活オリエンテーション動画", index.split("class=\"box talk\"")[0])
        self.assertNotIn("劇体験", index.split("class=\"box talk\"")[0])
        self.assertIn("劇体験", (out / "other.html").read_text(encoding="utf-8"))
        # 会議は「暮らしに役立つお知らせ」に混ぜず、「国で話し合っていること」に分ける
        useful_part = index.split("国で話し合っていること")[0]
        self.assertNotIn("ひとり親家庭支援ワーキンググループ", useful_part)
        self.assertIn("ひとり親家庭支援ワーキンググループ", (out / "talk.html").read_text(encoding="utf-8"))
        # 2026-12-02：話し合い・そのほかの囲みは新着の一覧（news.html）へ移した。トップは直近の数件と一覧へのリンク
        news = (out / "news.html").read_text(encoding="utf-8")
        self.assertIn("検討段階の案と、すでに公表された調査結果などを含みます", news)
        self.assertIn('href="news.html"', index)
        self.assertNotIn("ひとり親家庭支援ワーキンググループ", news.split("国で話し合っていること")[0])
        self.assertNotIn("ワーキンググループ", (out / "feed.xml").read_text(encoding="utf-8"))
        # 2回続けて失敗した情報源は画面に警告を出す
        self.assertIn("デジタル庁の新着が、いま自動で取れていません", index)
        # 分野ページ・フィード・サイトマップ
        self.assertTrue((out / "t" / "housing.html").exists())
        self.assertIn("<entry>", (out / "feed.xml").read_text(encoding="utf-8"))
        self.assertIn("t/housing.html", (out / "sitemap.xml").read_text(encoding="utf-8"))
        # 鮮度の基準は「最後に実際に取れた時刻」
        self.assertIn(f'data-generated="{site.fresh}"', index)
        self.assertTrue(site.fresh)

    def test_rules_applied_to_old_items(self):
        """規則を変えたら、もう一覧から消えた記事にも新しい規則が当たる。"""
        (self.tmp / "items.json").write_text(json.dumps({"updated": None, "items": [{
            "id": "old1", "source": "isa", "source_name": "出入国在留管理庁", "title": "在留許可手数料の額の改定がされます。",
            "url": "https://www.moj.go.jp/isa/x.html", "published": "2099-01-01", "category": "", "first_seen": "2099-01-01T00:00:00+09:00",
            "last_seen": "2099-01-01T00:00:00+09:00", "publish": "auto", "topics": ["foreign"], "kind": "notice", "excluded": False, "business": False}]}),
            encoding="utf-8")
        with FixtureServer() as srv:
            os.environ["SHIEN_SOURCE_OVERRIDE"] = json.dumps({k: {"url": srv.url("missing.html")} for k in SOURCES})
            update.run(ROOT / "config" / "sources.json", self.tmp)
        it = json.loads((self.tmp / "items.json").read_text(encoding="utf-8"))["items"][0]
        self.assertEqual(it["kind"], "change")

    def test_html_escape(self):
        (self.tmp / "items.json").write_text(json.dumps({"updated": None, "items": [{
            "id": "x", "source": "mhlw", "source_name": "厚生労働省", "title": "<script>alert(1)</script>生活保護",
            "url": "https://www.mhlw.go.jp/\"onmouseover=\"x", "published": "2026-11-12", "first_seen": "2026-11-12T00:00:00+09:00",
            "publish": "auto", "topics": ["money"], "kind": "notice", "excluded": False, "business": False}]}), encoding="utf-8")
        out = self.tmp / "site"
        build.Site(self.tmp).build(out)
        index = (out / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("<script>alert", index)
        self.assertIn("&lt;script&gt;", index)
        self.assertNotIn('"onmouseover="', index)


class TestNoticeDisplayPeriod(unittest.TestCase):
    obon = "https://www.moj.go.jp/isa/publications/materials/2026obon.html"
    # 次年度版と相談案内は、同じ情報源・分野・掲載日の架空の対照記事。
    next_year = obon.replace("2026obon", "2027obon")
    guide = "https://www.moj.go.jp/isa/test-guide.html"

    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.sources = self.tmp / "sources.json"
        lib.save_json(self.sources, {"sources": [SOURCES["isa"]]})
        self.rows = [
            {"url": self.obon, "title": "2026年お盆期間における開閉庁日案内", "date": "2026-08-07"},
            {"url": self.next_year, "title": "2027年お盆期間における開閉庁日案内", "date": "2026-08-07"},
            {"url": self.guide, "title": "在留手続の相談窓口のご案内", "date": "2026-08-07"},
        ]
        self.enterContext(patch.dict(os.environ, SHIEN_SLEEP="0", SHIEN_SOURCE_OVERRIDE="{}"))

    def collect_at(self, when, rows):
        with patch.object(update, "now_jst", return_value=when), patch.object(update, "collect", return_value=rows):
            result = update.run(self.sources, self.tmp)
        self.assertTrue(result["sources"]["isa"]["ok"], result)
        return result["new"]

    def site_at(self, when):
        with patch.object(build, "now_jst", return_value=when):
            return build.Site(self.tmp)

    def test_rebuild_across_last_day_without_refetch(self):
        last_minute = datetime(2026, 8, 22, 23, 59, 59, tzinfo=lib.JST)
        midnight = datetime(2026, 8, 23, tzinfo=lib.JST)
        self.collect_at(last_minute, self.rows)
        before = (self.tmp / "items.json").read_bytes()
        self.assertIn(self.obon, [i["url"] for i in self.site_at(last_minute).useful])
        self.assertCountEqual([i["url"] for i in self.site_at(midnight).useful], [self.next_year, self.guide])
        self.assertEqual((self.tmp / "items.json").read_bytes(), before)

    def test_refetch_and_cached_notice_stay_out_of_public_outputs(self):
        now = datetime(2026, 11, 22, 7, 49, tzinfo=lib.JST)
        # 空の取得データから始め、同じ記事の再取得、公式一覧から消えた後の再分類も通す。
        first_id = None
        for rows, expected_new in [(self.rows, 3), (self.rows, 0), (self.rows[1:], 0)]:
            with self.subTest(fetched=len(rows), expected_new=expected_new):
                self.assertEqual(self.collect_at(now, rows), expected_new)
                site = self.site_at(now)
                raw = next(i for i in site.store["items"] if i["url"] == self.obon)
                # 新着の識別の変更（告知ID）後も、再取得・一覧から消えた後で同じ記事のIDが変わらない。
                first_id = first_id or raw["id"]
                self.assertEqual(raw["id"], first_id)
                self.assertEqual(raw["publish"], "auto")
                self.assertFalse(raw["excluded"])
                self.assertCountEqual([i["url"] for i in site.items], [self.next_year, self.guide])

        out = self.tmp / "site"
        self.site_at(now).build(out)
        for path in ("index.html", "t/foreign.html", "feed.xml"):
            with self.subTest(path=path):
                content = (out / path).read_text(encoding="utf-8")
                self.assertNotIn(self.obon, content)
                self.assertIn(self.next_year, content)
                self.assertIn(self.guide, content)
        public_items = lib.load_json(out / "items.json", {})["items"]
        self.assertCountEqual([i["url"] for i in public_items], [self.next_year, self.guide])


class TestWatch(unittest.TestCase):
    """実ページの転載を使わず、架空の小さなHTML/PDFとモック取得で監視を検証する。"""

    NOW = datetime.fromisoformat("2026-11-25T09:00:00+09:00")
    URL = "https://example.go.jp/support"
    KNOWN_TEXT = "地域包括支援センター西蒲田を移転します。"
    KNOWN_HREF = "https://example.go.jp/unrelated"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.config_path = self.tmp / "watch.json"
        self.state_path = self.tmp / "state.json"
        self.report_path = self.tmp / "report.md"
        self.cfg = {"used_by": "架空のテスト", "ignore": [], "pages": [{
            "url": self.URL, "what": "架空の出典", "content_selectors": ["#main"],
            "min_body_chars": 1,
        }]}
        env = patch.dict(os.environ, {"SHIEN_SLEEP": "0"})
        env.start()
        self.addCleanup(env.stop)

    def html(self, content, related="", outside=""):
        return ('<!doctype html><html><body><main id="main">' + content
                + '</main><aside id="related"><h2>関連情報</h2>' + related
                + '</aside>' + outside + '</body></html>')

    def known_link(self, href=None, text=None):
        return f'<a href="{href or self.KNOWN_HREF}">{text or self.KNOWN_TEXT}</a>'

    def allow_known_links(self):
        self.cfg["pages"][0]["peripheral"] = [{
            "selector": "#related", "known_links": [
                {"href": self.KNOWN_HREF, "text_pattern": re.escape(self.KNOWN_TEXT)},
                {"href": "https://example.go.jp/unrelated-2", "text_pattern": "別の施設案内です。"},
            ],
        }]

    def check(self, body, headers=None, **kwargs):
        lib.save_json(self.config_path, self.cfg)
        if isinstance(body, str):
            body = body.encode("utf-8")
        fetch_args = ({"side_effect": body} if isinstance(body, Exception) else {
            "return_value": (body, headers or {"Content-Type": "text/html; charset=utf-8"}),
        })
        with patch.object(watch, "fetch", **fetch_args), patch.object(watch, "now_jst", return_value=self.NOW):
            return watch.run(self.config_path, self.state_path, self.report_path, **kwargs)

    def state(self):
        return lib.load_json(self.state_path, {})["pages"][self.cfg["pages"][0]["url"]]

    def changed(self, changes, kind=None):
        self.assertEqual(len(changes), 1, changes)
        item = changes[0]
        self.assertEqual(item["type"], "changed", item)
        if kind:
            self.assertEqual(item["change"], kind, item)
        self.assertTrue(self.report_path.exists())
        return item

    def review_preserves(self, body, *, headers=None, **kwargs):
        previous = deepcopy(self.state()["snapshot"])
        changes = self.check(body, headers, **kwargs)
        self.assertTrue(changes)
        self.assertIn(changes[0]["type"], {"review", "inspection_error"}, changes)
        self.assertEqual(self.state()["snapshot"], previous)
        self.assertTrue(self.report_path.exists())
        return changes

    def test_detects_change_and_unreachable(self):
        os.environ["SHIEN_SLEEP"] = "0"
        tmp = Path(tempfile.mkdtemp())
        with FixtureServer() as srv:
            page = srv.dir / "page.html"
            page.write_text("<html><body><header>メニュー</header><p>家賃の上限は5万円です。</p><p>窓口は市役所です。</p></body></html>", encoding="utf-8")
            cfg = {"used_by": "test", "ignore": [], "pages": [
                {"url": srv.url("page.html"), "what": "見本"},
                {"url": srv.url("gone.html"), "what": "消えたページ"}]}
            (tmp / "w.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
            r = tmp / "report.md"
            ch1 = watch.run(tmp / "w.json", tmp / "state.json", r)
            self.assertEqual([c["type"] for c in ch1], ["unreachable"])  # 初回は比べる相手がないので変化なし
            page.write_text("<html><body><header>メニュー変更</header><p>家賃の上限は6万円です。</p><p>窓口は市役所です。</p></body></html>", encoding="utf-8")
            ch2 = watch.run(tmp / "w.json", tmp / "state.json", r)
            changed = [c for c in ch2 if c["type"] == "changed"]
            self.assertEqual(len(changed), 1)
            self.assertIn("家賃の上限は6万円です。", changed[0]["added"])
            self.assertIn("6万円", r.read_text(encoding="utf-8"))
            state = json.loads((tmp / "state.json").read_text(encoding="utf-8"))
            self.assertNotIn("家賃", json.dumps(state, ensure_ascii=False))  # 本文は保存しない
        shutil.rmtree(tmp)

    def test_initial_and_unchanged_pages_are_silent_and_remove_stale_report(self):
        source = self.html("<p>家賃の上限は5万円です。</p>")
        self.assertEqual(self.check(source), [])
        self.report_path.write_text("以前の報告", encoding="utf-8")
        self.assertEqual(self.check(source), [])
        self.assertFalse(self.report_path.exists())

    def test_reviewed_related_links_can_be_added_removed_and_reordered_silently(self):
        self.allow_known_links()
        one = self.known_link()
        two = self.known_link("https://example.go.jp/unrelated-2", "別の施設案内です。")
        for links in ("", one, one + two, two + one, two, ""):
            with self.subTest(links=links):
                self.assertEqual(self.check(self.html("<p>家賃の上限は5万円です。</p>", links)), [])
                self.assertFalse(self.report_path.exists())

    def test_reviewed_related_list_items_are_silent(self):
        self.allow_known_links()
        one = "<li>" + self.known_link() + "</li>"
        two = "<li>" + self.known_link("https://example.go.jp/unrelated-2", "別の施設案内です。") + "</li>"
        for links in ("", one, one + two, two + one, two, ""):
            with self.subTest(links=links):
                self.assertEqual(self.check(self.html("<p>家賃の上限は5万円です。</p>", "<ul>" + links + "</ul>")), [])
                self.assertFalse(self.report_path.exists())

    def test_unknown_related_link_is_not_suppressed(self):
        self.allow_known_links()
        self.assertEqual(self.check(self.html("<p>申請を受け付けています。</p>")), [])
        changed = self.changed(self.check(self.html("<p>申請を受け付けています。</p>",
                               '<a href="/new-rules">申請条件の変更について</a>')))
        self.assertTrue(changed["added"])
        self.assertIn("申請条件", self.report_path.read_text(encoding="utf-8"))

    def test_reviewed_related_label_requires_full_match(self):
        self.allow_known_links()
        source = "<p>申請を受け付けています。</p>"
        self.check(self.html(source, self.known_link()))
        changed = self.changed(self.check(self.html(source, self.known_link(
            text=self.KNOWN_TEXT + " 申請の条件も変わります。"))))
        self.assertTrue(changed["added"])

    def test_reviewed_label_with_new_url_is_not_suppressed(self):
        self.allow_known_links()
        source = "<p>申請を受け付けています。</p>"
        self.check(self.html(source, self.known_link()))
        self.changed(self.check(self.html(source, self.known_link(href="https://example.go.jp/new-rules"))))

    def test_unknown_peripheral_text_addition_and_removal_are_reported(self):
        self.allow_known_links()
        source = "<p>申請を受け付けています。</p>"
        self.check(self.html(source))
        self.changed(self.check(self.html(source, "<p>来月から受付を終了します。</p>")), "added")
        self.changed(self.check(self.html(source)), "removed")

    def test_body_change_is_reported_alongside_suppressed_related_link(self):
        self.allow_known_links()
        self.check(self.html("<p>上限は5万円です。</p>"))
        changed = self.changed(self.check(self.html("<p>上限は6万円です。</p>", self.known_link())), "modified")
        self.assertIn("上限は6万円です。", changed["added"])

    def test_addition_has_separate_counts(self):
        self.check(self.html("<p>申請できます。</p>"))
        changed = self.changed(self.check(self.html("<p>申請できます。</p><p>窓口は市役所です。</p>")), "added")
        self.assertEqual(changed["added_count"], 1)
        self.assertEqual(changed["removed"], 0)

    def test_deletion_reports_count_and_location_without_claiming_reorder(self):
        self.check(self.html("<h2>申請の条件</h2><p>市内に住む方が対象です。</p><p>所得制限があります。</p>"))
        changed = self.changed(self.check(self.html("<h2>申請の条件</h2><p>市内に住む方が対象です。</p>")), "removed")
        self.assertEqual(changed["added_count"], 0)
        self.assertEqual(changed["removed"], 1)
        self.assertTrue(changed["removed_details"])
        report = self.report_path.read_text(encoding="utf-8")
        self.assertIn("削除", report)
        self.assertNotIn("削除または並べ替え", report)

    def test_replacement_reports_both_added_and_removed_counts(self):
        self.check(self.html("<p>申請は市役所で行います。</p>"))
        changed = self.changed(self.check(self.html("<p>申請は福祉事務所で行います。</p>")), "modified")
        self.assertEqual((changed["added_count"], changed["removed"]), (1, 1))

    def test_pure_reordering_is_reported_with_no_addition_or_deletion(self):
        self.check(self.html("<p>まず窓口で相談してください。</p><p>次に書類を提出してください。</p>"))
        changed = self.changed(self.check(self.html("<p>次に書類を提出してください。</p><p>まず窓口で相談してください。</p>")), "reordered")
        self.assertEqual((changed["added_count"], changed["removed"]), (0, 0))
        self.assertIn("並べ替え", self.report_path.read_text(encoding="utf-8"))

    def test_duplicate_line_counts_are_preserved(self):
        one = "<p>同居する方も申請できます。</p>"
        self.check(self.html(one + one))
        removed = self.changed(self.check(self.html(one)), "removed")
        self.assertEqual((removed["added_count"], removed["removed"]), (0, 1))
        added = self.changed(self.check(self.html(one + one)), "added")
        self.assertEqual((added["added_count"], added["removed"]), (1, 0))

    def test_phone_number_and_tel_target_changes_are_detected(self):
        for old, new in (
            ("<p>窓口 03-1234-5678</p>", "<p>窓口 03-1234-5679</p>"),
            ('<p><a href="tel:0312345678">窓口に電話する</a></p>',
             '<p><a href="tel:0312345679">窓口に電話する</a></p>'),
        ):
            with self.subTest(old=old):
                self.state_path.unlink(missing_ok=True)
                self.check(self.html(old))
                self.changed(self.check(self.html(new)), "modified")

    def test_single_digit_and_numeric_table_cells_survive_legacy_ignore(self):
        self.cfg["ignore"] = [r"^\d+$"]
        for old, new in (
            ("<p>申請回数</p><p>1</p>", "<p>申請回数</p><p>2</p>"),
            ("<table><tr><th>上限額</th><td>50000</td></tr></table>",
             "<table><tr><th>上限額</th><td>60000</td></tr></table>"),
        ):
            with self.subTest(old=old):
                self.state_path.unlink(missing_ok=True)
                self.check(self.html(old))
                self.changed(self.check(self.html(new)), "modified")

    def test_non_numeric_eligibility_change_is_detected(self):
        self.check(self.html("<p>学生も対象になります。</p>"))
        changed = self.changed(self.check(self.html("<p>学生は対象になりません。</p>")), "modified")
        self.assertIn("学生は対象になりません。", changed["added"])

    def test_body_link_destination_change_is_detected_with_same_label(self):
        self.check(self.html('<p><a href="/rules-v1.pdf">申請の手引き</a></p>'))
        self.changed(self.check(self.html('<p><a href="/rules-v2.pdf">申請の手引き</a></p>')), "modified")

    def test_inline_markup_width_and_whitespace_only_changes_are_silent(self):
        self.check(self.html("<p>家賃の上限は ５万円 です。</p>"))
        self.assertEqual(self.check(self.html("<p>家賃の上限は\n<strong>5万円</strong>   です。</p>")), [])

    def test_default_document_scope_keeps_footer_contact_information(self):
        self.cfg["pages"][0].pop("content_selectors")
        self.check(self.html("<p>申請できます。</p>", outside="<footer>電話 03-1234-5678</footer>"))
        self.changed(self.check(self.html("<p>申請できます。</p>", outside="<footer>電話 03-1234-5679</footer>")), "modified")

    def test_missing_duplicate_and_empty_content_selectors_preserve_baseline(self):
        self.check(self.html("<p>上限は5万円です。</p>"))
        for broken in (
            '<html><body><main id="renamed"><p>上限は5万円です。</p></main></body></html>',
            '<html><body><main id="main"><p>本文です。</p></main><main id="main"><p>別の本文です。</p></main></body></html>',
            '<html><body><main id="main"></main></body></html>',
        ):
            with self.subTest(broken=broken):
                self.review_preserves(broken)
        # 明示的な基準承認でも、抽出に失敗したページは採用しない。
        self.review_preserves(broken, accept_baselines=[self.URL])

    def test_missing_required_text_preserves_last_good_baseline(self):
        self.cfg["pages"][0]["required_text"] = ["住居確保給付金"]
        self.check(self.html("<h1>住居確保給付金</h1><p>申請を受け付けています。</p>"))
        self.review_preserves(self.html("<h1>ただいまメンテナンス中です</h1><p>後でお試しください。</p>"))

    def test_severe_body_shrink_preserves_last_good_baseline(self):
        long_text = "この文章は監視の欠落を確認するための架空の案内です。" * 15
        self.check(self.html("<p>" + long_text + "</p>"))
        self.review_preserves(self.html("<p>一部しか読み込めていません。</p>"))

    def test_layout_change_requires_review_before_replacing_baseline(self):
        source = self.html("<p>家賃の上限は5万円です。</p>")
        self.check(source)
        changed = source.replace('<main id="main">', '<section id="main">').replace("</main>", "</section>")
        self.review_preserves(changed)

    def test_fetch_failure_preserves_baseline_and_recovery_clears_error(self):
        source = self.html("<p>申請できます。</p>")
        self.check(source)
        previous = deepcopy(self.state()["snapshot"])
        failed = self.check(OSError("一時的な取得失敗"))
        self.assertEqual([item["type"] for item in failed], ["unreachable"])
        self.assertEqual(self.state()["snapshot"], previous)
        self.assertIn("unreachable_since", self.state())
        self.assertIn("error", self.state())
        self.assertEqual(self.check(source), [])
        self.assertNotIn("unreachable_since", self.state())
        self.assertNotIn("error", self.state())

    def test_empty_html_response_preserves_baseline(self):
        self.check(self.html("<p>申請できます。</p>"))
        self.review_preserves(b"")

    def test_pdf_binary_changes_are_not_misreported_as_deletions(self):
        headers = {"Content-Type": "application/pdf"}
        self.cfg["pages"][0] = {"url": self.URL + "/guide.pdf", "what": "架空のPDF"}
        self.assertEqual(self.check(b"%PDF-1.4\noriginal bytes\n%%EOF", headers), [])
        changed = self.changed(self.check(b"%PDF-1.4\nreplaced bytes\n%%EOF", headers), "pdf_binary")
        self.assertEqual(changed["added"], [])
        report = self.report_path.read_text(encoding="utf-8")
        self.assertIn("PDF", report)
        self.assertNotIn("削除または並べ替え", report)

    def test_pdf_query_url_and_magic_with_binary_content_type(self):
        self.cfg["pages"][0] = {"url": self.URL + "/guide.pdf?revision=2", "what": "架空のPDF"}
        headers = {"Content-Type": "application/octet-stream"}
        self.assertEqual(self.check(b"%PDF-1.4\nfirst version\n%%EOF", headers), [])
        self.changed(self.check(b"%PDF-1.4\nsecond version\n%%EOF", headers), "pdf_binary")

    def test_invalid_pdf_responses_preserve_last_good_binary(self):
        self.cfg["pages"][0] = {"url": self.URL + "/guide.pdf", "what": "架空のPDF"}
        self.check(b"%PDF-1.4\noriginal bytes\n%%EOF", {"Content-Type": "application/pdf"})
        for body, headers in (
            (b"<html><body>Error</body></html>", {"Content-Type": "application/pdf"}),
            (b"<html><body>Error</body></html>", {"Content-Type": "text/html"}),
            (b"%PDF-1.4\ntruncated bytes", {"Content-Type": "application/pdf"}),
        ):
            with self.subTest(body=body, headers=headers):
                self.review_preserves(body, headers=headers)

    def test_html_to_pdf_format_change_requires_review(self):
        self.check(self.html("<p>申請できます。</p>"))
        self.review_preserves(b"%PDF-1.4\nreplacement bytes\n%%EOF", headers={"Content-Type": "application/pdf"})

    def legacy_state(self, source):
        """旧 watch.py（2026-11-25 まで）と同じ計算で作った旧状態。"""
        walker = lib._Walker()
        walker.feed(source)
        lines = [t for t in (lib.clean(x["text"]) for x in walker.tokens)
                 if len(t) >= 2 and not any(re.search(p, t) for p in ("閲覧数", "アクセス数", "ページ番号", r"^\d+$"))]
        return {"digest": hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest(),
                "lines": [hashlib.sha1(t.encode("utf-8")).hexdigest()[:10] for t in lines],
                "first_seen": "2026-11-23T09:00:00+09:00"}

    def test_legacy_state_changed_since_last_check_is_reported_with_new_lines(self):
        lib.save_json(self.state_path, {"pages": {self.URL: self.legacy_state(
            self.html("<p>申請できます。</p>"))}})
        source = self.html("<p>申請できます。</p><p>上限額は月5万円です。</p>")
        item = self.changed(self.check(source), "legacy")
        self.assertEqual(item["added"], ["上限額は月5万円です。"])
        self.assertIn("上限額は月5万円です。", self.report_path.read_text(encoding="utf-8"))
        self.assertEqual(self.state()["first_seen"], "2026-11-23T09:00:00+09:00")
        self.assertEqual(self.state()["snapshot"]["version"], 2)
        self.assertNotIn("lines", self.state())
        self.assertEqual(self.check(source), [])

    def test_legacy_state_unchanged_since_last_check_migrates_silently(self):
        source = self.html("<p>申請できます。</p>", outside="<footer><a href='/x'>サイトマップ</a></footer>")
        lib.save_json(self.state_path, {"pages": {self.URL: self.legacy_state(source)}})
        self.assertEqual(self.check(source), [])
        self.assertFalse(self.report_path.exists())
        self.assertEqual(self.state()["snapshot"]["version"], 2)
        self.assertNotIn("digest", self.state())
        # 移行後は新方式で、旧方式が見ていなかったリンク先の変更も知らせる。
        self.changed(self.check(source.replace("/x", "/y")))

    def test_legacy_state_removed_line_only_is_reported(self):
        lib.save_json(self.state_path, {"pages": {self.URL: self.legacy_state(
            self.html("<p>申請できます。</p><p>窓口は区役所です。</p>"))}})
        item = self.changed(self.check(self.html("<p>申請できます。</p>")), "legacy")
        self.assertEqual((item["added"], item["removed"]), ([], 1))

    def test_unparseable_legacy_hash_state_migrates_once_with_explicit_notice(self):
        lib.save_json(self.state_path, {"pages": {self.URL: {
            "digest": "a" * 64, "first_seen": "2026-11-23T09:00:00+09:00",
        }}})
        source = self.html("<p>申請できます。</p>")
        changes = self.check(source)
        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0]["type"], "review")
        self.assertEqual(changes[0]["reason"], "baseline_migration")
        self.assertEqual(self.state()["first_seen"], "2026-11-23T09:00:00+09:00")
        self.assertEqual(self.state()["snapshot"]["version"], 2)
        self.assertEqual(self.check(source), [])

    def test_generated_ids_around_main_do_not_count_as_layout_change(self):
        # 東京都のページは取得のたびに祖先の id（fragment-<UUID>）が変わる（2026-11-25 実測）。
        self.cfg["pages"][0].pop("content_selectors")
        page = ('<!doctype html><html><body><div id="fragment-{}"><main id="main">'
                '<p>申請は区市町村の社会福祉協議会です。</p></main></div></body></html>')
        self.check(page.format("065c5cbe-8316-3a88-8101-ae2979c162a8"))
        self.assertEqual(self.check(page.format("61ee7d48-307c-9fac-6857-a4ee5f018112")), [])
        # 意味のある構造の変化（main の外側が別の要素になる）は引き続き確認に回す。
        moved = page.format("61ee7d48-307c-9fac-6857-a4ee5f018112").replace('<div id="fragment', '<section id="fragment').replace("</div></body>", "</section></body>")
        self.assertEqual(self.check(moved)[0]["reason"], "layout_changed")

    def test_report_stays_under_issue_body_limit_and_names_every_page(self):
        changes = [{"type": "changed", "change": "modified", "url": f"https://example.go.jp/{i}",
                    "what": f"架空の出典{i}", "added_count": 15, "removed": 15, "zones": ["body"],
                    "added": ["あ" * 120] * 15,
                    "removed_details": [{"position": 1, "section": "い" * 120, "hash": "0" * 12}] * 15}
                   for i in range(80)]
        text = watch.render(changes, self.cfg)
        self.assertLess(len(text), 65536)
        for i in range(80):
            self.assertIn(f"https://example.go.jp/{i}\n", text)

    def test_policy_change_preserves_baseline_until_explicit_acceptance(self):
        source = self.html("<p>申請できます。</p>")
        self.check(source)
        previous = deepcopy(self.state()["snapshot"])
        self.cfg["pages"][0]["required_text"] = ["申請できます"]
        changes = self.review_preserves(source)
        self.assertEqual(changes[0]["reason"], "policy_changed")
        self.check(source, accept_baselines=[self.URL])
        self.assertNotEqual(self.state()["snapshot"]["policy"], previous["policy"])
        self.assertEqual(self.check(source), [])

    def test_unknown_future_snapshot_schema_is_not_overwritten(self):
        source = self.html("<p>申請できます。</p>")
        self.check(source)
        stored = lib.load_json(self.state_path, {})
        stored["pages"][self.URL]["snapshot"]["version"] = 999
        lib.save_json(self.state_path, stored)
        changes = self.review_preserves(source)
        self.assertEqual(changes[0]["reason"], "unsupported_state")

    def test_state_keeps_no_source_text_and_report_quotes_are_bounded(self):
        self.check(self.html("<h2>保存してはいけない架空見出し</h2><p>最初の案内です。</p>"))
        paragraphs = [f"追加の架空案内{i:02d}です。" + "長い説明です。" * 30 for i in range(20)]
        source = "<h2>保存してはいけない架空見出し</h2><p>最初の案内です。</p>"
        source += "".join(f"<p>{line}</p>" for line in paragraphs)
        changed = self.changed(self.check(self.html(source)), "added")
        self.assertEqual(changed["added_count"], 20)
        self.assertLessEqual(len(changed["added"]), 15)
        state_text = self.state_path.read_text(encoding="utf-8")
        for raw in ("保存してはいけない架空見出し", "最初の案内です。", "追加の架空案内", "長い説明です。"):
            self.assertNotIn(raw, state_text)
        report = self.report_path.read_text(encoding="utf-8")
        quoted = [line.removeprefix("  - ") for line in report.splitlines() if line.startswith("  - ")]
        self.assertLessEqual(len(quoted), 15)
        self.assertTrue(quoted)
        self.assertTrue(all(len(line) <= 120 for line in quoted), quoted)
        self.assertNotIn(paragraphs[-1], report)

    def test_non_content_script_style_template_and_svg_changes_are_silent(self):
        before = ("<html><head><title>検索用の旧題名</title><style>.old{color:red}</style></head><body>"
                  '<main id="main"><p>申請できます。</p><script>old()</script><template>旧部品</template>'
                  "<svg><text>旧アイコン</text></svg></main></body></html>")
        self.check(before)
        after = before.replace("旧", "新").replace("old", "new").replace("red", "blue")
        self.assertEqual(self.check(after), [])

    def test_swapping_amounts_between_household_rows_is_not_a_benign_reorder(self):
        before = "<table><tr><th>単身</th><td>50000</td></tr><tr><th>二人</th><td>60000</td></tr></table>"
        after = "<table><tr><th>単身</th><td>60000</td></tr><tr><th>二人</th><td>50000</td></tr></table>"
        self.check(self.html(before))
        changed = self.changed(self.check(self.html(after)), "modified")
        self.assertGreater(changed["added_count"], 0)
        self.assertGreater(changed["removed"], 0)

    def test_ordered_list_values_change_eligibility_even_when_text_stays_same(self):
        note = "<p>第2号に該当する方は対象外です。</p>"
        before = note + '<ol><li value="1">市内に住む方</li><li value="2">学生の方</li></ol>'
        after = note + '<ol><li value="2">市内に住む方</li><li value="1">学生の方</li></ol>'
        self.check(self.html(before))
        changed = self.changed(self.check(self.html(after)), "modified")
        self.assertGreater(changed["added_count"], 0)
        self.assertGreater(changed["removed"], 0)

    def test_reviewed_peripheral_link_moved_into_body_is_reported(self):
        self.allow_known_links()
        content = "<p>申請を受け付けています。</p>"
        self.check(self.html(content, self.known_link()))
        changed = self.changed(self.check(self.html(content + self.known_link())))
        self.assertIn("body", changed["zones"])
        self.assertIn(self.KNOWN_TEXT, self.report_path.read_text(encoding="utf-8"))

    def test_missing_or_duplicate_peripheral_selector_preserves_baseline(self):
        self.allow_known_links()
        source = self.html("<p>申請できます。</p>", self.known_link())
        self.check(source)
        for broken in (
            source.replace('id="related"', 'id="renamed"'),
            source.replace("</body>", '<aside id="related"><p>別の関連情報</p></aside></body>'),
        ):
            with self.subTest(broken=broken):
                self.review_preserves(broken)

    def test_corrupt_snapshot_block_is_reviewed_and_preserved(self):
        source = self.html("<p>申請できます。</p>")
        self.check(source)
        stored = lib.load_json(self.state_path, {})
        stored["pages"][self.URL]["snapshot"]["blocks"][0]["noise"] = "yes"
        lib.save_json(self.state_path, stored)
        changes = self.review_preserves(source)
        self.assertEqual(changes[0]["type"], "review")
        self.assertEqual(changes[0]["reason"], "invalid_state")

    def test_default_scope_still_detects_main_structure_disappearance(self):
        self.cfg["pages"][0].pop("content_selectors")
        source = self.html("<p>家賃の上限は5万円です。</p>")
        self.check(source)
        for changed in (
            source.replace('<main id="main">', '<div id="main">').replace("</main>", "</div>"),
            source.replace('id="main"', 'id="renamed"'),
        ):
            with self.subTest(changed=changed):
                changes = self.review_preserves(changed)
                self.assertEqual(changes[0]["reason"], "layout_changed")

    def test_known_http_200_error_heading_is_not_hidden_by_large_navigation(self):
        self.cfg["pages"][0].pop("content_selectors")
        navigation = "<nav>" + "<p>市の施設と暮らしの各種案内はこちらです。</p>" * 80 + "</nav>"
        before = self.html("<h1>住居確保給付金</h1><p>申請を受け付けています。</p>", outside=navigation)
        self.check(before)
        for heading in ("ただいまメンテナンス中です", "Access Denied"):
            with self.subTest(heading=heading):
                error = self.html(f"<h1>{heading}</h1><p>後でお試しください。</p>", outside=navigation)
                changes = self.review_preserves(error)
                self.assertEqual(changes[0]["type"], "inspection_error")

    def test_body_image_source_and_alt_changes_are_detected(self):
        before = '<p>窓口はこちらです。<img src="/help-v1.png" alt="市役所の窓口"></p>'
        for after in (
            before.replace("/help-v1.png", "/help-v2.png"),
            before.replace("市役所の窓口", "福祉事務所の窓口"),
        ):
            with self.subTest(after=after):
                self.state_path.unlink(missing_ok=True)
                self.check(self.html(before))
                self.changed(self.check(self.html(after)), "modified")

    def test_amounts_moved_between_headings_change_their_meaning(self):
        before = "<h2>単身世帯</h2><p>5万円</p><h2>二人世帯</h2><p>6万円</p>"
        after = "<h2>単身世帯</h2><p>6万円</p><h2>二人世帯</h2><p>5万円</p>"
        self.check(self.html(before))
        changed = self.changed(self.check(self.html(after)), "modified")
        self.assertGreater(changed["added_count"], 0)
        self.assertGreater(changed["removed"], 0)


class TestPages(unittest.TestCase):
    """pages/（行動支援の試作と運営者ページ）の公開。運営者ページが仮のままなら公開しない。外部から読み込まない。"""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(ROOT / "pages", self.tmp / "pages")
        self.site = build.Site(ROOT / "data")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def fill(self):
        u = self.tmp / "pages" / "unei.html"
        u.write_text(u.read_text(encoding="utf-8").replace(build.PLACEHOLDER, "【記入済み"), encoding="utf-8")

    def test_not_copied_while_placeholder(self):
        u = self.tmp / "pages" / "unei.html"
        u.write_text(u.read_text(encoding="utf-8") + "<!-- " + build.PLACEHOLDER + "：テスト】 -->", encoding="utf-8")
        out = self.tmp / "site"
        out.mkdir()
        self.assertEqual(self.site.copy_pages(out, self.tmp / "pages"), [])
        self.assertFalse((out / "yachin").exists())
        self.assertFalse((out / "unei.html").exists())

    def test_copied_when_filled_and_no_overwrite(self):
        self.fill()
        (self.tmp / "pages" / "index.html").write_text("偽物", encoding="utf-8")
        out = self.tmp / "site"
        out.mkdir()
        (out / "index.html").write_text("生成したページ", encoding="utf-8")
        got = self.site.copy_pages(out, self.tmp / "pages")
        self.assertIn("yachin/", got)
        self.assertIn("unei.html", got)
        self.assertNotIn("index.html", got)
        self.assertEqual((out / "index.html").read_text(encoding="utf-8"), "生成したページ")
        self.assertTrue((out / "yachin" / "index.html").exists())

    def test_no_external_loads(self):
        """ページを開いただけで外のサーバーに接続するもの（フォント・スクリプト・CSS・画像）がない。"""
        bad = re.compile(r'<(?:script|link|img|iframe)[^>]+(?:src|href)="(?:https?:)?//|@import|url\((?:["\']?)(?:https?:)?//', re.I)
        files = list((ROOT / "pages").rglob("*.html")) + list((ROOT / "assets").glob("*.css"))
        self.assertTrue(files)
        for f in files:
            text = f.read_text(encoding="utf-8")
            hits = [m.group(0) for m in bad.finditer(text) if 'rel="canonical"' not in text[max(0, m.start() - 5):m.end() + 40]]
            self.assertEqual(hits, [], f.name)
        css = (ROOT / "assets" / "fonts.css").read_text(encoding="utf-8")
        for name in re.findall(r'url\("fonts/([^"]+)"\)', css):
            self.assertTrue((ROOT / "assets" / "fonts" / name).exists(), name)
        self.assertTrue((ROOT / "assets" / "fonts" / "OFL.txt").exists())

    def test_generated_pages_load_nothing_external(self):
        out = self.tmp / "site"
        self.site.build(out)
        for f in out.rglob("*.html"):
            text = f.read_text(encoding="utf-8")
            self.assertNotIn("fonts.googleapis.com", text, f.name)
            self.assertNotRegex(text, r'<script[^>]+src="https?://', f.name)

    def test_every_page_has_csp_before_scripts(self):
        """どのページにも、外への読み込み・送信を止める CSP の meta が、最初のスクリプトより前にある。"""
        out = self.tmp / "site"
        self.site.build(out)
        pages = list(out.rglob("*.html"))
        self.assertGreater(len(pages), 10)
        for f in pages:
            text = f.read_text(encoding="utf-8")
            if text.startswith("google-site-verification"):
                continue
            metas = build.CSP_META_RE.findall(text)
            self.assertEqual(len(metas), 1, f.name)
            script = text.find("<script")
            self.assertTrue(script < 0 or text.index(metas[0]) < script, f.name)
            # 'unsafe-inline' でスクリプトを許さない。ページの中のスクリプトは、その中身のハッシュだけを許す（2026-11-26 外部レビュー 10）
            policy = metas[0].split('content="')[1]
            script_src = policy.split("script-src ")[1].split(";")[0]
            self.assertNotIn("unsafe-inline", script_src, f.name)
            for h in build.script_hashes(text):
                self.assertIn(f"'sha256-{h}'", script_src, f.name)
            self.assertEqual(script_src.count("sha256-"), len(build.script_hashes(text)), f.name)
        self.assertIn("connect-src 'none'", build.CSP)
        self.assertIn("form-action 'none'", build.CSP)


class TestUnsafeLinks(unittest.TestCase):
    """情報源から来たリンクが javascript: などでも、サイトに載せない（押すとこのサイトの中でプログラムが動くため）。"""

    def test_collect_drops_non_http_and_foreign_links(self):
        feed = ('<?xml version="1.0"?><rss><channel>'
                '<item><title>給付金の申請受付を始めました</title><link>javascript:alert(1)</link></item>'
                '<item><title>給付金の申請受付を始めました2</title><link>https://evil.example/x</link></item>'
                '<item><title>給付金の申請受付を始めました3</title><link>https://www.digital.go.jp/news/ok</link></item>'
                '</channel></rss>').encode("utf-8")
        with patch.object(update, "fetch", return_value=(feed, {"Content-Type": "application/rss+xml; charset=utf-8"})):
            got = update.collect(SOURCES["digital"])
        self.assertEqual([g["url"] for g in got], ["https://www.digital.go.jp/news/ok"])
        self.assertFalse(update.allowed_link("data:text/html,x", {}))
        self.assertFalse(update.allowed_link(" JavaScript:alert(1)", {}))
        self.assertTrue(update.allowed_link("https://www.mhlw.go.jp/a", {}))

    def test_build_hides_stored_unsafe_link(self):
        it = {"publish": "auto", "excluded": False, "topics": ["money"], "url": "javascript:alert(1)"}
        self.assertFalse(build.visible(it))
        self.assertTrue(build.visible({**it, "url": "https://www.mhlw.go.jp/a"}))


if __name__ == "__main__":
    unittest.main()

class TestSearch(unittest.TestCase):
    """検索エンジン向け：正規URL・サイトマップ・Search Console の所有確認。"""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.site = build.Site(ROOT / "data")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_canonical_and_sitemap(self):
        # 確認用の設定が空のときの動きも確かめるため、ここでは空にして作る
        self.site.cfg = dict(self.site.cfg, google_site_verification="", google_site_verification_file="")
        out = self.tmp / "site"
        self.site.build(out)
        base = self.site.cfg["base_url"]
        index = (out / "index.html").read_text(encoding="utf-8")
        # トップの正規URLは index.html を付けない形
        self.assertIn(f'<link rel="canonical" href="{base}">', index)
        self.assertNotIn("noindex", index)
        sm = (out / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn(f"<loc>{base}</loc>", sm)
        self.assertNotIn("index.html</loc>", sm)
        # サイトマップの URL はすべて公開先の下で、各ページの canonical と一致する
        locs = re.findall(r"<loc>([^<]+)</loc>", sm)
        self.assertTrue(locs)
        for loc in locs:
            self.assertTrue(loc.startswith(base), loc)
            rel = loc[len(base):]
            f = out / (rel + "index.html" if rel == "" or rel.endswith("/") else rel)
            self.assertIn(f'<link rel="canonical" href="{loc}">', f.read_text(encoding="utf-8"), rel)
        # lastmod は日付の形だけ。毎回の生成日を一律に付けない
        for m in re.findall(r"<lastmod>([^<]+)</lastmod>", sm):
            self.assertRegex(m, r"^\d{4}-\d{2}-\d{2}$")
        self.assertIn(f"<loc>{base}yachin/</loc></url>", sm)
        # 確認用の設定が空なら、確認タグもファイルも出さない
        self.assertNotIn("google-site-verification", index)
        self.assertEqual(list(out.glob("google*.html")), [])

    def test_configured_verification_is_valid(self):
        # いま config/site.json に書いてある値で build が通り、トップにタグが出る
        token = self.site.cfg.get("google_site_verification", "")
        if token:
            out = self.tmp / "site"
            self.site.build(out)
            self.assertIn(f'<meta name="google-site-verification" content="{token}">', (out / "index.html").read_text(encoding="utf-8"))

    def test_verification_meta_and_file(self):
        self.site.cfg = dict(self.site.cfg, google_site_verification="abcDEF_123-xyz456",
                             google_site_verification_file="google0123456789abcdef.html")
        out = self.tmp / "site"
        self.site.build(out)
        index = (out / "index.html").read_text(encoding="utf-8")
        self.assertIn('<meta name="google-site-verification" content="abcDEF_123-xyz456">', index)
        v = out / "google0123456789abcdef.html"
        self.assertEqual(v.read_text(encoding="utf-8"), "google-site-verification: google0123456789abcdef.html")
        self.assertNotIn("google0123456789abcdef", (out / "sitemap.xml").read_text(encoding="utf-8"))

    def test_verification_rejects_whole_tag(self):
        # タグを丸ごと貼ったなど、形が違うときは黙って壊れたページを出さずに止まる
        self.site.cfg = dict(self.site.cfg, google_site_verification='<meta name="google-site-verification" content="x">')
        with self.assertRaises(ValueError):
            self.site.build(self.tmp / "site")
        self.site.cfg = dict(self.site.cfg, google_site_verification="", google_site_verification_file="../evil.html")
        with self.assertRaises(ValueError):
            self.site.build(self.tmp / "site2")


    def test_guides_near_top_of_index(self):
        # 家賃編と支える人へのページは、新着の一覧より前（分野ボタンより上）からもリンクする
        out = self.tmp / "site"
        self.site.build(out)
        index = (out / "index.html").read_text(encoding="utf-8")
        base = self.site.cfg["base_url"]
        g = index.index('id="guides-h"')
        self.assertLess(g, index.index('id="news"'))
        for path in ("yachin/", "sasaeru/"):
            self.assertIn(f'href="{base}{path}"', index[g:index.index("</section>", g)])

    def test_home_shows_latest_news_and_links_to_full_list(self):
        """2026-12-02：トップは3つの入口のあとに直近の数件（HOME_NEWS）だけ。すべては news.html。
        日付は掲載日と分かるように書き、見出しは公式のまま（省略しない）。分野の「すべて」は一覧へ。"""
        import re
        out = self.tmp / "site"
        self.site.build(out)
        index = (out / "index.html").read_text(encoding="utf-8")
        news = (out / "news.html").read_text(encoding="utf-8")
        self.assertLessEqual(index.count('<li class="card'), self.site.HOME_NEWS)
        self.assertGreater(news.count('<li class="card'), 0)
        self.assertIn('<a class="btn" href="news.html">新着をすべて見る', index)
        self.assertLess(index.index('id="guides-h"'), index.index('id="news"'))
        self.assertIn('id="help"', index)  # メニューの「困ったときの相談先」（#help）の行き先はトップに残す
        for it in self.site.useful[: self.site.HOME_NEWS]:
            self.assertIn(">" + build.e(it["title"]) + "</a>", index)
        self.assertRegex(index, r'<h2 class="day">[^<]+ 掲載</h2>')
        self.assertIn('class="chip" href="news.html" aria-current="page">すべて', news)
        topic = sorted((out / "t").glob("*.html"))[0].read_text(encoding="utf-8")
        self.assertIn('class="chip" href="../news.html">すべて', topic)
        sm = (out / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn("news.html</loc>", sm)
        self.assertNotRegex(index + news, r"text-overflow|line-clamp")

    def test_site_menu_on_every_page(self):
        # 看板の右上の「メニュー」が全ページにあり、行き先がすべて実在し、今のページに印が付く
        import re
        out = self.tmp / "site"
        self.site.build(out)
        pages = sorted(out.rglob("*.html"))
        self.assertGreater(len(pages), 15)
        for f in pages:
            text = f.read_text(encoding="utf-8")
            rel = f.relative_to(out).as_posix()
            self.assertEqual(text.count("data-site-menu"), 1, rel)
            self.assertNotIn("<!--site-menu-->", text, rel)
            # 名前とメニューの行は看板の外（ページ全体の中）に置く。看板の中にあると、上に出たままにできない
            bar = text.index('<div class="brandrow topbar">')
            # 2026-12-03：新着の一覧などは、緑の帯（看板）だけの空の header をやめた（第3版のデザイン試作の形）。header がある所だけ順を確かめる
            if '<header class="hero' in text:
                self.assertLess(bar, text.index('<header class="hero'), rel)
            self.assertIn('assets/menu.css">', text, rel)
            self.assertIn('assets/menu.js" defer></script>', text, rel)
            nav = text[text.index('<nav class="site-menu"'):text.index("</nav>", text.index('<nav class="site-menu"'))]
            hrefs = re.findall(r'href="([^"]+)"', nav)
            self.assertEqual(len(hrefs), sum(len(items) for _, items in build.SITE_MENU), rel)
            for h in hrefs:
                path = h.split("#")[0]
                target = (f.parent / path) if path else f
                if target.is_dir():
                    target = target / "index.html"
                self.assertTrue(target.exists(), f"{rel} のメニューの {h} が見つからない")
        y = (out / "yachin" / "index.html").read_text(encoding="utf-8")
        self.assertIn('aria-current="page">家賃が払えない', y)
        d = (out / "sasaeru" / "denwa" / "index.html").read_text(encoding="utf-8")
        self.assertIn('aria-current="true">家族・友人を支えたい', d)
        top = (out / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="#help"', top[top.index('<nav class="site-menu"'):])
        # 家賃編の本文を書き込むスクリプトが、メニューのスクリプトを取り違えない（本文のプログラムが先に残る）
        self.assertIn('<script src="../assets/menu.js" defer></script>', y)

    @unittest.skipUnless(shutil.which("node"), "node がない環境では家賃編の本文の書き込みを確かめない")
    def test_yachin_body_readable_without_script(self):
        # 家賃編の大事な本文（今日やること・手順・制度の候補）が、プログラムを動かさなくても HTML に入っている
        out = self.tmp / "site"
        self.site.build(out)
        y = (out / "yachin" / "index.html").read_text(encoding="utf-8")
        src = (ROOT / "pages" / "yachin" / "index.html").read_text(encoding="utf-8")
        self.assertIn('<div id="firstOut" class="stack" aria-live="polite"></div>', src)  # 正本は書き換えない
        # 今日やること：やること（#firstOut）→ 市区町村の欄 → 電話で言う文（#firstSay）の順（2026-11-28 外部レビュー 2）
        first = y[y.index('id="firstOut"'):y.index('id="plan"')]
        self.assertIn("自立相談支援機関", first)
        self.assertIn("家賃のことで相談したくて電話しました", first)
        self.assertLess(y.index('id="city"'), y.index("家賃のことで相談したくて電話しました"))
        self.assertNotIn("閉まっている時間", first)  # 開いた時刻で変わる文は固定しない
        plan = y[y.index('id="planOut"'):y.index('id="candidates"')]
        self.assertIn("持ち物をそろえる", plan)
        self.assertIn("住居確保給付金", y[y.index('id="candOut"'):y.index('id="exclOut"')])
        self.assertIn("<li>", y[y.index('id="srcList"'):])

    def test_yachin_prerender_failure_keeps_page(self):
        # 書き込みに失敗しても、元の家賃編をそのまま公開する（公開は止めない）
        old = build.PRERENDER
        try:
            build.PRERENDER = self.tmp / "missing.cjs"
            text = "<html><body><div id=\"firstOut\"></div></body></html>"
            self.assertEqual(build.prerender_yachin(text), text)
        finally:
            build.PRERENDER = old


class TestReviewRegression(unittest.TestCase):
    def test_medical_headline_is_findable_in_health(self):
        result = lib.classify('OTC類似薬の保険給付の在り方の見直しについて', RULES)
        self.assertIn('health', result['topics'])

    def test_fetch_time_does_not_advance_on_failed_attempt(self):
        site = build.Site(ROOT / 'data')
        site.store['updated'] = '2030-01-01T00:00:00+09:00'
        site.fresh = '2026-11-13T07:00:00+09:00'
        self.assertIn('2026年11月13日', site.updated_text())
        self.assertNotIn('2030', site.footer(0))

    def test_statistics_not_declared_undecided(self):
        site = build.Site(ROOT / 'data')
        self.assertNotIn('まだ決まっていないことで', site.page_talk())
        self.assertIn('調査結果', site.page_talk())

    def test_current_broad_notice_policy_preserved(self):
        self.assertNotIn('useful_kinds', RULES)


class TestSurvey(unittest.TestCase):
    """感想のアンケート。設定が空なら何も出さず、設定があれば押した人だけが外部のフォームを開く形で出す。"""

    FORM = "https://docs.google.com/forms/d/e/1FAIpQLSdTEST_form-ID/viewform"

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.site = build.Site(ROOT / "data")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def configure(self, **kw):
        sv = dict(self.site.cfg.get("survey") or {}, url=self.FORM, page_entry="entry.1234567")
        sv.update(kw)
        self.site.cfg = dict(self.site.cfg, survey=sv)

    def read(self, out, rel):
        return (out / rel).read_text(encoding="utf-8")

    def test_markers_exist_in_pages(self):
        # 目印が消えると、設定してもアンケートが出なくなる
        self.assertIn("<!--survey:yachin-->", (ROOT / "pages" / "yachin" / "index.html").read_text(encoding="utf-8"))
        self.assertIn("<!--survey:unei-->", (ROOT / "pages" / "unei.html").read_text(encoding="utf-8"))
        for f in (ROOT / "pages" / "sasaeru").rglob("index.html"):
            self.assertIn("<!--survey:sasaeru-->", f.read_text(encoding="utf-8"), f)

    def test_nothing_shown_when_not_configured(self):
        self.site.cfg = dict(self.site.cfg, survey=dict(self.site.cfg.get("survey") or {}, url=""))
        out = self.tmp / "site"
        self.site.build(out)
        for f in out.rglob("*.html"):
            text = f.read_text(encoding="utf-8")
            self.assertNotIn("<!--survey", text, f.name)
            self.assertNotIn("アンケートに答える", text, f.name)
            self.assertNotIn("docs.google.com/forms", text, f.name)

    def test_shown_with_disclosure_when_configured(self):
        self.configure()
        out = self.tmp / "site"
        self.site.build(out)
        yachin = self.read(out, "yachin/index.html")
        prefill = self.FORM + "?usp=pp_url&amp;entry.1234567=" + build.quote("家賃が払えないとき（家賃編）")
        self.assertIn(f'href="{prefill}" target="_blank" rel="noopener"', yachin)
        self.assertNotIn("<!--survey", yachin)
        # 押す前に、何が送られて何が送られないかを書いている
        self.assertIn("このページで選んだ内容やメモは送られません", yachin)
        self.assertIn('href="../unei.html#kansou"', yachin)
        # 事前入力でページの種類が開いた時点で伝わることを、リンクのそばに書く（2026-11-26 外部レビュー 8）
        self.assertIn("このページの種類（「家賃が払えないとき（家賃編）」）がアドレスの一部として", yachin)
        # 案内はフッターの前、支える人への案内のあと（緊急の案内の途中に割り込まない）
        self.assertLess(yachin.index("隣で支える人へ"), yachin.index("survey-h"))
        self.assertLess(yachin.index("survey-h"), yachin.index("<footer>"))
        # 支える人のページ：本文のあと、フッターの前。緊急の案内より後ろ
        for rel in ("sasaeru/index.html", "sasaeru/denwa/index.html"):
            text = self.read(out, rel)
            self.assertNotIn("<!--survey", text)
            self.assertLess(text.index("今夜泊まる場所がない"), text.index("survey-h"))
            self.assertLess(text.index("survey-h"), text.index("<footer"))
            self.assertIn("unei.html#kansou", text)
        unei = self.read(out, "unei.html")
        self.assertIn('<h2 id="kansou">', unei)
        self.assertIn("メールアドレスは集めない", unei)
        self.assertIn("返事ができません", unei)
        index = self.read(out, "index.html")
        self.assertIn(build.quote("支援の新着"), index)
        self.assertIn('href="unei.html#kansou"', index)
        self.assertIn('href="../unei.html#kansou"', next((out / "t").glob("*.html")).read_text(encoding="utf-8"))
        self.assertIn("unei.html#kansou", self.read(out, "about.html"))
        # ページを開いただけでフォームに接続するもの（埋め込み）は出さない
        for f in out.rglob("*.html"):
            self.assertNotRegex(f.read_text(encoding="utf-8"), r"<iframe", f.name)

    def test_without_page_entry_links_plain_form(self):
        self.configure(page_entry="")
        out = self.tmp / "site"
        self.site.build(out)
        self.assertIn(f'href="{self.FORM}" target="_blank"', self.read(out, "yachin/index.html"))
        self.assertNotIn("このページの種類", self.read(out, "yachin/index.html"))

    def test_public_config_has_only_the_plain_form_link_on_all_survey_pages(self):
        # 模擬フォームに差し替えず、実際の公開設定で生成して確かめる。
        survey = self.site.cfg["survey"]
        self.assertEqual(survey.get("page_entry"), "")
        url = survey["url"]
        self.assertRegex(url, r"\Ahttps://docs\.google\.com/forms/d/e/[A-Za-z0-9_-]+/viewform\Z")
        out = self.tmp / "site"
        self.site.build(out)

        # 主要ページを明示し、各場面・分野別ページも漏らさない。「そのほか」は掲載があるときに生成される。
        expected = {
            "index.html", "about.html", "talk.html", "unei.html",
            "yachin/index.html", "shitsugyo/index.html", "seikatsuhi/index.html", "sasaeru/index.html",
        }
        expected.update((p.relative_to(ROOT / "pages")).as_posix()
                        for p in (ROOT / "pages" / "sasaeru").rglob("index.html"))
        expected.update(f"t/{slug}.html" for slug in self.site.topics)
        if self.site.other:
            expected.add("other.html")

        class FormLinks(HTMLParser):
            def __init__(self):
                super().__init__()
                self.hrefs = []

            def handle_starttag(self, tag, attrs):
                if tag != "a":
                    return
                attrs = dict(attrs)
                href = attrs.get("href") or ""
                parts = urlsplit(href)
                if (parts.hostname == "forms.gle"
                        or (parts.hostname == "docs.google.com" and parts.path.startswith("/forms/"))
                        or "survey-link" in (attrs.get("class") or "").split()):
                    self.hrefs.append(href)

        seen = set()
        for page in sorted(out.rglob("*.html")):
            rel = page.relative_to(out).as_posix()
            parser = FormLinks()
            parser.feed(self.read(out, rel))
            parser.close()
            with self.subTest(page=rel):
                if rel in expected:
                    self.assertEqual(parser.hrefs, [url])
                # 将来リンクが別のHTMLに追加された場合にも、見つけたリンクを全部確認する。
                for href in parser.hrefs:
                    self.assertEqual(href, url)
            seen.add(rel)
        self.assertFalse(expected - seen, f"公開用HTMLがない: {sorted(expected - seen)}")
        operator = self.read(out, "unei.html")
        self.assertIn("何も選ばれていない状態で開きます", operator)
        self.assertIn("どのページを使ったかは、答える人が自分で答えます", operator)
        self.assertNotIn("最初から選んだ状態で開きます", operator)

    def test_rejects_bad_settings(self):
        for bad in ("javascript:alert(1)", "http://docs.google.com/forms/x", 'https://x.example/"><script>', "<iframe src=x>"):
            self.configure(url=bad)
            with self.assertRaises(ValueError, msg=bad):
                self.site.build(self.tmp / "bad")
        self.configure(page_entry="entry.1&x=1")
        with self.assertRaises(ValueError):
            self.site.build(self.tmp / "bad2")


class TestEventKind(unittest.TestCase):
    """行事・広報（コンクール・表彰式・イベントなど）は「そのほかのお知らせ」に分ける（2026-11-21 コタローさんの判断）。支援の案内は分けない。"""

    def test_event_titles(self):
        rules = json.loads((ROOT / "config" / "rules.json").read_text(encoding="utf-8"))
        for t in ("「第８回 ハローワーク業務改善コンクール」を開催します", "「第1回 保育の魅力フォトコンテスト」を開催します",
                  "世界エイズデーに向けた普及啓発イベントを実施します"):
            self.assertEqual(lib.classify(t, rules)["kind"], "event", t)
        for t in ("住居確保給付金の支給要件の見直しについて", "生活困窮者の相談窓口のご案内", "求職者支援訓練の受講者を募集します"):
            self.assertNotEqual(lib.classify(t, rules)["kind"], "event", t)
        self.assertEqual({k["id"]: k.get("group") for k in rules["kinds"]}["event"], "other")
        # サポステは仕事の分野にも出す
        self.assertIn("work", lib.classify("「地域若者サポートステーション（サポステ）」 特設サイトをリニューアルしました", rules)["topics"])


class TestReportKind(unittest.TestCase):
    """終わった行事の報告・広報は「そのほかのお知らせ」に分ける（2026-12-06 コタローさんの了承：新着の分け方を進めてよい）。
    役立つお知らせを誤って外すほうが害が大きいので、ほかの種類の言葉がある見出しはそちらを優先する。"""

    def setUp(self):
        self.rules = json.loads((ROOT / "config" / "rules.json").read_text(encoding="utf-8"))

    def kind(self, t):
        return lib.classify(t, self.rules)["kind"]

    def test_reports_and_pr_go_to_other(self):
        # 2026-12-06 の本番データで「暮らしに役立つお知らせ」に出ていた例
        for t in ("熊本でラウンドテーブルを開催しました", "こどもまんなか社会実現プラットフォーム事業のチーム活動情報を掲載しました"):
            self.assertEqual(self.kind(t), "report", t)
        for t in ("広報資料に「スマートフォンのマイナンバーカード」に関するポスターを掲載しました",
                  "人事労務マガジン 特集第250号　12月は「職場のハラスメント撲滅月間」他"):
            self.assertEqual(self.kind(t), "pr", t)
        groups = {k["id"]: k.get("group") for k in self.rules["kinds"]}
        self.assertEqual(groups["report"], "other")
        self.assertEqual(groups["pr"], "other")

    def test_useful_words_win(self):
        # 相談・募集・申請・制度の変更の言葉があれば、終わった報告の言葉があっても役立つ側に残す
        self.assertEqual(self.kind("ひとり親家庭のための相談会を開催しました"), "consult")
        self.assertEqual(self.kind("求職者支援訓練の受講者募集説明会を開催しました"), "apply")
        self.assertEqual(self.kind("児童扶養手当のオンライン申請の受付を開始しました"), "apply")
        self.assertEqual(self.kind("生活困窮者向けの電話相談を実施しました"), "consult")
        # 会議の開催は今までどおり「国で話し合っていること」
        self.assertEqual(self.kind("第１５回特定技能制度及び育成就労制度の基本方針及び分野別運用方針に関する有識者会議を開催しました。"), "discussion")
        # これからの行事の案内や、手当の案内は報告にしない
        self.assertNotIn(self.kind("「年金の日」・「ねんきん月間」のお知らせ"), ("report", "pr"))
        self.assertNotIn(self.kind("生活オリエンテーション動画（ショート版）を配信しています！"), ("report", "pr"))
        # 新しい2種類は、ほかのどの種類よりも後ろに置く（最初に当てはまった種類になるため）
        ids = [k["id"] for k in self.rules["kinds"]]
        self.assertEqual(ids[-2:], ["report", "pr"])


class TestSasaeru(unittest.TestCase):
    """支える人向けの場面別ページ（pages/sasaeru/）。生成元と一致し、検索向けの項目と出典があり、使わない言葉がない。"""

    def setUp(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import make_sasaeru
        self.m = make_sasaeru
        self.pages = make_sasaeru.render()

    def test_files_match_generator(self):
        for rel, text in self.pages.items():
            f = ROOT / "pages" / "sasaeru" / rel
            self.assertEqual(f.read_text(encoding="utf-8"), text, f"{rel} が古い：python scripts/make_sasaeru.py を実行")

    def test_remote_parent_closed_office_routes(self):
        html = self.pages["oya-yachin/index.html"]
        urgent = html.split('id="kinkyu"', 1)[1].split("</div>", 1)[0]
        first_call = html.split('id="kyou"', 1)[1].split("<h2>", 1)[0]
        self.assertIn("担当の窓口が次に開く日時", first_call)
        self.assertIn('href="#kinkyu"', first_call)
        self.assertIn("次の開庁を待たずに", urgent)
        for ident in ("shokuhi", "nerubasho"):
            self.assertIn(f'href="../../seikatsuhi/#{ident}"', urgent)
            target = ROOT / "pages" / "seikatsuhi" / "index.html"
            self.assertIn(f'id="{ident}"', target.read_text(encoding="utf-8"))
        self.assertIn('href="../../sasaeru/denwa/#fuzai"', first_call)
        self.assertIn('id="fuzai"', self.pages["denwa/index.html"])

    def test_search_fields_sources_and_words(self):
        base = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["base_url"]
        for rel, text in self.pages.items():
            url = base + "sasaeru/" + rel[: -len("index.html")]
            self.assertIn(f'<link rel="canonical" href="{url}">', text)
            self.assertRegex(text, r"<title>[^<]+</title>")
            self.assertRegex(text, r'<meta name="description" content="[^"]{40,}">')
            self.assertIn("出典と確認日", text)
            for w in ("申請代行", "申請サポート", "受給できます", "noindex"):
                self.assertNotIn(w, text, rel)
            # 外のサーバーから読み込むもの（script・画像・外部CSS）を入れない。
            # ページの中のスクリプトはコピーのボタンだけ（2026-11-21）。送る・保存する仕組みは持たない
            self.assertNotRegex(text, r'<script[^>]*\bsrc=|<(img|iframe)\b')
            self.assertNotRegex(text, r'fetch\(|XMLHttpRequest|sendBeacon|localStorage|sessionStorage|document\.cookie')
            self.assertNotRegex(text, r'<link rel="stylesheet" href="https?:')
        for s in self.m.SCENES:
            for k in s["srcs"]:
                self.assertIn(k, self.m.SRC)

    def test_recheck_20261121(self):
        """再確認（2026-11-21）：退去の文に確かめていない滞納・低収入を書かない。近道は緊急の案内より前。生活保護のページは自分自身を指さない。"""
        t = self.pages["taikyo/index.html"]
        for say in re.findall(r'<div class="say"[^>]*>.*?</div>', t, re.S):
            self.assertNotIn("家賃を滞納していて", say)
            self.assertNotIn("収入が少ない", say)
        for rel, text in self.pages.items():
            if 'class="btn-row jumps"' in text:
                # 2026-12-07：緊急の案内は畳んだ行（.urgent-folds）になり、近道のボタンより上に置く
                self.assertLess(text.index('<div class="urgent-folds" id="kinkyu">'), text.index('class="btn-row jumps"'), rel)
        h = self.pages["seikatsuhogo/index.html"]
        self.assertNotIn('href="../../sasaeru/seikatsuhogo/"', h)
        self.assertIn('href="#kyou"', h)
        self.assertIn("fukusijimusyo/index.html", t)


    def test_findability_20261202(self):
        """見つけやすさの改修（2026-12-02）：緊急の案内は「どんなとき：すること」の箇条で連絡先を出したまま。
        相談前の確認は「分かる範囲で」とし、今日やることより後に置く（全部そろえるまで相談できないように読ませない）。"""
        for rel, text in self.pages.items():
            notice = text[text.index('<div class="urgent-folds"'):text.index('</div>', text.index('<div class="urgent-folds"'))]
            for must in ("soudan/sns/", "福祉事務所", "夜間や休日"):
                self.assertIn(must, notice, rel)
            # 2026-12-05 コタローさんの依頼で、110番・119番は大見出しのすぐ下（.calls、12-03）から緊急の案内の箇条へ戻した
            self.assertNotIn('class="calls"', text, rel)
            for must in ('href="tel:110"', 'href="tel:119"'):
                self.assertIn(must, notice, rel)
            # 2026-12-07 本人の指示で、押すと開く行に畳んだ（連絡先は行の中。行の文に「どんなときか」を出す）
            self.assertLess(text.index('<div class="urgent-folds"'), text.index('<main id="main"'), rel)
        t = self.pages["oya-yachin/index.html"]
        self.assertLess(t.index('id="kyou"'), t.index("分かる範囲で確認すること"))
        self.assertIn("全部そろうのを待たずに電話してかまいません", t)
        self.assertNotIn("まず、本人に聞いておくこと", t)


class TestShitsugyo(unittest.TestCase):
    """仕事を失ったときのページ（pages/shitsugyo/）。生成元と一致し、検索向けの項目と出典があり、使わない言葉がない。"""

    def setUp(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import make_shitsugyo
        self.m = make_shitsugyo
        self.pages = make_shitsugyo.render()

    def test_files_match_generator(self):
        for rel, text in self.pages.items():
            f = ROOT / "pages" / "shitsugyo" / rel
            self.assertEqual(f.read_text(encoding="utf-8"), text, f"{rel} が古い：python scripts/make_shitsugyo.py を実行")

    def test_search_fields_sources_and_words(self):
        base = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["base_url"]
        text = self.pages["index.html"]
        self.assertIn(f'<link rel="canonical" href="{base}shitsugyo/">', text)
        self.assertRegex(text, r"<title>[^<]+</title>")
        self.assertRegex(text, r'<meta name="description" content="[^"]{40,}">')
        self.assertIn("出典と確認日", text)
        self.assertIn("<!--survey:shitsugyo-->", text)
        for w in ("申請代行", "申請サポート", "受給できます", "noindex"):
            self.assertNotIn(w, text)
        self.assertNotRegex(text, r'<(script|img|iframe)[^>]+src=')
        self.assertNotRegex(text, r'<link rel="stylesheet" href="https?:')
        # 緊急の案内は本文より前、専門家の監修でないことを書いている
        self.assertLess(text.index("今夜寝る場所がない"), text.index('<main id="main"'))
        self.assertIn("専門家の監修を受けたものではありません", text)
        for _, url, checked in self.m.SRC.values():
            self.assertTrue(url.startswith("https://"))
            self.assertRegex(checked, r"^\d{4}-\d{2}-\d{2}$")


    def test_yearend_filing_and_pension_exemption_are_separate(self):
        text = self.pages["index.html"]
        pension = text.split('<h2 id="nenkin">', 1)[1].split('<h2 id="hellowork">', 1)[0]
        # 2026-12-08：過去の分の期限の説明は免除の行の中へ。期限そのものは行の2行目（開かなくても見える所）に出す
        menjo = pension.split('<details class="more" id="menjo">', 1)[1]
        summary, rest = menjo.split("</summary>", 1)
        exemptions, visible = rest.split("</div></details>", 1)
        self.assertIn("過去の分は、原則、納付期限から2年以内", summary)
        self.assertIn("翌年度の7月以降に改めて申請", exemptions)
        self.assertIn("一部免除は無効となり、未納扱い", exemptions)
        self.assertIn("その月の保険料の納付期限から2年以内", exemptions)
        self.assertIn('href="https://www.nenkin.go.jp/service/kokunen/menjo/20150402-01.html"', exemptions)
        self.assertIn("払うのが難しいときは、早めに免除を申請できます", visible)
        self.assertNotIn("2年1か月", pension)
        # 任意継続の説明（2026-12-02 から、選択肢ごとの h4 と「使える人・期限・出し方…」の dl）
        insurance = text.split('<h4 id="opt-nini">任意継続', 1)[1].split("</dl>", 1)[0]
        self.assertIn("17時15分以降に送信を完了すると翌営業日受付", insurance)
        self.assertIn("退職日を確認できる書類がまだなくても", insurance)
        self.assertIn("資格喪失記録が届いてから処理", insurance)

    def test_folding_keeps_deadlines_and_emergency_visible(self):
        """畳むのは一部の人向けの補足だけ（docs/design-standard.md の C6）。緊急の案内・期限・条件・してはいけないことは畳まない。
        2026-12-07 本人の指示で、1. 健康保険の分かれ道の説明を押すと開く行に畳んだ。期限の要点は、押せる行の文（畳んでも見える）に出す。"""
        import re
        text = self.pages["index.html"]
        main = text[text.index('<main id="main"'):text.index("</main>")]
        bodies = more_bodies(main)
        folded = "".join(body.inner for body in bodies)
        # 畳んでも見える所：畳んだ欄の外と、見出し・要点（native summaryも残す）
        outside = without_more_bodies(main)
        self.assertIn("住所地を担当する支部に届く必要があります", folded)
        company = element(main, "kenpo-company")
        self.assertIn("data-disclosure", company.attrs)
        self.assertEqual(company.children[0].tag, "h3")
        self.assertIn("期限：国民健康保険の届出は原則14日以内。任意継続の申し出は退職日の翌日から20日以内（郵送は必着）です。", disclosure_parts(main, "kenpo-company")[0])
        for body in bodies:
            self.assertNotIn("<details", body.inner, "畳んだ中に畳んだ欄")
            self.assertFalse(any("data-disclosure" in n.attrs for n in body.descendants()), "畳んだ中に畳んだ欄")
        for must in ("退職日の翌日から20日以内", "郵送は必着", "退職日の翌日から14日以内", "その場で署名しないでください",
                     "離職した日の翌日から1年", "不正受給", "払うのが難しいときは、早めに免除を申請できます"):
            self.assertIn(must, outside, f"「{must}」を畳んだ中に入れない")
        self.assertNotIn("今夜寝る場所がない", folded)
        # 畳んだ見出しには、期限がある補足の要点を書く
        self.assertIn("<summary>保険料が払えないときは、免除を申請する（期限は14日とは別）<span class=\"more-key\">", main)
        # 質問は、スクリプトが動かないときは全部開いている
        self.assertEqual(len(re.findall(r'<details class="q" id="qd_\w+" open>', main)), 4)


    def test_health_insurance_options_share_one_order(self):
        """健康保険（2026-12-02）：対象者ごとの小見出しがあり、3つの選択肢は同じ順（使える人→期限…）で説明する。横に並べる表にしない。"""
        import re
        text = self.pages["index.html"]
        kenpo = text.split('<h2 id="kenpo">', 1)[1].split('<h2 id="nenkin">', 1)[0]
        for h in ("会社の健康保険（協会けんぽ・健康保険組合）だった人：3つから加入先を選ぶ", "もともと市区町村の国民健康保険の人・家族の扶養に入っている人",
                  "どの保険だったか分からない人", "家族の扶養に入っている人・これから入る人が、失業給付を受けるとき"):
            self.assertRegex(kenpo, r"<h3[^>]*>" + re.escape(h) + "</h3>")
        options = re.findall(r'<section class="option"[^>]*>(.*?)</section>', kenpo, re.S)
        self.assertEqual(len(options), 3)
        for o in options:
            labels = re.findall(r"<dt>([^<]+)</dt>", o)
            self.assertEqual(labels[0], "使える人", o[:40])
            self.assertTrue(labels[1].startswith("期限"), o[:40])
        self.assertNotIn("<table", kenpo)


    def test_kokuho_who_and_deadline_start(self):
        """2026-12-02 公開後レビュー3：国保の「使える人」は加入資格に沿う（国内の住所、除かれる人）。14日の起点を添える。"""
        text = self.pages["index.html"]
        dd = re.search(r'<h4 id="opt-kokuho">.*?<dt>使える人</dt><dd>(.*?)</dd>.*?<dt>期限</dt><dd>(.*?)</dd>', text, re.S)
        self.assertIsNotNone(dd)
        who, limit = dd.group(1), dd.group(2)
        self.assertIn("国内に住所", who)
        self.assertIn("生活保護を受けている人", who)
        self.assertIn("後期高齢者医療制度", who)
        self.assertIn("退職日の翌日", limit)
        self.assertIn("国民健康保険法第7条", limit)  # 加入日（起点）の根拠
        self.assertIn("数え方は、市区町村", limit)  # 数え方は断定しない
        self.assertIn("https://www.mhlw.go.jp/stf/newpage_21539.html", text)

    def test_kenpo_section_starts_with_routes(self):
        """2026-12-02 公開後レビュー5：健康保険の節の先頭に、辞める前の保険ごとの行き先。扶養と失業給付の注意は扶養の人の説明の隣。"""
        text = self.pages["index.html"]
        # 2026-12-07 本人の指示：行き先へ飛ぶリンクの一覧をやめ、押すとその場で説明が開く行にした。id は行そのものに付ける（外からの #… でその行が開く）。
        kenpo = text[text.index('<h2 id="kenpo">'):text.index('<h2 id="nenkin">')]
        row_nodes = [n for n in Document(kenpo).nodes if "data-disclosure" in n.attrs]
        rows = [n.attrs.get("id") for n in row_nodes]
        self.assertEqual(rows, ["kenpo-company", "kenpo-kokuho-fuyo", "fuyo-kyufu", "kenpo-kumiai", "kenpo-unknown"])  # 扶養と失業給付の注意は、扶養の人の行のすぐ次
        self.assertNotIn('<ul class="links">', kenpo)
        for row in row_nodes:
            self.assertEqual(row.children[0].tag, "h3", row.attrs.get("id"))
            _, body = disclosure_parts(kenpo, row.attrs["id"])
            self.assertNotIn("<details", body, "畳んだ中に畳んだ欄を入れない")
            self.assertFalse(any("data-disclosure" in n.attrs for n in Document(body).nodes), "畳んだ中に畳んだ欄を入れない")
        # JSなしでは本文が見える。JSで閉じる初期状態はブラウザ回帰テストで確かめる。
        self.assertNotIn("<details", kenpo)
        self.assertIn('<h4 id="keigen">', kenpo)  # 保険料の軽減は、会社の健康保険だった人の行の中に開いたまま置く
        self.assertIn('href="#fuyo-kyufu">失業給付を受けるときの注意</a>', kenpo)

    def test_appeal_deadlines_have_exceptions_per_system(self):
        """2026-12-02 公開後レビュー4：雇用保険・健康保険の給付の審査請求に、正当な理由による例外。
        行政不服審査法の「処分の日の翌日から1年」は、雇用保険・健康保険の給付の文に流用しない。"""
        text = self.pages["index.html"]
        sec = text[text.index('<h2 id="tomatta">'):]
        sec = sec[:sec.index("<h2", 10)]
        koyo = re.search(r"<li><b>雇用保険（失業給付など）の決定</b>.*?</li>", sec, re.S).group(0)
        kenpo = re.search(r"<li><b>健康保険の給付（傷病手当金など）の決定</b>.*?</li>", sec, re.S).group(0)
        self.assertIn("正当な理由", koyo)
        self.assertIn("労働保険審査官及び労働保険審査会法第8条", koyo)
        self.assertIn("正当な理由", kenpo)
        for li in (koyo, kenpo):
            self.assertNotIn("1年", li)
        self.assertIn("期限を過ぎてしまっても", sec)
        # 決まるまでの食べ物や寝る場所：例であることを示し、当てはまることだけを伝える
        self.assertIn("当てはまることだけを伝えます", sec)


class TestSeikatsuhi(unittest.TestCase):
    """生活費が足りないときのページ（pages/seikatsuhi/、2026-12-04）。生成元と一致し、誤案内しやすい所の決まりを守っている。"""

    def setUp(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import make_seikatsuhi
        self.m = make_seikatsuhi
        self.text = make_seikatsuhi.render()["index.html"]

    def section(self, sid):
        t = self.text
        start = t.index(f'id="{sid}"')
        end = t.index("</section>", start)
        return t[start:end]

    def test_files_match_generator(self):
        f = ROOT / "pages" / "seikatsuhi" / "index.html"
        self.assertEqual(f.read_text(encoding="utf-8"), self.text, "pages/seikatsuhi/ が古い：python scripts/make_seikatsuhi.py を実行")

    def test_source_note_does_not_read_as_actor(self):
        """2026-12-07 コタローさんの指摘：出典の書き方「（どれも金融庁）」は誤解を招く。
        出典をまとめて示すときは、何が誰の資料によるのかを文で書く（「どれも〇〇」と括弧だけで済ませない）。"""
        import re
        self.assertNotIn("どれも金融庁", self.text)
        self.assertIsNone(re.search(r"（(どれも|いずれも|すべて)[^）]{1,12}(庁|省|機構|協会)）", self.text))
        self.assertIn("金融庁の注意の呼びかけ</a>をもとにまとめています", self.text)
        self.assertNotIn("相談してください（金融庁）", self.text)

    def test_search_fields_sources_and_words(self):
        base = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8"))["base_url"]
        t = self.text
        self.assertIn(f'<link rel="canonical" href="{base}seikatsuhi/">', t)
        self.assertRegex(t, r'<meta name="description" content="[^"]{40,}">')
        self.assertIn("出典と確認日", t)
        self.assertIn("<!--survey:seikatsuhi-->", t)
        self.assertIn("専門家の監修を受けたものではありません", t)
        for w in ("申請代行", "申請サポート", "受給できます", "借りられます", "止まりません", "noindex", "localStorage", "sessionStorage", "fetch(", "XMLHttpRequest"):
            self.assertNotIn(w, t)
        self.assertNotRegex(t, r'<(script|img|iframe)[^>]+src=')
        self.assertLess(t.index('id="kinkyu"'), t.index('<main id="main"'))
        for _, url, checked in self.m.SRC.values():
            self.assertTrue(url.startswith("https://"))
            self.assertRegex(checked, r"^\d{4}-\d{2}-\d{2}$")

    def test_five_choices_link_to_sections(self):
        t = self.text
        tool = t[t.index('id="tool"'):t.index("</section>", t.index('id="tool"'))]
        picks = re.findall(r'<a href="#(\w+)" data-pick="(\w+)">', tool)
        self.assertEqual([p for p, _ in picks], ["shokuhi", "kounetsu", "tarinai", "shakkin", "wakaranai"])
        for href, key in picks:
            self.assertEqual(href, key)
            self.assertIn(f'<section class="situation stack" id="{key}"', t)
        # 選択肢の近くに「分からない」「電話や外出が難しい」を常に出す
        self.assertIn('data-pick="wakaranai">分からない・いくつも当てはまる', tool)
        self.assertIn('href="#denwa">電話や外出が難しいとき', tool)
        denwa = element(t, "denwa")
        self.assertIn("data-disclosure", denwa.attrs)
        self.assertEqual(denwa.children[0].tag, "h2")

    def test_each_situation_has_today_and_say(self):
        for sid in ("shokuhi", "kounetsu", "tarinai", "shakkin", "wakaranai"):
            sec = self.section(sid)
            self.assertEqual(sec.count('<div class="today">'), 1, sid)
            self.assertIn(f'id="say_{sid}"', sec)
            self.assertLessEqual(sec.count("btn primary"), 1, sid)

    def test_food_support_lookup_is_in_the_food_section_not_just_sources(self):
        food = self.section("shokuhi")
        row = re.search(r"<li><h4>食べ物の支援（フードバンクなど）</h4>(.*?)</li>", food)[1]
        for text in ("食べ物の支援につないでもらえますか", "行けば今日もらえるとは限りません",
                     "市区町村名 食料支援", "市区町村名 フードパントリー",
                     "個人で申し込めるか", "紹介や予約", "いつ受け取れるか",
                     "載せることを希望した団体の一覧", 'href="https://www.maff.go.jp/j/syouan/access/index.html"'):
            self.assertIn(text, row)
        self.assertLess(food.index('class="today"'), food.index("食べ物の支援（フードバンクなど）"))

    def test_utility_notice_uses_independent_contact_and_preserves_fallback(self):
        utility = self.section("kounetsu")
        today = utility[utility.index('<div class="today">'):utility.index('<div class="say">')]
        for w in ("紙の請求書や「供給停止」などの通知", "無視はしないでください", "リンクや、そこに書かれた電話番号は使わず", "公式サイトを自分で開く",
                  "いつものアプリ", "当サイトの案内です", "払う期限と止まる予定の日",
                  "支払いとは別に再開の申込みや再契約", "いつ再開できるか", "今日のうちに連絡"):
            self.assertIn(w, today)
        self.assertIn('data-copy="say_kounetsu"', utility)
        self.assertIn('data-copy="say_kounetsu_tomatta"', utility)
        self.assertIn("福祉事務所に", utility)
        self.assertIn('href="#shokuhi"', utility)

    def test_say_text_has_only_the_chosen_situation(self):
        say = lambda sid: re.search(rf'<p id="say_{sid}">(.*?)</p>', self.text).group(1)
        self.assertNotIn("借金", say("shokuhi"))
        self.assertNotIn("寝る場所", say("shokuhi"))
        for sid in ("kounetsu", "tarinai", "shakkin"):
            self.assertNotIn("食べ物", say(sid), sid)
        self.assertNotIn("借金", say("kounetsu"))
        self.assertNotIn("借金", say("tarinai"))

    def test_loans_are_called_debt_and_debt_relief_is_not_chosen(self):
        for sid in ("shokuhi", "tarinai"):
            sec = self.section(sid)
            self.assertIn("貸付", sec)
            self.assertRegex(sec, r"借金なので、?返す必要があります")
            self.assertIn("借りられないこともあります" if sid == "shokuhi" else "返せる見込みも考えて決まります", sec)
        self.assertIn("このページでは選ばずに", self.section("shakkin"))
        k = self.section("kounetsu")
        self.assertIn("連絡すれば止まらない、必ず分けて払える、とは限りません", k)

    def test_links_to_food_guidance_only_for_food_or_money(self):
        """2026-12-04 コタローさんの指摘：寝場所がない人が「食べ物とお金がありません」の文に案内されていた。
        食べ物の段（#shokuhi）へのリンクは、食べ物やお金がない人向けの文脈だけ。寝場所は上の緊急案内（#nerubasho）へ。"""
        t = self.text
        for m in re.finditer(r'<a href="#shokuhi">([^<]*)</a>', t):
            before = t[max(0, m.start() - 60):m.start()]
            self.assertTrue("食べ物" in m.group(1) or "食べ物" in before, f"#shokuhi への「{m.group(1)}」の前後に食べ物の文脈がない")
            self.assertNotIn("寝る場所", m.group(1))
        notice = t[t.index('id="kinkyu"'):t.index("</div>", t.index('id="kinkyu"'))]
        self.assertIn('id="nerubasho"', notice)
        self.assertIn("今夜泊まる場所がありません。今日対応できる担当の方につないでください", notice)
        w = self.section("wakaranai")
        self.assertIn('href="#nerubasho"', w)
        self.assertLess(w.index('href="#nerubasho"'), w.index('href="#shokuhi"'))
        self.assertNotIn("食べ物とお金がありません", t)

    def test_hidden_sections_only_by_script(self):
        # 段を隠すのはスクリプトだけ（HTML では全部出している）。保存・送信をしない
        self.assertNotRegex(self.text, r'<section class="situation[^"]*"[^>]*hidden')
        script = self.text[self.text.index("<script>"):]
        for w in ("localStorage", "fetch", "XMLHttpRequest", "sendBeacon", "document.cookie"):
            self.assertNotIn(w, script)


class TestNewsPaging(unittest.TestCase):
    """2026-12-02 公開後レビュー6：「新着をすべて見る」の先で、暮らしに役立つお知らせを全件たどれる（60件ずつ）。"""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.site = build.Site(ROOT / "data")
        self.assertTrue(self.site.useful, "data に暮らしに役立つお知らせが要る")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def fake(self, n):
        base = self.site.useful[0]
        return [dict(base, id=f"fake-{i}", url=f"https://www.mhlw.go.jp/fake/{i}.html", title=f"見本のお知らせ その{i:03d}")
                for i in range(n)]

    def build_with(self, n):
        self.site.useful = self.fake(n)
        out = self.tmp / f"site{n}"
        self.site.build(out)
        return out

    def titles(self, text):
        return re.findall(r"見本のお知らせ その(\d{3})", text)

    def test_60_items_fit_one_page(self):
        out = self.build_with(60)
        news = (out / "news.html").read_text(encoding="utf-8")
        self.assertEqual(len(self.titles(news)), 60)
        self.assertFalse((out / "news-2.html").exists())
        self.assertNotIn('class="pager', news)

    def test_61_items_continue_on_second_page(self):
        out = self.build_with(61)
        news = (out / "news.html").read_text(encoding="utf-8")
        page2 = (out / "news-2.html").read_text(encoding="utf-8")
        self.assertEqual(len(self.titles(news)), 60)
        self.assertEqual(self.titles(page2), ["060"])
        self.assertIn('href="news-2.html"', news)
        self.assertIn('href="news.html"', page2)
        self.assertIn('<a class="chip" href="news-2.html" aria-current="page">61件目</a>', page2)
        self.assertIn("（2ページ目）", page2)
        base = self.site.cfg["base_url"]
        self.assertIn(f'<link rel="canonical" href="{base}news-2.html">', page2)
        sm = (out / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn("news-2.html</loc>", sm)
        # 全件がどこかのページに1回ずつ出る
        self.assertEqual(sorted(self.titles(news) + self.titles(page2)), [f"{i:03d}" for i in range(61)])


class TestDesignStandard(unittest.TestCase):
    """docs/design-standard.md の決まりのうち、ブラウザなしで確かめられるもの（ブラウザで測る分は scripts/design_audit.cjs）。"""

    def setUp(self):
        self.tokens = (ROOT / "assets" / "tokens.css").read_text(encoding="utf-8")
        self.site = (ROOT / "assets" / "site.css").read_text(encoding="utf-8")
        self.yachin = (ROOT / "pages" / "yachin" / "index.html").read_text(encoding="utf-8")

    def test_type_scale_is_fixed_steps(self):
        import re
        allowed = {"0.875rem", "1rem", "1.0625rem", "1.125rem", "1.25rem", "1.375rem", "1.625rem", "1.75rem", "2.25rem"}
        for name, val in re.findall(r"--fs-(\w+):\s*([^;]+);", self.tokens):
            self.assertIn(val.strip(), allowed, f"--fs-{name} が決まった段ではない")
        self.assertNotRegex(self.site, r"font-size:\s*clamp")

    def test_radii_and_small_text(self):
        import re
        self.assertIn("--r-sm: 8px", self.tokens)
        self.assertIn("--r-md: 12px", self.tokens)
        for css in (self.site,):
            for v in re.findall(r"font-size:\s*([0-9.]+)rem", css):
                self.assertGreaterEqual(float(v), 0.875, "14px 未満の文字")

    def test_phrase_breaking_and_v2_layer(self):
        self.assertIn("word-break: auto-phrase", self.site)
        self.assertIn("ひだまり v2.0", self.yachin)
        self.assertIn("word-break: auto-phrase", self.yachin)

    def test_choices_are_not_pills(self):
        # 選択肢は丸い札にしない（折り返すと形が崩れる）。縦に並ぶ行と左の丸
        block = self.site[self.site.index(".choose .opt span {"):]
        block = block[:block.index("}")]
        self.assertIn("var(--r-sm)", block)
        self.assertNotIn("r-pill", block)
