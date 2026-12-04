"""2026-12-04 コタローさんの依頼：検索したときにサイトのアイコンとサイト名が出るように。
Google 検索のアイコンとサイト名はホスト（tako430ox-eng.github.io）のトップから読まれる（docs/site-icon.md）。
ここでは (1) このサイトの全ページがアイコンを指していて、その画像が Google の決まり（正方形・8px 以上・SVG 以外）に合うこと、
(2) ホストのトップに置くための host-root/ が、サイト名の構造化データとアイコンを持つことを確かめる。"""
import json
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
BRAND = "くらしの助け舟"
ICON_HREF = re.compile(r'<link rel="(?:icon|apple-touch-icon|manifest)" href="([^"]+)"')


def png_size(path: Path) -> tuple[int, int]:
    """PNG の幅と高さ（CI に画像のライブラリを入れないので、ファイルの先頭を直接読む）。"""
    b = path.read_bytes()
    assert b[:8] == b"\x89PNG\r\n\x1a\n", path
    return struct.unpack(">II", b[16:24])


def ico_sizes(path: Path) -> set[tuple[int, int]]:
    """ICO に入っている画像の大きさ（0 は 256 の意味）。"""
    b = path.read_bytes()
    _, kind, n = struct.unpack("<HHH", b[:6])
    assert kind == 1, path
    return {(b[6 + 16 * i] or 256, b[7 + 16 * i] or 256) for i in range(n)}


class TestSiteIcon(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "site"
        subprocess.run([sys.executable, str(ROOT / "scripts/build.py"), "--out", str(cls.out)],
                       check=True, cwd=ROOT, capture_output=True)
        cls.pages = [f for f in sorted(cls.out.rglob("*.html")) if "</head>" in f.read_text(encoding="utf-8")]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_page_points_to_existing_icons(self):
        self.assertGreater(len(self.pages), 10)
        for f in self.pages:
            text = f.read_text(encoding="utf-8")
            head = text.split("</head>", 1)[0]
            hrefs = ICON_HREF.findall(head)
            self.assertEqual(len(hrefs), 4, f)
            self.assertEqual(text.count('rel="icon"'), 2, f)  # 二重に足されていない
            for h in hrefs:
                self.assertTrue((f.parent / h).resolve().is_file(), f"{f}: {h}")

    def test_icon_images_meet_google_rules(self):
        d = ROOT / "assets/icons"
        self.assertEqual(ico_sizes(d / "favicon.ico"), {(16, 16), (32, 32), (48, 48)})
        for name, size in [("icon-48.png", 48), ("icon-96.png", 96), ("icon-192.png", 192),
                           ("apple-touch-icon.png", 180), ("icon-512.png", 512)]:
            self.assertEqual(png_size(d / name), (size, size), name)

    def test_manifest(self):
        m = json.loads((ROOT / "assets/site.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual(m["name"], BRAND)
        self.assertEqual(m["display"], "browser")  # アプリのように開かない（家賃編の「すぐ閉じる」などブラウザの動きを保つ）
        for icon in m["icons"]:
            self.assertTrue((ROOT / "assets" / icon["src"]).is_file())

    def test_host_root_names_the_site(self):
        html = (ROOT / "host-root/index.html").read_text(encoding="utf-8")
        ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1))
        self.assertEqual(ld, {"@context": "https://schema.org", "@type": "WebSite", "name": BRAND,
                              "url": "https://tako430ox-eng.github.io/"})
        self.assertIn(f"<title>{BRAND}</title>", html)
        for h in re.findall(r'<link rel="(?:icon|apple-touch-icon)" href="/([^"]+)"', html):
            self.assertTrue((ROOT / "host-root" / h).is_file(), h)
        # ホストのトップのアイコンは、このサイトのものと同じ画像
        for name in ["favicon.ico", "icon-192.png", "apple-touch-icon.png"]:
            self.assertEqual((ROOT / "host-root" / name).read_bytes(), (ROOT / "assets/icons" / name).read_bytes(), name)
        robots = (ROOT / "host-root/robots.txt").read_text(encoding="utf-8")
        self.assertNotIn("Disallow", robots)


if __name__ == "__main__":
    unittest.main()
