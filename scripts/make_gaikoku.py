"""外国籍・日本語が苦手な人が生活に困ったときのページを作る（2026-12-06、立て直しの流れの抜け #6。docs/flow-gaps-20261206.md）。

出力：pages/gaikoku/index.html
文章はこのファイルの中にある。直すときはここを直して python scripts/make_gaikoku.py を実行し、pages/gaikoku/ もいっしょに保存する。
テスト TestGaikoku が一致を確かめる。

誰が・何をしに来るか（docs/design-standard.md の工程1）：
  日本で暮らす外国籍の人で、日本語を少し読める人、またはその人を手伝う日本人の友人・同僚が、
  外国語で相談できる国の窓口を探す。ページは日本語だけなので、文はやさしい日本語（短い文、一文に一つ、難しい言葉に説明）で書く。

決まり（根拠表は docs/gaikoku.md）
- 翻訳はしない（正しさを確かめられないため）。外国語で話せる公的な窓口へつなぐ。
- 在留資格で受けられるかどうかを判断しない。生活保護の扱いは /seikatsuhogo/#gaikoku に任せる。
- 窓口の電話番号・時間・言葉は、公式のページで確かめたものだけ書く。
- ページを開いただけで外のサーバーに接続するものを入れない。選んだ内容はどこにも送らず、保存もしない。
"""
from __future__ import annotations

from pathlib import Path
from quick_exit import add_note, with_exit

from make_shitsugyo import LOGO, say
from make_seikatsuhi import SCRIPT as _SCRIPT, a, e, nexts, today

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "pages" / "gaikoku"
BASE = "https://tako430ox-eng.github.io/shien-news/"
PATH = "gaikoku/"
UPDATED = "2026年12月6日"

SRC = {
    "yorisoiChat": ("よりそいホットライン（社会的包摂サポートセンター）：チャット相談（リアルタイムのチャット相談は毎日16時〜22時。始めるときの入力欄はニックネーム・性別・年代・居住地で、どれも任意。電話番号の欄はなく、電話番号などを入力しないよう注意書きがある）",
                    "https://comarigoto.jp/", "2026-12-06"),
    "yorisoiLang": ("よりそいホットライン：外国語での対応（チャット相談の入口：英語・タガログ語・タイ語・スペイン語・中国語・韓国朝鮮語・ポルトガル語・ネパール語・ベトナム語・インドネシア語。外国語の入口に受付時間の記載はない）",
                    "https://comarigoto.jp/language.html", "2026-12-06"),
    "fresc": ("出入国在留管理庁：外国人在留支援センター（FRESC）の相談窓口（ナビダイヤル 0570-011000、午前9時〜午後5時、土日祝・12月29日〜1月3日は休み。在留に関する相談全般、本人のほか関係する個人や企業も利用できる。日本語・英語・中国語のスタッフ、タブレットで韓国語・ポルトガル語・スペイン語・フィリピノ語・ベトナム語・タイ語・インドネシア語・ネパール語。法テラスの多言語情報提供サービス 0570-078377、IP電話などからは 050-3754-5430）",
              "https://www.moj.go.jp/isa/support/fresc/fresc_5.html", "2026-12-06"),
    "frescTel": ("出入国在留管理庁：外国人在留支援センター（FRESC）電話での相談（0570-011000 に電話すると、1 日本語ガイダンス、2 英語ガイダンス。午前9時〜午後5時、土日祝・年末年始は休み。IP電話や海外からは 03-5363-3013）",
                 "https://www.moj.go.jp/isa/support/fresc/fresc_4.html", "2026-12-06"),
    "frescTop": ("出入国在留管理庁：外国人在留支援センター（FRESC）（相談は無料、匿名でも可能。在留資格、労働、仕事探し、人権、法律トラブル（離婚・DV・借金・解雇など）など）",
                 "https://www.moj.go.jp/isa/support/fresc/fresc01.html", "2026-12-06"),
    "houterasuFn": ("法テラス：For Foreign Nationals（多言語情報提供サービス 0570-078377、IP電話・プリペイド携帯からは 050-3754-5430。月曜〜金曜 9時〜17時、休日・土日は休み。日本の法制度や弁護士会・関係機関の情報を無料で提供。通話料はかかる。通話は録音される）",
                    "https://www.houterasu.or.jp/site/foreign-nationals/", "2026-12-06"),
    "hotline": ("厚生労働省：外国人労働者向け相談機関（労働条件相談ほっとライン 外国語：無料、平日17時〜22時、土日・祝日9時〜21時、年末年始を除く。英語 0120-531-401、中国語 0120-531-402、ベトナム語 0120-531-406（火・水・金〜日）など14言語。言語ごとに曜日が違う。2026年10月現在）",
                "https://www.check-roudou.mhlw.go.jp/soudan/foreigner.html", "2026-12-06"),
    "jukyoQA": ("厚生労働省：住居確保給付金 改正に関するQA（vol4）問8「いわゆる国籍条項は存在せず」",
                "https://www.mhlw.go.jp/content/000626250.pdf", "2026-12-06"),
    "tsuyaku": ("厚生労働省：通訳がいるハローワークのご紹介（2026年8月。外国人雇用サービスセンターなど通訳のいるハローワークの一覧と対応言語。東京の2つのセンターは通訳が必要なら事前に連絡。外国人雇用サービスセンターなど一部のハローワークでは雇用保険の手続きはできない）",
               "https://www.mhlw.go.jp/content/000592865.pdf", "2026-12-06"),
    "todokede": ("出入国在留管理庁：中長期在留者の届出（所属機関からの離脱や契約終了（退職・卒業など）のときは、事由が生じてから14日以内に届出。対象は教授、高度専門職、経営・管理、技術・人文知識・国際業務、介護、技能、特定技能、留学など。原則は電子届出、在留審査窓口や郵送でも可）",
                 "https://www.moj.go.jp/isa/content/001351302.pdf", "2026-12-06"),
    "portal": ("出入国在留管理庁：外国人生活支援ポータルサイト（生活・就労ガイドブックなどを、多くの言葉とやさしい日本語で見られる。お金・仕事・住宅など生活に関する相談窓口の案内）",
               "https://www.moj.go.jp/isa/support/portal/index.html", "2026-12-06"),
    "yorisoi": ("社会的包摂サポートセンター：よりそいホットライン（0120-279-338、福島県からは 0120-279-226、050で始まるIP電話からは 050-3655-0279。音声ガイダンスで2を押すと外国語による相談：英語・中国語・韓国朝鮮語・タイ語・タガログ語・スペイン語・ポルトガル語・ベトナム語・ネパール語・インドネシア語など）",
                "https://www.since2011.net/yorisoi/", "2026-12-06"),
    "yorisoiN2": ("よりそいホットライン（運営元）：外国語による相談（外国語ラインの相談時間は午前10時から午後10時まで。ガイダンスが流れたら2を押す。10言語。月ごとの言語の予定表）",
                  "https://www.since2011.net/yorisoi/n2/", "2026-12-06"),
    "mamoro": ("厚生労働省「まもろうよ こころ」電話相談（よりそいホットライン 0120-279-338、福島県からは 0120-279-226、24時間対応。ガイダンスで外国語を含む専門的な対応も選べる）",
               "https://www.mhlw.go.jp/mamorouyokokoro/soudan/tel", "2026-12-06"),
    "ichiran": ("自立相談支援機関 相談窓口一覧（生活困窮者支援情報共有サイト。令和7年度の窓口情報）",
                "https://minna-tunagaru.jp/ichiran/", "2026-12-04"),
    "fukushiList": ("厚生労働省：福祉事務所（全国の一覧）",
                    "https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/hukushi_kaigo/seikatsuhogo/fukusijimusyo/index.html", "2026-11-25"),
    "dvPlusEn": ("内閣府：DV相談＋（英語のページ。電話相談は日本語だけ。チャットは10の言葉で、12時〜22時）",
                 "https://soudanplus.jp/en/", "2026-12-06"),
    "dvPlus": ("内閣府：DV相談＋（電話 0120-279-889 は24時間受付、チャットは12時〜22時）",
               "https://soudanplus.jp/", "2026-12-02"),
    "caa188": ("消費者庁：消費者ホットライン（188。身近な消費生活センターなどを案内する）",
               "https://www.caa.go.jp/policies/policy/local_cooperation/local_consumer_administration/hotline/", "2026-12-04"),
}

TITLE = "外国籍・日本語が苦手な人が困ったとき、外国語で話せる相談先"
DESC = ("日本で暮らす外国籍の人や、日本語が苦手な人が、生活やお金、法律、つらい気持ちのことで困ったときに、外国語で相談できる国の窓口を、やさしい日本語で案内します。"
        "外国人在留支援センター（FRESC）、法テラスの多言語情報提供サービス、よりそいホットラインの外国語相談、外国人生活支援ポータルサイト。出入国在留管理庁などの資料で確かめました。")

ICHIRAN = SRC["ichiran"][1]
FUKUSHI = SRC["fukushiList"][1]

SAFETY = f"""<div class="notice" id="kinkyu">
<p class="notice-h" id="nerubasho">今夜、寝る場所がない。今日、食べ物やお金がない</p>
<p>市区町村の<b>福祉事務所</b>（生活の相談の窓口）に電話してください。「今夜、寝る場所がありません」「今日の食べ物とお金がありません」と、ゆっくり伝えてください。{a(FUKUSHI, "福祉事務所の一覧（厚生労働省）")}</p>
<p>日本語で話すのが難しいときは、日本語ができる友人に電話を頼んでください。頼める人がいないときは、上のかぎかっこの中の文をスマホの画面に出して、窓口で見せてください。ブラウザの翻訳を使っているときは、見せる前に翻訳を止めて、日本語の表示に戻してください（当サイトの判断です）。夜や休みの日で役所が閉まっているときの相談先は、<a href="{{up}}seikatsuhi/#nerubasho">今夜寝る場所がないときの案内</a>にあります（日本語）。10時から22時までは、よりそいホットラインで外国語でも話せます（下の「命があぶないとき」）。</p>
<p class="notice-h">命があぶないとき</p>
<ul>
<li>暴力などの危険がせまり、警察にすぐ来てほしいとき：<a href="tel:110">110番</a></li>
<li>けがや急な病気で、救急車が必要なとき：<a href="tel:119">119番</a></li>
<li>死にたいほどつらいとき・話を聞いてほしいとき：よりそいホットライン <a href="tel:0120279338">0120-279-338</a>（福島県からは <a href="tel:0120279226">0120-279-226</a>、050で始まるIP電話からは <a href="tel:05036550279">050-3655-0279</a>）。日本語の相談は24時間です（厚生労働省）。<b>外国語の相談は10時から22時まで</b>で、音声の案内で<b>2</b>を押します。どの日にどの言葉で話せるかは、{a(SRC["yorisoiN2"][1], "運営元の予定表")}で確かめてください（よりそいホットライン）。</li>
<li>夫・妻・パートナーの暴力から逃げたいとき：DV相談＋ <a href="tel:0120279889">0120-279-889</a>（24時間。内閣府）。<b>電話は日本語だけ</b>です。外国語で相談したいときは、{a(SRC["dvPlusEn"][1], "DV相談＋のチャット")}（12時〜22時、10の言葉）を使えます（DV相談＋）。</li>
</ul>
</div>"""
SAFETY = add_note(SAFETY)

CHOICES = [
    ("doko", "どこに相談すればよいか分からない", "外国語で話せる国の窓口（FRESC）に電話する"),
    ("houritsu", "お金や法律のトラブル（借金・仕事をやめさせられた・離婚）", "法テラスの外国語の窓口に電話する"),
    ("seikatsu", "生活費がない・生活保護のことを知りたい", "生活の相談の窓口へ。在留資格のことも一緒に聞く"),
    ("kokoro", "つらい気持ちを外国語で話したい", "よりそいホットラインで2を押す"),
]

TOOL = (
    '<section id="tool" class="stack" aria-labelledby="tool-h">\n'
    '<h2 id="tool-h">困っていることを選ぶ</h2>\n'
    '<p class="small">一つ選ぶと、電話する先と、そのまま言える文が出ます。選んだ内容はどこにも送りません。保存もしません。</p>\n'
    '<ul class="links choices">'
    + "".join(f'<li class="tool"><a href="#{k}" data-pick="{k}">{t}</a><span class="small">{d}</span></li>' for k, t, d in CHOICES)
    + '</ul>\n'
    '<p><a href="#denwa">電話や外出が難しいときの相談の始め方 ↓</a></p>\n'
    '<p class="small">このページは日本語だけです。ほかの言葉で読みたいときは、国の' + a(SRC["portal"][1], "外国人生活支援ポータルサイト") + 'を開いてください。いろいろな言葉とやさしい日本語で、生活の情報と相談の窓口を見られます（出入国在留管理庁）。</p>\n'
    '<p class="btn-row" id="showAllRow" hidden><button type="button" class="btn" id="showAll">ほかの困りごとも見る</button></p>\n'
    '<p class="status small" id="status" role="status"></p>\n'
    '</section>'
)

DOKO = f"""<section class="situation stack" id="doko" aria-labelledby="doko-h" tabindex="-1">
<h2 id="doko-h">どこに相談すればよいか分からない</h2>
{today("外国人在留支援センター（FRESC）に電話する", [
    ("電話", "<a href=\"tel:0570011000\">0570-011000</a>（ナビダイヤル。相談は無料ですが、電話のお金はかかります）。"),
    ("時間", "午前9時〜午後5時。土曜・日曜・祝日と、12月29日〜1月3日は休みです。"),
    ("言葉", "電話の最初の音声案内は、日本語（1）と英語（2）です（出入国在留管理庁）。センターの総合案内には、日本語・英語・中国語を話せる人がいます。タブレットを使うと、ほかに8つの言葉でも話せます（出入国在留管理庁）。8つの言葉は、韓国語、ポルトガル語、スペイン語、フィリピノ語、ベトナム語、タイ語、インドネシア語、ネパール語です。電話で日本語と英語のほかの言葉を使えるかは、国の案内からは分かりませんでした。つながったら、話したい言葉を伝えてください。"),
    ("相談できること", "在留資格、仕事、仕事探し、いじめやハラスメント、法律のトラブル（離婚・DV・借金・解雇など）。相談は無料です。名前を言わなくても相談できます（出入国在留管理庁）。"),
], act='<a class="btn primary" href="tel:0570011000">FRESC に電話する（0570-011000）</a>')}
{say("doko", "電話でそのまま言う文",
     "日本で生活しています。生活のことで困っています。どこに相談すればよいか、教えてください。")}
<p class="small">はじめに、話したい言葉を伝えてください（例：「English, please」「中文」「Tiếng Việt」）。</p>
</section>"""

HOURITSU = f"""<section class="situation stack" id="houritsu" aria-labelledby="houritsu-h" tabindex="-1">
<h2 id="houritsu-h">お金や法律のトラブル（借金・仕事をやめさせられた・離婚）</h2>
{today("法テラスの多言語情報提供サービスに電話する", [
    ("電話", "<a href=\"tel:0570078377\">0570-078377</a>。IP電話・プリペイドの携帯電話からは <a href=\"tel:05037545430\">050-3754-5430</a>。"),
    ("時間", "月曜〜金曜の9時〜17時。土曜・日曜・休日は休みです。"),
    ("してくれること", "日本の法律の制度や、弁護士会・関係する機関の情報を、無料で教えてくれます。電話の料金はかかります。話は録音されます（法テラス）。"),
], act='<a class="btn primary" href="tel:0570078377">法テラスに電話する（0570-078377）</a>')}
{say("houritsu", "電話でそのまま言う文",
     "お金や仕事、家族のことでトラブルがあり、困っています。どこに相談すればよいか、教えてください。")}
{nexts([
    ("仕事をやめさせられた（先に読んでください）", "<p>働くための在留資格（技術・人文知識・国際業務、技能、特定技能など）の人は、仕事をやめたら、<b>14日以内</b>に出入国在留管理庁に届け出ます（所属機関に関する届出。オンラインでもできます）。分からないときは、FRESC（<a href=\"tel:0570011000\">0570-011000</a>）に聞いてください（出入国在留管理庁）。</p><p>FRESC で言う文（例）：「会社をやめさせられました。やめた日は〇月〇日です。届出のしかたと、これからの在留資格のことを教えてください」。</p><p>仕事が見つからないまま在留期間の終わりが近づくときは、終わる前に FRESC に相談してください（当サイトの判断です）。</p><p>仕事をやめたあとの手続き（健康保険・年金・失業給付）にも期限があります。<a href=\"{up}shitsugyo/\">仕事を失った・辞めたとき</a>を見てください。ハローワークで「通訳がいない」と言われたときは、通訳がいるハローワークの一覧（<a href=\"https://www.mhlw.go.jp/content/000592865.pdf\" rel=\"noopener\">厚生労働省「通訳がいるハローワークのご紹介」</a>）から近い所を探します。通訳が必要なときは前もって連絡するよう書いている所もあります。外国人雇用サービスセンターなど一部のハローワークでは、雇用保険（失業給付）の手続きはできません（厚生労働省）。</p><p><b>会社の寮を出るように言われたとき</b><br>出る日をメモします。次に住む所が決まる前に、生活の相談の窓口（自立相談支援機関）に「会社の寮を〇月〇日に出なければなりません。次に住む所がありません」と伝えます（当サイトの判断です）。家賃の補助（住居確保給付金）は、国籍だけで対象外にはなりません（厚生労働省）。<a href=\"{up}yachin/\">家賃が払えないとき</a>も見てください。</p><p>仕事や寮のことで会社と話がつかないときは、労働条件相談ほっとライン（外国語、無料）に電話できます。英語 <a href=\"tel:0120531401\">0120-531-401</a>、中国語 <a href=\"tel:0120531402\">0120-531-402</a>、ベトナム語 <a href=\"tel:0120531406\">0120-531-406</a> など、14の言葉です。月曜〜金曜は17時〜22時、土曜・日曜・祝日は9時〜21時です。言葉によって話せる曜日が違います（厚生労働省）。<a href=\"https://www.check-roudou.mhlw.go.jp/soudan/foreigner.html\" rel=\"noopener\">ほかの言葉の番号と曜日</a></p><p>窓口で「日本語ができる人と来てください」と言われたときは、「ゆっくり、やさしい日本語で話してください。紙に書いてください。通訳を頼める方法はありますか」と伝えてかまいません（当サイトの判断です）。</p>"),
    ("借金の取り立てや、あやしいお金の貸し借り", "<p>消費者ホットライン <a href=\"tel:188\">188</a> は、近くの消費生活センターを案内します（消費者庁）。日本語の窓口です。日本語が難しいときは、友人に一緒に電話してもらってください。借金の相談の流れは<a href=\"{up}seikatsuhi/#shakkin\">借金の返済が苦しいとき</a>にあります。</p>"),
])}
</section>"""

SEIKATSU = f"""<section class="situation stack" id="seikatsu" aria-labelledby="seikatsu-h" tabindex="-1">
<h2 id="seikatsu-h">生活費がない・生活保護のことを知りたい</h2>
{today("生活の相談の窓口（自立相談支援機関）に電話する", [
    ("相談先", "市区町村の<b>自立相談支援機関</b>（生活の困りごとの相談窓口）。今日の食べ物やお金がないときは、<b>福祉事務所</b>へ。"),
    ("在留資格", "生活保護は、在留資格によって扱いが違います。このページでは、受けられるかどうかを決めません。<a href=\"{up}seikatsuhogo/#gaikoku\">生活保護を申請したいとき（日本国籍ではない）</a>に、国の説明があります。"),
], act=f'<a class="btn primary" href="{e(ICHIRAN)}" rel="noopener">自立相談支援機関を探す（都道府県別の一覧）</a>',
   aux="日本語で話すのが難しいときは、FRESC（<a href=\"tel:0570011000\">0570-011000</a>）に「生活の相談の窓口を教えてください」と聞くこともできます。")}
{say("seikatsu", "窓口でそのまま言う文",
     "日本で生活しています。生活費が足りなくて困っています。使える支援を教えてください。私の在留資格は〇〇です。")}
<p class="small">〇〇には、在留カードに書いてある在留資格を入れてください。在留カードを持って行くと、話が早くなります（当サイトの判断です）。</p>
<p class="small">在留カードがない、在留の期限が切れている、在留の手続きの途中で心配なときは、先に FRESC（<a href="tel:0570011000">0570-011000</a>）か、法テラスの外国語の窓口に相談できます。そのときは、言う文の在留資格のところは言わなくてもかまいません（当サイトの判断です）。</p>
</section>"""

KOKORO = f"""<section class="situation stack" id="kokoro" aria-labelledby="kokoro-h" tabindex="-1">
<h2 id="kokoro-h">つらい気持ちを外国語で話したい</h2>
{today("よりそいホットラインに電話して、2を押す", [
    ("電話", "<a href=\"tel:0120279338\">0120-279-338</a>（無料）。福島県からは <a href=\"tel:0120279226\">0120-279-226</a>。050で始まるIP電話からは <a href=\"tel:05036550279\">050-3655-0279</a>。"),
    ("時間", "<b>外国語の相談は10時から22時まで</b>です（よりそいホットライン）。日本語の相談は24時間です（厚生労働省）。"),
    ("言葉", "音声の案内で<b>2</b>を押すと、外国語で相談できます。英語・中国語・韓国朝鮮語・タイ語・タガログ語・スペイン語・ポルトガル語・ベトナム語・ネパール語・インドネシア語など。どの日にどの言葉で話せるかは、" + a(SRC["yorisoiN2"][1], "運営元の予定表") + "で確かめてください（よりそいホットライン）。"),
], act='<a class="btn primary" href="tel:0120279338">よりそいホットラインに電話する（0120-279-338）</a>')}
{say("kokoro", "電話でそのまま言う文",
     "つらいことがあって、話を聞いてほしいです。")}
<p class="small">10時から22時のあいだでも、つながらないことがあります。そのときは、時間をあけてもう一度かけてください。</p>
</section>"""

COMMON = f"""<h2 id="denwa">電話や外出が難しいとき</h2>
<ul>
<li>日本語ができる友人や同僚に、隣で一緒に電話してもらってください。<a href="{{up}}sasaeru/denwa/">代わりに電話するときの手順（支える人へ）</a>があります。</li>
<li>このページの「そのまま言う文」を、窓口で画面を見せてもかまいません。</li>
<li><b>電話も外出もむずかしく、頼める人もいないとき</b><br>よりそいホットラインの<a href="https://comarigoto.jp/language.html" rel="noopener">チャット相談</a>には、10の言葉の入口があります（よりそいホットライン）。英語、中国語、韓国朝鮮語、タガログ語、タイ語、スペイン語、ポルトガル語、ネパール語、ベトナム語、インドネシア語です。外国語のチャットの受付時間は、案内に書かれていません（日本語のチャットは毎日16時〜22時）。すぐに返事が来るとは限りません。夫・妻・パートナーからの暴力のことなら、上にある DV相談＋ のチャット（10の言葉、12時〜22時）も使えます。</li>
<li>「ビザが必ず取れる」「すぐお金を借りられる」と言って、お金を先に払わせる人に注意してください。</li>
</ul>

<p class="small">このページは、専門家の監修を受けたものではありません。出入国在留管理庁・法テラスなどの資料を読んで、運営者がまとめたものです。受けられるかどうかは、それぞれの窓口が決めます。</p>
"""

BODY = "\n".join([
    "<p>日本で暮らしていて困ったとき、外国語で相談できる国の窓口があります。困っていることを一つ選んでください。</p>",
    TOOL, DOKO, HOURITSU, SEIKATSU, KOKORO, COMMON,
])

SCRIPT = _SCRIPT.replace("__SEIKATSUHI_TEST__", "__GAIKOKU_TEST__")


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
<div class="brandrow topbar">{LOGO}<span class="brandname"><a class="brand" href="{up}">くらしの助け舟</a><span class="tag">外国籍の人へ</span></span><!--site-menu--></div>
<header class="hero hero-sub">
 <nav class="crumbs" aria-label="現在の場所"><a href="{up}">トップ</a><span aria-hidden="true">/</span><span aria-current="page">外国籍・日本語が苦手なとき</span></nav>
 <h1>外国籍・日本語が<br>苦手な人が困ったとき<br><em>外国語で話せる相談先</em></h1>
 <p class="lead">生活、お金、法律、つらい気持ち。外国語で相談できる国の窓口を、やさしい日本語で案内します。</p>
</header>
<nav class="jumps-wrap" aria-label="このページの近道"><a class="urgent-jump" href="#kinkyu">寝場所・食べ物・命・暴力の相談先 ↓</a><div class="btn-row jumps"><a class="btn primary" href="#tool-h">場面を選ぶ ↓</a><a class="btn" href="#denwa">電話や外出が難しいとき ↓</a></div></nav>
{SAFETY.replace("{up}", up)}
<main id="main" class="prose">
{BODY.replace("{up}", up)}
<div class="guide-end"><p>必要なところから、一つずつ。</p><a class="btn" href="#tool-h">場面を選び直す</a></div>
<!--survey:gaikoku-->
</main>
<footer class="foot">
 <p>このページは「くらしの助け舟」の案内です（{UPDATED}作成）。制度の内容は、下の出典で確かめたものです。受付時間や話せる言葉は変わることがあります。申し込む前に、必ず窓口で確かめてください。</p>
 <p>このページは無償で提供しています。利用する人からお金を受け取ることはなく、書類を代わりに作ることもしません。役所や相談窓口の手続きに、当サイトの手数料はかかりません。「必ず給付金がもらえる」「ビザが必ず取れる」「すぐお金を借りられる」などとうたって手数料を求める業者には注意してください。困ったときは、消費者ホットライン <a href="tel:188">188</a> に相談できます。</p>
 <p><a href="{up}unei.html">運営者と連絡先</a> ・ <a href="{up}seikatsuhi/">生活費が足りないとき</a> ・ <a href="{up}seikatsuhogo/">生活保護を申請したいとき</a> ・ <a href="{up}sasaeru/">支える人へ</a> ・ <a href="{up}">トップ（くらしの助け舟）</a> ・ <a href="{up}news.html">支援の新着の一覧</a></p>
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
