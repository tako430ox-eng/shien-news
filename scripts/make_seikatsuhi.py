"""生活費が足りない人向けの行動支援ページを作る（2026-12-04、コタローさんが「改訂案A」を選んだもの）。

出力：pages/seikatsuhi/index.html
（pages/ は build.py がそのまま公開先へ写す。サイトマップにも自動で載る）

文章はこのファイルの中にある。直すときはここを直して
  python scripts/make_seikatsuhi.py
を実行し、できた pages/seikatsuhi/ もいっしょに保存する。テスト TestSeikatsuhi が一致を確かめる。

決まり（docs/seikatsuhi.md に、案内と根拠の対応表がある）
- 制度について書くことは、公式資料で確かめたものだけ。確かめた資料は SRC に、確かめた日と一緒に書き、ページの下に出典として出す。
- 事業者や自治体で扱いが違うこと（電気・ガス・水道の停止、住民税の分割など）は、決まりを書かず「通知に書かれた先に聞く」形にする。
  「止まらない」「必ず分けて払える」「借りられる」とは書かない。
- 貸付は借金であることを、貸付を書く所に必ず書く。借金の整理の仕方（自己破産など）は選ばせず、相談先へつなぐ。
- 当サイトの判断は「当サイトの判断です」と書く。
- 伝える文には、その困りごとを選んだ人の事情だけを入れる（ほかの事情を足さない）。
- ページを開いただけで外のサーバーに接続するものを入れない。選んだ内容はどこにも送らず、保存もしない。
"""
from __future__ import annotations

import html
from pathlib import Path

from quick_exit import add_note, with_exit
from slim import fold_foot, fold_rows  # noqa: E402
from urgent_fold import fold_urgent
from make_shitsugyo import LOGO, more, say

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "pages" / "seikatsuhi"
BASE = "https://tako430ox-eng.github.io/shien-news/"
PATH = "seikatsuhi/"
UPDATED = "2026年12月4日"
REVISED = "2026年12月23日"  # 2026-12-23 年末年始の支援活動の全国一覧（ホームレス支援全国ネットワーク）を、寝場所の案内と食べ物の段に足した（docs/seikatsuhi.md）。2026-12-08 外部パッチの照合（docs/review-20261208-patches.md）。2026-12-06 立て直しの流れの抜け（docs/flow-gaps-20261206.md）

# ---------------------------------------------------------------- 出典
# (名前, URL, 確かめた日)。名前の中の更新日は、そのページに書いてあったもの。
SRC = {
    "hogoApply": ("厚生労働省：生活保護を申請したい方へ（相談先は福祉事務所。必要な書類がそろっていなくても申請できる、住むところがない人も申請できる、親族に相談してからでないと申請できないということはない）",
                  "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/seikatsuhogo/seikatsuhogopage.html", "2026-12-04"),
    "nenkinKirikae": ("日本年金機構：国民年金に加入するための手続き（2025年9月11日更新。退職日の翌日から14日以内、住所地の市区町村）",
                      "https://www.nenkin.go.jp/service/kokunen/kanyu/20140710-04.html", "2026-12-05"),
    "nini": ("全国健康保険協会（協会けんぽ）：任意継続（退職日の翌日から20日以内、20日目が土日・祝日なら翌営業日）",
             "https://www.kyoukaikenpo.or.jp/benefit/voluntary_continuation/", "2026-12-05"),
    "hogoSeido": ("厚生労働省：生活保護制度（ほかの制度で受け取れるお金をまず使い、それでも最低限の生活費に足りない分が支給される）",
                  "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/seikatsuhogo/seikatuhogo/index.html", "2026-11-30"),
    "fukushiList": ("厚生労働省：福祉事務所（全国の一覧）",
                    "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/seikatsuhogo/fukusijimusyo/index.html", "2026-11-25"),
    "konkyu": ("厚生労働省：生活困窮者自立支援制度（自立相談支援、住居確保給付金、家計改善支援、就労準備支援などの支援）",
               "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/0000059425.html", "2026-12-04"),
    "ichiran": ("自立相談支援機関 相談窓口一覧（生活困窮者支援情報共有サイト。厚生労働省の制度ページから案内されている令和7年度の窓口情報）",
                "https://minna-tunagaru.jp/ichiran/", "2026-12-04"),
    "madoguchi": ("厚生労働省：各種相談窓口・融資・給付制度等のご案内（家計改善支援で貸付のあっせんなど、生活福祉資金制度相談コールセンター 0120-46-1999、多重債務の相談窓口）",
                  "https://www.mhlw.go.jp/stf/newpage_08152.html", "2026-12-04"),
    "shikinJoken": ("厚生労働省：生活福祉資金貸付条件等一覧（緊急小口資金は10万円以内・無利子・保証人不要。総合支援資金の生活支援費は二人以上月20万円以内・単身月15万円以内、原則3か月、保証人なしは年1.5%。決定には返せる見込みも考える）",
                    "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/seikatsuhogo/seikatsu-fukushi-shikin1/kashitsukejoken.html", "2026-12-04"),
    "kokuhoRyo": ("厚生労働省：国民健康保険の保険料・保険税について（災害その他特別の事情で納めるのが難しいとき、減免や納付猶予を受けられる場合がある。市町村の国民健康保険の窓口へ）",
                  "https://www.mhlw.go.jp/stf/newpage_21517.html", "2026-12-04"),
    "nenkinMenjo": ("日本年金機構：国民年金保険料の免除制度・納付猶予制度（2026年12月18日更新。収入の減少や失業などで納めるのが難しいとき。申請先、申請できる期間、未納との違い。免除は本人・世帯主・配偶者の所得で審査、納付猶予は50歳未満で本人・配偶者の所得で審査）",
                    "https://www.nenkin.go.jp/service/kokunen/menjo/20150428.html", "2026-12-21"),
    "kokuzei": ("国税庁：No.9206 国税を期限内に納付できないとき（令和8年4月1日現在法令等。換価の猶予は納期限から6か月以内に申請、原則1年、分割して納付。税務署の徴収担当へ）",
                "https://www.nta.go.jp/taxes/shiraberu/taxanswer/osirase/9206.htm", "2026-12-14"),
    "caa188": ("消費者庁：消費者ホットライン（188。身近な消費生活センターや消費生活相談窓口を案内する。相談は無料、通話料はかかる。土日祝日も施設点検日・年末年始を除いて原則毎日。一部のIP電話・プリペイド式携帯電話・電話リレーサービスからは地域の相談窓口に直接かける）",
               "https://www.caa.go.jp/policies/policy/local_cooperation/local_consumer_administration/hotline/", "2026-12-04"),
    "houterasu": ("法テラス（日本司法支援センター）：法テラス・サポートダイヤル 0570-078374（受付は平日9時〜21時、土曜9時〜17時、祝日・年末年始を除く。IP電話などからは 03-6745-5600。借金などの法的トラブルの道案内）",
                  "https://www.houterasu.or.jp/site/soudanmadoguchi-houseido/support-dial.html", "2026-12-04"),
    "fsaTaju": ("金融庁：多重債務者対策・貸金業法等について（財務局・都道府県・市区町村の多重債務相談窓口、貸付自粛制度）",
                "https://www.fsa.go.jp/policy/kashikin/", "2026-12-04"),
    "fsaAdvice": ("金融庁：貸金等に関する相談事例等及びアドバイス等（登録のない業者・ファクタリングを装ったヤミ金融・借りる前の振り込み要求・SNSの個人間融資・後払い現金化への注意、夜9時以降の督促の電話）",
                  "https://www.fsa.go.jp/receipt/soudansitu/advice04.html", "2026-12-04"),
    "jfsaJishuku": ("日本貸金業協会：貸付自粛制度（申告した情報は信用情報機関に登録され、加盟会員が照会したときに提供される。照会の状況によっては貸付自粛が必ず確約されるものではない。登録前に契約していた極度方式基本契約では貸付けされることがある。登録は5年以内、登録から3か月は撤回できない）",
                    "https://www.j-fsa.or.jp/personal/trouble/way/", "2026-12-21"),
    "zenginJishuku": ("全国銀行協会 全国銀行個人信用情報センター：貸付自粛制度のご案内（登録された情報は、会員の与信判断を拘束するものではない。申告は郵送のみ。日本貸金業協会かセンターのどちらか一方に申告する）",
                      "https://www.zenginkyo.or.jp/pcic/selfcontrol/", "2026-12-04"),
    "fsaYami": ("金融庁：ヤミ金融対策法のポイント（貸金業者の取立て行為の規制：正当な理由なく、不適当な時間帯（午後9時から午前8時）に取立てを行うこと、勤務先など居宅以外の場所に電話や訪問を行うことなどの禁止）",
                "https://www.fsa.go.jp/ordinary/chuui/yami_leaf/02.html", "2026-12-04"),
    "kokusenSearch": ("国民生活センター：最寄りの消費生活センターを検索する（消費者庁の消費者ホットラインの案内からのリンク）",
                      "https://www.consumer.go.jp/pio?id=pio_consult_guidance_top", "2026-12-04"),
    "ncasaMap": ("依存症対策全国センター：相談窓口・医療機関の検索（都道府県や相談内容から、依存症の相談窓口や医療機関を探せる）",
                 "https://www.ncasa-japan.jp/api/map/index", "2026-12-04"),
    "fsaToroku": ("金融庁：登録貸金業者情報検索入力ページ",
                  "https://clearing.fsa.go.jp/kashikin/index.php", "2026-12-04"),
    "tepcoImpersonation": ("東京電力ホールディングス：「東京電力」を装ったメール・電話・訪問等への注意（1社の例。会員サイトはメールやSMSのリンクではなく公式サイトやブックマークから開く）",
                           "https://www.tepco.co.jp/attention/", "2026-12-21"),
    "tokyoGasUnpaid": ("東京ガス：供給停止の予告のSMSについて（1社の例。2026年2月から料金未払いのメール・SMSを配信している。同社を装い支払いを求めるメール・SMSが急増、身に覚えのないものはURLを開かない）",
                       "https://support.tokyo-gas.co.jp/faq/show/11976?site_domain=open", "2026-12-08"),
    "tokyoGasRestart": ("東京ガス：料金未払いで停止したガスの供給再開（1社の例。支払いのほか申込みが必要な場合があり、再開日は支払方法や申込みの有無で異なる）",
                        "https://support.tokyo-gas.co.jp/faq/show/1898?site_domain=open", "2026-12-08"),
    "tepcoRestart": ("東京電力エナジーパートナー：送電再開（1社の例。期日を過ぎたすべての料金の支払いのあとに申込み。料金プランによっては再契約）",
                     "https://www.tepco.co.jp/ep/support/saikai/index-j.html", "2026-12-14"),
    "foodbank": ("農林水産省：円滑な食品アクセスの確保（フードバンクオープンリストは掲載を希望した団体の一覧で、Excelのファイル。令和8年11月時点349団体。問い合わせは各団体へ）",
                 "https://www.maff.go.jp/j/syouan/access/index.html", "2026-12-08"),
    "kyokudome": ("日本郵便：郵便局留や不在で受け取れなかった郵便物を窓口で受け取るときに必要なもの（本人確認書類：受取人本人の氏名・住所が確認できる証明書。運転免許証、マイナンバーカード、パスポート等。通知カードは使えない）",
                  "https://www.post.japanpost.jp/question/690.html", "2026-12-06"),
    "sumakoma": ("すまこま。（主催：厚生労働省）：初めての方へ（生活費などの困りごとの相談、窓口へのつなぎ・つなぎ直し、メール相談は24時間送れる）",
                 "https://sumakoma.mhlw.go.jp/first-time_users/", "2026-12-14"),
    "nenmatsuKuni": ("厚生労働省 事務連絡（2020年11月24日）：年末年始における生活困窮者支援等に関する協力依頼等について（自治体に、窓口の臨時的な開所、連絡体制の確保、ホームページ等での周知を依頼）",
                     "https://www.mhlw.go.jp/content/000697946.pdf", "2026-12-07"),
    "nenmatsuRei": ("名古屋市：住まいのない方の年末臨時相談窓口（2026年11月30日更新。年末に臨時の相談窓口を開く自治体の例。開くかどうかと日時は自治体ごとに違います）",
                    "https://www.city.nagoya.jp/kenkofukushi/fukushi/1016735/1055199.html", "2026-12-07"),
    "kodokuDial": ("内閣府 孤独・孤立対策推進室：孤独・孤立相談ダイヤル（#9999、通話料無料。つながらない場合は 0120-494949。電話とメールは令和8年12月25日午前10時〜令和9年1月4日午前10時、チャットは期間中の毎日午前10時〜午後10時。期間が終わったらこの出典と文を外す）",
                   "https://www.notalone-cao.go.jp/toitsu/index.html", "2026-12-21"),
    "nenmatsuIchiran": ("NPO法人ホームレス支援全国ネットワーク：年末年始の生活困窮者支援活動全国一覧（2026年‐2027年）（PDF、5ページ。2026年12月17日時点のまとめ、12月23日公開。炊き出し・食料の配布・相談・泊まる場所の支援を地域別に、日時・場所・主催団体の連絡先つきで載せる。対象が限られる活動、事前の申し込みが要る活動がある。更新されるとファイルの場所が変わることがあり、そのときは同団体のトップページ https://homeless-net.org/ のお知らせから開く。2027年1月の半ばを過ぎたらこの出典と文を外す）",
                        "https://homeless-net.org/docs/2026-2027_shien_20261223.pdf", "2026-12-23"),
    "localHoliday": ("地方自治法第4条の2（自治体の休日は条例で定める）",
                     "https://laws.e-gov.go.jp/law/322AC0000000067", "2026-11-30"),
    "yorisoi": ("社会的包摂サポートセンター：よりそいホットライン（音声案内で「暮らしの困りごと、悩みを聞いてほしい方」などを選ぶと相談員につながる）",
                "https://www.since2011.net/yorisoi/", "2026-12-14"),
    "mhlwTel": ("厚生労働省「まもろうよ こころ」電話相談（よりそいホットライン 0120-279-338、24時間対応）",
                "https://www.mhlw.go.jp/mamorouyokokoro/soudan/tel", "2026-12-02"),
    "dvPlus": ("内閣府：DV相談＋（電話 0120-279-889 は24時間受付、チャットは12時〜22時）",
               "https://soudanplus.jp/", "2026-12-02"),
}

TITLE = "生活費が足りないとき、今日することと相談先"
DESC = ("生活費が足りない・払えないときに、今日することと相談先、窓口でそのまま言える文を示します。今日・明日の食べ物やお金がないとき、"
        "電気・ガス・水道が止まりそうなとき、毎月の生活費が足りず税金や保険料などの支払いが重なっているとき、借金の返済が苦しいとき。"
        "福祉事務所・自立相談支援機関・消費者ホットライン188などの相談先、緊急小口資金などの貸付は返す必要があること、国民年金保険料の免除。厚生労働省などの資料で確かめました。")


def e(s: str) -> str:
    return html.escape(s, quote=True)


def a(url: str, text: str) -> str:
    return f'<a href="{e(url)}" rel="noopener">{text}</a>'


def facts(rows: list[tuple[str, str]]) -> str:
    return '<dl class="facts">' + "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in rows) + "</dl>"


def today(title: str, rows: list[tuple[str, str]], act: str = "", aux: str = "") -> str:
    """今日やること（C8）：見出し → 行動の名前（h4）→ 要点（dl.facts）→ 主な操作 → 補助のリンク。"""
    return ('<div class="today"><h3>今日やること</h3>'
            f'<h4 class="today-title">{title}</h4>{facts(rows)}'
            + (f'<p class="act">{act}</p>' if act else "")
            + (f'<p class="act-aux">{aux}</p>' if aux else "")
            + "</div>")


def nexts(items: list[tuple[str, str]], heading: str = "続けて確かめること") -> str:
    """続けて確かめること（C10）：項目名は h4、枠で囲まず線で区切る。"""
    body = "".join(f"<li><h4>{h}</h4>{b}</li>" for h, b in items)
    return f'<h3>{heading}</h3><ul class="next-list">{body}</ul>'


FUKUSHI = SRC["fukushiList"][1]
ICHIRAN = SRC["ichiran"][1]
SUMAKOMA = SRC["sumakoma"][1]
NENMATSU = SRC["nenmatsuIchiran"][1]

# ---------------------------------------------------------------- 緊急の案内（本文より前）
SAFETY = f"""<div class="notice" id="kinkyu">
<p class="notice-h" id="nerubasho">今夜寝る場所がないとき</p>
<p>（暴力から逃げているときは、先にこの下の DV相談＋ へ。）お住まいの地域の<b>福祉事務所</b>（生活保護の相談窓口）に電話して、<b>「今夜泊まる場所がありません。今日対応できる担当の方につないでください」</b>と伝えてください。行けるなら、直接窓口へ行ってもかまいません。役所が閉まっている時間は、役所の代表番号に同じことを伝えます（夜間・休日に対応しているかは、自治体によって違います）。年末年始は、臨時の相談窓口を開く自治体があります。開いているか、日時と場所は、お住まいの市区町村の公式ページか代表番号で確かめてください。2026年12月25日午前10時から2027年1月4日午前10時までは、国の「孤独・孤立相談ダイヤル」（#9999、通話料無料。つながらないときは 0120-494949）にも、電話で相談できます。メールとチャットの相談もあります（内閣府「あなたはひとりじゃない」の案内）。住むところがない人も生活保護を申請でき、今いる場所の近くの福祉事務所に相談できます（厚生労働省）。{a(FUKUSHI, "福祉事務所の一覧（厚生労働省）")}</p>
<p><b>役所につながらない</b>・今日は対応できないと言われたとき：よりそいホットライン <a href="tel:0120279338">0120-279-338</a>（24時間、無料。福島県からは <a href="tel:0120279226">0120-279-226</a>）に電話し、音声案内が流れたら<b>1</b>（暮らしの困りごと・悩みを聞いてほしい方）を押して、「今夜泊まる場所がありません。今夜どうすればよいか相談したいです」と伝えてください。命の危険がなくても相談できます（よりそいホットライン）。泊まる場所や食べ物をその場で用意してもらえるとは限りません。次に役所が開く日（土日や祝日をはさむときは休み明け）に、もう一度福祉事務所に電話してください。</p>
<p><b>年末年始（2026〜2027年）</b>：支援団体が行う、泊まる場所の支援・相談・炊き出しをまとめた一覧があります（NPO法人ホームレス支援全国ネットワークのまとめ、2026年12月17日時点）。{a(NENMATSU, "年末年始の生活困窮者支援活動全国一覧（PDF）")} 載っているのは一部の地域と団体です。対象が限られる活動や、先に電話や申し込みが要る活動があります。行く前に、一覧にある主催団体の連絡先で、日時・対象・予約が要るかを確かめてください。</p>
<p class="notice-h">命の危険があるとき</p>
<ul>
<li>暴力などの危険が迫り、警察にすぐ来てほしいとき：<a href="tel:110">110番</a></li>
<li>けがや急病で、救急車が必要なとき：<a href="tel:119">119番</a></li>
<li>死にたいほどつらいとき・話を聞いてほしいとき：よりそいホットライン <a href="tel:0120279338">0120-279-338</a>（24時間。福島県からは <a href="tel:0120279226">0120-279-226</a>、050で始まるIP電話からは <a href="tel:05036550279">050-3655-0279</a>）。ほかの<a href="https://www.mhlw.go.jp/mamorouyokokoro/soudan/tel" rel="noopener">電話の相談窓口</a>、声を出せないときは<a href="https://www.mhlw.go.jp/mamorouyokokoro/soudan/sns/" rel="noopener">SNS・チャットの相談窓口</a>もあります（どちらも、まもろうよ こころ・厚生労働省）。</li>
<li>暴力から逃げたいとき：DV相談＋ <a href="tel:0120279889">0120-279-889</a>（電話は24時間受付。<a href="https://soudanplus.jp/" rel="noopener">チャット</a>は12時〜22時）。近くの相談窓口につながる DV相談ナビは <a href="tel:%238008">#8008</a>（受付時間は窓口ごとに違います）。どちらも内閣府です。暴力から逃げていて今夜泊まる場所がないときは、DV相談＋に「今夜泊まる場所がありません」と伝えると、子どもと一緒に一時保護を受けられることがあります（内閣府）。住所を知られないための手続きなど、そのあとのことは<a href="../hanarete/">暴力から離れたあと</a>にあります。</li>
</ul>
<p>今日・明日の食べ物やお金がないときは、下の「{'<a href="#shokuhi">今日・明日の食べ物やお金がない</a>'}」へ進んでください。</p>
</div>"""
SAFETY = add_note(SAFETY)

# ---------------------------------------------------------------- 困りごとを選ぶ（リンクなので、スクリプトが動かなくても使える）
CHOICES = [
    ("shokuhi", "今日・明日の食べ物やお金がない", "福祉事務所に、今日困っていると伝える"),
    ("kounetsu", "電気・ガス・水道が止まりそう・止まった", "通知を見て、契約先に連絡する"),
    ("tarinai", "毎月の生活費が足りない・支払いが重なっている", "働いていても、年金暮らしでも。税金や保険料の支払いもここ"),
    ("shakkin", "借金の返済が苦しい・取り立てがある", "無料の相談窓口に電話する"),
    ("wakaranai", "分からない・いくつも当てはまる", "何から相談すればよいか、一緒に考えてもらう"),
]

TOOL = (
    '<section id="tool" class="stack" aria-labelledby="tool-h">\n'
    '<h2 id="tool-h">いちばん困っていることを選ぶ</h2>\n'
    '<p class="small">選んだ内容はどこにも送らず、保存もしません。</p>\n'
    '<ul class="links choices">'
    + "".join(f'<li class="tool"><a href="#{k}" data-pick="{k}">{t}</a><span class="small">{d}</span></li>' for k, t, d in CHOICES)
    + '</ul>\n'
    '<p><a href="#denwa">電話や外出が難しいときの相談の始め方 ↓</a></p>\n'
    '<p class="small">家賃が払えないときは<a href="{up}yachin/">家賃が払えないとき</a>、仕事を失った・辞めたときは<a href="{up}shitsugyo/">仕事を失った・辞めたとき</a>のページに、期限のある手続きをまとめています。病気やけがで働けない・医療費が払えないときは<a href="{up}byouki/">病気やけがで働けないとき</a>へ。</p>\n'
    '<p class="small">子どもを育てているときは<a href="{up}kosodate/">子育て中・ひとり親のとき</a>、年金で暮らしているときは<a href="{up}korei/">年金だけでは暮らせないとき</a>、外国語で相談したいときは<a href="{up}gaikoku/">外国籍・日本語が苦手なとき</a>にも、使える手当や相談先をまとめています。</p>\n'
    '<p class="btn-row" id="showAllRow" hidden><button type="button" class="btn" id="showAll">ほかの困りごとも見る</button></p>\n'
    '<p class="status small" id="status" role="status"></p>\n'
    '</section>'
)

# ---------------------------------------------------------------- 1. 今日・明日の食べ物やお金がない
SHOKUHI = f"""<section class="situation stack" id="shokuhi" aria-labelledby="shokuhi-h" tabindex="-1">
<h2 id="shokuhi-h">今日・明日の食べ物やお金がない</h2>
{today("福祉事務所に電話して、今日困っていると伝える", [
    ("相談先", "お住まいの市区町村の<b>福祉事務所</b>（生活保護の窓口）。住むところがないときは、今いる場所の近くの福祉事務所です（厚生労働省）。"),
    ("伝えること", "下の文をそのまま読むか、画面を見せてください。行けるなら、直接窓口へ行ってもかまいません。予約がなくても相談できます。"),
    ("書類", "必要な書類がそろっていなくても、生活保護は申請できます（厚生労働省）。"),
], act=f'<a class="btn primary" href="{e(FUKUSHI)}" rel="noopener">福祉事務所を探す（厚生労働省の一覧）</a>',
   aux="電話番号は、市区町村の公式ページで確かめます。見つからないときは、役所の代表番号に電話して「福祉事務所につないでください」と伝えます。")}
{say("shokuhi", "福祉事務所でそのまま言う文",
     "今日・明日の食べ物やお金がなく、困っています。今日相談できる担当の方につないでください。")}
<p>生活保護を申請したいときは、「<b>生活保護を申請したいです</b>」とはっきり伝えてください。生活保護の申請は国民の権利です（厚生労働省）。同居していない親族に相談してからでないと申請できない、ということはありません（厚生労働省）。申請のしかたと、申請のあとのことは<a href="{{up}}seikatsuhogo/">生活保護を申請したいとき</a>にまとめています。</p>
{nexts([
    ("役所が閉まっている時間", "<p>役所の代表番号に電話して「今日・明日の食べ物やお金がなく、困っています。今日対応できる担当の方につないでください」と伝えます。夜間・休日に対応しているかは、自治体によって違います。役所の休みの日は、条例で自治体ごとに決まっています（地方自治法第4条の2）。年末年始のような長い休みの前は、休みに入る前に相談しておくと安心です（当サイトの判断です）。年末年始は、臨時の相談窓口を開く自治体があります。開いているか、日時と場所は、お住まいの市区町村の公式ページか代表番号で確かめてください。2026年12月25日午前10時から2027年1月4日午前10時までは、国の「孤独・孤立相談ダイヤル」（#9999、通話料無料。つながらないときは 0120-494949）にも、電話で相談できます。メールとチャットの相談もあります（内閣府「あなたはひとりじゃない」の案内）。</p>"
     "<p><b>役所につながらない</b>・今日は対応できないと言われたとき：よりそいホットライン <a href=\"tel:0120279338\">0120-279-338</a>（24時間、無料。福島県からは <a href=\"tel:0120279226\">0120-279-226</a>）に電話し、音声案内が流れたら<b>1</b>（暮らしの困りごと・悩みを聞いてほしい方）を押して、「今日・明日の食べ物やお金がありません。今夜どうすればよいか相談したいです」と伝えてください。命の危険がなくても相談できます（よりそいホットライン）。泊まる場所や食べ物をその場で用意してもらえるとは限りません。次に役所が開く日（土日や祝日をはさむときは休み明け）に、もう一度福祉事務所に電話してください。</p>"),
    ("食べ物の支援（フードバンクなど）", "<p>福祉事務所や自立相談支援機関、社会福祉協議会で「食べ物の支援につないでもらえますか」と聞いてください。行けば今日もらえるとは限りません。</p>"
     "<p>自分で探すときは、「市区町村名 食料支援」や「市区町村名 フードパントリー」で検索し、自治体の公式サイトを見ます。"
     + a(SRC["foodbank"][1], "農林水産省のページにあるフードバンクの一覧（Excelのファイル）")
     + "も、団体を探す手がかりになります。載せることを希望した団体の一覧で、すべての団体が載っているわけではありません（農林水産省）。個人で申し込めるか、窓口からの紹介や予約が必要か、いつ受け取れるかを、行く前に団体の案内で確かめてください。</p>"),
    ("年末年始の炊き出し・食料の配布（2026〜2027年）", "<p>支援団体が年末年始に行う炊き出し、食料の配布、相談会、泊まる場所の支援を、地域ごとにまとめた一覧があります（NPO法人ホームレス支援全国ネットワークのまとめ、2026年12月17日時点）。"
     + a(NENMATSU, "年末年始の生活困窮者支援活動全国一覧（PDF）")
     + "</p><p>載っているのは一部の地域と団体です。お住まいの地域が載っていなくても、支援がないとは限りません（当サイトの判断です）。路上で生活している人向け、その地域に住んでいる人向けのように対象が限られる活動や、事前の申し込み・紹介状が要る活動があります（同じ一覧）。日時や場所が変わることもあるので、行く前に、一覧にある主催団体の連絡先で、<b>日時・対象・予約が要るか</b>を確かめてください。</p>"),
    ("給料や給付が入るまでのお金：緊急小口資金（貸付）", "<p>社会福祉協議会の貸付です。<b>借金なので、返す必要があります。</b>10万円以内で、利子と保証人は要りません。審査があり、返せる見込みも考えて決まるので、借りられないこともあります（厚生労働省）。生活保護のように返さなくてよい制度が使えないかも、あわせて相談してください。</p>"
     "<p>問い合わせ：お住まいの地域の社会福祉協議会。制度の相談は、生活福祉資金制度相談コールセンター <a href=\"tel:0120461999\">0120-46-1999</a>（平日9時〜17時）でも受けています（厚生労働省）。</p>"),
    ("手持ちのお金がほとんどないとき：生活保護", "<p>ほかの制度で受け取れるお金があるときはまずそれを使い、それでも国が決める最低限の生活費に足りない分が支給される仕組みです（厚生労働省）。受けられるかどうかを決めるのは福祉事務所です。迷っていても、相談だけでかまいません。</p>"),
])}
</section>"""

# ---------------------------------------------------------------- 2. 電気・ガス・水道
KOUNETSU = f"""<section class="situation stack" id="kounetsu" aria-labelledby="kounetsu-h" tabindex="-1">
<h2 id="kounetsu-h">電気・ガス・水道が止まりそう・止まった</h2>
{today("届いた通知を見て、契約先に連絡する", [
    ("見るところ", "紙の請求書や「供給停止」などの通知に書かれた<b>契約先</b>（電力会社・ガス会社・水道局など）と、<b>払う期限と止まる予定の日</b>。"),
    ("SMS・メール・電話で言われたとき", "電力会社やガス会社を装って支払いを求める、にせのSMSやメールが出ています。本物の知らせをSMSやメールで送る会社もあるので、無視はしないでください。<b>届いたSMS・メールのリンクや、そこに書かれた電話番号は使わず</b>、契約先の公式サイトを自分で開くか、いつものアプリや紙の請求書で、未払いがあるかと連絡先を確かめます（東京電力と東京ガスの注意の呼びかけをもとにした、当サイトの案内です）。"),
    ("聞くこと", "支払いの相談ができるか、<b>払う期限と止まる予定の日</b>はいつか。すでに止まったときは、支払いとは別に再開の申込みや再契約が必要か、いつ再開できるかを聞きます。"),
    ("注意", "連絡すれば止まらない、必ず分けて払える、とは限りません。扱いは契約先や契約の内容によって違います。"),
], aux="止まる予定の日が近いときは、今日のうちに連絡してください（当サイトの判断です）。")}
{say("kounetsu", "まだ止まっていないとき：契約先に電話で言う文",
     "〇〇（契約者の名前）です。お客さま番号は〇〇です。料金の支払いが遅れていて、〇月〇日までに払うのが難しいです。支払いについて相談できますか。止まる予定の日と、止まった場合に再開する手続きも教えてください。")}
{say("kounetsu_tomatta", "もう止まったとき：契約先に電話で言う文",
     "〇〇（契約者の名前）です。お客さま番号は〇〇です。電気（ガス・水道）が止まっています。料金の支払いが難しいです。支払いの相談と、再開に必要な手続き、いつ再開できるかを教えてください。")}
<p class="small">当てはまる方の文を使ってください。〇〇は、契約者の名前と、紙の通知や請求書などで確かめたお客さま番号に書き換えます。止まったものが電気だけなら「電気が止まっています」のように、当てはまるものだけを言います。</p>
{nexts([
    ("生活費そのものが足りないとき", "<p>料金だけでなく毎月の生活費が足りないときは、<a href=\"#tarinai\">毎月の生活費が足りない・支払いが重なっている</a>を見て、自立相談支援機関にも相談してください。</p>"),
    ("止まって暮らせない・今日の食べ物もないとき", "<p>寒さや暑さ、食事が作れないなどで今日の暮らしが難しいときは、福祉事務所に「電気（ガス・水道）が止まり、今日の暮らしに困っています。今日相談できる担当の方につないでください」と伝えてください。福祉事務所は<a href=\"" + e(FUKUSHI) + "\" rel=\"noopener\">厚生労働省の一覧</a>で探せます。今日の食べ物やお金もないときは、<a href=\"#shokuhi\">今日・明日の食べ物やお金がない</a>も見てください。</p>"),
])}
</section>"""

# ---------------------------------------------------------------- 3. 毎月の生活費が足りない・支払いが重なっている
TARINAI = f"""<section class="situation stack" id="tarinai" aria-labelledby="tarinai-h" tabindex="-1">
<h2 id="tarinai-h">毎月の生活費が足りない・支払いが重なっている</h2>
{today("自立相談支援機関に相談する", [
    ("相談先", "住んでいる地域の<b>自立相談支援機関</b>（生活の困りごとの相談窓口。「くらしの相談窓口」などの名前です）。働いていても、年金で暮らしていても相談できます。"),
], act=f'<a class="btn primary" href="{e(ICHIRAN)}" rel="noopener">自立相談支援機関を探す（都道府県別の一覧）</a>',
   aux="一覧で見つからないときは、「（市区町村名） 自立相談支援」で検索するか、役所の代表番号に「生活費の相談をしたいです」と伝えます。")}
{say("tarinai", "自立相談支援機関でそのまま言う文",
     "毎月の生活費が足りず、支払いにも困っています。使える制度と、家計の相談をしたいです。")}
<p><b>話す前に</b>：分かる範囲で、毎月の収入と、遅れている支払い（何を・いくら・いつまで）をメモしておくと話しやすくなります。全部そろっていなくてもかまいません（当サイトの判断です）。</p>
<p><b>相談できること</b>：働いているのに足りない、年金で暮らしているが足りない、病気や介護で収入が減った、給料や給付が入るのを待っている。どの場合も相談できます。困りごとを聞き、一緒に支援の計画を作ります。家計の立て直しの相談（家計改善支援）、必要に応じた貸付のあっせん、家賃の補助（住居確保給付金。条件があります）などにつなぎます（厚生労働省）。</p>
{nexts([
    ("国民健康保険料が払えない", "<p>払う期限の前に、市区町村の国民健康保険の窓口に相談してください。災害やその他の特別な事情で納めるのが難しいときは、減免や納付猶予を受けられる場合があります（厚生労働省）。</p>"),
    ("国民年金保険料が払えない", "<p>収入が減った・失業したなどで納めるのが難しいときは、<b>免除や納付猶予を申請できます</b>。申請先は、市区町村役場の国民年金の窓口か年金事務所で、郵送でも出せます（日本年金機構）。</p>"
     "<p>免除では、本人のほか世帯主と配偶者の所得も審査されるので、本人の所得が少なくても認められないことがあります。納付猶予は50歳未満の人が対象で、本人と配偶者の所得で審査します（日本年金機構）。</p>"
     "<p>申請しないまま払わずにいると「未納」になり、年金を受け取る資格の期間に数えられません。病気やけがのあとからさかのぼって申請しても、障害基礎年金の条件には数えられません。申請できるのは、納付期限から2年以内の期間です（日本年金機構）。</p>"),
    ("住民税など、役所の税金が払えない", "<p>納付書や督促状に書かれた担当の窓口に、<b>期限の前に</b>「分けて払えないか」「猶予の制度はないか」と相談してください。扱いは自治体によって違います。</p>"),
    ("国の税金（所得税など）が払えない", "<p>税務署の徴収担当に相談してください。一度に払うと生活を続けるのが難しくなるおそれがあるときなどに、換価の猶予が認められることがあります。申請は<b>納期限から6か月以内</b>で、認められると原則1年以内の期間に分けて払い、その間の延滞税が免除または軽減されます。担保などの条件があります（国税庁）。</p>"),
    ("家賃が払えない・仕事を失った", "<p>家賃は<a href=\"{up}yachin/\">家賃が払えないとき</a>、退職後の手続きは<a href=\"{up}shitsugyo/\">仕事を失った・辞めたとき</a>に、期限と窓口で言う文をまとめています。会社の健康保険や厚生年金に入っていた人の退職後の手続きには、退職日の翌日から14日・20日の期限があるので、生活費の相談と並行して進めてください。</p>"),
    ("貸付（総合支援資金・緊急小口資金）を考えるとき", "<p>社会福祉協議会の貸付は、<b>借金なので返す必要があります</b>。総合支援資金の生活費は、二人以上の世帯で月20万円以内・一人暮らしで月15万円以内、原則3か月です。保証人がいれば無利子、いなければ年1.5%の利子がかかります。審査があり、返せる見込みも考えて決まります（厚生労働省）。</p>"
     "<p>借りる前に、返さなくてよい制度（生活保護や給付金）が使えないか、自立相談支援機関で比べてから決めてください（当サイトの判断です）。</p>"),
    ("収入が最低限の生活費に足りないとき：生活保護", "<p>ほかの制度で受け取れるお金をまず使い、それでも国が決める最低限の生活費に足りない分が支給される仕組みです（厚生労働省）。相談先は福祉事務所で、「収入が生活費に足りず、生活保護の相談をしたいです」と伝えます。福祉事務所は<a href=\"" + e(FUKUSHI) + "\" rel=\"noopener\">厚生労働省の一覧</a>で探せます。申請のしかたは<a href=\"{up}seikatsuhogo/\">生活保護を申請したいとき</a>へ。</p>"),
], heading="支払いごとに、続けて確かめること")}
</section>"""

# ---------------------------------------------------------------- 4. 借金
SHAKKIN = f"""<section class="situation stack" id="shakkin" aria-labelledby="shakkin-h" tabindex="-1">
<h2 id="shakkin-h">借金の返済が苦しい・取り立てがある</h2>
{today("無料の相談窓口に電話する", [
    ("相談先", "消費者ホットライン <b>188</b>：近くの消費生活センターなどの相談窓口を案内します。相談は無料で、通話料はかかります（消費者庁）。"),
    ("つながらないとき", "土日祝日も、年末年始などを除いて原則毎日使えます。一部のIP電話・プリペイド式の携帯電話・電話リレーサービスからは、188ではなく、近くの消費生活センターに直接かけてください（消費者庁）。"),
], act='<a class="btn primary" href="tel:188">188に電話する</a>',
   aux=a(SRC["kokusenSearch"][1], "近くの消費生活センターを探す（国民生活センター）") + "<br>" + a(SRC["fsaTaju"][1], "多重債務の相談窓口（金融庁）"))}
{say("shakkin", "相談窓口でそのまま言う文",
     "借金の返済が苦しく、相談したいです。どこに相談すればよいか教えてください。")}
<p><b>ほかの相談先</b>：法テラス・サポートダイヤル <a href=\"tel:0570078374\">0570-078374</a>（平日9時〜21時、土曜9時〜17時。祝日・年末年始を除く。IP電話からは <a href=\"tel:0367455600\">03-6745-5600</a>。借金などの法的なトラブルの相談先を案内します。法テラス）。都道府県・市区町村・財務局にも多重債務の相談窓口があります（金融庁）。</p>
<p><b>話す前に</b>：手元にあると話しやすいのは、契約の書類と、借りている先、残っている額、毎月の返済額のメモです（契約の書類は金融庁の案内、メモは当サイトの判断です）。全部そろっていなくても電話してかまいません。</p>
{nexts([
    ("借りて返す前に、相談する", "<p>返済のための借入れを重ねると、苦しさが長引くことがあります。借りる前に、上の相談先に話してください（当サイトの判断です）。新しい借入れを控えたいときは、本人が日本貸金業協会か全国銀行個人信用情報センターに申告して、信用情報機関に情報を登録してもらう「貸付自粛制度」もあります（金融庁）。<b>登録しても、すべての借入れを止められるとは限りません。</b>貸す側が信用情報機関に問い合わせたときだけ伝わる情報で、貸すかどうかを縛るものではなく、登録の前に結んだ契約では借りられることがあります。登録は5年以内で、登録から3か月は取り消せません。申告の方法と注意点は、申告先の案内で確かめてください（日本貸金業協会・全国銀行協会）。</p>"),
    ("危ない借り方に気をつける", f"<p>次の4つは、{a(SRC['fsaAdvice'][1], '金融庁の注意の呼びかけ')}をもとにまとめています。</p><ul>"
     f"<li>登録のない業者は、ヤミ金融の可能性が高いです。{a(SRC['fsaToroku'][1], '登録貸金業者の検索（金融庁）')}で確かめられます。</li>"
     "<li>「ファクタリング」を装ったヤミ金融があります。</li>"
     "<li>お金を借りる前に保証料などの振り込みを求められたら、振り込め詐欺の可能性が極めて高いです。</li>"
     "<li>SNSの個人間融資や、後払い現金化も使わないでください。</li>"
     "</ul>"),
    ("取り立てがつらいとき", "<p>貸金業者（消費者金融など）が、正当な理由なく、夜9時から朝8時までの間に取り立てをすることや、勤務先など家以外の場所に電話や訪問をすることは、法律で禁じられています（金融庁）。かかってきた日時と言われたことをメモして、上の相談先か、貸金業者が登録している財務局・都道府県に相談してください（財務局・都道府県は、金融庁が案内している相談先です）。禁じられた取り立てに当たるかどうかは、自分で決めなくてかまいません（当サイトの判断です）。</p>"),
    ("借金の整理の仕方", "<p>自己破産・個人再生・任意整理などのどれが合うかは、借金の額や収入などの事情で変わる、法律の判断です。このページでは選ばずに、相談先で一緒に考えてもらってください（当サイトの判断です）。</p>"),
    ("お酒やギャンブルが借金のもとになっているとき", f"<p>借金の相談と一緒に、お酒やギャンブルのことも、依存症の相談窓口（精神保健福祉センターなど）に相談できます。{a(SRC['ncasaMap'][1], '相談窓口・医療機関の検索（依存症対策全国センター）')}で探せます。相談の前に、困っていることや聞きたいことをメモにまとめるには、<a href=\"../sake-gamble/\">お酒・ギャンブルの困りごと（相談の準備）</a>を使えます。家族の借金を代わりに返すかどうかは、一人で決めずに、相談先で一緒に考えてもらってください（当サイトの判断です）。</p>"),
    ("生活費も足りないとき", "<p>返済のほかに毎月の生活費も足りないときは、<a href=\"#tarinai\">自立相談支援機関</a>にも相談してください。今日の食べ物やお金がないときは、<a href=\"#shokuhi\">福祉事務所へ</a>。</p>"),
])}
</section>"""

# ---------------------------------------------------------------- 5. 分からない・いくつも当てはまる
WAKARANAI = f"""<section class="situation stack" id="wakaranai" aria-labelledby="wakaranai-h" tabindex="-1">
<h2 id="wakaranai-h">分からない・いくつも当てはまる</h2>
{today("自立相談支援機関に、困っていることをそのまま話す", [
    ("相談先", "住んでいる地域の<b>自立相談支援機関</b>（生活全般の困りごとの相談窓口）。何から話せばよいか分からなくても、一緒に整理して、必要な窓口につないでくれます（厚生労働省）。"),
    ("急ぐもの", "こちらより先に福祉事務所へ。今夜寝る場所がないときは<a href=\"#nerubasho\">今夜寝る場所がないときの案内</a>、今日・明日の食べ物やお金がないときは<a href=\"#shokuhi\">食べ物やお金がないときの案内</a>に、それぞれ伝える文があります。"),
], act=f'<a class="btn primary" href="{e(ICHIRAN)}" rel="noopener">自立相談支援機関を探す（都道府県別の一覧）</a>',
   aux=a(SUMAKOMA, "どこに相談するか分からないとき（すまこま。厚生労働省）"))}
{say("wakaranai", "自立相談支援機関でそのまま言う文",
     "生活費や暮らしのことで困っています。何から相談すればよいか、一緒に考えてほしいです。")}
<p>いくつも当てはまるときは、急ぐものから見てください：<a href="#nerubasho">今夜寝る場所</a> → <a href="#shokuhi">今日の食べ物やお金</a> → <a href="#kounetsu">止まりそうな電気・ガス・水道</a> → <a href="#shakkin">取り立て</a> → <a href="#tarinai">期限のある支払い</a>。（順番は当サイトの判断です）</p>
</section>"""

# ---------------------------------------------------------------- 共通：電話や外出が難しい・相談のあとで止まった
COMMON = f"""<h2 id="denwa">電話や外出が難しいとき</h2>
<ul>
<li>このページの「そのまま言う文」を、電話で読み上げるか、窓口で画面を見せてください。</li>
<li><b>電話も外出もむずかしく、頼める人もいないとき</b><br>厚生労働省の「すまこま。」に、メールのフォームで相談を始める方法もあります。メールは24時間送れます。返事がいつ来るかは、案内に書かれていません。本人が相談しにくいときは、本人の同意を得て、すまこま。から窓口に電話してつないでもらえます（厚生労働省）。{a(SUMAKOMA, "すまこま。「初めての方へ」")} すまこま。のフォームには電話番号の欄があり、窓口へつなぐときは名前や電話番号を聞かれます。<b>電話番号を持っていない・使えない</b>ときは、よりそいホットラインの{a("https://comarigoto.jp/", "チャット相談")}（毎日16時〜22時）で、暮らしの困りごとを文字で相談できます（社会的包摂サポートセンター）。</li>
<li>家族や友人に電話を頼めるときは、<a href="{{up}}sasaeru/denwa/">代わりに電話するときの手順（支える人へ）</a>を一緒に見てください。</li>
<li><b>外に出られないとき</b>　生活保護は、窓口に行けない事情を福祉事務所に電話で伝えて、申請の方法を相談できます。<a href="{{up}}seikatsuhogo/#ikenai">窓口に行けないときの申請</a>にまとめています。</li>
<li><b>家に書類が届くと困る・受け取れないとき</b>　相談や申請のときに、「家に書類を送られると困ります。受け取り方を相談したいです」と伝えてください（当サイトの判断です）。郵便局留めで受け取る方法もありますが、受け取るときに、氏名と住所が分かる本人確認書類（運転免許証、マイナンバーカードなど）が要ります（日本郵便）。役所からの書類を郵便局留めで送ってもらえるかは、窓口で確かめてください。暴力から離れている人は、<a href="{{up}}hanarete/#okane">暴力から離れたあと</a>の書類の送り先の案内も見てください。</li>
</ul>

<h2 id="tomatta">相談のあとで止まったとき</h2>
<h3>相談したが、今日の食べ物やお金がまだない</h3>
<p>福祉事務所に、いま困っていることを具体的に、はっきり伝え直してください。たとえば「今日・明日の食べ物がない」「今夜寝る場所がない」のうち、当てはまることだけを伝えます。生活保護は、必要な書類がそろっていなくても申請できます（厚生労働省）。</p>
<h3>申請したが連絡がない・断られた</h3>
<ul>
<li>窓口に「〇月〇日に〇〇を申請しました。結果はいつごろ出ますか」と聞きます。答えと担当の人の名前をメモします。</li>
<li>「支給しない」などの決定の通知が届いたら、捨てずにしまい、届いた日をメモします。通知の終わりのほうに、不服があるときの申し立て先と期限が書かれていないか見てください。</li>
<li>生活保護の申請のあとで連絡がない・断られたときは、<a href="{{up}}seikatsuhogo/#tomatta">生活保護を申請したいときの「連絡がない・断られたとき」</a>に次の一歩があります。</li>
<li>住居確保給付金の申請のあとで止まったときは、<a href="{{up}}yachin/#after">家賃が払えないときの「相談のあとで、どうなりましたか」</a>で場面を選ぶと、次の一歩が出ます。</li>
</ul>
<h3>別の窓口を案内されたが、つながらなかった</h3>
<p>最初に相談した窓口にもう一度連絡して、「案内された〇〇に連絡しましたが、つながりませんでした」と伝えてください（当サイトの判断です）。自立相談支援機関に相談してもうまくいかなかったときは、{a(SUMAKOMA, "すまこま。")}に、窓口へのつなぎ直しを相談できます（厚生労働省）。</p>

<h2>家族や友人の生活費が足りないとき</h2>
<p>このページを一緒に開いて、本人と困りごとを選んでください。調べるのと電話の準備はあなたが手伝い、本人が話せるときは本人から話します。{'<a href="{up}sasaeru/">支える人へ</a>'}に、場面ごとの手伝い方をまとめています。</p>
<!--row-end-->
<p>仕事やこれからの暮らし：<a href="{{up}}shigoto/">仕事を探す・学び直す</a>、<a href="{{up}}tatenaoshi/">暮らしを立て直す（家計の見直し、住まい、人とのつながり）</a></p>

<p class="small">このページは、福祉や法律の専門家の監修を受けたものではありません。厚生労働省・日本年金機構・国税庁・金融庁・消費者庁などの資料を読んで、運営者がまとめたものです。受けられるかどうかを決めるのは、それぞれの窓口です。</p>
"""

BODY = "\n".join([
    "<p>生活費が足りないときは、困りごとによって相談先が違います。全部を一度にやらなくて大丈夫です。</p>",
    TOOL, SHOKUHI, KOUNETSU, TARINAI, SHAKKIN, WAKARANAI, COMMON,
])

# ---------------------------------------------------------------- 画面の中だけで動く部分（送らない・保存しない）
# 困りごとを選ぶと、その困りごとの段だけを出し、見出しへ移る。スクリプトが動かないときは全部の段が出たまま（リンクで移るだけ）。
SCRIPT = r"""<script>
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var sections = Array.prototype.slice.call(document.querySelectorAll(".situation"));
  var ids = sections.map(function (s) { return s.id; });
  var status = $("status");

  function showOnly(id, focus) {
    if (ids.indexOf(id) < 0) return false;
    sections.forEach(function (s) { s.hidden = s.id !== id; });
    $("showAllRow").hidden = false;
    allBtn.textContent = allLabel;
    var sec = $(id);
    if (focus) {
      sec.focus({ preventScroll: true });
      sec.scrollIntoView({ block: "start" });
    }
    status.textContent = "「" + sec.querySelector("h2").textContent + "」の案内を出しました。ほかの困りごとは、選び直すか「ほかの困りごとも見る」で出せます。";
    return true;
  }
  // 最初は全部の段を畳んでおく（2026-12-07 本人の指示「全て記載されていてページが長くなりすぎ」「押したら畳んでいた文が開く仕様に」）。
  // 選ぶとその段だけが開く。全部を読みたい人は、下のボタンで全部開ける。スクリプトが動かないときは、全部の段が出たまま。
  var allBtn = $("showAll"), allLabel = allBtn.textContent;
  function foldAll() {
    sections.forEach(function (s) { s.hidden = true; });
    $("showAllRow").hidden = false;
    allBtn.textContent = "すべての案内を開く";
  }
  function showAll() {
    sections.forEach(function (s) { s.hidden = false; });
    $("showAllRow").hidden = true;
    status.textContent = "すべての困りごとの案内を出しました。";
  }
  function sectionOf(hash) {
    var id = ""; try { id = hash && hash.length > 1 ? decodeURIComponent(hash.slice(1)) : ""; } catch (e) { return ""; }
    var t = id ? document.getElementById(id) : null;
    var s = t && t.closest ? t.closest(".situation") : null;
    return s ? s.id : "";
  }

  if (typeof window !== "undefined" && window.__SEIKATSUHI_TEST__) {
    window.__SEIKATSUHI_TEST__({ showOnly: showOnly, showAll: showAll, sectionOf: sectionOf });
  }

  document.addEventListener("click", function (ev) {
    var pick = ev.target.closest && ev.target.closest("[data-pick]");
    if (pick) {
      ev.preventDefault();
      var id = pick.getAttribute("data-pick");
      if (history.replaceState) history.replaceState(null, "", "#" + id);
      showOnly(id, true);
      return;
    }
    var link = ev.target.closest && ev.target.closest('a[href^="#"]');
    if (link) {
      var sid = sectionOf(link.getAttribute("href"));
      if (sid && $(sid).hidden) $(sid).hidden = false;  // 隠れている段へのリンクは、その段を出してから移る
    }
    var b = ev.target.closest && ev.target.closest("[data-copy]");
    if (b) copy(b.getAttribute("data-copy"), b);
  });
  $("showAll").addEventListener("click", showAll);
  window.addEventListener("hashchange", function () {
    var sid = sectionOf(location.hash);
    if (sid && $(sid).hidden) $(sid).hidden = false;
  });

  // コピーの結果は、押したボタンのすぐ横に出す（2026-12-04 公開後レビュー R08：上の欄に出すと押した場所から見えなかった）
  function copy(id, btn) {
    var text = $(id).textContent;
    var msg = btn && btn.parentNode ? btn.parentNode.querySelector(".copy-msg") : null;
    var show = function (t) {
      Array.prototype.forEach.call(document.querySelectorAll(".copy-msg"), function (m) { m.textContent = ""; });
      if (msg) msg.textContent = t; else status.textContent = t;
    };
    var ok = function () { show("コピーしました。"); };
    var ng = function () { show("コピーできませんでした。文を長押しして選び、コピーしてください。"); };
    try { navigator.clipboard.writeText(text).then(ok, ng); } catch (err) { ng(); }
  }
  Array.prototype.forEach.call(document.querySelectorAll(".copy-row"), function (el) { el.hidden = false; });

  // 困りごとのアドレス（#shokuhi など）で開いたときは、その段だけを出す
  var first = location.hash ? location.hash.slice(1) : "";
  try { first = decodeURIComponent(first); } catch (err) {}
  if (ids.indexOf(first) >= 0) showOnly(first, false);
  else {
    // 段の中の場所（#… ）へ来たときは、その段を開いてから、その場所へ移る。それ以外は、全部畳んで始める
    var sid0 = sectionOf(location.hash);
    if (sid0) { showOnly(sid0, false); var t0 = document.getElementById(first); if (t0) t0.scrollIntoView({ block: "start" }); }
    else foldAll();
  }
  // 印刷するときは、全部の段を出し、終わったら元に戻す（紙では選べないため）
  window.addEventListener("beforeprint", function () {
    sections.forEach(function (s) { s.setAttribute("data-was", s.hidden ? "1" : ""); s.hidden = false; });
  });
  window.addEventListener("afterprint", function () {
    sections.forEach(function (s) { if (s.hasAttribute("data-was")) { s.hidden = s.getAttribute("data-was") === "1"; s.removeAttribute("data-was"); } });
  });
})();
</script>"""


# 押すと開く行にする節（2026-12-08 無駄取り。scripts/slim.py）。(id, 見出しの始まり) と、行の2行目に出す要点
# 「相談したが、今日の食べ物やお金がまだない」は畳まない（緊急の案内は畳まない。C6）
ROWS = [('denwa', '電話や外出'), ('tomatta-renraku', '申請したが連絡がない'), ('tomatta-betsu', '別の窓口を案内されたが'), ('kazoku', '家族や友人の')]
ROW_KEYS = {'denwa': '文字（メール・チャット）で相談を始める方法、家に書類が届くと困るとき。', 'tomatta-renraku': '決定の通知は捨てずに取っておきます。不服の申し立てには期限があります。'}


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
<div class="brandrow topbar">{LOGO}<span class="brandname"><a class="brand" href="{up}">くらしの助け舟</a><span class="tag">生活費が足りないとき</span></span><!--site-menu--></div>
<header class="hero hero-sub">
 <nav class="crumbs" aria-label="現在の場所"><a href="{up}">トップ</a><span aria-hidden="true">/</span><span aria-current="page">生活費が足りないとき</span></nav>
 <h1>生活費が足りないとき<br><em>今日すること</em>と相談先</h1>
 <p class="lead">食べ物、電気・ガス・水道、毎月の支払い、借金。いちばん困っていることを選ぶと、今日やることと、相談先でそのまま言える文が出ます。</p>
</header>
<nav class="jumps-wrap" aria-label="このページの近道"><a class="urgent-jump" href="#kinkyu">寝場所・命・暴力の相談先 ↓</a><div class="btn-row jumps"><a class="btn primary" href="#tool-h">困りごとを選ぶ ↓</a><a class="btn" href="#denwa">電話や外出が難しいとき ↓</a></div></nav>
{SAFETY}
<main id="main" class="prose">
{BODY.replace("{up}", up)}
<div class="guide-end"><p>必要なところから、一つずつ。</p><a class="btn" href="#tool-h">困りごとを選び直す</a></div>
<!--survey:seikatsuhi-->
</main>
<footer class="foot">
 <p>このページは「くらしの助け舟」の案内です（{UPDATED}作成、{REVISED}更新）。制度の内容は、下の出典で確かめたものです。制度は変わることがあり、地域や契約先によって違います。申し込む前に、必ず窓口で確かめてください。</p>
 <p>このページは無償で提供しています。利用する人からお金を受け取ることはなく、書類を代わりに作ることもしません。役所や相談窓口の手続きに、当サイトの手数料はかかりません。「すぐ借りられる」「借金を減らせる」などとうたって手数料を求める業者には注意してください。困ったときは、消費者ホットライン <a href="tel:188">188</a> に相談できます。</p>
 <p><a href="{up}unei.html">運営者と連絡先</a> ・ <a href="{up}yachin/">家賃が払えないとき</a> ・ <a href="{up}shitsugyo/">仕事を失ったとき</a> ・ <a href="{up}sasaeru/">支える人へ</a> ・ <a href="{up}">トップ（くらしの助け舟）</a> ・ <a href="{up}news.html">支援の新着の一覧</a></p>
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
