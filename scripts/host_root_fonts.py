"""host-root/index.html に埋め込む見出し用の書体（Zen Maru Gothic の、使う文字だけ）を作り直す。

看板の名前（太さ 900）と大きな見出しの文（太さ 700）を変えたときに走らせる：
    python scripts/host_root_fonts.py
assets/fonts/ の部分集合から、その文字だけを取り出して data: で埋め込む（外の書体を読み込まないため）。
assets/fonts/ にない文字は埋め込めないので知らせる（先に scripts/publish_app.py の make_fonts で足す）。fonttools と brotli が要る。
"""
import base64
import glob
import io
import re
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "host-root" / "index.html"


def faces(need: dict[int, str]) -> str:
    out = []
    for weight, chars in need.items():
        left = set(chars)
        for f in sorted(glob.glob(str(ROOT / "assets" / "fonts" / f"zen-maru-gothic-{weight}-*.woff2"))):
            font = TTFont(f)
            have = {chr(c) for c in font.getBestCmap()} & left
            if not have:
                continue
            opt = subset.Options()
            opt.flavor = "woff2"
            opt.layout_features = ["*"]
            sub = subset.Subsetter(opt)
            sub.populate(text="".join(sorted(have)))
            sub.subset(font)
            buf = io.BytesIO()
            font.flavor = "woff2"
            font.save(buf)
            ur = ",".join("U+%x" % ord(c) for c in sorted(have))
            out.append('@font-face{font-family:"Zen Maru Gothic";font-style:normal;font-weight:%d;font-display:swap;'
                       'src:url(data:font/woff2;base64,%s) format("woff2");unicode-range:%s}'
                       % (weight, base64.b64encode(buf.getvalue()).decode(), ur))
            left -= have
        if left:
            raise SystemExit(f"assets/fonts/ にない文字（太さ {weight}）：{''.join(sorted(left))}")
    return "\n".join(out)


def main() -> None:
    html = PAGE.read_text(encoding="utf-8")
    text = lambda pat: re.sub(r"<[^>]+>", "", re.search(pat, html, re.S).group(1))
    need = {900: text(r'<h1 class="brand">(.*?)</h1>'), 700: text(r'<p class="headline">(.*?)</p>')}
    new, n = re.subn(r'(?:@font-face\{font-family:"Zen Maru Gothic";[^\n]*\n)+', lambda m: faces(need) + "\n", html, count=1)
    if n != 1:
        raise SystemExit("埋め込みの @font-face が見つかりません")
    PAGE.write_text(new, encoding="utf-8")
    print("書き直しました：", {k: v for k, v in need.items()})


if __name__ == "__main__":
    main()
