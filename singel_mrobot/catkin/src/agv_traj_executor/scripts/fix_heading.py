#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
轨迹起点/终点朝向角平滑修正工具

将轨迹起点和终点的车头朝向角修正为 90°（π/2，朝 +y 方向），
并在两端各用 Hermite 三次插值生成平滑过渡段，避免朝向突变。
x、y、v、t 保持不变，仅修改 theta 和 omega。

单文件用法：
    python fix_heading.py --input ros_traj.csv --output ros_traj_fixed.csv
    python fix_heading.py --input ros_traj.csv --output ros_traj_fixed.csv --n_transition 40

批量用法（输出文件名自动在原名后加"修正后"）：
    python fix_heading.py --batch 单车优化后轨迹.csv 单车轨迹.csv
"""

import csv
import math
import argparse
import os


def hermite_interp(s, p0, p1, m0, m1):
    """
    三次 Hermite 插值
    s: 插值参数 [0, 1]
    p0, p1: 端点值
    m0, m1: 端点切线（已乘以区间长度，即"自然斜率"）
    """
    h00 = 2*s**3 - 3*s**2 + 1
    h10 = s**3 - 2*s**2 + s
    h01 = -2*s**3 + 3*s**2
    h11 = s**3 - s**2
    return h00*p0 + h10*m0 + h01*p1 + h11*m1


def angle_diff(a, b):
    """计算角度差 a - b，结果在 (-π, π]"""
    d = a - b
    while d > math.pi:
        d -= 2*math.pi
    while d <= -math.pi:
        d += 2*math.pi
    return d


def smooth_transition(thetas, idx_start, idx_end, theta_target_start, theta_target_end):
    """
    对 thetas[idx_start:idx_end+1] 做 Hermite 插值过渡。
    theta_target_start: 过渡段起始处的目标 theta
    theta_target_end:   过渡段结束处的目标 theta
    过渡段外的切线斜率由相邻原始数据估算，保证 C1 连续。
    """
    N = idx_end - idx_start  # 过渡段点数（不含端点）
    p0 = theta_target_start
    p1 = theta_target_end

    # 端点切线：用过渡段外侧相邻点的差分估算（保证与外侧连续）
    # 起始切线：过渡段开始前的原始斜率（若在最开头则取 0）
    if idx_start > 0:
        m0 = angle_diff(thetas[idx_start], thetas[idx_start - 1])
    else:
        m0 = 0.0

    # 终止切线：过渡段结束后的原始斜率（若在最末尾则取 0）
    if idx_end < len(thetas) - 1:
        m1 = angle_diff(thetas[idx_end + 1], thetas[idx_end])
    else:
        m1 = 0.0

    result = []
    for i in range(N + 1):
        s = i / float(N)
        result.append(hermite_interp(s, p0, p1, m0, m1))
    return result


def fix_heading(input_path, output_path, n_transition, target_deg):
    target_theta = math.radians(target_deg)

    # 读取数据
    rows = []
    with open(input_path, 'r') as f:
        for row in csv.reader(f):
            try:
                vals = [float(v) for v in row]
            except ValueError:
                continue
            if len(vals) < 6:
                continue
            rows.append(vals)

    n = len(rows)
    print("读取 %d 个轨迹点" % n)

    # 提取 theta 列
    thetas = [r[3] for r in rows]

    # ---- 起点过渡段 ----
    # 点 0 强制为 target_theta，点 n_transition 保持原始 theta
    # 过渡段：[0, n_transition]
    n_start = min(n_transition, n // 4)
    theta_at_end_of_start_trans = thetas[n_start]  # 过渡段结束处的原始 theta

    start_trans = smooth_transition(
        thetas,
        idx_start=0,
        idx_end=n_start,
        theta_target_start=target_theta,
        theta_target_end=theta_at_end_of_start_trans
    )
    # 写回
    for i, th in enumerate(start_trans):
        thetas[i] = th

    # ---- 终点过渡段 ----
    # 点 n-1 强制为 target_theta，点 n-1-n_transition 保持原始 theta
    n_end = min(n_transition, n // 4)
    idx_end_trans_start = n - 1 - n_end
    theta_at_start_of_end_trans = thetas[idx_end_trans_start]  # 过渡段开始处的原始 theta

    end_trans = smooth_transition(
        thetas,
        idx_start=idx_end_trans_start,
        idx_end=n - 1,
        theta_target_start=theta_at_start_of_end_trans,
        theta_target_end=target_theta
    )
    # 写回
    for i, th in enumerate(end_trans):
        thetas[idx_end_trans_start + i] = th

    # ---- 重新计算 omega ----
    omegas = [r[4] for r in rows]  # 原始 omega（v 在第5列，omega 在第6列）
    # 对修改过的区间重新计算 omega（差分法）
    modified_indices = list(range(0, n_start + 1)) + list(range(idx_end_trans_start, n))
    modified_set = set(modified_indices)

    new_omegas = list(rows[i][5] for i in range(n))
    for i in modified_set:
        if i < n - 1:
            dt = rows[i + 1][0] - rows[i][0]
            if abs(dt) > 1e-9:
                dtheta = angle_diff(thetas[i + 1], thetas[i])
                new_omegas[i] = dtheta / dt
        else:
            # 最后一个点用前向差分
            dt = rows[n - 1][0] - rows[n - 2][0]
            if abs(dt) > 1e-9:
                dtheta = angle_diff(thetas[n - 1], thetas[n - 2])
                new_omegas[n - 1] = dtheta / dt

    # ---- 写出结果 ----
    with open(output_path, 'w') as f:
        writer = csv.writer(f)
        for i, row in enumerate(rows):
            out = [row[0], row[1], row[2], thetas[i], row[4], new_omegas[i]]
            writer.writerow(['%.10g' % v for v in out])

    print("完成：输出 -> %s" % output_path)
    print("  起点 theta: %.6f rad (%.2f°)" % (thetas[0], math.degrees(thetas[0])))
    print("  终点 theta: %.6f rad (%.2f°)" % (thetas[-1], math.degrees(thetas[-1])))
    print("  起点过渡段: 点 0 ~ %d" % n_start)
    print("  终点过渡段: 点 %d ~ %d" % (idx_end_trans_start, n - 1))


def auto_output_name(input_path):
    """在文件名（不含扩展名）后追加'修正后'，保留原扩展名"""
    base, ext = os.path.splitext(input_path)
    return base + '修正后' + ext


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='轨迹起点/终点朝向角平滑修正')
    parser.add_argument('--input',        '-i', default=None,        help='输入 CSV 路径（单文件模式）')
    parser.add_argument('--output',       '-o', default=None,        help='输出 CSV 路径（单文件模式，默认在原名后加"修正后"）')
    parser.add_argument('--batch',        '-b', nargs='+',           help='批量模式：传入多个输入文件，输出名自动加"修正后"')
    parser.add_argument('--n_transition', '-n', type=int, default=40, help='过渡段点数（默认 40）')
    parser.add_argument('--target_deg',   '-d', type=float, default=90.0, help='目标朝向角（度，默认 90）')
    args = parser.parse_args()

    if args.batch:
        # 批量模式
        for inp in args.batch:
            if not os.path.exists(inp):
                print("错误：找不到输入文件 %s，跳过" % inp)
                continue
            out = auto_output_name(inp)
            fix_heading(inp, out, args.n_transition, args.target_deg)
    else:
        # 单文件模式
        if not args.input:
            parser.error("请指定 --input 或使用 --batch 批量模式")
        if not os.path.exists(args.input):
            print("错误：找不到输入文件 %s" % args.input)
            exit(1)
        out = args.output if args.output else auto_output_name(args.input)
        fix_heading(args.input, out, args.n_transition, args.target_deg)
