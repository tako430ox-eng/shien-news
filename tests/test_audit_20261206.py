"""2026-12-06 公開ページ別点検（外部AI、df7d8ff）とその追加点検の照合と直し。記録は docs/audit-20261206.md。"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "pages"


def html(path):
    return (PAGES / path / "index.html").read_text(encoding="utf-8")


def section(t, sid, end="</section>"):
    s = t.index(f'id="{sid}"')
    return t[s:t.index(end, s)]


class TestAudit20261206Urgent(unittest.TestCase):
    """① 緊急の時間・行き先と、申請待ちの食住。"""

    def test_seikatsuhogo_waiting_food_and_shelter(self):
        """結果待ちの欄で、つなぎ貸付より先に「今日の食べ物・寝る場所」を福祉事務所へすぐ伝えることを書く。"""
        t = section(html("seikatsuhogo"), "ato")
        food = t.index("今日の食べ物・寝る場所がない")
        loan = t.index("臨時特例つなぎ資金貸付")
        self.assertLess(food, loan)
        self.assertIn("生活保護法第25条", t)
        # つなぎ貸付は対象が限られることを書く
        for must in ("住まいのない離職者", "本人名義の金融機関の口座", "10万円"):
            self.assertIn(must, t)

    def test_yorisoi_press_1_and_fukushima(self):
        """役所につながらないときの案内：福島県からの番号と、音声案内の1を、その場に書く。翌朝と言い切らない。"""
        for p in ("seikatsuhi", "seikatsuhogo", "shitsugyo"):
            t = html(p)
            self.assertNotIn("翌朝", t, p)
            i = t.index("役所につながらない")
            ctx = t[i:i + 700]
            self.assertIn('tel:0120279226', ctx, p)
            self.assertIn("<b>1</b>", ctx, p)
            self.assertIn("次に役所が開く日", ctx, p)

    def test_gaikoku_dv_chat_and_fresc_phone(self):
        t = html("gaikoku")
        k = t[t.index('id="kinkyu"'):t.index("</div>", t.index('id="kinkyu"'))]
        self.assertIn("電話は日本語だけ", k)
        self.assertIn("soudanplus.jp/en/", k)
        d = section(t, "doko")
        self.assertIn("日本語（1）と英語（2）", d)
        self.assertIn("総合案内", d)

    def test_hanarete_navi_hours_chat_and_traces(self):
        t = html("hanarete")
        k = t[t.index('id="kinkyu"'):t.index("</div>", t.index('id="kinkyu"'))]
        self.assertIn("つながった窓口の受付時間内", k)
        self.assertIn("DV相談＋のチャット", k)
        c = t[t.index('id="konseki"'):t.index("</div>", t.index('id="konseki"'))]
        self.assertIn("閲覧履歴）と、このサイトで保存した内容は消えません", c)  # 2026-12-07 保存と「戻る」のことを足した
        self.assertIn("アドレスの末尾", c)
        self.assertIn("そのセンターの受付時間内", section(t, "sodan"))

    def test_sake_gamble_youth_panel_order(self):
        """年齢を答えない人には、地域の相談窓口を先に、20歳未満の相談先を後に出す。子ども向けにチャットも示す。"""
        t = html("sake-gamble")
        self.assertIn("${state.age==='young'?youthHelp():''}", t)
        self.assertIn("${refs('map')}</section>${state.age!=='adult'&&state.age!=='young'?youthHelp():''}", t)
        self.assertNotIn("${state.age!=='adult'?`<div class=\"panel\"><h3>年齢を問わず", t)
        self.assertIn("https://childline.or.jp/chat/", t)

    def test_korei_kyufukin_deadline_and_supplement(self):
        """令和8年9月送付分の 令和9年1月4日（到着）でさかのぼる例外と、補足的給付金の調整。"""
        t = section(html("korei"), "kyufukin")
        for must in ("令和9年1月4日（月）までに日本年金機構に届けば", "令和8年10月分にさかのぼって",
                     "消印）ではなく", "1月5日以降に届いたとき", "請求書をなくしたときは",
                     "826,500円", "補足的"):  # 電子申請の案内は 2026-12-28 に外した（tests/test_portal_stop_20261228.py）
            self.assertIn(must, t)


class TestAudit20261206Benefits(unittest.TestCase):
    """③ 給付の対象・期限を誤解させる文。"""

    def test_byouki_partial_pay_jikou_nyuin_teishutsu(self):
        t = html("byouki")
        k = section(t, "kyugyo")
        self.assertIn("差額が出ます", k)
        self.assertIn("日ごとに、その翌日から2年", k)
        self.assertIn("減っています", k)
        self.assertIn("入院と外来で別", section(t, "iryouhi"))
        n = section(t, "nagaku")
        self.assertIn("第3号被保険者", n)
        self.assertIn("請求書の出し先", n)

    def test_kosodate_disability_age(self):
        self.assertIn("法令で決められた程度の障害がある子どもは20歳未満", html("kosodate"))
        self.assertNotIn("（障害のある子どもは20歳未満）", html("kosodate"))

    def test_shogai_18_19_and_meals(self):
        t = html("shogai")
        self.assertIn("施設に入所する18歳・19歳", t)
        self.assertIn("20歳以上で入所施設", t)
        self.assertIn("食費・光熱水費などは別", t)

    def test_sasaeru_tenkyo_appeal_deadlines(self):
        t = html("sasaeru/oya-yachin")
        self.assertIn("家計全体の支出が減る", t)
        self.assertIn("2年以内", t)
        self.assertNotIn("家賃の安い住まいへの引っ越し費用の補助", t)
        for p in ("sasaeru/seikatsuhogo", "seikatsuhogo"):
            self.assertIn("決定した機関によって申し立て先が違う", html(p), p)
        s = html("sasaeru/shitsugyo-yachin")
        self.assertIn("任意継続の申し出は20日以内で、会社の健康保険だった人だけ", s)

    def test_wakamono_month_and_school(self):
        t = section(html("wakamono"), "gakuhi")
        self.assertIn("申し込んだ月の分から", t)
        self.assertIn("振り込まれるという意味ではありません", t)
        self.assertIn("入学した月の分から", t)
        self.assertIn("納付を待ってもらえるか", t)


class TestAudit20261206Links(unittest.TestCase):
    """④ 電話番号なしの文字相談と、紹介の導線。"""

    def test_text_consultation_next_to_sumakoma(self):
        for p in ("seikatsuhi", "byouki", "tatenaoshi", "shigoto", "shitsugyo", "yachin"):
            t = html(p)
            i = t.index("すまこま。")
            self.assertIn("https://comarigoto.jp/", t, p)
            self.assertIn("電話番号を持っていない・使えない", t, p)

    def test_denwa_absent_anchor(self):
        d = html("sasaeru/denwa")
        self.assertIn('<div class="say" id="fuzai" tabindex="-1"><p class="say-h">本人がその場にいないとき</p>', d)
        for p in ("sasaeru/oya-yachin", "sasaeru/shitsugyo-yachin"):
            self.assertIn('sasaeru/denwa/#fuzai"', html(p), p)

    def test_unei_and_host_root(self):
        u = (PAGES / "unei.html").read_text(encoding="utf-8")
        self.assertIn("<b>https://tako430ox-eng.github.io/</b>", u)
        h = (ROOT / "host-root" / "index.html").read_text(encoding="utf-8")
        # 2026-12-10 host-root を作り直し、一覧へのリンク1行の代わりに、全部の入口をその場に並べた（tests/test_host_root_20261210.py）
        for slug in ("byouki", "seikatsuhogo", "kosodate", "korei", "gaikoku"):
            self.assertIn(f'href="/shien-news/{slug}/"', h)

    def test_about_share_links(self):
        b = (ROOT / "scripts" / "build.py").read_text(encoding="utf-8")
        s = b[b.index('<h2 id="share">'):b.index("<h2>種類の見方</h2>")]
        self.assertIn('href="seikatsuhi/"', s)
        self.assertIn('href="index.html#guides-h"', s)


if __name__ == "__main__":
    unittest.main()
