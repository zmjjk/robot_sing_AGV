#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
轨迹整体偏移工具
用法：
    python shift_traj.py --input ros_traj.csv --output shifted.csv --dx 1.0 --dy -0.5
    python shift_traj.py --input ros_traj.csv --output shifted.csv --dx 0 --dy 2.0 --dtheta 10
"""
import csv
import math
import argparse
import os


def shift_traj(input_path, output_path, dx, dy, dtheta_deg):
    dtheta = math.radians(dtheta_deg)
    cos_t = math.cos(dtheta)
    sin_t = math.sin(dtheta)

    rows = []
    with open(input_path, 'r') as f:
        for row in csv.reader(f):
            try:
                vals = [float(v) for v in row]
            except ValueError:
                continue
            if len(vals) < 4:
                continue

            t     = vals[0]
            x     = vals[1]
            y     = vals[2]
            theta = vals[3]
            rest  = vals[4:]

            # 先旋转再平移
            new_x     = cos_t * x - sin_t * y + dx
            new_y     = sin_t * x + cos_t * y + dy
            new_theta = theta + dtheta

            rows.append([t, new_x, new_y, new_theta] + rest)

    with open(output_path, 'w') as f:
        writer = csv.writer(f)
        for row in rows:
            writer.writerow(['%.10g' % v for v in row])

    print("完成：%d 个点 -> %s" % (len(rows), output_path))
    print("  平移: dx=%.3f  dy=%.3f  旋转: %.1f°" % (dx, dy, dtheta_deg))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='轨迹整体偏移')
    parser.add_argument('--input',  '-i', required=True,  help='输入 CSV 路径')
    parser.add_argument('--output', '-o', required=True,  help='输出 CSV 路径')
    parser.add_argument('--dx',     type=float, default=0.0, help='X 方向平移（米）')
    parser.add_argument('--dy',     type=float, default=0.0, help='Y 方向平移（米）')
    parser.add_argument('--dtheta', type=float, default=0.0, help='整体旋转角度（度）')
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print("错误：找不到输入文件 %s" % args.input)
        exit(1)

    shift_traj(args.input, args.output, args.dx, args.dy, args.dtheta)
