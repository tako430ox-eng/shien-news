"""古くなる文と、長く確かめていない出典を、機械で拾い出す（2027-01-02）。

出典ページの見張り（watch.py）は、公式ページが変わったときだけ知らせる。次の2つは拾えない。
  1. 出典が変わらなくても古くなる文（過ぎた期限、年度や期間の限られた金額や案内）
  2. もとからの間違い（公式ページは変わっていないので、知らせが出ない）

このスクリプトは、その2つを人（毎週の確認）が読むための一覧を作る。正しいかどうかは判断しない。
  - 日付の入った文：公開しているページの本文から、日付・年月・年度を拾い、
    過ぎたものと、近く過ぎるものを並べる。読んで「過ぎても正しい」と決めた文は
    config/freshness.json の ok に書くと、次から出ない（until の日付を書くと、その日からまた出る）。
    拾うのは、近く過ぎる日付、過ぎたばかりの日付、古くなった「確認」の日と「時点」の数字、
    過ぎた年度、曜日の付いた日付、「この年末年始」「いま使えません」のような時の言葉。
  - 出典の確認日：確認日の古い順に出典を並べる。毎週、古いものから公式ページと照らし直す。

使い方：
  python scripts/freshness.py                 一覧を画面に出す
  python scripts/freshness.py --oldest 12     確認日の古い出典を12件まで出す（既定 20）
  python scripts/freshness.py --issue FILE    まだ判断していない日付の文があれば、Issue の本文を FILE に書く
  python scripts/freshness.py --today 2027-04-01   今日をその日として試す
"""
import argparse
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "pages"
CONFIG = ROOT / "config" / "freshness.json"

SOON_DAYS = 45        # この日数のうちに過ぎる日付を「近い」とする
SOON_DAYS_FY = 90     # 年度は、終わりの90日前から
CONTEXT = 34          # 前後に付ける文字数

YEAR = r"(?:(?P<y>20\d\d)|令和(?P<r>\d{1,2}|元))年"
RE_DAY = re.compile(YEAR + r"(?:（[^）]{1,10}）)?(?P<m>\d{1,2})月(?P<d>\d{1,2})日")
RE_MONTH = re.compile(YEAR + r"(?:（[^）]{1,10}）)?(?P<m>\d{1,2})月(?!\s*\d{1,2}日)")
RE_FY = re.compile(r"(?:(?P<y>20\d\d)|令和(?P<r>\d{1,2}|元))年度")

RE_SRC_HTML = re.compile(r'<a href="([^"]+)"[^>]*>([^<]*)</a>（(\d{4}-\d\d-\d\d) 確認）')
RE_SRC_YACHIN = re.compile(r'\w+: \{ t: "((?:[^"\\]|\\.)*)", u: "([^"]+)", c: (?:"(\d{4}-\d\d-\d\d)"|(\w+))')
RE_SRC_SAKE = re.compile(r"\w+:\{title:'([^']*)',url:'([^']+)'")
RE_DATE_SAKE = re.compile(r"const DATE='(\d{4}-\d\d-\d\d)'")
RE_CONST = re.compile(r'var (\w+) = "(\d{4}-\d\d-\d\d)";')


def page_files() -> list[Path]:
    return sorted(PAGES.rglob("*.html"))


def page_name(p: Path) -> str:
    return "/" + str(p.relative_to(PAGES)).replace("index.html", "")


def year_of(m: re.Match) -> int:
    if m.group("y"):
        return int(m.group("y"))
    r = m.group("r")
    return 2018 + (1 if r == "元" else int(r))


def month_end(y: int, m: int) -> dt.date:
    return (dt.date(y + (m == 12), m % 12 + 1, 1)) - dt.timedelta(days=1)


def body_text(raw: str) -> str:
    """出典の一覧を除いた本文。家賃編は文がスクリプトの中にあるので、スクリプトは消さない。"""
    raw = re.sub(r'<ul class="srcs">.*?</ul>', " ", raw, flags=re.S)
    raw = "\n".join(line for line in raw.splitlines() if not RE_SRC_YACHIN.search(line))
    raw = re.sub(r"<(style)\b.*?</\1>", " ", raw, flags=re.S)
    raw = re.sub(r"<[^>]+>", "", raw)
    return re.sub(r"\s+", " ", html.unescape(raw))


WEEK = "月火水木金土日"
RE_WEEKDAY = re.compile(r"(?<![\d年])(?P<m>\d{1,2})月(?P<d>\d{1,2})日（(?P<w>[月火水木金土日])）")
RE_WORDS = re.compile(r"今年度?|来年度?|昨年度?|去年|この年末年始|この[春夏秋冬]|いま使えません|いま届きません")
RE_STAMP_PAGE = re.compile(r"^.{0,3}(作成|更新|版)")       # ページの作成日・更新日、資料の版：拾わない
RE_STAMP_CHECK = re.compile(r"^.{0,3}に?確認|^.{0,3}に確かめ")  # 確かめた日：古くなったら拾う
RE_STAMP_ASOF = re.compile(r"^.{0,4}(時点|現在|実績|末の予定)")  # いつの数字か：1年を過ぎたら拾う
RE_START = re.compile(r"^.{0,2}(から|以降|より|に施行|分から|に始)")

RECENT_DAYS = 60      # 過ぎてからこの日数までは「過ぎたばかり」として出す
CHECK_DAYS = 90       # 本文に書いた「確認」の日が、これより古いと出す
ASOF_DAYS = 365       # 「時点」「現在」の数字が、これより古いと出す


def classify(kind: str, when: dt.date, after: str, today: dt.date) -> str | None:
    """拾うときは、その理由を返す。拾わないときは None。"""
    age = (today - when).days
    if RE_STAMP_PAGE.search(after):
        return None
    if age < 0:
        limit = SOON_DAYS_FY if kind == "年度" else SOON_DAYS
        return "近い" if -age <= limit else None
    if RE_STAMP_CHECK.search(after):
        return "確認が古い" if age > CHECK_DAYS else None
    if RE_STAMP_ASOF.search(after):
        return "数字が古い" if age > ASOF_DAYS else None
    if age <= RECENT_DAYS:
        return "過ぎたばかり"
    if kind == "年度" and not RE_START.search(after):
        return "年度が過ぎた"
    return None


def weekday_date(m: re.Match, today: dt.date) -> dt.date | None:
    """曜日の付いた年なしの日付が、今日に近いどの年の日かを求める。"""
    best = None
    for y in (today.year - 1, today.year, today.year + 1):
        try:
            d = dt.date(y, int(m.group("m")), int(m.group("d")))
        except ValueError:
            continue
        if WEEK[d.weekday()] == m.group("w") and (best is None or abs((d - today).days) < abs((best - today).days)):
            best = d
    return best


def dated(today: dt.date) -> list[dict]:
    found: dict[tuple, dict] = {}
    for p in page_files():
        text = body_text(p.read_text(encoding="utf-8"))

        def add(m, state, when):
            ctx = text[max(0, m.start() - CONTEXT): m.end() + CONTEXT].strip()
            key = (state, m.group(0), text[max(0, m.start() - 12): m.end() + 12])
            item = found.setdefault(key, {"pages": [], "state": state, "date": when.isoformat() if when else "",
                                          "match": m.group(0), "context": ctx})
            if page_name(p) not in item["pages"]:
                item["pages"].append(page_name(p))

        def check(m, kind, when):
            if re.search(r"(更新|作成)[：:]\s*$", text[max(0, m.start() - 6): m.start()]):
                return
            state = classify(kind, when, text[m.end(): m.end() + 10], today)
            if state:
                add(m, state, when)

        for m in RE_DAY.finditer(text):
            try:
                check(m, "日付", dt.date(year_of(m), int(m.group("m")), int(m.group("d"))))
            except ValueError:
                pass
        for m in RE_MONTH.finditer(text):
            if 1 <= int(m.group("m")) <= 12:
                check(m, "年月", month_end(year_of(m), int(m.group("m"))))
        for m in RE_FY.finditer(text):
            check(m, "年度", dt.date(year_of(m) + 1, 3, 31))
        for m in RE_WEEKDAY.finditer(text):
            when = weekday_date(m, today)
            if when is None:
                add(m, "曜日が合わない", None)
            elif -SOON_DAYS <= (today - when).days:
                add(m, "近い" if when >= today else "過ぎた（曜日つき）", when)
        for m in RE_WORDS.finditer(text):
            add(m, "時の言葉", None)
    return list(found.values())


def load_ok() -> list[dict]:
    if not CONFIG.exists():
        return []
    return json.loads(CONFIG.read_text(encoding="utf-8")).get("ok", [])


def is_ok(item: dict, ok: list[dict], today: dt.date) -> bool:
    """ok の text を含む文は出さない。until があれば、その日からまた出す（その日にすることを忘れないため）。"""
    for o in ok:
        if o["text"] in item["context"] and not (o.get("until") and dt.date.fromisoformat(o["until"]) <= today):
            return True
    return False


def due(ok: list[dict], today: dt.date, items: list[dict]) -> list[dict]:
    """until の日が来た文は、日付の拾い方から外れていても出す（ページにその文が残っているかぎり）。"""
    out = []
    late = [o for o in ok if o.get("until") and dt.date.fromisoformat(o["until"]) <= today
            and not any(o["text"] in i["context"] for i in items)]
    if not late:
        return out
    texts = {page_name(p): body_text(p.read_text(encoding="utf-8")) for p in page_files()}
    for o in late:
        pages = [name for name, t in texts.items() if o["text"] in t]
        if pages:
            out.append({"pages": pages, "state": "見直す日が来た", "date": o["until"], "match": o["until"],
                        "context": o["text"] + "（" + o.get("why", "") + "）"})
    return out


def sources() -> list[dict]:
    """出典を URL ごとにまとめ、いちばん古い確認日を付ける。"""
    by_url: dict[str, dict] = {}

    def put(page, url, title, date):
        url = html.unescape(url)
        s = by_url.setdefault(url, {"url": url, "title": html.unescape(title)[:60], "date": date, "pages": []})
        s["date"] = min(s["date"], date)
        if page not in s["pages"]:
            s["pages"].append(page)

    for p in page_files():
        raw = p.read_text(encoding="utf-8")
        for url, title, date in RE_SRC_HTML.findall(raw):
            put(page_name(p), url, title, date)
        consts = dict(RE_CONST.findall(raw))
        for title, url, date, const in RE_SRC_YACHIN.findall(raw):
            if date or const in consts:
                put(page_name(p), url, title, date or consts[const])
        one = RE_DATE_SAKE.search(raw)   # お酒・ギャンブルのページは、確認日がページに1つ
        if one:
            for title, url in RE_SRC_SAKE.findall(raw):
                put(page_name(p), url, title, one.group(1))
    return sorted(by_url.values(), key=lambda s: (s["date"], s["url"]))


def fmt_dated(items: list[dict]) -> list[str]:
    items = sorted(items, key=lambda i: (i["date"] or "9", i["state"], i["match"]))
    return [f"- [{i['state']}] {i['match']}　…{i['context']}…　{' '.join(i['pages'])}" for i in items]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--today")
    ap.add_argument("--oldest", type=int, default=20)
    ap.add_argument("--issue", metavar="FILE")
    ap.add_argument("--all", action="store_true", help="判断済み（ok）の文も出す")
    a = ap.parse_args()
    today = dt.date.fromisoformat(a.today) if a.today else (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=9)).date()

    ok = load_ok()
    items = dated(today)
    fresh = items if a.all else [i for i in items if not is_ok(i, ok, today)]
    fresh += due(ok, today, items)
    srcs = sources()
    oldest = srcs[: a.oldest]

    if a.issue:
        if not fresh:
            return
        lines = [f"公開しているページに、過ぎた日付か、近く過ぎる日付の入った文があります（{today.isoformat()} に機械で拾ったもの）。",
                 "出典のページが変わらなくても古くなる文を拾うための一覧で、正しいかどうかは判断していません。", "",
                 "文を読み、直すか、過ぎても正しい文なら config/freshness.json の ok に書いてください（次から出なくなります）。",
                 "毎週月曜の Claude の定期タスクも、この Issue を確かめます。", ""]
        lines += fmt_dated(fresh)
        if srcs:
            lines += ["", f"出典は {len(srcs)} 件。確認日がいちばん古いのは {srcs[0]['date']}。"]
        Path(a.issue).write_text("\n".join(lines) + "\n", encoding="utf-8")
        return

    print(f"今日：{today.isoformat()}")
    print(f"\n## 日付の入った文（判断していないもの {len(fresh)} 件、判断済み {len(items) - len(fresh) if not a.all else 0} 件）")
    print("\n".join(fmt_dated(fresh)) or "（なし）")
    print(f"\n## 確認日の古い出典（全 {len(srcs)} 件のうち {len(oldest)} 件）")
    for s in oldest:
        print(f"- {s['date']}　{s['url']}　{s['title']}　{' '.join(s['pages'])}")
    gone = [o["text"] for o in ok if not any(o["text"] in i["context"] for i in fresh + items)]
    if gone:
        print("\n## ok に書いたが、もう拾われない文（ok から消してよい）")
        print("\n".join(f"- {t}" for t in gone))
    sys.stdout.flush()


if __name__ == "__main__":
    main()
