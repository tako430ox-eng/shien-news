"""生活保護を本人が申請するときのページを作る（2026-12-05、コタローさん「困窮した人が立て直す流れ全体が揃うまで進めてください」）。

出力：pages/seikatsuhogo/index.html
（pages/ は build.py がそのまま公開先へ写す。サイトマップにも自動で載る）

文章はこのファイルの中にある。直すときはここを直して
  python scripts/make_seikatsuhogo.py
を実行し、できた pages/seikatsuhogo/ もいっしょに保存する。テスト TestSeikatsuhogo（tests/test_seikatsuhogo.py）が一致を確かめる。

決まり（docs/seikatsuhogo.md に、案内と根拠の対応表がある）
- 制度について書くことは、公式資料で確かめたものだけ。確かめた資料は SRC に、確かめた日と一緒に書き、ページの下に出典として出す。
- 受けられるかどうかを断定しない（「受けられます」「受給できます」と書かない）。決めるのは福祉事務所。
- 当サイトの判断は「当サイトの判断です」と書く。
- 支える人向けのページ（/sasaeru/seikatsuhogo/）と同じ事実を書くときは、同じ資料で確かめた同じ言い方にする。
- ページを開いただけで外のサーバーに接続するものを入れない。何も保存せず、どこにも送らない。
"""
from __future__ import annotations

import html
from pathlib import Path

from make_shitsugyo import LOGO, say

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "pages" / "seikatsuhogo"
BASE = "https://tako430ox-eng.github.io/shien-news/"
PATH = "seikatsuhogo/"
UPDATED = "2026年12月6日"

# ---------------------------------------------------------------- 出典
# (名前, URL, 確かめた日)。名前の中の更新日は、そのページに書いてあったもの。
SRC = {
    "hogoApply": ("厚生労働省：生活保護を申請したい方へ（生活保護の申請は国民の権利。必要な書類が揃っていなくても申請できる。住むところがない人も申請でき、施設に入ることへの同意は申請の条件ではない。持ち家がある人も申請できる。通勤用の自動車を持ちながら求職している場合に処分しないまま保護を受けられる場合がある。まずは現在いる場所の近くの福祉事務所へ）",
                  "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/seikatsuhogo/seikatsuhogopage.html", "2026-12-05"),
    "hogoSeido": ("厚生労働省：生活保護制度（資産・能力・ほかの制度の活用、扶養は保護に優先。申請後の調査〈家庭訪問、預貯金などの資産、扶養の可否、年金や就労収入、就労の可能性〉。通帳の写しや給与明細などを出すことがある。受給中は収入の状況を毎月申告、ケースワーカーが年数回訪問）",
                  "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/seikatsuhogo/seikatuhogo/index.html", "2026-12-05"),
    "hogoQA": ("厚生労働省：生活保護制度に関するQ&A（Q1 相談・申請先、Q2 申請書を作れない特別な事情があるとき、Q3 原則14日・最長30日と臨時特例つなぎ資金貸付、Q6 受給中の権利と義務、Q7 自動車、Q10 働いている人、Q11 住宅ローン）",
               "https://www.mhlw.go.jp/content/001768162.pdf", "2026-12-05"),
    "kisoku": ("生活保護法施行規則 第1条第2項（申請者が申請する意思を表明しているときは、保護の実施機関は申請が速やかに行われるよう必要な援助を行わなければならない。厚生労働省 法令等データベース）",
               "https://www.mhlw.go.jp/web/t_doc?dataId=82050000", "2026-12-05"),
    "kenshu": ("厚生労働省：生活保護ケースワーカー向け研修教材 No.2-1「生活保護の基本的な実務」（申請意思が確認された方には速やかに保護申請書を交付する。申請書類が整っていないことをもって申請を受け付けない等、申請権を侵害しないことはもとより、侵害していると疑われるような行為も厳に慎む）",
               "https://www.mhlw.go.jp/content/12000000/001482897.pdf", "2026-12-05"),
    "fuyo": ("厚生労働省 社会・援護局保護課：事務連絡「扶養義務履行が期待できない者の判断基準の留意点等について」（令和3年2月26日。扶養は保護の要件とは異なる位置づけで、扶養の可否は保護の要否の判定に影響しない。履行が期待できない親族には基本的に照会しない）",
             "https://www.mhlw.go.jp/content/000746078.pdf", "2026-12-05"),
    "fuyoQA": ("厚生労働省 社会・援護局保護課長：事務連絡「『生活保護問答集について』の一部改正について」（令和3年2月26日、3月1日から適用。例えば10年程度音信不通など交流が断絶している場合は著しい関係不良とみなしてよい）",
               "https://www.mhlw.go.jp/content/000746075.pdf", "2026-12-05"),
    "foreign": ("厚生労働省 社会・援護局：生活保護における外国人の取扱いについて（永住者・定住者・永住者の配偶者等・日本人の配偶者等、特別永住者、認定難民等には、行政措置として生活保護法の取扱いに準じた保護を行っている）",
                "https://www.mhlw.go.jp/content/001684937.pdf", "2026-12-05"),
    "hogoLaw": ("生活保護法（日本法令外国語訳データベースの日本語本文。第24条の30日のみなし却下、第64条の審査庁）",
                "https://www.japaneselawtranslation.go.jp/ja/laws/view/24/ja", "2026-12-02"),
    "soumuFufuku": ("総務省：行政不服審査法の概要（審査請求ができる期間は原則3か月、知らなかった場合も処分の日の翌日から1年、正当な理由があるときは例外、処分のときに申し立て先等を教示）",
                    "https://www.soumu.go.jp/main_sosiki/gyoukan/kanri/fufuku/gaiyou02.html", "2026-12-02"),
    "fukuokaCityHogo": ("福岡市：生活保護のあらまし（決定は書面で知らせる、納得できないときは県知事に不服を申し立てられる。2024年4月8日更新。自治体の説明の例）",
                        "https://www.city.fukuoka.lg.jp/fukushi/hogo/health/001.html", "2026-12-02"),
    "fukushiList": ("厚生労働省：福祉事務所（全国の一覧）",
                    "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/seikatsuhogo/fukusijimusyo/index.html", "2026-11-25"),
    "ichiran": ("自立相談支援機関 相談窓口一覧（生活困窮者支援情報共有サイト。厚生労働省の制度ページから案内されている令和7年度の窓口情報）",
                "https://minna-tunagaru.jp/ichiran/", "2026-12-04"),
    "houterasu": ("法テラス（日本司法支援センター）：法テラス・サポートダイヤル 0570-078374（受付は平日9時〜21時、土曜9時〜17時、祝日・年末年始を除く。IP電話などからは 03-6745-5600）",
                  "https://www.houterasu.or.jp/site/soudanmadoguchi-houseido/support-dial.html", "2026-12-04"),
    "yorisoi": ("社会的包摂サポートセンター：よりそいホットライン（音声案内で「暮らしの困りごと、悩みを聞いてほしい方」などを選ぶと相談員につながる）",
                "https://www.since2011.net/yorisoi/", "2026-12-04"),
    "mhlwTel": ("厚生労働省「まもろうよ こころ」電話相談（よりそいホットライン 0120-279-338、24時間対応）",
                "https://www.mhlw.go.jp/mamorouyokokoro/soudan/tel", "2026-12-02"),
    "dvPlus": ("内閣府：DV相談＋（電話 0120-279-889 は24時間受付、チャットは12時〜22時）",
               "https://soudanplus.jp/", "2026-12-02"),
}

TITLE = "生活保護を申請したいとき、窓口で言うことと申請のあと"
DESC = ("生活保護を申請したいときに、福祉事務所でそのまま言える文、申請書類がそろっていなくても申請できること、"
        "働いている・持ち家や車がある・住むところがない・家族に知られたくないときのこと、申請のあとの調査と14日・30日、"
        "連絡がない・断られたときの次の一歩をまとめました。厚生労働省の資料で確かめています。")


def e(s: str) -> str:
    return html.escape(s, quote=True)


def a(url: str, text: str) -> str:
    return f'<a href="{e(url)}" rel="noopener">{text}</a>'


def facts(rows: list[tuple[str, str]]) -> str:
    return '<dl class="facts">' + "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in rows) + "</dl>"


def nexts(items: list[tuple[str, str, str]]) -> str:
    """続けて確かめること（C10）：項目名は h4、枠で囲まず線で区切る。id を付けて、上の一覧から移れるようにする。"""
    body = "".join(f'<li id="{i}"><h4>{h}</h4>{b}</li>' for i, h, b in items)
    return f'<ul class="next-list">{body}</ul>'


FUKUSHI = SRC["fukushiList"][1]
ICHIRAN = SRC["ichiran"][1]

# ---------------------------------------------------------------- 緊急の案内（本文より前）
SAFETY = f"""<div class="notice" id="kinkyu">
<p class="notice-h" id="nerubasho">今夜寝る場所がない・今日の食べ物がないとき</p>
<p>お住まいの地域の<b>福祉事務所</b>に電話して、「今夜泊まる場所がありません。今日対応できる担当の方につないでください」と伝えてください。食べ物がないときは「今日の食べ物がありません」と伝えます。住むところがない人も生活保護を申請でき、今いる場所の近くの福祉事務所に相談できます（厚生労働省）。役所が閉まっている時間は、役所の代表番号に同じことを伝えます（夜間・休日に対応しているかは、自治体によって違います）。{a(FUKUSHI, "福祉事務所の一覧（厚生労働省）")}</p>
<p><b>役所につながらない</b>ときは、よりそいホットライン <a href="tel:0120279338">0120-279-338</a>（24時間、無料）に電話し、音声案内で「暮らしの困りごと」を選んで、今夜どうすればよいか相談してください（よりそいホットライン）。泊まる場所や食べ物をその場で用意してもらえるとは限りません。翌朝、役所が開いたら、もう一度福祉事務所に電話してください。</p>
<p class="notice-h">命の危険があるとき</p>
<ul>
<li>暴力などの危険が迫り、警察にすぐ来てほしいとき：<a href="tel:110">110番</a></li>
<li>けがや急病で、救急車が必要なとき：<a href="tel:119">119番</a></li>
<li>死にたいほどつらいとき・話を聞いてほしいとき：よりそいホットライン <a href="tel:0120279338">0120-279-338</a>（24時間。福島県からは <a href="tel:0120279226">0120-279-226</a>、050で始まるIP電話からは <a href="tel:05036550279">050-3655-0279</a>）。ほかの<a href="https://www.mhlw.go.jp/mamorouyokokoro/soudan/tel" rel="noopener">電話の相談窓口</a>、声を出せないときは<a href="https://www.mhlw.go.jp/mamorouyokokoro/soudan/sns/" rel="noopener">SNS・チャットの相談窓口</a>もあります（どちらも、まもろうよ こころ・厚生労働省）。</li>
<li>暴力から逃げたいとき：DV相談＋ <a href="tel:0120279889">0120-279-889</a>（電話は24時間受付。<a href="https://soudanplus.jp/" rel="noopener">チャット</a>は12時〜22時）。近くの相談窓口につながる DV相談ナビは <a href="tel:%238008">#8008</a>（受付時間は窓口ごとに違います）。どちらも内閣府です。逃げた先でも、生活保護の相談はできます。居場所を知られたくない事情は、福祉事務所に伝えてください。</li>
</ul>
</div>"""

# ---------------------------------------------------------------- A. 今日やること
TODAY = f"""<section id="kyou" class="stack" aria-labelledby="kyou-h">
<h2 id="kyou-h">申請のしかた</h2>
<div class="today"><h3>今日やること</h3>
<h4 class="today-title">福祉事務所で「生活保護を申請したいです」と伝える</h4>
{facts([
    ("相談先", "お住まいの地域の<b>福祉事務所</b>の生活保護の担当です。福祉事務所のない町村では、町村役場でも申請の手続きができます（厚生労働省）。住むところがないときは、今いる場所の近くの福祉事務所です（厚生労働省）。"),
    ("伝えること", "「生活保護を申請したいです」と、はっきり伝えます。相談だけのつもりでも、迷っていてもかまいません。"),
    ("書類", "必要な書類がそろっていなくても、申請できます（厚生労働省）。"),
])}
<p class="act"><a class="btn primary" href="{e(FUKUSHI)}" rel="noopener">福祉事務所を探す（厚生労働省の一覧）</a></p>
<p class="act-aux">電話番号は、市区町村の公式ページで確かめます。見つからないときは、役所の代表番号に電話して「生活保護の担当につないでください」と伝えます。</p>
</div>
{say("shinsei", "福祉事務所でそのまま言う文", "生活保護を申請したいです。申請書をください。")}
<p>生活保護の申請は、国民の権利です（厚生労働省）。申請する意思を伝えた人には、福祉事務所は、申請が速やかにできるよう手伝わなければならないと決められています（生活保護法施行規則）。受けられるかどうかは、申請のあとに福祉事務所が調べて決めます。</p>
<h3 id="motimono">あると話が早いもの</h3>
<ul>
<li>預金通帳、給与明細など、収入やお金の状況が分かるもの。申請のあとの調査で、写しを出すよう言われることがあります（厚生労働省）。</li>
<li>なくても申請できます。そろえるために申請を先に延ばさないでください（当サイトの判断です）。</li>
</ul>
<p>申請書が書けないときは、窓口でそう伝えてください。申請書を作れない特別な事情があるときは、申請書がなくても申請できます（厚生労働省）。</p>
</section>"""

# ---------------------------------------------------------------- 気になることを選ぶ（ページの中のリンク）
WORRIES = [
    ("hataraite", "働いている・年金がある"),
    ("mochiie", "持ち家・住宅ローンがある"),
    ("kuruma", "車を持っている"),
    ("sumai", "住むところがない"),
    ("shinzoku", "家族や親族に知られたくない"),
    ("gaikoku", "日本国籍ではない"),
]

WORRY_LIST = (
    '<section id="shinpai" class="stack" aria-labelledby="shinpai-h">\n'
    '<h2 id="shinpai-h">申請できるか心配なこと</h2>\n'
    '<p>当てはまるものを選ぶと、厚生労働省の説明に進みます。迷ったら、申請をあきらめる前に福祉事務所で聞いてください（当サイトの判断です）。</p>\n'
    '<ul class="links choices">'
    + "".join(f'<li class="tool"><a href="#{k}">{t}</a></li>' for k, t in WORRIES)
    + '</ul>\n'
    + '<h3>それぞれのこと</h3>\n'
    + nexts([
        ("hataraite", "働いている・年金がある",
         "<p>働いて収入がある人も、収入と資産が国の決める最低限の生活費に足りないときは、生活保護の対象になると、厚生労働省は説明しています。最低限の生活費から収入を引いた差額が支給されます（厚生労働省 Q&amp;A）。</p>"
         "<p>年金や手当など、ほかの制度で受け取れるお金は先に使います（厚生労働省）。働ける人は、その力に応じて働くことが求められます（厚生労働省）。</p>"
         "<p>病気やけがで働けないときは、先に確かめたい制度と医療費の相談先を、<a href=\"{up}byouki/\">病気やけがで働けないとき</a>にまとめています。</p>"),
        ("mochiie", "持ち家・住宅ローンがある",
         "<p>持ち家がある人も申請できます。住むための持ち家は、持ち続けられる場合があります（厚生労働省）。</p>"
         "<p>住宅ローンがあることだけで、受けられないことはありません。ただし、保護費からローンを返すことは、原則として認められていません（厚生労働省 Q&amp;A）。どうなるかは、福祉事務所に相談してください。</p>"),
        ("kuruma", "車を持っている",
         "<p>車は、原則として持ち続けることが認められていません。ただし、障害のある人や、公共交通機関を使うのがとても難しい地域に住む人が、通勤・通院・通学などに必要な場合で、条件を満たすときは、例外的に認められます（厚生労働省 Q&amp;A）。</p>"
         "<p>通勤用の車を持ちながら仕事を探している場合に、手放さないまま保護を受けられる場合もあります（厚生労働省）。車があるからと申請をやめずに、福祉事務所に相談してください。</p>"),
        ("sumai", "住むところがない",
         "<p>住むところがない人でも申請できます。施設に入ることに同意するのが申請の条件、ということはありません（厚生労働省）。</p>"
         "<p>今いる場所の近くの福祉事務所に相談してください（厚生労働省）。今夜寝る場所がないときは、<a href=\"#nerubasho\">ページの上の緊急の案内</a>に、電話で伝える文があります。</p>"),
        ("shinzoku", "家族や親族に知られたくない（扶養照会）",
         "<p>福祉事務所は、申請した人の親族に「援助できますか」と問い合わせることがあります（扶養照会）。同居していない親族に相談してからでないと申請できない、ということはありません（厚生労働省）。</p>"
         "<ul>"
         "<li>親族の援助は、保護より先に行われるものとされていますが、保護の条件とは位置づけが違います。援助できるかどうかは、保護が必要かどうかの判断に影響しないとされています（厚生労働省 事務連絡）。</li>"
         "<li>援助を期待できない親族には、基本的に問い合わせをしない取り扱いです。たとえば、10年程度連絡を取っていない、借金を重ねている・相続で対立している・縁を切られている、暴力や虐待があった、相手がおおむね70歳以上・未成年・長く入院している・生活保護を受けている、などです（厚生労働省 事務連絡）。</li>"
         "<li>最後に判断するのは福祉事務所です。夫婦や中学生以下の子どもとの関係などは、扱いが違うことがあります。</li>"
         "</ul>"
         "<p>知られたくない親族がいるときは、申請のときに、誰に・なぜ（何年連絡していないか、暴力があったかなど）を伝えてください。暴力のことを話すかどうかは、あなたが決めてかまいません。</p>"
         + say("shinzoku", "親族への連絡が心配なときに足す文",
               "連絡されると困る親族がいます。親族への連絡について、先に相談したいです。")),
        ("gaikoku", "日本国籍ではない",
         "<p>生活保護法は日本国民を対象とした法律です。ただ、永住者・定住者・永住者の配偶者等・日本人の配偶者等、特別永住者、認定された難民などには、行政の措置として、生活保護法に準じた保護が行われています（厚生労働省）。</p>"
         "<p>このページでは、在留資格で受けられるかどうかを判断しません。在留資格と生活の状況を、福祉事務所で確かめてください。</p>"),
    ])
    + '\n</section>'
)

# ---------------------------------------------------------------- 窓口で申請させてもらえないとき
MADOGUCHI = f"""<section id="madoguchi" class="stack" aria-labelledby="madoguchi-h">
<h2 id="madoguchi-h">窓口で申請させてもらえないとき</h2>
<p>「今日は相談だけ」「書類をそろえてから」「家族に頼んでから」などと言われて、申請書を渡されないことがあります。そのときは、もう一度はっきり伝えてください。</p>
{say("madoguchi", "申請書を渡されないときに言う文",
     "相談ではなく、申請をしたいです。書類がそろっていなくても申請できると、厚生労働省は説明しています。今日、申請書を出したいです。")}
<ul>
<li>厚生労働省のケースワーカー向けの研修教材は、申請の意思が確かめられた人には速やかに申請書を渡すこと、書類が整っていないことを理由に申請を受け付けないなど、申請の権利を侵害するような行為を厳に慎むことを求めています（厚生労働省）。</li>
<li>話した日時、対応した人の名前、言われたことをメモしておきます。申請書を出したときは、出した日をメモし、控え（写し）をもらえるか聞いてください（当サイトの判断です）。</li>
<li>一人で言いにくいときは、家族や友人に付き添ってもらうか、<a href="{e(ICHIRAN)}" rel="noopener">自立相談支援機関</a>（生活の困りごとの相談窓口）に相談してから行く方法もあります。</li>
<li>それでも申請できなかったときは、法テラス・サポートダイヤル <a href="tel:0570078374">0570-078374</a>（平日9時〜21時、土曜9時〜17時。祝日・年末年始を除く。IP電話からは <a href="tel:0367455600">03-6745-5600</a>）に、法律の相談先を聞けます（法テラス）。</li>
</ul>
</section>"""

# ---------------------------------------------------------------- 申請のあと
ATO = f"""<section id="ato" class="stack" aria-labelledby="ato-h">
<h2 id="ato-h">申請のあとの流れ</h2>
<h3>調べること</h3>
<p>受けられるかどうかを決めるため、福祉事務所は次のことを調べます（厚生労働省）。</p>
<ul>
<li>家庭訪問などで、暮らしの様子を見ること</li>
<li>預貯金・保険・不動産などの資産</li>
<li>親族から援助を受けられるか（扶養照会。<a href="#shinzoku">知られたくないときのこと</a>）</li>
<li>年金などの給付や、働いて得る収入</li>
<li>働けるかどうか</li>
</ul>
<h3>結果が出るまで</h3>
{facts([
    ("期限", "申請した日から<b>原則14日以内</b>に、受けられるかどうかの回答があります。調べるのに時間がかかる特別な理由があるときは、最長30日です（厚生労働省 Q&amp;A）。"),
    ("その間のお金", "当座の生活費がないときは、社会福祉協議会の「臨時特例つなぎ資金貸付」を使える場合があります（厚生労働省 Q&amp;A）。貸付なので、返す必要があります。福祉事務所で聞いてください。"),
    ("結果", "決まったことは、書面で知らされます（自治体の説明の例：福岡市）。届いた通知は捨てずにしまってください。"),
])}
<h3>受け始めたあと</h3>
<ul>
<li>収入の状況を毎月申告します。福祉事務所のケースワーカーが、年に数回、家を訪ねます（厚生労働省）。</li>
<li>働ける力や、使えるお金・ものは、暮らしのために使います。福祉事務所から生活についての指導や指示を受けたときは、従う決まりです（厚生労働省 Q&amp;A）。</li>
<li>正当な理由がなければ、決まった保護を不利益に変えられることはありません。保護費に税金はかからず、差し押さえもされません（厚生労働省 Q&amp;A）。</li>
</ul>
<p class="small">仕事を探す・学び直すときの相談先は、<a href="{{up}}shigoto/">仕事を探す・学び直す</a>にまとめています。</p>
</section>"""

# ---------------------------------------------------------------- 止まったとき
TOMATTA = f"""<section id="tomatta" class="stack" aria-labelledby="tomatta-h">
<h2 id="tomatta-h">連絡がない・断られたとき</h2>
<h3>連絡がないとき</h3>
<p>14日を過ぎても連絡がないときは、福祉事務所に聞いてください。答えと担当の人の名前をメモします。</p>
{say("renraku", "福祉事務所に聞く文",
     "〇月〇日に生活保護を申請しました。結果はいつごろ出ますか。")}
<p>申請から30日たっても通知がないときは、却下されたものとみなして、不服を申し立てる（審査請求）ことができると、法律に書かれています（生活保護法第24条）。</p>
<h3>「却下」などの通知が届いたとき</h3>
<ul>
<li>通知を捨てずにしまい、届いた日をメモします。通知の終わりのほうに、不服があるときの申し立て先と期限が書かれていないか見てください。</li>
<li>審査請求ができる期間は、原則として、決定を知った日の翌日から3か月以内です。決定を知らなかった場合も、決定の日の翌日から1年を過ぎるとできなくなります。どちらも、正当な理由があるときは例外が認められます（総務省）。</li>
<li>生活保護の決定への審査請求は、都道府県知事にする仕組みです（生活保護法第64条）。申し立て先は通知で確かめてください。期限を過ぎていても、あきらめる前に法テラスなどに事情を伝えて確かめてください。</li>
<li>申し立てるかどうかは、あなたが決めます。期限が近いときや、どうすればよいか分からないときは、法テラス・サポートダイヤル <a href="tel:0570078374">0570-078374</a> に相談先を聞けます（法テラス）。</li>
<li>事情が変わったときは、もう一度申請することもできます（当サイトの判断です）。</li>
</ul>
<h3>結果を待つ間に、今日の食べ物や寝る場所がない</h3>
<p>福祉事務所に、いま困っていることを具体的に、はっきり伝え直してください。たとえば「今日・明日の食べ物がない」「今夜寝る場所がない」のうち、当てはまることだけを伝えます。</p>
<p class="small">家賃のことも重なっているときは、<a href="{{up}}yachin/#after">家賃が払えないときの「相談のあとで、どうなりましたか」</a>で場面を選ぶと、次の一歩が出ます。</p>
</section>"""

COMMON = """<h2 id="hoka">ほかのページ</h2>
<ul>
<li>家族や友人の申請を手伝うときは、<a href="{up}sasaeru/seikatsuhogo/">家族に生活保護をすすめたいとき（支える人へ）</a>に、付き添う人が言う文と、手伝い方をまとめています。</li>
<li>病気やけがで働けない・医療費が払えないときは、<a href="{up}byouki/">病気やけがで働けないとき</a>（<a href="{up}byouki/#iryouhi">医療費</a>、<a href="{up}byouki/#shunyu">収入がないとき</a>）。</li>
<li>生活保護のほかの相談先も知りたいときは、<a href="{up}seikatsuhi/">生活費が足りないとき</a>、<a href="{up}yachin/">家賃が払えないとき</a>、<a href="{up}shitsugyo/">仕事を失った・辞めたとき</a>。</li>
</ul>

<p class="small">このページは、福祉や法律の専門家の監修を受けたものではありません。厚生労働省などの資料を読んで、運営者がまとめたものです。受けられるかどうかを決めるのは、福祉事務所です。</p>
"""

BODY = "\n".join([
    "<p>生活保護は、収入や資産が国の決める最低限の生活費に足りないときに、足りない分が支給される制度です（厚生労働省）。生活に困っている人の最低限度の生活を保障し、自立を手伝うための制度です（厚生労働省）。ためらわずに相談してください。</p>",
    TODAY, WORRY_LIST, MADOGUCHI, ATO, TOMATTA, COMMON,
])

# ---------------------------------------------------------------- 画面の中だけで動く部分（送らない・保存しない）
# コピーのボタンだけ。スクリプトが動かないときは、ボタンを出さない（文は長押しで選べる）。
SCRIPT = r"""<script>
(function () {
  "use strict";
  // コピーの結果は、押したボタンのすぐ横に出す（生活費のページと同じ）
  function copy(id, btn) {
    var el = document.getElementById(id);
    if (!el) return;
    var text = el.textContent;
    var msg = btn && btn.parentNode ? btn.parentNode.querySelector(".copy-msg") : null;
    var show = function (t) {
      Array.prototype.forEach.call(document.querySelectorAll(".copy-msg"), function (m) { m.textContent = ""; });
      if (msg) msg.textContent = t;
    };
    var ok = function () { show("コピーしました。"); };
    var ng = function () { show("コピーできませんでした。文を長押しして選び、コピーしてください。"); };
    try { navigator.clipboard.writeText(text).then(ok, ng); } catch (err) { ng(); }
  }
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest && ev.target.closest("[data-copy]");
    if (b) copy(b.getAttribute("data-copy"), b);
  });
  Array.prototype.forEach.call(document.querySelectorAll(".copy-row"), function (el) { el.hidden = false; });
})();
</script>"""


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
<div class="brandrow topbar">{LOGO}<span class="brandname"><a class="brand" href="{up}">くらしの助け舟</a><span class="tag">生活保護を申請したいとき</span></span><!--site-menu--></div>
<header class="hero hero-sub">
 <nav class="crumbs" aria-label="現在の場所"><a href="{up}">トップ</a><span aria-hidden="true">/</span><span aria-current="page">生活保護を申請したいとき</span></nav>
 <h1>生活保護を申請したいとき<br><em>窓口で言うこと</em>と流れ</h1>
 <p class="lead">福祉事務所でそのまま言える文、申請できるか心配なこと、申請のあとの流れ、連絡がない・断られたときの次の一歩をまとめました。</p>
</header>
<nav class="jumps-wrap" aria-label="このページの近道"><a class="urgent-jump" href="#kinkyu">寝場所・食べ物・命・暴力の相談先 ↓</a><div class="btn-row jumps"><a class="btn primary" href="#kyou-h">申請のしかた ↓</a><a class="btn" href="#tomatta-h">連絡がない・断られたとき ↓</a></div></nav>
{SAFETY}
<main id="main" class="prose">
{BODY.replace("{up}", up)}
<div class="guide-end"><p>必要なところから、一つずつ。</p><a class="btn" href="#kyou-h">申請のしかたに戻る</a></div>
<!--survey:seikatsuhogo-->
</main>
<footer class="foot">
 <p>このページは「くらしの助け舟」の案内です（{UPDATED}作成）。制度の内容は、下の出典で確かめたものです。制度は変わることがあり、扱いは地域によって違うことがあります。くわしくは、必ず福祉事務所で確かめてください。</p>
 <p>このページは無償で提供しています。利用する人からお金を受け取ることはなく、書類を代わりに作ることもしません。生活保護の申請に手数料はかかりません。「手数料を払えば生活保護が受けられる」「決まった住まいに入れば受けられる」などと言う業者や人に注意してください。困ったときは、消費者ホットライン <a href="tel:188">188</a> に相談できます。</p>
 <p><a href="{up}unei.html">運営者と連絡先</a> ・ <a href="{up}seikatsuhi/">生活費が足りないとき</a> ・ <a href="{up}yachin/">家賃が払えないとき</a> ・ <a href="{up}sasaeru/">支える人へ</a> ・ <a href="{up}">支援の新着</a></p>
 <details><summary>出典と確認日</summary><ul class="srcs">{src_items}</ul></details>
</footer>
</div>
{SCRIPT}
</body>
</html>
"""
    return {"index.html": page}


def main() -> None:
    for rel, text in render().items():
        f = OUT / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
