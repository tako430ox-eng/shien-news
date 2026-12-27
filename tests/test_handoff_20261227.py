"""作業用の記録（CLAUDE.md・HANDOFF.md・docs/）を、サイトの一部として公開しない（2026-12-27）。

- CLAUDE.md は Claude が作業するときの決まり、HANDOFF.md は作業の引き継ぎの記録。
  リポジトリは誰でも読めるが、サイト（GitHub Pages）の一部としては配らない。
- 公開するのは build.py が作る site/ だけ。そこに作業用の記録が入らないことと、
  公開の仕事がリポジトリ全体ではなく site/ を包むことを確かめる。
- 記録の中身（文字数など）はここでは確かめない。記録が長くなっただけで、サイトの更新を止めないため。
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402

WORK_NOTES = ("claude.md", "handoff.md", "agents.md")


class TestWorkNotesAreNotPublished(unittest.TestCase):
    def test_built_site_has_no_work_notes(self):
        out = Path(tempfile.mkdtemp()) / "site"
        build.Site(ROOT / "data").build(out)
        files = [f.relative_to(out).as_posix() for f in out.rglob("*") if f.is_file()]
        self.assertTrue(files)
        self.assertEqual([f for f in files if f.rsplit("/", 1)[-1].lower() in WORK_NOTES], [])
        self.assertEqual([f for f in files if f.lower().endswith(".md")], [])  # docs/ や README も入らない
        self.assertEqual([f for f in files if f.startswith(("docs/", ".claude/", ".github/"))], [])

    def test_pages_folder_has_no_work_notes(self):
        # pages/ の中身は、そのまま site/ に写される（build.py の copy_pages）。作業用の記録を置かない
        names = [f.relative_to(ROOT).as_posix() for d in ("pages", "assets") for f in (ROOT / d).rglob("*") if f.is_file()]
        self.assertEqual([n for n in names if n.lower().endswith(".md")], [])

    def test_pages_artifact_is_the_built_site_only(self):
        wf = (ROOT / ".github/workflows/update.yml").read_text(encoding="utf-8")
        steps = re.findall(r"uses: actions/upload-pages-artifact@\S+\n\s+with:\n\s+path: (\S+)", wf)
        self.assertEqual(steps, ["site"])  # リポジトリ全体（.）を包むと、作業用の記録もサイトに出る


if __name__ == "__main__":
    unittest.main()
