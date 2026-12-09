"""緊急の案内（#kinkyu）を、押すと開く行（C15 .urgent-fold）に畳む共通の部品。

- 2026-12-07 本人の指示：「各ページの警告文を1番下に下げるか家賃のページのように畳んでください」。
  それまでは大見出しのすぐ下に、囲み（.notice）を全部開いたまま置いていた。スマホでは画面2枚分ほどあり、本文が始まるまでが長かった。
- 形：見出し（.notice-h）ごとに1行。行の文は「どんなときか」をそのまま書く（今夜寝る場所がない…、命の危険があるとき…）。
  押すとその場で相談先が開く。家賃編の「いま、こんなことはありますか」と同じ考え方（当てはまる人だけが開く）。
- 下げずに畳んだ理由：緊急の人が、ページのいちばん上で自分の状況の言葉を見つけ、1回押すだけで番号に届くようにするため。
  ページの下へ移すと、上に残るのは下へ移るリンク1行で、押したあと長い囲みの中から自分の状況を探すことになる。
- 決まり（docs/design-standard.md の C15）：
  ・行の文に、中にある相談の種類を書く。命の危険の行は、中身（警察・救急、死にたいほどつらい、暴力、虐待）を2行目に出す。
  ・`<details>` を使い、スクリプトがなくても開ける。id（#nerubasho など）は行そのものに付け、畳んだ中に置かない（リンクの行き先が見えるように）。
  ・#kinkyu へのリンクで来たときは全部の行を開く。畳んだ中の id へ来たときはその行を開く（quick_exit.py の EXIT_SCRIPT）。印刷のときも全部開く。
  ・110番・119番は「命の危険」の行の中の先頭（2026-12-05 の本人の指示のまま。見出しの下に番号を並べない）。
"""
from __future__ import annotations

import re

HINT = '<h2 class="small urgent-hint">緊急のとき（押すと相談先が出ます）</h2>'

# 命の危険の行の2行目に出す、中身の種類（中にその相談先があるときだけ）。番号そのものは行に書かない。
SUB_RULES = [
    ("tel:110", "警察"),
    ("tel:119", "救急車"),
    ("死にたい", "死にたいほどつらいとき"),
    ("tel:0120279889", "暴力から逃げたいとき"),
    ("tel:189", "子どもの虐待"),
]

_KINKYU = re.compile(r'<div class="notice" id="kinkyu">(.*?)</div>\s*(?=<main\b)', re.S)
_HEAD = re.compile(r'<p class="notice-h"(?: id="([^"]+)")?>(.*?)</p>', re.S)
_JUMP = re.compile(r'<a class="urgent-jump" href="#kinkyu">[^<]*</a>')
_NAV = re.compile(r'<nav class="jumps-wrap"[^>]*>.*?</nav>\n?', re.S)


def sub_line(body: str) -> str:
    """命の危険の行（中に110番がある行）の2行目。ほかの行は空。"""
    if "tel:110" not in body:
        return ""
    labels = [label for _, label in sorted((body.index(key), label) for key, label in SUB_RULES if key in body)]  # 中の並び順のまま
    return "、".join(labels) if len(labels) > 1 else ""  # 1種類だけなら、行の文で足りる


def fold_safety(inner: str) -> str:
    """囲みの中身（見出し＋文・箇条の並び）を、見出しごとの畳んだ行にする。"""
    heads = list(_HEAD.finditer(inner))
    assert heads and not inner[:heads[0].start()].strip(), "緊急の案内：見出しの前に中身がある"
    assert "<div" not in inner and "<details" not in inner, "緊急の案内：入れ子の囲みは扱えない"
    rows = []
    for n, h in enumerate(heads):
        end = heads[n + 1].start() if n + 1 < len(heads) else len(inner)
        body = inner[h.end():end].strip()
        assert body, "緊急の案内：中身のない見出し"
        sub = sub_line(body)
        sub_html = f'<span class="fold-sub">{sub}</span>' if sub else ""
        id_attr = f' id="{h.group(1)}"' if h.group(1) else ""
        rows.append(f'<details class="urgent-fold"{id_attr}><summary><span class="fold-h">{h.group(2)}</span>{sub_html}</summary>\n'
                    f'{body}\n</details>')  # 中身は囲まずに置く（#kinkyu の中の </div> は、いちばん外の1つだけ）
    return '<div class="urgent-folds" id="kinkyu">\n' + HINT + "\n" + "\n".join(rows) + "\n</div>\n"


def fold_urgent(page: str) -> str:
    """できあがったページの緊急の囲みを畳んだ行にし、近道の行（.jumps-wrap）より上に置く。
    近道の中の「…の相談先 ↓」の1行は、畳んだ行が同じ役目をするので外す。"""
    assert len(_KINKYU.findall(page)) == 1, "緊急の案内：囲みが1つ見つからない"
    m = _KINKYU.search(page)
    folds = fold_safety(m.group(1))
    page = page[:m.start()] + page[m.end():]
    navs = list(_NAV.finditer(page))
    assert len(navs) == 1 and len(_JUMP.findall(navs[0].group(0))) == 1, "緊急の案内：近道の行が1つ見つからない"
    nav = _JUMP.sub("", navs[0].group(0))
    assert "urgent-jump" not in nav
    return page[:navs[0].start()] + folds + nav + page[navs[0].end():]
