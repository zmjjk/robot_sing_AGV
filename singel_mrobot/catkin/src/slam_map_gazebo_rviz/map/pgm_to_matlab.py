#!/usr/bin/env python3
"""
将 ROS map_server 的 .pgm 转为 MATLAB 可用矩阵。

1) 默认（细栅格，与地图 yaml 分辨率一致，如 0.05 m）：
   --mode obstacle_only / unknown_free：1=黑墙，0=白+灰
   --mode strict：1=墙+灰未知，0=仅白

2) 粗栅格（例如 1 m），三值 float：
   --cell-size-m 1.0
   输出 0.0=空闲(白)  0.5=未知(灰)或平局/混合  1.0=障碍(黑)
   --coarse-rule precedence（默认）：格内有黑→1；否则白>灰→0；否则→0.5
   --coarse-rule majority：三类多数表决（未知很多时难出障碍格）
   --coarse-rule purity：整格同类才非 0.5
   写入 obstacle_map_1m.mat / obstacle_map_1m.csv（可用 -o 改 .mat 路径）

用法：
    python3 pgm_to_matlab.py
    python3 pgm_to_matlab.py --cell-size-m 1.0
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image
import scipy.io

DIR = Path(__file__).resolve().parent
PGM_FILE = str(DIR / "nav.pgm")
YAML_FILE = DIR / "nav.yaml"
OUTPUT_MAT = str(DIR / "obstacle_map.mat")
OUTPUT_CSV = str(DIR / "obstacle_map.csv")
OUTPUT_MAT_1M = str(DIR / "obstacle_map_1m.mat")
OUTPUT_CSV_1M = str(DIR / "obstacle_map_1m.csv")

BLACK_THRESH = 10
WHITE_THRESH = 250

VAL_FREE = 0.0
VAL_UNKNOWN = 0.5
VAL_OCCUPIED = 1.0


def load_yaml_meta(yaml_path):
    resolution = 0.05
    origin = (-50.0, -50.0)
    if not yaml_path.is_file():
        return resolution, origin
    for line in yaml_path.read_text().splitlines():
        line = line.strip()
        if line.startswith("resolution:"):
            resolution = float(line.split(":", 1)[1].strip())
        elif line.startswith("origin:"):
            inner = line[line.index("[") + 1 : line.index("]")]
            parts = [float(x.strip()) for x in inner.split(",")]
            origin = (parts[0], parts[1])
    return resolution, origin


def load_pixels(pgm_path):
    img = Image.open(pgm_path)
    pixels = np.array(img, dtype=np.uint8)
    vals, counts = np.unique(pixels, return_counts=True)
    print("像素值分布:")
    for v, c in zip(vals, counts):
        print(f"  pixel={v}  count={c}")
    return pixels


def normalize_mode(name):
    if name in ("obstacle_only", "unknown_free"):
        return "obstacle_only"
    return name


def to_obstacle_map(pixels, mode):
    if mode == "obstacle_only":
        return (pixels <= BLACK_THRESH).astype(np.uint8)
    if mode == "strict":
        omap = np.ones(pixels.shape, dtype=np.uint8)
        omap[pixels >= WHITE_THRESH] = 0
        return omap
    raise ValueError(f"unknown mode: {mode}")


def aggregate_block_majority(block):
    """按细像素个数多数表决；平局 → 0.5（在未知占主导的地图上障碍格常出不来）。"""
    occ = int((block <= BLACK_THRESH).sum())
    free = int((block >= WHITE_THRESH).sum())
    unk = int(block.size - occ - free)
    if occ > free and occ > unk:
        return VAL_OCCUPIED
    if free > occ and free > unk:
        return VAL_FREE
    if unk > occ and unk > free:
        return VAL_UNKNOWN
    return VAL_UNKNOWN


def aggregate_block_precedence(block):
    """
    推荐用于大比例未知地图的粗栅格：
      格内存在障碍(黑) → 1.0
      否则若 空闲(白) > 未知(灰) → 0.0
      否则 → 0.5（未知为主或白灰相当）
    """
    occ = int((block <= BLACK_THRESH).sum())
    free = int((block >= WHITE_THRESH).sum())
    unk = int(block.size - occ - free)
    if occ > 0:
        return VAL_OCCUPIED
    if free > unk:
        return VAL_FREE
    return VAL_UNKNOWN


def aggregate_block_purity(block):
    """仅当格内全为同一类时赋 0/0.5/1，否则 0.5（1 m 格过大时常全是混合）。"""
    occ = int((block <= BLACK_THRESH).sum())
    free = int((block >= WHITE_THRESH).sum())
    unk = int(block.size - occ - free)
    types = sum([occ > 0, free > 0, unk > 0])
    if types > 1:
        return VAL_UNKNOWN
    if occ > 0:
        return VAL_OCCUPIED
    if free > 0:
        return VAL_FREE
    return VAL_UNKNOWN


def downsample_tristate(pixels, cell_size_m, src_resolution_m, rule="precedence"):
    rules = {
        "precedence": aggregate_block_precedence,
        "majority": aggregate_block_majority,
        "purity": aggregate_block_purity,
    }
    agg = rules[rule]
    n_pix = cell_size_m / src_resolution_m
    n = int(round(n_pix))
    if abs(n_pix - n) > 1e-3:
        print(f"警告: cell_size/resolution = {n_pix:.4f}，按 {n} 像素/格聚合")
    if n < 1:
        raise ValueError("粗栅格不能小于细栅格分辨率，请增大 --cell-size-m")

    ph, pw = pixels.shape
    nh = int(np.ceil(ph / n))
    nw = int(np.ceil(pw / n))
    out = np.zeros((nh, nw), dtype=np.float64)
    for i in range(nh):
        r0 = i * n
        r1 = min((i + 1) * n, ph)
        for j in range(nw):
            c0 = j * n
            c1 = min((j + 1) * n, pw)
            out[i, j] = agg(pixels[r0:r1, c0:c1])
    return out, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--mode",
        choices=("obstacle_only", "unknown_free", "strict"),
        default="obstacle_only",
        help="细栅格模式：unknown_free 与 obstacle_only 等价",
    )
    ap.add_argument(
        "--cell-size-m",
        type=float,
        default=None,
        metavar="M",
        help="粗栅格边长（米），例如 1.0；启用三值 0/0.5/1 并单独输出 *_1m 文件",
    )
    ap.add_argument(
        "-o",
        "--output-mat",
        default=None,
        help="粗栅格 .mat 输出路径（仅在与 --cell-size-m 同用时生效）",
    )
    ap.add_argument(
        "--coarse-rule",
        choices=("precedence", "majority", "purity"),
        default="precedence",
        help="粗栅格聚合：precedence=有黑则1否则比白灰(默认); majority; purity",
    )
    args = ap.parse_args()
    mode = normalize_mode(args.mode)

    res, origin = load_yaml_meta(YAML_FILE)
    ox, oy = origin

    print(f"读取地图: {PGM_FILE}  yaml分辨率={res} m/px  origin=({ox},{oy})")
    pixels = load_pixels(PGM_FILE)

    if args.cell_size_m is not None:
        cell = float(args.cell_size_m)
        coarse, n_per = downsample_tristate(pixels, cell, res, rule=args.coarse_rule)
        nh, nw = coarse.shape
        print(
            f"粗栅格: {cell} m/格, 每格 {n_per}x{n_per} 细像素 → "
            f"{nw}x{nh} 格 ({nw*cell:.1f} x {nh*cell:.1f} m)"
        )
        for name, val in ("free", VAL_FREE), ("unknown", VAL_UNKNOWN), ("occ", VAL_OCCUPIED):
            cnt = int((coarse == val).sum())
            print(f"  值 {val} ({name}): {cnt} 格")

        out_mat = args.output_mat or OUTPUT_MAT_1M
        out_csv = Path(out_mat).with_suffix(".csv")

        scipy.io.savemat(out_mat, {
            "obstacle_map": coarse,
            "resolution":   cell,
            "cell_size_m":  cell,
            "origin_x":     ox,
            "origin_y":     oy,
            "rows":         nh,
            "cols":         nw,
            "value_free":       VAL_FREE,
            "value_unknown":    VAL_UNKNOWN,
            "value_occupied":   VAL_OCCUPIED,
            "encoding":     "0=free 0.5=unknown_or_tie 1=occupied",
            "aggregation":  args.coarse_rule,
            "source_resolution_m": res,
            "pixels_per_cell": n_per,
        })
        print(f"已保存粗栅格 .mat: {out_mat}")
        np.savetxt(str(out_csv), coarse, fmt="%.1f", delimiter=",")
        print(f"已保存粗栅格 CSV:  {out_csv}")
        print("\n── MATLAB（粗栅格）────────────────────────────────────────────")
        print(f"load('{Path(out_mat).name}')")
        print("% obstacle_map: 0=free, 0.5=unknown, 1=occupied")
        print("% x = origin_x + (col-0.5)*resolution   % col 从 1 起时见 MATLAB 习惯")
        print("% y = origin_y + (rows-row+0.5)*resolution")

    # 细栅格（原有行为）
    omap = to_obstacle_map(pixels, mode)
    rows, cols = omap.shape
    print(
        f"\n细栅格地图: {cols} x {rows} 像素  "
        f"({cols*res:.1f} x {rows*res:.1f} m)  mode={args.mode}"
    )
    print(f"障碍(1)像素: {omap.sum()}  非障碍(0)像素: {(omap==0).sum()}")

    unknown_note = (
        "unknown_treated_as_free_non_obstacle_0"
        if mode == "obstacle_only"
        else "unknown_treated_as_obstacle_1"
    )
    scipy.io.savemat(OUTPUT_MAT, {
        "obstacle_map": omap,
        "map_mode":     args.mode,
        "unknown_as":   unknown_note,
        "resolution":   res,
        "origin_x":     ox,
        "origin_y":     oy,
        "rows":         rows,
        "cols":         cols,
    })
    print(f"已保存细栅格 .mat: {OUTPUT_MAT}")

    np.savetxt(OUTPUT_CSV, omap, fmt="%d", delimiter=",")
    print(f"已保存细栅格 CSV:  {OUTPUT_CSV}")

    print("\n── MATLAB（细栅格）────────────────────────────────────────────")
    print("load('obstacle_map.mat')")
    print("% x = origin_x + (col - 0.5) * resolution")
    print("% y = origin_y + (rows - row + 0.5) * resolution")


if __name__ == "__main__":
    main()
