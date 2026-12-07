"""2026-12-04 初見レビュー（外部AI、確認コミット 972e3a9）の指摘のうち、直したものを確かめる。
記録：docs/review-20261204-first.md

- R1 役所の夜間対応が得られないときの次の手（生活費・失業）
- R2 失業ページの畳んだ欄の、判断を左右する条件・期限・返済の注意を見出しに出す
- R3 代わりに電話する文が「家賃が払えなくなり／仕事を失い」を前提にしていた
- R4 電気などが止まったあとの人にも、止まる前の文だけを出していた
- R5 生活保護の相談文に、親族への連絡の心配が必ず入っていた
- R6 夜間の督促の説明から、対象・正当な理由・時間帯が落ちていた
- R7 188 のボタンの近くに、つながらない電話と受付の注意がなかった
- R8 「分からない」を選んだだけで「いくつか困っている」と言う文になっていた
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEIKATSUHI = (ROOT / "pages/seikatsuhi/index.html").read_text(encoding="utf-8")
SHITSUGYO = (ROOT / "pages/shitsugyo/index.html").read_text(encoding="utf-8")
DENWA = (ROOT / "pages/sasaeru/denwa/index.html").read_text(encoding="utf-8")
HOGO = (ROOT / "pages/sasaeru/seikatsuhogo/index.html").read_text(encoding="utf-8")
CSS = (ROOT / "assets/site.css").read_text(encoding="utf-8")


def says(html: str) -> list[str]:
    """コピーできる「そのまま言う文」の本文だけ。"""
    return re.findall(r'<div class="say"(?: id="(?!iu")[^"]+" tabindex="-1")?><p class="say-h">[^<]*</p><p id="say_[^"]+">(.*?)</p>', html, re.S)


def section(html: str, sid: str) -> str:
    m = re.search(rf'<section class="situation stack" id="{sid}".*?</section>', html, re.S)
    assert m, sid
    return m.group(0)


class TestReview20261204First(unittest.TestCase):
    def test_r1_night_next_step(self):
        safety = re.search(r'<div class="urgent-folds" id="kinkyu">.*?</div>', SEIKATSUHI, re.S).group(0)
        for html in (safety, section(SEIKATSUHI, "shokuhi"), re.search(r'<div class="urgent-folds" id="kinkyu">.*?</div>', SHITSUGYO, re.S).group(0)):
            self.assertIn("役所につながらない", html)
            self.assertIn('href="tel:0120279338"', html)
            self.assertIn("暮らしの困りごと", html)
            self.assertIn("用意してもらえるとは限りません", html)  # 泊まる場所を約束しない

    def test_r2_folded_conditions_in_summary(self):
        keys = re.findall(r'<details class="more" id="(\w+)"><summary>[^<]*<span class="more-key">([^<]+)</span></summary>', SHITSUGYO)
        got = dict(keys)
        # 保険料の軽減（#keigen）は、2026-12-07 に「会社の健康保険だった人」の行の中へ開いたまま移した（畳んだ中に畳んだ欄を入れない）。条件は見出しのすぐ下。
        self.assertIn('<h4 id="keigen">解雇・雇止め・病気などで辞めた人は、国民健康保険料が大きく軽くなる場合があります</h4>\n<p>離職の時に65歳未満の人が対象で、申請が必要です。</p>', SHITSUGYO)
        self.assertIn("世帯主と配偶者の所得", got.get("menjo", ""))
        self.assertIn("50歳未満", got["menjo"])
        self.assertIn("無効", got["menjo"])
        self.assertIn("テキスト代は自己負担", got.get("kyushoku", ""))
        self.assertIn("無料の訓練は受けられます", got["kyushoku"])  # 給付金の条件と訓練の条件を混ぜない
        for summary_head, must in (("住居確保給付金", "原則2年以内"), ("緊急小口資金", "返す必要があります")):
            m = re.search(rf'<summary>[^<]*{summary_head}<span class="more-key">([^<]+)</span></summary>', SHITSUGYO)
            self.assertTrue(m, summary_head)
            self.assertIn(must, m.group(1))
        # 見出しの中の要点は、下線のつかない本文の色（inline-block は下線を受け継がない）
        self.assertRegex(CSS, r"details\.more > summary \.more-key \{[^}]*display: inline-block;[^}]*color: var\(--c-ink\);[^}]*text-decoration: none;")

    def test_r3_proxy_call_does_not_assume_rent_or_job(self):
        first = says(DENWA)[0]
        self.assertNotIn("家賃", first)
        self.assertNotIn("仕事を失", first)
        self.assertIn("生活に困っていて", first)

    def test_r4_utility_already_stopped(self):
        sec = section(SEIKATSUHI, "kounetsu")
        texts = says(sec)
        self.assertEqual(len(texts), 2)
        self.assertIn("止まる予定の日", texts[0])
        self.assertIn("止まっています", texts[1])
        self.assertNotIn("止まる予定", texts[1])

    def test_r5_relatives_only_when_applicable(self):
        texts = says(HOGO)
        base = [t for t in texts if "生活保護" in t]
        self.assertTrue(base)
        for t in base:
            self.assertNotIn("親族", t)
        self.assertTrue(any("連絡されると困る親族" in t for t in texts))
        self.assertIn("親族への連絡が心配なときに、本人が足す文", HOGO)

    def test_r6_collection_hours_scope(self):
        sec = section(SEIKATSUHI, "shakkin")
        self.assertNotIn("夜9時以降に督促の電話をすることは、法律で禁じられています", sec)
        for must in ("貸金業者", "正当な理由なく", "夜9時から朝8時"):
            self.assertIn(must, sec)
        self.assertIn("https://www.fsa.go.jp/ordinary/chuui/yami_leaf/02.html", SEIKATSUHI)

    def test_r7_188_limits_near_button(self):
        today = re.search(r'<div class="today">.*?</div>\s*</div>|<div class="today">.*?<p class="act-aux">.*?</p></div>', section(SEIKATSUHI, "shakkin"), re.S).group(0)
        self.assertIn('href="tel:188"', today)
        self.assertIn("電話リレーサービス", today)
        self.assertIn("年末年始", today)
        self.assertIn("https://www.consumer.go.jp/pio?id=pio_consult_guidance_top", today)

    def test_r8_unknown_does_not_claim_several(self):
        text = says(section(SEIKATSUHI, "wakaranai"))[0]
        self.assertNotIn("いくつか", text)

    def test_heading_says_what_to_do(self):
        self.assertNotIn("返すために、新しく借りない", SEIKATSUHI)
        self.assertIn("借りて返す前に、相談する", SEIKATSUHI)


if __name__ == "__main__":
    unittest.main()
