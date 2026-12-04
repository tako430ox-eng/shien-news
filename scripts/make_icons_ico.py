"""assets/icons/icon-16/32/48.png から favicon.ico（16・32・48 の3つの大きさ入り）を作る。scripts/make_icons.cjs の後に動かす。"""
from pathlib import Path

from PIL import Image

DIR = Path(__file__).resolve().parent.parent / "assets" / "icons"
big = Image.open(DIR / "icon-48.png").convert("RGBA")
big.save(DIR / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)],
         append_images=[Image.open(DIR / f"icon-{s}.png").convert("RGBA") for s in (16, 32)])
print("made", DIR / "favicon.ico")
