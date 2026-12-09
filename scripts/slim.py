"""ページの無駄取り（2026-12-08、コタローさん「削れるものは削ったり、省略出来るところは省略したり、畳めるところは畳んだりしてスッキリさせてください」）。

できあがったページ（文字列）に、同じ形の直しをかける。中の文・連絡先・出典は変えない。

- fold_rows：見出しごとに全部開いていた「当てはまる人だけが読む説明」を、押すと開く行にする。
  docs/design-standard.md の C6「分かれ道」の決まりに従う：id は行に付ける。見出しは開閉ボタンの親にし、
  期限や条件の要点は常に見える2行目（.more-key）に置く。disclosure.py が生成用 details を変換し、
  JS が初期化した行だけを畳む。行の中に畳んだ欄を入れない。#… と印刷は quick_exit.py の共通処理を使う。
- fold_foot：ページの下の「無償で提供しています…」の段落を、要点を見出しにした押すと開く行にする。
"""
from __future__ import annotations

import re
from disclosure import heading_disclosures

# 行の中身が終わる場所（見出しのほかに）。目印 <!--row-end-->（行に入れない文の前に置く。できあがりからは消す）、
# 節の終わり、ページの終わりの案内、監修の注意書き。
_STOP = r'<!--row-end-->|</section>|<div class="guide-end"|<!--survey|</main>|<p class="small">この(?:ページ|サイト|案内)は'


def fold_rows(page: str, rows: list[tuple[str, str]], keys: dict[str, str] | None = None) -> str:
    """rows は (id, 見出しの文の始まり)。id がある見出しは id で、ない見出しは文で探して id を付ける。
    見出しから、次の同じ段かそれより上の見出し（または節の終わり）までを1行にする。"""
    keys = keys or {}
    for hid, text in rows:
        m = re.search(rf'<(h[234]) id="{re.escape(hid)}"((?: [a-z-]+="[^"]*")*)>(.*?)</\1>', page, re.S)
        if not m:
            m = re.search(rf'<(h[234])()>({re.escape(text)}.*?)</\1>', page, re.S)
        assert m, f"無駄取り：見出しが見つからない（{hid}）"
        assert text in m.group(3), f"無駄取り：見出しの文が違う（{hid}：{m.group(3)}）"
        tag, lvl = m.group(1), m.group(1)[1]
        end = re.search(rf"<h[2-{lvl}][ >]|{_STOP}", page[m.end():])
        assert end, f"無駄取り：行の終わりが見つからない（{hid}）"
        body = page[m.end():m.end() + end.start()].strip()
        assert body and "<details" not in body and "<section" not in body, f"無駄取り：行の中に畳んだ欄か節がある（{hid}）"
        key = f'<span class="more-key">{keys[hid]}</span>' if hid in keys else ""
        cls = "more more-sec" if tag == "h2" else "more"
        row = (f'<details class="{cls}" id="{hid}"><summary><{tag}>{m.group(3)}</{tag}>{key}</summary>\n'
               f'<div class="more-body">\n{body}\n</div></details>\n')
        page = page[:m.start()] + row + page[m.end() + end.start():]
    assert not (set(keys) - {h for h, _ in rows}), "無駄取り：行のない要点がある"
    return heading_disclosures(page.replace("<!--row-end-->\n", "").replace("<!--row-end-->", ""))


FOOT_FREE = re.compile(r'<p>(このページは無償で提供しています。.*?)</p>', re.S)


def fold_foot(page: str) -> str:
    """ページの下（footer）の「無償で提供しています…」を、押すと開く行にする。文は変えない。"""
    i = page.index("<footer")
    m = FOOT_FREE.search(page, i)
    assert m, "無駄取り：無償の段落が見つからない"
    key = "無償です。手数料を求める業者に注意" if "業者" in m.group(1) else "無償です。入力した内容は送りません"
    return (page[:m.start()] + f'<details class="foot-more"><summary>{key}</summary><p>{m.group(1)}</p></details>'
            + page[m.end():])
