#!/usr/bin/env python3
"""
可视化 nav.pgm 与 0/1 障碍图（与 pgm_to_matlab.py 默认语义一致）。

依赖: pip install matplotlib pillow numpy

用法:
    python3 visualize_map.py              # 弹出交互窗口
    python3 visualize_map.py --save map_preview.png   # 保存 PNG（无显示器时用 MPLBACKEND=Agg）
"""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

DIR = Path(__file__).resolve().parent
YAML_FILE = DIR / "nav.yaml"
PGM_FILE = DIR / "nav.pgm"
BLACK_THRESH = 10
WHITE_THRESH = 250


def load_yaml_meta(yaml_path):
    resolution = 0.05
    origin = (-50.0, -50.0)
    if not yaml_path.is_file():
        return resolution, origin
    for line in yaml_path.read_text().splitlines():
        line = line.strip()
        if line.startswith("resolution:"):
            resolution = float(line.split(":")[1].strip())
        elif line.startswith("origin:"):
            inner = line[line.index("[") + 1 : line.index("]")]
            parts = [float(x.strip()) for x in inner.split(",")]
            origin = (parts[0], parts[1])
    return resolution, origin


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", metavar="FILE", help="保存为 PNG，不弹窗")
    ap.add_argument("--dpi", type=int, default=120)
    args = ap.parse_args()

    res, (ox, oy) = load_yaml_meta(YAML_FILE)
    img = Image.open(PGM_FILE)
    pixels = np.array(img, dtype=np.uint8)

    # 与 pgm_to_matlab 默认一致：仅黑墙为 1
    obstacle01 = (pixels <= BLACK_THRESH).astype(np.float32)

    h, w = pixels.shape
    extent = (ox, ox + w * res, oy, oy + h * res)

    fig, axes = plt.subplots(1, 2, figsize=(14, 6.5), constrained_layout=True)

    ax0 = axes[0]
    im0 = ax0.imshow(pixels, cmap="gray", origin="upper", extent=extent, aspect="equal")
    ax0.set_title("nav.pgm: black=occupied, white=free, gray=unknown")
    ax0.set_xlabel("x (m)")
    ax0.set_ylabel("y (m)")
    plt.colorbar(im0, ax=ax0, fraction=0.046, label="pixel")

    ax1 = axes[1]
    im1 = ax1.imshow(
        obstacle01,
        cmap="gray_r",
        origin="upper",
        extent=extent,
        aspect="equal",
        vmin=0,
        vmax=1,
    )
    ax1.set_title("Binary map: 1=black wall only; unknown=0 (same as pgm_to_matlab default)")
    ax1.set_xlabel("x (m)")
    ax1.set_ylabel("y (m)")
    plt.colorbar(im1, ax=ax1, fraction=0.046, label="0 free  1 occ")

    fig.suptitle(
        f"Map {w}x{h} px, res={res} m/px, origin bottom-left ({ox}, {oy}) m"
    )

    if args.save:
        out = Path(args.save)
        fig.savefig(out, dpi=args.dpi, bbox_inches="tight")
        print(f"已保存: {out.resolve()}")
    else:
        plt.show()


if __name__ == "__main__":
    main()
