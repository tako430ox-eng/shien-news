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
sys.path.insert(0, str(Path(__file__).resolve().parent))
from html_helpers import disclosure_parts  # noqa: E402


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


class TestShitsugyoPortalStop(unittest.TestCase):
    """失業編：国民年金の切り替え・免除の電子申請と、離職票のマイナポータルでの交付が止まっている間の案内。"""

    def setUp(self):
        self.t = html("shitsugyo")

    def test_nenkin_switch_keeps_14_days_and_points_to_the_municipal_office(self):
        """14日以内の期限は、畳んだ行の外にも中にも残す。電子申請は勧めず、市区町村の窓口へ。"""
        summary, body = disclosure_parts(self.t, "nenkin-1go")
        self.assertIn("期限：退職日の翌日から14日以内に、住んでいる市区町村の役所へ。", summary)
        self.assertIn("電子申請は、いま使えません", summary)
        for must in ("退職日の翌日から14日以内", "14日目が役所の休みと重なるときは、期限と届け出方法を市区町村に確かめてください",
                     "マイナポータルからの電子申請は、いま使えません", "2026年12月28日に確認",
                     "再開を待たずに、市区町村の国民年金の窓口に届け出てください",
                     "郵送で出せるかと、送り先は、市区町村に確かめてください",
                     'href="https://www.nenkin.go.jp/shinsei/kokunen/kanyu/kanyu.html"'):
            self.assertIn(must, body)
        # 期限が延びたとは書かない。見つからなかった、とだけ書く
        self.assertIn("期限を延ばすという発表は、日本年金機構・厚生労働省・デジタル庁のページで見つかりませんでした", body)
        for never in ("期限は延び", "延長され", "14日を過ぎても届け出"):
            self.assertNotIn(never, body)

    def test_no_live_offer_of_pension_e_application_anywhere_on_the_page(self):
        for never in ("電子申請</a>もできます", "電子申請でもできます", "denshibenri_kojin/denshibenri_kojin/shinsei_kojin.html",
                      "denshibenri_kojin/shinseisho/menjo_shinseisho.html"):
            self.assertNotIn(never, self.t)

    def test_menjo_says_where_to_apply_without_e_application(self):
        summary, body = disclosure_parts(self.t, "menjo")
        self.assertIn("申請先：役所の国民年金の窓口か、年金事務所。郵送でも出せます。", body)
        self.assertIn("電子申請は、いま使えません</b>（日本年金機構。2026年12月28日に確認）", body)
        self.assertIn('href="https://www.nenkin.go.jp/shinsei/kokunen/menjoyuyo/menjo.html"', body)
        self.assertIn("免除・納付猶予は、退職から14日を過ぎても申請できます", body)
        # 状況を選んだあとに出る「あなたの手続き」の文も同じ
        self.assertIn('where: "市区町村の役所（国民年金の窓口）か年金事務所。郵送でも出せます。電子申請は、いま使えません（2026年12月28日に確認）"', self.t)

    def test_rishokuhyo_branches_issued_or_not(self):
        """離職票をマイナポータルで受け取ることにしていた人：発行済みなら窓口で受け取る／未確認ならハローワークに問い合わせる。"""
        sec = self.t[self.t.index('id="hellowork"'):self.t.index('id="seigen"')]
        start = sec.index('<p id="rishokuhyo-myna">')
        note = sec[start:sec.index("<ol>", start)]
        for must in ("離職票をマイナポータルで受け取ることにしていた人へ", "いま、ハローワークは離職票をマイナポータルに送れません",
                     "厚生労働省。2026年12月28日に確認", "離職票がもう発行されているか",
                     "発行されていると分かったとき：", "窓口で離職票を受け取れます", "基本手当の手続きもできます",
                     "まだ発行されていない、分からない、会社と連絡が取れないとき：", "住所地のハローワークに問い合わせてください",
                     "12月29日〜1月3日", "16時より前に着くように"):
            self.assertIn(must, note)
        # 分かれ道は畳まない。手続きの順番（1〜5）の前に置く
        self.assertNotIn("<details", note)
        self.assertNotIn("data-disclosure", note)
        self.assertEqual(self.t.count('id="rishokuhyo-myna"'), 1)
        # 離職票が届かないときの、前からの案内も残す
        self.assertIn("届かないとき、会社と連絡が取れないときは、会社に聞くだけで待たずに、住んでいる地域のハローワークに問い合わせてください", sec)
        # 言う文と、状況を選んだあとの文にも入れる
        self.assertIn("離職票はマイナポータルで受け取ることにしていましたが、いま届きません。会社には、発行済みと確かめました。窓口で受け取りたいです。", self.t)
        self.assertIn("マイナポータルで受け取ることにしていた人は、いま届きません（2026年12月28日に確認）。会社に発行済みか確かめ、発行済みなら住所地のハローワークの窓口で受け取れます", self.t)

    def test_dates_are_absolute_not_relative(self):
        summary, body = disclosure_parts(self.t, "nenkin-1go")
        sec = self.t[self.t.index('<p id="rishokuhyo-myna">'):]
        note = sec[:sec.index("<ol>")]
        for part in (body, note):
            text = re.sub(r"<[^>]+>", "", part)
            for word in ("今日", "明日", "本日", "あさって"):
                self.assertNotIn(word, text)

    def test_sources_checked_and_watched(self):
        import make_shitsugyo
        for key, host in (("portalStop", "https://www.nenkin.go.jp/"), ("portalFaq", "https://www.nenkin.go.jp/"),
                          ("nenkinYoshiki", "https://www.nenkin.go.jp/"), ("menjoYoshiki", "https://www.nenkin.go.jp/"),
                          ("mhlwPortalStop", "https://www.mhlw.go.jp/"), ("mhlwRishokuhyo", "https://www.mhlw.go.jp/"),
                          ("hwKaichou", "https://www.mhlw.go.jp/"), ("kyujitsuHou", "https://laws.e-gov.go.jp/")):
            name, url, checked = make_shitsugyo.SRC[key]
            self.assertTrue(url.startswith(host), key)
            self.assertEqual(checked, "2026-12-28", key)
            self.assertIn(url.replace("&", "&amp;"), self.t, key)
        watch = json.loads((ROOT / "config" / "watch.json").read_text(encoding="utf-8"))
        urls = {p["url"] for p in watch["pages"]}
        for key in ("portalStop", "portalFaq", "mhlwRishokuhyo"):
            self.assertIn(make_shitsugyo.SRC[key][1], urls, key)

    def test_revised_date_is_shown(self):
        self.assertIn("2026年11月18日作成、2026年12月28日更新", self.t)


if __name__ == "__main__":
    unittest.main()
