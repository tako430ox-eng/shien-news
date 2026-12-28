"""「すぐ閉じる」（C14 .exit-dock）を相談のページに置くための共通の部品。

- 2026-12-06 暴力から離れたあと（make_hanarete.py）で作り、若い人のページに広げた。同じ日の本人の決定
  （置く）で、ほかの相談のページにも置く。家賃編（.exit-bar）とお酒・ギャンブル（記録を消して閉じる）は
  それぞれ別の形がすでにあるので、ここでは扱わない。
- 決まり：リンクとして必ず天気予報のページへ移る（スクリプトなしでも）。スクリプトが動くときは今のページの履歴を置き換える。
  閲覧履歴は消せないので、説明（#konseki）では消えると言わない（docs/review-20261204-quick-exit.md、docs/hanarete.md）。
- この部品は保存した内容を消さない。保存のあるページ（仕事を探す）は、説明にそのことを書く。
- 2026-12-07 外部の報告書（docs/review-20261207-quick-exit.md）を受けて：
  ・トップ・新着・はじめての方へ・運営者など、相談のページ以外にも置く（build.py が with_exit を呼ぶ）。公開する HTML の全部に1つずつ。
  ・説明に「このサイトで保存した内容は消えない」「戻るで前に見たページが開くことがある」を足した。
  ・キーボードで最初に届く場所にも同じリンクを置く（EXIT_SKIP。ふだんは見えず、Tab で来たときだけ出る）。
  ・送り元の情報を渡さない指定（REFERRER_META）を、置いたページの全部にそろえた。スクリプトで移るときは rel="noreferrer" が効かないため。
  ・押した直後に、タブの題名も「天気予報」に替える（移る先の応答が遅い・届かないあいだ、題名が残らないように）。
"""
from __future__ import annotations

import re
from disclosure import DISCLOSURE_SCRIPT, heading_disclosures

EXIT_URL = "https://tenki.jp/"
EXIT_TITLE = "天気予報"
# 移った先に、このサイトから来たことを伝えない（ページ全体の指定。スクリプトで移るときはリンクの rel="noreferrer" が効かない）。
REFERRER_META = '<meta name="referrer" content="no-referrer">'
CHARSET_META = '<meta charset="utf-8">'
# キーボードで最初に届く場所に置く「すぐ閉じる」。ふだんは画面の外にあり、Tab で来たときだけ出る（.skip）。
EXIT_SKIP = f'<a class="skip" id="quickExitTop" href="{EXIT_URL}" rel="noreferrer" aria-describedby="konseki">すぐ閉じる（天気予報のページへ移る）</a>'

EXIT_SCRIPT = DISCLOSURE_SCRIPT + f"""
  // ページ内のリンク（#…）は、履歴を増やさずに移る。増えると「すぐ閉じる」で置き換わるのは最後の1件だけになり、
  // 「戻る」でこのページに戻れてしまう（2026-12-06 内部レビュー C-01）。ほかの処理が止めたクリックと、新しいタブで開く操作には触れない。
  // 畳んだ中（緊急の行 .urgent-fold など）が行き先のときは、開いてから移る。緊急の案内そのもの（#kinkyu）が行き先のときは、全部の行を開く。
  var reveal = function (t) {{
    for (var p = t; p; p = p.parentElement) {{ if (p.tagName === "DETAILS") p.open = true; }}
    disclosureRows.forEach(function (row) {{ if (row.box === t || row.box.contains(t)) setDisclosure(row, true); }});
    if (t.id === "kinkyu") {{ var f = t.querySelectorAll("details.urgent-fold"); for (var i = 0; i < f.length; i++) f[i].open = true; }}
  }};
  // 行全体の囲みではなく、名前と状態を持つ操作部品に着地する。
  var goTo = function (t) {{
    reveal(t);
    var focus = t;
    if (t.id === "kinkyu") focus = t.querySelector(".urgent-hint") || t;
    else if (t.tagName === "DETAILS") focus = t.querySelector("summary") || t;
    else if (t.hasAttribute("data-disclosure")) focus = t.querySelector(".disclosure-toggle") || t.querySelector(".disclosure-heading") || t;
    if (!focus.hasAttribute("tabindex") && !/^(A|BUTTON|INPUT|SELECT|TEXTAREA|SUMMARY)$/.test(focus.tagName)) focus.setAttribute("tabindex", "-1");
    focus.scrollIntoView({{ block: "start" }});
    try {{ focus.focus({{ preventScroll: true }}); }} catch (e) {{ focus.focus(); }}
  }};
  // ほかのページから #… 付きで来たとき（例：トップの「…の相談先」→ #kinkyu、「今夜寝る場所がないときの案内」→ #nerubasho）も同じ。
  var fromHash = function () {{
    var id = ""; try {{ id = decodeURIComponent(location.hash.slice(1)); }} catch (e) {{}}
    var t = id ? document.getElementById(id) : null;
    if (!t || !(t.id === "kinkyu" || (t.closest && t.closest("details, [data-disclosure]")))) return;
    goTo(t);
  }};
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fromHash);
  else fromHash();
  // 初期フラグメントのブラウザ標準処理が、DOMContentLoaded 後に囲みへ
  // 移動してフォーカスを body に戻す場合がある。利用者が既に別の部品に
  // 移っていなければ、読み込み完了時に操作部品へ着地をそろえる。
  window.addEventListener("load", function () {{ if (document.activeElement === document.body) fromHash(); }});
  window.addEventListener("hashchange", fromHash);
  // 印刷のときは、緊急の行と、本文の押すと開く行を全部開く（紙では押せないため）。
  var printState = null;
  window.addEventListener("beforeprint", function () {{
    if (printState) return;
    var f = Array.from(document.querySelectorAll("details.urgent-fold, main details.more, details.foot-more"));
    printState = {{native: f.map(function (el) {{ return {{el: el, open: el.open}}; }}),
      rows: disclosureRows.map(function (row) {{ return {{row: row, open: isOpen(row)}}; }})}};
    f.forEach(function (el) {{ el.open = true; }});
    disclosureRows.forEach(function (row) {{ setDisclosure(row, true); }});
  }});
  window.addEventListener("afterprint", function () {{
    if (!printState) return;
    printState.native.forEach(function (item) {{
      if (!item.open && item.el.contains(document.activeElement)) item.el.querySelector("summary").focus();
      item.el.open = item.open;
    }});
    printState.rows.forEach(function (item) {{ setDisclosure(item.row, item.open); }});
    printState = null;
  }});
  document.addEventListener("click", function (ev) {{
    if (ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    var a = ev.target.closest && ev.target.closest('a[href^="#"]');
    if (!a || !history.replaceState) return;
    var id; try {{ id = decodeURIComponent(a.getAttribute("href").slice(1)); }} catch (e) {{ return; }}
    var t = id ? document.getElementById(id) : null;
    if (!t) return;
    ev.preventDefault();
    history.replaceState(history.state, "", a.getAttribute("href"));
    goTo(t);
  }});
  // すぐ閉じる：今のページの履歴を置き換えて天気予報のページへ移る（戻るボタンでこのページに戻りにくくする）。
  // 閲覧履歴そのものは消せないので、説明（#konseki）では消えると言わない。失敗しても、リンクとして必ず移る。
  // 押した直後に画面を空にし、タブの題名も替える（移る先の応答が遅いあいだ、見出しや題名が残らないように）。
  var leave = function (ev) {{
    try {{ ev.preventDefault(); document.body.innerHTML = ""; try {{ document.title = "{EXIT_TITLE}"; }} catch (e) {{}} window.location.replace("{EXIT_URL}"); }}
    catch (err) {{ window.location.href = "{EXIT_URL}"; }}
  }};
  // 画面の下の帯（#quickExit）と、キーボードで最初に届くリンク（#quickExitTop）の両方で同じ動き。
  ["quickExit", "quickExitTop"].forEach(function (id) {{
    var qe = document.getElementById(id);
    if (qe) qe.addEventListener("click", leave);
  }});
"""

EXIT_DOCK = f'<div class="exit-dock"><a class="exit-btn" id="quickExit" href="{EXIT_URL}" rel="noreferrer" aria-describedby="konseki">すぐ閉じる</a></div>'
# ページのスクリプトのあとに置く（ページ側のクリックの処理が先に動き、隠れた段を出してから移るため）。
EXIT_TAG = '<script>\n(function () {\n  "use strict";' + EXIT_SCRIPT + "})();\n</script>"

NOTE_H = '<p class="notice-h">安全のために、すぐ閉じたいとき</p>'
# 2026-12-09 本人の方針：支援を調べること自体を、人に隠したいこととして扱わない。
# 「すぐ閉じる」は、暴力をふるう人などから身を守るための道具として説明する（恥だから隠す、という書き方をしない）。
NOTE_WHY = '暴力をふるう人など、画面を見られると危ない相手がそばに来たときのためのボタンです。'
NOTE = (NOTE_WHY + '画面の下の「すぐ閉じる」を押すと、天気予報のページに移ります。'
        'このページを開いた記録（閲覧履歴）と、このサイトで保存した内容は消えません。'
        '「戻る」を押すと、前に見たページが開くことがあります。')
# 2026-12-28：スクリプトで移ると（location.replace）、パソコン版の Chromium では、押したページの履歴の出方が、使い方で変わる
# （docs/review-20261207-quick-exit.md の 6。確かめ直す道具は tests/manual/history_after_exit.cjs）。
# - 初めて開いたページで、そのまま押す：履歴の一覧と検索に出ず、天気予報のページの行だけが出る。記録は残っていて、
#   アドレス欄の候補に、行き先の題名つきで出る。天気予報のページの行を消すと、押したページの記録もなくなる。
# - 場面を選んだあと・ページの中のリンクを押したあと（アドレスの末尾が替わる）：押したページの行が、本当の題名で一覧に出る。
# - 読み込み直したあと：押したページの行が、行き先の題名で一覧に出る。前にも同じページを開いていたときも、そう出ることがある
#   （前の回も、開いてそのまま押していたときは、出ない）。
#   行が出るときは、天気予報のページの行を消しても、押したページの行と記録が残る。このサイトの行だけを消しても、記録が残ることがある。
# だから、履歴の一覧から、このサイトの行と、天気予報のページの行を、残さず消す、と案内する（消える、とは言い切らない）。
# 「全部消す」とは書かない（履歴をまるごと消す、と読めるうえ、家賃編のボタンの名前と重なる）。
# ほかのブラウザでは確かめていないので、ブラウザや使い方によって、と書く。
# 履歴の消し方を案内しているページ（家賃編、暴力から離れたあと、若い人）と、サイト全体の説明（はじめての方へ、運営者）に書く。
# 文を変えるときは、tests/test_history_after_exit_20261228.py と tests/test_yachin.cjs、手で書いているページ
# （pages/yachin/index.html の2か所、pages/hajimete.html、pages/unei.html）も直す。
def history_after_exit(page: str = "このページ", again: str = "このページ") -> str:
    """「すぐ閉じる」のあとの履歴の説明。相談のページでは、page も again も「このページ」。
    サイト全体の説明では、page が「押したページ」、again（2回目からの呼び方）が「そのページ」。"""
    return ('履歴を消すときは、履歴の一覧から、このサイトの行と、天気予報のページの行を、残さず消してください。'
            f'「すぐ閉じる」で移ったあとは、ブラウザや使い方によって、{page}が、一覧に、{again}の名前で出ることも、天気予報のページの名前で出ることも、出ないこともあります。'
            '一覧に出ないときも、記録は残っています。'
            f'検索の言葉やアドレスを入れる欄に文字を打つと、候補に{again}が出ることがあります。')


HISTORY_AFTER_EXIT = history_after_exit()
HISTORY_AFTER_EXIT_SITE = history_after_exit("押したページ", "そのページ")
# 新着の一覧など、緊急の囲みがないページ用（下の帯のすぐ上、ページのいちばん下に出す）。
FOOT_NOTE = f'<p id="konseki">安全のために、すぐ閉じたいとき：{NOTE}</p>'


def add_note(safety: str, extra: str = "") -> str:
    """緊急の囲み（#kinkyu）の最後に、「すぐ閉じる」の説明（#konseki）を足す。"""
    i = safety.rindex("</div>")
    return safety[:i] + f'{NOTE_H}\n<p id="konseki">{NOTE}{extra}</p>\n' + safety[i:]


def with_referrer(page: str) -> str:
    """送り元の情報を渡さない指定を足す（文字コードの指定のすぐ後ろ。すでにあれば足さない）。"""
    if REFERRER_META in page:
        return page
    assert page.count(CHARSET_META) == 1, "すぐ閉じる：文字コードの指定が見つからない"
    return page.replace(CHARSET_META, CHARSET_META + "\n" + REFERRER_META, 1)


def with_skip(page: str) -> str:
    """<body …> のすぐ後ろ（キーボードで最初に届く場所）に「すぐ閉じる」のリンクを足す。"""
    m = re.search(r"<body[^>]*>\n?", page)
    assert m and 'id="quickExitTop"' not in page, "すぐ閉じる：先頭のリンクを置けないページ"
    return page[:m.end()] + EXIT_SKIP + "\n" + page[m.end():]


def with_exit(page: str) -> str:
    """できあがったページに「すぐ閉じる」の帯・先頭のリンク・スクリプトと、送り元を渡さない指定を足す。
    説明（#konseki）がないページには足さない（落とす）。"""
    assert page.count("<body") == 1 and page.count("</body>") == 1 and 'id="konseki"' in page, "すぐ閉じる：置けないページ"
    assert 'id="quickExit"' not in page, "すぐ閉じる：もう置いてある"
    m = re.search(r"<body([^>]*)>", page)
    assert "class=" not in m.group(1), "すぐ閉じる：body に class がある"
    page = page[:m.start()] + f'<body class="has-exit-dock"{m.group(1)}>' + page[m.end():]
    page = heading_disclosures(with_skip(with_referrer(page)))
    return page.replace("</body>", EXIT_DOCK + "\n" + EXIT_TAG + "\n</body>")
