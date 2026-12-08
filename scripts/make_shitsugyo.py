"""仕事を失った・辞めた人向けの行動支援ページを作る。

出力：pages/shitsugyo/index.html
（pages/ は build.py がそのまま公開先へ写す。サイトマップにも自動で載る）

文章はこのファイルの中にある。直すときはここを直して
  python scripts/make_shitsugyo.py
を実行し、できた pages/shitsugyo/ もいっしょに保存する。テスト TestShitsugyo が一致を確かめる。

決まり（docs/shitsugyo.md に、案内と根拠の対応表がある）
- 制度について書くことは、公式資料（国・日本年金機構・協会けんぽ・自治体）で確かめたものだけ。
  確かめた資料は SRC に、確かめた日と一緒に書き、ページの下に出典として出す。
- 自治体で運用が違うことは「例：〇〇市」と書き、全国一律のようには書かない。
- 当サイトの判断は「当サイトの判断です」と書く。
- 「申請代行」「申請サポート」「受給できます」は使わない（共通デザインの決まり 9）。
- ページを開いただけで外のサーバーに接続するものを入れない。選んだ内容はどこにも送らず、保存もしない。
"""
from __future__ import annotations

import html
from pathlib import Path
from quick_exit import add_note, with_exit
from slim import fold_foot, fold_rows  # noqa: E402
from urgent_fold import fold_urgent

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "pages" / "shitsugyo"
BASE = "https://tako430ox-eng.github.io/shien-news/"
PATH = "shitsugyo/"
UPDATED = "2026年11月18日"
REVISED = "2026年12月5日"  # 2026-12-05 生活再建の流れ（docs/flow-20261205.md）：6. に「まだ相談できていない」「別の窓口を案内された」、5. と生活費の相談から生活費のページへ。2026-12-02 公開後レビュー：国保の加入条件、健康保険の行き先、審査請求の期限の例外、伝える文。同日：6. 手続きのあとで止まったとき（審査請求の先と期限）。2026-11-30：年末年始の期限と年金の免除期限。それ以前 2026-11-26 外部レビュー：受給期間・扶養・雇用保険の加入記録・14日の根拠・給付制限・通所手当。

# ---------------------------------------------------------------- 出典
# (名前, URL, 確かめた日)。名前の中の更新日は、そのページに書いてあったもの。
SRC = {
    "koyoShinsa": ("厚生労働省：雇用保険の手続きをされる方へ（審査請求できる期間等。雇用保険審査官へ、処分を知った日の翌日から3か月以内、ハローワークを通じても申し出られる）",
                   "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/0000118788.html", "2026-12-02"),
    "shakaiShinsa": ("近畿厚生局：審査請求に関するよくあるご質問（社会保険審査官。健康保険給付の決定、知った日の翌日から3か月以内、正当な理由があると認められたときは例外、協会けんぽ・健康保険組合を経由して出せる。2024年11月23日）",
                     "https://kouseikyoku.mhlw.go.jp/kinki/faq/shinsakan_00001.html", "2026-12-02"),
    "shakaiShinsaMae": ("四国厚生局：審査請求を行うまでにご確認いただきたいこと（まず保険者に理由をたずねる。傷病手当金が支給されなかった例。2022年12月21日更新）",
                        "https://kouseikyoku.mhlw.go.jp/shikoku/gyomu/bu_ka/shakaihoken/001.html", "2026-12-02"),
    "roshinHo": ("労働保険審査官及び労働保険審査会法 第8条（雇用保険審査官への審査請求は、知った日の翌日から3か月。正当な理由で期間内にできなかったことを疎明したときは例外）",
                 "https://laws.e-gov.go.jp/law/331AC0000000126", "2026-12-02"),
    "sumakoma": ("すまこま。（主催：厚生労働省）：初めての方へ（困りごとの整理、地域の相談窓口の紹介とつなぎ、自立相談窓口へのつなぎ直し、メール相談は24時間。返事の時期は書かれていない）",
                 "https://sumakoma.mhlw.go.jp/first-time_users/", "2026-12-05"),
    "kokuhoKanyu": ("厚生労働省：国民健康保険の加入・脱退について（加入するのは国内に住所がある人。ほかの健康保険の加入者・被扶養者、生活保護を受けている人、後期高齢者医療制度の加入者などは除く。14日以内に届出）",
                    "https://www.mhlw.go.jp/stf/newpage_21539.html", "2026-12-02"),
    "soumuFufuku": ("総務省：行政不服審査法の概要（不服を申し立てられる処分では、申し立てられることと申し立て先を教示する。期間は知った日の翌日から3か月、処分の日の翌日から1年、正当な理由があるときは例外）",
                    "https://www.soumu.go.jp/main_sosiki/gyoukan/kanri/fufuku/gaiyou02.html", "2026-12-02"),
    "hwKihon": ("ハローワークインターネットサービス：基本手当について（受給要件・受給期間。原則1年、所定給付日数330日は1年と30日、360日は1年と60日）",
                "https://www.hellowork.mhlw.go.jp/insurance/insurance_basicbenefit.html", "2026-11-26"),
    "hwTetsuzuki": ("ハローワークインターネットサービス：雇用保険の具体的な手続き（持ち物・待期・離職理由の判定・不正受給・離職票が交付されないとき・受付時間と16時前の来所）",
                    "https://www.hellowork.mhlw.go.jp/insurance/insurance_procedure.html", "2026-11-21"),
    "kyushoku": ("厚生労働省：求職者支援制度のご案内（受講の要件、給付金の要件、出席の条件と育児・介護中などの例外、通所手当のみの支給）",
                 "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/koyou_roudou/koyou/kyushokusha_shien/index.html", "2026-11-26"),
    "kaiko": ("厚生労働省 確かめよう労働条件：退職・解雇（解雇予告と解雇予告手当）",
              "https://www.check-roudou.mhlw.go.jp/study/roudousya_taisyoku.html", "2026-11-17"),
    "corner": ("厚生労働省：総合労働相談コーナーのご案内",
               "https://www.mhlw.go.jp/general/seido/chihou/kaiketu/soudan.html", "2026-11-17"),
    "kokuhoRyo": ("厚生労働省：国民健康保険の保険料・保険税について（非自発的失業者の軽減。疾病等の正当な理由のある自己都合も対象、減免）",
                  "https://www.mhlw.go.jp/stf/newpage_21517.html", "2026-11-21"),
    "hwRange": ("ハローワークインターネットサービス：特定受給資格者及び特定理由離職者の範囲の概要（病気・けが、家族の看護などの正当な理由）",
                "https://www.hellowork.mhlw.go.jp/insurance/insurance_range.html", "2026-11-21"),
    "hwList": ("厚生労働省：ハローワーク（全国のハローワークの所在案内。都道府県から探す）",
               "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/koyou_roudou/koyou/hellowork.html", "2026-11-21"),
    "hwEnchou": ("東京労働局（ハローワーク）：求職者給付Q&A（30日以上働けないときの受給期間の延長、最長3年）",
                 "https://jsite.mhlw.go.jp/tokyo-hellowork/kakushu_jouhou/koyouhoken/koyouhoken/QA/kyuusyokusyakyuufu_QA.html", "2026-11-21"),
    "shobyo": ("全国健康保険協会（協会けんぽ）：病気やケガで会社を休んだとき（傷病手当金。資格喪失後の継続給付）",
               "https://www.kyoukaikenpo.or.jp/benefit/injury_and_sickness_allowance/", "2026-11-21"),
    "saitama": ("さいたま市：国民健康保険税の軽減（非自発的失業者）（2023年4月1日更新。対象・期間・持ち物の例）",
                "https://www.city.saitama.lg.jp/001/153/002/004/p010048.html", "2026-11-17"),
    "yokohama": ("横浜市：会社を退職して国民健康保険に加入したいのですが（2025年1月15日更新。14日以内の届出・持ち物の例）",
                 "https://www.city.yokohama.lg.jp/faq/kukyoku/kenko/hoken-nenkin/20211014092646834.html", "2026-11-17"),
    "hwKoureisha": ("ハローワークインターネットサービス：基本手当について（高年齢求職者給付金。65歳以上の高年齢被保険者）",
                    "https://www.hellowork.mhlw.go.jp/insurance/insurance_basicbenefit.html", "2026-11-19"),
    "hellotra": ("厚生労働省：ハロートレーニングについて知る（受講料は無料、テキスト代は自己負担）",
                 "https://www.mhlw.go.jp/hellotraining/about/", "2026-11-19"),
    "nini": ("全国健康保険協会（協会けんぽ）：任意継続（退職後の健康保険の3つの選択、20日以内・翌営業日、郵送は20日以内に必着）",
             "https://www.kyoukaikenpo.or.jp/benefit/voluntary_continuation/", "2026-11-19"),
    "niniFaq": ("全国健康保険協会（協会けんぽ）：任意継続の加入条件（よくある質問）",
                "https://www.kyoukaikenpo.or.jp/faq/voluntary_continuation/002/index.html", "2026-11-19"),
    "niniBranches": ("協会けんぽ：都道府県支部（通常の年末年始休業：12月29日～1月3日）",
                    "https://www.kyoukaikenpo.or.jp/about/about_kenpo/location/branches/", "2026-11-30"),
    "niniOnline": ("協会けんぽ：電子申請サービス提供時間（年末年始の利用時間を確認）",
                  "https://www.kyoukaikenpo.or.jp/electronic_application/service_hours/index.html", "2026-11-30"),
    "nenmatsuKuni": ("厚生労働省 事務連絡（2020年11月24日）：年末年始における生活困窮者支援等に関する協力依頼等について（自治体に、窓口の臨時的な開所、連絡体制の確保、ホームページ等での周知を依頼）",
                     "https://www.mhlw.go.jp/content/000697946.pdf", "2026-12-07"),
    "nenmatsuRei": ("名古屋市：住まいのない方の年末臨時相談窓口（2026年11月30日更新。年末に臨時の相談窓口を開く自治体の例。開くかどうかと日時は自治体ごとに違います）",
                    "https://www.city.nagoya.jp/kenkofukushi/fukushi/1016735/1055199.html", "2026-12-07"),
    "localHoliday": ("地方自治法第4条の2（条例で定める自治体の休日と届出期限）",
                     "https://laws.e-gov.go.jp/law/322AC0000000067", "2026-11-30"),
    "shukujitsu": ("内閣府：国民の祝日について（2026年・2027年の祝日と休日。任意継続の期限の計算に使用）",
                   "https://www8.cao.go.jp/chosei/shukujitsu/gaiyou.html", "2026-11-19"),
    "nenkinKirikae": ("日本年金機構：国民年金に加入するための手続き（2025年9月11日更新。退職日の翌日から14日以内、市区町村）",
                      "https://www.nenkin.go.jp/service/kokunen/kanyu/20140710-04.html", "2026-11-19"),
    "nenkinHaigu": ("日本年金機構：会社を退職したときの国民年金の手続き（2024年7月1日更新。第1号・第3号の分かれ方、配偶者の手続き）",
                    "https://www.nenkin.go.jp/service/kokunen/kanyu/20140710-03.html", "2026-11-19"),
    "nenkin3go": ("日本年金機構：退職して配偶者の扶養に入る予定のとき（よくある質問、2022年7月29日更新。配偶者の勤め先に提出）",
                  "https://www.nenkin.go.jp/section/faq/kokunen/seido/kanyu/haigusha/20130322.html", "2026-11-19"),
    "nenkinMenjo": ("日本年金機構：国民年金保険料の免除制度・納付猶予制度（2026年11月5日更新。失業等の特例、納付猶予の審査）",
                    "https://www.nenkin.go.jp/service/kokunen/menjo/20150428.html", "2026-11-19"),
    "nenkinKikan": ("日本年金機構：国民年金保険料の免除等の申請が可能な期間（2026年8月3日更新。月別の申請期限、世帯主・配偶者の所得審査）",
                    "https://www.nenkin.go.jp/service/kokunen/menjo/20150402-01.html", "2026-11-19"),
    "hogoSeido": ("厚生労働省：生活保護制度",
                  "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/seikatsuhogo/seikatuhogo/index.html", "2026-11-30"),
    "hogoApply": ("厚生労働省：生活保護を申請したい方へ",
                  "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/seikatsuhogo/seikatsuhogopage.html", "2026-11-25"),
    "konkyu": ("厚生労働省：生活困窮者自立支援制度",
               "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/0000059425.html", "2026-11-16"),
    "localSites": ("地方公共団体情報システム機構：全国自治体マップ検索（市区町村の公式サイト）",
                   "https://www.j-lis.go.jp/spd/map-search/cms_1069.html", "2026-11-25"),
    "areaExample": ("埼玉県：福祉事務所等一覧（生活保護法。町村を担当する県の窓口の例）",
                    "https://www.pref.saitama.lg.jp/a0602/seihozenpan/910-20091208-75.html", "2026-11-25"),
    "ichiran": ("自立相談支援機関 相談窓口一覧（生活困窮者支援情報共有サイト）",
                "https://minna-tunagaru.jp/ichiran/", "2026-11-25"),
    "kihonQA": ("厚生労働省：基本手当に関するQ&A（給付制限。退職日が2025年4月1日以降は原則1か月、5年間に2回以上の自己都合退職・重責解雇は3か月）",
                "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/0000139508.html", "2026-11-26"),
    "seigenKaijo": ("厚生労働省：令和7年4月以降に教育訓練等を受ける場合、給付制限が解除され、基本手当を受けられる（リ・スキリングのために教育訓練等を受けた（受けている）場合。解除の申し出には訓練実施施設による訓練開始日の証明書）",
                "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/0000160564_00045.html", "2026-12-06"),
    "fuyou": ("日本年金機構：従業員が家族を被扶養者にするとき（被扶養者の収入には雇用保険の失業等給付も含む。基本手当の支給が始まったときの扶養削除の届出）",
              "https://www.nenkin.go.jp/service/kounen/tekiyo/hihokensha1/20141202.html", "2026-11-26"),
    "kakunin": ("厚生労働省：雇用保険に関する業務取扱い Q&A（会社が加入の手続きをしていないとき、被保険者であることの確認の請求ができる。事業所の所在地を管轄するハローワーク）",
                "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/0000140565.html", "2026-11-26"),
    "sokyu": ("東京労働局（ハローワーク）：被保険者に関するQ&A（さかのぼって加入できるのは原則2年。給与から雇用保険料が引かれていたことが分かれば2年を超えて可能）",
              "https://jsite.mhlw.go.jp/tokyo-hellowork/kakushu_jouhou/koyouhoken/koyouhoken/QA/hihokensya_qa.html", "2026-11-26"),
    "kokuhoHo": ("厚生労働省法令等データベース：国民健康保険法 第7条（適用除外に当たらなくなった日から資格を取得する）",
                 "https://www.mhlw.go.jp/web/t_doc?dataId=84079000", "2026-12-02"),
    "yokohamaKanyu": ("横浜市：国民健康保険の加入・脱退の手続き（職場の健康保険をやめたときは、喪失日＝退職日の翌日に加入。届出は14日以内。2026年10月27日更新）",
                      "https://www.city.yokohama.lg.jp/kurashi/koseki-zei-hoken/kokuho/todokede/process.html", "2026-12-02"),
    "kokuhoKisoku": ("厚生労働省：国民健康保険法施行規則 第3条（職場の健康保険をやめて国民健康保険の資格を取得したときは、14日以内に市町村へ届出）",
                     "https://www.mhlw.go.jp/web/t_doc?dataId=84082000", "2026-12-02"),
    "jukyo": ("厚生労働省：住居確保給付金（家賃補助）の制度概要",
              "https://corona-support.mhlw.go.jp/jukyokakuhokyufukin/index.html", "2026-11-16"),
    "jukyoKisoku": ("厚生労働省：生活困窮者自立支援法施行規則 第10条（離職・廃業から2年。病気・けが・育児などで30日以上求職活動ができなかった日数を足す。最長4年）",
                    "https://www.mhlw.go.jp/web/t_doc?dataId=82ab4498&dataType=0&pageNo=1", "2026-11-21"),
    "aichiShakyo": ("愛知県社会福祉協議会：緊急小口資金のご案内（2025年7月版。条件は都道府県で違う場合があります）",
                    "https://www.aichi-fukushi.or.jp/wp-content/uploads/kinkyukoguchishikin_pamphlet_250710.pdf", "2026-11-16"),
    "mhlwTel": ("厚生労働省「まもろうよ こころ」電話相談（よりそいホットライン 0120-279-338、24時間対応）",
                "https://www.mhlw.go.jp/mamorouyokokoro/soudan/tel", "2026-12-02"),
    "yorisoi": ("社会的包摂サポートセンター：よりそいホットライン（音声案内で「暮らしの困りごと、悩みを聞いてほしい方」などを選ぶと相談員につながる）",
                "https://www.since2011.net/yorisoi/", "2026-12-04"),
    "dv": ("内閣府 男女共同参画局：DV相談ナビ #8008・DV相談＋",
           "https://www.gender.go.jp/policy/sokushin/ouen/safe/dv/", "2026-11-14"),
    "dvPlus": ("内閣府：DV相談＋（電話 0120-279-889 は24時間受付、チャットは12時〜22時）",
               "https://soudanplus.jp/", "2026-12-02"),
}

TITLE = "仕事を失った・辞めたとき、まずやる手続きと期限"
DESC = ("会社を辞めた・仕事を失ったときに、期限のある手続きを順番に案内します。退職後の健康保険の選び方（国民健康保険・任意継続・家族の扶養）、"
        "国民年金の切り替え（退職日の翌日から14日以内）、会社都合や病気などで辞めた人の国民健康保険料の軽減、国民年金保険料の失業による免除、ハローワークの失業給付、"
        "雇用保険がない人の求職者支援制度、お金が足りないときの相談先と、窓口でそのまま言える文。厚生労働省・日本年金機構などの資料で確かめました。")


def e(s: str) -> str:
    return html.escape(s, quote=True)


LOGO = '<svg class="logo" viewBox="0 0 30 30" aria-hidden="true" focusable="false"><path d="M15 3.5 V20" stroke="var(--c-sign-ink)" stroke-width="2" stroke-linecap="round"/><path d="M17 5 L25 18.5 H17 Z" fill="var(--c-sign-ink)"/><path d="M13 9 L7 18.5 H13 Z" fill="var(--c-sign-accent)"/><path d="M3.5 21 H26.5 L22.5 27 H7.5 Z" fill="var(--c-sign-accent)" stroke="var(--c-sign-ink)" stroke-width="2" stroke-linejoin="round"/></svg>'

def say(sid: str, label: str, text: str) -> str:
    """窓口や電話でそのまま読める文。コピーのボタンは、スクリプトが動くときだけ出す。"""
    return (f'<div class="say"><p class="say-h">{label}</p><p id="say_{sid}">{text}</p>'
            f'<p class="copy-row" hidden><button type="button" class="copy" data-copy="say_{sid}">この文をコピー</button><span class="copy-msg" role="status"></span></p></div>')


def opt_text(t: str) -> str:
    """長い選択肢は、短い主文と補足に分ける：「会社の都合（解雇・倒産…）」→ 主文「会社の都合」＋下の行に小さく補足。
    （2026-11-28 外部レビュー 3：括弧の説明ごと折り返して、狭い画面で5行になっていた）"""
    if t.endswith("）") and "（" in t:
        main, sub = t[:-1].split("（", 1)
        return f'{main}<small class="opt-sub">{sub}</small>'
    return t


def radio(name: str, opts: list[tuple[str, str]], legend: str) -> str:
    """押すと選択肢が開く質問（家賃編と同じ形）。スクリプトが動かないときは、全部開いたまま選べる（open）。
    スクリプトが動くときは、まだ答えていない最初の質問だけを開き、答えると閉じて、選んだ答えを見出しの下に出す。"""
    items = "".join(
        f'<label class="opt"><input type="radio" name="{name}" value="{v}"><span>{opt_text(t)}</span></label>' for v, t in opts)
    return (f'<details class="q" id="qd_{name}" open><summary><span class="q-label" id="ql_{name}">{legend}</span>'
            f'<span class="q-ans" id="qa_{name}"></span></summary>'
            # 質問の文は summary に1回だけ置き、選択肢のまとまりの名前はそこから取る（読み上げで同じ文が2回続かないように。2026-12-02）
            f'<fieldset aria-labelledby="ql_{name}"><div class="opts">{items}</div></fieldset></details>')


SAY_SUMMARY = {"yakusho": "市区町村の役所（国民健康保険・国民年金の窓口）で言う文", "hw": "ハローワークで言う文",
               "kaisha": "会社に言う文（離職票が届かないとき）", "jiritsu": "自立相談支援機関に電話で言う文"}


def say_more(sid: str, label: str, text: str, note: str = "") -> str:
    """窓口で言う文は、行く先ごとに畳む。使うのは、その日に行く窓口の1つだけのため。"""
    return more(SAY_SUMMARY[sid], say(sid, label, text) + note, "say_" + sid + "_d")


def more(summary: str, body: str, did: str = "") -> str:
    """一部の人だけが読む補足を畳む（GOV.UK Design System の Details：「一部の利用者だけが必要とする情報」に使い、
    「大多数が必要とする情報」には使わない）。期限・条件の要点は見出し（summary）に書く。"""
    idattr = f' id="{did}"' if did else ""
    return f'<details class="more"{idattr}><summary>{summary}</summary><div class="more-body">{body}</div></details>'


# ---------------------------------------------------------------- 本文
SAFETY = """<div class="notice" id="kinkyu">
<p class="notice-h">今夜寝る場所がない、今日食べるものやお金がないとき</p>
<p>この先の手続きより先に、お住まいの地域の<b>福祉事務所</b>（生活保護の相談窓口）へ。住むところがない場合は、今いる場所の近くの福祉事務所に相談・申請できます（厚生労働省）。</p>
<ul>
<li>伝えること：「今日困っています。生活保護を申請したいです」。迷っていても「申請したい」と伝えてかまいません。予約がなくてもかまいません。</li>
<li>探し方：<a href="#city">市区町村名を入力する</a>と、検索ボタンが出ます（ほかの質問は飛ばせます）。<a href="https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/seikatsuhogo/fukusijimusyo/index.html" rel="noopener">福祉事務所の一覧（厚生労働省。Excelの一覧があります）</a>もあります。</li>
<li>電話番号は、市区町村の公式ページで確かめます。見つからないときは、役所の代表番号に電話します。</li>
<li>役所が閉まっている時間は、代表番号に電話して「今夜泊まる場所がありません（今日・明日の食べ物やお金がありません）。今日対応できる担当の方につないでください」と伝えます。夜間・休日に対応しているかは、自治体によって違います。年末年始は、臨時の相談窓口を開く自治体があります。開いているか、日時と場所は、お住まいの市区町村の公式ページか代表番号で確かめてください。</li>
<li><b>役所につながらない</b>・今日は対応できないと言われたとき：よりそいホットライン <a href="tel:0120279338">0120-279-338</a>（24時間、無料。福島県からは <a href="tel:0120279226">0120-279-226</a>）に電話し、音声案内が流れたら<b>1</b>（暮らしの困りごと・悩みを聞いてほしい方）を押して、今夜困っていることを伝えてください。命の危険がなくても相談できます（よりそいホットライン）。泊まる場所や食べ物をその場で用意してもらえるとは限りません。次に役所が開く日（土日や祝日をはさむときは休み明け）に、もう一度福祉事務所に電話してください。</li>
</ul>
<p class="notice-h">命の危険があるとき</p>
<ul>
<li>暴力などの危険が迫り、警察にすぐ来てほしいとき：<a href="tel:110">110番</a></li>
<li>けがや急病で、救急車が必要なとき：<a href="tel:119">119番</a></li>
<li>死にたいほどつらいとき・話を聞いてほしいとき：よりそいホットライン <a href="tel:0120279338">0120-279-338</a>（24時間。福島県からは <a href="tel:0120279226">0120-279-226</a>、050で始まるIP電話からは <a href="tel:05036550279">050-3655-0279</a>）。ほかの<a href="https://www.mhlw.go.jp/mamorouyokokoro/soudan/tel" rel="noopener">電話の相談窓口</a>、声を出せないときは<a href="https://www.mhlw.go.jp/mamorouyokokoro/soudan/sns/" rel="noopener">SNS・チャットの相談窓口</a>もあります（どちらも、まもろうよ こころ・厚生労働省）。</li>
<li>暴力から逃げたいとき：DV相談＋ <a href="tel:0120279889">0120-279-889</a>（電話は24時間受付。<a href="https://soudanplus.jp/" rel="noopener">チャット</a>は12時〜22時）。近くの相談窓口につながる DV相談ナビは <a href="tel:%238008">#8008</a>（受付時間は窓口ごとに違います）。どちらも内閣府です。</li>
</ul>
</div>"""
SAFETY = add_note(SAFETY)

TOOL = (
    '<section id="tool" class="choose stack" aria-labelledby="tool-h">\n'
    '<h2 id="tool-h">あなたの場合を選ぶ（どれも任意）</h2>\n'
    '<p class="small">選ぶと、質問の下に「今日やること」と期限の日付が出ます。質問の回答と退職日はこの画面の中だけで使い、保存しません。</p>\n'
    + radio("why", [("company", "会社の都合（解雇・倒産・契約が更新されなかった・辞めるよう強く勧められた）"),
                    ("self", "自分から辞めた"),
                    ("notyet", "まだ辞めていない（辞めるように言われている）"),
                    ("unknown", "分からない")], "1. 辞めた理由")
    + radio("ins", [("yes", "入っていた（給与明細で「雇用保険」が引かれていた）"),
                    ("no", "雇われていたが、入っていなかった"),
                    ("self", "自営業やフリーランスだった"),
                    ("unknown", "分からない")], "2. 雇用保険")
    + radio("kenpo", [("company", "会社の健康保険（保険証に協会けんぽや健康保険組合の名前）"),
                      ("kokuho", "もともと市区町村の国民健康保険"),
                      ("family", "家族の健康保険の扶養に入っている"),
                      ("unknown", "分からない")], "3. 辞める前の健康保険")
    + radio("money", [("short", "家賃や今月の生活費が足りない・足りなくなりそう"),
                      ("ok", "しばらくは暮らせる")], "4. お金")
    + '<p class="small">今日・明日の食べ物やお金もないときは、ここで答える前に、<a href="{up}seikatsuhi/#shokuhi">福祉事務所に今日困っていると伝える</a>ほうを先にしてください。</p>\n'
    + '<div class="field"><label for="leave">5. 最後に在籍した日（退職日）</label><input type="date" id="leave"></div>\n'
    """<div class="field">
  <label for="city">6. 窓口を探す市区町村（任意）</label>
  <div id="cityHint">
    <p class="small">お住まいの市区町村を入力します。住むところがなくて生活保護を相談するときは、今いる市区町村を入力してください。区は「東京都中央区」「福岡市中央区」のように。番地や氏名は不要です。</p>
    <p class="small">検索ボタンを押すと、市区町村名と選んだ用件がGoogleに送られます。</p>
  </div>
  <input type="text" id="city" aria-describedby="cityHint" autocomplete="off" maxlength="60" placeholder="例：埼玉県小川町">
</div>
<noscript><p>市区町村名からの検索にはJavaScriptが必要です。下の「検索で見つからないとき」から役所を探せます。</p></noscript>
<div id="officeSearch" class="stack" hidden>
  <h3><span id="officeCity"></span>の窓口をGoogleで探す</h3>
  <div class="btn-row"><a class="btn" id="officeHogo" data-office-query="生活保護 相談窓口 電話">生活保護の相談窓口を探す</a></div>
  <p class="small">検索結果では広告を飛ばし、自治体の案内で地域名・相談内容・担当の電話番号を確かめます。年金は日本年金機構の案内も使えます。</p>
  <details class="more" id="officeMore"><summary>生活費・国保・年金の窓口を探す</summary>
    <div class="more-body">
      <a class="btn" id="officeJiritsu" data-office-query="生活困窮 自立相談 窓口 電話">生活費や仕事の相談</a>
      <a class="btn" id="officeKokuho" data-office-query="国民健康保険 退職 加入 窓口">退職後の国民健康保険</a>
      <a class="btn" id="officeNenkin" data-office-query="国民年金 窓口">国民年金の切り替え・免除</a>
    </div>
  </details>
</div>
<details class="more"><summary>検索で見つからないとき</summary>
  <div class="more-body">
    <p><a href="https://www.j-lis.go.jp/spd/map-search/cms_1069.html" rel="noopener">全国の役所の公式サイトから選ぶ</a> → 都道府県 → 市区町村。代表番号に「生活保護の相談です」「退職後の国保のことです」など、用件を一つ伝えてください。</p>
    <p>町村では、都道府県の窓口が担当することもあります。「担当町村」「所管区域」に自分の町村名があるかを見てください。窓口の住所が別の市町にあることもあります。</p>
    <p>生活費に困っているときは、<a href="https://minna-tunagaru.jp/ichiran/" rel="noopener">都道府県別の自立相談窓口一覧</a>でも探せます。自治体が案内する社会福祉協議会なども相談先です。</p>
  </div>
</details>
"""
    '<div id="todayOut" class="today" aria-live="polite" tabindex="-1">'
    '<h3>今日やること</h3>'
    '<p>上の質問に答えると、あなたの場合に最初にやることがここに出ます。答えなくても、多くの人に当てはまる順番は次のとおりです。</p>'
    '<ul>'
    '<li>会社の健康保険だった人：退職後の健康保険を、国民健康保険・任意継続・家族の扶養から選ぶ。期限は<b>退職日の翌日から14日・20日</b>です。</li>'
    '<li>年金：健康保険とは別に手続きがあり、次の勤め先や配偶者の扶養に入るかで手続き先が変わります。</li>'
    '<li>雇用保険に入っていた人：離職票が届いたら住所地のハローワークへ。</li>'
    '<li>お金が足りないとき：<a href="#money">5. お金が足りないとき</a>を先に読んでください。</li>'
    '</ul>'
    '</div>\n'
    '<div id="datesOut" aria-live="polite"></div>\n'
    '<div id="nextOut" class="stack"></div>\n'
    '<p class="btn-row" hidden id="toolBtns"><button type="button" class="btn" id="printBtn">このページを印刷する</button> '
    '<button type="button" class="btn ghost" id="resetBtn">選んだ内容を消す</button></p>\n'
    '<p class="status small" id="status" role="status"></p>\n'
    '</section>'
)

BODY = f"""
<p>仕事を失った直後は、気持ちも生活も揺れています。それでも、<b>期限が短い手続き</b>がいくつかあります。上から順に、一つずつ進めてください。全部を一度にやらなくて大丈夫です。</p>

<nav aria-labelledby="toc-h">
<h2 id="toc-h">このページの中身</h2>
<p class="small">下の質問に答えなくても、読みたいところへ進めます。</p>
<ul class="links">
<li><a href="#kenpo">1. 健康保険の加入先を決める</a></li>
<li><a href="#nenkin">2. 年金の手続きと、保険料の免除</a></li>
<li><a href="#hellowork">3. ハローワークで失業給付</a></li>
<li><a href="#kyushoku">雇用保険に入っていなかった人：求職者支援制度</a></li>
<li><a href="#notyet">4. まだ辞めていないとき</a></li>
<li><a href="#money">5. お金が足りないとき</a></li>
<li><a href="#tomatta">6. 手続きのあとで止まったとき</a></li>
<li><a href="#say">窓口でそのまま言える文</a></li>
</ul>
</nav>

{TOOL}

<h2 id="kenpo">1. 健康保険の加入先を決める（期限：14日・20日）</h2>
<p>会社の健康保険は、退職日の翌日に使えなくなります。辞める前の健康保険によって、することが変わります。当てはまるものを押すと、説明が開きます。</p>
<details class="more" id="kenpo-company"><summary><h3>会社の健康保険（協会けんぽ・健康保険組合）だった人：3つから加入先を選ぶ</h3><span class="more-key">期限：国民健康保険の届出は原則14日以内。任意継続の申し出は退職日の翌日から20日以内（郵送は必着）です。</span></summary><div class="more-body">
<p>次の会社の健康保険にすぐ入らないときは、次の3つから選んで入り直します。毎月の保険料や条件を比べて選んでください（協会けんぽ）。</p>
<div class="options">
<section class="option" aria-labelledby="opt-kokuho">
<h4 id="opt-kokuho">国民健康保険に入る</h4>
<dl class="facts">
<div><dt>使える人</dt><dd>国内に住所があり、ほかの健康保険（次の会社の健康保険、任意継続、家族の扶養）に入らない人です。生活保護を受けている人、後期高齢者医療制度に入っている人などは入りません（厚生労働省）。はっきりしないときは、市区町村の国民健康保険の窓口で確かめてください。</dd></div>
<div><dt>期限</dt><dd>国民健康保険には、会社の健康保険の資格がなくなった日（退職日の翌日）から入ることになります（国民健康保険法第7条、横浜市）。届出は、そこから<b>14日以内</b>が原則です（国民健康保険法施行規則第3条）。期限の日の数え方は、市区町村の国民健康保険の窓口で確かめてください。過ぎていても、できるだけ早く届け出てください。14日目が役所の休みと重なるときは、期限と届け出方法を市区町村に確かめてください。</dd></div>
<div><dt>届け出る先</dt><dd>住んでいる市区町村の役所（国民健康保険の窓口）。必要な書類と届け方は、住んでいる市区町村で確かめてください。</dd></div>
<div><dt>持ち物</dt><dd>例：「健康保険資格喪失証明書」（いつ、何の保険をやめたかが分かる書類。会社や健康保険が出します）と、本人確認書類。横浜市の例で、自治体で違います。</dd></div>
<div><dt>保険料</dt><dd>前年の所得で決まるので、収入がなくなっても高く感じることがあります。払えないときは、市区町村の国民健康保険の窓口に相談してください。特別な事情があるときは、減免や納付猶予を受けられる場合があります（厚生労働省）。</dd></div>
</dl>
</section>
<section class="option" aria-labelledby="opt-nini">
<h4 id="opt-nini">任意継続（会社の健康保険を最長2年続ける）</h4>
<dl class="facts">
<div><dt>使える人</dt><dd>退職日までに2か月以上続けて入っていた人。</dd></div>
<div><dt>期限</dt><dd>申し出は<b>退職日の翌日から20日以内</b>。20日目が土日・祝日なら翌営業日です。</dd></div>
<div><dt>郵送で出すとき</dt><dd>確認した申出期限までに<b>住所地を担当する支部に届く必要があります</b>（必着。消印ではありません）。協会けんぽは通常12月29日〜1月3日が休みです。20日目が年末年始にかかるときは、<a href="https://www.kyoukaikenpo.or.jp/about/about_kenpo/location/branches/" rel="noopener">担当支部</a>で期限を確かめ、休み前に手続きできるなら、早めに提出してください。</dd></div>
<div><dt>電子申請で出すとき</dt><dd><b>17時15分以降に送信を完了すると翌営業日受付です。</b>期限当日に送るときは、17時15分より前に送信を完了してください。年末年始（12月29日〜1月3日）は電子申請も使えません。利用時間は2027年1月12日から広がる予定なので、送る前に案内で確かめてください。<a href="https://www.kyoukaikenpo.or.jp/electronic_application/service_hours/index.html" rel="noopener">協会けんぽ：電子申請の利用時間と受付日</a></dd></div>
<div><dt>書類</dt><dd>退職日を確認できる書類がまだなくても、<a href="https://www.kyoukaikenpo.or.jp/application_form/voluntary_continuation/001/index.html" rel="noopener">任意継続の申出書</a>は提出できます。退職日の証明を添えない場合、協会けんぽは日本年金機構から資格喪失記録が届いてから処理します。扶養家族などの添付書類は別に確認してください。</dd></div>
<div><dt>保険料</dt><dd>退職時の健康保険料の2倍が目安です（上限あり）。</dd></div>
<div><dt>注意</dt><dd>ここに書いたのは協会けんぽの場合です。健康保険組合の人は、組合に確かめてください。</dd></div>
</dl>
</section>
<section class="option" aria-labelledby="opt-fuyo">
<h4 id="opt-fuyo">家族の健康保険の扶養に入る</h4>
<dl class="facts">
<div><dt>使える人</dt><dd>入れるかどうかは収入などで決まります。</dd></div>
<div><dt>期限・届け出る先</dt><dd>家族の勤め先に聞いてください。</dd></div>
<div><dt>注意</dt><dd>失業給付を受けるときは、日額が分かった時点でもう一度確かめます（<a href="#fuyo-kyufu">下の説明</a>）。</dd></div>
</dl>
</section>
</div>
<h4 id="keigen">解雇・雇止め・病気などで辞めた人は、国民健康保険料が大きく軽くなる場合があります</h4>
<p>離職の時に65歳未満の人が対象で、申請が必要です。</p>
<ul>
<li>対象：倒産・解雇などで辞めた人（雇用保険の「特定受給資格者」）と、契約が更新されなかった人、病気などの正当な理由で自分から辞めた人（「特定理由離職者」）です（厚生労働省）。</li>
<li>正当な理由の例：病気・けが・心身の障害で働けなくなった、家族の病気やけがで常に看護が必要になった、など（ハローワーク）。自分から辞めた人も、当てはまるかもしれないときは窓口で確かめてください。当てはまるかは、ハローワークの離職理由の判定で決まります。</li>
<li>軽くなる仕組み：前年の給与所得を<b>100分の30</b>とみなして、国民健康保険料を計算します（厚生労働省）。</li>
<li>期間：辞めた時から翌年度の終わりまでです（厚生労働省）。</li>
<li>離職の時に65歳未満の人が対象で、申請が必要です。ハローワークで受け取る「雇用保険受給資格者証」か「雇用保険受給資格通知」の、離職理由のコードで判断されます（さいたま市の例）。</li>
</ul>
<p>このため、国民健康保険と任意継続のどちらが安いかは、この軽減を入れて比べないと分かりません。役所の国民健康保険の窓口で、<b>軽減を入れた保険料を聞いてから選ぶ</b>のがよいと考えます（当サイトの判断です）。</p>
</div></details>
<details class="more" id="kenpo-kokuho-fuyo"><summary><h3>もともと市区町村の国民健康保険の人・家族の扶養に入っている人</h3><span class="more-key">健康保険の切り替えは要りません。年金の手続きは、別に要る場合があります。</span></summary><div class="more-body">
<p>健康保険の切り替えの手続きは要りません。ただし、<b>年金は健康保険とは別</b>です。辞める前に厚生年金に入っていた人（国民健康保険組合と厚生年金だった人など）は、<a href="#nenkin">年金の手続き</a>が要ります。扶養に入っている人が失業給付を受けるときは、すぐ下の<a href="#fuyo-kyufu">失業給付を受けるときの注意</a>を見てください。</p>
</div></details>
<details class="more" id="fuyo-kyufu"><summary><h3>家族の扶養に入っている人・これから入る人が、失業給付を受けるとき</h3><span class="more-key">失業給付の日額によっては、扶養から外れる届出が必要です。</span></summary><div class="more-body">
<p>扶養に入れるかの収入には失業給付も含まれ、基本手当の日額によっては、受け取り始めるときに<b>扶養から外れる届出</b>が必要です（日本年金機構）。日額は、ハローワークで受け取る受給資格者証で分かります。分かったら、受け取り始める前に家族の勤め先（健康保険）に伝えて確かめてください。基準の額は年齢などで違います。</p>
</div></details>
<details class="more" id="kenpo-kumiai"><summary><h3>勤め先の国民健康保険組合（建設国保など）に入っていた人</h3></summary><div class="more-body">
<p>退職したあとの扱いを組合に確かめてください。</p>
</div></details>
<details class="more" id="kenpo-unknown"><summary><h3>どの保険だったか分からない人</h3></summary><div class="more-body">
<p>保険証や資格確認書に書かれた保険の名前を見るか、会社に聞いてください。</p>
</div></details>

<h2 id="nenkin">2. 年金の手続きと、保険料の免除（切り替えは14日以内）</h2>
<p>年金は、健康保険とは別の手続きです。会社の厚生年金に入っていた20歳以上60歳未満の人は、辞めたあとの行き先で手続きが変わります（日本年金機構）。</p>
<details class="more" id="nenkin-1go"><summary><h3>次の会社にすぐ入らない人：国民年金に切り替える</h3><span class="more-key">期限：退職日の翌日から14日以内に、住んでいる市区町村の役所へ。</span></summary><div class="more-body">
<p>国民年金（第1号被保険者）に切り替えます。届け出る先は住んでいる市区町村の役所で、期限は<b>退職日の翌日から14日以内</b>です。離職票など、辞めた日が分かる書類が必要な場合があります。14日目が役所の休みと重なるときは、期限と届け出方法を市区町村に確かめてください。<a href="https://www.nenkin.go.jp/denshibenri_kojin/denshibenri_kojin/shinsei_kojin.html" rel="noopener">マイナポータルからの電子申請</a>もできます。</p>
</div></details>
<details class="more" id="nenkin-3go"><summary><h3>会社員や公務員の配偶者の扶養に入る人</h3><span class="more-key">期限：扶養に入った日から14日以内に、配偶者の勤め先へ。</span></summary><div class="more-body">
<p>第3号被保険者の届出を、配偶者の勤め先を通して出します。扶養に入った日から14日以内です（日本年金機構）。</p>
</div></details>
<details class="more" id="nenkin-tsugi"><summary><h3>次の会社の厚生年金に入る人</h3><span class="more-key">入るまでに間が空くときは、その間の手続きが要ります。</span></summary><div class="more-body">
<p>入るまでに間が空くときは、その間について国民年金の手続きが要ります（日本年金機構）。</p>
</div></details>
<details class="more" id="nenkin-haigusha"><summary><h3>あなたの扶養に入っていた配偶者がいる人</h3><span class="more-key">配偶者も、国民年金の手続きが必要です。</span></summary><div class="more-body">
<p>あなたの扶養に入っていた配偶者も、あなたが辞めると、国民年金（第1号）の手続きが必要です（日本年金機構）。</p>
</div></details>
<details class="more" id="menjo"><summary>保険料が払えないときは、免除を申請する（期限は14日とは別）<span class="more-key">過去の分は、原則、納付期限から2年以内。世帯主と配偶者の所得も審査されます。納付猶予は50歳未満の人が対象。一部免除は、減額後の保険料を納めないと無効になります。</span></summary><div class="more-body">
<ul>
<li>失業・倒産などが確認できると、<b>失業した人の前年の所得を除いて</b>審査する特例があります（日本年金機構）。</li>
<li>ただし、免除では世帯主と配偶者の所得も審査されます。そのため、本人の所得が少なくても認められない場合があります（日本年金機構）。</li>
<li>納付猶予は50歳未満の人が対象で、本人と配偶者の所得で審査します（世帯主の所得は審査しません）。どちらが使えるか、窓口で確かめてください（日本年金機構）。</li>
<li>申請先：役所の国民年金の窓口。年金事務所や郵送、電子申請でもできます。</li>
<li>添える書類：離職票の写しか、雇用保険受給資格者証・受給資格通知の写しなど。</li>
<li>免除・納付猶予は、退職から14日を過ぎても申請できます。1回で申請できるのは、7月から翌年6月までの1年度分です。失業の特例で承認された人が翌年度も希望する場合は、翌年度の7月以降に改めて申請してください。</li>
<li>一部免除の場合は、<b>減額後の保険料を納めてください。</b>納めないと一部免除は無効となり、未納扱いになります。<a href="https://www.nenkin.go.jp/denshibenri_kojin/shinseisho/menjo_shinseisho.html" rel="noopener">日本年金機構：免除・納付猶予の申請書の案内</a></li>
</ul>
<p>免除の手続きをせずに未納にすると、その期間は、年金の受給に必要な期間にも数えられません。申請が遅れると、障害を負ったときなどに障害年金や遺族年金を受けられないおそれがあります。事故や病気が起きてから後で申請しても、障害基礎年金の保険料の条件には数えられません（日本年金機構）。</p>
<p>過去の未納分の免除・納付猶予は、原則として<b>その月の保険料の納付期限から2年以内</b>に申請できます。納付期限が翌月にずれた月もあるため、月数だけで判断せず、<a href="https://www.nenkin.go.jp/service/kokunen/menjo/20150402-01.html" rel="noopener">日本年金機構の月別申請期限表</a>で確かめてください。窓口・郵送では、表に示された受付日までに受理される必要があります。</p>
</div></details>
<p><b>払うのが難しいときは、早めに免除を申請できます。</b>手続きをしないまま未納になると、障害年金などを受けられないおそれがあります（日本年金機構）。</p>

<h2 id="hellowork">3. ハローワークで失業給付（雇用保険の基本手当）の手続きをする</h2>
<p>雇用保険に入っていた人は、仕事を探している間の生活費として、基本手当を受けられる場合があります。主な条件は次のとおりです（ハローワーク）。</p>
<ul>
<li>辞める前の2年間に、雇用保険に入っていた期間が通算12か月以上あること。</li>
<li>倒産・解雇などで辞めた人や、契約が更新されなかった人などは、辞める前の1年間に6か月以上あればよいこと。</li>
<li>働く意思と能力があり、仕事を探していること。</li>
</ul>
<details class="more" id="hw-65"><summary><h3>65歳以上の人：高年齢求職者給付金</h3><span class="more-key">基本手当とは、受け取り方と条件が違います。</span></summary><div class="more-body">
<p>65歳以上で雇用保険に入っていた人（高年齢被保険者）は、基本手当ではなく<b>高年齢求職者給付金</b>の対象です。基本手当の30日分か50日分を受け取る仕組みで、条件も違います（離職前1年間に、入っていた期間が通算6か月以上など）。ハローワークで確かめてください（ハローワーク）。</p>
</div></details>
<h3>手続きの順番</h3>
<ol>
<li>会社から「離職票」（-1と-2）が届きます。届かないとき、会社と連絡が取れないときは、会社に聞くだけで待たずに、住んでいる地域のハローワークに問い合わせてください（ハローワーク）。離職票がなくても先に進められる手続きがないかも、聞いてみてください。</li>
<li>住所地のハローワークで「求職の申込み」をし、離職票を出します。持ち物は下にあります。受付は平日（祝日・年末年始を除く）の8時30分〜17時15分で、16時前に行くよう勧められています（ハローワーク）。<a href="https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/koyou_roudou/koyou/hellowork.html" rel="noopener">ハローワークの所在地（都道府県から探す）</a></li>
<li>申込みのあと7日間（待期）は支給されません。</li>
<li>正当な理由なく自分から辞めた人は、待期のあと、さらに支給されない期間（給付制限）があります。退職日が2025年4月1日以降なら<b>原則1か月</b>です（厚生労働省）。3か月になる場合と、なくなる場合は、この下の行にあります。</li>
<li>その後は、原則4週間に1回、ハローワークで「失業の認定」を受けます。認定の日から通常5営業日で振り込まれます（ハローワーク）。</li>
</ol>
<details class="more" id="seigen"><summary>自分から辞めた人の給付制限：3か月になる場合・なくなる場合<span class="more-key">5年間に2回以上の人などは3か月。教育訓練を受けると、なくなる場合があります。</span></summary><div class="more-body">
<ul>
<li>5年間に2回以上、正当な理由なく自分から辞めて受給資格の決定を受けた人や、重大な理由で解雇された人（重責解雇）は3か月です（厚生労働省）。自分に当てはまる長さは、ハローワークで確かめてください。</li>
<li>2025年4月以降に、学び直しのための教育訓練などを受けた（受けている）ときは、給付制限が解除され、基本手当を受けられるようになりました。訓練をする学校などが出す証明書が必要です。対象になる訓練と時期は、ハローワークで確かめてください（厚生労働省）。</li>
</ul>
</div></details>
<h3>ハローワークへの持ち物</h3>
<ul>
<li>離職票-1・-2</li>
<li>マイナンバーが分かるもの</li>
<li>本人確認書類</li>
<li>写真2枚（縦3.0cm×横2.4cm。マイナンバーカードを見せれば省略できます）</li>
<li>本人名義の通帳かキャッシュカード</li>
</ul>
<p class="small">持ち物はハローワークの案内によります。</p>
<details class="more"><summary>辞めた理由（自己都合・会社都合）に納得できないとき</summary><div class="more-body">
<p>たとえば、会社に辞めるよう勧められたのに「自己都合」とされているときは、ハローワークに相談してください。ハローワークが事実を調べて、離職理由を判定します（ハローワーク）。離職理由によって、受け取れる日数や、支給が始まる時期が変わります。</p>
</div></details>
<h3>気をつけること</h3>
<ul>
<li><b>早めに行ってください。</b>
  <ul>
  <li>受け取れるのは、原則として離職した日の翌日から1年の間です。所定給付日数が330日の人は1年と30日、360日の人は1年と60日です（ハローワーク）。自分の期限は、受給資格者証で確かめられます。</li>
  <li>病気・けが・妊娠・出産・育児などで30日以上働けないときは、受け取れる期間を延ばせます（最長で、本来の1年に3年を足した期間。ハローワーク）。</li>
  <li>手続きが遅れると、日数が残っていても、1年を過ぎた分は受け取れないおそれがあります（当サイトの判断です）。</li>
  </ul>
</li>
<li>受け取っている間に、アルバイト・パート・試用期間などで働いたり、内職や手伝いをしたりしたときは、必ず失業認定申告書で申告してください。申告しないと不正受給になり、支給が止まり、厳しい処分があります（ハローワーク）。</li>
</ul>

<h3 id="hatarakenai">病気・けが・出産・育児などで、すぐ働けないとき</h3>
<ul>
<li>失業給付は、働ける状態で仕事を探していることが条件です。すぐ働けないときは、受け取れる期間を延ばす手続き（受給期間の延長）をハローワークでします。働けない状態が30日以上続いたら、早めに申請します。郵送や代理（委任状が必要）でもできます（東京労働局）。</li>
<li>病気やけがで辞めた人は、会社の健康保険から<b>傷病手当金</b>を、退職後も続けて受け取れる場合があります。条件は、退職日までに続けて1年以上入っていたことと、退職日に傷病手当金を受けているか、受けられる状態だったことです（協会けんぽ）。加入していた協会けんぽの支部か健康保険組合に確かめてください。</li>
<li>医療費が払えないとき、長く働けず障害年金を考えるときは、<a href="../byouki/">病気やけがで働けないとき</a>で、今日することと言う文を出せます。</li>
</ul>

<!--row-end-->
<details class="more" id="kyushoku"><summary>雇用保険に入っていなかった人・受け取りが終わった人：求職者支援制度（受講料が無料の職業訓練）<span class="more-key">テキスト代は自己負担。月10万円の給付金には、収入・資産・出席などの条件があります。給付金の条件に当たらなくても、無料の訓練は受けられます。</span></summary><div class="more-body">
<p>雇用保険の失業給付を受けられない人は、<b>受講料が無料の職業訓練</b>（求職者支援訓練）を受けられる場合があります。<b>テキスト代は自己負担</b>です（厚生労働省）。</p>
<ul>
<li>対象の例：雇用保険に入っていなかった人、自営業・フリーランスをやめた人、受け取りが終わった人など（厚生労働省）。</li>
<li><b>雇われていたのに雇用保険に入っていなかった人</b>は、先に確かめることがあります。入る条件を満たしていたのに会社が手続きをしていなかったときは、本人が、事業所の所在地を管轄するハローワークに「雇用保険に入っていたはずか確かめたい」と請求できます（被保険者であることの確認の請求。厚生労働省）。さかのぼって入れるのは原則2年で、給与から雇用保険料が引かれていたことが給与明細などで分かれば、2年より前も認められます（東京労働局）。雇用契約書や給与明細があれば持っていきます。</li>
<li>受けるには、ハローワークに求職の申込みをし、訓練が必要だとハローワークに認められる（受講のあっせんを受ける）ことが必要です（厚生労働省）。</li>
</ul>
<ul>
<li>条件を満たすと、訓練の間、月10万円の給付金と交通費（上限あり）が出ます（厚生労働省）。</li>
<li>給付金の主な条件（ほかにもあります。厚生労働省）：
<ul>
<li>本人の収入が月8万円以下</li>
<li>世帯の収入が月30万円以下</li>
<li>世帯の金融資産が300万円以下</li>
<li>いま住んでいる所のほかに、土地・建物を持っていない</li>
<li>訓練の日に全部出席する（原則）。やむを得ない理由で欠席し、証明できるときは、8割以上の出席が必要です。育児・介護をしている人と、基礎コースを受ける人は、証明できないときも8割以上の出席で認められます（厚生労働省）。欠席しそうなときは、訓練の実施機関かハローワークに早めに確かめてください。</li>
</ul></li>
<li>本人の収入が月8万円を超えて給付金の条件に当たらなくても、本人の収入が月12万円以下・世帯の収入が月34万円以下で、ほかの条件を満たせば、交通費（通所手当）だけ受けられる場合があります。交通費が用意できなくて受講をあきらめる前に、ハローワークで聞いてください（厚生労働省）。</li>
<li>給付金の条件に当たらなくても、受講料が無料の訓練は受けられます（厚生労働省）。</li>
<li>窓口は、住所地のハローワークです。</li>
</ul>
</div></details>
<p>仕事探しや学び直しをどう進めるか迷うときは、<a href="../shigoto/">仕事を探す・学び直す</a>で、したいことから相談先と伝える文を選べます。家計の見直しや住まい、人とのつながりの相談先は、<a href="../tatenaoshi/">暮らしを立て直す</a>にあります。</p>

<h2 id="notyet">4. まだ辞めていない・「辞めてほしい」と言われたとき</h2>
<ul>
<li>会社から渡された退職届や合意書に、<b>その場で署名しないでください</b>。持ち帰って考えたいと伝えてかまいません。いつ・誰が・何と言ったかを、その日のうちにメモしておきます（当サイトの判断です）。</li>
</ul>
<details class="more" id="notyet-kaiko"><summary><h3>解雇すると言われたとき</h3><span class="more-key">会社は少なくとも30日前に予告するか、解雇予告手当を払う決まりです（例外あり）。</span></summary><div class="more-body">
<p>解雇するとき、会社は少なくとも30日前に予告しなければなりません。予告がないときは、30日分以上の平均賃金（解雇予告手当）を受け取る権利があります。日数が足りない予告なら、足りない日数分です。例外もあります（厚生労働省）。</p>
</div></details>
<details class="more" id="notyet-soudan"><summary><h3>無料で相談できる所：総合労働相談コーナー</h3><span class="more-key">予約は不要。面談か電話で相談できます。</span></summary><div class="more-body">
<p>都道府県の労働局などにある<b>総合労働相談コーナー</b>は、解雇・雇止め・いじめ・嫌がらせなど、働くことのあらゆる相談を受けています。予約は不要で、無料です。面談か電話で相談でき、必要なら労働基準監督署などにつないでくれます（厚生労働省）。近くのコーナーと電話番号は、<a href="https://www.mhlw.go.jp/general/seido/chihou/kaiketu/soudan.html" rel="noopener">総合労働相談コーナーの一覧（厚生労働省）</a>で探せます。</p>
</div></details>

<h2 id="money">5. お金が足りないとき</h2>
<p>困りごとに合わせて、次の4つがあります。どれに当たるか分からないときは、まず自立相談支援機関に相談してください。今日・明日の食べ物やお金もないときは、それより先に福祉事務所へ（<a href="{{up}}seikatsuhi/#shokuhi">今日・明日の食べ物やお金がないとき</a>）。</p>
<p class="small">食べ物、電気・ガス・水道、税や保険料の支払い、借金の困りごとは、<a href="{{up}}seikatsuhi/">生活費が足りないとき</a>で、今日することと言う文を出せます。</p>
<details class="more"><summary>どこに相談すればよいか分からないとき：自立相談支援機関</summary><div class="more-body">
<ul>
<li>仕事や家賃、生活費の困りごとを聞き、一緒に支援の計画を作る窓口です（厚生労働省）。</li>
<li>名前は地域で違います（「くらしの相談窓口」など）。</li>
<li>探し方：<a href="https://minna-tunagaru.jp/ichiran/" rel="noopener">自立相談支援機関の一覧</a>か、「（市区町村名） 自立相談支援」で検索します。</li>
</ul>
</div></details>
<details class="more"><summary>家賃が払えない・払えなくなりそうなとき：住居確保給付金<span class="more-key">仕事を失ってから原則2年以内（延ばせる場合あり）。収入・預貯金・求職活動の条件があります。</span></summary><div class="more-body">
<ul>
<li>仕事を失ってから原則2年以内なら、家賃の補助の対象になる場合があります。病気・けが・育児などで30日以上続けて仕事を探せなかった期間がある人は、その日数を足せる（最長4年）ので、2年を過ぎていても相談してください（厚生労働省）。</li>
<li>収入・預貯金・求職活動の条件があります。</li>
<li><a href="{{up}}yachin/">家賃が払えないとき</a>のページで、電話で言う文と順番を出せます。</li>
</ul>
</div></details>
<details class="more"><summary>給付が出るまでの急ぎのお金：緊急小口資金<span class="more-key">借金なので返す必要があります。審査があり、申し込んでから日数がかかります。</span></summary><div class="more-body">
<ul>
<li>社会福祉協議会の、急にお金が足りなくなったときの無利子の小口の貸付です。</li>
<li>返す必要があり、審査があります。</li>
<li>愛知県の案内では、10万円以内で、申し込みから最短でも5営業日かかります。条件は都道府県で違う場合があります。</li>
</ul>
</div></details>
<details class="more"><summary>手持ちのお金がほとんどないとき：生活保護</summary><div class="more-body">
<ul>
<li>相談できます。窓口は、市区町村の福祉事務所です。</li>
<li>失業給付など、ほかの制度で受け取れるお金があるときはまずそれを使い、それでも国が決める最低限の生活費に足りない分が支給される仕組みです（厚生労働省）。</li>
<li>窓口で言う文、申請のあとの流れ、断られたときのことは、<a href="../seikatsuhogo/">生活保護を申請したいとき</a>にまとめています。</li>
</ul>
</div></details>

<h2 id="tomatta">6. 手続きのあとで止まったとき</h2>
<p>手続きをしたあとや、相談を始める前に先に進めなくなったときの、次の一歩です。</p>
<h3>振り込みや結果の連絡が来ない</h3>
<ul>
<li>失業給付は、失業の認定の日から通常5営業日で振り込まれます（ハローワーク）。過ぎても入らないときは、ハローワークに問い合わせてください。</li>
<li>ほかの手続きは、窓口に「〇月〇日に〇〇を申請しました。結果はいつごろ出ますか」と聞きます。答えと担当の人の名前をメモします。</li>
</ul>
<h3>「支給しない」などの決定の通知が届いた</h3>
<ul>
<li>通知は捨てずにしまっておき、届いた日をメモします。理由が分からないときは、決定した窓口に聞いてかまいません。</li>
<li><b>雇用保険（失業給付など）の決定</b>に不服があるときは、都道府県労働局の雇用保険審査官に審査請求ができます。期限は、決定を知った日の翌日から<b>3か月以内</b>です。ハローワークを通じて申し出ることもできます（厚生労働省）。正当な理由で期限までに出せなかったことを示せたときは、過ぎても認められる例外があります（労働保険審査官及び労働保険審査会法第8条）。</li>
<li><b>健康保険の給付（傷病手当金など）の決定</b>は、まず協会けんぽや健康保険組合に理由を聞きます（四国厚生局）。それでも不服があるときは、地方厚生局の社会保険審査官に審査請求ができます。期限は、決定を知った日の翌日から<b>3か月以内</b>で、協会けんぽや健康保険組合を通して出すこともできます。期限を過ぎたことに正当な理由があると認められたときは、例外とされています（近畿厚生局）。</li>
<li>ほかの決定は、通知の終わりのほうに、不服があるときの申し立て先と期限が書かれていないか見てください。不服を申し立てられる決定のときは、それを知らせることになっています（総務省）。行政不服審査法による審査請求の期限は、原則、知った日の翌日から3か月で、決定の日の翌日から1年を過ぎるとできなくなります。正当な理由があるときは例外があります（総務省）。</li>
<li>期限を過ぎてしまっても、自分で「もう無理」と決めずに、通知に書かれた申し立て先に事情を伝えて確かめてください。</li>
</ul>
<h3>書類がそろわない</h3>
<ul>
<li>離職票が届かないときは、待たずにハローワークに問い合わせます（<a href="#hellowork">3. ハローワークで失業給付</a>）。</li>
<li>ほかの書類も、窓口に「どの書類が、なぜそろえられないか」を伝えて、代わりになるものがないか聞きます。出す期限があるときは、期限の前に連絡して事情を伝えます。</li>
</ul>
<h3>まだ相談できていない・電話や外出が難しい</h3>
<ul>
<li>電話がこわいときは、下の<a href="#say">窓口でそのまま言える文</a>を読み上げるか、窓口で画面を見せてください。家族や友人に隣にいてもらう、了解のうえで代わりにかけてもらう方法もあります（<a href="{{up}}sasaeru/denwa/">代わりに電話するときの手順</a>）。</li>
<li>電話も外出も難しく、頼める人もいないときは、厚生労働省の「すまこま。」に、メールのフォームで相談を始める方法もあります。困りごとの整理と、地域の相談窓口へのつなぎ・つなぎ直しをしています。メールは24時間送れますが、返事がいつ来るかは案内に書かれていません（<a href="https://sumakoma.mhlw.go.jp/first-time_users/" rel="noopener">すまこま。「初めての方へ」</a>）。すまこま。のフォームには電話番号の欄があり、窓口へつなぐときは名前や電話番号を聞かれます。<b>電話番号を持っていない・使えない</b>ときは、よりそいホットラインの<a href="https://comarigoto.jp/" rel="noopener">チャット相談</a>（毎日16時〜22時）で、暮らしの困りごとを文字で相談できます（社会的包摂サポートセンター）。</li>
</ul>
<h3>別の窓口を案内された</h3>
<ul>
<li>案内された窓口の名前と電話番号をメモし、「〇〇（最初の窓口）から案内されて連絡しました」と伝えます。</li>
<li>どこに何を頼めばよいか分からなくなったときは、最初の窓口に、もう一度確かめてかまいません。</li>
</ul>
<h3>決まるまでの食べ物や寝る場所がない</h3>
<p>市区町村の福祉事務所に、いま困っていることを具体的に、はっきり伝えてください。たとえば「今日・明日の食べ物がない」「今夜寝る場所がない」のうち、当てはまることだけを伝えます。生活保護は、必要な書類がそろっていなくても申請できます（厚生労働省）。<a href="#kinkyu">このページの上の緊急の案内</a>に、今すぐの相談先があります。</p>
<!--row-end-->
<p class="small">生活保護の申請のあとで連絡がない・断られたときは、<a href="../seikatsuhogo/#tomatta">生活保護を申請したいときの「連絡がない・断られたとき」</a>に次の一歩があります。住居確保給付金の申請のあとで止まったときは、<a href="../yachin/#after">家賃が払えないときの「相談のあとで、どうなりましたか」</a>で場面を選んでください。</p>

<h2 id="say">窓口でそのまま言える文</h2>
<p>行く先を開いて、〇〇のところを書き換え、読み上げるか、画面を見せてください。</p>
{say_more("yakusho", "市区町村の役所（国民健康保険・国民年金の窓口）で",
     "〇月〇日に会社を退職しました。国民健康保険と国民年金の手続きについて相談したいです。失業した人の国民健康保険料の軽減（非自発的失業者の軽減）と、国民年金保険料の失業による免除についても教えてください。今日そろっていない書類があれば、何を、いつまでに持ってくればよいか教えてください。")}
{say_more("hw", "ハローワークで",
     "〇月〇日に退職しました。求職の申込みと、雇用保険で受けられる給付の手続きをしたいです。離職票を持ってきました。",
     '<p class="small">離職票がまだ届いていないときは、最後の文を「離職票がまだ届いていません。どうすればよいか、先に進められる手続きがあるかを教えてください。」に替えてください。</p>')}
{say_more("kaisha", "会社に（離職票が届かないとき）",
     "〇月〇日に退職した〇〇です。離職票がまだ届いていません。いつ、どこに送っていただけるか教えてください。")}
{say_more("jiritsu", "自立相談支援機関に電話で",
     "今月の家賃や生活費の支払いが難しく、相談したいです。使える制度と、相談の予約の取り方を教えてください。")}

<h2>家族や友人が仕事を失ったとき</h2>
<p>このページを一緒に開いて、上の「あなたの場合を選ぶ」を本人と選んでください。調べるのと電話の準備はあなたが手伝い、本人が話せるときは本人から話します。本人が話すのが難しいときは、了解を得て代わりに事情を伝え、どう確認すればよいかを窓口に聞きます。<a href="{{up}}sasaeru/shitsugyo-yachin/">家族や友人が仕事を失い、家賃が払えないとき</a>も参考にしてください。</p>

<p class="small">このページは、福祉や法律の専門家の監修を受けたものではありません。厚生労働省・日本年金機構・協会けんぽ・自治体の資料を読んで、運営者がまとめたものです。受けられるかどうかを決めるのは、それぞれの窓口です。</p>
"""

# ---------------------------------------------------------------- 画面の中だけで動く部分（送らない・保存しない）
SCRIPT = r"""<script>
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var WEEK = ["日", "月", "火", "水", "木", "金", "土"];

  function parseDate(s) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s || "");
    if (!m) return null;
    var d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3]));
    return isNaN(d.getTime()) ? null : d;
  }
  function addDays(d, n) { return new Date(d.getTime() + n * 86400000); }
  function addYear(d) { return new Date(Date.UTC(d.getUTCFullYear() + 1, d.getUTCMonth(), d.getUTCDate())); }
  function label(d) { return d.getUTCFullYear() + "年" + (d.getUTCMonth() + 1) + "月" + d.getUTCDate() + "日（" + WEEK[d.getUTCDay()] + "）"; }
  function todayJst() {
    var n = new Date(Date.now() + 9 * 3600000);
    return new Date(Date.UTC(n.getUTCFullYear(), n.getUTCMonth(), n.getUTCDate()));
  }

  // 祝日と休日（内閣府「国民の祝日について」で 2026-11-19 に確認。2028年分は 2027年2月に公表される）
  var HOLIDAYS = {
    2026: ["01-01", "01-12", "02-11", "02-23", "03-20", "04-29", "05-03", "05-04", "05-05", "05-06", "07-20", "08-11", "09-21", "09-22", "09-23", "10-12", "11-03", "11-23"],
    2027: ["01-01", "01-11", "02-11", "02-23", "03-21", "03-22", "04-29", "05-03", "05-04", "05-05", "07-19", "08-11", "09-20", "09-23", "10-11", "11-03", "11-23"]
  };
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function isHoliday(d) {
    var list = HOLIDAYS[d.getUTCFullYear()];
    return !!list && list.indexOf(pad(d.getUTCMonth() + 1) + "-" + pad(d.getUTCDate())) >= 0;
  }
  function isOff(d) { var w = d.getUTCDay(); return w === 0 || w === 6 || isHoliday(d); }
  function yearEnd(d) { var m = d.getUTCMonth() + 1, x = d.getUTCDate(); return (m === 12 && x >= 29) || (m === 1 && x <= 3); }
  // 20日目が土日・祝日なら翌営業日（協会けんぽ）。祝日の表がない年は、確かな日付として出さない。
  function nextBusinessDay(d, skipYearEnd) {
    var x = d, sure = true;
    for (var i = 0; i < 10 && (isOff(x) || (skipYearEnd && yearEnd(x))); i++) x = addDays(x, 1);
    for (var y = d.getUTCFullYear(); y <= x.getUTCFullYear(); y++) if (!HOLIDAYS[y]) sure = false;
    return { date: x, sure: sure, moved: x.getTime() !== d.getTime() };
  }

  // 任意継続の申し出の期限。日付と「確かな日付か」を同じところで決め、期限の一覧と「今日やること」の両方で使う。
  // 祝日の表がない年や、年末年始にかかるときは sure=false（窓口に確かめる。期限切れとは言わない）。
  function niniDeadline(leave) {
    var day20 = addDays(leave, 20), regular = nextBusinessDay(day20);
    var yearEndWindow = yearEnd(day20) || yearEnd(regular.date);
    var nb = yearEndWindow ? nextBusinessDay(day20, true) : regular;
    return { date: nb.sure ? nb.date : day20, day20: day20, moved: nb.sure && nb.moved,
      holidaysKnown: nb.sure, yearEnd: yearEndWindow, sure: nb.sure && !yearEndWindow };
  }

  // 14日目は暦で計算。条例の休日は自治体ごとに違うので、閉庁が考えられる日は期限と断定しない。
  function municipalDeadline(leave) {
    var day14 = addDays(leave, 14);
    return {date: day14, sure: !!HOLIDAYS[day14.getUTCFullYear()] && !isOff(day14) && !yearEnd(day14)};
  }

  function municipalDateNote(d14) {
    return d14.sure ? "" : "14日目が役所の休みの場合、条例の休日に応じて期限が変わることがあります。市区町村に期限と届け出方法を確かめてください。";
  }

  // 期限の目安。leave は退職日（最後に在籍した日）。
  // 健康保険が「会社の健康保険」なら期限を出す。「分からない」・未回答なら「会社の健康保険だった場合」と断って出す。
  function nenkinDeadline(leave, pre) {
    var d14 = municipalDeadline(leave);
    return { date: d14.date, sure: d14.sure, refLabel: "14日目の目安。市区町村に確認", referenceKind: "municipal14", what: pre + "国民年金の切り替え（市区町村の役所）", note: municipalDateNote(d14) + "厚生年金に入っていた20歳以上60歳未満で、次の会社にすぐ入らない人。退職日の翌日から14日以内（日本年金機構）。配偶者の扶養に入る人は、配偶者の勤め先を通して手続きします" };
  }
  function deadlines(a, leave) {
    var out = [];
    if (!leave) return out;
    var maybe = a.kenpo !== "company";
    if (a.kenpo !== "kokuho" && a.kenpo !== "family") {
      var pre = maybe ? "（会社の健康保険だった場合）" : "";
      var d14 = municipalDeadline(leave);
      var dateNote = municipalDateNote(d14);
      out.push({ date: d14.date, sure: d14.sure, refLabel: "14日目の目安。市区町村に確認", referenceKind: "municipal14", what: pre + "国民健康保険を選ぶなら、その届出（市区町村の役所）", note: dateNote + "原則14日以内（国民健康保険法施行規則第3条）。必要な書類と届け方は市区町村で確かめる。過ぎていても早めに" });
      out.push(nenkinDeadline(leave, pre));
      var nd = niniDeadline(leave);
      var note = "退職日の翌日から20日以内。20日目が土日・祝日なら翌営業日。郵送は、申出期限までに支部に届くように（必着・消印ではありません）。健康保険組合の人は組合に確かめてください。";
      if (nd.yearEnd) {
        note = "20日目は" + label(nd.day20) + "。年末年始の休業にかかります。" +
          (nd.holidaysKnown ? "表示した日付は、通常の休業日で計算した次の営業日で、確定した申出期限ではありません。" : "") +
          "協会けんぽの担当支部に締め切りを確かめ、休み前に手続きできるときは早めに。" + note;
      } else if (nd.moved) note = "20日目の" + label(nd.day20) + "が土日・祝日のため、翌営業日にしています。" + note;
      if (!nd.holidaysKnown) note = "この年の祝日はまだ公表されていないため、表示は調整前の20日目です。" + note;
      out.push({ date: nd.date, sure: nd.sure, refLabel: nd.yearEnd && nd.holidaysKnown ? "休業明けの目安。期限は支部に確認" : "", what: pre + "任意継続を選ぶなら、その申し出（協会けんぽの支部）", note: note });
    } else if (a.ins !== "self") {
      // 健康保険と年金は別（2026-12-06 点検）：国保組合（建設国保など）や家族の扶養でも、厚生年金に入っていた人は国民年金の手続きが要る
      out.push(nenkinDeadline(leave, "（厚生年金に入っていた場合）"));
    }
    if (a.ins !== "no" && a.ins !== "self") {
      // 原則1年の目安。所定給付日数や延長で長くなる人がいるので、確かな期限としては出さない（「過ぎています」と言い切らない）
      out.push({ date: addYear(leave), sure: false, what: "失業給付を受け取れる期間の終わりの目安（受給期間。原則1年）", note: "所定給付日数が330日の人は1年と30日、360日の人は1年と60日。病気・育児などで延長した人はさらに長くなります（ハローワーク）。自分の期限は受給資格者証で確かめ、過ぎていそうでもハローワークに相談してください。手続きはこれよりずっと早く" });
    }
    return out;
  }

  // 今日やること（一つ）と、続けてやること。
  // 答えていないこと・「分からない」は、加入していたと決めつけず「確かめる」と案内する。
  // 各項目は「手続き名（name）／対象（who）／期限（when）／相談先（where）／すること（what）」に分けて持つ（2026-12-02 見つけやすさの改修）。
  // 画面は項目ごとに見出しと欄で出す。today・next は、その欄をつないだ文（テストと読み上げの確認用。画面に出る文と同じ中身）。
  function flat(x) { return [x.name, x.who, x.when, x.where, x.what].filter(Boolean).join("。"); }
  function plan(a, leave, today) {
    var since = leave && today ? Math.round((today - leave) / 86400000) : null;
    var late = since !== null && since > 14 ? "14日を過ぎていても、できるだけ早く。" : "";
    // 14日目が役所の休みでも、目安の日を過ぎたことは伝える（2026-12-03。前は休日の注意に置き換わり、何日過ぎても「過ぎています」が出なかった）。
    // 休日に期限がずれるかは自治体の条例による（docs/shitsugyo.md）ので、期限切れとは書かず、市区町村に確かめるよう添える
    if (late && !municipalDeadline(leave).sure) late = "14日目の目安を過ぎています。手続きはできるだけ早く進め、休日の扱いと届け出方法を市区町村に確かめてください。";
    var nd = leave ? niniDeadline(leave) : null;
    var past = nd && today ? today - nd.date > 0 : false;
    // 期限が確かな日付で、それを過ぎたときだけ任意継続を外す。確かでない日付（年末年始・祝日の表がない年）では外さない
    var niniOver = past && nd.sure;
    var niniUnsure = nd && !nd.sure;
    var choose = niniOver
      ? { name: "健康保険の加入先を選ぶ", who: "会社の健康保険に入っていた人",
          when: late + "任意継続の申し出の期限の20日は過ぎています。間に合うか分からないときは、協会けんぽの支部か健康保険組合に聞く",
          where: "国民健康保険は市区町村の役所。家族の扶養は家族の勤め先",
          what: "退職後の健康保険を、国民健康保険か家族の扶養から選ぶ" }
      : niniUnsure
      ? { name: "健康保険の加入先を選ぶ", who: "会社の健康保険に入っていた人",
          when: late + "任意継続の申し出の期限は、年末年始や祝日の扱いで変わるため、今日のうちに協会けんぽの支部か健康保険組合に確かめる",
          where: "国民健康保険は市区町村の役所、任意継続は協会けんぽの支部か健康保険組合",
          what: "退職後の健康保険を、国民健康保険・任意継続・家族の扶養から選ぶ" }
      : { name: "健康保険の加入先を選ぶ", who: "会社の健康保険に入っていた人",
          when: late + "退職日の翌日から、国民健康保険の届出は原則14日以内、任意継続の申し出は20日以内",
          where: "国民健康保険は役所、任意継続は協会けんぽの支部か健康保険組合で聞けます",
          what: "退職後の健康保険を、国民健康保険・任意継続・家族の扶養から選ぶ。保険料と条件を比べて決める" };
    var check = { name: "辞める前の健康保険と年金を確かめる", who: "辞める前の健康保険を選んでいない人・分からない人",
      when: late + "会社の健康保険と厚生年金だった人は、退職日の翌日から14日・20日の期限があります",
      where: "保険証や資格確認書の保険の名前を見るか、会社に聞く",
      what: "会社の健康保険だったか、厚生年金に入っていたかを確かめる（年金は給与明細の「厚生年金保険料」で分かります）", labels: { where: "確かめ方" } };
    // 国民年金への切り替え・配偶者の扶養（第3号）は、20歳以上60歳未満の人が対象（日本年金機構）。年齢は聞いていないので、条件を文に残す
    var nenkin = { name: "年金の手続きをする", who: "厚生年金に入っていた20歳以上60歳未満の人。60歳以上の人は、国民年金に入る義務はありません（受給資格期間が足りないときなどは、65歳まで任意で加入できます）",
      when: late + "国民年金への切り替えは、退職日の翌日から14日以内",
      where: "次の会社にすぐ入らない人は市区町村の役所。配偶者の扶養に入る人は配偶者の勤め先",
      what: "次の会社にすぐ入らない人は、役所で国民年金に切り替える（下の「市区町村の役所で」の文が使えます）。配偶者の扶養に入る人は、配偶者の勤め先を通して手続きする" };
    // もともと国保・家族の扶養を選んだ人にも、厚生年金だった場合の年金の手続きを残す（2026-12-06 点検。健康保険と年金は別。
    // 例：国保組合（建設国保など）と厚生年金に入っていた人）
    var nenkinMaybe = { name: "厚生年金だったなら、年金の手続きをする", who: "辞める前に厚生年金に入っていた20歳以上60歳未満の人（給与明細で「厚生年金保険料」が引かれていた人）。健康保険が国民健康保険や家族の扶養でも、年金は別です",
      when: nenkin.when, where: nenkin.where, what: nenkin.what };
    var hw = { name: "ハローワークで失業給付の手続きをする", who: a.ins === "yes" ? "雇用保険に入っていた人" : "雇用保険に入っていた人（給与明細で「雇用保険」が引かれていたかで分かります）",
      where: "住所地のハローワーク（平日8時30分〜17時15分。16時前に行くのがおすすめ）",
      what: "離職票が届いていれば、ハローワークで求職の申込みをする。まだ届いていなければ、会社にいつ届くか聞き、届かないときや会社と連絡が取れないときは、住所地のハローワークに相談する" };
    var kyu = { name: "求職者支援制度について聞く", who: "雇用保険の失業給付を受けられない人",
      where: "住所地のハローワーク",
      what: "求職者支援制度について聞く（受講料が無料の職業訓練。テキスト代は自己負担。条件に合えば月10万円の給付金があります）" };
    var jiritsu = { name: "生活費の相談の予約を取る", who: "家賃や今月の生活費が足りない・足りなくなりそうな人",
      where: "市区町村の自立相談支援機関",
      what: "電話して、相談の予約を取る（下の「自立相談支援機関に電話で」の文が使えます）" };
    var menjo = { name: "国民年金保険料の免除を申請する", who: "国民年金の保険料を払うのが難しい人",
      when: "14日の期限とは別で、過ぎていても申請できます",
      where: "市区町村の役所（国民年金の窓口）。年金事務所や郵送、電子申請でもできます",
      what: "失業による免除を申請する。離職票か受給資格者証などの写しを添えます" };

    var items = [];
    function add(x, k) { x.key = k; items.push(x); }
    if (a.why === "notyet") {
      add({ name: "その場で署名せず、労働相談をする", who: "会社から辞めるように言われている人",
        where: "総合労働相談コーナー（予約不要・無料）",
        what: "会社から渡された書類に、その場で署名しない。言われたことをメモして、総合労働相談コーナー（予約不要・無料）に相談する" }, "corner");
      if (a.money === "short") add(jiritsu, "jiritsu");
      add({ name: "辞めることが決まったら", what: "もう一度このページで「辞めた理由」を選び直す" }, "");
    } else {
      if (a.money === "short") add(jiritsu, "jiritsu");
      if (a.kenpo === "company") { add(choose, "kokuho"); add(nenkin, "nenkin"); }
      else if (a.kenpo !== "kokuho" && a.kenpo !== "family") add(check, "check");
      if (a.ins === "no") {
        add({ name: "雇用保険の加入の記録を確かめる", who: "雇われていたが、雇用保険に入っていなかった人",
          where: "勤めていた事業所の所在地を管轄するハローワーク",
          what: "雇用契約書や給与明細を用意して、雇用保険に入っていたはずか（加入の記録）を確かめたいと伝える。会社が手続きをしていなかったときは、さかのぼって入れる場合がある" }, "kyu");
        add(kyu, "kyu");
      }
      else if (a.ins === "self") add(kyu, "kyu");
      else add(hw, "hw");
      if (a.kenpo === "family" && a.ins !== "no" && a.ins !== "self") add({ name: "家族の扶養のままでよいか確かめる", who: "家族の健康保険の扶養に入っていて、失業給付を受ける人",
        when: "基本手当の日額（受給資格者証に書かれる）が分かった時点で、受け取り始める前に",
        where: "家族の勤め先",
        what: "日額を伝え、扶養のままでよいか確かめる", labels: { when: "いつ" } }, "");
      if (a.kenpo === "company") {
        if (a.why === "company") add({ name: "国民健康保険料の軽減を入れた額を聞く", who: "会社の都合で辞めた人",
          where: "市区町村の役所（国民健康保険の窓口）",
          what: "軽減を入れた国民健康保険料を聞き、任意継続と比べる" }, "kokuho");
        else if (a.why === "self" || a.why === "unknown" || !a.why) add({ name: "国民健康保険料が軽くなるか聞く", who: "病気・けが・家族の看護など、やむを得ない事情で辞めた人",
          where: "市区町村の役所（国民健康保険の窓口）",
          what: "自分から辞めても国民健康保険料が軽くなる場合がある。当てはまるかは離職理由の判定で決まるので、軽減を入れた額を聞き、任意継続と比べる" }, "kokuho");
      }
      if ((a.kenpo === "kokuho" || a.kenpo === "family") && a.ins !== "self") add(nenkinMaybe, "nenkin");
      if (a.why === "company" || a.money === "short") add(menjo, "nenkin");
    }
    return { items: items, today: flat(items[0]), next: items.slice(1).map(flat), keys: items.map(function (x) { return x.key; }) };
  }

  function read() {
    var a = {};
    ["why", "ins", "kenpo", "money"].forEach(function (n) {
      var c = document.querySelector('input[name="' + n + '"]:checked');
      a[n] = c ? c.value : "";
    });
    return a;
  }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }

  // 各項目の操作：主な操作（primary）は一つ、補助（aux）はそのほかのリンク。
  // 市区町村名が入っているときは、その用件の窓口の検索を主な操作にする（押したときだけ Google に送る）。
  var FIND = {
    jiritsu: ["https://minna-tunagaru.jp/ichiran/", "自立相談支援機関の一覧（都道府県から探す）"],
    hw: ["https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/koyou_roudou/koyou/hellowork.html", "ハローワークの所在地（都道府県から探す）"],
    corner: ["https://www.mhlw.go.jp/general/seido/chihou/kaiketu/soudan.html", "総合労働相談コーナーのご案内（厚生労働省）"]
  };
  var CITY = ["#city", "市区町村を入れて窓口を探す"];
  var PRIMARY = { jiritsu: FIND.jiritsu, hw: FIND.hw, kyu: FIND.hw, corner: FIND.corner, kokuho: CITY, nenkin: CITY };
  var LINKS = {
    jiritsu: [["#say_jiritsu_d", "電話で言う文"], ["../yachin/", "家賃の相談の順番と言う文"], ["../seikatsuhi/", "生活費が足りないとき"]],
    kokuho: [["#say_yakusho_d", "役所で言う文"], ["#kenpo-company", "健康保険の3つの選び方"]],
    nenkin: [["#say_yakusho_d", "役所で言う文"], ["#nenkin", "年金の手続きの説明"]],
    hw: [["#say_hw_d", "ハローワークで言う文"], ["#say_kaisha_d", "会社に言う文（離職票が届かないとき）"]],
    kyu: [["#kyushoku", "求職者支援制度の説明"]],
    check: [["#kenpo-unknown", "どの保険だったか分からないとき"]]
  };
  // 市区町村名からの窓口の検索。検索の言葉は、市区町村の欄の下のボタン（data-office-query）と同じにする（テストで一致を確かめる）
  var OFFICE = {
    jiritsu: ["生活困窮 自立相談 窓口 電話", "生活費の相談窓口を探す"],
    kokuho: ["国民健康保険 退職 加入 窓口", "国保の窓口を探す"],
    nenkin: ["国民年金 窓口", "年金の窓口を探す"]
  };
  function searchUrl(city, q) { return "https://www.google.com/search?" + new URLSearchParams({q: city + " " + q}).toString(); }
  function updateOfficeSearch(city) {
    $("officeCity").textContent = city;
    $("officeSearch").hidden = !city;
    if (!city) $("officeMore").open = false;
    document.querySelectorAll("[data-office-query]").forEach(function (link) {
      if (city) link.href = searchUrl(city, link.dataset.officeQuery);
      else link.removeAttribute("href");
    });
  }
  function acts(k, city) {
    var primary = PRIMARY[k] || null, aux = (LINKS[k] || []).slice(), sent = false;
    if (city && OFFICE[k]) {
      if (primary && primary !== CITY) aux.push(primary);
      primary = [searchUrl(city, OFFICE[k][0]), OFFICE[k][1]];
      sent = true;
    }
    return { primary: primary, aux: aux, sent: sent };
  }
  function a1(x, cls) {
    var ext = x[0].charAt(0) !== "#";
    return "<a" + (cls ? " class=\"" + cls + "\"" : "") + " href=\"" + esc(x[0]) + "\"" + (ext ? " rel=\"noopener\"" : "") + ">" + esc(x[1]) + "</a>";
  }
  var SENT_NOTE = "押すと、市区町村名と用件がGoogleに送られ、検索結果が開きます。";
  // big：今日やることの枠の中（主な操作を塗りのボタンで）。そうでないとき：続けてやること（主な操作も文字のリンクで、先頭に太字で）
  function links(k, big, city) {
    var x = acts(k, city), h = "";
    if (big) {
      if (x.primary) h += "<p class=\"act\">" + a1(x.primary, "btn primary") + "</p>" + (x.sent ? "<p class=\"small\">" + SENT_NOTE + "</p>" : "");
      if (x.aux.length) h += "<p class=\"act-aux\">" + x.aux.map(function (l) { return a1(l); }).join(" ・ ") + "</p>";
      return h;
    }
    var all = (x.primary ? [a1(x.primary, "act-main")] : []).concat(x.aux.map(function (l) { return a1(l); }));
    if (!all.length) return "";
    return "<p class=\"act-aux\">" + all.join(" ・ ") + "</p>" + (x.sent ? "<p class=\"small\">" + SENT_NOTE + "</p>" : "");
  }
  // 項目の中身：手続き名の下に「対象・期限・相談先・すること」を、ある欄だけ同じ順で出す
  var LABELS = [["who", "対象"], ["when", "期限"], ["where", "相談先"], ["what", "すること"]];
  function facts(x) {
    return "<dl class=\"facts\">" + LABELS.filter(function (l) { return x[l[0]]; }).map(function (l) {
      return "<div><dt>" + ((x.labels && x.labels[l[0]]) || l[1]) + "</dt><dd>" + esc(x[l[0]]) + "</dd></div>";
    }).join("") + "</dl>";
  }

  function render() {
    var a = read();
    var city = $("city").value.trim();
    updateOfficeSearch(city);
    var leave = parseDate($("leave").value);
    var today = todayJst();
    shownDay = today.getTime();
    var any = a.why || a.ins || a.kenpo || a.money || leave;
    $("toolBtns").hidden = !any && !city;
    if (!any) {
      if ($("todayOut").innerHTML !== DEFAULT_TODAY) $("todayOut").innerHTML = DEFAULT_TODAY;
      $("datesOut").innerHTML = "";
      $("nextOut").innerHTML = "";
      return;
    }
    var p = plan(a, leave, today), first = p.items[0];
    $("todayOut").innerHTML = "<h3>今日やること</h3><h4 class=\"today-title\">" + esc(first.name) + "</h4>" + facts(first) + links(first.key, true, city);
    var n = "";
    if (p.items.length > 1) n += "<h3>続けてやること</h3><ol class=\"next-list\">" + p.items.slice(1).map(function (x) {
      return "<li><h4>" + esc(x.name) + "</h4>" + facts(x) + links(x.key, false, city) + "</li>";
    }).join("") + "</ol>";
    n += "<p class=\"small\">病気・けが・出産・育児などで、すぐ働けないときは：<a href=\"#hatarakenai\">" + (a.ins === "no" || a.ins === "self" ? "傷病手当金など" : "受け取れる期間の延長と、傷病手当金") + "</a></p>";
    if (!city && p.keys.some(function (key) { return OFFICE[key]; })) {
      n += '<p class="small"><a href="#city">市区町村名を入力</a>すると、地域の窓口を探せます。</p>';
    }
    $("nextOut").innerHTML = n;
    var ds = deadlines(a, leave);
    if (!ds.length) { $("datesOut").innerHTML = leave ? "" : "<p class=\"small\">退職日を入れると、期限の日付が出ます。</p>"; return; }
    $("datesOut").innerHTML = "<h3>期限の目安（退職日 " + esc(label(leave)) + " から）</h3><ul class=\"dates\">" + ds.map(function (d) { return deadlineRow(d, today); }).join("") + "</ul><p class=\"small\">日付は目安です。数え方や休日の扱いは窓口で確かめてください。期限を過ぎていても、手続きはできるだけ早く進めてください。</p>";
  }

  function deadlineRow(d, today) {
    var left = Math.round((d.date - today) / 86400000);
    var tag = left < 0 ? "過ぎています" : (left === 0 ? "今日まで" : "あと" + left + "日");
    var head = d.sure ? esc(label(d.date)) + "まで</span><span class=\"tag\">" + tag : esc(label(d.date)) + (d.refLabel ? "（" + d.refLabel + "）" : "（目安。確かめてください）");
    // 14日目が休日で日付を確定できない行も、その日を過ぎたら札を出す（期限切れとは書かない。2026-12-03）
    if (!d.sure && d.referenceKind === "municipal14" && left < 0) head += "</span><span class=\"tag\">14日目の目安を過ぎています。できるだけ早く窓口へ確認";
    return "<li><span class=\"d\">" + head + "</span><br>" + esc(d.what) + "<br><span class=\"small\">" + esc(d.note) + "</span></li>";
  }

  // コピーの結果は、押したボタンのすぐ横に出す（2026-12-04 公開後レビュー R08：上の欄に出すと押した場所から見えなかった）
  function copy(id, btn) {
    var text = $(id).textContent;
    var msg = btn && btn.parentNode ? btn.parentNode.querySelector(".copy-msg") : null;
    var show = function (t) {
      Array.prototype.forEach.call(document.querySelectorAll(".copy-msg"), function (m) { m.textContent = ""; });
      if (msg) msg.textContent = t; else $("status").textContent = t;
    };
    var ok = function () { show("コピーしました。"); };
    var ng = function () { show("コピーできませんでした。文を長押しして選び、コピーしてください。"); };
    try { navigator.clipboard.writeText(text).then(ok, ng); } catch (err) { ng(); }
  }

  if (typeof window !== "undefined" && window.__SHITSUGYO_TEST__) {
    window.__SHITSUGYO_TEST__({ plan: plan, deadlines: deadlines, parseDate: parseDate, label: label, nextBusinessDay: nextBusinessDay, niniDeadline: niniDeadline, deadlineRow: deadlineRow, links: links, acts: acts, OFFICE: OFFICE, facts: facts });
    return;
  }
  var DEFAULT_TODAY = $("todayOut").innerHTML;
  var shownDay = null;

  // ---- 押すと選択肢が開く質問（家賃編と同じ形）----
  // スクリプトが動かないときは、HTML の open のまま全部開いている。動くときは、まだ答えていない最初の質問だけを開く。
  var QS = ["why", "ins", "kenpo", "money"];
  function answerText(n) {
    var c = document.querySelector('input[name="' + n + '"]:checked');
    return c ? c.parentNode.querySelector("span").firstChild.nodeValue : "";  // 主文だけ（補足は出さない）
  }
  function updateSummaries() {
    QS.forEach(function (n) {
      var el = $("qa_" + n), t = answerText(n);
      el.textContent = t || "まだ選んでいません";
      el.classList.toggle("set", !!t);
    });
  }
  function openFirstUnanswered(after) {
    var start = after ? QS.indexOf(after) + 1 : 0;
    for (var i = start; i < QS.length; i++) if (!answerText(QS[i])) { $("qd_" + QS[i]).open = true; return; }
  }
  QS.forEach(function (n) { $("qd_" + n).open = false; });
  updateSummaries();
  openFirstUnanswered();

  // 矢印キーで選び直している間は閉じない（キーボードで選ぶ人が、選んでいる途中で閉じられないように）
  var byKey = false;
  document.addEventListener("keydown", function (ev) { byKey = /^Arrow/.test(ev.key) || ev.key === " "; });
  document.addEventListener("pointerdown", function () { byKey = false; });

  // 選んだ答えに合わせて、下の補足（畳んだ欄）を開いておく
  function openRelated(a) {
    var ids = [];
    if (a.why === "company" || (a.why === "self" && a.kenpo === "company")) ids.push("keigen");
    if (a.ins === "no" || a.ins === "self") ids.push("kyushoku");
    if (a.money === "short") ids.push("menjo");
    // 健康保険の答えに合う説明（1. の押すと開く行）も開いておく
    if (a.kenpo === "company") ids.push("kenpo-company");
    if (a.kenpo === "kokuho" || a.kenpo === "family") ids.push("kenpo-kokuho-fuyo");
    if (a.kenpo === "unknown") ids.push("kenpo-unknown");
    ids.forEach(function (id) { var d = $(id); d = d && d.closest ? d.closest("details") : null; if (d) d.open = true; });
  }

  // 答えた直後に、その質問のすぐ下へ「今日やること」の名前と、結果へ移るリンクを出す（2026-12-03 第3版のデザイン試作から）。
  // 結果は質問の下の方に出て、選んだ所から見えないため。読み上げには結果の欄（aria-live）が伝えるので、ここは読み上げの通知にしない
  var feedback = document.createElement("div");
  feedback.id = "resultFeedback";
  feedback.className = "result-feedback";
  feedback.hidden = true;
  feedback.innerHTML = '<p id="resultFeedbackText"></p><a href="#todayOut">今日やることを見る ↓</a>';
  function showFeedback(ev) {
    var anchor = ev.target.closest && ev.target.closest("details.q, .field");
    if (!anchor || !anchor.closest("#tool")) return;
    anchor.insertAdjacentElement("afterend", feedback);
    feedback.hidden = false;
    var t = $("todayOut").querySelector(".today-title");
    $("resultFeedbackText").textContent = t ? "今日やること：" + t.textContent : "選ばずに確かめられる案内を出しています。";
    // 選択肢を押して質問が閉じたとき、この1行が画面の下に隠れていたら、見える所まで少しだけ動かす（矢印キーで選んでいる途中は動かさない）
    if (ev.type === "change" && ev.target.type === "radio" && !byKey && feedback.getBoundingClientRect().bottom > window.innerHeight) {
      feedback.scrollIntoView({ block: "nearest" });
    }
  }
  document.addEventListener("change", function (ev) {
    if (!(ev.target.closest && ev.target.closest("#tool"))) return;
    updateSummaries();
    var qd = ev.target.closest("details.q");
    if (qd && ev.target.type === "radio" && !byKey) {
      qd.open = false;
      qd.querySelector("summary").focus();
      openFirstUnanswered(qd.id.slice(3));
    }
    openRelated(read());
    render();
    showFeedback(ev);
  });

  // ページ内のリンク（目次など）の行き先が畳んだ欄の中にあるときは、開いてから移る
  function openTarget() {
    var id = decodeURIComponent(location.hash.slice(1));
    var t = id && document.getElementById(id);
    if (!t) return;
    var d = t.closest("details");
    while (d) { d.open = true; d = d.parentNode.closest && d.parentNode.closest("details"); }
    t.scrollIntoView();
  }
  window.addEventListener("hashchange", openTarget);
  document.addEventListener("click", function (ev) {
    var l = ev.target.closest && ev.target.closest('a[href^="#"]');
    if (l && l.getAttribute("href") === location.hash) openTarget();
  });
  if (location.hash) openTarget();

  // 印刷するときは、畳んだ欄を全部開いて出し、終わったら元に戻す
  window.addEventListener("beforeprint", function () {
    Array.prototype.forEach.call(document.querySelectorAll("main details.more"), function (d) { d.setAttribute("data-was", d.open ? "1" : ""); d.open = true; });
  });
  window.addEventListener("afterprint", function () {
    Array.prototype.forEach.call(document.querySelectorAll("main details[data-was]"), function (d) { d.open = d.getAttribute("data-was") === "1"; d.removeAttribute("data-was"); });
  });
  $("leave").addEventListener("input", function (ev) { render(); showFeedback(ev); });
  $("city").addEventListener("input", function (ev) { render(); showFeedback(ev); });
  // ページを開いたまま日付が変わったら（夜をまたいだ、翌日に画面に戻った）、残りの日数と「今日やること」を出し直す。
  // 出し直すのは今日やること・期限の欄だけで、入力欄や選んだ答えは変えない。その欄の中にフォーカスがあるときは、離れてから出し直す
  function refreshIfDayChanged() {
    if (shownDay === null || todayJst().getTime() === shownDay) return;
    var f = document.activeElement;
    if (f && ($("todayOut").contains(f) || $("datesOut").contains(f))) return;
    render();
  }
  document.addEventListener("visibilitychange", function () { if (document.visibilityState === "visible") refreshIfDayChanged(); });
  window.addEventListener("pageshow", refreshIfDayChanged);
  window.addEventListener("focus", refreshIfDayChanged);
  document.addEventListener("focusout", function () { setTimeout(refreshIfDayChanged, 0); });
  setInterval(refreshIfDayChanged, 60000);
  Array.prototype.forEach.call(document.querySelectorAll(".copy-row"), function (el) { el.hidden = false; });
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest && ev.target.closest("[data-copy]");
    if (b) copy(b.getAttribute("data-copy"), b);
  });
  $("printBtn").addEventListener("click", function () { window.print(); });
  $("resetBtn").addEventListener("click", function () {
    feedback.hidden = true;
    Array.prototype.forEach.call(document.querySelectorAll("#tool input[type=radio]"), function (r) { r.checked = false; });
    $("leave").value = "";
    $("city").value = "";
    QS.forEach(function (n) { $("qd_" + n).open = false; });
    updateSummaries();
    openFirstUnanswered();
    render();
    $("status").textContent = "選んだ内容を消しました。";
  });
  render();
})();
</script>"""


# 押すと開く行にする節（2026-12-08 無駄取り。scripts/slim.py）。(id, 見出しの始まり) と、行の2行目に出す要点
ROWS = [('hatarakenai', '病気・けが・出産'), ('tomatta-renraku', '振り込みや結果の連絡が来ない'), ('tomatta-kettei', '「支給しない」などの決定の通知が届いた'), ('tomatta-shorui', '書類がそろわない'), ('tomatta-denwa', 'まだ相談できていない'), ('tomatta-betsu', '別の窓口を案内された'), ('kazoku', '家族や友人が仕事を失ったとき')]
ROW_KEYS = {'hatarakenai': '働けない状態が30日以上続いたら、受け取れる期間を延ばす手続きをします。', 'tomatta-kettei': '不服の申し立て（審査請求）は、決定を知った日の翌日から原則3か月以内です。'}


def render() -> dict[str, str]:
    up = "../"
    canon = BASE + PATH
    src_items = "".join(
        f'<li><a href="{e(u)}" rel="noopener">{e(n)}</a>（{e(c)} 確認）</li>' for n, u, c in SRC.values())
    page = f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(TITLE)}｜くらしの助け舟</title>
<meta name="description" content="{e(DESC)}">
<link rel="canonical" href="{e(canon)}">
<meta property="og:title" content="{e(TITLE)}">
<meta property="og:description" content="{e(DESC)}">
<meta property="og:type" content="article">
<meta property="og:url" content="{e(canon)}">
<meta property="og:site_name" content="くらしの助け舟">
<meta name="theme-color" content="#fffaf2">
<link rel="stylesheet" href="{up}assets/fonts.css">
<link rel="stylesheet" href="{up}assets/tokens.css">
<link rel="stylesheet" href="{up}assets/site.css">
<link rel="stylesheet" href="{up}assets/menu.css">
</head>
<body>
<a class="skip" href="#main">本文へ</a>
<div class="page">
<div class="brandrow topbar">{LOGO}<span class="brandname"><a class="brand" href="{up}">くらしの助け舟</a><span class="tag">仕事を失ったとき</span></span><!--site-menu--></div>
<header class="hero hero-sub">
 <nav class="crumbs" aria-label="現在の場所"><a href="{up}">トップ</a><span aria-hidden="true">/</span><span aria-current="page">仕事を失ったとき</span></nav>
 <h1>仕事を失った・辞めたとき<br><em>まずやる手続き</em>と期限</h1>
 <p class="lead">健康保険と年金の手続きには、退職日の翌日から14日・20日という期限があります。質問に答えると、あなたの場合の手順と期限の日付が出ます。</p>
</header>
<nav class="jumps-wrap" aria-label="このページの近道"><a class="urgent-jump" href="#kinkyu">寝場所・食べ物・命・暴力の相談先 ↓</a><div class="btn-row jumps"><a class="btn primary" href="#tool-h">自分の手順を出す ↓</a><a class="btn" href="#toc-h">手続きの一覧 ↓</a></div></nav>
{SAFETY}
<main id="main" class="prose">
{BODY.replace("{up}", up)}
<div class="guide-end"><p>必要なところから、一つずつ。</p><a class="btn" href="#tool-h">自分の手順を見直す</a></div>
<!--survey:shitsugyo-->
</main>
<footer class="foot">
 <p>このページは「くらしの助け舟」の案内です（{UPDATED}作成、{REVISED}更新）。制度の内容は、下の出典で確かめたものです。制度は変わることがあり、地域によって違います。申し込む前に、必ず窓口で確かめてください。</p>
 <p>このページは無償で提供しています。利用する人からお金を受け取ることはなく、書類を代わりに作ることもしません。ハローワークや役所の手続きに、当サイトの手数料はかかりません。手数料や成功報酬を求める業者には注意してください。困ったときは、消費者ホットライン <a href="tel:188">188</a> に相談できます。</p>
 <p><a href="{up}unei.html">運営者と連絡先</a> ・ <a href="{up}yachin/">家賃が払えないとき</a> ・ <a href="{up}sasaeru/">支える人へ</a> ・ <a href="{up}">トップ（くらしの助け舟）</a> ・ <a href="{up}news.html">支援の新着の一覧</a></p>
 <details><summary>出典と確認日</summary><ul class="srcs">{src_items}</ul></details>
</footer>
</div>
{SCRIPT}
</body>
</html>
"""
    return {"index.html": with_exit(fold_urgent(fold_foot(fold_rows(page, ROWS, ROW_KEYS))))}


def main() -> None:
    for rel, text in render().items():
        f = OUT / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
