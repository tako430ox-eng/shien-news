"""暴力（DV）から離れたあと、暮らしを立て直すときのページを作る（2026-12-06、立て直しの流れの抜け #8。docs/flow-gaps-20261206.md）。

出力：pages/hanarete/index.html
文章はこのファイルの中にある。直すときはここを直して python scripts/make_hanarete.py を実行し、pages/hanarete/ もいっしょに保存する。
テスト TestHanarete が一致を確かめる。

誰が・何をしに来るか（docs/design-standard.md の工程1）：
  夫・妻・パートナーなどの暴力から離れた（離れようとしている）人が、住所を知られずに暮らす手続き、お金、健康保険、
  法律、子どもの学校のことを、どこに相談すればよいかを知りたい。相手がこの端末を見るおそれがある。

決まり（根拠表と、安全のための判断は docs/hanarete.md）
- 安全の判断は専門の相談先（配偶者暴力相談支援センター、DV相談＋）に任せる。サイトは手続きの名前と窓口を示すだけで、
  「逃げるべき」「大丈夫」と判断しない。
- 閲覧の痕跡を増やさない：入力欄を置かない、保存しない（localStorage・sessionStorage を使わない）、コピーのボタンも置かない
  （クリップボードに文が残るため）、アンケートへのリンクも置かない。居場所を推測させることは聞かない。
- 画面の下に「すぐ閉じる」（天気予報のページへ移る。スクリプトが動くときは今のページの履歴を置き換える）。
  閲覧履歴は消せないので、消えると言い切らない（家賃編の「すぐ閉じる」と同じ考え方。docs/review-20261204-quick-exit.md）。
- ページを開いただけで外のサーバーに接続するものを入れない。
"""
from __future__ import annotations

from pathlib import Path

from make_shitsugyo import LOGO
from make_seikatsuhi import SCRIPT as _SCRIPT, a, e, nexts, today

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "pages" / "hanarete"
BASE = "https://tako430ox-eng.github.io/shien-news/"
PATH = "hanarete/"
UPDATED = "2026年12月6日"
EXIT_URL = "https://tenki.jp/"

SRC = {
    "dvPlus": ("内閣府：DV相談＋（電話 0120-279-889 は24時間受付、チャットは12時〜22時、チャットは10か国語。プラス相談箱は24時間受付。男性の相談にも対応し、毎週日曜15時〜21時は専用回線）",
               "https://soudanplus.jp/", "2026-12-06"),
    "dvNavi": ("内閣府男女共同参画局：DV相談について（DV相談ナビ #8008 は近くの都道府県の配偶者暴力相談支援センターにつながる。固定電話と同じ通話料、各相談機関の受付時間内。つながらない電話もある）",
               "https://www.gender.go.jp/policy/no_violence/dv_navi/index.html", "2026-12-06"),
    "center": ("内閣府男女共同参画局：配偶者暴力相談支援センター（相談や相談機関の紹介、カウンセリング、緊急時の安全の確保と一時保護、自立して生活するための情報提供、保護命令制度の利用の情報提供など。一覧は令和8年10月20日現在）",
               "https://www.gender.go.jp/policy/no_violence/e-vaw/soudankikan/01.html", "2026-12-06"),
    "centerList": ("内閣府男女共同参画局：配偶者暴力相談支援センターの一覧（PDF）",
                   "https://www.gender.go.jp/policy/no_violence/e-vaw/soudankikan/pdf/center.pdf", "2026-12-06"),
    "ouen": ("内閣府男女共同参画局 女性応援ポータルサイト：配偶者等からの暴力の被害者への支援（福祉事務所の女性相談支援員、都道府県の女性相談支援センター、必要に応じて子どもと一緒の一時保護）",
             "https://www.gender.go.jp/policy/sokushin/ouen/safe/dv/", "2026-12-06"),
    "dvShien": ("総務省：住民基本台帳事務におけるDV等支援措置（住民票の写し・戸籍の附票の写しの交付などを制限する。住民票または戸籍の附票のある市区町村に申出書を出す。原則として、はじめに警察・配偶者暴力相談支援センター・児童相談所などに相談する。期間は1年で、終わる1か月前から延長を申し出られる）",
                "https://www.soumu.go.jp/main_sosiki/jichi_gyousei/daityo/dv_shien.html", "2026-12-06"),
    "mynumber": ("内閣官房番号制度推進室・総務省大臣官房個人番号企画室 事務連絡（平成29年8月9日）：DV・虐待等被害者に係るマイナンバー制度における不開示措置の周知について（避難先の各行政機関等で個人番号を出して最初に手続をするときに、避難の状況を説明して不開示措置を申し出る。住民票を移しているかどうかに関わらない。本人が難しいときは支援する人から申し出られる。カードを置いてきたときは停止の連絡と必要に応じて再交付など。加害者を代理人にしているときは解除。完了までは不開示措置で対応できる）",
                 "https://www.mhlw.go.jp/content/12304250/001453114.pdf", "2026-12-06"),
    "mynaDial": ("デジタル庁：マイナンバー制度に関するお問合せ（マイナンバー総合フリーダイヤル 0120-95-0178。紛失・盗難によるカードの一時利用停止は24時間365日）",
                 "https://www.digital.go.jp/policies/mynumber_contact", "2026-12-06"),
    "kenpoFlag": ("厚生労働省保険局 事務連絡（令和6年11月25日、内閣府男女共同参画局の掲載）：DV等被害者への資格確認書の交付等について（加害者が医療機関やマイナポータルで被害者の情報を見るおそれがあるため、被害者本人等の申請で保険者が自己情報提供不可フラグ・不開示該当フラグを設定する。自己情報提供不可フラグではマイナ保険証で資格確認ができなくなり資格確認書を交付。交付方法・郵送先は本人と相談。新しい保険に入ってもフラグは自動では引き継がれない）",
                  "https://www.gender.go.jp/policy/no_violence/e-vaw/kanrentsuchi/pdf/10/251027_13.pdf", "2026-12-06"),
    "kenpoFlag2020": ("厚生労働省保険局 事務連絡（令和2年6月2日）：医療保険者等向け中間サーバー等における不開示該当フラグ等の機能改修について（避難先の住所・居所・勤務先・勤務地が加害者に特定されないようにする。避難先に住民票を移しているか、DV等支援措置の対象かは問わない。明らかに必要なときは申出がなくても設定の対象）",
                      "https://www.mhlw.go.jp/web/t_doc?dataId=00td0186&dataType=1&pageNo=1", "2026-12-06"),
    "iwata": ("磐田市：国保加入中のDV被害者の方へ（2025年11月7日更新。加入している保険者への届出が必要。市の国保で住民基本台帳事務の支援措置を受けている人は個別の届出は不要）",
              "https://www.city.iwata.shizuoka.jp/kurashi_tetsuzuki/kokuho_nenkin/kokuminkenkouhoken/1014095/1014187.html", "2026-12-06"),
    "hogoMeirei": ("内閣府：改正配偶者暴力防止法の施行について（2024年4月1日から。自由・名誉・財産に対する脅迫を受けた人も保護命令を申し立てられる。接近禁止命令は6か月から1年に。緊急時以外の連続した文書・SNS等の送信、GPSによる位置情報の無承諾取得も禁止の対象に）",
                   "https://www.cao.go.jp/press/new_wave/20240314.html", "2026-12-06"),
    "fuyo": ("厚生労働省 社会・援護局保護課：事務連絡「扶養義務履行が期待できない者の判断基準の留意点等について」（令和3年2月26日。夫の暴力から逃れてきた母子など、扶養を求めると自立を阻害する者は、夫婦・親子の間でも扶養照会を控える。関係先調査では、相手に調査の事実や居住地が伝わらないよう特に慎重に行う）",
             "https://www.mhlw.go.jp/content/000746078.pdf", "2026-12-06"),
    "houterasu": ("法テラス：DV等被害者法律相談援助（DV・ストーカー・児童虐待を受けている人や受けるおそれがある人に弁護士の法律相談。資力に関わらず利用できる。現金・預貯金が300万円以下なら無料、超えると60分未満5,500円・60分以上11,000円。犯罪被害者支援ダイヤル 0120-079714、IP電話 03-6745-5601、平日9時〜21時・土曜9時〜17時）",
                  "https://www.houterasu.or.jp/site/higaishashien/hanzaihigai-seido-2.html", "2026-12-06"),
    "kenpo": ("厚生労働省保険局国民健康保険課長通知（平成25年11月18日 保国発1118第1号、内閣府男女共同参画局の掲載）：配偶者からの暴力を受けた者の取扱い（被害者は、証明書を持って保険者に申し出ることで被扶養者から外れる。年金事務所への申請にも証明書を添付。証明書は暴力の事実を証明するものではない。被害者の申出があれば、医療費通知に被害者の受診を載せず、申出の送付先に送るなど）",
              "https://www.gender.go.jp/policy/no_violence/e-vaw/kanrentsuchi/pdf/03/r_57_1118.pdf", "2026-12-06"),
    "jifu": ("内閣府男女共同参画局：配偶者からの暴力防止にかかわる関連法令・制度の概要（児童扶養手当：平成24年8月から、父または母が裁判所からの保護命令を受けた児童も支給要件に）",
             "https://www.gender.go.jp/policy/no_violence/e-vaw/law/26.html", "2026-12-06"),
    "shugaku": ("文部科学省：配偶者からの暴力が原因で前住所地から移動してきた保護者と学齢児童生徒の就学手続について（住民基本台帳に記載がなくても、その市町村に住所があれば就学の手続きをとる。住民票を前の住所に残したまま区域外就学の方法もある。転学先や居住地の情報を知る人は必要最小限に）",
                "https://www.mext.go.jp/a_menu/shotou/shugaku/detail/1422249.htm", "2026-12-06"),
}

TITLE = "暴力から離れたあと、暮らしを立て直すとき"
DESC = ("夫・妻・パートナーなどの暴力から離れたあと（離れようとしているとき）に、住所を知られないための手続き（DV等支援措置）、お金と健康保険、"
        "保護命令と法律の相談、子どもの学校について、相談先と手続きの名前を、内閣府・総務省・法テラスなどの資料で確かめて案内します。")

CENTER_LIST = SRC["centerList"][1]

SAFETY = f"""<div class="notice" id="kinkyu">
<p class="notice-h">いま危ないとき</p>
<ul>
<li>暴力を受けている・相手が近くに来ている：<a href="tel:110">110番</a></li>
<li>けがをして、救急車が必要なとき：<a href="tel:119">119番</a></li>
<li>どうすればよいか相談したい：DV相談＋ <a href="tel:0120279889">0120-279-889</a>（無料、24時間）。男性の相談にも応じます（内閣府）。声を出せないときは、{a(SRC["dvPlus"][1], "DV相談＋のチャット・メール")}を使えます（チャットは12時〜22時）。</li>
<li>近くの相談窓口につながる DV相談ナビ <a href="tel:%238008">#8008</a>（相談できるのは、つながった窓口の受付時間内だけです。内閣府）。</li>
<li>死にたいほどつらいとき：よりそいホットライン <a href="tel:0120279338">0120-279-338</a>（24時間。福島県からは <a href="tel:0120279226">0120-279-226</a>、050で始まるIP電話からは <a href="tel:05036550279">050-3655-0279</a>）。</li>
</ul>
<p class="notice-h" id="nerubasho">今夜、泊まる場所がないとき</p>
<p>DV相談＋ か、近くの配偶者暴力相談支援センターに「今夜泊まる場所がありません」と伝えてください。必要なときは、子どもと一緒に一時保護を受けられることがあります（内閣府）。</p>
</div>"""

KONSEKI = """<div class="notice" id="konseki">
<p class="notice-h">このページを見ていることを知られたくないとき</p>
<ul>
<li>画面の下の「すぐ閉じる」を押すと、天気予報のページに移ります。このページを開いた記録（閲覧履歴）は消えません。</li>
<li>このページは、選んだことや入力したことを端末に保存しません。入力する欄もありません。</li>
<li>ただし、このページを開いたことは、ブラウザの閲覧履歴に残ります。場面を選ぶと、ページのアドレスの末尾（「#jusho」など）が変わり、その形でも履歴に残ることがあります。相手が見るかもしれない端末では、履歴を残さない機能（プライベートブラウズなど）を使うか、履歴からこのページを消してください（方法はブラウザによって違います）。</li>
<li>このページの電話番号を押してかけると、スマホの発信履歴に残ります。家族で同じ契約のときは、通話の明細に番号が載ることもあります。相手が見るかもしれないときは、かけたあとで発信履歴を消すか、ほかの電話を使うことも考えてください（当サイトの判断です）。</li>
<li>スマホの位置情報の共有や、相手が知っているアカウントのことは、相談の窓口で一緒に確かめてください（当サイトの判断です）。</li>
</ul>
</div>"""

CHOICES = [
    ("sodan", "これからのことを相談したい（住まい・お金・安全）", "配偶者暴力相談支援センターに相談する"),
    ("jusho", "住所を相手に知られたくない", "住民票の写し・マイナンバーの情報を相手に出させない手続き"),
    ("okane", "お金・健康保険が心配", "生活保護、健康保険の扶養と情報の扱い、ひとり親の手当"),
    ("houritsu", "保護命令・離婚など法律のこと", "法テラスの弁護士の相談（資力に関わらず）"),
    ("kodomo", "子どもの学校のこと", "住民票を移さずに通う方法もある"),
]

TOOL = (
    '<section id="tool" class="stack" aria-labelledby="tool-h">\n'
    '<h2 id="tool-h">困っていることを選ぶ</h2>\n'
    '<p class="small">一つ選ぶと、今日やることと、相談先で言える文が出ます。選んだ内容はどこにも送りません。保存もしません。</p>\n'
    '<ul class="links choices">'
    + "".join(f'<li class="tool"><a href="#{k}" data-pick="{k}">{t}</a><span class="small">{d}</span></li>' for k, t, d in CHOICES)
    + '</ul>\n'
    '<p class="small">どの手続きも、はじめに専門の相談先（配偶者暴力相談支援センターなど）に話しておくと進めやすくなります（当サイトの判断です）。被害のことをどこまで詳しく話すかは、あなたが決めてかまいません。手続きの窓口では「避難していて、相手に居場所を知られたくない」と伝えると、情報を守る扱いを相談できます（当サイトの判断です）。</p>\n'
    '<p class="btn-row" id="showAllRow" hidden><button type="button" class="btn" id="showAll">ほかの困りごとも見る</button></p>\n'
    '<p class="status small" id="status" role="status"></p>\n'
    '</section>'
)


def say(sid: str, label: str, text: str) -> str:
    """そのまま言える文。このページではコピーのボタンを置かない（クリップボードに文が残るため）。"""
    return f'<div class="say"><p class="say-h">{label}</p><p id="say_{sid}">{text}</p></div>'


SODAN = f"""<section class="situation stack" id="sodan" aria-labelledby="sodan-h" tabindex="-1">
<h2 id="sodan-h">これからのことを相談したい（住まい・お金・安全）</h2>
{today("配偶者暴力相談支援センターに電話する", [
    ("してくれること", "相談、カウンセリング、緊急のときの安全の確保と一時保護、自立して暮らすための情報、保護命令の使い方の情報などです（内閣府）。"),
    ("つながり方", "DV相談ナビ <a href=\"tel:%238008\">#8008</a> に電話すると、近くのセンターにつながります。相談できるのは、そのセンターの受付時間内です。つながらない電話もあります。そのときは、一覧から直接かけてください（内閣府）。"),
    ("ほかの窓口", "市区町村の福祉事務所の女性相談支援員や、都道府県の女性相談支援センターにも相談できます（内閣府）。"),
], act=f'<a class="btn primary" href="{e(CENTER_LIST)}" rel="noopener">配偶者暴力相談支援センターの一覧（内閣府）</a>')}
{say("sodan", "電話でそのまま言う文",
     "相手の暴力から離れて（離れようとして）います。これからの住まいとお金のことを相談したいです。")}
{nexts([
    ("住む場所がないとき", "<p>一時保護のほか、住まいを探す手伝いは<a href=\"{{up}}tatenaoshi/#sumai\">暮らしを立て直す（住まい）</a>にあります。家賃が払えないときは<a href=\"{{up}}yachin/\">家賃が払えない・滞納したとき</a>も見てください。</p>"),
])}
</section>"""

JUSHO = f"""<section class="situation stack" id="jusho" aria-labelledby="jusho-h" tabindex="-1">
<h2 id="jusho-h">住所を相手に知られたくない</h2>
{today("DV等支援措置を申し出る", [
    ("どんな手続きか", "相手などが、あなたの住民票の写しや戸籍の附票の写しを取ろうとしても、出さないようにする手続きです（総務省）。"),
    ("順番", "原則として、<b>はじめに</b>警察・配偶者暴力相談支援センター・児童相談所などに相談します。そのあと、<b>住民票がある市区町村</b>の窓口に申出書を出します。本籍地が別の市区町村のときは、戸籍の附票の写しを出さないよう、本籍地の市区町村にも申し出られます（総務省）。"),
    ("期間", "1年です。終わる1か月前から、延長を申し出られます（総務省）。"),
    ("マイナンバー・健康保険", "住民票の手続きとは別に、マイナンバーと健康保険の情報を相手に見せない扱いもあります。下の「続けて確かめること」を見てください。"),
])}
{say("jusho", "市区町村の窓口でそのまま言う文",
     "DV等支援措置を申し出たいです。〇〇（警察・相談センターなど）に相談済みです。マイナンバーの情報も、相手に見せない扱いにしてください。")}
{nexts([
    ("マイナンバーの情報", "<p>避難先で、マイナンバーを出して<b>最初に</b>手続きをするときに、避難していることを伝え、相手に情報を見せない扱い（不開示の措置）を申し出られます。住民票を移したかどうかには関わりません。自分で言いにくいときは、支えてくれている相談員などから申し出てもらえます（内閣官房・総務省の事務連絡）。</p>"),
    ("カードを置いてきた・相手を代理人にしているとき", "<p>マイナンバーカードを相手のもとに置いてきたときは、カードを止める連絡をします。マイナンバー総合フリーダイヤル <a href=\"tel:0120950178\">0120-95-0178</a>（止める受付は24時間。デジタル庁）。必要なときは、再交付などを受けます。マイナポータルで相手を代理人にしているときは、その設定を外します。終わるまでの間も、不開示の措置で守れます（内閣官房・総務省の事務連絡）。</p>"),
    ("健康保険の情報", "<p>健康保険の情報（住所など）を相手に見られない設定もあります。<a href=\"#okane\">お金・健康保険が心配</a>を見てください。</p>"),
    ("住民票を移すか迷うとき", "<p>住民票を移すかどうか、いつ移すかは、相談の窓口と一緒に決めてください（当サイトの判断です）。子どもの学校は、住民票を移さずに通う方法もあります（<a href=\"#kodomo\">子どもの学校のこと</a>）。</p>"),
])}
</section>"""

OKANE = f"""<section class="situation stack" id="okane" aria-labelledby="okane-h" tabindex="-1">
<h2 id="okane-h">お金・健康保険が心配</h2>
{today("相談の窓口で、使える制度を聞く", [
    ("今の生活費", "生活保護は、本人が申請できます。被害のことをどこまで詳しく話すかは、あなたが決めてかまいません。ただ、相手に連絡や問い合わせをされると危ないことと、今いる場所を知られたくないことは、申請のときに伝えてください。暴力から逃れてきた人の相手には、夫婦の間でも問い合わせ（扶養照会）を控える取り扱いで、伝えたことをもとに判断されます（厚生労働省 事務連絡）。申請の仕方と、親族に知られたくないときのことは<a href=\"{{up}}seikatsuhogo/#shinzoku\">生活保護を申請したいとき</a>にあります。"),
    ("健康保険・年金", "相手の健康保険の扶養に入っているときは、配偶者暴力相談支援センターなどが出す証明書を持って保険者に申し出ると、扶養から外れられます。年金事務所への申請にも、この証明書を付けます（厚生労働省の通知）。"),
    ("子どもがいるとき", "父または母が裁判所から保護命令を受けた子どもも、児童扶養手当（ひとり親の手当）の対象です（内閣府）。手当のことは<a href=\"{{up}}kosodate/\">子育て中・ひとり親のとき</a>にあります。"),
])}
{say("okane", "窓口でそのまま言う文",
     "相手から離れて暮らしています。相手に居場所を知られたくありません。生活費と健康保険のことで、使える制度と、書類の送り先を相談したいです。")}
<p class="small">証明書は、暴力があったことを証明するものではなく、保護したこと（相談を受けたこと）を示すものです（厚生労働省の通知）。もらえるかどうかは、窓口で聞いてください。</p>
{nexts([
    ("健康保険の情報を相手に見られないようにする", "<p>相手がマイナポータルや医療機関で、あなたの健康保険の情報を見て居場所を知るおそれがあるときは、加入している健康保険（協会けんぽ・健康保険組合・市区町村の国民健康保険など）に申請すると、情報を見せない設定をしてもらえます。住民票を移したかどうかや、住民票の支援措置を受けているかどうかに関わらず使えます（厚生労働省の事務連絡）。</p>"),
    ("設定したあと", "<p>設定の内容によっては、マイナ保険証が使えなくなり、代わりに資格確認書が出ます。資格確認書をどこに送るかは、本人と相談して決めることになっています。新しい健康保険に入ったときは、設定が自動では引き継がれないので、新しい保険にも伝えてください（厚生労働省の事務連絡）。</p>"),
    ("医療費のお知らせ", "<p>扶養から外れる前に相手の健康保険で受診すると、相手に届く医療費のお知らせ（医療費通知）に、病院の名前が載ることがあります。加入している健康保険に申し出ると、相手宛ての通知にはあなたの受診を載せず、あなたが決めた送り先に送るなどの扱いを求められます（厚生労働省の通知）。</p>"),
    ("申請が要るかどうか", "<p>住民票の支援措置を受けている人は、市区町村の国民健康保険への届出が要らない例もあります（磐田市）。すでに済んでいるかどうかは、手続きのときに窓口で確かめてください。ほかの通知の送り先も、一緒に確かめておくと安心です（当サイトの判断です）。</p>"),
])}
</section>"""

HOURITSU = f"""<section class="situation stack" id="houritsu" aria-labelledby="houritsu-h" tabindex="-1">
<h2 id="houritsu-h">保護命令・離婚など法律のこと</h2>
{today("法テラスの犯罪被害者支援ダイヤルに電話する", [
    ("電話", "<a href=\"tel:0120079714\">0120-079714</a>。IP電話からは <a href=\"tel:0367455601\">03-6745-5601</a>。平日9時〜21時、土曜9時〜17時（法テラス）。"),
    ("してくれること", "DV・ストーカー・児童虐待を受けている人、受けるおそれがある人に、弁護士の法律相談をします。<b>資力に関わらず</b>使えます（法テラス）。"),
    ("費用", "自由に使える現金・預貯金が300万円以下なら無料です。超えるときは、60分未満5,500円、60分以上11,000円です（法テラス）。"),
], act='<a class="btn primary" href="tel:0120079714">法テラスに電話する（0120-079714）</a>')}
{say("houritsu", "電話でそのまま言う文",
     "配偶者（パートナー）の暴力のことで、弁護士に相談したいです。保護命令や離婚のことを聞きたいです。")}
{nexts([
    ("保護命令とは", "<p>相手が近づくことや、電話・SNSなどで連絡することを、裁判所が禁じる命令です。2024年4月から、自由・名誉・財産に対する脅迫を受けた人も申し立てられるようになり、近づくことを禁じる期間は1年になりました。続けて文書やSNSを送ること、GPSで勝手に居場所を取ることも禁止の対象です（内閣府）。申し立ての準備は、相談センターや弁護士と一緒に進めてください（当サイトの判断です）。</p>"),
])}
</section>"""

KODOMO = f"""<section class="situation stack" id="kodomo" aria-labelledby="kodomo-h" tabindex="-1">
<h2 id="kodomo-h">子どもの学校のこと</h2>
{today("今住んでいる市区町村の教育委員会に相談する", [
    ("住民票を移していないとき", "住民票がなくても、その市区町村に住んでいれば、学校に通う手続きがとられます。住民票を前の住所に残したまま、今の地域の学校に通う方法（区域外就学）もあります（文部科学省）。"),
    ("相手に知られないために", "国は、転校先や住んでいる場所を知る人を、必要な人だけにするよう求めています（文部科学省）。心配なことは、手続きのときに伝えてください。"),
])}
{say("kodomo", "教育委員会でそのまま言う文",
     "配偶者の暴力から避難していて、子どもを今の地域の学校に通わせたいです。相手に転校先を知られたくありません。")}
</section>"""

COMMON = """<h2 id="denwa">話すのがつらいとき・電話が難しいとき</h2>
<ul>
<li>DV相談＋ は、チャットでも相談できます（12時〜22時）。文字で送る「プラス相談箱」は24時間受け付けています。男性の相談は、毎週日曜15時〜21時に専用の回線でも受け付けます（内閣府 DV相談＋）。</li>
<li>何から話せばよいか分からなくても、「どうしたらいいか分からない」と言えば十分です。</li>
<li>信頼できる人に、隣にいてもらってかまいません。<a href="{up}sasaeru/">支える人へ</a>のページもあります。</li>
</ul>

<p class="small">このページは、専門家の監修を受けたものではありません。内閣府・総務省・厚生労働省・文部科学省・法テラスの資料を読んで、運営者がまとめたものです。あなたの安全のことは、専門の相談先と一緒に決めてください。</p>
"""

BODY = "\n".join([
    "<p>暴力から離れたあとの暮らしを立て直すための、相談先と手続きの名前をまとめました。あなたは悪くありません。一つずつで大丈夫です。</p>",
    KONSEKI, TOOL, SODAN, JUSHO, OKANE, HOURITSU, KODOMO, COMMON,
])

EXIT_SCRIPT = f"""
  // ページ内のリンク（#…）は、履歴を増やさずに移る。増えると「すぐ閉じる」で置き換わるのは最後の1件だけになり、
  // 「戻る」でこのページに戻れてしまう（2026-12-06 内部レビュー C-01）。ほかの処理が止めたクリックと、新しいタブで開く操作には触れない。
  document.addEventListener("click", function (ev) {{
    if (ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    var a = ev.target.closest && ev.target.closest('a[href^="#"]');
    if (!a || !history.replaceState) return;
    var id = decodeURIComponent(a.getAttribute("href").slice(1));
    var t = id ? document.getElementById(id) : null;
    if (!t) return;
    ev.preventDefault();
    history.replaceState(history.state, "", "#" + id);
    for (var p = t; p; p = p.parentElement) {{ if (p.tagName === "DETAILS") p.open = true; }}
    if (!t.hasAttribute("tabindex") && !/^(A|BUTTON|INPUT|SELECT|TEXTAREA|SUMMARY)$/.test(t.tagName)) t.setAttribute("tabindex", "-1");
    t.scrollIntoView({{ block: "start" }});
    try {{ t.focus({{ preventScroll: true }}); }} catch (e) {{}}
  }});
  // すぐ閉じる：今のページの履歴を置き換えて天気予報のページへ移る（戻るボタンでこのページに戻りにくくする）。
  // 閲覧履歴そのものは消せないので、説明（#konseki）では消えると言わない。失敗しても、リンクとして必ず移る。
  var qe = document.getElementById("quickExit");
  if (qe) qe.addEventListener("click", function (ev) {{
    try {{ ev.preventDefault(); document.body.innerHTML = ""; window.location.replace("{EXIT_URL}"); }}
    catch (err) {{ window.location.href = "{EXIT_URL}"; }}
  }});
"""
SCRIPT = _SCRIPT.replace("__SEIKATSUHI_TEST__", "__HANARETE_TEST__").replace("})();\n</script>", EXIT_SCRIPT + "})();\n</script>")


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
<meta name="referrer" content="no-referrer">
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
<body class="has-exit-dock">
<a class="skip" href="#main">本文へ</a>
<div class="page">
<div class="brandrow topbar">{LOGO}<span class="brandname"><a class="brand" href="{up}">くらしの助け舟</a><span class="tag">暴力から離れたあと</span></span><!--site-menu--></div>
<header class="hero hero-sub">
 <nav class="crumbs" aria-label="現在の場所"><a href="{up}">トップ</a><span aria-hidden="true">/</span><span aria-current="page">暴力から離れたあと</span></nav>
 <h1>暴力から離れたあと、<br>暮らしを<br>立て直すとき</h1>
 <p class="lead">住所を知られないための手続き、お金と健康保険、法律の相談、子どもの学校。相談先と手続きの名前を案内します。</p>
</header>
<nav class="jumps-wrap" aria-label="このページの近道"><a class="urgent-jump" href="#kinkyu">いま危ないとき・今夜の泊まる場所 ↓</a><div class="btn-row jumps"><a class="btn primary" href="#tool-h">場面を選ぶ ↓</a><a class="btn" href="#konseki">知られたくないとき ↓</a></div></nav>
{SAFETY.replace("{up}", up)}
<main id="main" class="prose">
{BODY.replace("{{up}}", up).replace("{up}", up)}
<div class="guide-end"><p>必要なところから、一つずつ。</p><a class="btn" href="#tool-h">場面を選び直す</a></div>
</main>
<footer class="foot">
 <p>このページは「くらしの助け舟」の案内です（{UPDATED}作成）。制度の内容は、下の出典で確かめたものです。制度や受付時間は変わることがあります。手続きの前に、必ず窓口で確かめてください。</p>
 <p>このページは無償で提供しています。利用する人からお金を受け取ることはなく、書類を代わりに作ることもしません。</p>
 <p><a href="{up}unei.html">運営者と連絡先</a> ・ <a href="{up}seikatsuhogo/">生活保護を申請したいとき</a> ・ <a href="{up}kosodate/">子育て中・ひとり親のとき</a> ・ <a href="{up}">トップ（くらしの助け舟）</a> ・ <a href="{up}news.html">支援の新着の一覧</a></p>
 <details><summary>出典と確認日</summary><ul class="srcs">{src_items}</ul></details>
</footer>
</div>
<div class="exit-dock"><a class="exit-btn" id="quickExit" href="{EXIT_URL}" rel="noreferrer" aria-describedby="konseki">すぐ閉じる</a></div>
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
