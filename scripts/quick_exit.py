"""「すぐ閉じる」（C14 .exit-dock）を相談のページに置くための共通の部品。

- 2026-12-06 暴力から離れたあと（make_hanarete.py）で作り、若い人のページに広げた。同じ日の本人の決定
  （「置いてください」）で、ほかの相談のページにも置く。家賃編（.exit-bar）とお酒・ギャンブル（記録を消して閉じる）は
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

EXIT_URL = "https://tenki.jp/"
EXIT_TITLE = "天気予報"
# 移った先に、このサイトから来たことを伝えない（ページ全体の指定。スクリプトで移るときはリンクの rel="noreferrer" が効かない）。
REFERRER_META = '<meta name="referrer" content="no-referrer">'
CHARSET_META = '<meta charset="utf-8">'
# キーボードで最初に届く場所に置く「すぐ閉じる」。ふだんは画面の外にあり、Tab で来たときだけ出る（.skip）。
EXIT_SKIP = f'<a class="skip" id="quickExitTop" href="{EXIT_URL}" rel="noreferrer" aria-describedby="konseki">すぐ閉じる（天気予報のページへ移る）</a>'

EXIT_SCRIPT = f"""
  // ページ内のリンク（#…）は、履歴を増やさずに移る。増えると「すぐ閉じる」で置き換わるのは最後の1件だけになり、
  // 「戻る」でこのページに戻れてしまう（2026-12-06 内部レビュー C-01）。ほかの処理が止めたクリックと、新しいタブで開く操作には触れない。
  // 畳んだ中（緊急の行 .urgent-fold など）が行き先のときは、開いてから移る。緊急の案内そのもの（#kinkyu）が行き先のときは、全部の行を開く。
  var reveal = function (t) {{
    for (var p = t; p; p = p.parentElement) {{ if (p.tagName === "DETAILS") p.open = true; }}
    if (t.id === "kinkyu") {{ var f = t.querySelectorAll("details.urgent-fold"); for (var i = 0; i < f.length; i++) f[i].open = true; }}
  }};
  // ほかのページから #… 付きで来たとき（例：トップの「…の相談先」→ #kinkyu、「今夜寝る場所がないときの案内」→ #nerubasho）も同じ。
  var fromHash = function () {{
    var id = ""; try {{ id = decodeURIComponent(location.hash.slice(1)); }} catch (e) {{}}
    var t = id ? document.getElementById(id) : null;
    // 本文の押すと開く行（details.more。2026-12-07：分かれ道の説明を畳んだ）が行き先のときも、その行を開く。
    if (!t || !(t.id === "kinkyu" || (t.closest && t.closest("details")))) return;
    reveal(t);
    t.scrollIntoView({{ block: "start" }});
  }};
  fromHash();
  window.addEventListener("hashchange", fromHash);
  // 印刷のときは、緊急の行と、本文の押すと開く行を全部開く（紙では押せないため）。
  window.addEventListener("beforeprint", function () {{
    var f = document.querySelectorAll("details.urgent-fold, main details.more, details.foot-more"); for (var i = 0; i < f.length; i++) f[i].open = true;
  }});
  document.addEventListener("click", function (ev) {{
    if (ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    var a = ev.target.closest && ev.target.closest('a[href^="#"]');
    if (!a || !history.replaceState) return;
    var id = decodeURIComponent(a.getAttribute("href").slice(1));
    var t = id ? document.getElementById(id) : null;
    if (!t) return;
    ev.preventDefault();
    history.replaceState(history.state, "", "#" + id);
    reveal(t);
    if (!t.hasAttribute("tabindex") && !/^(A|BUTTON|INPUT|SELECT|TEXTAREA|SUMMARY)$/.test(t.tagName)) t.setAttribute("tabindex", "-1");
    t.scrollIntoView({{ block: "start" }});
    try {{ t.focus({{ preventScroll: true }}); }} catch (e) {{}}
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
# 2026-12-09 本人の方針：支援を調べること自体を「人に知られたくないこと」として扱わない。
# 「すぐ閉じる」は、暴力をふるう人などから身を守るための道具として説明する（恥だから隠す、という書き方をしない）。
NOTE_WHY = '暴力をふるう人など、画面を見られると危ない相手がそばに来たときのためのボタンです。'
NOTE = (NOTE_WHY + '画面の下の「すぐ閉じる」を押すと、天気予報のページに移ります。'
        'このページを開いた記録（閲覧履歴）と、このサイトで保存した内容は消えません。'
        '「戻る」を押すと、前に見たページが開くことがあります。')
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
    page = with_skip(with_referrer(page))
    return page.replace("</body>", EXIT_DOCK + "\n" + EXIT_TAG + "\n</body>")
