"""3回以上つづけて取得に失敗している情報源があれば、Issue の本文を標準出力に書く。なければ何も書かない。

--new-since FILE：FILE（開いている Issue の今の本文）に載っていない、新しく報告対象になった
情報源の知らせ（コメントの本文）を書く。なければ何も書かない。
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import ROOT, load_json  # noqa: E402


def failing(health: dict) -> list[dict]:
    return [h for h in health["sources"].values() if h.get("failures", 0) >= 3]


def line(h: dict) -> str:
    return f"- {h['name']}（{h.get('url', '')}）：{h.get('failures')}回つづけて失敗。最後のエラー：{h.get('last_error')}"


def report(bad: list[dict]) -> str:
    if not bad:
        return ""
    out = ["次の情報源から、新着が3回以上つづけて取れていません。全情報源が失敗した場合、サイトは最後に公開した版のままです。", ""]
    out += [line(h) for h in bad]
    out += ["", "よくある原因：ページの住所（URL）が変わった、ページの作りが変わって読めなくなった（0件）、一時的な障害。",
            "直し方：config/sources.json の url や item_href を新しいページに合わせ、tests/fixtures に新しい見本を足してテストを通してください。",
            "直ったら、この Issue を閉じてください。"]
    return "\n".join(out) + "\n"


def newly_failing(bad: list[dict], old_body: str) -> list[dict]:
    # Issue の本文の各行は「- 名前（URL）：」で始まる。その形で載っていない情報源が新しい障害
    return [h for h in bad if f"- {h['name']}（{h.get('url', '')}）：" not in old_body]


def new_notice(bad: list[dict], old_body: str) -> str:
    new = newly_failing(bad, old_body)
    if not new:
        return ""
    return ("この Issue を開いたあとに、次の情報源も3回つづけて取れなくなりました。本文を今の状態に書き替えました。\n\n"
            + "\n".join(line(h) for h in new) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--new-since", metavar="FILE")
    a = ap.parse_args()
    bad = failing(load_json(ROOT / "data" / "health.json", {"sources": {}}))
    if a.new_since:
        sys.stdout.write(new_notice(bad, Path(a.new_since).read_text(encoding="utf-8")))
    else:
        sys.stdout.write(report(bad))


if __name__ == "__main__":
    main()
