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

    N1225 = "https://www.nenkin.go.jp/oshirase/taisetu/kojin/2026/202612/1225.html"
    MHLW_R = "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/0000160564_00056.html"

    def setUp(self):
        self.t = html("shitsugyo")
        sec = self.t[self.t.index('id="hellowork"'):]
        start = sec.index('<h3 id="rishokuhyo-myna">')
        # 離職票をマイナポータルで受け取ることにしていた人の欄（見出しから、持ち物の見出しの前まで）
        self.note = sec[start:sec.index('<h3 id="hw-mochimono">ハローワークへの持ち物</h3>', start)]
        self.hw = sec[:sec.index('<h3 id="hw-mochimono">ハローワークへの持ち物</h3>')]

    def test_nenkin_switch_keeps_14_days_and_points_to_the_municipal_office(self):
        """14日以内の期限は、畳んだ行の外にも中にも残す。電子申請は勧めず、市区町村の窓口へ。"""
        summary, body = disclosure_parts(self.t, "nenkin-1go")
        self.assertIn("期限：退職日の翌日から14日以内に、住んでいる市区町村の役所へ。", summary)
        # 閉じたままでも見える要点にも、確かめた日を付ける（あとで読む人が、いまも止まっているかを判断できるように）
        self.assertRegex(summary, "電子申請は、いま使えません" + KAKUNIN)
        for must in ("退職日の翌日から14日以内", "14日目が役所の休みと重なるときは、期限と届け出方法を市区町村に確かめてください",
                     "マイナポータルからの電子申請は、いま使えません", "に確認",
                     "再開を待たずに、市区町村の国民年金の窓口に届け出てください",
                     "再開したときは、日本年金機構のホームページで知らされます",
                     "郵送で出すときの送り先と出し方は、市区町村に確かめてください",
                     "マイナンバーを書いた届書を郵送するときは、本人確認書類の写しを添えます",
                     "基礎年金番号が分かる書類", "マイナンバーカード",
                     # マイナンバーカードがない人の持ち物（日本年金機構のページの3つ目の道）
                     "どちらもない人は、マイナンバーが分かる書類（通知カードか、マイナンバーが載った住民票の写し。通知カードは、名前や住所が住民票と同じ場合だけ）と、本人確認書類（運転免許証など）の両方（日本年金機構）",
                     # 公式の言い方に合わせる（急ぐ人は郵送か窓口で、／ダウンロードが難しいとき）
                     "日本年金機構は、急ぐときは郵送か窓口で手続きするよう案内しています",
                     "様式をダウンロードするのが難しいときは、年金事務所に連絡すると送ってもらえます（日本年金機構）",
                     f'href="{self.N1225}"',
                     'href="https://www.nenkin.go.jp/shinsei/kokunen/kanyu/kanyu.html"',
                     "リンク先の電子申請の案内は、止まっている間は使えません",
                     'href="#hw-junban"'):
            self.assertIn(must, body)
        # 期限が延びたとは書かない。見つからなかった、とだけ書く
        self.assertIn("期限を延ばすという発表は、日本年金機構・厚生労働省・デジタル庁のページで見つかりませんでした", body)
        for never in ("期限は延び", "延長され", "14日を過ぎても届け出", "電子申請が使えない間は、郵送か窓口で", "印刷が難しいとき"):
            self.assertNotIn(never, body)

    def test_nenkin_switch_says_what_to_do_on_closed_days_and_after_day_14(self):
        """役所が休みの日に読む人と、14日を過ぎてしまった人にも、次にすることがある。"""
        summary, body = disclosure_parts(self.t, "nenkin-1go")
        for must in ("役所が休みの日</b>は、窓口で届け出られません",
                     "役所が開く最初の日に、窓口へ行ってください（当サイトの判断です）",
                     # 条文には、別の定めがあるときを除く、というただし書きがある。言い切らない
                     "原則として、その休みの翌日が期限とみなされます（地方自治法第4条の2第4項）",
                     "自分の期限の日は、市区町村に確かめてください",
                     "14日を過ぎてしまった人</b>も、届け出が要ります",
                     "できるだけ早く市区町村の窓口に届け出てください（日本年金機構）"):
            self.assertIn(must, body)
        # この2つは、どうするかが決まる文なので、延長の発表が見つからないという文より前に置く
        self.assertLess(body.index("役所が休みの日</b>"), body.index("14日を過ぎてしまった人</b>"))
        self.assertLess(body.index("14日を過ぎてしまった人</b>"), body.index("期限を延ばすという発表は"))

    def test_nenkin_switch_does_not_wait_for_the_rishokuhyo(self):
        """離職票が手元にない人が、離職票を待って14日の届け出を遅らせないようにする。"""
        summary, body = disclosure_parts(self.t, "nenkin-1go")
        # 最初の段落に書く（離職票が要ることがある、という文のすぐあと。下の箇条まで読まない人にも届くように）
        first_p = body[body.index("<p>"):body.index("</p>")]
        self.assertIn("辞めた日が分かる書類が必要な場合があります（日本年金機構）。離職票がまだ手元にない人も、離職票を待たずに期限までに窓口へ行き、"
                      "辞めた日が分かるほかの書類でよいかを聞いてください（当サイトの判断です）。", first_p)
        # 行の途中から、遠くの行や欄へ飛ばさない（飛んだ先から戻れず、持ち物の箇条を読み落とす）。
        # 離職票についての行き先は、持ち物の箇条の最後に1つだけ。紙で受け取る人にも当てはまる「手続きの順番」へ
        self.assertNotIn('href="#say_yakusho_d"', body)
        self.assertNotIn('href="#rishokuhyo-myna"', body)
        self.assertEqual(body.count('href="#hw-junban"'), 1)
        self.assertLess(body.index("窓口に持って行くもの"), body.index('href="#hw-junban"'))
        self.assertIn("離職票が届かないときにすることは、<a href=\"#hw-junban\">ハローワークの「手続きの順番」</a>の1にあります。", body)
        self.assertEqual(self.t.count('id="hw-junban"'), 1)
        self.assertIn('<h3 id="hw-junban">手続きの順番</h3>', self.hw)
        # 役所で言う文に、そろっていない書類の聞き方がある
        say = self.t[self.t.index('id="say_yakusho"'):]
        self.assertIn("今日そろっていない書類があれば、何を、いつまでに持ってくればよいか教えてください。", say[:say.index("</p>")])
        # 状況を選んだあとに出る、年金の手続きの文と期限の行にも、電子申請が使えないことを入れる
        self.assertRegex(self.t, r'役所で国民年金に切り替える（下の「市区町村の役所で」の文が使えます）。マイナポータルからの電子申請は、いま使えません' + KAKUNIN)
        self.assertRegex(self.t, r'note: municipalDateNote\(d14\) \+ "マイナポータルからの電子申請は、いま使えません' + KAKUNIN)

    def test_no_live_offer_of_pension_e_application_anywhere_on_the_page(self):
        for never in ("電子申請</a>もできます", "電子申請でもできます", "denshibenri_kojin/denshibenri_kojin/shinsei_kojin.html",
                      "denshibenri_kojin/shinseisho/menjo_shinseisho.html"):
            self.assertNotIn(never, self.t)

    def test_menjo_says_where_to_apply_without_e_application(self):
        summary, body = disclosure_parts(self.t, "menjo")
        self.assertIn("申請先：役所の国民年金の窓口か、年金事務所。郵送でも出せます。", body)
        self.assertRegex(body, r"電子申請は、いま使えません</b>（日本年金機構。202[67]年\d{1,2}月\d{1,2}日に確認）")
        for must in (f'href="{self.N1225}"', 'href="https://www.nenkin.go.jp/shinsei/kokunen/menjoyuyo/menjo.html"',
                     "リンク先の電子申請の案内は、止まっている間は使えません",
                     "マイナンバーを書いた申請書を郵送するときは、本人確認書類の写しを添えます",
                     "免除・納付猶予は、退職から14日を過ぎても申請できます", 'href="#rishokuhyo-myna"',
                     "再開したときは、日本年金機構のホームページで知らされます",
                     "様式をダウンロードするのが難しいときは、年金事務所に連絡すると送ってもらえます"):
            self.assertIn(must, body)
        # 状況を選んだあとに出る「あなたの手続き」の文も同じ
        self.assertRegex(self.t, r'where: "市区町村の役所（国民年金の窓口）か年金事務所。郵送でも出せます。電子申請は、いま使えません' + KAKUNIN + '"')

    def test_rishokuhyo_branches_issued_or_not(self):
        """離職票をマイナポータルで受け取ることにしていた人：発行済みなら窓口で受け取る／未確認ならハローワークに問い合わせる。"""
        note = self.note
        for must in ("離職票をマイナポータルで受け取ることにしていた人へ</h3>", "いま、ハローワークは離職票をマイナポータルに送れません",
                     f'href="{self.MHLW_R}"', "離職票がもう発行されているか",
                     "発行されていると分かったとき：", "窓口で離職票を受け取れます", "基本手当の手続きもできます",
                     "まだ発行されていない、分からない、会社と連絡が取れないとき：",
                     "厚生労働省のお知らせには、この場合のことは書かれていません",
                     "いま住んでいる所を受け持つハローワークに問い合わせてください",
                     "本人確認の書類と、退職したことが分かる書類（退職証明書など）",
                     "12月29日〜1月3日", "来所の受付が16時までです（厚生労働省）",
                     # 時間は、出典の言い方のまま（最初の手続きは16時までを勧める）。電話で確かめるのは当サイトの判断
                     "雇用保険の最初の手続きは、平日の8時30分〜16時に来るよう勧められています",
                     "16時より前に着くように行き、過ぎそうなときは、行く前に電話で確かめてください（当サイトの判断です）",
                     "マイナポータルの停止についての厚生労働省のお知らせには、この場合のことは書かれていません",
                     # 欄の中から、ハローワークを探せる
                     'href="https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/koyou_roudou/koyou/hellowork.html"',
                     'href="#say_kaisha_d"', 'href="#say_hw_d"',
                     "紙の離職票を会社から受け取る人には、この案内は当てはまりません"):
            self.assertIn(must, note)
        self.assertRegex(note, r"厚生労働省のお知らせ</a>。202[67]年\d{1,2}月\d{1,2}日に確認）")
        # 待たずに進める理由は、公式の文と、当サイトの判断を分けて書く
        self.assertIn("求職の申込みをしてから始まります（厚生労働省）", note)
        self.assertIn("そのぶん始まりが遅くなります（当サイトの判断です）", note)
        # 紙で受け取る人への1行は、見出しのすぐ下（最初の段落）に置き、持ち物へ進めるようにする
        first_p = note[note.index("<p>"):note.index("</p>")]
        self.assertIn("紙の離職票を会社から受け取る人には、この案内は当てはまりません", first_p)
        self.assertIn('href="#hw-mochimono"', first_p)
        # 発行されているか分からない人の行は、することを先に書き、言う文へのリンクを付ける
        li3 = note[note.index("<li><b>まだ発行されていない、分からない、会社と連絡が取れないとき：</b>"):]
        li3 = li3[:li3.index("</li>")]
        self.assertLess(li3.index("ハローワークに問い合わせてください"), li3.index("この場合のことは書かれていません"))
        self.assertIn('href="#say_hw_d"', li3)
        # 分かれ道は畳まない。紙で受け取る人の邪魔をしないよう、手続きの順番（1〜5）の後ろ、持ち物の前に置く
        self.assertNotIn("<details", note)
        self.assertNotIn("data-disclosure", note)
        self.assertEqual(self.t.count('id="rishokuhyo-myna"'), 1)
        self.assertLess(self.hw.index("<ol>"), self.hw.index('<h3 id="rishokuhyo-myna">'))
        # 手続きの順番の1に、分かれ道への案内を置く。離職票が届かないときの、前からの案内も残す
        step1 = self.hw[self.hw.index("<ol>"):self.hw.index("</li>", self.hw.index("<ol>"))]
        self.assertIn("届かないとき、会社と連絡が取れないときは、会社に聞くだけで待たずに、住んでいる地域のハローワークに問い合わせてください", step1)
        self.assertRegex(step1, "マイナポータルで受け取ることにしていた人</b>は、いま届きません" + KAKUNIN)
        self.assertIn('href="#rishokuhyo-myna"', step1)
        # 手続きの順番の2から、欄を飛ばして持ち物へ行ける
        step2 = self.hw[self.hw.index("<li>住所地のハローワークで"):]
        self.assertIn('<a href="#hw-mochimono">', step2[:step2.index("</li>")])
        self.assertEqual(self.t.count('id="hw-mochimono"'), 1)

    def test_rishokuhyo_note_is_reachable_and_scripts_match(self):
        """答える前の一覧、書類がそろわないとき、状況を選んだあとの札から、この欄へ行ける。言う文も、発行済み／未確認で分ける。"""
        self.assertGreaterEqual(self.t.count('href="#rishokuhyo-myna"'), 5)
        today = self.t[self.t.index('id="todayOut"'):self.t.index('id="datesOut"')]
        self.assertRegex(today, "離職票をマイナポータルで受け取ることにしていた人は、いま届きません" + KAKUNIN)
        self.assertIn('href="#rishokuhyo-myna"', today)
        self.assertIn('["#rishokuhyo-myna", "離職票をマイナポータルで受け取ることにしていた人へ"]', self.t)
        self.assertIn("離職票はマイナポータルで受け取ることにしていましたが、いま届きません。会社には、発行済みと確かめました。窓口で受け取りたいです。", self.t)
        self.assertIn("発行されているかを、会社に確かめられていません。どうすればよいか教えてください。", self.t)
        self.assertIn("離職票は、もう発行されていますか。ハローワークから「離職証明書（事業主控）」を受け取っていますか。", self.t)
        # 言う文の行は欄から遠い（画面7〜10枚ぶん下）。行の中から欄へ戻れるようにする。文の中のリンクにする
        for did in ("say_hw_d", "say_kaisha_d"):
            summary, body = disclosure_parts(self.t, did)
            self.assertIn('マイナポータルで受け取ることにしていた人の手順は、<a href="#rishokuhyo-myna">離職票をマイナポータルで受け取ることにしていた人へ</a>にあります。', body, did)
        self.assertRegex(self.t, "マイナポータルで受け取ることにしていた人は、いま届きません" + KAKUNIN
                         + "。会社に発行済みか確かめ、発行済みなら、いま住んでいる所を受け持つハローワークの窓口で受け取れます")

    def test_nini_keizoku_e_application_has_a_fallback(self):
        """任意継続の電子申請：マイナポータルから資格の情報を取り込むので、期限が近い人に切り替えの余地を残す。止まっているとは書かない。"""
        sec = self.t[self.t.index('id="opt-nini"'):]
        dd = row(sec[:sec.index("</section>")], "電子申請で出すとき")
        for must in ("17時15分以降に送信を完了すると翌営業日受付です", "保険の資格の情報をマイナポータルから取り込みます（協会けんぽ）",
                     "協会けんぽのページに書かれていません", "（当サイトの判断です）",
                     "2026年12月29日の午前0時から2027年1月4日の午前8時30分まで（予定）",
                     # 期限の日に送れないとき（郵送は必着なので、その日に出しても届かない）
                     "郵送に切り替えても期限までに届く日のうちに試すか、先に",
                     "期限の日に送るときは、朝のうちに試し、送れないと分かったら、すぐ担当支部に電話して、その日のうちに窓口へ持って行けるかを聞いてください"
                     "（当サイトの判断です。必着なので、その日に出した郵便は間に合いません）",
                     'href="https://www.kyoukaikenpo.or.jp/about/about_kenpo/location/branches/"',
                     "支部の電話と窓口の受付は、平日の8時30分〜17時15分です（協会けんぽ）"):
            self.assertIn(must, dd)
        # 支部の窓口に任意継続の申出書を出せるとは、協会けんぽのページに書かれていない。出せると言い切らず、聞くように書く
        self.assertNotIn("窓口に切り替え", dd)
        self.assertNotIn("窓口に出せます", dd)
        self.assertRegex(dd, "書かれていません" + KAKUNIN)
        for never in ("協会けんぽの電子申請は、いま使えません", "協会けんぽの電子申請は停止"):
            self.assertNotIn(never, self.t)

    def test_dates_are_absolute_not_relative(self):
        summary, body = disclosure_parts(self.t, "nenkin-1go")
        for part in (body, self.note):
            text = re.sub(r"<[^>]+>", "", part)
            for word in ("今日", "明日", "本日", "あさって", "来年", "今年"):
                self.assertNotIn(word, text)

    def test_now_statements_carry_the_check_date(self):
        """「いま使えません」「いま届きません」と書いた文には、確かめた日を付ける（窓口で言う文の中は除く）。"""
        text = re.sub(r"<[^>]+>", "", self.t)
        for m in re.finditer(r"いま(?:使えません|届きません|、ハローワークは離職票をマイナポータルに送れません)", text):
            tail = text[m.end():m.end() + 160]
            if tail.startswith("。会社には") or tail.startswith("。発行されているかを") or tail.startswith("。離職票は、もう"):
                continue  # 窓口や会社で読み上げる文
            self.assertRegex(tail, KAKUNIN, text[max(0, m.start() - 40):m.end() + 60])

    def test_sources_checked_and_watched(self):
        import make_shitsugyo
        for key, host in (("portalStop", "https://www.nenkin.go.jp/"), ("portalFaq", "https://www.nenkin.go.jp/"),
                          ("nenkinYoshiki", "https://www.nenkin.go.jp/"), ("menjoYoshiki", "https://www.nenkin.go.jp/"),
                          ("nenkinMitodoke", "https://www.nenkin.go.jp/"), ("nenkinKyugyobi", "https://www.nenkin.go.jp/"),
                          ("nenkinKirikae", "https://www.nenkin.go.jp/"), ("nenkinMenjo", "https://www.nenkin.go.jp/"),
                          ("mhlwPortalStop", "https://www.mhlw.go.jp/"), ("mhlwRishokuhyo", "https://www.mhlw.go.jp/"),
                          ("kihonQA", "https://www.mhlw.go.jp/"), ("hwList", "https://www.mhlw.go.jp/"),
                          ("digitalPress", "https://www.digital.go.jp/"),
                          ("kenpoDenshiTejun", "https://www.kyoukaikenpo.or.jp/"), ("kenpoDenshiFaq", "https://www.kyoukaikenpo.or.jp/"),
                          ("niniBranches", "https://www.kyoukaikenpo.or.jp/"),
                          ("kyujitsuHou", "https://laws.e-gov.go.jp/"), ("localHoliday", "https://laws.e-gov.go.jp/")):
            name, url, checked = make_shitsugyo.SRC[key]
            self.assertTrue(url.startswith(host), key)
            self.assertGreaterEqual(checked, "2026-12-28", key)  # あとで確かめ直した日に変えてよい
            self.assertIn(url.replace("&", "&amp;"), self.t, key)
            self.assertNotIn("来年", name, key)
        # 厚生労働省のQ&Aは、出典の一覧に1回だけ出す（開庁時間の出典を別の名前で足して、同じ URL が2回並んでいた）
        urls = [u for _, u, _ in make_shitsugyo.SRC.values()]
        self.assertEqual(urls.count(make_shitsugyo.SRC["kihonQA"][1]), 1)
        # 出典の名前は、公式のページの題名に合わせる
        self.assertIn("マイナポータルの障害・メンテナンスに伴う「ねんきんネット」等の一部機能制限のお知らせ", make_shitsugyo.SRC["portalStop"][0])
        self.assertIn("【個人の方向け】マイナポータルのメンテナンスに伴う年金の手続きについて", make_shitsugyo.SRC["portalFaq"][0])
        watch = json.loads((ROOT / "config" / "watch.json").read_text(encoding="utf-8"))
        watched = {p["url"] for p in watch["pages"]}
        for key in ("portalStop", "portalFaq", "mhlwRishokuhyo"):
            self.assertIn(make_shitsugyo.SRC[key][1], watched, key)

    def test_revised_date_is_shown(self):
        import make_shitsugyo
        self.assertIn(f"{make_shitsugyo.UPDATED}作成、{make_shitsugyo.REVISED}更新", self.t)
        self.assertGreaterEqual(make_shitsugyo.REVISED.replace("年", "-").replace("月", "-").replace("日", ""), "2026-12-28")


if __name__ == "__main__":
    unittest.main()
