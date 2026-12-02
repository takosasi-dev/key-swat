# tools/art/render.py が描き出した PNG を、ゲームで使う大きさにして assets/art/ に置く(README の見出しは docs/hero.png)。
# 使い方: python tools/art/pack.py <render.py の出力フォルダ> [hero.py のパス]
#   cap-clean・cap-bug・cap-nest・cap-jumper → 176 px のまま(盤のキー 88 px の 2 倍)
#   deep.png → 1400×800 のまま(盤の奥の基板。.import で圧縮する)
#   hero.py(共通の見出しの合成。blendkit に入っている)を渡すと、docs/hero.png と assets/art/icon.png も作る
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SRC = Path(sys.argv[1])
OUT = ROOT / "assets" / "art"
OUT.mkdir(parents=True, exist_ok=True)
FACE = {"cap-clean": "172a31", "cap-bug": "ff4d4d", "cap-nest": "b3122e", "cap-jumper": "e04bd6"}  # ui/kit.gd の盤の色


def load(name):
    return Image.open(SRC / f"{name}.png").convert("RGBA")


def save(im, name):
    im.save(OUT / f"{name}.png", optimize=True)
    print(name, im.size, (OUT / f"{name}.png").stat().st_size)


def mean(im, box):
    px = [p for p in im.crop(box).getdata() if p[3] > 250]
    return [round(sum(p[i] for p in px) / len(px)) for i in range(3)]


def main():
    for n, hexcol in FACE.items():
        im = load(n)
        # 刻印が乗る上の面の真ん中の平均の色(元の色の定数に近いか、描き直した時に見る)
        print(n, "上の面", mean(im, (60, 60, 116, 116)), "元の色", [int(hexcol[i:i + 2], 16) for i in (0, 2, 4)])
        save(im, n)
    save(load("deep").convert("RGB"), "deep")
    if len(sys.argv) > 2:
        hero = sys.argv[2]
        common = ["--accent", "#45E0EE", "--bg", "#0F2026,#091317"]
        subprocess.run([sys.executable, hero, "hero", str(SRC / "promo-hero.png"), str(ROOT / "docs" / "hero.png"), "--title", "KeySwat",
                        "--tag", "広がる前に、そのキーを押して潰す", "--sub", "ブラウザで遊べるキーボードのゲーム", *common], check=True)
        subprocess.run([sys.executable, hero, "icon", str(SRC / "promo-icon.png"), str(OUT / "icon.png"), "--size", "256", *common], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
