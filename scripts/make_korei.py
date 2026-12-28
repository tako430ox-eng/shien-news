"""年金だけでは暮らせないとき（高齢の人）のページを作る（2026-12-06、立て直しの流れの抜け #5。docs/flow-gaps-20261206.md）。

出力：pages/korei/index.html
（pages/ は build.py がそのまま公開先へ写す。サイトマップにも自動で載る）

文章はこのファイルの中にある。直すときはここを直して
  python scripts/make_korei.py
を実行し、できた pages/korei/ もいっしょに保存する。テスト TestKorei が一致を確かめる。

誰が・何をしに来るか（docs/design-standard.md の工程1）：
  年金で暮らしていて生活費が足りない高齢の人、またはその家族が、スマホで、年金生活者支援給付金・
  介護や見守りの相談先・住まいの相談先を探す。文字を大きくして読む人が多いと考える。

決まり（根拠表は docs/korei.md）
- 制度について書くことは、公式資料で確かめたものだけ。額と所得の基準は時点をつけ、受けられるかどうかは断定しない。
- 当サイトの判断は「当サイトの判断です」と書く。伝える文には、その場面を選んだ人の事情だけを入れる。
- ページを開いただけで外のサーバーに接続するものを入れない。選んだ内容はどこにも送らず、保存もしない。
"""
from __future__ import annotations

from pathlib import Path
from quick_exit import add_note, with_exit
from slim import fold_foot, fold_rows  # noqa: E402
from urgent_fold import fold_urgent

from make_shitsugyo import LOGO, say
from make_seikatsuhi import SCRIPT as _SCRIPT, a, e, nexts, today

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "pages" / "korei"
BASE = "https://tako430ox-eng.github.io/shien-news/"
PATH = "korei/"
UPDATED = "2026年12月6日"
REVISED = "2026年12月28日"

SRC = {
    "yorisoiChat": ("よりそいホットライン（社会的包摂サポートセンター）：チャット相談（リアルタイムのチャット相談は毎日16時〜22時。始めるときの入力欄はニックネーム・性別・年代・居住地で、どれも任意。電話番号の欄はなく、電話番号などを入力しないよう注意書きがある）",
                    "https://comarigoto.jp/", "2026-12-06"),
    "yorisoiFax": ("社会的包摂サポートセンター：よりそいホットライン（電話・FAX・チャットやSNSによる相談に対応。FAX 0120-773-776、福島県からは 0120-375-727）",
                   "https://www.since2011.net/yorisoi/", "2026-12-14"),
    "sumakoma": ("すまこま。（主催：厚生労働省）：初めての方へ（生活費などの困りごとの相談、窓口へのつなぎ・つなぎ直し、メール相談は24時間送れる）",
                 "https://sumakoma.mhlw.go.jp/first-time_users/", "2026-12-14"),
    "kyufukinSeido": ("厚生労働省：年金生活者支援給付金制度について（老齢：65歳以上で老齢基礎年金を受けている、同じ世帯の全員が市町村民税非課税、前年の公的年金等の収入とその他の所得の合計が926,500円以下（昭和31年4月1日以前生まれは924,100円以下）。障害年金・遺族年金等の非課税収入は含まない。額は月5,620円を基準に保険料を納めた期間などで計算（令和8年10月時点）。給付金専用ダイヤル 0570-05-4092、050からは03-5539-2216。請求は代筆もできる）",
                      "https://www.mhlw.go.jp/nenkinkyuufukin/system.html", "2026-12-06"),
    "kyufukinFaq": ("厚生労働省：年金生活者支援給付金 よくあるご質問（原則、手続きをした翌月分から支給。新たに基礎年金の受給権を得た人は、受給権を得た日から3か月以内に請求すれば受給権を得た日にさかのぼって支給。令和8年9月1日から順次はがき型の請求書を送付、記入して投函すれば手続き完了。はがきは所得の低下などで新たに対象になった人に送る。世帯構成の変更などで対象になった人は自分で請求が必要。年金事務所で相談。給付金専用ダイヤルの受付時間）",
                    "https://www.mhlw.go.jp/nenkinkyuufukin/faq.html", "2026-12-06"),
    "kyufukinNenkin": ("日本年金機構：年金生活者支援給付金（2026年10月1日更新。請求書の提出から1〜2か月後に支給決定通知書。請求先はお近くの年金事務所）",
                       "https://www.nenkin.go.jp/service/jukyu/seido/sonota-kyufu/shienkyufukin/20190805.html", "2026-12-06"),
    "kyufukinKakehashi": ("日本年金機構：年金委員かけはし 第103号 p.14「年金生活者支援給付金請求書未提出の方に対する再勧奨」（令和8年度に新たに支給要件に該当し、令和8年9月1日〜14日に請求書を送った人。令和9年1月4日（月）までに日本年金機構へ届けば令和8年10月分にさかのぼる。1月5日以降に届いたときは、受け付けた月の翌月分から。請求書をなくした人は年金事務所へ）",
                          "https://www.nenkin.go.jp/service/riyoushabetsu/cooperator/kakehashi/103.files/103.pdf#page=14", "2026-12-06"),
    # 2026-12-28 マイナポータルの停止で、はがきの請求書の電子申請が使えない間の案内（docs/portal-stop-20261228.md）。
    # 再開したら、「電子申請は停止中」の行と、portalStop・portalFaq の出典を見直す。
    "portalStop": ("日本年金機構：マイナポータルの障害・メンテナンスに伴う「ねんきんネット」等の一部機能制限のお知らせ（2026年12月23日更新。使えない電子申請の一覧に、年金生活者支援給付金請求書（はがき型）がある）",
                   "https://www.nenkin.go.jp/oshirase/taisetu/kojin/2026/202612/122303.html", "2026-12-28"),
    "portalFaq": ("日本年金機構：【個人の方向け】マイナポータルのメンテナンスに伴う年金の手続きについて（2026年12月25日更新。復旧の時期は未定。郵送や窓口でも申請できる。停止の前に日本年金機構に届いた電子申請は、通常どおり審査・処理している。不備で返すときなどの電子での連絡は、復旧してから順に送る）",
                  "https://www.nenkin.go.jp/oshirase/taisetu/kojin/2026/202612/1225.html", "2026-12-28"),
    "digitalPress": ("デジタル庁：マイナポータルを利用した電子申請システム及び法人設立等ワンストップサービスへの不正アクセスによる個人情報の漏えいの可能性について（2026年12月25日公開。停止しているものに「年金の各種申請」がある。来年1月のできるだけ早い時期の復旧を目指す。期限が迫っているときは、申請先の窓口に問い合わせる）",
                     "https://www.digital.go.jp/press/20261225_01", "2026-12-28"),
    "mhlwPortalStop": ("厚生労働省：マイナポータルの一部機能の停止に伴う厚生労働省関係の手続等について（2026年12月25日。マイナポータルは年末年始（12月29日午前0時〜1月4日午前8時30分の予定）に計画的停止を行う）",
                       "https://www.mhlw.go.jp/stf/newpage_78404.html", "2026-12-28"),
    "kyufukinHagaki": ("日本年金機構：年金生活者支援給付金請求書（はがき型）が届いた方へ（2026年9月1日更新。郵送で出すときは、氏名などを書き、同封の目隠しシールを貼り、切手を貼って投函する。電子申請で出したときは、郵送は要らない。封筒や請求書をなくしたときは、A4型の請求書を印刷して書き、近くの年金事務所に出す）",
                       "https://www.nenkin.go.jp/service/jukyu/tetsuduki/sonota-kyufu/shienkyufukin/seikyu/ta.html", "2026-12-28"),
    "kyufukinLeaflet": ("日本年金機構：年金生活者支援給付金手続きのご案内リーフレット（令和8年度版、PDF。書くのは氏名・電話番号・提出日。目隠しシールと切手を貼り、差出人欄を書いて投函する。令和9年1月4日までに届けば令和8年10月分から、届かなかったときは請求した月の翌月分から。期限を過ぎても手続きはできる）",
                        "https://www.nenkin.go.jp/service/jukyu/tetsuduki/sonota-kyufu/shienkyufukin/seikyu/ta.files/leaflet.pdf", "2026-12-28"),
    "kyufukinA4": ("日本年金機構：年金生活者支援給付金の請求手続きをするとき（年金生活者支援給付金請求書（A4型）の様式。2026年10月1日更新）",
                   "https://www.nenkin.go.jp/shinsei/jukyu/sonota-kyufu/shienkyufukin/seikyu.html", "2026-12-28"),
    "kyufukinDenshi": ("日本年金機構：個人の方の電子申請（年金生活者支援給付金請求書）（2026年10月1日更新。完了の画面が出たら申請は完了。審査の結果は、受付日から1〜2か月後に郵送で知らせる）",
                       "https://www.nenkin.go.jp/denshibenri_kojin/denshibenri_rorei/denshi_shienkyufukin/shienkyufukin_seikyu.html", "2026-12-28"),
    "denshiKakunin": ("日本年金機構：電子申請した届書の確認・再申請方法（2026年10月1日更新。受付が完了した届書は、繰り返し出す必要はない。不備で返されたときは、マイナポータルの「やること」とお知らせに出る）",
                      "https://www.nenkin.go.jp/denshibenri_kojin/denshibenri_rorei/kakuninsaisinsei.html", "2026-12-28"),
    # 郵便の日数（「郵便にかかる日数」の行）。年末年始の表は 2026〜2027年のもの。1月4日を過ぎたら、行と一緒に外す。
    "yubinNissu": ("日本郵便：2021年10月から郵便物（手紙・はがき）・ゆうメールのサービスを一部変更しました（速達などを付けない郵便物は、土曜・日曜・休日の配達を休み、届く予定の日は出した日の翌々日以降で、宛先によって違う。速達は土曜・日曜・休日も配達する）",
                   "https://www.post.japanpost.jp/newsrelease/productinformation/2021revision/", "2026-12-28"),
    "yubinNenmatsu": ("日本郵便：年末年始の配達および営業時間のお知らせ（2026年12月15日。速達などを付けない郵便物の配達は、12月28日〜1月1日と1月3日はあり、1月2日（土）は休み。速達・書留などは毎日配達）",
                      "https://www.post.japanpost.jp/newsrelease/pressrelease/31700310498.html", "2026-12-28"),
    "yubinChien": ("日本郵便：年末年始における郵便物・ゆうパックなどのお届け遅延に関するお知らせ（2026年12月21日。年末年始に引き受ける郵便物は、速達などは半日ほど、そのほかは1日ほど遅れるおそれがある。日数に余裕を持って出す）",
                   "https://www.post.japanpost.jp/newsrelease/pressrelease/60163588247.html", "2026-12-28"),
    "yubinSokutatsu": ("日本郵便：速達（はがきにも使える。料金は基本の料金に、250gまで300円を足す。赤い線を付けて、郵便局の窓口かポストに出す）",
                       "https://www.post.japanpost.jp/service/send/domestic/option/sokutatsu/", "2026-12-28"),
    "yubinShimekiri": ("日本郵便：宛先への到着日に締め切りがある郵便物などのご利用に関して（日数に余裕を持って出す。ポストは、最後の取り集めの時刻を過ぎると翌日の取り集めになる）",
                       "https://www.post.japanpost.jp/notification/productinformation/2022/1228_02.html", "2026-12-28"),
    "nenkinJimusho": ("日本年金機構：受付時間のご案内（2026年12月1日更新。年金事務所は平日8時30分〜17時15分、週の最初の開所日は19時まで年金相談）。年末年始（12月29日から1月3日）の休みは、各年金事務所のページの「休業日」で確かめた（全国の相談・手続き窓口から開く）",
                      "https://www.nenkin.go.jp/section/guidance/uketukejikan.html", "2026-12-28"),
    "gyakutai": ("厚生労働省 老健局：市町村・都道府県における高齢者虐待への対応と養護者支援について（身体的虐待・経済的虐待（本人の合意なしに本人の金銭や財産を本人以外のために消費すること等）。虐待を受けたと思われる高齢者を発見した者は市町村に通報。関係者は地域包括支援センターや行政窓口に相談通報）",
                 "https://www.mhlw.go.jp/content/12304250/001225719.pdf", "2026-12-06"),
    "houkatsu": ("厚生労働省：地域包括支援センターについて（市区町村が設ける高齢者の総合相談の窓口）",
                 "https://www.mhlw.go.jp/content/12300000/001671185.pdf", "2026-11-16"),
    "mlitHojin": ("国土交通省：居住支援法人制度（低額所得者・高齢者・障害者などの民間賃貸住宅への入居を進めるため、都道府県が指定する。一覧は令和8年9月30日時点）",
                  "https://www.mlit.go.jp/jutakukentiku/house/jutakukentiku_house_fr7_000026.html", "2026-12-06"),
    "ichiran": ("自立相談支援機関 相談窓口一覧（生活困窮者支援情報共有サイト。令和7年度の窓口情報）",
                "https://minna-tunagaru.jp/ichiran/", "2026-12-04"),
    "hogoSeido": ("厚生労働省：生活保護制度（ほかの制度で受け取れるお金をまず使い、それでも最低限の生活費に足りない分が支給される）",
                  "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/seikatsuhogo/seikatuhogo/index.html", "2026-11-30"),
    "fukushiList": ("厚生労働省：福祉事務所（全国の一覧）",
                    "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/seikatsuhogo/fukusijimusyo/index.html", "2026-11-25"),
    "caa188": ("消費者庁：消費者ホットライン（188。身近な消費生活センターなどを案内する）",
               "https://www.caa.go.jp/policies/policy/local_cooperation/local_consumer_administration/hotline/", "2026-12-04"),
    "dvPlus": ("内閣府：DV相談＋（電話 0120-279-889 は24時間受付、チャットは12時〜22時）",
               "https://soudanplus.jp/", "2026-12-02"),
    "mhlwTel": ("厚生労働省「まもろうよ こころ」電話相談（よりそいホットライン 0120-279-338、24時間対応）",
                "https://www.mhlw.go.jp/mamorouyokokoro/soudan/tel", "2026-12-02"),
}

TITLE = "年金だけでは暮らせないとき、給付金と相談先"
DESC = ("年金で暮らしていて生活費が足りない高齢の人と家族のために、年金生活者支援給付金の対象と請求のしかた、"
        "介護や見守りの相談先（地域包括支援センター）、住まいの相談先、生活保護の相談を示します。"
        "場面を一つ選ぶと、今日できる一歩と、窓口でそのまま言える文が出ます。厚生労働省・日本年金機構・国土交通省の資料で確かめました。")

ICHIRAN = SRC["ichiran"][1]
FUKUSHI = SRC["fukushiList"][1]

SAFETY = f"""<div class="notice" id="kinkyu">
<p class="notice-h" id="nerubasho">今夜寝る場所がない、今日の食べ物やお金がないとき</p>
<p>このページより先に、お住まいの地域の<b>福祉事務所</b>（生活保護の相談窓口）に電話して、「今夜泊まる場所がありません」「今日・明日の食べ物やお金がありません」のうち、当てはまることを伝えてください。{a(FUKUSHI, "福祉事務所の一覧（厚生労働省）")}　伝える文と、役所が閉まっている時間の相談先は、<a href="{{up}}seikatsuhi/#nerubasho">今夜寝る場所がないときの案内</a>と<a href="{{up}}seikatsuhi/#shokuhi">今日・明日の食べ物やお金がないときの案内</a>にあります。</p>
<p class="notice-h">命の危険があるとき</p>
<ul>
<li>暴力などの危険が迫り、警察にすぐ来てほしいとき：<a href="tel:110">110番</a></li>
<li>けがや急病で、救急車が必要なとき：<a href="tel:119">119番</a></li>
<li>死にたいほどつらいとき・話を聞いてほしいとき：よりそいホットライン <a href="tel:0120279338">0120-279-338</a>（24時間。福島県からは <a href="tel:0120279226">0120-279-226</a>、050で始まるIP電話からは <a href="tel:05036550279">050-3655-0279</a>）。ほかの<a href="https://www.mhlw.go.jp/mamorouyokokoro/soudan/tel" rel="noopener">電話の相談窓口</a>もあります（まもろうよ こころ・厚生労働省）。</li>
<li>配偶者やパートナーからの暴力から逃げたいとき：DV相談＋ <a href="tel:0120279889">0120-279-889</a>（電話は24時間受付。<a href="https://soudanplus.jp/" rel="noopener">チャット</a>は12時〜22時、内閣府）。</li>
<li>家族などから暴力をふるわれる、年金やお金を勝手に使われるとき：市区町村の高齢の人の担当か、地域包括支援センターに相談できます（厚生労働省）。危険が迫っているときは110番です。</li>
</ul>
</div>"""
SAFETY = add_note(SAFETY)

CHOICES = [
    ("kyufukin", "年金が少なく、毎月の生活費が足りない", "年金生活者支援給付金を確かめる"),
    ("kaigo", "体や暮らしのことで手助けがほしい", "介護・見守りの相談窓口に電話する"),
    ("sumai", "家賃や住まいのことが心配", "家賃の相談と、高齢でも借りやすい住まいの相談"),
    ("wakaranai", "分からない・いくつも当てはまる", "何から相談すればよいか、一緒に考えてもらう"),
]

TOOL = (
    '<section id="tool" class="stack" aria-labelledby="tool-h">\n'
    '<h2 id="tool-h">いちばん近い場面を選ぶ</h2>\n'
    '<p class="small">選んだ内容はどこにも送らず、保存もしません。</p>\n'
    '<ul class="links choices">'
    + "".join(f'<li class="tool"><a href="#{k}" data-pick="{k}">{t}</a><span class="small">{d}</span></li>' for k, t, d in CHOICES)
    + '</ul>\n'
    '<p><a href="#denwa">電話や外出が難しいときの相談の始め方 ↓</a></p>\n'
    '<p class="small">家族が高齢の親のことで調べているときは、<a href="{up}sasaeru/oya-yachin/">親が「家賃が払えない」と言ってきたら（支える人へ）</a>も見てください。</p>\n'
    '<p class="btn-row" id="showAllRow" hidden><button type="button" class="btn" id="showAll">ほかの場面も見る</button></p>\n'
    '<p class="status small" id="status" role="status"></p>\n'
    '</section>'
)

KYUFUKIN = f"""<section class="situation stack" id="kyufukin" aria-labelledby="kyufukin-h" tabindex="-1">
<h2 id="kyufukin-h">年金が少なく、毎月の生活費が足りない</h2>
<p><b>はがきの請求書が届いている人へ：</b>はがきの請求書の電子申請は、いま使えません（2026年12月28日に確認）。<a href="#kyufukin-hagaki">期限と、郵送での出し方 ↓</a></p>
{today("年金生活者支援給付金を受けているか確かめる", [
    ("どんな給付金か", "年金を受けている人で、所得などの条件に当てはまる人に支給される給付金です。老齢の給付金の額は、月5,620円を基準に、保険料を納めた期間などで計算します（令和8年10月時点、厚生労働省）。"),
    ("対象", "65歳以上で老齢基礎年金を受けていて、<b>同じ世帯の全員が住民税（市町村民税）非課税</b>で、前の年の年金の収入とほかの所得の合計が926,500円以下（昭和31年4月1日以前に生まれた人は924,100円以下）の人です。遺族年金・障害年金など税のかからない年金は、この合計に入れません（厚生労働省）。"),
    ("請求", "所得が下がったなどで新たに対象になった人には、日本年金機構からはがきの請求書が届きます（令和8年は9月1日から順次）。記入して切手を貼って投函すれば手続きが終わります。世帯が変わったなどで対象になった人には届かないことがあり、その場合は自分で請求します（厚生労働省）。"),
    ("額の注意", "前の年の年金の収入とほかの所得の合計が826,500円（昭和31年4月1日以前に生まれた人は824,100円）を超える人は「補足的」な給付金になり、所得が多いほど額が少なくなります。上の上限までの人が、みな同じ額を受け取るわけではありません（厚生労働省）。"),
    ("いつの分から", "原則、<b>請求した月の翌月分から</b>の支給です。早めに請求してください。新しく基礎年金を受け取れるようになった人は、その日から3か月以内に請求すれば、その日にさかのぼって支給されます（厚生労働省）。"),
    ('<span id="kyufukin-hagaki">2026年9月に請求書が届いた人</span>', "令和8年度に新たに対象になり、<b>令和8年9月</b>に日本年金機構から請求書が送られた人は、請求書が<b>令和9年1月4日（月）までに日本年金機構に届けば</b>、令和8年10月分にさかのぼって支給の対象になります。期限は投函した日（消印）ではなく、<b>届いた日</b>です。1月5日以降に届いたときは、受け付けた月の翌月分からになりますが、請求はできます。はがきに書いてある提出期限を過ぎていても、請求できます（日本年金機構）。"),
    ("電子申請は停止中", "はがきの請求書の<b>電子申請は、いま使えません</b>。マイナポータルの停止のためで、再開の時期は決まっていません（日本年金機構）。デジタル庁は、調査が終わりしだい、2027年1月のできるだけ早い時期の再開を目指すとしています。マイナポータルは、年末年始（12月29日の午前0時〜1月4日の午前8時30分の予定）にも、計画的に止まります（厚生労働省。2026年12月28日に確認）。まだ請求していない人は、再開を待たずに、<b>郵送で</b>出してください。はがきに氏名・電話番号・出す日を書き、同封の目隠しシールを貼り、切手を貼って差出人の欄を書いて、ポストに入れます。はがきは折り曲げず、目隠しシールのほかのシールは貼らないでください（日本年金機構）。"),
    ("郵便にかかる日数", "期限は届いた日で決まります。<b>できるだけ早く</b>ポストに入れてください。普通の郵便が届くのは、出した日の翌々日（2日後）以降が目安で、3日後になる地域もあります。この年末年始は、さらに1日ほど遅れるおそれがあり、1月2日（土）は配達がありません。ポストは、その日の最後の取り集めを過ぎると、翌日に出した扱いになります（日本郵便）。"),
    ("速達で出すとき", "<b>12月29日（火）からあとに出すときは、速達を考えてください</b>（当サイトの判断です）。速達は毎日配達されます。ふつうの切手に加えて300円分の切手を貼り、赤い線を付けて、ポストか郵便局の窓口に出します（日本郵便）。赤い線の付け方は、" + a(SRC["yubinSokutatsu"][1], "日本郵便の速達の案内") + "で確かめられます。郵便局の窓口で出すときは、はがきにシールを貼れないことを伝えてください（当サイトの判断です）。"),
    ("はがきをなくしたとき", "請求書をなくしたときは、近くの年金事務所に相談します。" + a(SRC["kyufukinA4"][1], "A4型の請求書（日本年金機構）") + "を印刷して書き、年金事務所に出すこともできます（日本年金機構）。"),
    ("年金事務所の窓口", "年金事務所は<b>12月29日〜1月3日が休み</b>です。休みの前の最後の日は12月28日（月）、休み明けは1月4日（月）です。電子申請が止まっている間は、郵送のほかに窓口でも手続きできると案内されています（日本年金機構）。ただし、はがきの請求書を窓口で出せるか、1月4日（月）に窓口で出して10月分からになるかは、当サイトでは確かめられていません。行く前に、年金事務所か給付金専用ダイヤルに電話で確かめてください。"),
    ("すでに請求した人", "停止の前に電子申請を終えた人は、はがきを郵送する必要はありません。届いた請求は、通常どおり審査されています（日本年金機構）。審査の結果は、1〜2か月後に郵送で届きます（日本年金機構）。不備があったときの連絡は、いまはマイナポータルで届きません（日本年金機構）。最後まで終わったか分からないときや、受け付けられたか心配なときは、給付金専用ダイヤルか年金事務所で確かめてください。"),
], act='<a class="btn primary" href="tel:0570054092">給付金専用ダイヤルに電話する（0570-05-4092）</a>',
   aux="050で始まる電話からは <a href=\"tel:0355392216\">03-5539-2216</a>。受付は月曜8時30分〜19時、火〜金曜8時30分〜17時15分、第2土曜9時30分〜16時（祝日と12月29日〜1月3日は休み）。近くの年金事務所でも相談できます（厚生労働省・日本年金機構）。")}
{say("kyufukin", "給付金専用ダイヤル・年金事務所でそのまま言う文",
     "年金だけでは生活費が足りません。年金生活者支援給付金の対象になるか、請求のしかたを教えてください。")}
<p class="small">電話では、基礎年金番号を聞かれることがあります。年金の通知や年金手帳を手元に置いて電話すると話しやすくなります（当サイトの判断です）。字を書くのが難しいときは、請求書を代筆してもらえます（厚生労働省）。</p>
{nexts([
    ("給付金を受けても足りないとき：生活保護", "<p>年金を受けていても、生活保護は相談できます。ほかの制度で受け取れるお金（年金など）をまず使い、それでも国が決める最低限の生活費に足りない分が支給される仕組みです（厚生労働省）。申請の仕方は<a href=\"{up}seikatsuhogo/\">生活保護を申請したいとき</a>にまとめています。</p>"),
    ("医療費が払えない・高くなりそうなとき", "<p><a href=\"{up}byouki/#iryouhi\">医療費が払えない・高くなりそう（病気やけがで働けないとき）</a>に、相談先をまとめています。</p>"),
    ("支払いが重なっているとき", "<p>税金・保険料・借金の相談先は<a href=\"{up}seikatsuhi/#tarinai\">生活費が足りないとき（支払いが重なっている）</a>を見てください。家計の立て直しは<a href=\"{up}tatenaoshi/#kakei\">家計を立て直したい</a>へ。</p>"),
])}
</section>"""

KAIGO = f"""<section class="situation stack" id="kaigo" aria-labelledby="kaigo-h" tabindex="-1">
<h2 id="kaigo-h">体や暮らしのことで手助けがほしい</h2>
{today("地域包括支援センターに電話する", [
    ("相談先", "住んでいる市区町村の<b>地域包括支援センター</b>。市区町村が設けている高齢の人の総合相談の窓口で、高齢の人と、介護をしている家族の相談を受け、必要なサービスにつなぎます（厚生労働省）。"),
    ("探し方", "市区町村の公式ページで「地域包括支援センター」を探すか、役所の代表番号で「住所の地域の地域包括支援センターを教えてください」と伝えます。"),
])}
{say("kaigo", "地域包括支援センターでそのまま言う文",
     "一人では暮らしのことが難しくなってきました。どんな手助けが受けられるか、相談したいです。")}
{nexts([
    ("家族のことで相談するとき", "<p>高齢の家族のことで相談するときも、同じ窓口です。<a href=\"{up}sasaeru/\">支える人へ</a>に、声のかけ方や電話の手伝い方をまとめています。</p>"),
    ("お金のことも一緒に心配なとき", "<p>生活費が足りないときは<a href=\"#kyufukin\">年金生活者支援給付金</a>と生活保護の相談を、<a href=\"#kinkyu\">今日の食べ物やお金がない</a>ときは福祉事務所を先に。</p>"),
])}
</section>"""

SUMAI = f"""<section class="situation stack" id="sumai" aria-labelledby="sumai-h" tabindex="-1">
<h2 id="sumai-h">家賃や住まいのことが心配</h2>
{today("自立相談支援機関に、住まいと家賃の相談をする", [
    ("相談先", "住んでいる地域の<b>自立相談支援機関</b>（生活の困りごとの相談窓口）。年金で暮らしている人も相談できます。"),
    ("借りにくいとき", "都道府県が指定した<b>居住支援法人</b>は、高齢の人など住まいを借りにくい人に、入居の相談や見守りなどの支援をしています（国土交通省）。している支援と地域は法人ごとに違います。"),
], act=f'<a class="btn primary" href="{e(ICHIRAN)}" rel="noopener">自立相談支援機関を探す（都道府県別の一覧）</a>',
   aux=a(SRC["mlitHojin"][1], "居住支援法人の一覧（国土交通省）"))}
{say("sumai", "自立相談支援機関でそのまま言う文",
     "年金で暮らしていて、家賃を払い続けるのが難しくなっています。住まいのことを相談したいです。")}
{nexts([
    ("家賃が払えない・払えなくなりそうなとき", "<p><a href=\"{up}yachin/\">家賃が払えないとき</a>で「年金だけでは足りない」を選ぶと、今日やることと窓口で言う文が出ます。家賃の補助（住居確保給付金）は、仕事を失った人などが対象で、年金だけで暮らしている人は当たらないことが多いと考えられます（条件から見た当サイトの判断です。窓口で確かめてください）。</p>"),
    ("見守りのある住まいを探したいとき", "<p><a href=\"{up}tatenaoshi/#sumai\">住まいを落ち着かせたい・探し直したい</a>に、居住サポート住宅の探し方をまとめています。</p>"),
])}
</section>"""

WAKARANAI = f"""<section class="situation stack" id="wakaranai" aria-labelledby="wakaranai-h" tabindex="-1">
<h2 id="wakaranai-h">分からない・いくつも当てはまる</h2>
{today("地域包括支援センターか自立相談支援機関に、困っていることをそのまま話す", [
    ("相談先", "体や介護のことが中心なら<b>地域包括支援センター</b>、お金や住まいのことが中心なら<b>自立相談支援機関</b>。どちらに話しても、必要な窓口を教えてもらえるように、困っていることをそのまま伝えてください（当サイトの判断です）。"),
    ("地域包括支援センターの探し方", "市区町村の公式ページで「地域包括支援センター」を探すか、役所の代表番号で「住所の地域の地域包括支援センターを教えてください」と伝えます。"),
], act=f'<a class="btn primary" href="{e(ICHIRAN)}" rel="noopener">自立相談支援機関を探す（都道府県別の一覧）</a>')}
{say("wakaranai", "相談先でそのまま言う文",
     "年金で暮らしていて、お金や暮らしのことで困っています。何から相談すればよいか、一緒に考えてほしいです。")}
</section>"""

COMMON = f"""<h2 id="denwa">電話や外出が難しいとき</h2>
<ul>
<li>このページの「そのまま言う文」を、電話で読み上げるか、窓口で画面を見せてください。</li>
<li>耳が聞こえにくい・話しにくいときは、家族や知り合いに電話を頼んでかまいません。<a href="{{up}}sasaeru/denwa/">代わりに電話するときの手順（支える人へ）</a>を一緒に見てください。</li>
<li><b>電話も外出もむずかしく、頼める人もいないとき</b><br>文字で相談を始める方法があります。よりそいホットラインの<a href="https://comarigoto.jp/" rel="noopener">チャット相談</a>（毎日16時〜22時）では、暮らしの困りごとを文字で相談できます。始めるときに電話番号を入れる欄はありません（よりそいホットライン）。ファクス 0120-773-776（福島県からは 0120-375-727）でも相談を受け付けています。返事の方法と時間は、案内に書かれていません（よりそいホットライン）。厚生労働省の「すまこま。」には、24時間送れるメールのフォームがあります。返事がいつ来るかは案内に書かれていません。フォームには電話番号の欄があります。{a(SRC["sumakoma"][1], "すまこま。「初めての方へ」")}</li>
</ul>
<!--row-end-->
<p>「年金が増える」「給付金の手続きを代わりにする」などと言って、お金や口座の番号を求める電話や訪問には注意してください。困ったときは消費者ホットライン <a href="tel:188">188</a> に相談できます（消費者庁）。</p>

<p class="small">このページは、福祉や年金の専門家の監修を受けたものではありません。厚生労働省・日本年金機構・国土交通省などの資料を読んで、運営者がまとめたものです。受けられるかどうかと額は、それぞれの窓口が決めます。</p>
"""

BODY = "\n".join([
    "<p>年金だけでは暮らしが苦しいときに使える給付金や、相談できる窓口があります。</p>",
    TOOL, KYUFUKIN, KAIGO, SUMAI, WAKARANAI, COMMON,
])

SCRIPT = (_SCRIPT.replace("__SEIKATSUHI_TEST__", "__KOREI_TEST__")
          .replace("の案内を出しました。ほかの困りごとは", "の案内を出しました。ほかの場面は")
          .replace("「ほかの困りごとも見る」", "「ほかの場面も見る」")
          .replace("すべての困りごとの案内", "すべての場面の案内"))


# 押すと開く行にする節（2026-12-08 無駄取り。scripts/slim.py）。(id, 見出しの始まり) と、行の2行目に出す要点
ROWS = [('denwa', '電話や外出')]
ROW_KEYS = {'denwa': '電話を頼む方法、文字（チャット・ファクス・メール）で相談を始める方法。'}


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
<div class="brandrow topbar">{LOGO}<span class="brandname"><a class="brand" href="{up}">くらしの助け舟</a><span class="tag">年金で暮らす人へ</span></span><!--site-menu--></div>
<header class="hero hero-sub">
 <nav class="crumbs" aria-label="現在の場所"><a href="{up}">トップ</a><span aria-hidden="true">/</span><span aria-current="page">年金だけでは暮らせないとき</span></nav>
 <h1>年金だけでは<br>暮らせないとき<br><em>給付金と相談先</em></h1>
 <p class="lead">年金生活者支援給付金、介護や見守りの相談、住まい。いちばん近い場面を選ぶと、今日できる一歩と、窓口でそのまま言える文が出ます。</p>
</header>
<nav class="jumps-wrap" aria-label="このページの近道"><a class="urgent-jump" href="#kinkyu">寝場所・食べ物・命・暴力の相談先 ↓</a><div class="btn-row jumps"><a class="btn primary" href="#tool-h">場面を選ぶ ↓</a><a class="btn" href="#denwa">電話や外出が難しいとき ↓</a></div></nav>
{SAFETY.replace("{up}", up)}
<main id="main" class="prose">
{BODY.replace("{up}", up)}
<div class="guide-end"><p>必要なところから、一つずつ。</p><a class="btn" href="#tool-h">場面を選び直す</a></div>
<!--survey:korei-->
</main>
<footer class="foot">
 <p>このページは「くらしの助け舟」の案内です（{UPDATED}作成、{REVISED}更新）。制度の内容は、下の出典で確かめたものです。給付金の額は毎年度見直されます。申し込む前に、必ず窓口で確かめてください。</p>
 <p>このページは無償で提供しています。利用する人からお金を受け取ることはなく、書類を代わりに作ることもしません。役所や相談窓口の手続きに、当サイトの手数料はかかりません。「必ず給付金がもらえる」「年金が増える」などとうたって手数料を求める業者には注意してください。困ったときは、消費者ホットライン <a href="tel:188">188</a> に相談できます。</p>
 <p><a href="{up}unei.html">運営者と連絡先</a> ・ <a href="{up}seikatsuhi/">生活費が足りないとき</a> ・ <a href="{up}tatenaoshi/">暮らしを立て直す</a> ・ <a href="{up}sasaeru/">支える人へ</a> ・ <a href="{up}">トップ（くらしの助け舟）</a> ・ <a href="{up}news.html">支援の新着の一覧</a></p>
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
