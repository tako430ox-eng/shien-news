"""仕事を探す・学び直したい人向けの行動支援ページを作る（2026-12-05、初版）。

出力：pages/shigoto/index.html
（pages/ は build.py がそのまま公開先へ写す。サイトマップにも自動で載る）

もとにした計画：「再就職・学び直し支援 詳細計画と初版仕様」（外部で作られた設計提案、2026-12-03）と
発展ロードマップの段階6「本人が望む生活の安定と機会につなげる」。どこを採り、どこを変えたかは docs/shigoto.md。

文章はこのファイルの中にある。直すときはここを直して
  python scripts/make_shigoto.py
を実行し、できた pages/shigoto/ もいっしょに保存する。テスト TestShigoto（tests/test_shigoto.py）が一致を確かめる。

決まり（docs/shigoto.md に、案内と根拠の対応表がある）
- 制度について書くことは、公式資料で確かめたものだけ。確かめた資料は SRC に、確かめた日と一緒に書き、ページの下に出典として出す。
- 仕事や学び直しを、このサイトのほかの案内を使う条件にしない。休む・支援を受け続けることも選べると書く。
- 就職・収入・受講・給付を約束しない。「受講と給付は別に決まる」「勧められたことは決まったことではない」を書く。
- 「無料」は何が無料かを書く（受講料は無料、テキスト代などは自己負担）。月10万円の給付金は、条件と一緒にだけ書く。
- 当サイトの判断は「当サイトの判断です」と書く。
- 相談メモは、どこにも送らない。端末（localStorage、キー shigoto-memo-v1 の1件だけ）に残すのは、本人が「この端末に保存」を押したときだけ
  （2026-12-05 コタローさんが選んだ）。自動では保存しない。開いたときも自動では読み込まず、「続きを開く」を押したときだけ戻す。
  別のタブで消された記録を書き戻さない・別のタブの新しい保存を黙って上書きしない（docs/review-20261205-multitab.md と同じ考え方）。
  「保存した内容を消す」を押すと、一度も保存していなくても、削除の世代のキー shigoto-memo-epoch-v1 が端末に残る
  （乱数だけで、メモの中身も時刻も入らない。ただし、この変更の公開（2026-12-28）より前に押した端末には、次に押すまで、押した時刻の入った前の形の値が残る。
  docs/review-20261205-rereview.md の M1 と 2026-12-28 の追記）。
  書いていない欄はメモに出さない（「分からない」を勝手に埋めない）。
- ページを開いただけで外のサーバーに接続するものを入れない。
- 運営者が作っている別のサイト「ミチサキ」（職種ごとに、準備の時間・費用の目安を比べる）は、制度の出典ではない。
  出典（SRC）には入れず、「仕事ごとの準備を比べたいとき」の行（#kuraberu）で、別のサイトだと分かるように案内する。
  トップと入口のページの行は、ミチサキへ直接移る（2026-12-29 運営者が選んだ形）。開く前に知っておくことと消し方は、この行に置く。
  並びは、開く前に知っておくこと → 開くリンク → 消し方 → 数値の見方 → 確かめた日。
  ミチサキについて書くことは、ミチサキ自身のページ（ミチサキについて・試算の前提と限界・データの扱い）に書いてあることと、
  こちらで画面を動かして確かめたことだけにし、確かめた日を節の終わりに書く。ミチサキの説明だけが根拠の文には「ミチサキの説明」と付ける。
  数値は写さない（ミチサキの側で変わるため）。収入を約束する言い方をしない決まり（TestShigoto.test_no_promises）は
  この案内にも当てはめる：ミチサキが出す賃金の統計は、統計の平均で、個別の求人の条件ではない、とだけ書く。
  アドレスは config/site.json の sister_sites から読む。docs/michisaki.md
"""
from __future__ import annotations

import json
from pathlib import Path
from lib import sister_url_ok
from quick_exit import add_note, with_exit
from slim import fold_foot, fold_rows  # noqa: E402
from urgent_fold import fold_urgent

from make_seikatsuhi import SRC as SEI_SRC, a, e, facts, nexts, today
from make_shitsugyo import LOGO, SRC as SHI_SRC, say

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "pages" / "shigoto"
BASE = "https://tako430ox-eng.github.io/shien-news/"
PATH = "shigoto/"
UPDATED = "2026年12月5日"

# ---------------------------------------------------------------- 出典
# (名前, URL, 確かめた日)。このページで使う中身を名前に書く。
SRC = {
    "hwSoudan": ("厚生労働省：ハローワークの相談支援（希望条件に合った求人探し、応募書類の書き方、面接の受け答えを無料で支援。応募条件が合わないときの企業への条件確認や応募前の職場見学の調整、職業訓練の受講あっせん（受講料は無料、テキスト代などは自己負担）。来所の予約は不要）",
                 "https://www.mhlw.go.jp/stf/newpage_27742.html", "2026-12-05"),
    "hwList": SHI_SRC["hwList"],
    "hwis": ("ハローワークインターネットサービス（全国のハローワークで受け付けた求人の検索。オンラインでの求職申込みと求職者マイページ）",
             "https://www.hellowork.mhlw.go.jp/", "2026-12-05"),
    "hellotraining": ("厚生労働省：ハロートレーニングについて知る（離職者向けの公共職業訓練と求職者支援訓練。原則受講料無料、テキスト代は自己負担。求職申込み・職業相談 → 受講申込み → 面接・筆記試験等 → 受講あっせん）",
                      "https://www.mhlw.go.jp/hellotraining/about/", "2026-12-05"),
    "kyushoku": ("厚生労働省：求職者支援制度のご案内（訓練受講の要件、職業訓練受講手当 月10万円の要件：本人収入月8万円以下・世帯収入月30万円以下・世帯の金融資産300万円以下・出席など。訓練期間は2か月から6か月。給付金を受けずに無料の訓練だけ受けられる人もいる。過去6年以内に職業訓練受講給付金の支給を受けていないこと）",
                 "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/koyou_roudou/koyou/kyushokusha_shien/index.html", "2026-12-06"),
    "dvPlus": ("内閣府：DV相談＋（電話 0120-279-889 は24時間受付）",
               "https://soudanplus.jp/", "2026-12-06"),
    "kyouiku": ("厚生労働省：教育訓練給付制度（専門実践は経費の50%・年間上限40万円、特定一般は40%・上限20万円、一般は20%・上限10万円。条件を満たすと割合が上がる。指定講座は教育訓練講座検索システムで探せる）",
                "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/koyou_roudou/jinzaikaihatsu/kyouiku.html", "2026-12-05"),
    "kyouikuTetsuzuki": ("厚生労働省：教育訓練給付金 手続きの流れ（専門実践・特定一般は訓練前キャリアコンサルティングと受給資格確認が必要。一般・特定一般は修了日の翌日から1か月以内に支給申請。申請先はハローワーク）",
                         "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/koyou_roudou/jinzaikaihatsu/kyouiku_00014.html", "2026-12-05"),
    "hwKyouiku": ("ハローワークインターネットサービス：教育訓練給付制度（受講開始日時点で雇用保険の加入期間3年以上、初めての人は一般・特定一般1年以上・専門実践2年以上。離職した人は離職日の翌日から受講開始日まで1年以内。専門実践・特定一般の受給資格確認は受講開始日の2週間前まで。受講開始日の前日から3年以内に教育訓練給付金を受けた場合は支給されない。一般は20%で追加の支給なし。追加支給の申請は資格取得または就職のいずれか遅い日から、専門実践70%・特定一般50%は1か月以内、専門実践80%（賃金上昇）は別の期限。教育訓練支援給付金は専門実践（通信制・夜間制を除く）で受講開始時45歳未満などの要件、訓練期間中に失業状態の人に基本手当日額の60%、令和8年度末までの暫定措置）",
                  "https://www.hellowork.mhlw.go.jp/insurance/insurance_education.html", "2026-12-06"),
    "ippanQA": ("厚生労働省：Q&A～一般教育訓練給付金～（Q1・Q4。離職した人は受講開始日まで1年以内。妊娠・出産・育児・疾病・負傷などで引き続き30日以上受講を開始できないときは、その日数分（最大19年）適用対象期間を延長でき、合わせて最大20年以内。延長申請書を住居所を管轄するハローワークへ。延長後の適用対象期間の最後の日まで申請できるが早めが原則）",
                "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/0000197028.html", "2026-12-05"),
    "tokuteiPdf": ("ハローワーク：特定一般教育訓練の「教育訓練給付金」のご案内（PL080801保01。適用対象期間の延長は最大19年・合わせて最大20年以内。受給資格確認は受講開始日の2週間前まで。支給申請は修了日の翌日から1か月以内）",
                   "https://www.hellowork.mhlw.go.jp/doc/tokutei_ippan.pdf", "2026-12-05"),
    "senmonPdf": ("ハローワーク：専門実践教育訓練の「教育訓練給付金」のご案内（PL080801保02。適用対象期間の延長、受給資格確認は受講開始日の2週間前まで。支給申請は受講開始日から6か月ごとの期間の末日の翌日から1か月以内、修了日の属する期間は修了日の翌日から1か月以内）",
                  "https://www.hellowork.mhlw.go.jp/doc/senmonjissenkyouikukunrennokyuuhunogoannai.pdf", "2026-12-05"),
    "jikou": ("厚生労働省・都道府県労働局・ハローワーク：申請期限が過ぎたことにより給付を受けられなかった方へ（雇用保険の給付金は、2年の時効の期間内であれば、支給申請が可能です。LL071001保01。一般教育訓練の教育訓練給付金は、修了日の翌日から1か月以内が申請期限、2年を経過する日が時効。2026-12-06 旧資料 001465318.pdf が取得できず差し替え）",
              "https://www.mhlw.go.jp/content/001571595.pdf", "2026-12-06"),
    "jobtag": ("厚生労働省：職業情報提供サイト（job tag）個人での利用（仕事の内容・スキル・資格などから職業を検索、経験した職業と希望する職業の比較、職業興味検査など）",
               "https://shigoto.mhlw.go.jp/User/personaluse", "2026-12-05"),
    "jobcard": ("厚生労働省：マイジョブ・カード 求職者の方へ（職歴やスキルの整理、履歴書・職務経歴書の作成・編集。作成・編集にはアカウント登録が必要）",
                "https://www.job-card.mhlw.go.jp/guidance/jobseeker", "2026-12-05"),
    "icc": ("厚生労働省委託事業 キャリア形成・リスキリング推進事業：個人向けの無料キャリアコンサルティング（在職者と求職者。対面かオンライン、1回60分。ジョブ・カードは書ける部分までで申し込める。職業紹介は行わない）",
            "https://carigaku.mhlw.go.jp/icc/", "2026-12-14"),
    "mothers": ("厚生労働省：マザーズハローワーク事業（子ども連れで来所できる、キッズコーナー、子育てに理解のある企業の求人、保育所が決まっていなくても相談できる、オンライン相談、利用は無料）",
                "https://www.mhlw.go.jp/stf/newpage_21046.html", "2026-12-05"),
    "saposute": ("厚生労働省：地域若者サポートステーション（働くことに悩みを抱えている15歳から49歳までの人の就労を支援。令和7年4月現在、全国179か所）",
                 "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/koyou_roudou/jinzaikaihatsu/saposute.html", "2026-12-05"),
    "saposuteNet": ("サポステ・ネット（厚生労働省）：サポステとは（仕事も学校もしていない15歳〜49歳。個別相談は無料。職場体験、コミュニケーション講座、就職後の相談。電話かメールで予約）",
                    "https://saposute-net.mhlw.go.jp/about.html", "2026-12-05"),
    "konkyu": ("厚生労働省：生活困窮者自立支援制度（自立相談支援で一緒に支援プランを作る。就労準備支援は、すぐに働くことが難しい人に原則1年、プログラムに沿って支援。いわゆる中間的就労）",
               "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/0000059425.html", "2026-12-05"),
    "ichiran": SEI_SRC["ichiran"],
    "hwEnchou": SHI_SRC["hwEnchou"],
    "sumakoma": SEI_SRC["sumakoma"],
    "mhlwTel": SEI_SRC["mhlwTel"],
}

TITLE = "仕事を探す・学び直すとき、次の一歩と相談先"
DESC = ("再就職したい、学び直したい、どんな働き方なら続けられるか迷っている人へ。したいことを選ぶと、今日できる一歩と、ハローワークなどでそのまま言える文が出ます。"
        "職業訓練（受講料は原則無料、テキスト代は自己負担）、求職者支援制度、教育訓練給付金の条件と手続きの期限、job tag・ジョブ・カード・無料キャリアコンサルティングの使い方。"
        "相談に持っていくメモも作れます（送りません。端末に残すのは保存を押したときだけ）。厚生労働省などの資料で確かめました。")

HWLIST = SRC["hwList"][1]
HWIS = SRC["hwis"][1]
ICC = SRC["icc"][1]
ICHIRAN = SRC["ichiran"][1]
JOBTAG = SRC["jobtag"][1]
# 運営者が作っている別のサイト（出典ではない。アドレスは config/site.json の sister_sites の1か所に書く）
def sister_url(name: str, sites=None) -> str:
    """別のサイトのアドレスを config から読む。sites は、テストで設定を差し替えるときだけ渡す。"""
    if sites is None:
        sites = json.loads((ROOT / "config" / "site.json").read_text(encoding="utf-8")).get("sister_sites", [])
    for st in sites if isinstance(sites, list) else []:
        if isinstance(st, dict) and st.get("name") == name:
            if not sister_url_ok(st.get("url")):
                raise ValueError(f"config/site.json の sister_sites（{name}）：url は https:// で始まる、空白のないアドレスを書いてください")
            return st["url"]
    raise ValueError(f"config/site.json の sister_sites に「{name}」がありません。サイトの名前を変えたときは、このファイルの sister_url の呼び出しと"
                     "本文の名前も直してください。案内をやめるときは、案内の節（#kuraberu）と場面からの案内（KURABERU_POINTER）を先に外してください。docs/michisaki.md")


MICHISAKI = sister_url("ミチサキ")
# 場面の「続けて確かめること」から、下の案内の行（#kuraberu）へつなぐ1項目（経験を生かす・学びながら探す・職業訓練の3つの場面に置く）
KURABERU_POINTER = ("ほかの仕事とも比べてみたいとき",
                    '<p>いろいろな職種の、準備にかかる時間と費用の目安を比べられる別のサイトを、<a href="#kuraberu">仕事ごとの準備を比べたいとき</a>で案内しています。</p>')

# ---------------------------------------------------------------- 緊急の案内（本文より前）
SAFETY = f"""<div class="notice" id="kinkyu">
<p class="notice-h">今月の生活費や住まいが足りないとき</p>
<p>仕事探しや学び直しと<b>同時に</b>、生活の相談ができます。仕事が決まるまで待たなくてかまいません（当サイトの判断です）。</p>
<ul>
<li>今夜寝る場所がない：<a href="{{up}}seikatsuhi/#nerubasho">今夜寝る場所がないときの案内</a></li>
<li>食べ物・お金・支払い・借金：<a href="{{up}}seikatsuhi/">生活費が足りないとき</a></li>
<li>家賃：<a href="{{up}}yachin/">家賃が払えないとき</a></li>
<li>辞めた直後の健康保険・年金・失業給付（期限があります）：<a href="{{up}}shitsugyo/">仕事を失った・辞めたとき</a></li>
</ul>
<p class="notice-h">命の危険があるとき</p>
<ul>
<li>暴力などの危険が迫り、警察にすぐ来てほしいとき：<a href="tel:110">110番</a></li>
<li>けがや急病で、救急車が必要なとき：<a href="tel:119">119番</a></li>
<li>夫・妻・パートナーなどの暴力から逃げたいとき：DV相談＋ <a href="tel:0120279889">0120-279-889</a>（電話は24時間受付。内閣府）。暴力から離れたあとの手続きは<a href="{{up}}hanarete/">暴力から離れたあと</a>にあります。</li>
<li>死にたいほどつらいとき・話を聞いてほしいとき：よりそいホットライン <a href="tel:0120279338">0120-279-338</a>（24時間）。ほかの<a href="https://www.mhlw.go.jp/mamorouyokokoro/soudan/tel" rel="noopener">電話の相談窓口</a>もあります（まもろうよ こころ・厚生労働省）。</li>
</ul>
</div>"""
SAFETY = add_note(SAFETY, 'このページで保存した相談メモも消えません。消すときは、相談メモの「保存した内容を消す」を押してください。')

# ---------------------------------------------------------------- したいことを選ぶ（リンクなので、スクリプトが動かなくても使える）
# (id, 入口の名前, 説明, メモの「相談で確かめたいこと」)
CHOICES = [
    ("keiken", "今ある経験を生かして仕事を探したい", "ハローワークで、応募できる仕事を相談する",
     ["今の経験で応募できる仕事はあるか", "応募書類と面接の準備"]),
    ("heikou", "仕事を探しながら、足りない部分を学びたい", "気になる仕事で求められることを確かめる",
     ["気になる仕事で求められること", "今の経験で足りていること・足りないこと", "足りない部分を、どう学べばよいか"]),
    ("kunren", "職業訓練や学び直しを考えたい", "受講料・生活費・条件をハローワークで聞く",
     ["受講できる条件と選考", "受講料以外の自己負担と、払う時期", "受講中の生活費と、給付金の条件（受講と給付は別に決まる）"]),
    ("hatarakikata", "どんな働き方なら続けられるか相談したい", "時間・体調・子育てなどの条件から考える",
     ["条件に合う仕事の探し方", "使える相談先"]),
    ("mada", "まだ決まっていない・今は休みたい", "決めないままでも相談できる",
     ["何から考えればよいか"]),
]

TOOL = (
    '<section id="tool" class="stack" aria-labelledby="tool-h">\n'
    '<h2 id="tool-h">今、考えていることを選ぶ</h2>\n'
    '<p class="small">あとで選び直せます。選んだ内容はどこにも送りません。</p>\n'
    '<ul class="links choices">'
    + "".join(f'<li class="tool"><a href="#{k}" data-pick="{k}">{t}</a><span class="small">{d}</span></li>' for k, t, d, _ in CHOICES)
    + '</ul>\n'
    '<p><a href="#memo">相談に持っていくメモを作る ↓</a></p>\n'
    '<p id="resumeTop" hidden><a href="#memo"><b>前に保存した相談メモの続きを開く ↓</b></a></p>\n'
    '<p><a href="#denwa">電話や外出が難しいときの相談の始め方 ↓</a></p>\n'
    '<p class="btn-row" id="showAllRow" hidden><button type="button" class="btn" id="showAll">ほかの選び方も見る</button></p>\n'
    '<p class="status small" id="status" role="status"></p>\n'
    '</section>'
)

BTN_HW = f'<a class="btn primary" href="{e(HWLIST)}" rel="noopener">近くのハローワークを探す（都道府県から）</a>'

# ---------------------------------------------------------------- 1. 今ある経験で探す
KEIKEN = f"""<section class="situation stack" id="keiken" aria-labelledby="keiken-h" tabindex="-1">
<h2 id="keiken-h">今ある経験を生かして仕事を探したい</h2>
{today("ハローワークで、今の経験で応募できる仕事を相談する", [
    ("相談先", "住んでいる地域の<b>ハローワーク</b>。来所の予約は要りません。相談は無料です（厚生労働省）。"),
    ("相談できること", "希望の条件に合う求人探し、応募書類の書き方、面接の受け答え。求人の応募条件が合わないときに会社へ条件を確かめたり、応募前の職場見学を調整したりもします（厚生労働省）。"),
    ("持っていくもの", "下の<a href=\"#memo\">相談メモ</a>があると話しやすくなります。全部埋まっていなくてかまいません（当サイトの判断です）。"),
], act=BTN_HW, aux=a(HWIS, "求人を自分で探す（ハローワークインターネットサービス）"))}
{say("keiken", "ハローワークでそのまま言う文",
     "再就職を考えています。今までの経験で応募できる仕事があるか相談したいです。働ける時間や通勤の条件も一緒に整理したいです。")}
{nexts([
    ("求人を見るときに分けて見ること", "<ul><li>必ず要る資格・経験</li><li>あれば歓迎されること</li><li>入ってから教えてもらえること</li><li>書いていなくて、応募の前に聞きたいこと（勤務時間、休み、通勤、研修など）</li></ul>"
     "<p>歓迎されることを満たしていないだけで、応募できないとは限りません。応募できるかは、ハローワークか求人を出した会社に確かめてください（当サイトの判断です）。</p>"),
    ("経験の整理や応募書類を一人で進めたいとき", f"<p>{a(SRC['jobcard'][1], 'マイジョブ・カード（厚生労働省）')}で、職歴やスキルを整理し、履歴書・職務経歴書を作れます。作成・編集にはアカウント登録が必要です（厚生労働省）。登録したくないときは、ハローワークで応募書類の相談をするか、下の相談メモを使ってください。</p>"),
    ("失業給付を受けている人", "<p>受け取っている間に、アルバイトや試用期間などで働いたときは、必ず申告してください。手続きと期限は<a href=\"{up}shitsugyo/#hellowork\">仕事を失った・辞めたときの「ハローワークで失業給付」</a>にまとめています。</p>"),
    KURABERU_POINTER,
])}
</section>"""

# ---------------------------------------------------------------- 2. 探しながら学ぶ
HEIKOU = f"""<section class="situation stack" id="heikou" aria-labelledby="heikou-h" tabindex="-1">
<h2 id="heikou-h">仕事を探しながら、足りない部分を学びたい</h2>
{today("気になる仕事で、求められていることを確かめる", [
    ("調べる先", "<b>job tag</b>（厚生労働省の職業情報提供サイト）で、仕事の内容や必要な知識・技能を調べられます。経験した仕事と希望する仕事を比べることもできます（厚生労働省）。"),
    ("相談先", "実際の求人で何が求められているかは、ハローワークで求人を見ながら相談できます（厚生労働省）。"),
    ("注意", "同じ職業名でも、職場によって仕事の中身や条件は違います。調べた結果で、向いている仕事が決まるわけではありません（当サイトの判断です）。"),
], act=f'<a class="btn primary" href="{e(JOBTAG)}" rel="noopener">仕事の内容を調べる（job tag）</a>',
   aux=a(HWLIST, "近くのハローワークを探す（都道府県から）"))}
{say("heikou", "ハローワークでそのまま言う文",
     "仕事を探しながら、足りない部分を学ぶことも考えています。気になっている仕事で求められることと、今の経験で足りていることを一緒に確かめたいです。")}
{nexts([
    ("足りない部分をどう学ぶか", "<p>短い練習で足りるか、入ってからの研修で学べるか、講座が要るかは、仕事と人によって違います。講座に申し込む前に、ハローワークで「この仕事に応募するには、何を学べばよいですか」と聞いてください（当サイトの判断です）。職業訓練は<a href=\"#kunren\">職業訓練や学び直しを考えたい</a>にまとめています。</p>"),
    ("経験や希望の整理を、人と一緒にしたいとき", f"<p>{a(ICC, '無料のキャリアコンサルティング（厚生労働省の委託事業）')}を、仕事をしている人も探している人も受けられます。対面かオンラインで、1回60分です。ジョブ・カードを事前に作ることになっていますが、書ける部分までで申し込めます。職業紹介はしていません（厚生労働省委託事業）。回数や予約の条件は、申し込むときに確かめてください。学生の人は、学校のキャリアセンターや進路指導の窓口に相談するよう案内されています（厚生労働省委託事業）。</p>"),
    KURABERU_POINTER,
])}
</section>"""

# ---------------------------------------------------------------- 3. 職業訓練・学び直し
KUNREN = f"""<section class="situation stack" id="kunren" aria-labelledby="kunren-h" tabindex="-1">
<h2 id="kunren-h">職業訓練や学び直しを考えたい</h2>
{today("ハローワークで、職業訓練について聞く", [
    ("相談先", "住所地のハローワーク。職業訓練（ハロートレーニング）は、ハローワークで求職の申込みと相談をし、受講の申込み、面接や筆記試験などを経て、受講のあっせんを受けてから始まります（厚生労働省）。"),
    ("費用", "受講料は原則無料です。<b>テキスト代は自己負担</b>です（厚生労働省）。"),
    ("聞くこと", "どんな訓練があるか、募集の時期と選考、通う日と時間、自己負担、訓練中の生活費。"),
], act=BTN_HW, aux=a(SRC["hellotraining"][1], "ハロートレーニングの説明（厚生労働省）"))}
{say("kunren", "ハローワークでそのまま言う文",
     "職業訓練を考えています。受講できる条件、学ぶ内容、自己負担、受講中の生活費、修了したあとに目指せる仕事を確かめたいです。")}
{nexts([
    ("雇用保険の失業給付を受けている人", "<p>主に雇用保険を受けている人のための職業訓練（公共職業訓練の離職者訓練）があります（厚生労働省）。受けられるか、受講中の失業給付がどうなるかは、ハローワークで聞いてください。</p>"),
    ("雇用保険を受けられない人・受け取りが終わった人：求職者支援制度",
     facts([
         ("対象", "ハローワークに求職の申込みをしていて、雇用保険の被保険者や受給資格者でない人。ハローワークが、職業訓練などの支援が必要と認めた人（厚生労働省）。収入の少ないパートなどで働きながら、正社員を目指す人も対象になる場合があります（厚生労働省）。"),
         ("訓練", "受講料が無料の職業訓練（求職者支援訓練）。期間は2か月から6か月です（厚生労働省）。"),
         ("給付金", "条件を満たすと、訓練の間<b>月10万円</b>の給付金（職業訓練受講手当）が出ます。主な条件：本人の収入が月8万円以下、世帯の収入が月30万円以下、世帯の金融資産が300万円以下、訓練の日に出席する（やむを得ない理由で休んだときも8割以上の出席）、過去6年以内にこの給付金を受けていない、など（厚生労働省）。"),
         ("注意", "給付金の条件に当たらなくても、無料の訓練だけ受けられる場合があります（厚生労働省）。受講できるかと、給付金を受けられるかは、別々に決まります。"),
     ]) + "<p>出席の条件の例外や交通費だけを受けられる場合は、<a href=\"{up}shitsugyo/#kyushoku\">仕事を失った・辞めたときの「求職者支援制度」</a>に書いています。</p>"),
    ("自分で講座を選んで学びたい：教育訓練給付金",
     facts([
         ("しくみ", "厚生労働大臣が指定した講座を受けたとき、払った受講料などの一部が支給されます。一般は20%（上限10万円）、特定一般は40%（上限20万円）、専門実践は50%（年間上限40万円）です。特定一般と専門実践は、修了後に資格を取って就職するなどの条件を満たすと割合が上がります（一般は上がりません。厚生労働省・ハローワーク）。"),
         ("対象", "受講を始める日に、雇用保険に入っていた期間が3年以上（初めて受ける人は、一般・特定一般は1年以上、専門実践は2年以上）。辞めた人は、辞めた日の翌日から受講を始める日まで<b>原則1年以内</b>です（ハローワーク）。受講を始める日の前日から3年以内に教育訓練給付金を受けたことがある人は、支給されません（ハローワーク）。"),
         ("1年を過ぎそうなとき", "妊娠・出産・育児・病気・けがなどで、続けて30日以上受講を始められなかった人は、その日数の分だけ期間を延ばせます（延ばせるのは最大19年）。住所地のハローワークに延長の申請書を出します。早めに出すのが原則です（厚生労働省・ハローワーク）。1年を過ぎていても、自分で対象外と決めず、ハローワークで確かめてください。"),
         ("受講の前", "特定一般と専門実践は、訓練前キャリアコンサルティングを受け、<b>受講を始める日の原則2週間前まで</b>にハローワークで受給資格確認の手続きをします（ハローワーク・厚生労働省）。期限が近くても、自分で間に合わないと決めず、ハローワークで確かめてください。"),
         ("受講中", "専門実践は、受講を始めた日から6か月ごとの期間が終わるたびに、その翌日から1か月以内に支給の申請をします（厚生労働省・ハローワーク）。"),
         ("失業中に専門実践を受けるとき", "受講を始めるときに45歳未満などの条件に当たり、訓練の間に失業している人は、受講中に基本手当の日額の60%にあたる<b>教育訓練支援給付金</b>が出る場合があります。通信制・夜間制の講座は対象外です。令和8年度末（令和9年3月31日）までに受講を始める人が対象の、期限付きの仕組みです（ハローワーク）。受講前の手続きと一緒に、ハローワークで確かめてください。"),
         ("修了したあと", "支給の申請は、原則として修了した日の翌日から<b>1か月以内</b>です（一般・特定一般・専門実践。厚生労働省）。過ぎてしまったときも、すぐハローワークに相談してください。一般教育訓練の給付金は、申請期限を過ぎても、修了日の翌日から2年の時効までは申請できると案内されています（厚生労働省）。"),
         ("資格を取って就職したとき", "特定一般と専門実践の割合が上がる分は、修了したときの申請とは<b>別に申請</b>します。資格を取った日と就職した日の遅いほうから<b>1か月以内</b>です。専門実践で賃金が上がったときの分は、さらに別の期限があります。就職が決まったら、すぐハローワークで確かめてください（ハローワーク）。"),
         ("注意", "指定講座を選んだだけでは、受けられるかは決まりません。受講料を払う時期と、給付金が出る時期は違います。当てはまるか分からないときは、申し込む前に住所地のハローワークで確かめてください。"),
     ]) + f"<p>{a('https://www.kyufu.mhlw.go.jp/kensaku/', '指定講座を探す（教育訓練講座検索システム・厚生労働省）')}</p>"),
    ("申し込む前に確かめること",
     "<ul><li>目指す仕事と、この講座で学べること</li><li>受講料以外にかかるお金（テキスト・交通・パソコンなど）と、払う時期</li><li>募集の締め切り、始まる日、通う日と時間</li>"
     "<li>受講中の生活費と、修了してから最初の給料が入るまでの見通し</li><li>給付金の対象か、受講前に要る手続き（受講できるかとは別に決まります）</li><li>出席の条件と、育児・介護・体のことと両立できるか</li><li>続けられなくなったときの相談先と、払ったお金の扱い</li></ul>"
     "<p>全部に答えが出ていても、受講・給付・採用が決まったわけではありません。分からないところを相談先で確かめるための一覧です（当サイトの判断です）。</p>"),
    ("受講中の生活費が心配なとき", "<p>訓練を考えることと、生活の相談は同時にできます。<a href=\"{up}seikatsuhi/#tarinai\">毎月の生活費が足りないとき</a>の自立相談支援機関に、「職業訓練を考えていて、その間の生活費が心配です」と伝えてください。家賃は<a href=\"{up}yachin/\">家賃が払えないとき</a>にまとめています。</p>"),
    KURABERU_POINTER,
])}
</section>"""

# ---------------------------------------------------------------- 4. 働き方から考える
HATARAKIKATA = f"""<section class="situation stack" id="hatarakikata" aria-labelledby="hatarakikata-h" tabindex="-1">
<h2 id="hatarakikata-h">どんな働き方なら続けられるか相談したい</h2>
{today("できること・難しいことを書き出して、相談する", [
    ("相談先", "ハローワークで、働ける時間・通勤・体調・家族の事情などの条件を伝えて、仕事の探し方を相談できます（厚生労働省）。経験や希望を整理する相談だけなら、無料のキャリアコンサルティングも使えます。対面かオンラインで、職業紹介はしていません（厚生労働省委託事業）。"),
    ("伝え方", "病名や家族の事情を詳しく言わなくても、「長い時間の立ち仕事は難しい」「夕方までに帰りたい」のように、条件だけを伝えられます（当サイトの判断です）。"),
], act=f'<a class="btn primary" href="{e(ICC)}" rel="noopener">無料のキャリアコンサルティングを見る</a>',
   aux=a(HWLIST, "近くのハローワークを探す（都道府県から）"))}
{say("hatarakikata", "相談先でそのまま言う文",
     "どんな働き方なら続けられるか相談したいです。働ける時間や通勤などの条件を伝えるので、合う仕事の探し方を一緒に考えてほしいです。")}
{nexts([
    ("子育てをしながら働きたい", f"<p>{a(SRC['mothers'][1], 'マザーズハローワーク・マザーズコーナー（厚生労働省）')}では、子ども連れで相談でき、子育てに理解のある会社の求人を紹介しています。保育所が決まっていなくても相談できます。オンラインの相談もあり、利用は無料です（厚生労働省）。</p>"),
    ("15〜49歳で、仕事も学校もしていない", f"<p>{a(SRC['saposuteNet'][1], '地域若者サポートステーション（サポステ）')}は、働くことに悩んでいる人の相談を受けています。個別の相談は無料で、職場体験やコミュニケーションの講座、就職したあとの相談もあります。近くのサポステに電話かメールで予約します（厚生労働省）。全国に179か所あります（令和7年4月現在、厚生労働省）。</p>"),
    ("すぐに働くのが難しい・生活のことも相談したい", f"<p>{a(ICHIRAN, '自立相談支援機関')}で、困っていることを話すと、一緒に支援の計画を作ります。すぐに働くのが難しい人には、原則1年、プログラムに沿って働く準備を支える「就労準備支援」や、その人に合った作業をしながら支える「就労訓練」（いわゆる中間的就労）があります（厚生労働省）。地域で行っているかは、窓口で確かめてください。</p>"),
])}
</section>"""

# ---------------------------------------------------------------- 5. まだ決まっていない・休みたい
MADA = f"""<section class="situation stack" id="mada" aria-labelledby="mada-h" tabindex="-1">
<h2 id="mada-h">まだ決まっていない・今は休みたい</h2>
{today("決めないまま、今の状況を話す", [
    ("相談先", "仕事のことだけなら、無料のキャリアコンサルティング（ジョブ・カードは書ける部分までで申し込めます。厚生労働省委託事業）。生活の困りごとも一緒のときは、自立相談支援機関です（厚生労働省）。"),
    ("休むこと", "体や生活を立て直すために休む、今は支援を受け続ける、というのも一つの選び方です。住居確保給付金のように、決められた求職活動が条件の支援を受けている人は、休む前に担当の人に伝えてください（当サイトの判断です）。このサイトでは、仕事や学び直しを、ほかの案内を使う条件にしていません（当サイトの判断です）。"),
], act=f'<a class="btn primary" href="{e(ICHIRAN)}" rel="noopener">自立相談支援機関を探す（都道府県別の一覧）</a>',
   aux=a(ICC, "無料のキャリアコンサルティング（厚生労働省の委託事業）"))}
{say("mada", "相談先でそのまま言う文",
     "仕事のことで迷っていて、まだ何をしたいか決まっていません。今の状況を話して、何から考えればよいか一緒に整理したいです。")}
{nexts([
    ("失業給付を受けている人が、しばらく働けないとき", "<p>失業給付は、働ける状態で仕事を探していることが条件です。病気・けが・妊娠・出産・育児などで30日以上働けないときは、受け取れる期間を延ばす手続きがあります（ハローワーク）。<a href=\"{up}shitsugyo/#hellowork\">仕事を失った・辞めたときの「ハローワークで失業給付」</a>に手続きをまとめています。</p>"),
    ("病気やけがで働けない・休みたいとき", "<p>休んでいる間の収入（傷病手当金）、医療費の負担を軽くする制度、障害年金の相談先は、<a href=\"{up}byouki/\">病気やけがで働けないとき</a>にまとめています。</p>"),
    ("休みながら相談を続けたいとき", "<p>仕事のことを決めないまま、家計や住まい、人とのつながりの相談を続ける道を<a href=\"../tatenaoshi/#yasumu\">暮らしを立て直す・続けるとき</a>にまとめています。</p>"),
    ("あとで考えたくなったら", "<p>このページの<a href=\"#tool-h\">選ぶところ</a>から、いつでも選び直せます。</p>"),
])}
</section>"""

# ---------------------------------------------------------------- 相談メモ（送らない。端末に残すのは「この端末に保存」を押したときだけ）
MEMO_PLAIN = ["今、相談したいこと（上の5つのどれか、または分からない）", "収入が必要な時期（今月が厳しい・数か月のうち・今は急がない・分からない）",
              "これまでしてきた作業（職業名でなくてかまいません）", "働くときに大切な条件・難しいこと", "学ぶ場合の条件（通える時間・費用・パソコンなど）",
              "気になる仕事・求人・講座", "手伝ってほしいこと"]

INCOME = [("kongetsu", "今月が厳しい"), ("sukagetsu", "数か月のうちに必要"), ("isoganai", "今は急がない"), ("wakaranai", "分からない")]
FIELDS = [  # (id, ラベル, 例, 複数行か)
    ("m_sagyo", "これまでしてきた作業（職業名でなくてかまいません）", "例：接客、発注、データ入力、清掃、日程の調整", True),
    ("m_joken", "働くときに大切な条件・難しいこと", "例：働ける時間、通勤、休み、体のこと", True),
    ("m_manabu", "学ぶ場合の条件", "例：通える時間、費用、パソコンやスマホ", True),
    ("m_ki", "気になる仕事・求人・講座", "例：求人の名前やアドレス", False),
    ("m_tetsudai", "手伝ってほしいこと", "例：仕事選び、応募書類、費用のこと", True),
]
# 相談したあとの記録（2026-12-05 コタローさんが保存ありを選んだのに合わせて足した。GPT の着手仕様 6.2 の状態7つと日付の種類）
STATUS = [("mada", "まだ相談していない"), ("junbi", "相談の準備をしている"), ("matsu", "返事や予定を待っている"), ("komaru", "進められず困っている"),
          ("kimatta", "次にすることが決まった"), ("yasumu", "今は休む"), ("owaru", "この相談はいったん終える")]
DATE_KIND = [("yoyaku", "窓口との予約"), ("henji", "窓口が言った返事の予定"), ("kigen", "通知に書かれた期限"), ("jibun", "自分で決めた確認の日")]
AFTER_FIELDS = [
    ("a_where", "相談した先・日付", "例：〇〇ハローワーク、12月8日", False),
    ("a_heard", "聞いたこと", "窓口で言われたことを、自分の言葉で", True),
    ("a_next", "次にすること", "例：離職票のコピーを持っていく", True),
]
# 状態ごとに、このページの中の手助けへのリンク（文は固定。HTML として作る）
STATUS_HINT = {
    "junbi": '電話や外出が難しいときは<a href="#denwa">相談の始め方</a>を見てください。',
    "matsu": '<a href="#ato-matsu">「返事を待っている」</a>の聞き方を見てください。',
    "komaru": '<a href="#ato-shorui">書類がそろわない</a>・<a href="#ato-betsu">別の窓口を案内された</a>・<a href="#denwa">電話や外出が難しい</a>ときの説明があります。',
    "yasumu": '休むことも一つの選び方です。生活のことは<a href="#mada">「まだ決まっていない・今は休みたい」</a>の相談先へ。',
    "owaru": '希望や条件が変わったら、<a href="#tool-h">選ぶところ</a>からいつでも選び直せます。',
}


def radios(name: str, legend: str, opts: list[tuple[str, str]]) -> str:
    rows = "".join(f'<label class="opt"><input type="radio" name="{name}" value="{v}"><span>{t}</span></label>' for v, t in opts)
    # 選んだあとで、この項目だけ未選択に戻せる（「分からない」に置き換えない。2026-12-05 公開版レビュー R4）
    unset = f'<p class="btn-row"><button type="button" class="btn ghost" data-unset="{name}" aria-label="「{legend}」の選択を外す" hidden>選択を外す</button></p>'
    return f'<fieldset><legend>{legend}</legend><div class="opts">{rows}</div>{unset}</fieldset>'


def field(fid: str, label: str, hint: str, multi: bool, kind: str = "text") -> str:
    box = (f'<textarea id="{fid}" rows="3" aria-describedby="{fid}_h"></textarea>' if multi
           else f'<input type="date" id="{fid}" aria-describedby="{fid}_h">' if kind == "date"
           else f'<input type="text" class="wide" id="{fid}" aria-describedby="{fid}_h">')
    return f'<div class="field"><label for="{fid}">{label}</label><span class="small" id="{fid}_h">{hint}</span>{box}</div>'


MEMO = (
    '<section id="memo" class="stack" aria-labelledby="memo-h">\n'
    '<h2 id="memo-h">相談に持っていくメモを作る（書ける所だけ）</h2>\n'
    '<p>相談の前に、次のことを書き出しておくと話しやすくなります。全部埋まっていなくてかまいません。名前・住所・病名は書かなくてかまいません。</p>\n'
    '<ul id="memoPlain">' + "".join(f"<li>{t}</li>" for t in MEMO_PLAIN) + '</ul>\n'
    '<div id="memoForm" class="choose" hidden>\n'
    '<div class="box" id="resumeBox" hidden><p><b>この端末に、前に保存した相談メモがあります</b></p><p id="resumeWhen"></p>'
    '<p class="btn-row"><button type="button" class="btn primary" id="resumeOpen">続きを開く</button> <button type="button" class="btn" id="resumeDelete">保存した内容を消す</button></p></div>\n'
    '<p class="small">書いた内容は、どこにも送りません。この端末に残すのも、下の「この端末に保存」を押したときだけです。保存しないと、ページを閉じたり読み込み直したりしたときに消えます。このサイトのほかのページにも引き継がれません。</p>\n'
    + radios("m_want", "今、相談したいこと", [(k, t) for k, t, _, _ in CHOICES[:4]] + [("mada", "まだ決まっていない・分からない")]) + "\n"
    + '<div class="box" id="wantDiff" hidden><p id="wantDiffMsg"></p><p class="btn-row"><button type="button" class="btn" id="wantDiffYes"></button></p></div>\n'
    + radios("m_income", "収入が必要な時期", INCOME) + "\n"
    + "\n".join(field(*f) for f in FIELDS) + "\n"
    '<h3 id="after-h">相談したあとで（書ける所だけ）</h3>\n'
    + radios("a_status", "今の状態", STATUS) + "\n"
    '<p class="small" id="aHint" role="status"></p>\n'
    + "\n".join(field(*f) for f in AFTER_FIELDS) + "\n"
    + field("a_date", "次の日付", "分かっていなければ空のままで", False, "date") + "\n"
    + radios("a_kind", "その日付は何の日ですか", DATE_KIND) + "\n"
    '<div class="say memo-out"><p class="say-h">相談メモ（見せる前に読み直してください）</p><p id="memoText" class="memo-text"></p>'
    '<p class="btn-row"><button type="button" class="copy" data-copy="memoText">メモをコピー</button> <button type="button" class="copy" id="memoPrint">メモだけを印刷</button> <span class="copy-msg" role="status"></span></p></div>\n'
    '<div class="save-box stack" id="saveBox"><p class="save-state" id="saveState" role="status">まだ保存していません。</p>'
    '<p class="btn-row"><button type="button" class="btn" id="saveBtn">この端末に保存</button> <button type="button" class="btn" id="saveDelete">保存した内容を消す</button></p>'
    '<div id="overwriteRow" class="notice" hidden><p id="overwriteMsg"></p><p class="btn-row"><button type="button" class="btn" id="overwriteYes">上書きして保存</button> <button type="button" class="btn" id="overwriteNo">やめる</button></p></div>'
    '<p class="small">保存すると、このブラウザに残り、次にこのページを開いたときに「続きを開く」で戻せます。人と共用の端末では保存しないか、使い終わったら「保存した内容を消す」を押してください。消すと、消したことを示す短い印がこのブラウザに残ります（選んだ内容や書いた内容は入りません。このサイトの画面には出ません）。印刷した紙、コピーした先、閲覧履歴は、ここでは消えません。ブラウザの設定や空き容量によっては、保存した内容が消えることがあります。</p></div>\n'
    '<p class="btn-row"><button type="button" class="btn" id="memoClear">画面の内容を消す（保存した内容は残ります）</button></p>\n'
    '</div>\n'
    '</section>'
)

# ---------------------------------------------------------------- 共通：電話や外出が難しい・相談のあとで
COMMON = f"""<h2 id="denwa">電話や外出が難しいとき</h2>
<ul>
<li>このページの「そのまま言う文」を、電話で読み上げるか、窓口で画面を見せてください。</li>
<li>ハローワークの求職の申込みは、{a(HWIS, "ハローワークインターネットサービス")}からオンラインでもできます。求職者マイページを開くと、ハローワークなどからのメッセージを受け取れます（ハローワークインターネットサービス）。</li>
<li>無料のキャリアコンサルティングは、オンラインでも受けられます（厚生労働省委託事業）。</li>
<li><b>電話も外出もむずかしく、頼める人もいないとき</b><br>生活の困りごとも一緒なら、厚生労働省の「すまこま。」に、メールのフォームで相談を始められます。メールは24時間送れます。返事がいつ来るかは、案内に書かれていません。{a(SEI_SRC["sumakoma"][1], "すまこま。「初めての方へ」")} すまこま。のフォームには電話番号の欄があり、窓口へつなぐときは名前や電話番号を聞かれます。<b>電話番号を持っていない・使えない</b>ときは、よりそいホットラインの{a("https://comarigoto.jp/", "チャット相談")}（毎日16時〜22時）で、暮らしの困りごとを文字で相談できます（社会的包摂サポートセンター）。</li>
<li>家族や友人に手伝ってもらえるときは、<a href="{{up}}sasaeru/denwa/">代わりに電話するときの手順（支える人へ）</a>を一緒に見てください。</li>
</ul>

<h2 id="ato">相談のあとで</h2>
<h3 id="ato-susume">訓練や講座を勧められた</h3>
<p>勧められたことは、受講や給付金が決まったことではありません。<a href="#kunren">「職業訓練や学び直しを考えたい」の「申し込む前に確かめること」</a>を見て、分からない所を聞いてから決めてかまいません（当サイトの判断です）。</p>
<h3 id="ato-matsu">返事を待っている</h3>
<p>いつごろ連絡が来るか、誰に聞けばよいかをメモしておきます。日付は「窓口との予約」「窓口が言った返事の予定」「通知に書かれた期限」「自分で決めた確認の日」を分けて書くと、取り違えません（当サイトの判断です）。予定の日を過ぎても連絡がないときは、相談した窓口に「〇月〇日に相談した件は、どうなっていますか」と聞いてください。連絡がないことは、断られたこととは限りません（当サイトの判断です）。</p>
<h3 id="ato-shorui">書類がそろわない</h3>
<p>何が足りないかと、代わりに使えるものがあるかを、窓口に聞いてください。全部そろうまで相談を待たなくてかまいません（当サイトの判断です）。離職票が届かないときは、<a href="{{up}}shitsugyo/#hellowork">仕事を失った・辞めたときの「ハローワークで失業給付」</a>に、待たずにハローワークへ問い合わせる方法があります。</p>
<h3 id="ato-betsu">別の窓口を案内された</h3>
<p>案内された窓口の名前、そこで何を相談するか、連絡の方法をメモします。前の窓口で話したことは、相談メモを見せて伝え直せます。案内されたことは、受け付けてもらえると決まったことではありません（当サイトの判断です）。</p>
<h3 id="ato-fusaiyo">不採用だった・合わなかった</h3>
<p>一つの結果で、ほかの道が閉じるわけではありません。ハローワークで、応募書類や探し方を相談し直せます（厚生労働省）。訓練を続けられそうにないときは、やめる前に、訓練の実施機関かハローワークに相談してください。求職者支援制度の給付金を受けている人には、出席の条件があります（厚生労働省）。</p>
<h3 id="ato-kettei">給付金や失業給付の決定に納得できない</h3>
<p>決定の通知を捨てずにしまい、届いた日をメモします。雇用保険の決定への不服の申し立てには期限があります。<a href="{{up}}shitsugyo/#tomatta">仕事を失った・辞めたときの「手続きのあとで止まったとき」</a>を見てください。</p>
<h3 id="ato-kawatta">希望や生活の条件が変わった</h3>
<p><a href="#tool-h">選ぶところ</a>から選び直してください。選び直すこと、途中で休むことは、失敗ではありません。</p>

<h2 id="kuraberu">仕事ごとの準備を比べたいとき</h2>
<p>「ミチサキ」は、当サイトの運営者が作っている別のサイトです。職種ごとに、未経験から応募できる状態になるまでの、準備の時間と費用の目安を比べられます。無料で、登録は要りません。求人を探したり、応募したりするサイトではありません。</p>
<h3>ミチサキを開く前に知っておくこと</h3>
<ul id="kuraberu-chui">
<li>ミチサキには、「すぐ閉じる」のボタンがありません。</li>
<li>ミチサキで入れた経歴や好みは、結果を見たときに、その端末のブラウザの中に残ります。何も入れなくても、道筋を比較に足したり、保存したり、ステップに印を付けたりすると、同じように残ります。次に同じブラウザでミチサキを開いた人に、その内容が見えます。運営者には送られません。</li>
<li>同じ端末を使う人に、開いたページや入れた内容を知られると危ないときは、「ミチサキを開く」を押す前に、ブラウザのシークレットモード（プライベートブラウズ）の画面で、このページを開き直してください。「ミチサキを開く」は、いま見ている画面のまま開きます。シークレットモードの画面をすべて閉じると、ミチサキに残った内容は消えます（ミチサキの説明）。</li>
<li>使い終わったら、残った内容を消せます。消し方は、このあとの「使ったあとに、残った内容を消す」に書いています。開く前に読んでおいてください。</li>
</ul>
<p><a class="btn" href="{e(MICHISAKI)}" rel="noopener" aria-describedby="kuraberu-chui"><span>ミチサキを開く<span class="nw">（別のサイトに移ります）</span></span></a></p>
<p>このページに戻るときは、ブラウザの「戻る」を押します。ミチサキの中でページを移ったあとは、何回か押します。ミチサキの中の出典などのリンクは、新しいタブで開くことがあります。そのときは、開いたタブを閉じると、ミチサキの画面に戻ります。</p>
<h3>使ったあとに、残った内容を消す</h3>
<p>同じ端末をほかの人が使うとき、見るときは、使い終わったら消してください。</p>
<ol>
<li>ミチサキの画面で「保存した道筋」を押します。見当たらないとき（「職種一覧」や説明のページ）は、先に「道筋を探す」を押します。</li>
<li>「データ管理」を押します。小さな字で、画面の終わり近くにあります。</li>
<li>開いた欄の中を下に送り、いちばん下の「データを消去する」を押します。</li>
<li>「すべて消去しますか？」と出たら、「消去する」を押します。ここまで押して、はじめて消えます。</li>
</ol>
<p>消えると、「初期状態に戻しました」と短く出て、ミチサキは初めて開いたときの状態に戻ります。次のものは、この操作では消えません。</p>
<ul>
<li>ミチサキから書き出したファイルと、外の AI サービスに送った内容（ミチサキの説明）</li>
<li>コピーした文（端末に残っていることがあります）</li>
<li>ブラウザの閲覧履歴（ミチサキを開いたこと）</li>
</ul>
<p>ほかの人も使う端末では、ファイルへの書き出しは使わないでください。</p>
<h3>ミチサキの数値の見方</h3>
<ul>
<li>数値は目安です。出典のない仮の数字（「目安（仮定）」と書かれたものや、経験がある人の時間を短くする割合）も入っています。誤りが残っていたり、金額が変わっていたりすることがあります（ミチサキの説明）。</li>
<li>調べたのは AI です。別に動かした AI が主な出典と照らし合わせましたが、人による照合はしていません（ミチサキの説明）。申し込みや応募の前に、ハローワークや、講座・試験の公式の案内で確かめてください。</li>
<li>準備の時間と費用の目安には、選考から働き始めるまでの期間、試験の日を待つ期間、生活費、収入が減る分、パソコンなどを買うお金は入っていません。給付金などで負担が軽くなる分も入っていません（ミチサキの説明）。生活費は<a href="{{up}}seikatsuhi/">生活費が足りないとき</a>を、条件に合えば使える制度は<a href="#kunren">「職業訓練や学び直しを考えたい」</a>を見てください。</li>
<li>賃金の統計も出ますが、統計の平均で、個別の求人の条件ではありません。画面には「おすすめの道筋」と出ますが、並べる順を決めるためのもので、向いているかどうかや、採用されるかどうかを表すものではありません（ミチサキの説明）。</li>
</ul>
<p class="small">ミチサキについての説明は、2026年12月28日に、ミチサキの「ミチサキについて」「試算の前提と限界」「データの扱い」のページと、実際の画面（パソコン版の Chromium）で確かめたものです。ミチサキが変わると、ここに書いたことと違うことがあります。</p>

<h2>家族や友人と一緒に使うとき</h2>
<p>このページを一緒に開いて、本人がしたいことを選んでください。本人が選んでいない事情は、相談メモや伝える文に足さないでください。{'<a href="{up}sasaeru/">支える人へ</a>'}に、場面ごとの手伝い方をまとめています。</p>

<p class="small">このページは、就職・収入・受講・給付を約束するものではありません。受けられるか、採用されるかを決めるのは、それぞれの窓口や会社です。キャリアや福祉の専門家の監修を受けたものではなく、厚生労働省などの資料を読んで、運営者がまとめたものです。</p>
"""

BODY = "\n".join([
    "<p>仕事を探す、学びながら探す、職業訓練を考える、働き方から考える。どれから始めても、途中で変えてもかまいません。生活の相談と同時に進められます。</p>",
    TOOL, KEIKEN, HEIKOU, KUNREN, HATARAKIKATA, MADA, MEMO, COMMON,
])

WANT_LABEL = {k: t for k, t, _, _ in CHOICES[:4]}
WANT_LABEL["mada"] = "まだ決まっていない・分からない"
ASK = {k: q for k, _, _, q in CHOICES}
INCOME_LABEL = dict(INCOME)


def js_obj(d: dict) -> str:
    import json
    return json.dumps(d, ensure_ascii=False)


# ---------------------------------------------------------------- 画面の中だけで動く部分（送らない。端末に残すのは「この端末に保存」を押したときだけ）
SCRIPT = r"""<script>
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var sections = Array.prototype.slice.call(document.querySelectorAll(".situation"));
  var ids = sections.map(function (s) { return s.id; });
  var status = $("status");
  var WANT = __WANT__, ASK = __ASK__, INCOME = __INCOME__, FIELDS = __FIELDS__;
  var STATUS = __STATUS__, KIND = __KIND__, AFTER = __AFTER__, HINT = __HINT__;
  var RADIOS = { m_want: WANT, m_income: INCOME, a_status: STATUS, a_kind: KIND };
  var TEXTS = FIELDS.concat(AFTER).map(function (f) { return f[0]; });
  var LABEL = {}; FIELDS.concat(AFTER).forEach(function (f) { LABEL[f[0]] = f[1]; });
  var MAX = 20000;          // 1つの欄に保存できる長さ（JavaScript の文字数）。保存するときに確かめる
  var MAX_READ = 1000000;   // 読み込むときは、前に保存した長い記録も落とさないよう広く受ける
  var wantAuto = "";        // 入口から自動で入れた「今、相談したいこと」。本人が選んだ・保存から戻した値は ""
  // 長すぎる欄（保存できない欄）の一覧
  function tooLong() { return TEXTS.filter(function (id) { return ($(id).value || "").length > MAX; }); }
  function longMsg(list) {
    return list.map(function (id) { return "「" + LABEL[id] + "」が" + $(id).value.length + "字"; }).join("、")
      + "あります。1つの欄に保存できるのは" + MAX + "字までです。短くするか、メモをコピーして残してください。画面の内容はそのままです。";
  }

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
    status.textContent = "「" + sec.querySelector("h2").textContent + "」の案内を出しました。ほかの選び方は、選び直すか「ほかの選び方も見る」で出せます。";
    return true;
  }
  // 最初は全部の段を畳んでおく（2026-12-07 本人の指示：ページが長くなりすぎるので、押すと開く形にする）。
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
    status.textContent = "すべての選び方の案内を出しました。";
  }
  function sectionOf(hash) {
    var id = ""; try { id = hash && hash.length > 1 ? decodeURIComponent(hash.slice(1)) : ""; } catch (e) { return ""; }
    var t = id ? document.getElementById(id) : null;
    var s = t && t.closest ? t.closest(".situation") : null;
    return s ? s.id : "";
  }

  // ---- 相談メモ：書いた欄だけを出す。書いていない欄・選んでいない質問は出さない（勝手に埋めない）
  function radiosOf(name) { return Array.prototype.slice.call(document.querySelectorAll('input[name="' + name + '"]')); }
  function checked(name) {
    var r = radiosOf(name).filter(function (x) { return x.checked; })[0];
    return r ? r.value : "";
  }
  function setRadio(name, v) { radiosOf(name).forEach(function (r) { r.checked = r.value === v; }); }
  function validDate(v) { return /^\d{4}-\d{2}-\d{2}$/.test(v) && !isNaN(new Date(v + "T00:00:00").getTime()); }
  function jpDate(v) { var p = v.split("-"); return Number(p[0]) + "年" + Number(p[1]) + "月" + Number(p[2]) + "日"; }
  function val(id) { return ($(id).value || "").trim(); }

  function afterBlock() {
    var lines = [];
    var st = checked("a_status"), kind = checked("a_kind"), d = val("a_date");
    if (st) lines.push("今の状態：" + STATUS[st]);
    AFTER.forEach(function (f) { var v = val(f[0]); if (v) lines.push(f[1] + "：" + (v.indexOf("\n") >= 0 ? "\n" + v : v)); });
    // 日付は、本人が書いた日だけを出す。種類を選んでいなければ、そう書く（法定の期限などと取り違えないため）
    if (d && validDate(d)) lines.push("次の日付：" + jpDate(d) + "（" + (kind ? KIND[kind] : "何の日かはまだ選んでいません") + "）");
    else if (kind) lines.push("次の日付：まだ分かっていない（" + KIND[kind] + "）");
    return lines;
  }
  function buildMemo() {
    var out = [];
    var want = checked("m_want"), income = checked("m_income");
    if (want) out.push("【今、相談したいこと】" + WANT[want]);
    if (income) out.push("【収入が必要な時期】" + INCOME[income]);
    FIELDS.forEach(function (f) {
      var v = val(f[0]);
      if (v) out.push("【" + f[1] + "】\n" + v);
    });
    var after = afterBlock();
    if (!out.length && !after.length) return "";
    if (want && ASK[want]) out.push("【相談で確かめたいこと】\n" + ASK[want].map(function (q) { return "・" + q; }).join("\n"));
    if (after.length) out.push("【相談したあとで】\n" + after.join("\n"));
    else out.push("【相談したあとで（書き足す）】\n相談した先・日付：\n聞いたこと：\nまだ分からないこと：\n次にすること：\n次の日付と、その種類（予約／窓口が言った返事の予定／通知の期限／自分で決めた確認の日）：");
    return out.join("\n\n");
  }
  var EMPTY = "上の欄に書くか選ぶと、ここにメモができます。";
  function syncMemo() {
    var text = buildMemo();
    $("memoText").textContent = text || EMPTY;
    $("memoText").setAttribute("data-empty", text ? "" : "1");
    var st = checked("a_status");
    $("aHint").innerHTML = st && HINT[st] ? HINT[st] : "";
    Array.prototype.forEach.call(document.querySelectorAll("[data-unset]"), function (b) { b.hidden = !checked(b.getAttribute("data-unset")); });
  }
  function collect() {
    var r = { radios: {}, texts: {} };
    Object.keys(RADIOS).forEach(function (n) { var v = checked(n); if (v) r.radios[n] = v; });
    TEXTS.concat(["a_date"]).forEach(function (id) { var v = $(id).value || ""; if (v) r.texts[id] = v; });
    return r;
  }
  function apply(r) {
    Object.keys(RADIOS).forEach(function (n) { setRadio(n, (r && r.radios && r.radios[n]) || ""); });
    TEXTS.concat(["a_date"]).forEach(function (id) { $(id).value = (r && r.texts && r.texts[id]) || ""; });
    wantAuto = "";
    $("wantDiff").hidden = true;
    syncMemo();
  }
  function clearScreen() { apply(null); }

  // ---- 端末への保存（押したときだけ。自動では保存しない。このページの1件だけ）
  // 別のタブ（同じブラウザで開いたこのページ）とのずれ：消された記録を書き戻さない、別のタブの新しい保存を黙って上書きしない
  // （2026-12-05 家賃編・お酒とギャンブルの複数タブの直し docs/review-20261205-multitab.md と同じ考え方）
  var KEY = "shigoto-memo-v1";
  // 削除と保存が別のタブで交差したとき（2026-12-05 再レビュー M1）：localStorage にはタブの間のロックがなく、別のタブの変更は少し遅れて届く。
  // 「別のタブが保存前に読む → この画面で消す → 別のタブが読んだ内容で書く」は止められないので、書かれても使わない形にする。
  // 消すときは先に「削除の世代」を新しくする。保存データには、その内容の元になった世代を入れ、いまの世代と違うものは開かず、見つけたら消す。
  // 消した画面を閉じても世代は残るので、次に開いた画面や書き戻した画面がそれを見て消す。
  var EPOCH_KEY = "shigoto-memo-epoch-v1";
  var linked = false;      // この画面の内容が、保存データを開いたもの・保存したものか
  var linkedRev = "";      // そのときの保存の版
  var linkedAt = "";       // そのときの保存日時
  var linkedEp = "";       // そのときの削除の世代
  var linkedLossy = false; // 開いた保存に、形が合わず開けなかった項目があったか（保存し直す前に確かめる）
  var dirty = false;       // 開いた・保存したあとに書き換えたか
  function readRaw() { try { return localStorage.getItem(KEY); } catch (e) { return undefined; } }
  function epochNow() { try { var v = localStorage.getItem(EPOCH_KEY); return typeof v === "string" && /^[a-z0-9]{1,40}$/.test(v) ? v : "0"; } catch (e) { return "0"; } }
  // 世代の値は乱数だけで作る（2026-12-28。時刻は使わない。経緯は docs/review-20261205-rereview.md の追記）。
  // 16進の16文字で、epochNow の確かめ（英小文字と数字、40字まで）に合う。値は「同じか違うか」だけを比べるので、前の形の値が端末にあっても、そのまま使える。
  // ブラウザの乱数の部品（crypto）が使えないときだけ Math.random で作る。
  // 値の前半と後半（8文字ずつ）を、別々の数として作る。乱数4バイトから、1以上で P（4294967291。素数）より小さい数を作り、
  // いまの世代（prev）が16進の16文字のときは、prev の同じ側の数に足して、P で割った余りにする。
  // P が素数なので、乱数がいつも同じ値を返す環境でも、それがどんな値でも、いまの世代を正しく読めて、それに足せたときは、世代が変わり、約43億回足すまで同じ値に戻らない
  // （その環境で、いまの世代を読めない・足せないときは、前と同じ値になることがある。場面は docs/review-20261205-rereview.md の追記）。
  // 前の形の値には足さない（前の形の中身を、新しい値に持ち越さない）
  function randomEpoch(prev) {
    var P = 4294967291, a = [], s = "", i, h, r, add = typeof prev === "string" && /^[0-9a-f]{16}$/.test(prev);
    try { var w = window.crypto || window.msCrypto, b = new Uint8Array(8); w.getRandomValues(b); for (i = 0; i < 8; i++) a.push(b[i]); } catch (e) { a = []; }
    if (a.length !== 8) { a = []; for (i = 0; i < 8; i++) a.push(Math.floor(Math.random() * 256)); }
    for (h = 0; h < 2; h++) {
      for (r = 0, i = 0; i < 4; i++) r = r * 256 + (a[h * 4 + i] & 255);
      r = r % (P - 1) + 1;
      if (add) r = (parseInt(prev.slice(h * 8, h * 8 + 8), 16) % P + r) % P;
      s += (r + 4294967296).toString(16).slice(1);
    }
    return s;
  }
  // 新しい世代を書き、書けたかを読み直して確かめる。書けなければ null（2026-12-06 公開版レビュー 中3：容量不足などの失敗を無視しない）。
  // いまの世代と同じ値は、書かずに null（同じ値では世代が変わらず、消す前の内容を知っていた画面の保存が使われてしまう。上の作りでは同じ値にならないが、念のため）
  function newEpoch() {
    var cur = null, v;
    try { cur = localStorage.getItem(EPOCH_KEY); } catch (e) {}
    v = randomEpoch(cur);
    try { if (v === cur) return null; localStorage.setItem(EPOCH_KEY, v); return localStorage.getItem(EPOCH_KEY) === v ? v : null; } catch (e) { return null; }
  }
  // 保存データ。古い世代（消される前の内容を知っていた画面が書いたもの）なら消して null を返す。形が合わないものはそのまま返す
  function liveRaw() {
    var raw = readRaw();
    if (typeof raw === "string") {
      var r = parse(raw);
      if (r && r.ep !== epochNow()) { try { localStorage.removeItem(KEY); } catch (e) {} return null; }
    }
    return raw;
  }
  function str(v, max) { return typeof v === "string" && v.length <= max ? v : null; }
  // 保存データは信用せず、形を確かめてから使う。合わなければ使わない（消しもしない）
  function parse(raw) {
    if (typeof raw !== "string") return null;
    var o;
    try { o = JSON.parse(raw); } catch (e) { return null; }
    if (!o || typeof o !== "object" || Array.isArray(o) || o.v !== 1) return null;
    if (!str(o.rev, 64) || !str(o.savedAt, 40) || isNaN(new Date(o.savedAt).getTime())) return null;
    if (o.ep !== undefined && !(typeof o.ep === "string" && /^[a-z0-9]{1,40}$/.test(o.ep))) return null;
    var r = { v: 1, rev: o.rev, savedAt: o.savedAt, ep: o.ep || "0", radios: {}, texts: {} };
    var ra = o.radios && typeof o.radios === "object" && !Array.isArray(o.radios) ? o.radios : {};
    var tx = o.texts && typeof o.texts === "object" && !Array.isArray(o.texts) ? o.texts : {};
    // 形の合わない項目は使わないが、黙って捨てずに数える（2026-12-05 再レビュー M2）
    var has = function (o, k) { return Object.prototype.hasOwnProperty.call(o, k); };
    r.dropped = 0;
    Object.keys(RADIOS).forEach(function (n) {
      if (!has(ra, n)) return;
      if (typeof ra[n] === "string" && has(RADIOS[n], ra[n])) r.radios[n] = ra[n]; else r.dropped++;
    });
    TEXTS.forEach(function (id) { if (!has(tx, id)) return; if (str(tx[id], MAX_READ) !== null) r.texts[id] = tx[id]; else r.dropped++; });
    if (has(tx, "a_date")) { if (typeof tx.a_date === "string" && validDate(tx.a_date)) r.texts.a_date = tx.a_date; else r.dropped++; }
    return r;
  }
  function when(iso) {
    var d = new Date(iso);
    return (d.getMonth() + 1) + "月" + d.getDate() + "日 " + d.getHours() + ":" + ("0" + d.getMinutes()).slice(-2);
  }
  function showSaveState() {
    var t;
    if (linked && dirty) t = when(linkedAt) + " に保存しました。そのあとに書き換えた所は、まだ保存していません。";
    else if (linked) t = when(linkedAt) + " に保存した内容です。";
    else t = "まだ保存していません。";
    $("saveState").textContent = t;
  }
  function updateResume() {
    var raw = liveRaw();
    var has = !linked && typeof raw === "string";
    var rec = has ? parse(raw) : null;
    $("resumeBox").hidden = !has;
    $("resumeTop").hidden = !has;
    $("resumeOpen").hidden = !rec;
    $("resumeWhen").textContent = rec ? "保存：" + when(rec.savedAt) + "。開くと、この画面に書いた内容は、保存した内容に置き換わります。"
      : "保存した内容の形が合わず、開けません。消すときは「保存した内容を消す」を押してください。";
  }
  function say(t) { status.textContent = t; $("saveState").textContent = t; }
  // 上書きの確認は、出したときの保存の中身（promptRaw）と結ぶ。確認を押すまでに別のタブが保存し直した・消したときは、
  // 古い確認のまま書かずに確かめ直す（2026-12-06 公開ページ別点検：確認の表示後に別のタブが再保存すると最新分が消えていた）
  var promptRaw = null;
  function hideOverwrite() { $("overwriteRow").hidden = true; promptRaw = null; }
  function showOverwrite(msg, raw) {
    $("overwriteMsg").textContent = msg + "この画面の内容で上書きしますか。上書きすると、前の内容には戻せません。";
    promptRaw = raw;
    $("overwriteRow").hidden = false;
  }
  function unlink() { linked = false; linkedRev = ""; linkedAt = ""; linkedEp = ""; linkedLossy = false; dirty = false; }
  function clearedElsewhere() {
    unlink();
    clearScreen();
    hideOverwrite();
    updateResume();
    say("別の画面で、この端末に保存した相談メモが消されたため、この画面の内容も消しました。");
  }
  function checkElsewhere() {
    var raw = liveRaw();
    if (linked && (raw === null || epochNow() !== linkedEp)) { clearedElsewhere(); return; }
    if (!linked) updateResume();
  }
  function save(force) {
    var raw = liveRaw();
    if (raw === undefined) { say("このブラウザでは保存できませんでした。メモをコピーするか印刷して残してください。"); return; }
    var big = tooLong();
    if (big.length) { say("保存しませんでした。" + longMsg(big)); $(big[0]).focus(); return; }
    if (linked && (raw === null || epochNow() !== linkedEp)) { clearedElsewhere(); return; }
    var cur = raw === null ? null : parse(raw);
    if (force && raw !== promptRaw) {
      if (raw === null) {
        hideOverwrite();
        say("確かめている間に、別の画面で、この端末に保存した内容が消されました。この画面の内容は残っています。保存するときは、もう一度「この端末に保存」を押してください。");
        return;
      }
      showOverwrite("確かめている間に、別の画面で、さらに新しく保存されました。", raw);
      status.textContent = "別の画面で、さらに新しく保存されたため、まだ上書きしていません。";
      return;
    }
    if (raw !== null && !force && (!linked || !cur || cur.rev !== linkedRev || linkedLossy)) {
      showOverwrite(linked && linkedLossy && cur && cur.rev === linkedRev ? "保存した内容には、形が合わず開けなかった項目があります。保存し直すと、その項目はなくなります。"
        : linked ? "別の画面で、この端末に保存した内容が新しくなっています。" : "この端末には、前に保存した相談メモがあります。", raw);
      return;
    }
    var rec = collect();
    rec.v = 1;
    rec.rev = Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
    rec.savedAt = new Date().toISOString();
    rec.ep = linked ? linkedEp : epochNow();  // 開いた内容を保存し直すときは、開いたときの世代のまま（その間に消されていれば使われない）
    var json = JSON.stringify(rec);
    try { localStorage.setItem(KEY, json); } catch (e) { say("保存できませんでした（ブラウザの設定や空き容量のため）。メモをコピーするか印刷して残してください。"); return; }
    if (readRaw() !== json) { say("保存できたか確かめられませんでした。メモをコピーするか印刷して残してください。"); return; }
    linked = true; linkedRev = rec.rev; linkedAt = rec.savedAt; linkedEp = rec.ep; linkedLossy = false; dirty = false;
    hideOverwrite();
    updateResume();
    showSaveState();
    status.textContent = "この端末に保存しました。";
  }
  function openSaved() {
    var rec = parse(liveRaw());
    if (!rec) { updateResume(); say("保存した内容を開けませんでした。"); return; }
    apply(rec);
    linked = true; linkedRev = rec.rev; linkedAt = rec.savedAt; linkedEp = rec.ep; linkedLossy = rec.dropped > 0; dirty = false;
    hideOverwrite();
    updateResume();
    showSaveState();
    status.textContent = rec.dropped > 0
      ? "保存した相談メモを開きましたが、" + rec.dropped + "つの項目は形が合わず開けませんでした。保存した内容はこの端末にそのまま残っています。保存し直す前に確かめます。"
      : "保存した相談メモを開きました。日付や相談先が今も合っているか、確かめてから使ってください。";
    var big = tooLong();
    if (big.length) status.textContent += "この内容は長すぎて、このままでは保存し直せません。" + longMsg(big);
  }
  function deleteSaved() {
    var ok = true;
    var ep = newEpoch();  // 先に世代を変える。別のタブが消す前の内容を書いても使われない
    try { localStorage.removeItem(KEY); } catch (e) { ok = false; }
    if (ok && readRaw() !== null) ok = false;
    if (!ep) ep = newEpoch();  // 容量がいっぱいで書けなかったときは、本体を消して空いたあとにもう一度（待つ処理はない）
    unlink();
    clearScreen();
    hideOverwrite();
    updateResume();
    // 世代を書けなかったときは、別の画面からの書き戻しを防げたとは言わない（案内はこのページの保存のことだけにする）
    say(ok && !ep ? "画面の内容と、この端末に保存した相談メモを消しました。ただ、ブラウザの空き容量などのため、ほかに開いている画面から消す前の内容が保存し直されるのを防ぐ印を残せませんでした。ほかにこのページを開いている画面があれば、保存せずに閉じてください。印刷した紙やコピーした先、閲覧履歴は残ります。"
      : ok ? "この端末に保存した相談メモと、画面の内容を消しました。印刷した紙やコピーした先、閲覧履歴は残ります。"
      : "画面の内容は消しましたが、保存した内容を消せませんでした。少し時間をおいて、もう一度「保存した内容を消す」を押してください。");
  }
  function clearMemo() {
    clearScreen();
    if (linked) dirty = true;
    showSaveState();
    status.textContent = "画面に書いた内容を消しました。" + (linked ? "保存した内容は残っています。" : "");
  }
  function edited() {
    if (linked) dirty = true;
    syncMemo(); showSaveState();
    var big = tooLong();
    if (big.length) $("saveState").textContent = longMsg(big);
  }

  if (typeof window !== "undefined" && window.__SHIGOTO_TEST__) {
    window.__SHIGOTO_TEST__({ showOnly: showOnly, showAll: showAll, sectionOf: sectionOf, buildMemo: buildMemo, syncMemo: syncMemo, clearMemo: clearMemo, parse: parse, save: save, openSaved: openSaved, deleteSaved: deleteSaved, checkElsewhere: checkElsewhere });
  }

  document.addEventListener("click", function (ev) {
    var pick = ev.target.closest && ev.target.closest("[data-pick]");
    if (pick) {
      ev.preventDefault();
      var id = pick.getAttribute("data-pick");
      if (history.replaceState) history.replaceState(null, "", "#" + id);
      showOnly(id, true);
      // メモの「今、相談したいこと」：空か、前に入口から自動で入れた値なら、選んだ入口に合わせる。
      // 本人がメモで選んだ値・保存から戻した値は変えず、違うときは合わせるかを聞く（2026-12-05 公開版レビュー R3）
      var cur = checked("m_want");
      if (!cur || cur === wantAuto) {
        if (cur !== id) { setRadio("m_want", id); wantAuto = id; edited(); }
        $("wantDiff").hidden = true;
      } else if (cur !== id) {
        $("wantDiffMsg").textContent = "上で選んだ「" + WANT[id] + "」と、メモの「今、相談したいこと」（" + WANT[cur] + "）が違います。メモはそのままにしています。";
        $("wantDiffYes").textContent = "メモも「" + WANT[id] + "」にする";
        $("wantDiffYes").setAttribute("data-want", id);
        $("wantDiff").hidden = false;
      } else $("wantDiff").hidden = true;
      return;
    }
    var link = ev.target.closest && ev.target.closest('a[href^="#"]');
    if (link) {
      var sid = sectionOf(link.getAttribute("href"));
      if (sid && $(sid).hidden) $(sid).hidden = false;  // 隠れている段へのリンクは、その段を出してから移る
    }
    var b = ev.target.closest && ev.target.closest("[data-copy]");
    if (b) copy(b.getAttribute("data-copy"), b);
    var u = ev.target.closest && ev.target.closest("[data-unset]");
    if (u) {
      var n = u.getAttribute("data-unset");
      setRadio(n, "");
      if (n === "m_want") { wantAuto = ""; $("wantDiff").hidden = true; }
      edited();
      radiosOf(n)[0].focus();
      status.textContent = "選択を外しました。メモからもその項目を消しました。";
    }
  });
  $("showAll").addEventListener("click", showAll);
  window.addEventListener("hashchange", function () {
    var sid = sectionOf(location.hash);
    if (sid && $(sid).hidden) $(sid).hidden = false;
  });

  function copy(id, btn) {
    var el = $(id);
    var msg = btn && btn.parentNode ? btn.parentNode.querySelector(".copy-msg") : null;
    var show = function (t) {
      Array.prototype.forEach.call(document.querySelectorAll(".copy-msg"), function (m) { m.textContent = ""; });
      if (msg) msg.textContent = t; else status.textContent = t;
    };
    if (el.getAttribute("data-empty") === "1") { show("まだメモに何も書かれていません。"); return; }
    var ok = function () { show("コピーしました。"); };
    var ng = function () { show("コピーできませんでした。文を長押しして選び、コピーしてください。"); };
    try { navigator.clipboard.writeText(el.textContent).then(ok, ng); } catch (err) { ng(); }
  }
  Array.prototype.forEach.call(document.querySelectorAll(".copy-row"), function (el) { el.hidden = false; });

  // 相談メモ：スクリプトが動くときだけ、書く欄を出す（動かないときは、書き出す項目の一覧だけ）
  $("memoForm").hidden = false;
  $("memoPlain").hidden = true;
  $("memoForm").addEventListener("input", edited);
  $("memoForm").addEventListener("change", edited);
  $("memoClear").addEventListener("click", clearMemo);
  radiosOf("m_want").forEach(function (r) { r.addEventListener("change", function () { wantAuto = ""; $("wantDiff").hidden = true; }); });
  $("wantDiffYes").addEventListener("click", function () {
    setRadio("m_want", this.getAttribute("data-want"));
    wantAuto = "";
    $("wantDiff").hidden = true;
    edited();
    status.textContent = "メモの「今、相談したいこと」を変えました。";
  });
  $("saveBtn").addEventListener("click", function () { save(false); });
  $("overwriteYes").addEventListener("click", function () { save(true); });
  $("overwriteNo").addEventListener("click", function () { hideOverwrite(); status.textContent = "保存しませんでした。"; });
  $("saveDelete").addEventListener("click", deleteSaved);
  $("resumeDelete").addEventListener("click", deleteSaved);
  $("resumeOpen").addEventListener("click", openSaved);
  $("memoPrint").addEventListener("click", function () {
    if ($("memoText").getAttribute("data-empty") === "1") { status.textContent = "まだメモに何も書かれていません。"; return; }
    document.documentElement.classList.add("print-memo");
    try { window.print(); } finally { setTimeout(function () { document.documentElement.classList.remove("print-memo"); }, 0); }
  });
  window.addEventListener("afterprint", function () { document.documentElement.classList.remove("print-memo"); });
  // 別のタブで保存・削除されたとき（key が null なのは、ブラウザ側で全体が片付けられたとき）
  window.addEventListener("storage", function (e) {
    if (e.key === EPOCH_KEY) { checkElsewhere(); return; }  // 別のタブで消された（世代が変わった）
    if (e.key === KEY) {
      var nv = e.newValue === null ? null : parse(e.newValue);
      if (nv && nv.ep !== epochNow()) {
        // 消される前の内容を知っていた画面が書いた。使わずに消す。この画面が開いていた保存も、もう残っていない
        liveRaw();
        if (linked && epochNow() === linkedEp) { unlink(); showSaveState(); status.textContent = "別の画面で、この端末に保存した相談メモが古い内容で上書きされたため、取り除きました。この画面の内容は残っています。必要ならもう一度保存してください。"; }
        updateResume();
        return;
      }
      if (e.newValue === null) { if (linked) clearedElsewhere(); else updateResume(); }
      else if (linked) { var r = parse(e.newValue); if (!r || r.rev !== linkedRev) status.textContent = "別の画面で、この端末に保存した内容が新しくなりました。この画面で保存するときは、上書きするか確かめます。"; }
      else updateResume();
    } else if (e.key === null) checkElsewhere();
  });
  // 知らせを受け取れなかった場合に備え、画面に戻ったときにも確かめる
  document.addEventListener("visibilitychange", function () { if (document.visibilityState === "visible") checkElsewhere(); });
  window.addEventListener("pageshow", checkElsewhere);
  window.addEventListener("focus", checkElsewhere);
  syncMemo();
  showSaveState();
  updateResume();

  // 選び方のアドレス（#kunren など）で開いたときは、その段だけを出す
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


def script() -> str:
    return (SCRIPT.replace("__WANT__", js_obj(WANT_LABEL)).replace("__ASK__", js_obj(ASK))
            .replace("__INCOME__", js_obj(INCOME_LABEL)).replace("__FIELDS__", js_obj([[f[0], f[1]] for f in FIELDS]))
            .replace("__STATUS__", js_obj(dict(STATUS))).replace("__KIND__", js_obj(dict(DATE_KIND)))
            .replace("__AFTER__", js_obj([[f[0], f[1]] for f in AFTER_FIELDS])).replace("__HINT__", js_obj(STATUS_HINT)))


# 押すと開く行にする節（2026-12-08 無駄取り。scripts/slim.py）。(id, 見出しの始まり) と、行の2行目に出す要点
ROWS = [('denwa', '電話や外出'), ('ato-susume', '訓練や講座'), ('ato-matsu', '返事を待って'), ('ato-shorui', '書類がそろわない'), ('ato-betsu', '別の窓口'), ('ato-fusaiyo', '不採用'), ('ato-kettei', '給付金や失業給付の決定'), ('ato-kawatta', '希望や生活'), ('kuraberu', '仕事ごとの準備を'), ('kazoku', '家族や友人と一緒に使うとき')]
ROW_KEYS = {'denwa': 'オンラインでの求職の申込み、文字（メール・チャット）で相談を始める方法。', 'ato-kettei': '雇用保険の決定への不服の申し立てには期限があります。',
            'kuraberu': '別のサイト「ミチサキ」の案内です。開く前に知っておくことと、使ったあとの消し方を書いています。'}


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
<div class="brandrow topbar">{LOGO}<span class="brandname"><a class="brand" href="{up}">くらしの助け舟</a><span class="tag">仕事を探す・学び直す</span></span><!--site-menu--></div>
<header class="hero hero-sub">
 <nav class="crumbs" aria-label="現在の場所"><a href="{up}">トップ</a><span aria-hidden="true">/</span><span aria-current="page">仕事を探す・学び直す</span></nav>
 <h1>仕事を探す・学び直すとき<br><em>次の一歩</em>と相談先</h1>
 <p class="lead">したいことを選ぶと、今日できる一歩と、相談先でそのまま言える文が出ます。まだ決めていなくても、今は休みたくても使えます。</p>
</header>
<nav class="jumps-wrap" aria-label="このページの近道"><a class="urgent-jump" href="#kinkyu">生活費・住まい・命・暴力の相談先 ↓</a><div class="btn-row jumps"><a class="btn primary" href="#tool-h">始め方を選ぶ ↓</a><a class="btn" href="#memo">メモを作る ↓</a></div></nav>
{SAFETY.replace("{up}", up)}
<main id="main" class="prose">
{BODY.replace("{up}", up)}
<div class="guide-end"><p>必要なところから、一つずつ。</p><a class="btn" href="#tool-h">したいことを選び直す</a></div>
<!--survey:shigoto-->
</main>
<footer class="foot">
 <p>このページは「くらしの助け舟」の案内です（{UPDATED}作成）。制度の内容は、下の出典で確かめたものです。制度は変わることがあり、地域によって違います。申し込む前に、必ず窓口で確かめてください。</p>
 <p>このページは無償で提供しています。利用する人からお金を受け取ることはなく、職業紹介や書類の代筆もしません。ハローワークや職業訓練の相談に、当サイトの手数料はかかりません。「必ず就職できる」「給付金が必ずもらえる」などとうたってお金を求める業者には注意してください。困ったときは、消費者ホットライン <a href="tel:188">188</a> に相談できます。</p>
 <p><a href="{up}unei.html">運営者と連絡先</a> ・ <a href="{up}shitsugyo/">仕事を失ったとき</a> ・ <a href="{up}seikatsuhi/">生活費が足りないとき</a> ・ <a href="{up}yachin/">家賃が払えないとき</a> ・ <a href="{up}sasaeru/">支える人へ</a> ・ <a href="{up}">トップ（くらしの助け舟）</a> ・ <a href="{up}news.html">支援の新着の一覧</a></p>
 <details><summary>出典と確認日</summary><ul class="srcs">{src_items}</ul></details>
</footer>
</div>
{script()}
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
