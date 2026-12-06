"""障害のある人が仕事や暮らしに困ったときのページを作る（2026-12-06、立て直しの流れの抜け #7。docs/flow-gaps-20261206.md）。

出力：pages/shogai/index.html
文章はこのファイルの中にある。直すときはここを直して python scripts/make_shogai.py を実行し、pages/shogai/ もいっしょに保存する。
テスト TestShogai が一致を確かめる。

誰が・何をしに来るか（docs/design-standard.md の工程1）：
  障害や難病のある人（手帳がない人も）、またはその家族が、生活費や仕事、日々の暮らしの手伝いのことで困り、
  どこに何を頼めるかを知りたい。

決まり（根拠表は docs/shogai.md）
- /byouki/ と重ねない：障害年金は /byouki/#nagaku、医療費（自立支援医療）は /byouki/#iryouhi、
  生活費は /seikatsuhi/・/seikatsuhogo/ へつなぎ、ここでは書き直さない。
- 手帳の等級やサービスを使えるかどうかを判断しない。決めるのは市区町村（と医師）。
- 働くことを条件にしない。働く支援は「働きたいとき」の選択肢の一つとして置く。
- ページを開いただけで外のサーバーに接続するものを入れない。選んだ内容はどこにも送らず、保存もしない。
"""
from __future__ import annotations

from pathlib import Path
from quick_exit import add_note, with_exit

from make_shitsugyo import LOGO, say
from make_seikatsuhi import SCRIPT as _SCRIPT, a, e, nexts, today

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "pages" / "shogai"
BASE = "https://tako430ox-eng.github.io/shien-news/"
PATH = "shogai/"
UPDATED = "2026年12月6日"

SRC = {
    "yorisoiChat": ("よりそいホットライン（社会的包摂サポートセンター）：チャット相談（リアルタイムのチャット相談は毎日16時〜22時。始めるときの入力欄はニックネーム・性別・年代・居住地で、どれも任意。電話番号の欄はなく、電話番号などを入力しないよう注意書きがある）",
                    "https://comarigoto.jp/", "2026-12-06"),
    "yorisoiFax": ("社会的包摂サポートセンター：よりそいホットライン（電話・FAX・チャットやSNSによる相談に対応。FAX 0120-773-776、福島県からは 0120-375-727）",
                   "https://www.since2011.net/yorisoi/", "2026-12-06"),
    "sumakoma": ("すまこま。（主催：厚生労働省）：初めての方へ（生活費などの困りごとの相談、窓口へのつなぎ・つなぎ直し、メール相談は24時間送れる）",
                 "https://sumakoma.mhlw.go.jp/first-time_users/", "2026-12-02"),
    "techou": ("厚生労働省：障害者手帳について（身体障害者手帳・療育手帳・精神障害者保健福祉手帳の3種類。身体は都道府県知事・指定都市市長・中核市市長が指定する医師の診断書・意見書と写真を用意して福祉事務所か市役所で申請し、障害の認定・交付は都道府県・指定都市・中核市。療育は児童相談所又は知的障害者更生相談所の判定、手続きは市町村の担当窓口に問い合わせ。精神は市町村の担当窓口を経て申請、1級〜3級。事業者の料金の割引など）",
               "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/shougaishahukushi/techou.html", "2026-12-06"),
    "nanbyou": ("厚生労働省：障害福祉サービス等の対象となる難病が369疾病から376疾病へ（令和7年4月1日から。障害者手帳がなくても、必要と認められた支援が受けられる。医師の診断書など疾病名の分かる書類を持って、市区町村の担当窓口に申請）",
                "https://www.mhlw.go.jp/content/001398603.pdf", "2026-12-06"),
    "soudan": ("厚生労働省：相談支援（障害者相談支援事業は、障害のある人などからの福祉の様々な問題の相談に応じ、情報の提供、サービスの利用の支援などを行う。窓口は市町村か、市町村が委託した事業者。最寄りの市町村窓口に問い合わせ。計画相談支援はサービス等利用計画の作成と見直し）",
               "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/shougaishahukushi/service/soudan_shien.html", "2026-12-06"),
    "naiyou": ("厚生労働省：障害福祉サービスについて（居宅介護、自立生活援助、共同生活援助（グループホーム）、就労移行支援、就労継続支援A型・B型、就労定着支援などの内容）",
               "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/shougaishahukushi/service/naiyou.html", "2026-12-06"),
    "riyou": ("厚生労働省：サービスの利用手続き（相談・申し込み → 利用申請 → サービス等利用計画案 → 支給決定（市町村））",
              "https://www.mhlw.go.jp/bunya/shougaihoken/service/riyou.html", "2026-12-06"),
    "hutan": ("厚生労働省：障害者の利用者負担（負担上限月額：生活保護受給世帯 0円、市町村民税非課税世帯 0円、課税世帯で所得割16万円未満 9,300円（入所施設利用者（20歳以上）・グループホーム利用者を除く）、それ以外 37,200円。18歳以上の世帯の範囲は本人とその配偶者（施設に入所する18、19歳を除く。障害児と施設に入所する18、19歳は保護者の属する住民基本台帳での世帯）。入所施設の食費・光熱水費は実費負担で、低所得者には補足給付。通所施設の食費、グループホームの家賃も利用者の負担で、所得の低い人には軽くする措置・補足給付）",
              "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/shougaishahukushi/service/hutan1.html", "2026-12-06"),
    "shuroukei": ("厚生労働省：就労系障害福祉サービスの概要（就労移行支援は標準24か月、A型は雇用契約に基づく就労で最低賃金を含む労働関係法令の適用あり、B型は雇用契約を結ばない、就労定着支援は3年間、就労選択支援は令和7年10月から。令和7年10月から、B型は就労選択支援により就労面の課題等の把握が行われている者が対象。就労選択支援の支給決定期間は原則1か月。近隣に就労選択支援事業所がない等の場合は就労移行支援事業者等）",
                  "https://www.mhlw.go.jp/content/12200000/001737834.pdf", "2026-12-06"),
    "shuroushien": ("厚生労働省：障害者の就労支援（就労系障害福祉サービスは就労選択支援・就労移行支援・就労継続支援A型・B型・就労定着支援の5種類）",
                    "https://www.mhlw.go.jp/stf/newpage_40524.html", "2026-12-06"),
    "nakapotsu": ("厚生労働省：障害者就業・生活支援センターについて（身近な地域で就業面と生活面の一体的な支援。令和8年4月1日現在 全国340センター。センターの一覧（Excel）あり）",
                  "https://www.mhlw.go.jp/stf/newpage_18012.html", "2026-12-06"),
    "nakapotsuTokyo": ("東京労働局：障害者就業・生活支援センターについて（就職に向けた準備支援、就職活動の支援、職場定着の支援。日常生活・地域生活に関する助言（住居、年金、余暇活動など））",
                       "https://jsite.mhlw.go.jp/tokyo-roudoukyoku/hourei_seido_tetsuzuki/shokugyou_shoukai/0720.html", "2026-12-06"),
    "jeedList": ("高齢・障害・求職者雇用支援機構：地域障害者職業センター（各都道府県。障害のある人への専門的な職業リハビリテーション）",
                 "https://www.jeed.go.jp/location/chiiki/index.html", "2026-12-06"),
    "jeedTokyo": ("高齢・障害・求職者雇用支援機構：東京障害者職業センター 障害のある方へのサービス（職業評価・職業相談、職業準備支援（費用は無料、工賃・交通費の支給はない）、ジョブコーチ、うつ病などで休職中の人のリワーク支援）",
                  "https://www.jeed.go.jp/location/chiiki/tokyo/13_tokyo_service1.html", "2026-12-06"),
    "hwList": ("厚生労働省：ハローワーク（全国のハローワークの所在案内。都道府県から探す）",
               "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/koyou_roudou/koyou/hellowork.html", "2026-12-06"),
    "hwShougai": ("ハローワーク：障害のある求職者のみなさまへ（身体・知的・精神・発達障害、高次脳機能障害、難病などで、長く職業生活に相当の制限を受ける人が対象。手帳の有無は問わない。専門の担当者が相談に応じる）",
                  "https://www.hellowork.mhlw.go.jp/doc/sy_le_guide.pdf", "2026-12-06"),
    "gyakutai": ("厚生労働省：虐待を受けたと思われる障害者を発見した場合の通報が義務付けられます（平成24年10月1日施行。市町村障害者虐待防止センター・都道府県障害者権利擁護センター。虐待を受けた障害者本人からの届出の窓口。養護者・障害者福祉施設従事者等・使用者による虐待）",
                 "https://www.mhlw.go.jp/stf/houdou/2r9852000002kpq2.html", "2026-12-06"),
    "net119": ("総務省消防庁：NET119緊急通報システム（音声による119番通報が困難な聴覚・言語機能障害者が円滑に消防へ通報できる。利用には事前登録が必要で、申請方法はお住まいの地域を管轄する消防本部に問い合わせる。令和8年4月1日現在、719本部中677本部が導入済み）",
               "https://www.fdma.go.jp/mission/enrichment/kyukyumusen_kinkyutuhou/net119.html", "2026-12-06"),
    "app110": ("警察庁：令和7年版警察白書（聴覚障害者等、音声による110番通報が困難な方が、スマートフォン等を利用して、文字や画像で警察に通報できる「110番アプリシステム」を各都道府県警察で運用）",
               "https://www.npa.go.jp/hakusyo/r07/honbun/html/bb2232000.html", "2026-12-06"),
    "fukushiList": ("厚生労働省：福祉事務所（全国の一覧）",
                    "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/seikatsuhogo/fukusijimusyo/index.html", "2026-11-25"),
}

TITLE = "障害や難病があって、仕事や暮らしに困ったとき"
DESC = ("障害や難病のある人（手帳がない人も）が、どこに相談するか、障害者手帳、障害のある人の仕事探しと働く場、家事や一人暮らしの手伝い、"
        "サービスの利用料の上限（市町村民税が非課税の世帯は0円。食費や家賃などは別）を、厚生労働省などの資料で確かめて案内します。障害年金と医療費は「病気やけがで働けないとき」につなぎます。")

NAKAPOTSU = SRC["nakapotsu"][1]
HWLIST = SRC["hwList"][1]
JEED = SRC["jeedList"][1]
FUKUSHI = SRC["fukushiList"][1]

SAFETY = f"""<div class="notice" id="kinkyu">
<p class="notice-h" id="nerubasho">今夜寝る場所がない・今日の食べ物やお金がないとき</p>
<p>お住まいの地域の<b>福祉事務所</b>に電話して、「今夜泊まる場所がありません」「今日の食べ物とお金がありません」と伝えてください。{a(FUKUSHI, "福祉事務所の一覧（厚生労働省）")}。伝える文と、役所が閉まっている時間の相談先は、<a href="{{up}}seikatsuhi/#nerubasho">今夜寝る場所がないときの案内</a>と<a href="{{up}}seikatsuhi/#shokuhi">今日・明日の食べ物やお金がないときの案内</a>にあります。</p>
<p class="notice-h">命の危険があるとき</p>
<ul>
<li>暴力などの危険が迫り、警察にすぐ来てほしいとき：<a href="tel:110">110番</a></li>
<li>けがや急病で、救急車が必要なとき：<a href="tel:119">119番</a></li>
<li>死にたいほどつらいとき・話を聞いてほしいとき：よりそいホットライン <a href="tel:0120279338">0120-279-338</a>（24時間。福島県からは <a href="tel:0120279226">0120-279-226</a>、050で始まるIP電話からは <a href="tel:05036550279">050-3655-0279</a>）。声を出せないときは<a href="https://www.mhlw.go.jp/mamorouyokokoro/soudan/sns/" rel="noopener">SNS・チャットの相談窓口</a>もあります（まもろうよ こころ・厚生労働省）。</li>
<li>声で110番・119番をかけるのが難しいとき：文字や画像で警察に通報できる「110番アプリシステム」があります（警察庁）。119番は、文字で消防に通報できる「Net119緊急通報システム」があり、<b>前もって登録が必要</b>です。登録のしかたは、住んでいる地域の消防本部に問い合わせてください（総務省消防庁）。</li>
<li>家族・施設の職員・勤め先などから暴力やひどい扱いを受けているとき：市区町村の<b>障害者虐待防止センター</b>（障害福祉の窓口）に、本人から届け出ることができます（厚生労働省）。夫・妻・パートナーからの暴力は DV相談＋ <a href="tel:0120279889">0120-279-889</a>（24時間。内閣府）。</li>
</ul>
</div>"""
SAFETY = add_note(SAFETY)

CHOICES = [
    ("madoguchi", "どこに相談すればよいか分からない", "市区町村の障害福祉の窓口に相談する"),
    ("techou", "障害者手帳を取りたい・何に使えるか知りたい", "手帳の種類と申請の窓口"),
    ("hataraku", "障害があっても働きたい・働き続けたい", "仕事探しの専門窓口と、働く場のサービス"),
    ("kurashi", "家事や一人暮らしの手伝いがほしい", "暮らしの手伝いのサービスと、利用料の上限"),
    ("okane", "収入が足りない・障害年金のことを知りたい", "障害年金、医療費、生活費のページへ"),
]

TOOL = (
    '<section id="tool" class="stack" aria-labelledby="tool-h">\n'
    '<h2 id="tool-h">困っていることを選ぶ</h2>\n'
    '<p class="small">一つ選ぶと、今日やることと、窓口でそのまま言える文が出ます。選んだ内容はどこにも送りません。保存もしません。</p>\n'
    '<ul class="links choices">'
    + "".join(f'<li class="tool"><a href="#{k}" data-pick="{k}">{t}</a><span class="small">{d}</span></li>' for k, t, d in CHOICES)
    + '</ul>\n'
    '<p class="small">障害者手帳がなくても、使える支援があります（難病の人の障害福祉サービス、ハローワークの専門の窓口など）。当てはまるかどうかは、窓口が決めます。</p>\n'
    '<p><a href="#denwa">電話や外出が難しいときの相談の始め方 ↓</a></p>\n'
    '<p class="btn-row" id="showAllRow" hidden><button type="button" class="btn" id="showAll">ほかの困りごとも見る</button></p>\n'
    '<p class="status small" id="status" role="status"></p>\n'
    '</section>'
)

MADOGUCHI = f"""<section class="situation stack" id="madoguchi" aria-labelledby="madoguchi-h" tabindex="-1">
<h2 id="madoguchi-h">どこに相談すればよいか分からない</h2>
{today("市区町村の障害福祉の窓口に電話する", [
    ("相談先", "お住まいの市区町村の<b>障害福祉の担当窓口</b>。市区町村は、障害のある人や家族からの相談に応じ、情報の提供やサービスを使うための手伝いをします。市区町村が委託した相談支援事業所が受けることもあります（厚生労働省）。"),
    ("相談の費用", "費用が心配なときは、最初に聞いてかまいません。"),
    ("手帳", "手帳がなくても相談できます（当サイトの判断です）。難病の人は、手帳がなくても障害福祉サービスを使える場合があります（厚生労働省）。"),
], aux="担当の窓口が分からないときは、役所の代表番号に電話して「障害福祉の担当につないでください」と伝えてください（当サイトの判断です）。")}
{say("madoguchi", "窓口でそのまま言う文",
     "障害（病気）があって、生活や仕事のことで困っています。使える支援と、相談できるところを教えてください。障害者手帳は持っていません（持っています）。")}
{nexts([
    ("何から話せばよいか分からないとき", "<p>困っていることを、一つだけ言えば十分です。例：「家事ができなくなった」「仕事が続かない」「お金が足りない」。窓口の人が、ほかに使えるものを一緒に探します（当サイトの判断です）。</p>"),
    ("生活費や仕事を失ったことも重なっているとき", "<p>生活の困りごとの窓口（自立相談支援機関）と並行して相談できます。<a href=\"{up}seikatsuhi/\">生活費が足りないとき</a>・<a href=\"{up}shitsugyo/\">仕事を失った・辞めたとき</a>を見てください。</p>"),
])}
</section>"""

TECHOU = f"""<section class="situation stack" id="techou" aria-labelledby="techou-h" tabindex="-1">
<h2 id="techou-h">障害者手帳を取りたい・何に使えるか知りたい</h2>
{today("市区町村の障害福祉の窓口で、手帳の申請の仕方を聞く", [
    ("手帳の種類", "身体障害者手帳、療育手帳（知的障害）、精神障害者保健福祉手帳の3つです（厚生労働省）。"),
    ("申請の窓口", "身体障害者手帳は、都道府県知事・指定都市市長・中核市市長が指定した医師の診断書・意見書と写真を用意して、福祉事務所か市役所で申請します。どの医師でも書けるわけではないので、<b>診断書を頼む前に</b>、市区町村の窓口で診断書の用紙と、書いてもらえる医師を聞いてください（厚生労働省）。精神障害者保健福祉手帳は、市町村の担当窓口を通して申請します。療育手帳は、市町村の担当窓口に問い合わせます（厚生労働省）。"),
    ("使えること", "障害福祉のいろいろな支援のほか、自治体や事業者が独自に用意しているサービス、鉄道・高速道路・NHK受信料などの割引や免除があります（厚生労働省）。中身は地域や事業者で違います。"),
], aux="手帳を取るかどうかは、本人が決めます。身体障害者手帳の障害の認定は都道府県・指定都市・中核市が、療育手帳の判定は児童相談所か知的障害者更生相談所が行います。精神障害者保健福祉手帳は、都道府県・指定都市に申請し、等級は病気の状態と暮らしの難しさの両方から判断されます（厚生労働省）。")}
{say("techou", "窓口でそのまま言う文",
     "障害者手帳の申請を考えています。私の場合に必要な書類と、手続きの流れを教えてください。")}
{nexts([
    ("手帳がない・取れるか分からないとき", "<p>難病のある人は、障害者手帳がなくても、必要と認められた障害福祉サービスを使えます。対象の病気は令和7年4月1日から376になりました。病名の分かる医師の診断書などを持って、市区町村の担当窓口に申請します（厚生労働省）。ハローワークの障害のある人の窓口も、手帳の有無を問いません（ハローワーク）。</p>"),
    ("心の病気で通院が続いているとき", "<p>通院の医療費を軽くする制度（自立支援医療）があります。<a href=\"{up}byouki/#iryouhi\">病気やけがで働けないとき（医療費）</a>を見てください。</p>"),
])}
</section>"""

HATARAKU = f"""<section class="situation stack" id="hataraku" aria-labelledby="hataraku-h" tabindex="-1">
<h2 id="hataraku-h">障害があっても働きたい・働き続けたい</h2>
{today("ハローワークの、障害のある人の専門の窓口に相談する", [
    ("相談できる人", "身体・知的・精神・発達障害、高次脳機能障害、難病などで、長く仕事に制限がある人。<b>障害者手帳の有無は問いません</b>。専門の担当者が相談に応じます（ハローワーク）。"),
    ("生活のことも一緒に", "仕事と生活の両方の支えがほしいときは、<b>障害者就業・生活支援センター</b>（全国340か所、令和8年4月1日現在）があります。仕事の準備や職場に慣れるまでの手伝いと、住まい・年金など暮らしの助言を一緒に受けられます（厚生労働省・東京労働局）。"),
], act=f'<a class="btn primary" href="{e(HWLIST)}" rel="noopener">近くのハローワークを探す（都道府県から）</a>',
   aux=f"仕事と生活の両方の支えがほしいときは、{a(NAKAPOTSU, '障害者就業・生活支援センターの一覧（厚生労働省）')}から近くのセンターを探せます。")}
{say("hataraku", "窓口でそのまま言う文",
     "障害（病気）があり、体調に合わせて働ける仕事を探したいです。専門の窓口で相談できますか。")}
{nexts([
    ("自分に合う仕事や働き方を確かめたいとき", f"<p>各都道府県の<b>地域障害者職業センター</b>で、職業の相談や、働く力を確かめる評価、就職の準備の訓練、職場にジョブコーチが来る支援を受けられます。うつ病などで休職中の人が職場に戻るための支援（リワーク）もあります。東京のセンターでは、準備の訓練の費用は無料で、交通費などは出ません（高齢・障害・求職者雇用支援機構）。{a(JEED, '地域障害者職業センターの一覧')}</p>"),
    ("すぐに会社で働くのが難しいとき", "<p>障害福祉サービスに、働く場や訓練があります（厚生労働省）。</p><ul>"
     "<li><b>就労移行支援</b>：会社で働くための訓練。標準の期間は24か月です。</li>"
     "<li><b>就労継続支援A型</b>：雇用契約を結んで働きます。最低賃金などの法律が当てはまります。</li>"
     "<li><b>就労継続支援B型</b>：雇用契約を結ばずに、体調に合わせて作業をします。令和7年10月から、B型を新しく使う人は、原則として先に<b>就労選択支援</b>（自分に合う働き方を一緒に考えるサービス。原則1か月）を使います。近くに就労選択支援の事業所がないときなどは、別の扱いがあります。当てはまるかは市区町村に聞いてください（厚生労働省）。</li>"
     "<li><b>就労定着支援</b>：会社で働き始めたあと、続けられるように支えます（3年間）。</li></ul>"
     "<p>使うには、市区町村に申請します。利用料には月の上限があります（<a href=\"#kurashi\">家事や一人暮らしの手伝いがほしい</a>の「利用料」を見てください）。</p>"),
    ("今は働けない・休みたいとき", "<p>働くことは、支援を受ける条件ではありません。休みながら相談を続けられます。<a href=\"{up}tatenaoshi/#yasumu\">休みながら相談を続けたいとき</a>を見てください。</p>"),
    ("仕事探し全体の進め方", "<p><a href=\"{up}shigoto/\">仕事を探す・学び直す</a>にあります。</p>"),
])}
</section>"""

KURASHI = f"""<section class="situation stack" id="kurashi" aria-labelledby="kurashi-h" tabindex="-1">
<h2 id="kurashi-h">家事や一人暮らしの手伝いがほしい</h2>
{today("市区町村に、障害福祉サービスを使いたいと相談する", [
    ("使えるサービスの例", "家に来て入浴・食事・家事などを手伝う<b>居宅介護</b>、一人暮らしの人を定期的に訪ねて相談に乗る<b>自立生活援助</b>、支えを受けながら共同で暮らす<b>グループホーム</b>などがあります（厚生労働省）。"),
    ("流れ", "市区町村や相談支援事業所に相談・申し込み → 利用の申請 → サービスの計画（サービス等利用計画）の案を出す → 市区町村が使えるサービスを決めます（厚生労働省）。"),
    ("利用料", "月の上限があります。<b>生活保護を受けている世帯と、市町村民税が非課税の世帯は0円</b>です。課税世帯で所得割16万円未満は9,300円、それ以外は37,200円です。18歳以上の人の「世帯」は、本人と配偶者だけで数えます。ただし、<b>施設に入所する18歳・19歳</b>は、保護者の住民票の世帯で数えます（厚生労働省）。"),
], aux="20歳以上で入所施設を使う人と、グループホームを使う人は、課税世帯なら9,300円の区分から外れ、37,200円の区分になります（厚生労働省）。この上限はサービスの利用料のことで、入所施設や通所の食費・光熱水費などは別にかかります。グループホームの家賃も別です（所得の低い人には軽くする仕組みがあります。厚生労働省）。")}
{say("kurashi", "窓口でそのまま言う文",
     "障害（病気）があって、家事や身の回りのことが一人では難しくなっています。障害福祉サービスを使えるか、相談したいです。")}
{nexts([
    ("親と同居していても", "<p>18歳以上の人の利用料の「世帯」は、本人と配偶者だけです。親の収入は数えません（厚生労働省）。ただし、施設に入所する18歳・19歳は例外で、保護者の住民票の世帯で数えます（厚生労働省）。</p>"),
    ("65歳以上の人", "<p>介護保険のサービスと重なるときの扱いがあります。地域包括支援センターにも相談できます。<a href=\"{up}korei/\">年金だけでは暮らせないとき</a>を見てください。</p>"),
    ("住まいを探すとき", "<p>家を借りるときの手伝いは、<a href=\"{up}tatenaoshi/#sumai\">暮らしを立て直す（住まい）</a>にあります。</p>"),
])}
</section>"""

OKANE = f"""<section class="situation stack" id="okane" aria-labelledby="okane-h" tabindex="-1">
<h2 id="okane-h">収入が足りない・障害年金のことを知りたい</h2>
{today("当てはまるページで、今日やることを見る", [
    ("障害年金", "病気やけがで仕事や暮らしに制限があるときに、請求できる場合があります。<a href=\"{up}byouki/#nagaku\">病気やけがで働けないとき（長く働けない・障害が残りそう）</a>に、請求の時期や窓口があります。"),
    ("医療費", "<a href=\"{up}byouki/#iryouhi\">病気やけがで働けないとき（医療費が払えない）</a>に、高額療養費や自立支援医療があります。"),
    ("今月の生活費", "<a href=\"{up}seikatsuhi/\">生活費が足りないとき</a>、<a href=\"{up}seikatsuhogo/\">生活保護を申請したいとき</a>を見てください。障害年金の請求や手帳の申請と並行して相談できます（当サイトの判断です）。"),
])}
{say("okane", "窓口でそのまま言う文",
     "障害（病気）があって働けず、収入が足りません。障害年金と、今の生活費のことを相談したいです。")}
</section>"""

COMMON = f"""<h2 id="denwa">電話や外出が難しいとき</h2>
<ul>
<li>家族や支援者に、隣で一緒に電話してもらってかまいません。<a href="{{up}}sasaeru/denwa/">代わりに電話するときの手順（支える人へ）</a>があります。</li>
<li>話すのが難しいときは、このページの「そのまま言う文」を窓口で見せてもかまいません。メールやファクスで相談を受け付けているかは、市区町村のページで確かめてください。</li>
<li>窓口に行けないときは、家に来てもらえるかを電話で聞いてください（来てもらえるかは市区町村や事業所によって違います）。</li>
<li><b>電話も外出もむずかしく、頼める人もいないとき</b><br>文字で相談を始める方法があります。よりそいホットラインの<a href="https://comarigoto.jp/" rel="noopener">チャット相談</a>（毎日16時〜22時）では、暮らしの困りごとを文字で相談できます。始めるときに電話番号を入れる欄はありません（よりそいホットライン）。ファクス 0120-773-776（福島県からは 0120-375-727）でも相談を受け付けています。返事の方法と時間は、案内に書かれていません（よりそいホットライン）。厚生労働省の「すまこま。」には、24時間送れるメールのフォームがあります。返事がいつ来るかは案内に書かれていません。フォームには電話番号の欄があります。{a(SRC["sumakoma"][1], "すまこま。「初めての方へ」")}</li>
</ul>

<p class="small">このページは、専門家の監修を受けたものではありません。厚生労働省などの資料を読んで、運営者がまとめたものです。手帳の等級、サービスを使えるかどうか、利用料は、市区町村が決めます。</p>
"""

BODY = "\n".join([
    "<p>障害や難病があって、仕事や暮らしに困ったときに使える支援と、相談する先をまとめました。障害者手帳がない人も読んでください。</p>",
    TOOL, MADOGUCHI, TECHOU, HATARAKU, KURASHI, OKANE, COMMON,
])

SCRIPT = _SCRIPT.replace("__SEIKATSUHI_TEST__", "__SHOGAI_TEST__")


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
<div class="brandrow topbar">{LOGO}<span class="brandname"><a class="brand" href="{up}">くらしの助け舟</a><span class="tag">障害や難病があるとき</span></span><!--site-menu--></div>
<header class="hero hero-sub">
 <nav class="crumbs" aria-label="現在の場所"><a href="{up}">トップ</a><span aria-hidden="true">/</span><span aria-current="page">障害や難病があって困ったとき</span></nav>
 <h1>障害や難病があって、<br>仕事や暮らしに<br>困ったとき</h1>
 <p class="lead">相談の窓口、障害者手帳、働く場、暮らしの手伝い。手帳がなくても使える支援があります。</p>
</header>
<nav class="jumps-wrap" aria-label="このページの近道"><a class="urgent-jump" href="#kinkyu">寝場所・食べ物・命の危険の相談先 ↓</a><div class="btn-row jumps"><a class="btn primary" href="#tool-h">場面を選ぶ ↓</a><a class="btn" href="#denwa">電話や外出が難しいとき ↓</a></div></nav>
{SAFETY.replace("{up}", up)}
<main id="main" class="prose">
{BODY.replace("{up}", up)}
<div class="guide-end"><p>必要なところから、一つずつ。</p><a class="btn" href="#tool-h">場面を選び直す</a></div>
<!--survey:shogai-->
</main>
<footer class="foot">
 <p>このページは「くらしの助け舟」の案内です（{UPDATED}作成）。制度の内容は、下の出典で確かめたものです。制度や金額は変わることがあります。申し込む前に、必ず窓口で確かめてください。</p>
 <p>このページは無償で提供しています。利用する人からお金を受け取ることはなく、書類を代わりに作ることもしません。役所や相談窓口の手続きに、当サイトの手数料はかかりません。「必ず障害年金がもらえる」などとうたって高い手数料を求める業者には注意してください。困ったときは、消費者ホットライン <a href="tel:188">188</a> に相談できます。</p>
 <p><a href="{up}unei.html">運営者と連絡先</a> ・ <a href="{up}byouki/">病気やけがで働けないとき</a> ・ <a href="{up}seikatsuhi/">生活費が足りないとき</a> ・ <a href="{up}sasaeru/">支える人へ</a> ・ <a href="{up}">トップ（くらしの助け舟）</a> ・ <a href="{up}news.html">支援の新着の一覧</a></p>
 <details><summary>出典と確認日</summary><ul class="srcs">{src_items}</ul></details>
</footer>
</div>
{SCRIPT}
</body>
</html>
"""
    return {"index.html": with_exit(page)}


def main() -> None:
    for rel, text in render().items():
        f = OUT / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
