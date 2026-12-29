"""data/ の内容から静的なサイト（site/）を作る。JavaScriptがなくても読めるHTMLを出す。

使い方: python scripts/build.py [--out site] [--sample]
--sample は表示確認用。画面の上に「見本のデータ」と大きく出す。
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import html
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import JST, ROOT, load_json, notice_url, now_jst, save_json, sister_url_ok  # noqa: E402
from quick_exit import EXIT_DOCK, EXIT_SKIP, EXIT_TAG, FOOT_NOTE, REFERRER_META, with_exit  # noqa: E402

WD = "月火水木金土日"
PLACEHOLDER = "【未記入"
# Search Console の所有確認。meta タグの content の中身と、HTML ファイルの名前の形
VERIFY_TOKEN = re.compile(r"[A-Za-z0-9_-]{10,100}")
VERIFY_FILE = re.compile(r"google[0-9a-f]{8,32}\.html")
# 感想のアンケート。pages/ のHTMLに置いた目印を、設定があれば案内に、なければ空に置き換える
SURVEY_MARK = re.compile(r"<!--survey:([a-z]+)-->")
COUNT_MARK = re.compile(r"<!--count:([a-z]+)-->")
SURVEY_URL = re.compile(r"https://[A-Za-z0-9.-]+/[^\s\"'<>]*")
SURVEY_ENTRY = re.compile(r"entry\.[0-9]{3,20}")
# 家賃編の「最初に出る画面」を公開する HTML に書き込むスクリプト（node で動かす）。理由はスクリプトの先頭に書いた
PRERENDER = ROOT / "scripts" / "prerender_yachin.cjs"


# ページの中から外のサーバーへ読み込み・送信をさせない決まり（Content-Security-Policy）。
# 「ページを開いても外に接続しない」「入力を送らない」という約束を、ブラウザの側でも守らせる二重の備え。
# リンクを押して公式ページや Google 検索・アンケートへ移ることは妨げない（移動はこの決まりの対象外）。
# GitHub Pages は応答ヘッダーを変えられないので meta で書く（frame-ancestors は meta では効かない）。
# スクリプトは、このサイトのファイル（'self'）と、ページの中に書いたスクリプトのうち公開時にハッシュを計算したものだけを動かす。
# 'unsafe-inline' は使わない（2026-11-26 外部レビュー 10：万一ページに文字が差し込まれても、スクリプトとしては動かないように）。
# style はページの中の style 属性を使っているので 'unsafe-inline' を許す（スクリプトは動かせない）。
CSP_REST = ("style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; font-src 'self'; connect-src 'none'; object-src 'none'; "
            "base-uri 'none'; form-action 'none'")


def csp(hashes: tuple[str, ...] = ()) -> str:
    src = " ".join(["'self'"] + [f"'sha256-{h}'" for h in hashes])
    return f"default-src 'self'; script-src {src}; {CSP_REST}"


CSP = csp()
CSP_META = f'<meta http-equiv="Content-Security-Policy" content="{CSP}">'
CSP_META_RE = re.compile(r'<meta http-equiv="Content-Security-Policy" content="[^"]*">')
CHARSET_META = '<meta charset="utf-8">'
INLINE_SCRIPT = re.compile(r"<script>([\s\S]*?)</script>")


def script_hashes(text: str) -> tuple[str, ...]:
    """ページの中に書いたスクリプト（src のない <script>）の中身の SHA-256（ブラウザが比べるのと同じ、UTF-8 の文字列そのまま）。"""
    return tuple(base64.b64encode(hashlib.sha256(m.group(1).encode("utf-8")).digest()).decode("ascii")
                 for m in INLINE_SCRIPT.finditer(text))


def add_csp(text: str) -> str:
    """pages/ から写す HTML に CSP の meta を足す（文字コードの meta のすぐ後ろ。スクリプトより前）。
    ページの中のスクリプトは、ここで計算したハッシュで許す。スクリプトを書き換えたあと（メニュー・アンケートの差し込み、
    家賃編の書き込みのあと）に呼ぶこと。"""
    if CSP_META_RE.search(text) or CHARSET_META not in text:
        return text
    meta = f'<meta http-equiv="Content-Security-Policy" content="{csp(script_hashes(text))}">'
    return text.replace(CHARSET_META, CHARSET_META + "\n" + meta, 1)


# ---------------------------------------------------------------- 開かれた回数を数える（2026-12-09 本人の判断で入れられるようにした）
# config/site.json の analytics.goatcounter_code が空のあいだは、何も入れない（説明の文も「入れていません」のまま）。
# 書いてあるときだけ、全部のページに assets/count.js を足し、CSP の connect-src をその送り先1つだけに開け、説明の文を入れ替える。
# 送るのは、ページの場所（アドレスの「?」「#」より前）と、どのサイトから来たか（サイトの名前まで）だけ。Cookie や端末への保存は使わない。
GC_CODE = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
COUNT_JS = """// ページが開かれた回数を数える（GoatCounter）。scripts/build.py が作る。
// 送るもの：ページの場所（「?」「#」より前）と、どのサイトから来たか（サイトの名前まで）。Cookie や端末への保存は使わない。
(function () {
  "use strict";
  try {
    if (location.hostname !== "__HOST__") return;  // 手元での確認や、写されたページでは数えない
    if (navigator.doNotTrack === "1" || navigator.globalPrivacyControl === true) return;  // 追跡を断る設定の人は数えない
    if (document.visibilityState === "prerender" || window !== window.parent || navigator.webdriver) return;
    if (!navigator.sendBeacon) return;
    var ref = "";
    try {
      if (document.referrer) {
        var u = new URL(document.referrer);
        if (u.hostname !== location.hostname) ref = u.origin + "/";
      }
    } catch (e) {}
    var path = location.pathname.replace(/index\\.html$/, "");
    navigator.sendBeacon("__ENDPOINT__?p=" + encodeURIComponent(path) + (ref ? "&r=" + encodeURIComponent(ref) : "") +
      "&rnd=" + Math.random().toString(36).slice(2, 7));
  } catch (e) {}
})();
"""


def count_endpoint(cfg: dict) -> str:
    """数える送り先（空なら数えない）。形が違う値は公開を止める。"""
    code = ((cfg.get("analytics") or {}).get("goatcounter_code") or "").strip()
    if not code:
        return ""
    if not GC_CODE.fullmatch(code):
        raise ValueError("config/site.json の analytics.goatcounter_code は、GoatCounter のコード（英小文字・数字・ハイフン）だけを書いてください")
    return f"https://{code}.goatcounter.com/count"


def add_count(text: str, depth: int, endpoint: str) -> str:
    """できあがったページに、数えるスクリプトと、その送り先だけを許す CSP を入れる。"""
    m = CSP_META_RE.search(text)
    assert m and m.group(0).count("connect-src 'none'") == 1 and text.count("</body>") == 1, "数える仕組み：CSP か </body> が見つからない"
    text = text[:m.start()] + m.group(0).replace("connect-src 'none'", f"connect-src {endpoint}") + text[m.end():]
    return text.replace("</body>", f'<script src="{"../" * depth}assets/count.js" defer></script>\n</body>')


def check_exit(path: str, text: str) -> None:
    """公開する HTML の全部に「すぐ閉じる」が1つずつあり、送り元を渡さない指定があることを確かめる（なければ公開を止める）。
    新しいページを足して置き忘れたときに、ここで気づく。家賃編とお酒・ギャンブルは、保存も消す別の形（.exit-bar）。"""
    docks = text.count('<div class="exit-dock">') + text.count('<div class="exit-bar">')
    if docks != 1 or REFERRER_META not in text or "https://tenki.jp/" not in text:
        raise ValueError(f"{path}：「すぐ閉じる」（{docks} 個）か、送り元を渡さない指定が足りません（scripts/quick_exit.py の with_exit を呼んでください）")


# サイトのアイコン（ブラウザのタブ・ブックマーク・ホーム画面・検索結果）。画像は assets/icons/（作り方は scripts/make_icons.cjs）。
# Google 検索の結果に出るアイコンとサイト名は、ホスト（tako430ox-eng.github.io）のトップから読まれるので、
# このプロジェクトサイト（…/shien-news/）に書いても検索結果には使われない（docs/site-icon.md）。ブラウザ用には効く。
ICON_LINKS = ('<link rel="icon" href="{up}assets/icons/favicon.ico" sizes="16x16 32x32 48x48">\n'
              '<link rel="icon" href="{up}assets/icons/icon-192.png" type="image/png" sizes="192x192">\n'
              '<link rel="apple-touch-icon" href="{up}assets/icons/apple-touch-icon.png">\n'
              '<link rel="manifest" href="{up}assets/site.webmanifest">\n')


def add_icons(text: str, depth: int) -> str:
    """HTML の head の終わりにアイコンの指定を足す（すでにあれば足さない）。depth はサイトの一番上からの深さ。"""
    if 'rel="icon"' in text or "</head>" not in text:
        return text
    return text.replace("</head>", ICON_LINKS.format(up="../" * depth) + "</head>", 1)


MENU_MARK = "<!--site-menu-->"
# サイトのメニュー（看板の右上の「メニュー」ボタンで開く一覧）。全ページで同じ並び。
# 行き先はサイトの一番上からの道筋（"" はトップ）。新しいページを足したら、ここにも足す。
SITE_MENU = [
    # 2026-12-06 コタローさんの依頼（メニューの欄も整理する）：トップの入口と同じ3つのまとまり・同じ並び
    # （ROUTE_GROUPS）にし、名前もトップの入口と同じ短い名前（config/site.json の route_title）にして1行に収める。
    # 1つ目のまとまりはトップでは見出しなしだが、メニューでは区切りのため「困っているとき」の見出しを付ける。
    # tests/test_menu_20261206.py が、トップとの並び・名前のずれを知らせる。
    ("困っているとき", [
        ("yachin/", "家賃が払えない"),
        ("shitsugyo/", "仕事を失った・辞めた"),
        ("seikatsuhi/", "生活費が足りない"),
        ("seikatsuhogo/", "生活保護を申請したい"),
        ("byouki/", "病気やけがで働けない"),
        ("#help", "困ったときの相談先"),
    ]),
    ("こんな事情・立場のときも", [
        ("kosodate/", "子育て中・ひとり親"),
        ("korei/", "年金だけでは暮らせない"),
        ("gaikoku/", "外国籍・日本語が苦手"),
        ("shogai/", "障害や難病がある"),
        ("hanarete/", "暴力から離れたあと"),
        ("wakamono/", "若い人が困ったとき"),
        ("sasaeru/", "家族・友人を支えたい"),
        ("sake-gamble/", "お酒・ギャンブルの困りごと"),
    ]),
    ("仕事・これからの暮らし", [
        ("shigoto/", "仕事を探す・学び直す"),
        ("tatenaoshi/", "暮らしを立て直す"),
    ]),
    ("新着とこのサイト", [
        ("", "トップ（くらしの助け舟）"),
        ("hajimete.html", "はじめての方へ"),
        ("news.html", "支援の新着の一覧"),
        ("talk.html", "国で話し合っていること"),
        ("about.html", "新着のしくみと出典"),
        ("unei.html", "運営者と連絡先"),
    ]),
]
MENU_ICON = ('<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
             '<path class="i-open" d="M4 6.5h16M4 12h16M4 17.5h16"/><path class="i-close" d="M6 6l12 12M18 6L6 18"/></svg>')


def menu_html(depth: int, current: str) -> str:
    """看板の右上に置くメニューボタンと、開くページの一覧。current は今のページの道筋（例 "sasaeru/denwa/"）。

    ボタンは hidden で出し、assets/menu.js が動いたときだけ見せる。スクリプトがないときは
    ページの下の案内から移れる（今までどおり）。外部への通信はしない。
    """
    up = "../" * depth
    current = current[: -len("index.html")] if current.endswith("index.html") else current
    # 2026-12-08 コタローさんの依頼（メニューの項目が増えたので畳む）：まとまりごとに、見出しを押すと開く行にする
    # （details と summary。スクリプトなしで開閉でき、キーボードでも使える）。今いるページのまとまりは開いておく。
    # どのまとまりにも入らないページ（404 など）では、1つ目の「困っているとき」を開いておく。
    groups = []
    for title, items in SITE_MENU:
        rows = []
        here = False
        for path, label in items:
            if path == "#help":
                href = "#help" if current == "" else up + "index.html#help"
            else:
                href = up + path or "./"
            mark = ""
            if path == current:
                mark = ' aria-current="page"'
            elif path and path.endswith("/") and current.startswith(path):
                mark = ' aria-current="true"'
            here = here or bool(mark)
            rows.append(f'<li><a href="{e(href)}"{mark}>{e(label)}</a></li>')
        groups.append((here, f'<summary><span class="site-menu-h">{e(title)}</span></summary><ul>{"".join(rows)}</ul></details>'))
    if not any(here for here, _ in groups):
        groups[0] = (True, groups[0][1])
    groups = ['<details class="site-menu-group"' + (" open" if here else "") + ">" + body for here, body in groups]
    return (f'<button type="button" class="menu-btn" data-site-menu aria-expanded="false" aria-controls="site-menu" hidden>'
            f'{MENU_ICON}<span class="menu-label">メニュー</span></button>'
            f'<nav class="site-menu" id="site-menu" aria-label="サイトのメニュー" hidden>{"".join(groups)}</nav>'
            f'<script src="{up}assets/menu.js" defer></script>')


def prerender_yachin(text: str) -> str:
    """家賃編の本文（今日やること・手順・制度の候補）を、プログラムなしでも読めるように書き込む。

    node がない、または失敗したときは、元の HTML をそのまま返す（公開は止めない）。
    """
    node = shutil.which("node")
    if not node:
        print("家賃編の本文の書き込みを飛ばしました：node が見つかりません", file=sys.stderr)
        return text
    try:
        r = subprocess.run([node, str(PRERENDER)], input=text, capture_output=True, text=True, encoding="utf-8", timeout=60)
    except (OSError, subprocess.TimeoutExpired) as ex:
        print(f"家賃編の本文の書き込みを飛ばしました：{ex}", file=sys.stderr)
        return text
    if r.returncode != 0 or 'id="say_first_call"' not in r.stdout:
        print("家賃編の本文の書き込みを飛ばしました：" + (r.stderr.strip().splitlines() or ["結果が空です"])[-1], file=sys.stderr)
        return text
    return r.stdout


def e(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def jdate(iso: str | None, with_year=False) -> str:
    if not iso:
        return "日付なし"
    d = date.fromisoformat(iso[:10])
    s = f"{d.month}月{d.day}日（{WD[d.weekday()]}）"
    return f"{d.year}年{s}" if with_year else s


def safe_link(url) -> bool:
    """リンクに出してよいURLか（http・https だけ）。取得側でも捨てているが、保存データが古い・壊れたときの二重の備え。"""
    return isinstance(url, str) and urlsplit(url.strip()).scheme.lower() in ("http", "https")


def visible(it: dict) -> bool:
    return it.get("publish") == "auto" and not it.get("excluded") and bool(it.get("topics")) and safe_link(it.get("url"))


def resolve_notes(store: dict, notes: list[dict]) -> dict[str, dict]:
    """説明を告知IDに結ぶ。共有URL・旧混在行への曖昧な説明は公開しない。"""
    items_by_id = defaultdict(list)
    items_by_url = defaultdict(list)
    for it in store["items"]:  # 非表示の告知も数える。表示対象だけでは一意とは限らない。
        items_by_id[it["id"]].append(it)
        items_by_url[notice_url(it["url"])].append(it)
    shared = {notice_url(url) for url in store.get("shared_urls", [])}
    shared.update(notice_url(it["url"]) for it in store.get("legacy_items", []))
    explicit = defaultdict(list)
    legacy = defaultdict(list)
    invalid_urls = set()
    for n in notes:
        url = notice_url(n["url"]) if isinstance(n.get("url"), str) else ""
        if "item_id" in n:
            iid = n["item_id"]
            if not isinstance(iid, str) or not iid:
                invalid_urls.add(url)
                print("やさしい説明を保留：item_id が空か文字列ではありません", file=sys.stderr)
                continue
            explicit[iid].append(n)
        else:
            legacy[url].append(n)

    resolved = {}
    for iid, group in explicit.items():
        candidates = items_by_id.get(iid, [])
        if len(group) != 1 or len(candidates) != 1 or group[0].get("url") != candidates[0]["url"]:
            invalid_urls.update(notice_url(n["url"]) for n in group if isinstance(n.get("url"), str))
            print(f"やさしい説明を保留：item_id={iid} の指定が重複・不明、または URL が一致しません", file=sys.stderr)
            continue
        resolved[iid] = group[0]
    for url, group in legacy.items():
        candidates = items_by_url.get(url, [])
        if not url or len(group) != 1 or len(candidates) != 1 or url in shared or url in invalid_urls:
            print(f"やさしい説明を保留：URL だけでは対象を一意に決められません：{url}", file=sys.stderr)
            continue
        iid = candidates[0]["id"]
        if len(items_by_id[iid]) != 1:
            print(f"やさしい説明を保留：告知IDが重複しています：{iid}", file=sys.stderr)
            continue
        # ID指定に誤り・重複がある場合も、古いURL指定へ戻して隠さない。
        if iid not in explicit:
            resolved[iid] = group[0]
    return resolved


class Site:
    def __init__(self, data_dir: Path, sample: bool = False):
        self.cfg = load_json(ROOT / "config" / "site.json", {})
        self.rules = load_json(ROOT / "config" / "rules.json", {})
        self.sources = {s["id"]: s for s in load_json(ROOT / "config" / "sources.json", {"sources": []})["sources"]}
        self.store = load_json(data_dir / "items.json", {"items": [], "updated": None})
        self.health = load_json(data_dir / "health.json", {"sources": {}})
        self.notes = resolve_notes(self.store, load_json(data_dir / "notes.json", {"notes": []})["notes"])
        self.deadlines = load_json(data_dir / "deadlines.json", {"deadlines": []})["deadlines"]
        self.sample = sample
        self.topics = {t["slug"]: t for t in self.rules["topics"]}
        self.kinds = {k["id"]: k for k in self.rules["kinds"]}
        self.kinds[self.rules["default_kind"]["id"]] = self.rules["default_kind"]
        self.built = now_jst()
        # 公式資料で対象期間を確認した記事だけ、最終日の翌日（日本時間）から掲載を終える。
        expired_urls = {
            url for url, period in self.rules.get("reviewed_notice_periods", {}).items()
            if date.fromisoformat(period["last_day"]) < self.built.date()
        }
        self.items = [it for it in self.store["items"] if visible(it) and it["url"] not in expired_urls]
        talk_kinds = {k["id"] for k in self.rules["kinds"] if k.get("group") == "talk"}
        useful_kinds = set(self.rules.get("useful_kinds", []))
        # 3つに分ける。暮らしに役立つお知らせ（制度の変更・募集/申請・相談窓口・注意）、
        # 国で話し合っていること（会議・意見募集・調査）、そのほかのお知らせ（行事・広報など）
        # useful_kinds を書かないときは、話し合い以外をすべて役立つ欄に出す（そのほかは空）
        # group が other の種類（行事・広報。2026-11-21 コタローさんの判断）は、いつも「そのほかのお知らせ」に出す
        # 2026-12-06：終わった行事の報告（report）と広報（pr）も other に足した（新着の分け方を進めてよいとの、コタローさんの了承）
        other_kinds = {k["id"] for k in self.rules["kinds"] if k.get("group") == "other"}
        useful_kinds = set(self.rules.get("useful_kinds") or {it["kind"] for it in self.items} - talk_kinds - other_kinds)
        self.useful = [it for it in self.items if it["kind"] in useful_kinds]
        self.talk = [it for it in self.items if it["kind"] in talk_kinds]
        self.other = [it for it in self.items if it["kind"] not in useful_kinds and it["kind"] not in talk_kinds]
        oks = [h.get("last_ok") for h in self.health.get("sources", {}).values() if h.get("last_ok")]
        # 「最後に情報源から実際に取れた時刻」。ページを作り直しただけでは新しくならない
        self.fresh = max(oks) if oks else ""

    # ------------------------------------------------------------ 部品
    def url(self, path: str) -> str:
        """公開URL。トップは index.html を付けない形（人がリンクやブックマークに使う形）に揃える。"""
        if path == "index.html" or path.endswith("/index.html"):
            path = path[: -len("index.html")]
        return urljoin(self.cfg["base_url"], path)

    @staticmethod
    def newest(items: list[dict]) -> str | None:
        """一覧に載っているお知らせのうち、いちばん新しい日付（サイトマップの lastmod に使う）。"""
        days = [(it.get("published") or it.get("first_seen") or "")[:10] for it in items]
        days = [d for d in days if d]
        return max(days) if days else None

    def share_meta(self) -> str:
        """共通の共有画像。利用者の入力や相談内容は含めない。"""
        image = e(self.url("assets/kurashi-share.png"))
        alt = "くらしの助け舟。生活に困ったときの、相談先と次の一歩。無料・登録不要。"
        return f"""<meta property="og:image" content="{image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(alt)}">
<meta name="twitter:card" content="summary_large_image">
"""

    def head(self, title: str, desc: str, path: str, depth: int) -> str:
        up = "../" * depth
        canon = self.url(path)
        verify = self.cfg.get("google_site_verification", "")
        if verify and not VERIFY_TOKEN.fullmatch(verify):
            raise ValueError("config/site.json の google_site_verification は content=\"…\" の中身だけを書いてください")
        return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
{CSP_META}
{REFERRER_META}
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canon)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{e(canon)}">
<meta property="og:site_name" content="{e(self.cfg.get('brand', self.cfg['name']))}">
{self.share_meta() if path == "index.html" else ""}
{f'<meta name="google-site-verification" content="{e(verify)}">' + chr(10) if verify else ""}<meta name="theme-color" content="#fffaf2">
<link rel="alternate" type="application/atom+xml" title="{e(self.cfg['name'])}" href="{up}feed.xml">
<link rel="stylesheet" href="{up}assets/fonts.css">
<link rel="stylesheet" href="{up}assets/tokens.css">
<link rel="stylesheet" href="{up}assets/site.css">
<link rel="stylesheet" href="{up}assets/menu.css">
</head>
<body class="has-exit-dock" data-generated="{e(self.fresh)}" data-stale-hours="{e(self.cfg.get('stale_hours', 72))}">
{EXIT_SKIP}
<a class="skip" href="#main">本文へ</a>
"""

    def header(self, depth: int, current: str, hero: bool = False) -> str:
        up = "../" * depth
        sample = ""
        if self.sample:
            sample = '<div class="sample">画面の確認用の見本です。並んでいる項目は2026年11月12〜13日に各機関の新着一覧に実際に出ていた見出しの一部で、公開後は毎日の自動取得の結果に置き換わります。</div>'
        brand = e(self.cfg.get("brand", self.cfg["name"]))
        logo = '<svg class="logo" viewBox="0 0 30 30" aria-hidden="true" focusable="false"><path d="M15 3.5 V20" stroke="var(--c-sign-ink)" stroke-width="2" stroke-linecap="round"/><path d="M17 5 L25 18.5 H17 Z" fill="var(--c-sign-ink)"/><path d="M13 9 L7 18.5 H13 Z" fill="var(--c-sign-accent)"/><path d="M3.5 21 H26.5 L22.5 27 H7.5 Z" fill="var(--c-sign-accent)" stroke="var(--c-sign-ink)" stroke-width="2" stroke-linejoin="round"/></svg>'
        if hero:
            top = f"""<div class="brandrow topbar">{logo}<span class="brandname"><span class="brand">{brand}</span><span class="tag">困ったときの入口</span></span>{menu_html(depth, current)}</div>
<header class="hero hero-home">
 <h1>困りごとから、<br><em>次の一歩</em>を探す。</h1>
 <p class="lead">相談先と、伝える言葉が分かります。<a href="hajimete.html">はじめての方へ</a></p>
</header>"""
        else:
            top = f"""<div class="brandrow topbar">{logo}<span class="brandname"><a class="brand" href="{up or './'}">{brand}</a><span class="tag">新着</span></span>{menu_html(depth, current)}</div>"""
        return f"""{sample}<div class="page">
{top}
<div id="stale" class="notice" role="status" hidden></div>
"""

    def footer(self, depth: int) -> str:
        up = "../" * depth
        return f"""<footer class="foot">
  <p>このページは、国の機関の公式ページに出た新着情報を、プログラムで毎日自動で集めて並べたものです。国が作ったページではありません。見出しは公式ページのままで、内容の要約や判断はしていません。申請できるか、いつまでかなどは、必ずリンク先の公式ページか窓口で確かめてください。</p>
  <p><a href="{up}about.html">新着のしくみと出典（情報源の状態）</a> ・ <a href="{up}feed.xml">新着をRSSで受け取る</a></p>
{self.survey_foot(up)}  <p>情報源から最後に取得できた時刻：{e(self.updated_text())}</p>
  {FOOT_NOTE}
</footer>
</div>
{EXIT_DOCK}
<script src="{up}assets/site.js" defer></script>
{EXIT_TAG}
</body>
</html>
"""

    # ------------------------------------------------------------ 感想のアンケート
    def count_text(self, name: str) -> str:
        """数える仕組みの説明（目印 <!--count:…--> の場所に入る）。入れていない間と、入れている間で文を替える。"""
        on = bool(count_endpoint(self.cfg))
        if name == "short":   # はじめての方へ
            if not on:
                return "無料です。登録はいりません。広告もアクセス解析も入れていません。"
            return ('無料です。登録はいりません。広告は入れていません。どのページが何回開かれたかだけを、Cookie を使わない方法で数えています'
                    '（<a href="unei.html#kazu">数え方</a>）。')
        if name == "unei":    # 運営者と連絡先「入力した内容について」の1行目
            if not on:
                return "入力内容を運営者へ送る機能はありません。アクセス解析や広告のプログラムも入れていません。"
            return ('入力内容を運営者へ送る機能はありません。広告のプログラムも入れていません。'
                    'どのページが何回開かれたかは数えています（<a href="#kazu">下の「ページが開かれた回数の数え方」</a>）。')
        if name == "detail":  # 運営者と連絡先：何を、どこへ、何のために送るか
            if not on:
                return ""
            host = urlsplit(count_endpoint(self.cfg)).netloc
            return f"""<h2 id="kazu">ページが開かれた回数の数え方</h2>
<p>どのページが役に立っているかを知り、直す順番を決めるために、ページが開かれた回数を数えています（2026年12月から）。だれが見たかは調べていません。</p>
<ul>
<li><b>送るもの</b>：開いたページの場所（たとえば「/shien-news/yachin/」。アドレスの「?」や「#」より後ろは送りません）と、ほかのサイトから来たときはそのサイトの名前（たとえば「www.google.com」）。この2つだけです。</li>
<li><b>送らないもの</b>：選んだ内容、入力した内容、メモ、検索した言葉。</li>
<li><b>送り先</b>：GoatCounter（アクセスを数えるサービス。運営はアイルランド、サーバーはフィンランドとドイツにあると説明されています。送り先のアドレスは {e(host)}）。</li>
<li><b>GoatCounter の側で分かること</b>：接続のときにどのサイトにも届く情報（IPアドレス、ブラウザの種類）から、ブラウザとOSの種類、おおよその国や地域を集計します。同じ人が続けて見たときに1回と数えるため、IPアドレスなどから作った符号を最長8時間、メモリの中だけに置きます。IPアドレスそのものは保存しない、と GoatCounter は説明しています（<a href="https://www.goatcounter.com/privacy" rel="noopener">GoatCounter の説明（英語）</a>）。</li>
<li><b>使っていないもの</b>：Cookie、端末への保存、広告、ほかのサイトをまたいで人を追う仕組み。</li>
<li><b>数えられたくないとき</b>：ブラウザの「追跡しないよう求める」設定（Do Not Track や Global Privacy Control）をオンにしていると、送りません。広告やトラッキングを止める機能でも止まります。止めても、ページはそのまま使えます。</li>
</ul>"""
        if name == "about":   # 新着のしくみと出典
            if not on:
                return ("このページは利用する人の情報を集めていません。アクセス解析や広告のプログラムも入れていません。"
                        "見出しに使っている書体（Zen Maru Gothic）もこのサイトの中に置いているので、ページを開いてもほかの会社のサーバーには接続しません（公開に使っている GitHub を除く）。")
            return ('広告のプログラムは入れていません。どのページが何回開かれたかだけを、Cookie を使わない方法で数えています'
                    '（<a href="unei.html#kazu">数え方</a>）。見出しに使っている書体（Zen Maru Gothic）はこのサイトの中に置いています。'
                    'ページを開いたときに接続するのは、公開に使っている GitHub と、回数を数える GoatCounter だけです。')
        if name == "tool":    # お酒・ギャンブルのページの下（2026-12-26：数え始めたあとも「解析も使っていません」と出ていたのを直した）
            if not on:
                return "アクセス解析や広告も使っていません。"
            # 「Cookie」という語は使わない：このページでは、記録の消し方として Cookie やサイトのデータの削除を勧める文を
            # 禁じていて（tests/multitab.browser.cjs）、公開前のテストがこの語で止まる。くわしい説明はリンク先にある。
            return ('広告は使っていません。このページが何回開かれたかだけを数えています'
                    '（<a href="../unei.html#kazu">数え方</a>）。')
        raise ValueError(f"数える仕組みの説明：知らない目印 {name}")

    def survey(self) -> dict:
        """config/site.json の survey。url が空なら {}（どこにもアンケートを出さない）。形が違えば止める。"""
        sv = self.cfg.get("survey") or {}
        url = sv.get("url", "")
        if not url:
            return {}
        if not SURVEY_URL.fullmatch(url):
            raise ValueError("config/site.json の survey.url は https:// で始まるアンケートのアドレスだけを書いてください")
        entry = sv.get("page_entry", "")
        if entry and not SURVEY_ENTRY.fullmatch(entry):
            raise ValueError("config/site.json の survey.page_entry は entry.数字 の形で書いてください（事前入力リンクから写す）")
        return sv

    def survey_url(self, page: str) -> str:
        """アンケートのアドレス。page_entry があれば、開いたページを最初から選んだ状態にする。"""
        sv = self.survey()
        url, entry = sv["url"], sv.get("page_entry", "")
        value = (sv.get("page_values") or {}).get(page, "")
        if entry and value:
            url += ("&" if "?" in url else "?") + "usp=pp_url&" + entry + "=" + quote(value)
        return url

    def survey_prefill(self, page: str) -> str:
        """事前入力で Google に伝わるページの種類。事前入力しないなら空。"""
        sv = self.survey()
        return (sv.get("page_values") or {}).get(page, "") if sv.get("page_entry") else ""

    def survey_note(self, up: str, page: str = "") -> str:
        sv = self.survey()
        svc = e(sv.get("service", "外部のフォーム"))
        # 事前入力の値はアドレスに入るので、送信しなくても、開いた時点でフォームの会社に伝わる（2026-11-26 外部レビュー 8）
        kind = self.survey_prefill(page)
        told = (f'開くと、このページの種類（「{e(kind)}」）がアドレスの一部として{svc}に伝わります。' if kind else "")
        return (f'押すと、{svc}が別の画面で開きます。{told}このページで選んだ内容やメモは送られません。'
                # 2026-12-08 無駄取り：「答えは送信を押したときだけ運営者に届く」は、リンク先（運営者ページ #kansou）に書いてある
                '名前や連絡先は聞きません。'
                f'返事はできないので、困っていることは相談先に連絡してください。<a href="{up}unei.html#kansou">アンケートについて</a>')

    def survey_block(self, page: str, depth: int) -> str:
        """pages/ のページ（家賃編など）の最後に置く案内。設定がなければ空。"""
        if not self.survey():
            return ""
        up = "../" * depth
        return f"""<section class="survey stack small" aria-labelledby="survey-h">
    <strong id="survey-h">使ってみて、どうでしたか</strong>
    <p><a class="survey-link" href="{e(self.survey_url(page))}" target="_blank" rel="noopener">感想のアンケートに答える（任意・1分）</a></p>
    <p class="muted">{self.survey_note(up, page)}</p>
  </section>"""

    def survey_unei(self) -> str:
        """運営者ページに置く、アンケートで何がどこへ送られるかの説明。設定がなければ空。"""
        sv = self.survey()
        if not sv:
            return ""
        svc = e(sv.get("service", "外部のフォーム"))
        prefill_note = ("どのページから開いたか（家賃・失業・支える人へ・新着）は、最初から選んだ状態で開きます（変えられます）。この選んだ状態はアンケートのアドレスに入っているので、送信しなくても、開いた時点で Google社に伝わります。"
                        if sv.get("page_entry") else
                        "アンケートは、どのページから開いても何も選ばれていない状態で開きます。どのページを使ったかは、答える人が自分で答えます（開いただけでは伝わりません）。")
        return f"""<h2 id="kansou">感想のアンケートについて</h2>
<ul>
<li>ページを直すための、任意のアンケートです。答えなくても、どのページもそのまま使えます。</li>
<li>{svc}（Google社のサービス）を使っています。アンケートを開いたときと送信したときに Google社のサーバーに接続し、答えは Google社のサーバーに保存されます。</li>
<li>運営者に届くのは、送信したアンケートの答えだけです。このサイトで選んだ内容やメモは送られません。メールアドレスは集めない設定にしています。{prefill_note}</li>
<li>名前・住所・電話番号・メールアドレスや、相談の具体的な中身は書かないでください。書かれていた場合は、運営者が見つけしだい消します。</li>
<li>アンケートには返事ができません。困っていることは、下の相談先か、お住まいの市区町村の窓口に連絡してください。</li>
<li>答えはページを直すためだけに使います。外に出すときは、人数や割合と、だれのものか分からないように直した要点だけにします。</li>
<li>アンケートで、お金、パスワード、名前や電話番号を聞くことはありません。<a href="{e(sv['url'])}" rel="noopener">アンケートを開く</a></li>
</ul>"""

    def survey_foot(self, up: str) -> str:
        if not self.survey():
            return ""
        return f'  <p><a href="{e(self.survey_url("news"))}" target="_blank" rel="noopener">感想のアンケートに答える（任意・1分）</a><br>{self.survey_note(up, "news")}</p>\n'

    def updated_text(self) -> str:
        u = self.fresh
        if not u:
            return "まだ取得していません"
        d = datetime.fromisoformat(u).astimezone(JST)
        return f"{d.year}年{d.month}月{d.day}日 {d.hour}時{d.minute:02d}分（日本時間）"

    def source_warnings(self) -> str:
        bad = [h for h in self.health.get("sources", {}).values() if h.get("failures", 0) >= 2]
        if not bad:
            return ""
        names = "、".join(e(h["name"]) for h in bad)
        return f'<div class="notice" role="status">{names}の新着が、いま自動で取れていません。この情報源の最新の情報は、公式ページで直接確かめてください。</div>'

    def chips(self, depth: int, current: str | None) -> str:
        up = "../" * depth
        counts = {t: 0 for t in self.topics}
        for it in self.useful:
            for t in it["topics"]:
                counts[t] = counts.get(t, 0) + 1
        # 2026-11-28 外部レビュー 5：スマホで分野ボタン（11個）が縦に長く並び、記事がなかなか見えなかった。
        # 押すと開く「分野で絞る」にまとめ、今の分野は閉じたままでも見出しの文で分かるようにする（スクリプトなしで動く <details>）
        now = "すべて" if current is None else self.topics.get(current, {}).get("label", "")
        out = [f'<details class="filter"><summary>分野で絞る<span class="now">いま：{e(now)}</span></summary>',
               '<nav class="chips" aria-label="分野で絞る">']
        cls = ' aria-current="page"' if current is None else ""
        out.append(f'<a class="chip" href="{up}news.html"{cls}>すべて</a>')
        # 新着が0件の分野も出す（分野のページは必ず作るので、どこからも行けないページを作らない。2026-12-06 内部レビュー B3-02）
        for slug, t in self.topics.items():
            cls = ' aria-current="page"' if current == slug else ""
            out.append(f'<a class="chip" href="{up}t/{slug}.html"{cls}>{e(t["label"])}<span class="n">新着{counts.get(slug, 0)}件</span></a>')
        out.append("</nav></details>")
        return "\n".join(out)

    def card(self, it: dict, depth: int) -> str:
        k = self.kinds.get(it["kind"], self.rules["default_kind"])
        tags = "".join(f'<li>{e(self.topics[t]["label"])}</li>' for t in it["topics"] if t in self.topics)
        extra = ""
        if it.get("business"):
            extra += '<li class="biz">事業者向けかもしれません</li>'
        note = self.notes.get(it["id"])
        note_html = ""
        if note:
            note_html = (f'<div class="plain"><p class="plain-h">やさしい説明（人が公式ページで確かめました：{e(jdate(note["checked"], True))}）</p>'
                         f'<p>{e(note["text"])}</p></div>')
        src = self.sources.get(it["source"], {})
        return f"""<li class="card kind-{e(it['kind'])}">
 <p class="meta"><span class="kind" title="{e(k['hint'])}">{e(k['label'])}</span><span class="sr-only">、</span><span class="src">{e(it['source_name'])}</span></p>
 <h3 class="title"><a href="{e(it['url'])}" rel="noopener">{e(it['title'])}</a></h3>
 {f'<p class="hint">{e(k["hint"])}</p>' if k.get('hint') else ''}
 {note_html}
 <ul class="tags" aria-label="分野（見出しの言葉から自動で付けたもの）">{tags}{extra}</ul>
 <p class="credit">{e(src.get('credit', '出典：' + it['source_name']))}（<a href="{e(it['url'])}" rel="noopener">公式ページ</a>）</p>
</li>"""

    def talk_box(self, depth: int, items: list[dict], scope: str = "") -> str:
        """会議・意見募集・調査をまとめた囲み。最新3件と、一覧ページへのリンク。"""
        up = "../" * depth
        if not items:
            return ""
        latest = "".join(f'<li><a href="{e(it["url"])}" rel="noopener">{e(it["title"])}</a><span class="small">（{e(it["source_name"])}・{e(jdate(it.get("published")))}）</span></li>' for it in items[:3])
        return f"""<section class="box talk">
 <h2>{e(scope)}国で話し合っていること<span class="n">{len(items)}件</span></h2>
 <p class="small">審議会や検討会の開催、意見募集、調査の結果です。<b>検討段階の案と、すでに公表された調査結果などを含みます。支援を利用できるかは、公式ページで確かめてください。</b>会議の見出しだけで、制度が決まった・変わったとは判断しないでください。</p>
 <ul class="talk-list">{latest}</ul>
 <a class="more-link" href="{up}talk.html">話し合いの一覧を見る</a>
</section>"""

    def other_box(self, depth: int, items: list[dict], scope: str = "") -> str:
        """行事・広報、終わった行事の報告など（rules.json の group が other の種類）。最新3件と一覧へのリンク。"""
        up = "../" * depth
        if not items:
            return ""
        latest = "".join(f'<li><a href="{e(it["url"])}" rel="noopener">{e(it["title"])}</a><span class="small">（{e(it["source_name"])}・{e(jdate(it.get("published")))}）</span></li>' for it in items[:3])
        return f"""<section class="box talk">
 <h2>{e(scope)}そのほかのお知らせ<span class="n">{len(items)}件</span></h2>
 <p class="small">行事や広報、すでに終わった会議や行事の報告などです。見出しの言葉だけで分けているので、ここに役立つお知らせがまぎれていることもあります。</p>
 <ul class="talk-list">{latest}</ul>
 <a class="more-link" href="{up}other.html">そのほかのお知らせの一覧を見る</a>
</section>"""

    def list_by_day(self, items: list[dict], depth: int, limit: int | None = None) -> str:
        if not items:
            return '<p class="empty">いまのところ、この欄に出せる新しいお知らせはありません。国の新着の多くは会議の開催や行事・広報のお知らせで、制度の変更や申請の受け付けが出ない週もあります。下の「困ったときの相談先」もご覧ください。</p>'
        out = []
        cur = None
        for it in items[:limit] if limit else items:
            # 掲載日（各機関のページの日付）で分ける。掲載日が取れなかったものは、取得した日と分かるように書く（混同させない）
            d = it.get("published") or ("取得" + it["first_seen"][:10])
            if d != cur:
                if cur is not None:
                    out.append("</ol>")
                label = f"{jdate(d)} 掲載" if it.get("published") else f"{jdate(d[2:])} に取得（掲載日が分からないもの）"
                out.append(f'<h2 class="day">{e(label)}</h2><ol class="cards">')
                cur = d
            out.append(self.card(it, depth))
        out.append("</ol>")
        return "\n".join(out)

    LIST_OPEN = 30  # 話し合い・そのほかの一覧で、最初から開いておく件数の目安（同じ日の分は切らずに最後まで出す）

    def list_folded(self, items: list[dict], depth: int, limit: int = 150) -> str:
        """新しいほうから LIST_OPEN 件ほどを出し、それより前は押すと開く行にまとめる（2026-12-08 無駄取り。
        話し合いの一覧は 390px 幅で 5万px を超えていた）。件数も中身も減らさない。印刷の前には開く（quick_exit.py）。"""
        items = items[:limit]
        cut = min(self.LIST_OPEN, len(items))
        day = lambda it: it.get("published") or ("取得" + it["first_seen"][:10])  # noqa: E731
        while 0 < cut < len(items) and day(items[cut]) == day(items[cut - 1]):
            cut += 1
        out = self.list_by_day(items[:cut], depth)
        rest = items[cut:]
        if rest:
            out += (f'\n<details class="more more-sec" id="older"><summary>もっと前のお知らせ（{len(rest)}件）を見る</summary>'
                    f'<div class="stack">{self.list_by_day(rest, depth)}</div></details>')
        return out

    def deadlines_html(self) -> str:
        today = self.built.date().isoformat()
        live = sorted([d for d in self.deadlines if d.get("deadline", "") >= today], key=lambda d: d["deadline"])
        if not live:
            return ""
        rows = "".join(
            f'<li><span class="dl">{e(jdate(d["deadline"]))}まで</span> <a href="{e(d["url"])}" rel="noopener">{e(d["title"])}</a>'
            f'<span class="small">（{e(d.get("who", ""))}／{e(d["source_name"])}／{e(jdate(d["checked"], True))}に確認）</span></li>'
            for d in live)
        return f'<section class="box"><h2>もうすぐ締め切り（人が確かめたもの）</h2><ul class="deadlines">{rows}</ul></section>'

    def help_html(self, depth: int, topic: str | None = None, with_tools: bool = True) -> str:
        # トップでは、上の「困りごとを選ぶ」に同じ3つの入口があるので繰り返さない（2026-12-02）
        tools = [t for t in self.cfg.get("tools", []) if with_tools and (topic is None or topic in t.get("topics", []))]
        tool_html = "".join(f'<li class="tool"><a href="{e(t["url"])}" rel="noopener">{e(t["label"])}</a></li>' for t in tools)
        # 2026-12-08 無駄取り：分野を絞っていないページ（新着の一覧・しくみ・話し合い・そのほか）では、相談の全ページ（15本）を
        # 並べず、トップの「困っていることを選ぶ」への入口1つにする（同じ一覧がトップと上のメニューにあるため）
        if topic is None and len(tools) > 3:
            tool_html = f'<li class="tool"><a href="{e(self.url("index.html"))}">困りごとから、相談先と次の一歩を探す（くらしの助け舟のトップ）</a></li>'
        links = "".join(f'<li><a href="{e(l["url"])}" rel="noopener">{e(l["label"])}</a><span class="small">（{e(l["by"])}）</span></li>' for l in self.cfg.get("help_links", []))
        return f"""<section class="box help" id="help">
 <h2>困ったときの相談先</h2>
 <p>新着を読むより、まず相談したほうが早いこともあります。命の危険があるときは、迷わず110番・119番に電話してください。</p>
 <ul class="links">{tool_html}{links}</ul>
</section>"""

    # トップの3つの入口のアイコン（第3版のデザイン試作の線画。ページに直接書く。外部の資源は読まない）
    ROUTE_ICONS = {
        "home": '<path d="m3 10 9-7 9 7v10H3Z"/><path d="M9 20v-7h6v7"/>',
        "work": '<rect x="3" y="7" width="18" height="14" rx="2"/><path d="M8 7V3h8v4M3 12a20 20 0 0 0 18 0M12 11v4"/>',
        "money": '<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 10h18M16 14.5h2"/>',
        "people": '<circle cx="9" cy="7" r="3"/><path d="M3 21v-3a6 6 0 0 1 12 0v3M16 4a3 3 0 0 1 0 6M18 14a5 5 0 0 1 3 4v3"/>',
        # 2026-12-05 お酒・ギャンブルの「相談の準備」：相談メモを表す紙ばさみ。お酒やさいころの絵、医療の記号は使わない
        "note": '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V3h6v1M9 10h6M9 14h6M9 18h3"/>',
        # 2026-12-05 仕事を探す・学び直す：上へ続く段（次の一歩）。失業編の鞄（work）と見分けられる形
        "steps": '<path d="M3 20h5v-5h5v-5h5V5h3"/><path d="M3 20h18"/>',
        # 2026-12-06 暮らしを立て直す・続ける：土から伸びる芽（暮らしを育て直す）。仕事の段（steps）と見分けられる形
        # 2026-12-06 子育て中・ひとり親：大人と子どもの2人の人形（支える人へ（people）の3人と見分けられる形）
        "family": '<circle cx="8" cy="6" r="2.5"/><path d="M4 21v-6a4 4 0 0 1 8 0v6"/><circle cx="17" cy="11" r="2"/><path d="M14 21v-3a3 3 0 0 1 6 0v3"/>',
        # 2026-12-06 年金だけでは暮らせないとき：杖をついて歩く人（ほかの人形の入口と見分けられる形）
        "cane": '<circle cx="10" cy="4.5" r="2.5"/><path d="M10 8v6l-3 7M10 14l3 7M10 9.5l4 2.5"/><path d="M15 12v9"/>',
        # 2026-12-06 外国籍・日本語が苦手：地球（ほかの入口と見分けられる形。国旗は使わない）
        "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.7 3.8 5.7 3.8 9s-1.3 6.3-3.8 9c-2.5-2.7-3.8-5.7-3.8-9S9.5 5.7 12 3z"/>',
        "sprout": '<path d="M12 21v-9"/><path d="M12 12c0-4 3-7 8-7 0 4-3 7-8 7zM12 14c0-3-2.5-5.5-7-5.5 0 3 2.5 5.5 7 5.5z"/><path d="M5 21h14"/>',
        # 2026-12-05 生活保護を申請したいとき：浮き輪（最後の支え）。お金の絵（money）と見分けられる形
        "lifebuoy": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/><path d="M5.6 5.6l3.6 3.6M14.8 14.8l3.6 3.6M18.4 5.6l-3.6 3.6M9.2 14.8l-3.6 3.6"/>',
        # 2026-12-06 病気やけがで働けないとき：休むためのベッド。十字などの医療の記号は使わない（診断や治療のページではないため）
        "bed": '<path d="M3 6v13M3 15h18v4M21 15v-2a3 3 0 0 0-3-3h-7v5"/><circle cx="7" cy="11.5" r="1.8"/>',
        # 2026-12-06 障害や難病があるとき：差し出した手が支える丸（車いすなど特定の障害の記号は使わない）
        "hand": '<circle cx="14" cy="6" r="3"/><path d="M2 14h4v7H2zM6 15h3.5l3.5 2h3a1.5 1.5 0 0 0 0-3h-3M16 16l4-2.5a1.5 1.5 0 0 1 2 2L15 20H6"/>',
        # 2026-12-06 暴力から離れたあと：傘（守られる場所）。人の絵や暴力を思わせる形は使わない
        "umbrella": '<path d="M3 12a9 9 0 0 1 18 0z"/><path d="M12 3v1M12 12v7a2 2 0 0 1-4 0"/>',
        # 2026-12-06 若い人が困ったとき：リュック（学校や仕事へ出かける持ち物）。人の絵の入口と見分けられる形
        "bag": '<rect x="5" y="7" width="14" height="14" rx="3"/><path d="M9 7V5a3 3 0 0 1 6 0v2M5 13h14M10 13v3h4v-3"/>',
        # 2026-12-28 仕事ごとの準備を比べる（別のサイト「ミチサキ」へ）：左右を指す道しるべ（分かれ道で比べる）。仕事の段（steps）と見分けられる形
        "signpost": '<path d="M12 3v18M9 21h6"/><path d="M12 5h6l2 2-2 2h-6zM12 11H6l-2 2 2 2h6z"/>',
    }
    ROUTE_ARROW = '<svg class="route-arrow" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M5 12h14m-6-6 6 6-6 6"/></svg>'
    def sister_sites(self) -> list[dict]:
        """運営者が作っている別のサイト（config/site.json の sister_sites）を、書き方を確かめてから返す。

        書き方が違えば、どこが違うかを言って止める（行が黙って出なくなるのを防ぐ）。docs/michisaki.md
        """
        sites = self.cfg.get("sister_sites", [])
        if not isinstance(sites, list) or not all(isinstance(st, dict) for st in sites):
            raise ValueError("config/site.json の sister_sites は、{ } の項目を [ ] で囲んだ一覧で書いてください（ないときは []）")
        groups = [key for _, key, _ in self.ROUTE_GROUPS]
        pages = {t.get("url") for t in self.cfg.get("tools", [])}
        seen = set()
        for st in sites:
            where = f'config/site.json の sister_sites（{st.get("name") or "名前なし"}）'
            for k in ("name", "url", "intro", "route_title", "route_desc", "route_icon", "group"):
                if not isinstance(st.get(k), str) or not st[k].strip():
                    raise ValueError(f"{where}：{k} を書いてください")
            if st["name"] in seen:
                raise ValueError(f"{where}：同じ name が2つあります")
            seen.add(st["name"])
            if not sister_url_ok(st["url"]):
                raise ValueError(f"{where}：url は https:// で始まる、空白のないアドレスを書いてください")
            page, _, anchor = st["intro"].partition("#")
            if page not in pages or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", anchor):
                raise ValueError(f"{where}：intro は、tools にあるページのアドレスに # と節の id を付けて書いてください")
            if st["group"] not in groups:
                raise ValueError(f'{where}：group は {"・".join(groups)} のどれかを書いてください')
            if st["route_icon"] not in self.ROUTE_ICONS:
                raise ValueError(f"{where}：route_icon は build.py の ROUTE_ICONS にある名前を書いてください")
            if len(st["route_title"]) > 13 or len(st["route_desc"]) > 14:
                raise ValueError(f"{where}：route_title は13字まで、route_desc は14字までにしてください（1行に収めるため）")
            if "別のサイト" not in st["route_desc"] or st["name"] not in st["route_desc"]:
                raise ValueError(f"{where}：route_desc には「別のサイト」とそのサイトの名前を書いてください")
        return sites

    # 行き先が別のサイトのときに、進む矢印の代わりに右端に出す印（四角から外へ出る矢印）。絵だけに頼らず、行の説明にも「別のサイト」と書く
    ROUTE_OUT = '<svg class="route-arrow" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M13 5h6v6M19 5l-8 8M10 6H6a1 1 0 0 0-1 1v11a1 1 0 0 0 1 1h11a1 1 0 0 0 1-1v-4"/></svg>'

    def sister_rows(self, key: str) -> str:
        """運営者が作っている別のサイトへ移る行（2026-12-28 運営者の依頼：新しく作ったサイトを足す）。

        行き先は、別のサイトそのもの（url）。2026-12-28 は当サイトの中の案内の節（intro）へ行く形で公開したが、
        2026-12-29 に運営者が、行から直接移る形を選んだ（移る前に注意を読めなくなることを示したうえでの選択）。
        このため、行だけで別のサイトだと分かるようにする：説明に「別のサイト」とそのサイトの名前、右端は外へ出る印（ROUTE_OUT）。
        同じ画面で開く（target は付けない）。rel="noopener"。送り元は、全ページの no-referrer の指定で渡らない。
        くらしの助け舟のページではないので、入口の一覧（tools・ROUTE_GROUPS）には入れず、group に書いたまとまりの最後に足す。
        メニュー・サイトマップ・はじめての方への一覧には出さない。開く前に知っておくことと消し方は、案内の節（intro）に置く。
        """
        rows = []
        for st in self.sister_sites():
            if st["group"] != key:
                continue
            icon = self.ROUTE_ICONS.get(st.get("route_icon", ""), "")
            ico = (f'<span class="route-ico"><svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">{icon}</svg></span>' if icon else "")
            # route-sister は、このサイトのページへの入口（class="route" だけの行）と数え分けるための名前。この名前に付く見た目の指定はない（右端の印だけが、行の作りで違う）
            rows.append(f'<li><a class="route route-sister" href="{e(st["url"])}" rel="noopener">{ico}<span class="route-body">'
                        f'<span class="route-title">{e(st["route_title"])}</span><span class="route-desc">{e(st["route_desc"])}</span></span>{self.ROUTE_OUT}</a></li>')
        return "".join(rows)

    def sister_notes(self, key: str) -> str:
        """別のサイトへ移る行のあるまとまりのすぐ下に出す、小さな1行（2026-12-29）。

        行から直接移るので、開く前に知っておくことと消し方を、移る前に読むとは限らない。
        移る前に読みたい人と、使ったあと「戻る」でトップに戻って消し方を探す人のために、案内の節（intro）への道を、行の近くに置く。
        行の行き先は変えない（運営者が選んだ形）。リンクの文字で、行き先に何が書いてあるかが分かるようにする（W2）。
        押せる高さは assets/site.css の .route-note a（44px 以上）。狭い幅で「消し方」が語の途中で折れないよう、.nw でまとめる。
        """
        return "".join(f'\n <p class="small route-note"><a href="{e(st["intro"])}">別のサイト「{e(st["name"])}」を開く前に知っておくことと、<span class="nw">使ったあとの消し方</span></a></p>'
                       for st in self.sister_sites() if st["group"] == key)

    def guides_html(self) -> str:
        """トップの主役：行動を助けるページ（家賃・失業・生活費・支える人へ・お酒とギャンブル・仕事を探す・病気やけが）への入口。

        2026-12-06 病気やけがで働けないときの入口を7つ目に足した（並びの整理は別の作業。ここでは末尾に足すだけ）。

        2026-12-05 仕事を探す・学び直すの入口を6つ目に足した（急ぎの家賃などの順は変えない）。

        2026-12-05 お酒・ギャンブルの入口を5つ目に足した（急ぎの家賃などの順は変えない）。

        2026-12-03 第3版のデザイン試作から移した形：緊急の1行（左に赤い線）→「困っていることを選ぶ」→ アイコン・名前・説明・矢印の入口の行。
        相談先の欄は新着の前に置く（試作の順。新着を読む前に相談先が分かるように）。
        """
        tools = [t for t in self.cfg.get("tools", []) if t.get("guide_title")]
        if not tools:
            return ""

        def row(t: dict) -> str:
            icon = self.ROUTE_ICONS.get(t.get("route_icon", ""), "")
            ico = (f'<span class="route-ico"><svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">{icon}</svg></span>' if icon else "")
            desc = t.get("route_desc") or t.get("guide_note", "")
            return (f'<li><a class="route" href="{e(t["url"])}">{ico}<span class="route-body"><span class="route-title">{e(t.get("route_title") or t["guide_title"])}</span>'
                    + (f'<span class="route-desc">{e(desc)}</span>' if desc else "") + f'</span>{self.ROUTE_ARROW}</a></li>')

        lists = []
        for heading, slugs, members in self.route_groups(tools):
            if not members:
                continue
            h = f'\n <h3 class="routes-h" id="routes-{slugs}">{e(heading)}</h3>' if heading else ""
            # 2026-12-28：運営者が作っている別のサイトへ移る行は、まとまりの最後に足す（sister_rows）
            lists.append(f'{h}\n <ul class="routes">{"".join(row(t) for t in members)}{self.sister_rows(slugs)}</ul>{self.sister_notes(slugs)}')
        # 2026-12-29：約束の2行に「このサイト」と主語を入れた。すぐ上に、別のサイトへ直接移る行ができたため
        # （別のサイトの数値まで、公式資料で確かめてあると読まれないように。別の目での確認の指摘）。
        return f"""<!-- 緊急の相談先は3つの入口の上に1行で（2026-12-02 コタローさんの判断。小さいスマホでも最初の画面に入れるため） -->
<p class="urgent-line"><a href="{e(self.cfg.get("base_url", "") + "seikatsuhi/#kinkyu")}">今夜の寝場所・食べ物がない、命の危険・暴力があるときの相談先</a></p>
<section class="routes-sec guides" aria-labelledby="guides-h">
 <h2 id="guides-h">困っていることを選ぶ</h2>{"".join(lists)}
 <ul class="checks" aria-label="このサイトの約束"><li>このサイトは無料です。登録はいらず、個人の情報も集めません。</li><li>このサイトの制度の説明は、国などの公式資料で確かめ、出典を付けています。</li></ul>
 <p class="small"><a href="https://sumakoma.mhlw.go.jp/first-time_users/" rel="noopener">どこに相談するか分からないとき（すまこま。厚生労働省）</a></p>
 <p class="small"><a href="about.html#share">このサイトを紹介する方へ</a></p>
</section>"""

    # 2026-12-06 入口が12になったため、3つのまとまりに分ける（コタローさんの選択。docs/flow-gaps-20261206.md）。
    # 1つ目は見出しを付けず「困っていることを選ぶ」の直下に置く（小さいスマホの最初の画面に、家賃・失業・生活費の3つを保つため）。
    # 並びは道筋の名前で決める。ここにない新しい入口は「こんなときも」の末尾に入る（足した入口が消えないように）。
    ROUTE_GROUPS = [
        ("", "now", ["yachin", "shitsugyo", "seikatsuhi", "seikatsuhogo", "byouki"]),
        ("こんな事情・立場のときも", "also", ["kosodate", "korei", "gaikoku", "shogai", "hanarete", "wakamono", "sasaeru", "sake-gamble"]),
        ("仕事・これからの暮らし", "next", ["shigoto", "tatenaoshi"]),
    ]

    def route_groups(self, tools: list[dict]) -> list[tuple[str, str, list[dict]]]:
        slug = lambda t: t["url"].rstrip("/").rsplit("/", 1)[-1]
        by = {slug(t): t for t in tools}
        placed = {s for _, _, slugs in self.ROUTE_GROUPS for s in slugs}
        out = []
        for heading, key, slugs in self.ROUTE_GROUPS:
            members = [by[s] for s in slugs if s in by]
            if key == "also":
                members += [t for t in tools if slug(t) not in placed]
            out.append((heading, key, members))
        return out

    # ------------------------------------------------------------ ページ
    HOME_NEWS = 5  # トップに出す新着の件数（2026-12-02 コタローさんの初期案では、新しいものから3〜5件。表示を見て調整する）

    def news_about(self, brief: bool = False) -> str:
        """新着の説明（1か所にまとめる。2026-12-02 見つけやすさの改修）。"""
        sep = ("行事や広報、すでに終わった行事の報告は「そのほかのお知らせ」、会議の開催や意見募集は「国で話し合っていること」に分けています。"
               if self.other else "会議の開催や意見募集は「国で話し合っていること」に分けています。")
        # 2026-12-08 無駄取り：トップでは短く（集め方・見出し・日付・分類の注意だけ）。分け方の説明は新着の一覧と「しくみと出典」に
        short = ('国の機関の公式ページから1日2回、自動で集めています。見出しは公式のまま、日付は各機関の掲載日です。'
                 '種類と分野はプログラムが付けたもので、間違うことがあります。')
        if brief:
            return f'<p class="small">{short}</p>'
        return f'<p class="small">{short}{sep}</p>'

    def page_index(self) -> str:
        desc = "くらしの助け舟は、生活に困ったときの相談先と次の一歩を案内する無料のサイトです。家賃が払えない、仕事を失った、生活費が足りない、病気やけがで働けない、生活保護を申請したい、子育てや年金、障害、家族や友人を支えたいときなどに、今日やることと相談先、窓口で言える文を示します。あわせて、生活・住まい・仕事・障害・子ども・高齢・外国籍の人に関わる国のお知らせの新着を、公式ページから毎日自動で集めて並べています。"
        # 2026-12-03：サイト名で検索したときにトップが選ばれやすいよう、サイト名を題名の先頭に置く
        # 2026-12-04：サイト名を「くらしの非常口」から「くらしの助け舟」に変更。題名の後半はコタローさんが選んだ形
        body = [self.head(self.cfg.get("brand", self.cfg["name"]) + "｜家賃・失業・生活費の支援ガイド", desc, "index.html", 0), self.header(0, "", hero=True)]
        body.append('<main id="main" class="stack">')
        body.append(self.source_warnings())
        body.append(self.guides_html())
        # 2026-12-03 第3版のデザイン試作の順：3つの入口 → 困ったときの相談先 → 新着
        body.append(self.help_html(0, with_tools=False))
        # 2026-11-21 コタローさんの判断：トップの主役は3つの入口。新着はその下に続ける
        # 2026-12-02：トップには直近の数件だけを出し、すべては新着の一覧（news.html）へ
        body.append('<section class="news-top stack" aria-labelledby="news">')
        body.append('<h2 class="sec" id="news">国の支援の新着</h2>' + self.news_about(brief=True))
        body.append(self.deadlines_html())
        body.append(self.list_by_day(self.useful, 0, limit=self.HOME_NEWS))
        body.append(f'<p><a class="btn" href="news.html">新着をすべて見る（暮らしに役立つお知らせ {len(self.useful)}件・分野で絞れます）</a></p>')
        body.append('<p class="small"><a href="other.html">そのほかのお知らせ</a> ・ <a href="talk.html">国で話し合っていること</a></p>' if self.other else '<p class="small"><a href="talk.html">国で話し合っていること</a></p>')
        body.append('</section>')
        body.append("</main>")
        body.append(self.footer(0))
        return "\n".join(body)

    NEWS_PER_PAGE = 60  # 新着の一覧の1ページの件数。超えた分は news-2.html, news-3.html … に続ける（2026-12-02 公開後レビュー6）

    def news_paths(self) -> list[str]:
        """新着の一覧のページ（1ページ目は news.html）。暮らしに役立つお知らせが0件でも1ページは作る。"""
        n = max(1, -(-len(self.useful) // self.NEWS_PER_PAGE))
        return ["news.html"] + [f"news-{k}.html" for k in range(2, n + 1)]

    def news_pager(self, page: int) -> str:
        paths = self.news_paths()
        if len(paths) == 1:
            return ""
        total = len(self.useful)
        links = []
        for k, path in enumerate(paths, start=1):
            a = (k - 1) * self.NEWS_PER_PAGE + 1
            b = min(k * self.NEWS_PER_PAGE, total)
            cur = ' aria-current="page"' if k == page else ""
            label = f"{a}件目" if a == b else f"{a}〜{b}件目"
            links.append(f'<a class="chip" href="{path}"{cur}>{label}</a>')
        nxt = ""
        if page < len(paths):
            nxt = f'<p><a class="more-link" href="{paths[page]}">次の{min(self.NEWS_PER_PAGE, total - page * self.NEWS_PER_PAGE)}件（もっと前のお知らせ）を見る</a></p>'
        return (f'<nav class="pager stack" aria-label="暮らしに役立つお知らせのページ">{nxt}'
                f'<p class="small">暮らしに役立つお知らせ {total}件を、新しい順に{self.NEWS_PER_PAGE}件ずつ分けています。</p>'
                f'<div class="chips">{"".join(links)}</div></nav>')

    def page_news(self, page: int = 1) -> str:
        """新着の一覧（2026-12-02 にトップから分けた）。暮らしに役立つお知らせは全件を、NEWS_PER_PAGE 件ずつのページでたどれる。
        話し合い・そのほかの囲みと締め切りは1ページ目だけに出す。"""
        paths = self.news_paths()
        path = paths[page - 1]
        start = (page - 1) * self.NEWS_PER_PAGE
        items = self.useful[start:start + self.NEWS_PER_PAGE]
        suffix = f"（{page}ページ目）" if page > 1 else ""
        desc = "国の機関の公式ページから毎日自動で集めた、暮らしに関わる支援制度やお知らせの新着の一覧です。見出しは公式のままです。"
        body = [self.head(f"支援制度・お知らせの新着の一覧{suffix}｜{self.cfg.get('brand', self.cfg['name'])}", desc, path, 0), self.header(0, "news.html")]
        body.append('<main id="main" class="stack">')
        body.append(self.source_warnings())
        body.append(f'<h1 class="h1">国の支援の新着{suffix}</h1>' + self.news_about())
        body.append(self.chips(0, None))
        if page == 1:
            body.append(self.deadlines_html())
        body.append('<h2 class="sec">暮らしに役立つお知らせ</h2>')
        if len(paths) > 1:
            body.append(f'<p class="small">全{len(self.useful)}件のうち、新しいほうから{start + 1}〜{start + len(items)}件目です。</p>')
        body.append(self.list_by_day(items, 0))
        body.append(self.news_pager(page))
        if page == 1:
            body.append(self.other_box(0, self.other))
            body.append(self.talk_box(0, self.talk))
        body.append(self.help_html(0))
        body.append("</main>")
        body.append(self.footer(0))
        return "\n".join(body)

    def page_topic(self, slug: str) -> str:
        t = self.topics[slug]
        items = [it for it in self.useful if slug in it["topics"]]
        talk = [it for it in self.talk if slug in it["topics"]]
        other = [it for it in self.other if slug in it["topics"]]
        desc = f"「{t['label']}」に関わる国の支援やお知らせの新着です。公式ページから毎日自動で集めています。"
        body = [self.head(f"{t['label']}の支援制度・お知らせ 新着｜{self.cfg.get('brand', self.cfg['name'])}", desc, f"t/{slug}.html", 1), self.header(1, f"t/{slug}.html")]
        body.append('<main id="main" class="stack">')
        body.append(self.source_warnings())
        body.append(f'<h1 class="h1">{e(t["label"])}の新着</h1><p class="lead">{e(desc)}</p>')
        body.append(self.chips(1, slug))
        body.append('<h2 class="sec">暮らしに役立つお知らせ</h2>')
        body.append(self.list_by_day(items, 1))
        body.append(self.other_box(1, other, f"{t['label']}の"))
        body.append(self.talk_box(1, talk, f"{t['label']}について、"))
        body.append(self.help_html(1, slug))
        body.append("</main>")
        body.append(self.footer(1))
        return "\n".join(body)

    def page_talk(self) -> str:
        desc = "審議会・検討会の開催、意見募集、調査の結果など、国で話し合っていることの一覧です。検討段階の案と、すでに公表された調査結果などを含みます。支援を利用できるかは、公式ページで確かめてください。"
        body = [self.head(f"国で話し合っていること（審議会・意見募集）｜{self.cfg.get('brand', self.cfg['name'])}", desc, "talk.html", 0), self.header(0, "talk.html")]
        body.append('<main id="main" class="stack">')
        body.append(self.source_warnings())
        body.append(f'<h1 class="h1">国で話し合っていること</h1><p class="lead">{e(desc)}</p>')
        body.append(self.list_folded(self.talk, 0))
        body.append(self.help_html(0))
        body.append("</main>")
        body.append(self.footer(0))
        return "\n".join(body)

    def page_other(self) -> str:
        desc = "行事や広報、すでに終わった会議や行事の報告など、申請や相談の案内ではない国のお知らせの一覧です。"
        body = [self.head(f"そのほかのお知らせ｜{self.cfg.get('brand', self.cfg['name'])}", desc, "other.html", 0), self.header(0, "other.html")]
        body.append('<main id="main" class="stack">')
        body.append(self.source_warnings())
        body.append(f'<h1 class="h1">そのほかのお知らせ</h1><p class="lead">{e(desc)}</p><p class="small">見出しの言葉だけで分けているので、役立つお知らせがここにまぎれていることもあります。</p>')
        body.append(self.list_folded(self.other, 0))
        body.append(self.help_html(0))
        body.append("</main>")
        body.append(self.footer(0))
        return "\n".join(body)

    def page_about(self) -> str:
        rows = []
        for sid, s in self.sources.items():
            h = self.health.get("sources", {}).get(sid, {})
            if h.get("failures", 0) >= 1:
                state = f'取れていません（{e(h.get("failures"))}回つづけて失敗）'
            elif h.get("last_ok"):
                state = "正常"
            else:
                state = "まだ取得していません"
            last = h.get("last_ok")
            last_t = jdate(last[:10], True) if last else "—"
            rows.append(f'<tr><td><a href="{e(s["url"])}" rel="noopener">{e(s["name"])}</a></td><td>{state}</td><td>{e(last_t)}</td>'
                        f'<td><a href="{e(s["license_url"])}" rel="noopener">{e(s["license"])}</a></td></tr>')
        kinds = "".join(f'<li><b>{e(k["label"])}</b>：{e(k.get("about") or k["hint"])}</li>' for k in list(self.kinds.values()))
        desc = "このページのしくみ、出典、情報源の状態、利用条件について。"
        survey_li = ('<li>感想のアンケート（任意）は、押した人だけが外部のフォームを開きます。くわしくは'
                     '<a href="unei.html#kansou">アンケートについて</a>。</li>') if self.survey() else ""
        body = [self.head(f"新着のしくみと出典｜{self.cfg.get('brand', self.cfg['name'])}", desc, "about.html", 0), self.header(0, "about.html")]
        body.append(f"""<main id="main" class="prose">
<h1 class="h1">新着のしくみと出典</h1>
<h2>何をしているページか</h2>
<p>国の機関の公式ページに出る「新着情報」の一覧を、プログラムが1日2回読みに行き、生活・住まい・仕事・障害・子ども・高齢・外国籍の人などに関わりそうなものだけを選んで並べています。</p>
<ul>
<li><b>見出しは公式のまま</b>です。機械（AIを含む）による要約や言い換えはしていません。要約の誤りで困る人が出ないようにするためです。</li>
<li><b>分野と種類は、見出しの言葉から機械的に付けています</b>。たとえば見出しに「審議会」があれば「検討中」に分けます。分け方が外れることもあります。</li>
<li>「やさしい説明」や「もうすぐ締め切り」は、<b>人が公式ページを読んで確かめたものだけ</b>を、確かめた日と一緒に載せています。</li>
<li>職員の採用、入札、議事録、記者会見など、暮らしの支援と関わりが薄いお知らせは除いています。</li>
<li>{self.count_text("about")}</li>{survey_li}
</ul>
<h2 id="share">このサイトを紹介する方へ</h2>
<p>家賃・失業・生活費・病気やけが・生活保護の申請など、生活の困りごとについて、今日やること、相談先、窓口でそのまま使える言葉をまとめた無料の案内サイトです。身近な人を支える人向けのページもあります。登録は不要です。行政機関のサイトや相談窓口ではありません。</p>
<p>紹介するときは<a href="{e(self.url("index.html"))}">くらしの助け舟のトップページ</a>をお使いください。必要なページが分かっている場合は、<a href="yachin/">家賃が払えないとき</a>、<a href="shitsugyo/">仕事を失った・辞めたとき</a>、<a href="seikatsuhi/">生活費が足りないとき</a>、<a href="sasaeru/">家族や友人を支えるとき</a>へ直接リンクできます。ほかのページは、トップの<a href="index.html#guides-h">相談のページの一覧</a>から選べます。</p>
<p>メッセージに添える文の例：</p>
<blockquote><p>「くらしの助け舟」は、家賃や仕事、生活のことで困ったときに、相談先と今日できることを探せる無料のサイトです。登録は不要です。 {e(self.url("index.html"))}</p></blockquote>
<h2>種類の見方</h2>
<ul>{kinds}</ul>
<h2>情報源と、いまの状態</h2>
<div class="tablewrap"><table><thead><tr><th>情報源</th><th>状態</th><th>最後に取れた日</th><th>利用条件</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<p>見出しとリンクは、各機関のホームページのコンテンツを「公共データ利用規約（第1.0版）」に従って利用しています（出典は各項目に表示）。このページは各機関の見出しを選んで並べ替えたもので、各機関が作成したものではありません。</p>
<h2>注意</h2>
<p>情報が古くなっていたり、取りこぼしたりすることがあります。大事なことは、必ずリンク先の公式ページや窓口で確かめてください。このページが{e(self.cfg.get('stale_hours', 72))}時間以上更新されていないときは、画面の上にお知らせを出します。</p>
{self.help_html(0)}
</main>""")
        body.append(self.footer(0))
        return "\n".join(body)

    def feed(self) -> str:
        base = self.cfg["base_url"]
        upd = self.store.get("updated") or self.built.isoformat(timespec="seconds")
        entries = []
        for it in self.useful[:50]:
            d = (it.get("published") or it["first_seen"][:10]) + "T00:00:00+09:00"
            k = self.kinds.get(it["kind"], self.rules["default_kind"])["label"]
            tl = "・".join(self.topics[t]["label"] for t in it["topics"] if t in self.topics)
            entries.append(f"""<entry><title>{e(it['title'])}</title><link href="{e(it['url'])}"/><id>urn:shien-news:{e(it['id'])}</id><updated>{e(d)}</updated>
<summary>{e(f'【{k}】{tl}／{it["source_name"]}')}</summary><author><name>{e(it['source_name'])}</name></author></entry>""")
        return f"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"><title>{e(self.cfg['name'])}</title><link href="{e(base)}"/><link rel="self" href="{e(urljoin(base, 'feed.xml'))}"/>
<id>{e(base)}</id><updated>{e(upd)}</updated>
<rights>見出しとリンクは各機関のホームページから（公共データ利用規約 第1.0版）。各機関が作成したものではありません。</rights>
{''.join(entries)}
</feed>
"""

    def copy_pages(self, out: Path, src: Path | None = None) -> list[str]:
        """pages/（行動支援の試作と運営者ページ）を site/ にそのまま写す。写したHTMLのパスを返す。

        運営者ページに「【未記入】」が残っている間は、どれも写さない（仮のまま公開しないため）。
        生成したページと同じ名前のファイルは上書きしない。
        """
        src = src or ROOT / "pages"
        if not src.is_dir():
            return []
        unei = src / "unei.html"
        if not unei.exists() or PLACEHOLDER in unei.read_text(encoding="utf-8"):
            print(f"pages/ は公開しません：運営者ページ（pages/unei.html）に「{PLACEHOLDER}」が残っています", file=sys.stderr)
            return []
        copied = []
        for f in sorted(src.rglob("*")):
            if not f.is_file():
                continue
            rel = f.relative_to(src)
            dst = out / rel
            if dst.exists():
                print(f"pages/{rel.as_posix()} は生成したページと同じ名前なので写しません", file=sys.stderr)
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            if f.suffix == ".html":
                depth = len(rel.parts) - 1
                text = f.read_text(encoding="utf-8")
                if MENU_MARK in text:
                    text = text.replace(MENU_MARK, menu_html(depth, rel.as_posix()), 1)
                text = COUNT_MARK.sub(lambda m: self.count_text(m.group(1)), text)
                text = SURVEY_MARK.sub(lambda m: self.survey_unei() if m.group(1) == "unei" else self.survey_block(m.group(1), depth), text)
                if rel.as_posix() == "yachin/index.html":
                    text = prerender_yachin(text)
                if rel.as_posix() in {"yachin/index.html", "shitsugyo/index.html", "seikatsuhi/index.html", "sasaeru/index.html", "sake-gamble/index.html", "shigoto/index.html", "tatenaoshi/index.html", "seikatsuhogo/index.html", "kosodate/index.html", "korei/index.html", "byouki/index.html", "gaikoku/index.html", "shogai/index.html", "hanarete/index.html", "wakamono/index.html"}:
                    text = text.replace("</head>", self.share_meta() + "</head>", 1)
                # 「すぐ閉じる」は公開する HTML の全部に置く（2026-12-07）。相談のページは作るときに置いてあるので、ここでは残りの2つ。
                if rel.as_posix() in {"hajimete.html", "unei.html"}:
                    text = with_exit(text)
                text = add_csp(text)
                dst.write_text(text, encoding="utf-8")
            else:
                shutil.copy2(f, dst)
            if f.suffix == ".html":
                p = rel.as_posix()
                copied.append(p[: -len("index.html")] if p.endswith("/index.html") else p)
        return copied

    def build(self, out: Path) -> None:
        if out.exists():
            shutil.rmtree(out)
        (out / "t").mkdir(parents=True)
        shutil.copytree(ROOT / "assets", out / "assets")
        (out / "index.html").write_text(self.page_index(), encoding="utf-8")
        (out / "about.html").write_text(self.page_about(), encoding="utf-8")
        (out / "talk.html").write_text(self.page_talk(), encoding="utf-8")
        news_paths = self.news_paths()
        for k, path in enumerate(news_paths, start=1):
            (out / path).write_text(self.page_news(k), encoding="utf-8")
        # サイトマップの lastmod は「中身が実際に変わった日」に近づける（毎回の生成日にすると Google が当てにしなくなる）。
        # お知らせの一覧は載っている中でいちばん新しい日付、情報源の状態を出す about は生成日、
        # pages/ から写すページは変わった日をここでは知れないので書かない（書かなくてもよい項目）。
        pages = [("index.html", self.newest(self.useful + self.other + self.talk)),
                 ("news.html", self.newest(self.useful + self.other + self.talk)),
                 *[(path, None) for path in news_paths[1:]],
                 ("talk.html", self.newest(self.talk)),
                 ("about.html", self.built.date().isoformat())]
        if self.other:
            (out / "other.html").write_text(self.page_other(), encoding="utf-8")
            pages.append(("other.html", self.newest(self.other)))
        for slug in self.topics:
            (out / "t" / f"{slug}.html").write_text(self.page_topic(slug), encoding="utf-8")
            pages.append((f"t/{slug}.html", self.newest([it for it in self.items if slug in it["topics"]])))
        (out / "feed.xml").write_text(self.feed(), encoding="utf-8")
        pages += [(p, None) for p in self.copy_pages(out)]
        base = self.cfg["base_url"]
        urls = "".join(f"<url><loc>{e(self.url(p))}</loc>" + (f"<lastmod>{m}</lastmod>" if m else "") + "</url>" for p, m in pages)
        (out / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n', encoding="utf-8")
        # 注意：github.io のプロジェクトサイト（…/shien-news/）では、検索エンジンが読むのはホスト直下の robots.txt だけなので
        # この robots.txt は効かない。独自ドメインに移したときのために残している。サイトマップは Search Console から送る。
        (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {urljoin(base, 'sitemap.xml')}\n", encoding="utf-8")
        vfile = self.cfg.get("google_site_verification_file", "")
        if vfile:
            if not VERIFY_FILE.fullmatch(vfile):
                raise ValueError("config/site.json の google_site_verification_file は google…….html というファイル名だけを書いてください")
            # Google が配る確認用ファイルと同じ中身（サイトマップには載せない）
            (out / vfile).write_text(f"google-site-verification: {vfile}", encoding="utf-8")
        endpoint = count_endpoint(self.cfg)
        if endpoint:
            (out / "assets" / "count.js").write_text(
                COUNT_JS.replace("__HOST__", urlsplit(base).netloc).replace("__ENDPOINT__", endpoint), encoding="utf-8")
        for f in out.rglob("*.html"):
            rel = f.relative_to(out)
            text = add_icons(f.read_text(encoding="utf-8"), len(rel.parts) - 1)
            if rel.as_posix() != vfile:
                # ここで作ったページの中のスクリプト（すぐ閉じる）を、ハッシュで許す（pages/ から写したページは add_csp で済んでいる）
                text = text.replace(CSP_META, f'<meta http-equiv="Content-Security-Policy" content="{csp(script_hashes(text))}">', 1)
                check_exit(rel.as_posix(), text)
                if endpoint:
                    text = add_count(text, len(rel.parts) - 1, endpoint)
            f.write_text(text, encoding="utf-8")
        (out / ".nojekyll").write_text("", encoding="utf-8")
        save_json(out / "items.json", {"updated": self.store.get("updated"), "license_note": "見出しとリンクは各機関のホームページから（公共データ利用規約 第1.0版）", "items": self.items})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "site"))
    ap.add_argument("--data", default=str(ROOT / "data"))
    ap.add_argument("--sample", action="store_true")
    a = ap.parse_args()
    Site(Path(a.data), sample=a.sample).build(Path(a.out))
    print("built", a.out)


if __name__ == "__main__":
    main()
