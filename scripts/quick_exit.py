"""「すぐ閉じる」（C14 .exit-dock）を相談のページに置くための共通の部品。

- 2026-12-06 暴力から離れたあと（make_hanarete.py）で作り、若い人のページに広げた。同じ日の本人の決定
  （「置いてください」）で、ほかの相談のページにも置く。家賃編（.exit-bar）とお酒・ギャンブル（記録を消して閉じる）は
  それぞれ別の形がすでにあるので、ここでは扱わない。
- 決まり：リンクとして必ず天気予報のページへ移る（スクリプトなしでも）。スクリプトが動くときは今のページの履歴を置き換える。
  閲覧履歴は消せないので、説明（#konseki）では消えると言わない（docs/review-20261204-quick-exit.md、docs/hanarete.md）。
- この部品は保存した内容を消さない。保存のあるページ（仕事を探す）は、説明にそのことを書く。
"""
from __future__ import annotations

EXIT_URL = "https://tenki.jp/"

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

EXIT_DOCK = f'<div class="exit-dock"><a class="exit-btn" id="quickExit" href="{EXIT_URL}" rel="noreferrer" aria-describedby="konseki">すぐ閉じる</a></div>'
# ページのスクリプトのあとに置く（ページ側のクリックの処理が先に動き、隠れた段を出してから移るため）。
EXIT_TAG = '<script>\n(function () {\n  "use strict";' + EXIT_SCRIPT + "})();\n</script>"

NOTE_H = '<p class="notice-h">人に見られたくないとき</p>'
NOTE = '画面の下の「すぐ閉じる」を押すと、天気予報のページに移ります。このページを開いた記録（閲覧履歴）は消えません。'


def add_note(safety: str, extra: str = "") -> str:
    """緊急の囲み（#kinkyu）の最後に、「すぐ閉じる」の説明（#konseki）を足す。"""
    i = safety.rindex("</div>")
    return safety[:i] + f'{NOTE_H}\n<p id="konseki">{NOTE}{extra}</p>\n' + safety[i:]


def with_exit(page: str) -> str:
    """できあがったページに「すぐ閉じる」の帯とスクリプトを足す。説明（#konseki）がないページには足さない（落とす）。"""
    assert page.count("<body>") == 1 and page.count("</body>") == 1 and 'id="konseki"' in page, "すぐ閉じる：置けないページ"
    page = page.replace("<body>", '<body class="has-exit-dock">')
    return page.replace("</body>", EXIT_DOCK + "\n" + EXIT_TAG + "\n</body>")
