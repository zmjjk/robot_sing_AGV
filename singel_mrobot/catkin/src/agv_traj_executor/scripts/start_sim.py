#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
动态读取 trajectory.csv 第一行，自动设置：
  - Gazebo spawn 初始位置（单车/双车均支持）
  - AMCL 初始位姿
然后按顺序启动整个仿真环境。

用法：
  python start_sim.py                              # 单车模式
  python start_sim.py --csv /path/to/other.csv    # 指定其他CSV
  python start_sim.py --dual --formation_dy 1.0   # 双车模式，间距1.0m
"""

import subprocess
import csv
import math
import argparse
import os
import sys
import time

# 包根目录：scripts/ 的上一级才是 agv_traj_executor/
_PKG_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
CSV_DEFAULT = os.path.join(_PKG_ROOT, 'data', 'trajectory.csv')

def read_start_pose(csv_path):
    """读取CSV前两行，取第2行的theta作为初始朝向（第1行theta可能为0）"""
    rows = []
    with open(csv_path, 'r') as f:
        for i, row in enumerate(csv.reader(f)):
            try:
                rows.append([float(v) for v in row])
            except ValueError:
                continue
            if len(rows) >= 2:
                break

    if not rows:
        raise RuntimeError("CSV 为空: " + csv_path)

    x     = rows[0][1]
    y     = rows[0][2]
    # 用第2行的theta更准确（第1行可能是0）
    theta = rows[1][3] if len(rows) > 1 else rows[0][3]
    return x, y, theta


def read_end_pose(csv_path):
    """读取CSV最后一行作为终点"""
    last = None
    with open(csv_path, 'r') as f:
        for row in csv.reader(f):
            try:
                last = [float(v) for v in row]
            except ValueError:
                continue
    if last is None:
        raise RuntimeError("CSV 为空: " + csv_path)
    return last[1], last[2]


def center_to_agv(xc, yc, thc, L):
    """虚拟中心 → agv1(左), agv2(右)，与 traj_executor.py 保持一致"""
    x1 = xc - L * math.sin(thc)
    y1 = yc + L * math.cos(thc)
    x2 = xc + L * math.sin(thc)
    y2 = yc - L * math.cos(thc)
    return x1, y1, x2, y2


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--csv',          default=CSV_DEFAULT, help='轨迹CSV路径')
    parser.add_argument('--dual',         action='store_true', help='双车模式')
    parser.add_argument('--formation_dy', type=float, default=1.0, help='双车间距（米，默认1.0）')
    args = parser.parse_args()

    if not os.path.exists(args.csv):
        print("[ERROR] CSV 不存在: " + args.csv)
        sys.exit(1)

    xc, yc, theta = read_start_pose(args.csv)
    ex, ey        = read_end_pose(args.csv)

    print("=" * 50)
    print("[轨迹信息] CSV: " + args.csv)
    print("  起点(虚拟中心): x=%.3f  y=%.3f  theta=%.3f rad (%.1f°)" % (
          xc, yc, theta, math.degrees(theta)))
    print("  终点: x=%.3f  y=%.3f" % (ex, ey))
    print("  模式: %s" % ("双车 (formation_dy=%.2fm)" % args.formation_dy if args.dual else "单车"))
    print("=" * 50)

    launch_dir = os.path.join(_PKG_ROOT, 'launch')

    # ── 生成 AMCL 初始位姿（始终用虚拟中心，单车/双车均适用）──
    amcl_pose_file = os.path.join(launch_dir, '_dynamic_amcl_pose.launch')
    with open(amcl_pose_file, 'w') as f:
        f.write("""<launch>
    <!-- 动态 AMCL 初始位姿，由 start_sim.py 自动生成 -->
    <param name="/amcl/initial_pose_x"  value="%.4f" />
    <param name="/amcl/initial_pose_y"  value="%.4f" />
    <param name="/amcl/initial_pose_a"  value="%.4f" />
    <param name="/amcl/initial_cov_xx"  value="0.1" />
    <param name="/amcl/initial_cov_yy"  value="0.1" />
    <param name="/amcl/initial_cov_aa"  value="0.05" />
</launch>
""" % (xc, yc, theta))

    # ── 生成 Gazebo spawn launch ──
    dynamic_launch = os.path.join(launch_dir, '_dynamic_spawn.launch')

    if args.dual:
        # 双车模式：计算 agv1/agv2 各自位姿，分两次 spawn
        L = args.formation_dy
        x1, y1, x2, y2 = center_to_agv(xc, yc, theta, L)
        print("  agv1 起点: x=%.4f  y=%.4f  theta=%.4f rad (%.1f°)" % (
              x1, y1, theta, math.degrees(theta)))
        print("  agv2 起点: x=%.4f  y=%.4f  theta=%.4f rad (%.1f°)" % (
              x2, y2, theta, math.degrees(theta)))

        with open(dynamic_launch, 'w') as f:
            f.write("""<launch>
    <!-- 双车模式：agv1/agv2 各自独立 spawn，朝向一致 -->
    <!-- 由 start_sim.py 自动生成，agv1: x=%(x1).4f y=%(y1).4f theta=%(th).4f -->
    <!--                           agv2: x=%(x2).4f y=%(y2).4f theta=%(th).4f -->
    <arg name="gui"     default="true"/>
    <arg name="verbose" default="false"/>

    <!-- 启动 Gazebo 世界 -->
    <include file="$(find gazebo_ros)/launch/empty_world.launch">
        <arg name="world_name" value="$(find mrobot_description)/worlds/3floor_with_column.world"/>
        <arg name="gui"     value="$(arg gui)"/>
        <arg name="verbose" value="$(arg verbose)"/>
    </include>

    <!-- agv1：主车 -->
    <param name="agv1_description"
           command="$(find xacro)/xacro $(find mrobot_description)/urdf/single_mrobot.xacro prefix:=agv1"/>
    <node pkg="gazebo_ros" type="spawn_model" name="spawn_agv1"
          args="-urdf -model agv1 -param agv1_description
                -x %(x1).4f -y %(y1).4f -z 0.0 -Y %(th).4f"
          output="screen"/>

    <!-- agv2：从车 -->
    <param name="agv2_description"
           command="$(find xacro)/xacro $(find mrobot_description)/urdf/single_mrobot.xacro prefix:=agv2"/>
    <node pkg="gazebo_ros" type="spawn_model" name="spawn_agv2"
          args="-urdf -model agv2 -param agv2_description
                -x %(x2).4f -y %(y2).4f -z 0.0 -Y %(th).4f"
          output="screen"/>

    <!-- TF：由 traj_executor 的 tf 线程发布，此处不启动 robot_state_publisher -->
</launch>
""" % {'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2, 'th': theta})

    else:
        # 单车模式：与原来一致
        spawn_args = "-urdf -model mycar -param robot_description -x %.4f -y %.4f -z 0.0 -Y %.4f" % (
                     xc, yc, theta)
        with open(dynamic_launch, 'w') as f:
            f.write("""<launch>
    <!-- 单车模式，由 start_sim.py 自动生成 -->
    <!-- 动态起点：x=%(x).4f y=%(y).4f theta=%(th).4f -->
    <arg name="gui"     default="true"/>
    <arg name="verbose" default="false"/>

    <param name="robot_description"
           command="$(find xacro)/xacro $(find mrobot_description)/urdf/mrobot.xacro" />
    <include file="$(find gazebo_ros)/launch/empty_world.launch">
        <arg name="world_name" value="$(find mrobot_description)/worlds/3floor_with_column.world" />
        <arg name="gui"     value="$(arg gui)"/>
        <arg name="verbose" value="$(arg verbose)"/>
    </include>
    <node pkg="gazebo_ros" type="spawn_model" name="model"
          args="%(spawn_args)s" />
</launch>
""" % {'x': xc, 'y': yc, 'th': theta, 'spawn_args': spawn_args})

    print("\n[生成] 动态 launch 文件完成")
    print("  Gazebo spawn: " + dynamic_launch)
    print("  AMCL 位姿:    " + amcl_pose_file)
    print("\n请按顺序在各终端执行以下命令：")
    print("-" * 50)
    if args.dual:
        print("终端1 (Gazebo 双车):")
        print("  roslaunch agv_traj_executor _dynamic_spawn.launch")
        print("\n终端2 (导航，含AMCL+RViz):")
        print("  roslaunch path_plan path_plan.launch")
        print("\n终端3 (轨迹执行，双车模式):")
        print("  roslaunch agv_traj_executor run_traj.launch")
    else:
        print("终端1 (Gazebo，含动态起点):")
        print("  roslaunch agv_traj_executor _dynamic_spawn.launch")
        print("  # 若 gzserver 崩溃(exit 255)：先 killall -9 gzserver gzclient；")
        print("  # 无显示器/显卡问题：export LIBGL_ALWAYS_SOFTWARE=1")
        print("\n终端2 (导航，含AMCL+RViz):")
        print("  roslaunch path_plan path_plan.launch")
        print("\n终端3 (雷达融合):")
        print("  roslaunch mrobot_laser_merge laserscan_multi_merger.launch")
        print("\n终端4 (轨迹执行):")
        print("  roslaunch agv_traj_executor run_traj.launch")
    print("-" * 50)
    print("\nRViz 添加显示: /ref_path (Path) 和 /actual_path (Marker)")


if __name__ == '__main__':
    main()
