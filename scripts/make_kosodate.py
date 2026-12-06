"""子育て中・ひとり親で生活が苦しいときのページを作る（2026-12-06、立て直しの流れの抜け #4。docs/flow-gaps-20261206.md）。

出力：pages/kosodate/index.html
（pages/ は build.py がそのまま公開先へ写す。サイトマップにも自動で載る）

文章はこのファイルの中にある。直すときはここを直して
  python scripts/make_kosodate.py
を実行し、できた pages/kosodate/ もいっしょに保存する。テスト TestKosodate が一致を確かめる。

誰が・何をしに来るか（docs/design-standard.md の工程1）：
  子どもを育てていて生活が苦しい人（ひとり親が多いと考える）が、スマホで、子育て世帯・ひとり親向けの手当や
  学校のお金の援助、養育費、働き方の相談先を探しに来る。急いでいることも、離婚の前後で混乱していることもある。

決まり（根拠表は docs/kosodate.md）
- 制度について書くことは、公式資料で確かめたものだけ。額は「見込額」「例」と時点をつけ、受けられるかどうかは断定しない。
- 認定の基準や援助の中身が市区町村で違うもの（就学援助など）は、そう書く。
- 離婚・養育費・親権の法律の判断はしない。相談先へつなぐ。
- 当サイトの判断は「当サイトの判断です」と書く。伝える文には、その場面を選んだ人の事情だけを入れる。
- ページを開いただけで外のサーバーに接続するものを入れない。選んだ内容はどこにも送らず、保存もしない。
"""
from __future__ import annotations

from pathlib import Path

from make_shitsugyo import LOGO, say
from make_seikatsuhi import SCRIPT as _SCRIPT, a, e, nexts, today

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "pages" / "kosodate"
BASE = "https://tako430ox-eng.github.io/shien-news/"
PATH = "kosodate/"
UPDATED = "2026年12月6日"

SRC = {
    "koukouShien": ("文部科学省：高校生等への修学支援（高等学校等就学支援金は申請が必要で学校からの案内に従う。高校生等奨学給付金は教科書費・教材費など授業料以外の教育費を支援する返還不要の給付金で、保護者が都道府県または学校に申し込む。手続きの時期は都道府県ごとに異なる）",
                    "https://www.mext.go.jp/a_menu/shotou/mushouka/index.htm", "2026-12-06"),
    "koukouShinseido": ("文部科学省：高等学校等就学支援金・新制度の概要（令和8年度。支給上限額 公立11万8800円・私立45万7200円、所得制限なし）",
                        "https://www.mext.go.jp/content/20260616-mxt_shuukyo03-100002595_7.pdf", "2026-12-06"),
    "kyufukin": ("文部科学省：高校生等奨学給付金リーフレット（令和8年度。生活保護世帯・住民税所得割が非課税の世帯などが対象、家計が急変して該当した場合も対象で7月1日までの申請で年額。都道府県または学校に申し込む）",
                 "https://www.mext.go.jp/content/20260616-mxt_shuukyo03-100002595_18.pdf", "2026-12-06"),
    "gyakutai189": ("こども家庭庁 児童虐待防止推進特設サイト：児童相談所 虐待対応ダイヤル「189」（全国共通の電話番号。お近くの児童相談所につながる。一部のIP電話からはつながらない）",
                    "https://kodomoshien.cfa.go.jp/no-gyakutai/189/", "2026-12-06"),
    "oyakoLine": ("こども家庭庁 児童虐待防止推進特設サイト：親子のための相談LINE（こども（18歳未満）とその保護者などが、子育てや親子関係について悩んだときに相談できる。受付時間は地域ごとに確認）",
                  "https://kodomoshien.cfa.go.jp/no-gyakutai/oyako-line/", "2026-12-06"),
    "jidouteate": ("こども家庭庁：児童手当制度のご案内（0歳から18歳に達する日以後の最初の3月31日まで。転入した日の翌日から15日以内に転入先の市区町村へ申請。申請が遅れると原則として遅れた月分を受けられない。父母が離婚協議中などで別居している場合は児童と同居している方に優先的に支給）",
                   "https://www.cfa.go.jp/policies/kokoseido/jidouteate/annai", "2026-12-06"),
    "fuyou": ("こども家庭庁：児童扶養手当について（父又は母と生計を同じくしていない児童が育成されるひとり親家庭等の生活の安定と自立の促進のため。年6回払い）",
              "https://www.cfa.go.jp/policies/hitori-oya/fuyou-teate", "2026-12-06"),
    "fuyouOsaka": ("大阪府：児童扶養手当（児童は18歳に達する日以後の最初の3月31日まで。政令で定める程度の障がいがある場合は20歳未満）",
                   "https://www.pref.osaka.lg.jp/o090130/kateishien/teate/jifu.html", "2026-12-06"),
    "fuyouGaiyo": ("こども家庭庁：児童扶養手当制度の概要（令和8年度。18歳に達する日以後の最初の3月31日までの児童（障害児は20歳未満）を監護する母など。手当月額は令和8年4月からの見込額で全部支給48,050円、一部支給48,040円〜11,340円、第2子以降の加算あり。所得制限限度額は2人世帯の例で収入ベース全部支給190万円・一部支給385万円。支払月は1・3・5・7・9・11月）",
                   "https://www.cfa.go.jp/assets/contents/node/basic_page/field_ref_resources/71de338f-5ed2-4c95-9848-3fd387d0b4d7/a4e6f323/20260408_policies_hitori-oya_fuyou-teate_19.pdf", "2026-12-06"),
    "fuyouOshirase": ("こども家庭庁：ひとり親のご家庭へ、大切なお知らせ（令和6年11月からの改正。詳しくはお住まいの市区町村へ問い合わせ）",
                      "https://www.cfa.go.jp/assets/contents/node/basic_page/field_ref_resources/71de338f-5ed2-4c95-9848-3fd387d0b4d7/fb86c8d8/20240731_policies_hitori-oya_fuyou-teate_17.pdf", "2026-12-06"),
    "hitorioya": ("こども家庭庁：ひとり親家庭等関係（子育て・生活支援、就業支援、養育費確保等支援、経済的支援の4本柱。日常生活支援事業、生活向上事業、自立支援給付金など）",
                  "https://www.cfa.go.jp/policies/hitori-oya", "2026-12-06"),
    "center": ("こども家庭庁：ひとり親家庭等就業・自立支援事業（就業相談から就業支援講習会、就業情報の提供まで一貫した就業支援。実施は都道府県・市・福祉事務所設置町村）",
               "https://www.cfa.go.jp/policies/hitori-oya/syuugyou-jiritsu-center", "2026-12-06"),
    "centerList": ("こども家庭庁：各自治体のひとり親家庭支援センター等一覧（PDF）",
                   "https://www.cfa.go.jp/assets/contents/node/basic_page/field_ref_resources/72cff17e-bbb0-42a7-bc5e-a403c05d8ef1/71b6b8da/20260824_policies_hitori-oya_syuugyou-jiritsu-center_12.pdf", "2026-12-06"),
    "kunren": ("こども家庭庁：高等職業訓練促進給付金（ひとり親が看護師・保育士・介護福祉士などの資格を取るため6か月以上養成機関で学ぶ間の生活費。児童扶養手当を受けているか同じ程度の所得。月額10万円（住民税課税世帯は70,500円）、最後の1年は4万円増。申請はお住まいの都道府県か市区町村）",
               "https://www.cfa.go.jp/policies/hitori-oya/syokugyou-kunren/", "2026-12-06"),
    "sasae": ("ひとり親家庭の暮らし応援サイト「あなたの支え」（こども家庭庁の補助事業。住んでいる自治体の支援を調べられる、全国の支援センター等の一覧）",
              "https://www.anata-no-sasae.jp/", "2026-12-06"),
    "portal": ("こども家庭庁：ひとり親家庭のためのポータルサイト（2025年12月15日公開。離婚後の子の養育に関する民法等の改正（2026年4月施行）と、ひとり親家庭向けの支援の紹介）",
               "https://support-hitorioya.cfa.go.jp/", "2026-12-06"),
    "youikuhiCfa": ("こども家庭庁：養育費・親子交流の相談（養育費・親子交流相談支援センターが電話とメールで相談を受ける。法テラス。一部の自治体は公正証書等の取得支援、弁護士等による個別相談などを行う）",
                    "https://www.cfa.go.jp/policies/hitori-oya/soudan/", "2026-12-06"),
    "youikuhi": ("養育費・親子交流相談支援センター（電話 0120-965-419 は携帯電話から使えない、03-3980-4108。平日（水曜を除く）10時〜20時、水曜（祝日を除く）12時〜22時、土曜・祝日10時〜18時、日曜・振替休日は休み。メール相談。相談員は弁護士ではなく、法的な問題は法テラスなどを案内）",
                 "https://www.youikuhi-soudan.jp/", "2026-12-06"),
    "houterasu": ("法テラス（日本司法支援センター）：法テラス・サポートダイヤル 0570-078374（受付は平日9時〜21時、土曜9時〜17時、祝日・年末年始を除く。IP電話などからは 03-6745-5600）",
                  "https://www.houterasu.or.jp/site/soudanmadoguchi-houseido/support-dial.html", "2026-12-04"),
    "shugaku": ("文部科学省：就学援助制度について（経済的理由で就学が難しい児童生徒の保護者に市町村が必要な援助をする。対象は要保護者と、市町村教育委員会が認める準要保護者。認定基準と援助の費目は市町村ごとに違う。国の補助の対象は学用品費・新入学の学用品費・通学費・修学旅行費・学校給食費など）",
                "https://www.mext.go.jp/a_menu/shotou/career/05010502/017.htm", "2026-12-06"),
    "konkyu": ("厚生労働省：生活困窮者自立支援制度（子どもの学習・生活支援：学習支援、生活習慣、居場所づくり、進学や高校中退防止の支援を子どもと保護者に）",
               "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/0000059425.html", "2026-12-06"),
    "ichiran": ("自立相談支援機関 相談窓口一覧（生活困窮者支援情報共有サイト。令和7年度の窓口情報）",
                "https://minna-tunagaru.jp/ichiran/", "2026-12-04"),
    "mothers": ("厚生労働省：マザーズハローワーク事業（子ども連れで来所できる、子育てに理解のある企業の求人、保育所が決まっていなくても相談できる、利用は無料）",
                "https://www.mhlw.go.jp/stf/newpage_21046.html", "2026-12-05"),
    "fukushiList": ("厚生労働省：福祉事務所（全国の一覧）",
                    "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/seikatsuhogo/fukusijimusyo/index.html", "2026-11-25"),
    "dvPlus": ("内閣府：DV相談＋（電話 0120-279-889 は24時間受付、チャットは12時〜22時）",
               "https://soudanplus.jp/", "2026-12-02"),
    "mhlwTel": ("厚生労働省「まもろうよ こころ」電話相談（よりそいホットライン 0120-279-338、24時間対応）",
                "https://www.mhlw.go.jp/mamorouyokokoro/soudan/tel", "2026-12-02"),
}

TITLE = "子育て中・ひとり親で生活が苦しいとき、手当と相談先"
DESC = ("子どもを育てていて生活が苦しいとき、ひとり親になったときの手当と相談先を示します。児童扶養手当の対象と問い合わせ先、"
        "子どもの給食費や学用品の援助（就学援助）、養育費・親子交流の相談、ひとり親の就業支援と資格を取る間の給付金。"
        "場面を一つ選ぶと、今日できる一歩と、窓口でそのまま言える文が出ます。こども家庭庁・文部科学省・厚生労働省の資料で確かめました。")

ICHIRAN = SRC["ichiran"][1]
FUKUSHI = SRC["fukushiList"][1]
SASAE = SRC["sasae"][1]

SAFETY = f"""<div class="notice" id="kinkyu">
<p class="notice-h" id="nerubasho">今夜寝る場所がない、今日の食べ物やお金がないとき</p>
<p>このページより先に、お住まいの地域の<b>福祉事務所</b>（生活保護の相談窓口）に電話して、「子どもと一緒に、今夜泊まる場所がありません」「子どもと一緒に、今日・明日の食べ物やお金がありません」のうち、当てはまることを伝えてください。{a(FUKUSHI, "福祉事務所の一覧（厚生労働省）")}　伝える文と、役所が閉まっている時間の相談先は、<a href="{{up}}seikatsuhi/#nerubasho">今夜寝る場所がないときの案内</a>と<a href="{{up}}seikatsuhi/#shokuhi">今日・明日の食べ物やお金がないときの案内</a>にあります。</p>
<p class="notice-h">命の危険があるとき</p>
<ul>
<li>暴力などの危険が迫り、警察にすぐ来てほしいとき：<a href="tel:110">110番</a></li>
<li>けがや急病で、救急車が必要なとき：<a href="tel:119">119番</a></li>
<li>死にたいほどつらいとき・話を聞いてほしいとき：よりそいホットライン <a href="tel:0120279338">0120-279-338</a>（24時間。福島県からは <a href="tel:0120279226">0120-279-226</a>、050で始まるIP電話からは <a href="tel:05036550279">050-3655-0279</a>）。ほかの<a href="https://www.mhlw.go.jp/mamorouyokokoro/soudan/tel" rel="noopener">電話の相談窓口</a>、声を出せないときは<a href="https://www.mhlw.go.jp/mamorouyokokoro/soudan/sns/" rel="noopener">SNS・チャットの相談窓口</a>もあります（どちらも、まもろうよ こころ・厚生労働省）。</li>
<li>暴力から逃げたいとき（子どもと一緒でも）：DV相談＋ <a href="tel:0120279889">0120-279-889</a>（電話は24時間受付。<a href="https://soudanplus.jp/" rel="noopener">チャット</a>は12時〜22時）。近くの相談窓口につながる DV相談ナビは <a href="tel:%238008">#8008</a>（受付時間は窓口ごとに違います）。どちらも内閣府です。</li>
<li>子どもが虐待を受けているかもしれないとき：児童相談所 虐待対応ダイヤル <a href="tel:189">189</a>（近くの児童相談所につながります。一部のIP電話からはつながりません）。子育てや親子のことで悩んで、つらいときは、<a href="https://kodomoshien.cfa.go.jp/no-gyakutai/oyako-line/" rel="noopener">親子のための相談LINE</a>でも相談できます（受付時間は地域ごとに違います）。どちらもこども家庭庁です。</li>
</ul>
</div>"""

CHOICES = [
    ("hitorioya", "ひとり親になった・ひとりで子どもを育てている", "手当と、ひとり親の支援を市区町村で聞く"),
    ("gakko", "子どもの給食費・学用品などが払えない", "学校のお金の援助（就学援助）を聞く"),
    ("youikuhi", "養育費・離婚のことで困っている", "養育費の相談窓口に電話する"),
    ("hataraku", "子育てしながら働きたい・資格を取りたい", "ひとり親の就業支援や、子連れで行ける窓口"),
    ("seikatsu", "子育て世帯で、毎月の生活費が足りない", "ひとり親でなくても。生活の相談窓口へ"),
]

TOOL = (
    '<section id="tool" class="stack" aria-labelledby="tool-h">\n'
    '<h2 id="tool-h">いちばん近い場面を選ぶ</h2>\n'
    '<p class="small">一つ選ぶと、今日できる一歩と、窓口でそのまま言える文に進みます。選んだ内容はどこにも送らず、保存もしません。</p>\n'
    '<ul class="links choices">'
    + "".join(f'<li class="tool"><a href="#{k}" data-pick="{k}">{t}</a><span class="small">{d}</span></li>' for k, t, d in CHOICES)
    + '</ul>\n'
    '<p><a href="#denwa">電話や外出が難しいときの相談の始め方 ↓</a></p>\n'
    '<p class="small">家賃が払えないときは<a href="{up}yachin/">家賃が払えないとき</a>、仕事を失ったときは<a href="{up}shitsugyo/">仕事を失った・辞めたとき</a>に、期限のある手続きをまとめています。</p>\n'
    '<p class="btn-row" id="showAllRow" hidden><button type="button" class="btn" id="showAll">ほかの場面も見る</button></p>\n'
    '<p class="status small" id="status" role="status"></p>\n'
    '</section>'
)

HITORIOYA = f"""<section class="situation stack" id="hitorioya" aria-labelledby="hitorioya-h" tabindex="-1">
<h2 id="hitorioya-h">ひとり親になった・ひとりで子どもを育てている</h2>
{today("市区町村の窓口に、児童扶養手当とひとり親の支援を聞く", [
    ("相談先", "お住まいの<b>市区町村</b>の子育て・ひとり親の担当窓口（名前は自治体で違います。分からなければ役所の代表番号で「ひとり親の手当の窓口」と伝えます）。児童扶養手当は、詳しくは市区町村へ問い合わせるよう案内されています（こども家庭庁）。"),
    ("児童扶養手当", "父または母と生計を同じくしていない子ども（父母の離婚や死亡などの場合）を育てる人に支給される手当です。子どもが18歳になった後の最初の3月31日まで。法令で決められた程度の障害がある子どもは20歳未満までです（どの程度なら当たるかは市区町村で確かめてください）。前の年の所得による制限があります（こども家庭庁）。"),
    ("額の目安", "令和8年4月からの見込額で、全部支給は月48,050円、一部支給は月48,040円〜11,340円。2人目からの加算があります。所得の限度額は、2人世帯の例で収入にして全部支給190万円・一部支給385万円です。支払いは年6回（1・3・5・7・9・11月）（こども家庭庁）。"),
], act=f'<a class="btn primary" href="{e(SASAE)}" rel="noopener">住んでいる地域の支援を調べる（あなたの支え）</a>',
   aux="「あなたの支え」は、こども家庭庁の補助事業として民間の会社が運営するサイトです。自治体ごとに、受けられる支援を調べられます。")}
{say("hitorioya", "市区町村の窓口でそのまま言う文",
     "ひとりで子どもを育てています。児童扶養手当と、ひとり親が使える支援を教えてください。児童手当を私が受け取る手続きも教えてください。申請に必要なものも知りたいです。")}
<p class="small">受けられるかどうかと額は、窓口の審査で決まります。離婚の手続き中など、事情によって扱いが変わることがあるので、今の状況をそのまま伝えてください（当サイトの判断です）。</p>
{nexts([
    ("児童手当の受け取り", "<p>父母が別居しているときは、子どもと一緒に住んでいる人が優先です。引っ越したときは、転入した日の翌日から15日以内に、転入先の市区町村に申請します。申請が遅れると、原則として遅れた月の分は受け取れません（こども家庭庁）。受け取る人を変える手続きは、市区町村の窓口で聞いてください。</p>"),
    ("ひとり親家庭支援センター", "<p>都道府県や市などが、ひとり親の就業相談、講習会、仕事の情報の提供をしています（こども家庭庁）。" + a(SRC["centerList"][1], "各自治体のひとり親家庭支援センター等一覧（こども家庭庁、PDF）") + "</p>"),
    ("家事や子育ての手伝い、子どもの学習の支援", "<p>ひとり親家庭向けに、家庭生活支援員による生活の手伝いや保育の支援、子どもの学習の支援や親どうしの情報交換の場をつくる事業があります（こども家庭庁）。行っているかは自治体ごとに違うので、上の窓口で聞いてください。</p>"),
    ("離婚後の子どもの養育の法律が変わりました", "<p>離婚後の子の養育に関する民法などの改正が、2026年4月に施行されました。こども家庭庁の" + a(SRC["portal"][1], "ひとり親家庭のためのポータルサイト") + "で、改正の内容と支援を紹介しています。自分の場合にどうなるかは、<a href=\"#youikuhi\">養育費・離婚の相談先</a>で聞いてください。</p>"),
])}
</section>"""

GAKKO = f"""<section class="situation stack" id="gakko" aria-labelledby="gakko-h" tabindex="-1">
<h2 id="gakko-h">子どもの給食費・学用品などが払えない</h2>
{today("市区町村に、就学援助を聞く", [
    ("どんな制度か", "経済的な理由で子どもの小学校・中学校の費用を払うのが難しい保護者に、市区町村が必要な援助をする制度です（文部科学省）。"),
    ("対象", "生活保護を受けている世帯と、市区町村の教育委員会がそれに準じて困っていると認めた世帯。<b>認める基準は市区町村ごとに違います</b>（文部科学省）。"),
    ("援助の例", "学用品、入学の準備、通学、修学旅行、学校給食など。何を援助するかも市区町村で違います（文部科学省）。"),
], aux="問い合わせ先は、お住まいの市区町村の教育委員会（学校の担当）です。分からなければ役所の代表番号で「就学援助の担当につないでください」と伝えます。")}
{say("gakko", "市区町村でそのまま言う文",
     "子どもの学校の費用を払うのが苦しいです。就学援助の対象になるか、申請のしかたを教えてください。")}
{nexts([
    ("子どもの勉強や居場所", "<p>子どもの学習の支援や、生活の習慣、居場所づくり、進学の相談などを、子どもと保護者の両方に行う事業があります（厚生労働省）。地域によっては行っていないので、" + a(ICHIRAN, "自立相談支援機関") + "で聞いてください。</p>"),
    ("高校生の子どものとき", "<p>就学援助は小学校・中学校の制度です。高校生には、別の国の制度があります（文部科学省）。</p><ul>"
     "<li><b>高等学校等就学支援金</b>（授業料の支援）：令和8年度からは所得の制限がなく、年に公立は11万8,800円、私立は45万7,200円までです。学校からの案内に従って申請します。</li>"
     "<li><b>高校生等奨学給付金</b>（教科書・教材など授業料以外の費用。返さなくてよい）：生活保護を受けている世帯や、住民税（所得割）が非課税の世帯などが対象です。家計が急に変わってそうした世帯になったときも対象で、7月1日までに申請すれば1年分を受けられます。保護者が、住んでいる都道府県か学校に申し込みます。手続きの時期は都道府県ごとに違います。</li></ul>"
     "<p>高校の事務室で「授業料の支援と、奨学給付金の申請のしかたを教えてください」と聞いてください。</p>"),
    ("毎月の生活費も足りないとき", "<p><a href=\"#seikatsu\">子育て世帯で、毎月の生活費が足りない</a>を見てください。</p>"),
])}
</section>"""

YOUIKUHI = f"""<section class="situation stack" id="youikuhi" aria-labelledby="youikuhi-h" tabindex="-1">
<h2 id="youikuhi-h">養育費・離婚のことで困っている</h2>
{today("養育費・親子交流相談支援センターに電話する", [
    ("相談先", "<b>養育費・親子交流相談支援センター</b>：養育費や親子交流の相談を、電話とメールで受けています（こども家庭庁）。"),
    ("電話", "<a href=\"tel:0339804108\">03-3980-4108</a>（希望すると、センターがかけ直して電話料金を負担します）、<a href=\"tel:0120965419\">0120-965-419</a>（携帯電話からは使えません）。"),
    ("受付時間", "平日（水曜を除く）10時〜20時、水曜（祝日を除く）12時〜22時、土曜・祝日10時〜18時。日曜・振替休日は休みです（養育費・親子交流相談支援センター）。"),
], act=f'<a class="btn primary" href="{e(SRC["youikuhi"][1])}" rel="noopener">相談支援センターのページを開く（メール相談も）</a>')}
{say("youikuhi", "相談支援センターでそのまま言う文",
     "養育費のことで相談したいです。今の状況を話すので、何から始めればよいか教えてください。")}
<p>相談員は弁護士ではないため、法的な問題に及ぶときは、法テラスなどを案内しています（養育費・親子交流相談支援センター）。</p>
{nexts([
    ("法律の相談：法テラス", "<p>法テラス・サポートダイヤル <a href=\"tel:0570078374\">0570-078374</a>（平日9時〜21時、土曜9時〜17時。祝日・年末年始を除く。IP電話からは <a href=\"tel:0367455600\">03-6745-5600</a>）。法的な悩みの解決方法を案内します（こども家庭庁・法テラス）。</p>"),
    ("自治体の支援", "<p>一部の自治体は、養育費の取り決めを公正証書などにする費用の支援や、弁護士などによる個別の相談をしています（こども家庭庁）。市区町村のひとり親の窓口で聞いてください。</p>"),
    ("暴力があるとき", "<p>相手からの暴力があるときは、養育費や親子交流のことより先に、<a href=\"#kinkyu\">DV相談＋</a>に相談してください（当サイトの判断です）。離れたあとの住所を守る手続きや子どもの学校のことは<a href=\"{up}hanarete/\">暴力から離れたあと、暮らしを立て直すとき</a>にあります。</p>"),
])}
</section>"""

HATARAKU = f"""<section class="situation stack" id="hataraku" aria-labelledby="hataraku-h" tabindex="-1">
<h2 id="hataraku-h">子育てしながら働きたい・資格を取りたい</h2>
{today("子どもと一緒に行ける仕事の相談先を選ぶ", [
    ("ひとり親の人", "<b>ひとり親家庭支援センター</b>：就業相談から講習会、仕事の情報の提供まで行います（こども家庭庁）。"),
    ("子育て中の人", "<b>マザーズハローワーク・マザーズコーナー</b>：子ども連れで相談でき、子育てに理解のある会社の求人を紹介しています。保育所が決まっていなくても相談でき、利用は無料です（厚生労働省）。"),
], act=f'<a class="btn primary" href="{e(SRC["centerList"][1])}" rel="noopener">ひとり親家庭支援センター等の一覧（PDF）</a>',
   aux=a(SRC["mothers"][1], "マザーズハローワーク・マザーズコーナー（厚生労働省）"))}
{say("hataraku", "相談先でそのまま言う文",
     "子どもを育てながら働ける仕事を探したいです。働ける時間や、子どもの預け先のことも一緒に相談したいです。")}
{nexts([
    ("資格を取る間の生活費：高等職業訓練促進給付金", "<p>ひとり親が、看護師・保育士・介護福祉士などの資格を取るために6か月以上養成機関で学ぶ間、生活費の給付を受けられる制度です。児童扶養手当を受けているか、同じくらいの所得であることなどの条件があります。月10万円（住民税が課税される世帯は70,500円）で、最後の1年は4万円増えます。申請は、お住まいの都道府県か市区町村です（こども家庭庁）。学校に申し込む前に、窓口で対象になるか確かめてください（当サイトの判断です）。</p>"),
    ("仕事の探し方を広く見たいとき", "<p><a href=\"{up}shigoto/\">仕事を探す・学び直す</a>に、今の経験で探す、学びながら探す、職業訓練、働き方の相談をまとめています。</p>"),
])}
</section>"""

SEIKATSU = f"""<section class="situation stack" id="seikatsu" aria-labelledby="seikatsu-h" tabindex="-1">
<h2 id="seikatsu-h">子育て世帯で、毎月の生活費が足りない</h2>
{today("自立相談支援機関に、子育て世帯の生活の相談をする", [
    ("相談先", "住んでいる地域の<b>自立相談支援機関</b>（生活の困りごとの相談窓口）。ひとり親でなくても、働いていても相談できます。"),
], act=f'<a class="btn primary" href="{e(ICHIRAN)}" rel="noopener">自立相談支援機関を探す（都道府県別の一覧）</a>',
   aux="一覧で見つからないときは、役所の代表番号に「子育て世帯の生活費の相談をしたいです」と伝えます。")}
{say("seikatsu", "自立相談支援機関でそのまま言う文",
     "子どもを育てていて、毎月の生活費が足りません。子育て世帯が使える制度と、家計の相談をしたいです。")}
{nexts([
    ("支払い・借金・食べ物", "<p>税金や保険料、借金、今日の食べ物の相談先は<a href=\"{up}seikatsuhi/\">生活費が足りないとき</a>にまとめています。</p>"),
    ("学校のお金", "<p>小学校・中学校の費用は<a href=\"#gakko\">就学援助</a>を聞いてください。</p>"),
    ("家計を立て直したいとき", "<p><a href=\"{up}tatenaoshi/#kakei\">家計を立て直したい（家計改善支援）</a>を見てください。</p>"),
])}
</section>"""

COMMON = f"""<h2 id="denwa">電話や外出が難しいとき</h2>
<ul>
<li>このページの「そのまま言う文」を、電話で読み上げるか、窓口で画面を見せてください。</li>
<li>子どもを連れて窓口に行けないときは、電話で「子どもを連れて行くのが難しいです。電話か、ほかの方法で相談できますか」と聞いてかまいません（当サイトの判断です）。</li>
<li>養育費・親子交流相談支援センターは、<a href="https://www.youikuhi-soudan.jp/" rel="noopener">メールでも相談</a>を受けています。1週間たっても返事がないときは、電話で問い合わせるよう案内されています（養育費・親子交流相談支援センター）。</li>
<li>家族や友人に電話を頼めるときは、<a href="{{up}}sasaeru/denwa/">代わりに電話するときの手順（支える人へ）</a>を一緒に見てください。</li>
</ul>

<p class="small">このページは、福祉や法律の専門家の監修を受けたものではありません。こども家庭庁・文部科学省・厚生労働省などの資料を読んで、運営者がまとめたものです。受けられるかどうかと額は、それぞれの窓口が決めます。</p>
"""

BODY = "\n".join([
    "<p>子どもを育てながらの生活の苦しさは、相談してよいことです。場面によって相談先が違うので、いちばん近いものを一つ選んでください。</p>",
    TOOL, HITORIOYA, GAKKO, YOUIKUHI, HATARAKU, SEIKATSU, COMMON,
])

SCRIPT = (_SCRIPT.replace("__SEIKATSUHI_TEST__", "__KOSODATE_TEST__")
          .replace("の案内を出しました。ほかの困りごとは", "の案内を出しました。ほかの場面は")
          .replace("「ほかの困りごとも見る」", "「ほかの場面も見る」")
          .replace("すべての困りごとの案内", "すべての場面の案内"))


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
<div class="brandrow topbar">{LOGO}<span class="brandname"><a class="brand" href="{up}">くらしの助け舟</a><span class="tag">子育て・ひとり親</span></span><!--site-menu--></div>
<header class="hero hero-sub">
 <nav class="crumbs" aria-label="現在の場所"><a href="{up}">トップ</a><span aria-hidden="true">/</span><span aria-current="page">子育て中・ひとり親のとき</span></nav>
 <h1>子育て中・ひとり親で<br>生活が苦しいとき<br><em>手当と相談先</em></h1>
 <p class="lead">ひとり親の手当、学校のお金の援助、養育費、働き方。いちばん近い場面を選ぶと、今日できる一歩と、窓口でそのまま言える文が出ます。</p>
</header>
<nav class="jumps-wrap" aria-label="このページの近道"><a class="urgent-jump" href="#kinkyu">寝場所・食べ物・命・暴力の相談先 ↓</a><div class="btn-row jumps"><a class="btn primary" href="#tool-h">場面を選ぶ ↓</a><a class="btn" href="#denwa">電話や外出が難しいとき ↓</a></div></nav>
{SAFETY.replace("{up}", up)}
<main id="main" class="prose">
{BODY.replace("{up}", up)}
<div class="guide-end"><p>必要なところから、一つずつ。</p><a class="btn" href="#tool-h">場面を選び直す</a></div>
<!--survey:kosodate-->
</main>
<footer class="foot">
 <p>このページは「くらしの助け舟」の案内です（{UPDATED}作成）。制度の内容は、下の出典で確かめたものです。手当の額は毎年度見直され、援助の中身は市区町村によって違います。申し込む前に、必ず窓口で確かめてください。</p>
 <p>このページは無償で提供しています。利用する人からお金を受け取ることはなく、書類を代わりに作ることもしません。役所や相談窓口の手続きに、当サイトの手数料はかかりません。「必ず手当がもらえる」「養育費を取り立てる」などとうたって手数料を求める業者には注意してください。困ったときは、消費者ホットライン <a href="tel:188">188</a> に相談できます。</p>
 <p><a href="{up}unei.html">運営者と連絡先</a> ・ <a href="{up}seikatsuhi/">生活費が足りないとき</a> ・ <a href="{up}shigoto/">仕事を探す・学び直す</a> ・ <a href="{up}tatenaoshi/">暮らしを立て直す</a> ・ <a href="{up}">トップ（くらしの助け舟）</a> ・ <a href="{up}news.html">支援の新着の一覧</a></p>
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
