"""2026-12-07 「未記載の11項目」を公式資料で照合した反映。記録は docs/review-20261207-official-sources.md。"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "pages"


def html(path):
    return (PAGES / path / "index.html").read_text(encoding="utf-8")


def section(t, sid, end="</section>"):
    s = t.index(f'id="{sid}"')
    return t[s:t.index(end, s)]


class TestOfficialSources20261207(unittest.TestCase):
    def test_4_foreign_appeal_is_split_by_kind_of_decision(self):
        t = html("seikatsuhogo")
        g = t[t.index('<details class="more" id="gaikoku">'):]
        g = g[:g.index("</details>")]
        self.assertIn("決定の種類で分かれます", g)
        self.assertIn("審査請求の対象にならない扱い", g)       # 措置としての保護の決定
        self.assertIn("生活保護法による保護を申請して却下されたとき", g)
        self.assertIn("審査請求ができます", g)
        self.assertIn("棄却", g)                                # できるが、認められない扱い
        self.assertIn("確かめられていません", g)
        self.assertIn("法テラス", g)
        for url in ("tp0119-1_16.pdf", "pref.gunma.jp/page/186471.html", "00ta8829"):
            self.assertIn(url, t)
        # 「外国籍なら一切できない」と読める書き方を残さない
        for page in ("seikatsuhogo", "sasaeru/seikatsuhogo"):
            self.assertNotIn("審査請求の扱いと違います", html(page))

    def test_5_mail_is_a_city_example_not_nationwide(self):
        s = html("seikatsuhogo")
        i = s.index("市の例：狛江市")
        self.assertIn("全国共通の決まりではありません", s[i:i + 80])

    def test_1_2_gaikoku_search_and_period(self):
        t = section(html("gaikoku"), "doko")
        self.assertIn("12_00227.html", t)
        self.assertIn("相談しただけでは、申請したことになりません", t)
        self.assertIn("2か月", t)
        self.assertIn('href="tel:0570013904"', t)
        self.assertIn("オンラインでは申請できません", t)
        self.assertIn("期限のおよそ3か月前から", t)   # 2026-12-08 入管庁の審査Q&A Q22 で確かめた（それまでは未確認で書いていなかった）

    def test_3_chat_hours_keep_both_and_do_not_promise(self):
        t = html("gaikoku")
        k = section(t, "kinkyu", "</div>")
        self.assertIn("12時〜22時", k)
        self.assertIn("24時間受け付けています", k)
        self.assertIn("合っていません", k)
        self.assertIn("48時間以内", t)
        self.assertIn("2022年1月", t)

    def test_6_sumakoma_not_claimed_required(self):
        # 必須かどうかは確かめられていないので、必須とは書かない
        self.assertNotIn("電話番号は必須", html("seikatsuhogo"))

    def test_7_yearly_reports(self):
        t = section(html("kosodate"), "hitorioya")
        self.assertIn("8月1日〜31日", t)
        self.assertIn("市の案内の例：大阪市", t)
        self.assertIn("8月12日〜9月11日", t)
        self.assertIn("原則いりません", t)
        self.assertNotIn("全員", t)

    def test_8_text_consultation_has_conditions(self):
        t = section(html("shogai"), "okane")
        self.assertIn("使える人が決まっています", t)
        self.assertIn("試行中", t)
        self.assertIn("fax.html", t)
        self.assertIn("n_netsoudan.html", t)

    def test_9_10_11_examples_are_labelled(self):
        w = html("wakamono")
        self.assertIn("受付時間は国の案内に書かれていません", w)
        self.assertIn("例：辰野町・苫小牧市", w)
        self.assertIn("道の例：北海道立女性相談支援センター", html("hanarete"))
        for p in ("kosodate", "wakamono"):
            self.assertIn("県の例：沖縄県", html(p))


if __name__ == "__main__":
    unittest.main()
