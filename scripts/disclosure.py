"""見出しを持つ本文の折りたたみを、見出し＋開閉ボタンにする。

summary 内の見出しはブラウザと支援技術の組合せによって見出しとして
公開されない。HTML では見出しと全文を置き、初期化できた行だけ JS で畳む。
見出しのない補足・緊急の行・メニューは native details のままにする。
"""
from __future__ import annotations

import re


_ROW = re.compile(
    r'<details class="(?P<cls>more(?: more-sec)?)" id="(?P<id>[^"]+)">\s*'
    r'<summary>\s*<(?P<tag>h[234])>(?P<title>.*?)</(?P=tag)>'
    r'(?P<key><span class="more-key">.*?</span>)?</summary>\s*'
    r'<div class="more-body">(?P<body>.*?)</div>\s*</details>', re.S)


def heading_disclosures(page: str) -> str:
    """既存の生成用 details.more を変換する。本文・見出し・既存 id は保持する。

    行の入れ子は C6 で禁止。既存形と違う行を黙って壊さず、生成時に止める。
    変換済みのページにもう一度適用しても変わらない。
    """
    def replace(m: re.Match) -> str:
        hid, body = m['id'], m['body']
        assert '<details' not in body, f'見出しの折りたたみ：入れ子の行（{hid}）'
        for suffix in ('-panel', '-key', '-toggle'):
            assert f'id="{hid}{suffix}"' not in page, f'見出しの折りたたみ：id の重複（{hid}{suffix}）'
        key = ''
        if m['key']:
            key = m['key'].replace('<span class="more-key">', f'<p class="more-key" id="{hid}-key">', 1)
            key = key[:-len('</span>')] + '</p>'
        return (f'<div class="{m["cls"]}" id="{hid}" data-disclosure>'
                f'<{m["tag"]} class="disclosure-heading">{m["title"]}</{m["tag"]}>{key}\n'
                f'<div class="more-body" id="{hid}-panel">{body}</div></div>')

    out = _ROW.sub(replace, page)
    assert not re.search(r'<details class="more(?: more-sec)?"[^>]*>\s*<summary>\s*<h[234]\b', out), '見出しの折りたたみ：未対応の形'
    return out


# quick_exit.py の共通スクリプトの先頭で実行する。同じスコープから
# リンク移動と印刷が開閉を行い、aria-expanded と hidden の二重管理を避ける。
DISCLOSURE_SCRIPT = """
  var disclosureRows = [];
  // ページ内検索で畳んだ中の語が見つかるよう、対応するブラウザでは hidden="until-found" で閉じる
  // （native details は検索で開く。その動きを保つ）。対応しないブラウザでは普通の hidden。
  var untilFound = "onbeforematch" in document.documentElement;
  var isOpen = function (row) { return row.button.getAttribute("aria-expanded") === "true"; };
  var setDisclosure = function (row, open) {
    if (!open && row.panel.contains(document.activeElement)) row.button.focus();
    row.button.setAttribute("aria-expanded", open ? "true" : "false");
    if (open) row.panel.removeAttribute("hidden");
    else row.panel.setAttribute("hidden", untilFound ? "until-found" : "");
  };
  document.querySelectorAll("[data-disclosure]").forEach(function (box) {
    var heading = box.querySelector(".disclosure-heading");
    var panel = document.getElementById(box.id + "-panel");
    if (!heading || !panel) return; // 初期化できない行は、本文を出したままにする。
    var button = document.createElement("button");
    button.type = "button";
    button.className = "disclosure-toggle";
    button.id = box.id + "-toggle";
    button.setAttribute("aria-controls", panel.id);
    var key = document.getElementById(box.id + "-key");
    if (key) button.setAttribute("aria-describedby", key.id);
    while (heading.firstChild) button.appendChild(heading.firstChild);
    heading.appendChild(button);
    var row = {box: box, panel: panel, button: button};
    button.addEventListener("click", function () { setDisclosure(row, !isOpen(row)); });
    // 2行目の要点を押しても開閉する（これまでの行と同じ押せる広さ）。名前と状態を持つのはボタンだけ。
    if (key) key.addEventListener("click", function () { if (!String(window.getSelection && window.getSelection())) setDisclosure(row, !isOpen(row)); });
    // ページ内検索が畳んだ中の語を見つけたとき：ブラウザが開く前に、ボタンの状態をそろえる。
    panel.addEventListener("beforematch", function () { setDisclosure(row, true); });
    // 回答に応じて関連する説明を開くページも、同じ状態更新を使う。
    box.addEventListener("disclosure-open", function () { setDisclosure(row, true); });
    disclosureRows.push(row);
    box.classList.add("disclosure-ready");
    setDisclosure(row, false);
  });
"""
