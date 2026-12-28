"""若い人が、頼れる人がいなくて困ったときのページを作る（2026-12-06、立て直しの流れの抜け #12。docs/flow-gaps-20261206.md）。

出力：pages/wakamono/index.html
文章はこのファイルの中にある。直すときはここを直して python scripts/make_wakamono.py を実行し、pages/wakamono/ もいっしょに保存する。
テスト TestWakamono が一致を確かめる。

誰が・何をしに来るか（docs/design-standard.md の工程1）：
  10代後半〜30代くらいで、家にいられない・親を頼れない、学費が払えない、働いていない・家から出られない人が、
  自分で相談できる先を知りたい。親に知られずに使えるかを気にしている。

決まり（根拠表は docs/wakamono.md）
- 年齢で使える窓口が変わる（18歳未満は児童相談所など）。年齢の区切りは、公式の資料で確かめたものだけ書く。
- 働くこと・学校に戻ることを条件にしない。休むことも選べる。
- 「親に知られない」とは約束しない（制度によって親の所得を見るものがある）。
- ページを開いただけで外のサーバーに接続するものを入れない。選んだ内容はどこにも送らず、保存もしない。
"""
from __future__ import annotations

from pathlib import Path

from make_shitsugyo import LOGO, say
from make_seikatsuhi import SCRIPT as _SCRIPT, a, e, nexts, today
from quick_exit import EXIT_SCRIPT, EXIT_SKIP, EXIT_URL, HISTORY_AFTER_EXIT
from slim import fold_foot, fold_rows  # noqa: E402
from urgent_fold import fold_urgent

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "pages" / "wakamono"
BASE = "https://tako430ox-eng.github.io/shien-news/"
PATH = "wakamono/"
UPDATED = "2026年12月7日"

SRC = {
    "cfaSoudan": ("こども家庭庁：関連サービスの相談窓口（児童相談所相談専用ダイヤル 0120-189-783 は近くの児童相談所につながり、こどもの福祉の様々な相談を受け付ける。虐待の通告・相談は189。24時間子供SOSダイヤル 0120-0-78310（文部科学省。都道府県・指定都市の教育委員会などが運営）は子供や保護者などが夜間・休日も24時間相談できる。地域若者サポートステーション、わかものハローワーク（おおむね35歳未満で正社員を目指す人）、自立相談支援機関）",
                  "https://www.cfa.go.jp/policies/young-carer/soudan-madoguchi", "2026-12-06"),
    "saposute": ("厚生労働省：地域若者サポートステーション（15歳から49歳までの人の就労に向けた支援。全国179か所（令和7年度4月現在）、全都道府県にある）",
                 "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/koyou_roudou/jinzaikaihatsu/saposute.html", "2026-12-06"),
    "saposuteNet": ("厚生労働省：サポステ（15歳から49歳までで、仕事をしていない人・就学中でない人に無料で就労支援。専門スタッフとの個別の相談、職場見学や職場体験、職場定着まで。家族も無料で相談できる。近くのサポステの一覧）",
                    "https://saposute-net.mhlw.go.jp/", "2026-12-06"),
    "hikikomori": ("厚生労働省 ひきこもりVOICE STATION：全国の相談窓口（ひきこもり地域支援センターはすべての都道府県・指定都市にある、行政が運営するひきこもりに特化した相談窓口。電話・来所の相談、居場所、家族の支援。相談は本人・家族・きょうだいなど誰からでも可能。市区町村の窓口の一覧、2025年4月1日時点）",
                   "https://hikikomori-voice-station.mhlw.go.jp/support/", "2026-12-06"),
    "kyufu": ("文部科学省：高等教育の修学支援新制度 制度の概要（国などが確認した大学・短大・高専（4・5年）・専門学校。世帯収入や扶養する子の数に応じて、返さなくてよい給付型奨学金と授業料・入学金の減免。令和7年4月から多子世帯は所得制限なく一定額まで減免）",
              "https://www.mext.go.jp/kyufu/outline/index.html", "2026-12-21"),
    "kyufuQa": ("文部科学省：高等教育の修学支援新制度 Q&A（大学等）（在学中は在学している学校で申し込み、4月頃と9月頃の年2回。家計急変は随時受け付け。所得は学生本人と生計維持者（原則父母）で判定。児童養護施設等の入所者は独立した生計とみなす。父母等からの暴力を理由に施設へ入所するなどして避難した場合は家計急変として申請できる）",
                "https://www.mext.go.jp/kyufu/qa/qa_university.html", "2026-12-21"),
    "jassoKyuhenQa": ("日本学生支援機構：家計急変採用 Q&A（2026年11月版。Q5：採用された場合は、原則スカラネット入力完了日（誓約日）の属する月に遡って支給を開始。家計急変の事由が進学前に発生しており、進学後3か月以内に申請した場合は、進学した年月から支給を開始）",
                      "https://www.jasso.go.jp/shogakukin/moshikomi/rinji/kakei_kyuhen/__icsFiles/afieldfile/2026/11/10/qanda_kakeikyuhen_2026.pdf#page=6", "2026-12-06"),
    "jassoKyuhen": ("日本学生支援機構：家計急変採用－給付奨学金（家計急変の事由が生じた場合は、年間を通じて随時申込みを受け付ける。支給開始は申込みした年月から。事由が進学前に発生していた場合は、進学後3か月以内に申し込むと進学した年月から。例：令和8年10月進学で、事由が令和7年1月〜令和8年9月に発生していた場合は令和8年12月31日まで。在学している学校に相談）",
                    "https://www.jasso.go.jp/shogakukin/moshikomi/rinji/kakei_kyuhen/index.html", "2026-12-06"),
    "koukouShien": ("文部科学省：高校生等への修学支援（高等学校等就学支援金は申請が必要で学校からの案内に従う、オンライン申請システム e-Shien。高校生等奨学給付金は教科書費・教材費など授業料以外の教育費を支援する返還不要の給付金で、保護者が都道府県または学校に申し込む。手続きの時期は都道府県ごとに異なる）",
                    "https://www.mext.go.jp/a_menu/shotou/mushouka/index.htm", "2026-12-06"),
    "koukouShinseido": ("文部科学省：高等学校等就学支援金・新制度の概要（令和8年度。支給上限額 公立11万8800円・私立45万7200円、所得制限なし）",
                        "https://www.mext.go.jp/content/20260616-mxt_shuukyo03-100002595_7.pdf", "2026-12-06"),
    "kyufukin": ("文部科学省：高校生等奨学給付金リーフレット（令和8年度。生活保護世帯・住民税所得割が非課税の世帯に加え、令和8年度から所得割額100円以上182,500円未満の世帯（年収270〜490万円、4人世帯の目安）に拡充。家計急変（保護者等の療養で勤務できない、自己の責めに帰することのできない離職など都道府県が定める事由で、世帯年収が所得要件相当まで減少）は7月1日までの申請で年額、7月2日以降は月割り。国籍・在留資格の区分、全日制等・通信制、国公立・私立で額が異なる。都道府県によって実施状況が異なる。就学支援金とは別に申し込み）",
                 "https://www.mext.go.jp/content/20260616-mxt_shuukyo03-100002595_18.pdf", "2026-12-06"),
    "kyufukinOkinawa": ("沖縄県：令和8年度 県立高等学校等奨学のための給付金（2026年7月30日更新。7月2日以降に生じた家計急変の場合、申請日の翌月からの月割額の支給）",
                        "https://www.pref.okinawa.lg.jp/kyoiku/edu/1008819/1008843/1008848.html", "2026-12-07"),
    "soudan783Tatsuno": ("辰野町（長野県）：ヤングケアラーの相談窓口（2024年8月20日更新。児童相談所相談専用ダイヤル 0120-189-783 は24時間受付・年中無休、近くの児童相談所につながる、と案内）",
                         "https://www.town.tatsuno.lg.jp/gyosei/soshiki/kosodateoenka/kosodate_kyoiku/1/3133.html", "2026-12-07"),
    "soudan783Tomakomai": ("苫小牧市（北海道）：ヤングケアラーについて（児童相談所相談専用ダイヤル 0120-189-783 は24時間受付・年中無休、通話料無料、と案内。更新日の記載なし）",
                           "https://www.city.tomakomai.hokkaido.jp/kenko/kosodate/jidofukushi/sodan/youngcarer/youngcarer.html", "2026-12-07"),
    "no189": ("こども家庭庁 児童虐待防止推進特設サイト（189は24時間、全国どこからでも担当の児童相談所に速やかにつながる児童虐待対応ダイヤル。一部のIP電話からはつながらない）",
              "https://kodomoshien.cfa.go.jp/no-gyakutai/", "2026-12-06"),
    "ichiran": ("自立相談支援機関 相談窓口一覧（生活困窮者支援情報共有サイト。令和7年度の窓口情報）",
                "https://minna-tunagaru.jp/ichiran/", "2026-12-04"),
    "ouen": ("内閣府男女共同参画局 女性応援ポータルサイト：配偶者等からの暴力の被害者への支援（福祉事務所の女性相談支援員、都道府県の女性相談支援センター、必要に応じて一時保護）",
             "https://www.gender.go.jp/policy/sokushin/ouen/safe/dv/", "2026-12-06"),
    "fukushiList": ("厚生労働省：福祉事務所（全国の一覧）",
                    "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/seikatsuhogo/fukusijimusyo/index.html", "2026-11-25"),
}

TITLE = "若い人が、頼れる人がいなくて困ったとき"
DESC = ("10代後半〜30代くらいで、家にいられない・親を頼れない、学費が払えない、働いていない・家から出られないときに、自分で相談できる先を案内します。"
        "児童相談所の相談ダイヤル、24時間子供SOSダイヤル、修学支援新制度の家計急変、地域若者サポートステーション、ひきこもり地域支援センター。こども家庭庁・文部科学省・厚生労働省の資料で確かめました。")

ICHIRAN = SRC["ichiran"][1]
FUKUSHI = SRC["fukushiList"][1]

SAFETY = f"""<div class="notice" id="kinkyu">
<p class="notice-h" id="nerubasho">今夜、泊まる場所がないとき</p>
<ul>
<li>18歳未満で、家に帰ると危ない・家で暴力や暴言を受けている・世話をしてもらえないとき：<a href="tel:189">189</a>（24時間。担当の児童相談所につながります。一部のIP電話からはつながりません。こども家庭庁）。「家に帰れません。今夜泊まる場所がありません」と伝えてください。</li>
<li>18歳未満で、ほかの理由で家に帰れないとき：児童相談所相談専用ダイヤル <a href="tel:0120189783">0120-189-783</a>（無料。近くの児童相談所につながる。受付時間は国の案内に書かれていません。24時間・年中無休と案内している自治体があります〈例：辰野町・苫小牧市〉）。つながらないときは、24時間子供SOSダイヤル <a href="tel:0120078310">0120-0-78310</a>（無料、24時間。文部科学省）で、今夜どうすればよいか相談してください。</li>
<li>親に連絡されると危ないときは、最初にそのことを伝えてください（当サイトの判断です）。</li>
<li>18歳以上の人：市区町村の<b>福祉事務所</b>に電話して、同じことを伝えてください。{a(FUKUSHI, "福祉事務所の一覧（厚生労働省）")}。役所が閉まっている時間のことは<a href="{{up}}seikatsuhi/#nerubasho">生活費が足りないとき</a>にあります。</li>
</ul>
<p class="notice-h">命の危険があるとき</p>
<ul>
<li>暴力などの危険が迫り、警察にすぐ来てほしいとき：<a href="tel:110">110番</a></li>
<li>けがや急病で、救急車が必要なとき：<a href="tel:119">119番</a></li>
<li>死にたいほどつらいとき・話を聞いてほしいとき：よりそいホットライン <a href="tel:0120279338">0120-279-338</a>（24時間。福島県からは <a href="tel:0120279226">0120-279-226</a>、050で始まるIP電話からは <a href="tel:05036550279">050-3655-0279</a>）。声を出せないときは<a href="https://www.mhlw.go.jp/mamorouyokokoro/soudan/sns/" rel="noopener">SNS・チャットの相談窓口</a>（まもろうよ こころ・厚生労働省）。</li>
<li>家族などからの暴力・虐待を受けているとき：18歳未満は <a href="tel:189">189</a>（24時間。児童相談所 虐待対応ダイヤル）。18歳以上は<a href="{{up}}hanarete/#kazoku">親・きょうだいなど家族からの暴力のとき</a>を見てください。</li>
</ul>
<p class="notice-h">家族に見られるかもしれないスマホで読んでいるとき</p>
<p id="konseki">画面の下の「すぐ閉じる」を押すと、天気予報のページに移ります。このページを開いた記録（閲覧履歴）と、このサイトで保存した内容は消えません。「戻る」を押すと、前に見たページが開くことがあります。</p>
<p>このページを開いたことはブラウザの閲覧履歴に、電話をかけたことは発信履歴に残ります。「この文をコピー」でコピーした文も、次に別のものをコピーするまで端末に残ることがあります。心配なときは、履歴を残さない機能（プライベートブラウズなど）を使うか、使ったあとで履歴を消してください（当サイトの判断です）。</p>
<p>{HISTORY_AFTER_EXIT}</p>
</div>"""

CHOICES = [
    ("ie", "家にいられない・親を頼れない", "年齢に合った相談先に電話する"),
    ("gakuhi", "学費が払えない・学校を続けたい", "学校の奨学金の窓口で、家計急変を聞く"),
    ("hataraku", "働いていない・働くのがこわい", "地域若者サポートステーション（無料）"),
    ("hikikomori", "家から出られない・人と会うのがつらい", "ひきこもり地域支援センター（家族も相談できる）"),
]

TOOL = (
    '<section id="tool" class="stack" aria-labelledby="tool-h">\n'
    '<h2 id="tool-h">困っていることを選ぶ</h2>\n'
    '<p class="small">一つ選ぶと、今日やることと、そのまま言える文が出ます。選んだ内容はどこにも送りません。この端末に保存もしません。ただし、選んだ場面はページのアドレスの末尾（「#ie」など）に付き、閲覧履歴に残ることがあります。</p>\n'
    '<ul class="links choices">'
    + "".join(f'<li class="tool"><a href="#{k}" data-pick="{k}">{t}</a><span class="small">{d}</span></li>' for k, t, d in CHOICES)
    + '</ul>\n'
    '<p class="small">お金が足りないときは<a href="{up}seikatsuhi/">生活費が足りないとき</a>、仕事を辞めたときは<a href="{up}shitsugyo/">仕事を失った・辞めたとき</a>も見てください。若い人も同じ制度を使えます。</p>\n'
    '<p class="btn-row" id="showAllRow" hidden><button type="button" class="btn" id="showAll">ほかの困りごとも見る</button></p>\n'
    '<p class="status small" id="status" role="status"></p>\n'
    '</section>'
)

IE = f"""<section class="situation stack" id="ie" aria-labelledby="ie-h" tabindex="-1">
<h2 id="ie-h">家にいられない・親を頼れない</h2>
{today("年齢に合った相談先に電話する", [
    ("18歳未満", "児童相談所相談専用ダイヤル <a href=\"tel:0120189783\">0120-189-783</a>（無料。近くの児童相談所につながり、こどもの福祉のいろいろな相談を受けます）。夜や休日は、24時間子供SOSダイヤル <a href=\"tel:0120078310\">0120-0-78310</a>（無料、24時間。文部科学省）。"),
    ("18歳以上", "市区町村の<b>自立相談支援機関</b>（生活の困りごとの相談窓口）。住まい・お金・仕事をまとめて相談できます（こども家庭庁の案内にも載っています）。"),
    ("家族から暴力を受けている", "18歳未満は <a href=\"tel:189\">189</a>（24時間）。18歳以上は<a href=\"{{up}}hanarete/#kazoku\">親・きょうだいなど家族からの暴力のとき</a>に、警察の相談電話や人権相談、住所を守る手続きがあります。"),
    ("女性", "福祉事務所の女性相談支援員や、都道府県の女性相談支援センターにも相談できます。必要なときは一時保護もあります（内閣府）。"),
], act=f'<a class="btn primary" href="{e(ICHIRAN)}" rel="noopener">自立相談支援機関を探す（18歳以上）</a>')}
{say("ie", "電話でそのまま言う文",
     "家族を頼れなくて、これからの住む場所とお金のことで困っています。何から相談すればよいか教えてください。")}
{nexts([
    ("住む場所を探したいとき", "<p>家を借りるときの手伝い（居住支援法人など）は、<a href=\"{{up}}tatenaoshi/#sumai\">暮らしを立て直す（住まい）</a>にあります。</p>"),
    ("生活費がないとき", "<p>生活保護は、本人が申請できます。親に連絡がいくかが心配なときのことは、<a href=\"{{up}}seikatsuhogo/#shinzoku\">生活保護を申請したいとき（親族への連絡が心配）</a>にあります。</p>"),
])}
</section>"""

GAKUHI = f"""<section class="situation stack" id="gakuhi" aria-labelledby="gakuhi-h" tabindex="-1">
<h2 id="gakuhi-h">学費が払えない・学校を続けたい</h2>
{today("学校の奨学金・学生支援の窓口で、修学支援新制度を聞く", [
    ("どんな制度か", "大学・短大・高専（4・5年）・専門学校で、世帯の収入などに応じて、<b>返さなくてよい給付型奨学金</b>と、授業料・入学金の減額・免除が受けられる国の制度です。国などが確認した学校だけが対象です（文部科学省）。"),
    ("申し込み", "在学中は、通っている学校で申し込みます。ふだんは4月頃と9月頃の年2回です（文部科学省）。家計が急に変わったとき（家計急変）は、年2回の時期とは別に、1年を通して受け付けています。採用されたとき、給付型奨学金は原則<b>申し込んだ月の分から</b>支給の対象になるので、早めに申し込んでください（その月に振り込まれるという意味ではありません）。入学する前から家計が変わっていたときは、<b>入学してから3か月以内</b>に申し込む必要があり、採用されれば<b>入学した月の分から</b>対象になります（日本学生支援機構）。自分がいつまでに申し込めばよいかは、学校の窓口で確かめてください。<b>学費の支払いの期限が迫っているとき</b>は、結果を待つ前に、学校に納付を待ってもらえるか相談してください（当サイトの判断です）。"),
    ("親を頼れないとき", "収入は、原則として本人と父母で判定します。ただし、父母からの虐待を理由に、<b>施設へ入所するなどして避難した</b>ときは、家計急変として申請できます。児童養護施設などに入所している人は、本人の収入と資産で判定します（文部科学省）。施設を出たあとの人の扱いは、学校の窓口で確かめてください。"),
])}
{say("gakuhi", "学校の窓口でそのまま言う文",
     "学費が払えなくなりそうです。修学支援新制度の家計急変で申し込めるか、相談したいです。結果が出るまで、学費の納付を待ってもらえるかも教えてください。")}
{nexts([
    ("高校生のとき", "<p>ここに書いた制度は、大学・短大・高専（4・5年）・専門学校のものです。高校生には、別の国の制度があります（文部科学省）。</p><ul>"
     "<li><b>高等学校等就学支援金</b>（授業料の支援）：令和8年度からは所得の制限がなく、年に公立は11万8,800円、私立は45万7,200円までです。学校からの案内に従って申請します（オンラインの申請もあります）。</li>"
     "<li><b>高校生等奨学給付金</b>（教科書・教材など授業料以外の費用。返さなくてよい）：生活保護を受けている世帯、住民税（所得割）が非課税の世帯に加えて、<b>令和8年度からは住民税がかかる世帯でも</b>、所得割の額が一定より少なければ対象になります（4人家族で年収およそ490万円未満が目安）。年の途中で、病気やけが・自分のせいではない離職などで家計が急に変わり、収入がこの水準まで下がったときも対象になることがあります。そのときは7月1日までに申請すると1年分、7月2日以降は月割りの額です。7月1日は申請の締め切りではありません（文部科学省）。月割りの数え方は都道府県で違うことがあります（県の例：沖縄県は、7月2日以降に家計が急に変わったとき、申請した日の翌月分からの月割り）。対象かどうかと金額は、保護者の税額のほか、学校の種類（国公立か私立か、全日制か通信制か）、生徒の国籍・在留資格などで変わります。申請の時期は都道府県ごとに違うので、早めに学校か都道府県に聞いてください。保護者が申し込みます。授業料の就学支援金とは別に申し込みが必要です（文部科学省）。</li></ul>"
     "<p>まずは高校の先生か事務室で「授業料と学校のお金の支援を知りたい」と言ってください。親が手続きをしてくれないときは、そのことも伝えてください（当サイトの判断です）。</p>"),
    ("通っている学校が、どの制度の対象か分からないとき", "<p>学校の種類や、国などの確認を受けた学校かどうかによって、ここに書いた制度の対象にならないことがあります。対象か分からなくても、学校の窓口にそのまま聞いてかまいません。「このページにある制度の対象か分かりません。今の学校で使える学費の支援や、支払いの時期について相談したいです」と言ってください（当サイトの判断です）。</p>"),
    ("退学を考えているとき", "<p>辞める前に、学校の窓口に相談してください。休学や、支払いの時期を変えられることもあります（当サイトの判断です。できるかは学校ごとに違います）。</p>"),
])}
</section>"""

HATARAKU = f"""<section class="situation stack" id="hataraku" aria-labelledby="hataraku-h" tabindex="-1">
<h2 id="hataraku-h">働いていない・働くのがこわい</h2>
{today("地域若者サポートステーション（サポステ）に電話する", [
    ("使える人", "15歳から49歳までで、仕事をしていない人、学校に通っていない人。<b>無料</b>です。家族だけでも相談できます（厚生労働省）。"),
    ("してくれること", "専門のスタッフとの個別の相談、職場見学や職場体験、働き始めてからも続けられるまでの手伝い（厚生労働省）。"),
    ("場所", "全国179か所、すべての都道府県にあります（令和7年度4月現在。厚生労働省）。"),
], act=f'<a class="btn primary" href="{e(SRC["saposuteNet"][1])}" rel="noopener">近くのサポステを探す（厚生労働省）</a>')}
{say("hataraku", "電話でそのまま言う文",
     "しばらく働いていなくて、何から始めればよいか分かりません。相談に行ってもいいですか。")}
{nexts([
    ("正社員の仕事を探したいとき", "<p>おおむね35歳未満で正社員を目指す人には、<b>わかものハローワーク</b>があります（こども家庭庁の案内）。仕事探しの進め方は<a href=\"{{up}}shigoto/\">仕事を探す・学び直す</a>にあります。</p>"),
    ("今は休みたいとき", "<p>働くことは、相談の条件ではありません。<a href=\"{{up}}tatenaoshi/#yasumu\">休みながら相談を続けたいとき</a>を見てください。</p>"),
])}
</section>"""

HIKIKOMORI = f"""<section class="situation stack" id="hikikomori" aria-labelledby="hikikomori-h" tabindex="-1">
<h2 id="hikikomori-h">家から出られない・人と会うのがつらい</h2>
{today("ひきこもり地域支援センターに電話する", [
    ("どんな窓口か", "すべての都道府県・指定都市にある、ひきこもりの相談の専門の窓口です。電話や来所での相談、同じ悩みを持つ人が集まれる場所、家族への支援があります（厚生労働省）。"),
    ("相談できる人", "本人、家族、きょうだいなど、<b>誰からでも</b>相談できます（厚生労働省）。"),
    ("近くの窓口", "市区町村の窓口もあります。一覧にない市区町村でも、相談を受けている場合があります（厚生労働省）。"),
], act=f'<a class="btn primary" href="{e(SRC["hikikomori"][1])}" rel="noopener">全国の相談窓口（ひきこもりVOICE STATION）</a>')}
{say("hikikomori", "電話でそのまま言う文",
     "しばらく家から出られていません。今すぐ何かを決めなくてもいいので、話を聞いてもらえますか。")}
<p class="small">電話がつらいときは、家族に先に相談してもらってもかまいません（相談は家族からでもできます。厚生労働省）。</p>
</section>"""

COMMON = """<h2 id="denwa">電話が苦手なとき</h2>
<ul>
<li>声を出せないときは、<a href="https://www.mhlw.go.jp/mamorouyokokoro/soudan/sns/" rel="noopener">SNS・チャットの相談窓口</a>（まもろうよ こころ・厚生労働省）で、まず話を聞いてもらうこともできます。</li>
<li>電話では、このページの「そのまま言う文」を読み上げるだけで大丈夫です。</li>
<li>信頼できる大人や友人に、隣にいてもらってかまいません。<a href="{up}sasaeru/">支える人へ</a>のページもあります。</li>
</ul>

<p class="small">このページは、専門家の監修を受けたものではありません。こども家庭庁・文部科学省・厚生労働省の資料を読んで、運営者がまとめたものです。使えるかどうかは、それぞれの窓口が決めます。</p>
"""

BODY = "\n".join([
    TOOL, IE, GAKUHI, HATARAKU, HIKIKOMORI, COMMON,
])

# 親と端末を共有する10代を考えて、暴力から離れたあと（make_hanarete.py）と同じ「すぐ閉じる」を置く（2026-12-06 本人の決定、内部レビュー C-06）。
SCRIPT = _SCRIPT.replace("__SEIKATSUHI_TEST__", "__WAKAMONO_TEST__").replace("})();\n</script>", EXIT_SCRIPT + "})();\n</script>")


# 押すと開く行にする節（2026-12-08 無駄取り。scripts/slim.py）。(id, 見出しの始まり) と、行の2行目に出す要点
ROWS = [('denwa', '電話が苦手')]
ROW_KEYS = {'denwa': 'SNS・チャットでも相談できます。'}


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
{EXIT_SKIP}
<a class="skip" href="#main">本文へ</a>
<div class="page">
<div class="brandrow topbar">{LOGO}<span class="brandname"><a class="brand" href="{up}">くらしの助け舟</a><span class="tag">若い人へ</span></span><!--site-menu--></div>
<header class="hero hero-sub">
 <nav class="crumbs" aria-label="現在の場所"><a href="{up}">トップ</a><span aria-hidden="true">/</span><span aria-current="page">若い人が困ったとき</span></nav>
 <h1>若い人が、<br>頼れる人がいなくて<br>困ったとき</h1>
 <p class="lead">家にいられない、学費が払えない、働いていない、家から出られない。自分で相談できる先を案内します。</p>
</header>
<nav class="jumps-wrap" aria-label="このページの近道"><a class="urgent-jump" href="#kinkyu">今夜の泊まる場所・命の危険の相談先 ↓</a><div class="btn-row jumps"><a class="btn primary" href="#tool-h">場面を選ぶ ↓</a><a class="btn" href="#denwa">電話が苦手 ↓</a></div></nav>
{SAFETY.replace("{up}", up)}
<main id="main" class="prose">
{BODY.replace("{{up}}", up).replace("{up}", up)}
<div class="guide-end"><p>必要なところから、一つずつ。</p><a class="btn" href="#tool-h">場面を選び直す</a></div>
<!--survey:wakamono-->
</main>
<footer class="foot">
 <p>このページは「くらしの助け舟」の案内です（{UPDATED}作成）。制度の内容は、下の出典で確かめたものです。制度や受付時間は変わることがあります。申し込む前に、必ず窓口で確かめてください。</p>
 <p>このページは無償で提供しています。利用する人からお金を受け取ることはありません。「すぐ稼げる」「審査なしで貸す」などとうたう誘いには注意してください。困ったときは、消費者ホットライン <a href="tel:188">188</a> に相談できます。</p>
 <p><a href="{up}unei.html">運営者と連絡先</a> ・ <a href="{up}seikatsuhi/">生活費が足りないとき</a> ・ <a href="{up}shigoto/">仕事を探す・学び直す</a> ・ <a href="{up}">トップ（くらしの助け舟）</a> ・ <a href="{up}news.html">支援の新着の一覧</a></p>
 <details><summary>出典と確認日</summary><ul class="srcs">{src_items}</ul></details>
</footer>
</div>
<div class="exit-dock"><a class="exit-btn" id="quickExit" href="{EXIT_URL}" rel="noreferrer" aria-describedby="konseki">すぐ閉じる</a></div>
{SCRIPT}
</body>
</html>
"""
    return {"index.html": fold_urgent(fold_foot(fold_rows(page, ROWS, ROW_KEYS)))}


def main() -> None:
    for rel, text in render().items():
        f = OUT / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
