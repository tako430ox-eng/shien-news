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
        self.assertIn("閲覧履歴）は消えません", c)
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
                     "消印）ではなく", "1月5日以降に届いたとき", "請求書をなくしたときは", "電子申請",
                     "826,500円", "補足的"):
            self.assertIn(must, t)


if __name__ == "__main__":
    unittest.main()
