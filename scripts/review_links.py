"""内部レビュー用：作った site/ の全ページのリンクを点検する（docs/review-process.md の D）。

- 内部リンク：行き先のファイルがあるか、#id が行き先のページにあるか
- tel: リンク：番号の形と、リンクの文字に同じ番号が出ているか
- 外部リンク：一覧を出す（開けるかは別に確かめる）
使い方：python scripts/build.py && python scripts/review_links.py [site]
"""
import re, sys, json
from pathlib import Path
from urllib.parse import urlsplit, unquote
from bs4 import BeautifulSoup

def main(root):
    root = Path(root)
    pages = {p: BeautifulSoup(p.read_text(encoding="utf-8"), "html.parser") for p in sorted(root.rglob("*.html"))}
    ids = {p: {t["id"] for t in s.find_all(id=True)} | {t["name"] for t in s.find_all("a", attrs={"name": True})} for p, s in pages.items()}
    problems, external, tels = [], {}, []
    for p, s in pages.items():
        rel = p.relative_to(root)
        for a in s.find_all("a", href=True):
            h = a["href"].strip(); text = a.get_text(" ", strip=True)
            if h.startswith("tel:"):
                num = h[4:].replace("%23", "#")
                digits = re.sub(r"\D", "", num)
                shown = re.sub(r"\D", "", text)
                tels.append((str(rel), num, text))
                if not re.fullmatch(r"[+#]?[0-9-]+", num): problems.append((str(rel), "tel の形", h, text))
                elif digits not in shown and digits not in re.sub(r"\D", "", a.parent.get_text()):
                    problems.append((str(rel), "tel の番号が文字に出ていない", h, text))
                continue
            if h.startswith(("mailto:", "javascript:")): continue
            u = urlsplit(h)
            if u.scheme in ("http", "https"):
                external.setdefault(h, set()).add(str(rel)); continue
            if u.scheme: problems.append((str(rel), "不明な scheme", h, text)); continue
            target = p if not u.path else (p.parent / unquote(u.path))
            if target.is_dir() or (u.path.endswith("/")): target = target / "index.html"
            target = Path(*[x for x in target.parts])
            try: target = target.resolve()
            except Exception: pass
            if not target.exists():
                problems.append((str(rel), "行き先なし", h, text)); continue
            if u.fragment:
                tp = next((q for q in pages if q.resolve() == target), None)
                if tp is None or u.fragment not in ids[tp]:
                    # スクリプトで作る id は文字版では見えない
                    problems.append((str(rel), "#行き先なし", h, text))
    for x in problems: print("\t".join(x))
    print(f"\n内部の問題 {len(problems)} 件 / tel リンク {len(tels)} / 外部 URL {len(external)}")
    Path("/tmp/review_external.json").write_text(json.dumps({k: sorted(v) for k, v in sorted(external.items())}, ensure_ascii=False, indent=1))
    Path("/tmp/review_tels.tsv").write_text("\n".join("\t".join(t) for t in tels))

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "site")
