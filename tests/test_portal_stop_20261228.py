"""2026-12-28 マイナポータルの停止で使えない電子申請の案内の直し。記録は docs/portal-stop-20261228.md。

再開したら、止まっている間だけの文（「電子申請は停止中」の行など）と、このテストの該当部分を見直す。
日付が過ぎたことでテストが落ちる形にはしない（毎時の取得と公開が止まるため）。
"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "pages"
sys.path.insert(0, str(ROOT / "scripts"))


def html(path):
    return (PAGES / path / "index.html").read_text(encoding="utf-8")


def section(t, sid, end="</section>"):
    s = t.index(f'id="{sid}"')
    return t[s:t.index(end, s)]


def row(sec, dt):
    """dl.facts の1行（見出し語 dt の中身 dd）を返す。"""
    for k, v in re.findall(r"<div><dt>(.*?)</dt><dd>(.*?)</dd></div>", sec, re.S):
        if re.sub(r"<[^>]+>", "", k) == dt:
            return v
    raise AssertionError(f"行がない：{dt}")


class TestKoreiKyufukinPortalStop(unittest.TestCase):
    """高齢編 #kyufukin：はがきの請求書の電子申請が止まっている間の案内。"""

    def setUp(self):
        self.sec = section(html("korei"), "kyufukin")
        self.today = self.sec[self.sec.index('<div class="today">'):self.sec.index("<h3>続けて確かめること</h3>")]

    def test_no_live_offer_of_electronic_application(self):
        """使えない電子申請を「できます」と勧めない。電子申請のページへのリンクを本文に置かない。"""
        self.assertNotIn("電子申請</a>もできます", self.sec)
        self.assertNotIn("denshi_shienkyufukin", self.sec)
        self.assertNotIn("myna.go.jp", self.sec)

    def test_stop_notice_says_what_to_do(self):
        r = row(self.today, "電子申請は停止中")
        for must in ("電子申請は、いま使えません", "再開の時期は決まっていません", "2026年12月28日に確認",
                     "再開を待たずに", "郵送で", "氏名・電話番号・出す日", "同封の目隠しシール", "切手", "差出人の欄"):
            self.assertIn(must, r)
        # 再開の見込みは、言った所の名前を付けて書く。決まった日としては書かない
        self.assertIn("デジタル庁は、調査が終わりしだい、2027年1月のできるだけ早い時期の再開を目指すとしています", r)
        self.assertIn("12月29日の午前0時〜1月4日の午前8時30分の予定", r)
        self.assertIn("折り曲げず、目隠しシールのほかのシールは貼らないでください", r)
        for never in ("再開します", "再開される予定", "復旧します"):
            self.assertNotIn(never, self.sec)

    def test_january_4_arrival_rule_and_later_claims(self):
        """1月4日（月）までに届けば10月分から。1月5日以降に届いても請求はできる。消印ではなく届いた日。"""
        r = row(self.today, "2026年9月に請求書が届いた人")
        for must in ("令和9年1月4日（月）までに日本年金機構に届けば", "令和8年10月分にさかのぼって",
                     "消印）ではなく", "届いた日", "1月5日以降に届いたときは、受け付けた月の翌月分から", "請求はできます",
                     "はがきに書いてある提出期限を過ぎていても、請求できます"):
            self.assertIn(must, r)
        # 期限が延びたとは書かない（公式の発表を確かめられていない）
        for never in ("期限は延び", "延長され", "1月4日を過ぎても10月分"):
            self.assertNotIn(never, self.sec)

    def test_deadline_row_comes_before_stop_notice_and_both_are_not_folded(self):
        t = self.today
        self.assertLess(t.index("2026年9月に請求書が届いた人</span></dt>"), t.index("<dt>電子申請は停止中</dt>"))
        self.assertNotIn("<details", t)

    def test_lead_points_postcard_holders_to_the_rows(self):
        """節の最初の文で、はがきが届いている人に停止を知らせ、期限と出し方の行へ1回で行けるようにする。"""
        head = self.sec[:self.sec.index('<div class="today">')]
        self.assertIn("はがきの請求書が届いている人へ", head)
        self.assertIn("いま使えません（2026年12月28日に確認）", head)
        self.assertIn('<a href="#kyufukin-hagaki">', head)
        self.assertEqual(html("korei").count('id="kyufukin-hagaki"'), 1)
        self.assertIn('<dt><span id="kyufukin-hagaki">2026年9月に請求書が届いた人</span></dt>', self.today)

    def test_people_who_already_claimed_are_told_not_to_send_again(self):
        r = row(self.today, "すでに請求した人")
        for must in ("停止の前に電子申請を終えた人は、はがきを郵送する必要はありません", "通常どおり審査されています",
                     "郵送で届きます", "給付金専用ダイヤルか年金事務所で確かめてください"):
            self.assertIn(must, r)
        # 二重に出すよう勧める文がない
        for never in ("念のため郵送", "もう一度出してください", "両方出"):
            self.assertNotIn(never, self.sec)

    def test_mail_row_tells_to_post_early_and_marks_own_judgement(self):
        """郵便の日数は日本郵便の案内どおりに書き、速達を勧める日の線引きは当サイトの判断と分かるようにする。"""
        r = row(self.today, "郵便にかかる日数")
        for must in ("期限は届いた日で決まります", "できるだけ早く", "翌々日（2日後）以降が目安", "3日後になる地域",
                     "さらに1日ほど遅れるおそれ", "1月2日（土）は配達がありません", "最後の取り集めを過ぎると"):
            self.assertIn(must, r)
        r = row(self.today, "速達で出すとき")
        for must in ("12月29日（火）からあとに出すときは、速達を考えてください</b>（当サイトの判断です）",
                     "速達は毎日配達されます", "300円分の切手", "赤い線"):
            self.assertIn(must, r)
        self.assertIn('href="https://www.post.japanpost.jp/service/send/domestic/option/sokutatsu/"', r)
        # 間に合うと言い切らない
        for never in ("必ず間に合", "確実に届", "間に合います"):
            self.assertNotIn(never, self.sec)

    def test_lost_postcard_and_office_closure(self):
        r = row(self.today, "はがきをなくしたとき")
        self.assertIn("請求書をなくしたときは、近くの年金事務所に相談します", r)
        self.assertIn('href="https://www.nenkin.go.jp/shinsei/jukyu/sonota-kyufu/shienkyufukin/seikyu.html"', r)
        r = row(self.today, "年金事務所の窓口")
        for must in ("12月29日〜1月3日が休み", "12月28日（月）", "1月4日（月）", "郵送のほかに窓口でも手続きできる",
                     # 窓口で はがきを出せるか、1月4日に出して間に合うかは、公式の文がないので言い切らない
                     "当サイトでは確かめられていません", "電話で確かめてください"):
            self.assertIn(must, r)

    def test_dates_are_absolute_not_relative(self):
        """あとで読む人に古くならないよう、「今日」「明日」「本日」で日を指さない（確認した日は日付で書く）。"""
        for dt in ("電子申請は停止中", "郵便にかかる日数", "速達で出すとき", "はがきをなくしたとき", "年金事務所の窓口", "すでに請求した人"):
            r = re.sub(r"<[^>]+>", "", row(self.today, dt))
            for word in ("今日", "明日", "本日", "あさって"):
                self.assertNotIn(word, r, dt)

    def test_sources_checked_and_watched(self):
        import make_korei
        for key in ("portalStop", "portalFaq", "kyufukinHagaki", "kyufukinLeaflet", "kyufukinA4", "nenkinJimusho"):
            name, url, checked = make_korei.SRC[key]
            self.assertTrue(url.startswith("https://www.nenkin.go.jp/"), key)
            self.assertEqual(checked, "2026-12-28", key)
            self.assertIn(url.replace("&", "&amp;"), html("korei"), key)
        for key, host in (("digitalPress", "https://www.digital.go.jp/"), ("mhlwPortalStop", "https://www.mhlw.go.jp/"), ("yubinNenmatsu", "https://www.post.japanpost.jp/"),
                          ("yubinChien", "https://www.post.japanpost.jp/"), ("yubinSokutatsu", "https://www.post.japanpost.jp/"),
                          ("yubinNissu", "https://www.post.japanpost.jp/"), ("yubinShimekiri", "https://www.post.japanpost.jp/")):
            name, url, checked = make_korei.SRC[key]
            self.assertTrue(url.startswith(host), key)
            self.assertEqual(checked, "2026-12-28", key)
            self.assertIn(url.replace("&", "&amp;"), html("korei"), key)
        watch = json.loads((ROOT / "config" / "watch.json").read_text(encoding="utf-8"))
        urls = {p["url"] for p in watch["pages"]}
        for key in ("portalStop", "portalFaq"):  # 再開の知らせに気づけるよう、見張りに入れる
            self.assertIn(make_korei.SRC[key][1], urls, key)

    def test_revised_date_is_shown(self):
        self.assertIn("2026年12月6日作成、2026年12月28日更新", html("korei"))


if __name__ == "__main__":
    unittest.main()
