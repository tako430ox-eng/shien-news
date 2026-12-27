"""作業用の記録（CLAUDE.md・HANDOFF.md・docs/）を、サイトの一部として公開しない（2026-12-27）。

- CLAUDE.md は Claude が作業するときの決まり、HANDOFF.md は作業の引き継ぎの記録。
  リポジトリは誰でも読めるが、サイト（GitHub Pages）の一部としては配らない。
- 公開するのは build.py が作る site/ だけ。そこに作業用の記録が入らないことと、
  公開の仕事がリポジトリ全体ではなく site/ を包むことを確かめる。
- 確かめないこと：記録の中身（文字数など）。記録が長くなっただけで、サイトの更新を止めないため。
  公開の仕事の中で、サイトを作ったあとに別の段がファイルを site/ へ写すこと（ここでは自分で作ったサイトを見る）。
- 2026-12-28 追加：サイトとして配るファイルのソース（コメントも含む）に、運営者の指示を、かぎかっこで引いた形で
  置かない。運営者の了承で、それまでの引用を要約に置き換えた（CLAUDE.md の「引き継ぎ」）。見るのは、取得した新着を
  入れずに作ったサイトだけ。docs/ やテストのコメント、省庁の題名は見ない（文書の書き方や題名だけで、サイトの更新を
  止めないため）。形で探すので、もれはありうる。
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402

# 作業用の記録の名前。拡張子が違っても（HANDOFF.txt など）、同じものとして扱う
WORK_NOTE_STEMS = ("claude", "handoff", "agents")
WORK_NOTE_SUFFIXES = ("", ".md", ".markdown", ".txt")
WORK_FOLDERS = ("docs/", ".claude/", ".github/")


def work_notes(paths):
    """作業用の記録にあたるファイルだけを返す（名前は大文字小文字を区別しない）。"""
    found = []
    for p in paths:
        name = p.rsplit("/", 1)[-1].lower()
        stem, dot, ext = name.partition(".")
        if stem in WORK_NOTE_STEMS and (dot + ext) in WORK_NOTE_SUFFIXES:
            found.append(p)
    return found


class TestWorkNotesAreNotPublished(unittest.TestCase):
    def test_built_site_has_no_work_notes(self):
        out = Path(self.enterContext(tempfile.TemporaryDirectory())) / "site"
        build.Site(ROOT / "data").build(out)
        files = [f.relative_to(out).as_posix() for f in out.rglob("*") if f.is_file()]
        self.assertTrue(files)
        self.assertEqual(work_notes(files), [])
        self.assertEqual([f for f in files if f.startswith(WORK_FOLDERS)], [])

    def test_published_folders_have_no_work_notes(self):
        # pages/ と assets/ の中身は、そのまま site/ に写される（build.py の copy_pages と copytree）。作業用の記録を置かない
        names = [f.relative_to(ROOT).as_posix() for d in ("pages", "assets") for f in (ROOT / d).rglob("*") if f.is_file()]
        self.assertTrue(names)
        self.assertEqual(work_notes(names), [])

    def test_pages_artifact_is_the_built_site_only(self):
        # 公開の仕事が包むのは site/ だけ。リポジトリ全体（.）を包むと、作業用の記録もサイトに出る。
        # 版の書き方（@v3、@<sha> # v3.0.1）、引用符、./site、site/、間に入る行は、同じ意味なら通す
        lines = (ROOT / ".github/workflows/update.yml").read_text(encoding="utf-8").splitlines()
        used = [i for i, line in enumerate(lines)
                if "actions/upload-pages-artifact@" in line and not line.lstrip().startswith("#")]
        self.assertEqual(len(used), 1)
        paths = []
        for line in lines[used[0] + 1:]:
            text = line.strip()
            if text.startswith("- "):  # 次の段に入った
                break
            m = re.match(r"path:\s*(.*)$", text)
            if m:
                value = m.group(1).split(" #", 1)[0].strip().strip("\"'")
                paths.append(re.sub(r"^(\./)+", "", value).rstrip("/"))
        self.assertEqual(paths, ["site"])
        self.assertIn("python scripts/build.py --out site", "\n".join(lines))


# 運営者の指示を、かぎかっこで引いた形（例：名前や「本人の指示」のすぐあとに、かぎかっこが続く）。
# 画面の文や選択肢の名前を引くときは、「…の依頼で、」のように間に言葉を入れれば、この形にならない
QUOTED_INSTRUCTION = re.compile(
    r"コタローさん(?:の(?:指示|訂正|依頼|決定|判断|方針|指摘|了承|希望|答え|返事))?[：:]?「"
    r"|(?:(?<!日)本人|運営者)の(?:指示|依頼|決定|判断|方針|指摘|了承|希望|答え|返事)[：:]?「"
)
TEXT_SUFFIXES = (".html", ".css", ".js", ".txt", ".xml", ".json", ".webmanifest", ".svg")


class TestPublishedSourceHasNoQuotedInstructions(unittest.TestCase):
    def test_pattern_finds_the_old_forms(self):
        # 2026-12-28 より前に、ページのソースや docs にあった形（中身は例）
        for text in ("（2026-12-07 本人の指示「例」）", "コタローさん「例」", "コタローさんの依頼「例」",
                     "コタローさんの依頼：「例」", "運営者の判断：「例」"):
            self.assertRegex(text, QUOTED_INSTRUCTION)
        for text in ("コタローさんの依頼で、「今日やること」を下に置いた", "本人の了解を得て、「例」と言います",
                     "本人の指示：例を、押すと開く形にする", "日本人の判断「例」"):
            self.assertNotRegex(text, QUOTED_INSTRUCTION)

    def test_built_site_has_no_quoted_instructions(self):
        # 取得した新着（data/）は入れずに作る。省庁の題名に同じ形があっても、取得と公開を止めないため。
        # 見るのは、このリポジトリの中の文（pages/、assets/、scripts/ が出す文）だけ
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        out = tmp / "site"
        build.Site(tmp / "no-data").build(out)
        files = [f for f in sorted(out.rglob("*")) if f.is_file() and f.suffix in TEXT_SUFFIXES]
        self.assertTrue(files)
        hits = []
        for f in files:
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                m = QUOTED_INSTRUCTION.search(line)
                if m:
                    hits.append(f"{f.relative_to(out).as_posix()}:{n}: …{line[max(0, m.start() - 20):m.end() + 30]}…")
        if hits:
            self.fail(
                "作ったサイトのソースに、運営者の指示をかぎかっこで引いた形がある"
                "（行は作ったサイトのもの。元は pages/・assets/・scripts/ を同じ文字で探す）。\n"
                + "\n".join(hits)
                + "\n運営者の言葉なら、要約に書き換える（CLAUDE.md の「引き継ぎ」）。"
                "画面の文や選択肢の名前、相談する人を指す「本人」なら、「…の依頼で、」のように間に言葉を入れる。")


if __name__ == "__main__":
    unittest.main()
