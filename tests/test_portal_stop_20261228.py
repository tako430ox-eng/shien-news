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


KAKUNIN = r"（(?:[^（）]*。)?202[67]年\d{1,2}月\d{1,2}日に確認）"  # 「いま」と書いた文には、確かめた日を付ける


class TestKoreiKyufukinPortalStop(unittest.TestCase):
    """高齢編 #kyufukin：はがきの請求書の電子申請が止まっている間の案内。

    はがきの請求書の行は、色の面（今日やること）の外の、畳まない欄（#kyufukin-hagaki）に置く。
    色の面は、前からの5行と、電話のボタンだけにする（docs/design-standard.md の C8）。
    """

    def setUp(self):
        self.page = html("korei")
        self.sec = section(self.page, "kyufukin")
        self.lead = self.sec[:self.sec.index('<div class="today">')]
        self.today = self.sec[self.sec.index('<div class="today">'):self.sec.index('<div class="say">')]
        start = self.sec.index('<h3 id="kyufukin-hagaki">')
        self.hagaki = self.sec[start:self.sec.index("<h3>続けて確かめること</h3>")]

    def text(self, chunk):
        return re.sub(r"<[^>]+>", "", chunk)

    def test_no_live_offer_of_electronic_application(self):
        """使えない電子申請を「できます」と勧めない。電子申請のページへのリンクを本文に置かない。"""
        self.assertNotRegex(self.text(self.sec), r"電子申請(?:で|でも|も)(?:出せ|請求でき|手続きでき|でき)")
        self.assertNotRegex(self.sec, r'href="[^"]*(?:denshibenri|myna\.go\.jp)')

    def test_lead_gives_the_date_first_and_links_to_the_block(self):
        """節の最初の文に、だれの話か・いつまでか・電子申請が使えないことを書き、欄へ1回で行けるようにする。"""
        t = self.text(self.lead)
        self.assertIn("2026年9月に届いた はがきの請求書を、まだ出していない人へ", t)
        self.assertIn("2027年（令和9年）1月4日（月）までに日本年金機構に届けば、2026年10月分から", t)
        self.assertRegex(t, r"電子申請は、いま使えません（202[67]年\d{1,2}月\d{1,2}日に確認）")
        self.assertLess(t.index("1月4日（月）"), t.index("電子申請"))
        self.assertIn('<a href="#kyufukin-hagaki">', self.lead)
        self.assertEqual(self.page.count('id="kyufukin-hagaki"'), 1)

    def test_coloured_block_keeps_one_action(self):
        """色の面には、給付金を受けているか確かめる行動の行と、電話のボタンだけを置く。"""
        dts = re.findall(r"<dt>(.*?)</dt>", self.today, re.S)
        self.assertEqual(dts, ["どんな給付金か", "対象", "請求", "額の注意", "いつの分から"])
        self.assertIn('href="tel:0570054092"', self.today)

    def test_postcard_block_is_outside_the_coloured_block_and_not_folded(self):
        self.assertLess(self.sec.index('<div class="today">'), self.sec.index('<h3 id="kyufukin-hagaki">'))
        self.assertIn('<h3 id="kyufukin-hagaki">2026年9月に、はがきの請求書が届いた人</h3>', self.hagaki)
        for never in ("<details", "data-disclosure", "more-body"):
            self.assertNotIn(never, self.hagaki)
        dts = [self.text(d) for d in re.findall(r"<dt>(.*?)</dt>", self.hagaki, re.S)]
        self.assertEqual(dts, ["期限", "出し方（郵送）", "郵便にかかる日数", "速達で出すとき", "1月3日・4日になったとき",
                               "はがきの請求書が見当たらないとき", "すでに電子申請で出した人", "電子申請は停止中",
                               "65歳になる月に届いた人"])

    def test_january_4_arrival_rule_and_later_claims(self):
        """1月4日（月）までに届けば10月分から。1月5日以降に届いても請求はできる。消印ではなく届いた日。"""
        r = row(self.hagaki, "期限")
        for must in ("令和9年1月4日（月）までに日本年金機構に届けば", "令和8年10月分にさかのぼって",
                     "消印）ではなく", "届いた日", "1月5日以降に届いたときは、受け付けた月の翌月分から", "請求はできます",
                     "はがきに書いてある提出期限を過ぎていても、請求できます"):
            self.assertIn(must, r)
        # 期限が延びたとは書かない（公式の発表を確かめられていない）
        for never in ("期限は延び", "延長され", "1月4日を過ぎても10月分"):
            self.assertNotIn(never, self.sec)

    def test_how_to_mail(self):
        r = row(self.hagaki, "出し方（郵送）")
        for must in ("電子申請の再開を待たずに", "郵送で", "切り取り線で切り離し", "氏名・昼間につながる電話番号・出す日",
                     "書いた面に、同封の目隠しシール", "切手を貼り、差出人の欄を書いて、ポストに入れます",
                     "折り曲げず、目隠しシールのほかのシールは貼らないでください", "通常はがきの切手は85円",
                     "ほかの人に代わりに書いてもらえます"):
            self.assertIn(must, r)

    def test_mail_days_and_express_advice_is_bounded(self):
        """郵便の日数は日本郵便の案内どおりに書く。速達を勧める日には終わりを付け、当サイトの判断と分かるようにする。"""
        r = row(self.hagaki, "郵便にかかる日数")
        for must in ("期限は届いた日で決まります", "できるだけ早く", "翌々日（2日後）以降が目安", "3日後になる地域",
                     "さらに1日ほど遅れるおそれ", "1月2日（土）は配達がありません", "最後に集めに来る時刻を過ぎると"):
            self.assertIn(must, r)
        r = row(self.hagaki, "速達で出すとき")
        t = self.text(r)
        for must in ("12月29日（火）〜1月2日（土）に出すときは、速達を考えてください（当サイトの判断です）",
                     "速達は毎日配達されますが、この年末年始は半日ほど遅れるおそれがあります",
                     "はがきの切手のほかに300円分の切手", "赤い線"):
            self.assertIn(must, t)
        self.assertIn('href="https://www.post.japanpost.jp/service/send/domestic/option/sokutatsu/"', r)
        self.assertNotIn("からあとに出すときは、速達", t)  # 終わりのない勧め方をしない
        # 間に合うと言い切らない
        for never in ("必ず間に合", "確実に届", "間に合います"):
            self.assertNotIn(never, self.sec)

    def test_last_days_point_to_the_office_counter_without_promising(self):
        """1月3日・4日の人：郵便では届かないおそれ。窓口の時間を書く。窓口で はがきを出せるかは言い切らない。"""
        t = self.text(row(self.hagaki, "1月3日・4日になったとき"))
        for must in ("1月3日（日）からあとに出す郵便は、速達でも1月4日（月）に届かないおそれがあります（当サイトの判断です）",
                     "1月4日（月）の8時30分〜17時15分", "急ぐときは郵送か窓口で手続きするよう案内されています（日本年金機構）",
                     "当サイトでは確かめられていません", "1月4日（月）の朝に、給付金専用ダイヤルか年金事務所に電話で確かめてください",
                     "電話がつながりにくいことがあります", "開いている時間のうちに窓口で聞いてください（当サイトの判断です）",
                     "年金事務所を探す"):
            self.assertIn(must, t)
        self.assertIn('href="https://www.nenkin.go.jp/section/soudan/index.html"', row(self.hagaki, "1月3日・4日になったとき"))
        # 窓口で言う文
        self.assertIn("年金事務所の窓口に持って行って出せますか。1月4日に窓口で出したら、10月分から受け取れますか。", self.hagaki)

    def test_lost_postcard(self):
        r = row(self.hagaki, "はがきの請求書が見当たらないとき")
        for must in ("9月に緑の封筒で届いた", "「お知らせ」のはがきは、請求書ではありません", "請求書をなくしたときは",
                     'href="https://www.nenkin.go.jp/shinsei/jukyu/sonota-kyufu/shienkyufukin/seikyu.html"',
                     "基礎年金番号かマイナンバー・氏名・生年月日・住所・電話番号・出す日",
                     "窓口に持って行くことも、郵送することもできます", "カードの表と裏のコピー",
                     "12月29日〜1月3日が休み", 'href="https://www.nenkin.go.jp/section/soudan/index.html"'):
            self.assertIn(must, r)

    def test_people_who_already_claimed_are_told_not_to_send_again(self):
        t = self.text(row(self.hagaki, "すでに電子申請で出した人"))
        for must in ("「年金生活者支援給付金を請求する（完了）」の画面まで進んだ人は、申請が終わっています",
                     "はがきを郵送する必要はありません", "通常どおり審査されています", "受け付けた日から1〜2か月後に郵送で届きます",
                     "画面で確かめられず", "完了の画面まで進んだか分からない人は、給付金専用ダイヤルか年金事務所で確かめてください",
                     "どちらも12月29日〜1月3日は休み", "1月4日（月）の8時30分"):
            self.assertIn(must, t)
        # 二重に出すよう勧める文がない
        for never in ("念のため郵送", "もう一度出してください", "両方出"):
            self.assertNotIn(never, self.sec)

    def test_stop_notice_and_forecast(self):
        t = self.text(row(self.hagaki, "電子申請は停止中"))
        for must in ("電子申請は、いま使えません", "再開の時期は決まっていません（日本年金機構）",
                     "12月29日の午前0時〜1月4日の午前8時30分の予定", "計画的に止まります（厚生労働省）",
                     # 再開の見込みは、言った所の名前と条件を付けて書く。決まった日としては書かない
                     "デジタル庁は、調査が終わりしだい、2027年1月のできるだけ早い時期の再開を目指すとしています",
                     "再開を待たずに、郵送で出してください"):
            self.assertIn(must, t)
        for never in ("再開します", "再開される予定", "復旧します"):
            self.assertNotIn(never, self.sec)

    def test_people_who_got_the_postcard_at_65_have_another_deadline(self):
        t = self.text(row(self.hagaki, "65歳になる月に届いた人"))
        for must in ("この場合の期限は、1月4日ではありません", "65歳になって3か月以内に請求すれば、65歳になった月の翌月分から",
                     "電子申請はいま使えません", "郵送で出してください"):
            self.assertIn(must, t)

    def test_every_now_is_dated(self):
        """「いま」と書いた文は、再開すると古くなる。節の最初の文と、「いま」のある行には、確かめた日を付ける。"""
        chunks = [self.text(self.lead)] + [self.text(v) for _, v in re.findall(r"<div><dt>(.*?)</dt><dd>(.*?)</dd></div>", self.hagaki, re.S)]
        dated = 0
        for c in chunks:
            if re.search(r"いま(?:、|は|使え)", c):  # 「…ていません」の中の「いま」は数えない
                self.assertRegex(c, KAKUNIN, c[:30])
                dated += 1
        self.assertGreaterEqual(dated, 3)

    def test_dates_are_absolute_not_relative(self):
        """あとで読む人に古くならないよう、「今日」「明日」「本日」で日を指さない（確認した日は日付で書く）。"""
        t = self.text(self.lead) + self.text(self.hagaki)
        for word in ("今日", "明日", "本日", "あさって"):
            self.assertNotIn(word, t)

    def test_sources_checked_and_watched(self):
        import make_korei
        hosts = {"https://www.nenkin.go.jp/": ("portalStop", "portalFaq", "kyufukinHagaki", "kyufukinLeaflet", "kyufukinA4",
                                               "nenkinJimusho", "nenkinKyugyobi", "nenkinMochimono", "kyufukinKuriage", "kyufukin65"),
                 "https://www.digital.go.jp/": ("digitalPress",), "https://www.mhlw.go.jp/": ("mhlwPortalStop",),
                 "https://www.post.japanpost.jp/": ("yubinNenmatsu", "yubinChien", "yubinSokutatsu", "yubinNissu", "yubinShimekiri", "yubinRyokin")}
        for host, keys in hosts.items():
            for key in keys:
                name, url, checked = make_korei.SRC[key]
                self.assertTrue(url.startswith(host), key)
                self.assertGreaterEqual(checked, "2026-12-28", key)  # あとで確かめ直した日に変えてよい
                self.assertIn(url.replace("&", "&amp;"), self.page, key)
                self.assertNotIn("来年", name, key)  # 出典の説明も、あとで読む人に古くならない書き方にする
        watch = json.loads((ROOT / "config" / "watch.json").read_text(encoding="utf-8"))
        urls = {p["url"] for p in watch["pages"]}
        for key in ("portalStop", "portalFaq"):  # 再開の知らせに気づけるよう、見張りに入れる
            self.assertIn(make_korei.SRC[key][1], urls, key)

    def test_revised_date_is_shown(self):
        import make_korei
        self.assertIn(f"{make_korei.UPDATED}作成、{make_korei.REVISED}更新", self.page)
        self.assertGreaterEqual(make_korei.REVISED.replace("年", "-").replace("月", "-").replace("日", ""), "2026-12-28")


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
