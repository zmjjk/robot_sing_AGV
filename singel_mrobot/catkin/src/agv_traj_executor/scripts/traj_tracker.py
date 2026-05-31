#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
纯追踪轨迹跟踪节点 (Pure Pursuit)
- 读取 MATLAB 导出的 CSV 轨迹
- 订阅 /odom 获取当前位姿
- 实时计算跟踪误差，发布修正后的 cmd_vel
- 发布参考轨迹和实际轨迹到 RViz

CSV 格式：t, x, y, theta  （4列，坐标已转换为ROS米制）
"""

import rospy
import csv
import math
import os

from geometry_msgs.msg import Twist, PoseStamped, Point
from nav_msgs.msg import Path, Odometry
from visualization_msgs.msg import Marker

# ──────────────────────────────────────────────
# 工具函数
# ──────────────────────────────────────────────

def load_csv(filepath):
    if not os.path.exists(filepath):
        rospy.logerr("CSV 不存在: %s", filepath)
        return []
    data = []
    with open(filepath, 'r') as f:
        for row in csv.reader(f):
            try:
                data.append([float(v) for v in row])
            except ValueError:
                pass
    rospy.loginfo("轨迹加载: %d 个点", len(data))
    return data


def normalize_angle(a):
    """归一化到 [-pi, pi]"""
    return (a + math.pi) % (2 * math.pi) - math.pi


def yaw_from_quat(q):
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y),
                      1.0 - 2.0 * (q.y * q.y + q.z * q.z))


def build_path_msg(traj, frame_id):
    path = Path()
    path.header.frame_id = frame_id
    path.header.stamp = rospy.Time.now()
    for row in traj:
        ps = PoseStamped()
        ps.header.frame_id = frame_id
        yaw = row[3]
        ps.pose.position.x = row[1]
        ps.pose.position.y = row[2]
        ps.pose.orientation.z = math.sin(yaw / 2.0)
        ps.pose.orientation.w = math.cos(yaw / 2.0)
        path.poses.append(ps)
    return path


# ──────────────────────────────────────────────
# 纯追踪控制器
# ──────────────────────────────────────────────

class PurePursuitTracker:

    def __init__(self):
        rospy.init_node('traj_tracker', anonymous=False)

        # ── 参数 ──
        self.csv_path      = rospy.get_param('~csv_path', '')
        self.frame_id      = rospy.get_param('~frame_id', 'map')
        self.robot_ns      = rospy.get_param('~robot_ns', '')
        self.lookahead     = rospy.get_param('~lookahead', 1.5)    # 前视距离(m)
        self.max_vel       = rospy.get_param('~max_vel', 0.3)      # 最大线速度
        self.max_omega     = rospy.get_param('~max_omega', 1.0)    # 最大角速度
        self.goal_tol      = rospy.get_param('~goal_tol', 0.3)     # 到达终点容差(m)
        self.loop_hz       = rospy.get_param('~loop_hz', 20.0)

        ns = ('/' + self.robot_ns.strip('/')) if self.robot_ns else ''

        # ── 发布者 ──
        self.pub_cmd         = rospy.Publisher(ns + '/cmd_vel',      Twist,  queue_size=1)
        self.pub_ref_path    = rospy.Publisher(ns + '/ref_path',     Path,   queue_size=1, latch=True)
        self.pub_actual_path = rospy.Publisher(ns + '/actual_path',  Marker, queue_size=1)
        self.pub_target      = rospy.Publisher(ns + '/target_point', Marker, queue_size=1)

        # ── 状态 ──
        self.cur_x   = 0.0
        self.cur_y   = 0.0
        self.cur_yaw = 0.0
        self.odom_ok = False

        # 实际轨迹 Marker（橙色线）
        self.actual_marker = Marker()
        self.actual_marker.header.frame_id = self.frame_id
        self.actual_marker.ns   = 'actual'
        self.actual_marker.id   = 0
        self.actual_marker.type = Marker.LINE_STRIP
        self.actual_marker.action = Marker.ADD
        self.actual_marker.scale.x = 0.05
        self.actual_marker.color.r = 1.0
        self.actual_marker.color.g = 0.4
        self.actual_marker.color.a = 1.0
        self.actual_marker.pose.orientation.w = 1.0

        # 前视目标点 Marker（绿色球）
        self.target_marker = Marker()
        self.target_marker.header.frame_id = self.frame_id
        self.target_marker.ns   = 'target'
        self.target_marker.id   = 1
        self.target_marker.type = Marker.SPHERE
        self.target_marker.action = Marker.ADD
        self.target_marker.scale.x = 0.2
        self.target_marker.scale.y = 0.2
        self.target_marker.scale.z = 0.2
        self.target_marker.color.g = 1.0
        self.target_marker.color.a = 1.0
        self.target_marker.pose.orientation.w = 1.0

        # ── 订阅里程计 ──
        rospy.Subscriber(ns + '/odom', Odometry, self._odom_cb)

        # ── 加载轨迹 ──
        self.traj = load_csv(self.csv_path)

    # ──────────────────────────────────────────
    def _odom_cb(self, msg):
        self.cur_x   = msg.pose.pose.position.x
        self.cur_y   = msg.pose.pose.position.y
        self.cur_yaw = yaw_from_quat(msg.pose.pose.orientation)
        self.odom_ok = True

        # 追加实际轨迹点
        p = Point()
        p.x = self.cur_x
        p.y = self.cur_y
        self.actual_marker.points.append(p)
        self.actual_marker.header.stamp = rospy.Time.now()
        self.pub_actual_path.publish(self.actual_marker)

    # ──────────────────────────────────────────
    def _find_lookahead_point(self, start_idx):
        """从 start_idx 开始，找第一个距离 >= lookahead 的轨迹点"""
        for i in range(start_idx, len(self.traj)):
            dx = self.traj[i][1] - self.cur_x
            dy = self.traj[i][2] - self.cur_y
            if math.sqrt(dx*dx + dy*dy) >= self.lookahead:
                return i
        return len(self.traj) - 1   # 返回终点

    # ──────────────────────────────────────────
    def _pure_pursuit(self, tx, ty):
        """
        纯追踪：计算朝向目标点 (tx,ty) 的角速度
        返回 (v, omega)
        """
        dx = tx - self.cur_x
        dy = ty - self.cur_y
        dist = math.sqrt(dx*dx + dy*dy)

        # 目标点在机器人坐标系下的角度
        angle_to_target = math.atan2(dy, dx)
        alpha = normalize_angle(angle_to_target - self.cur_yaw)

        # 纯追踪曲率公式
        if dist < 1e-4:
            return 0.0, 0.0

        curvature = 2.0 * math.sin(alpha) / dist
        v = self.max_vel
        omega = v * curvature

        # 限幅
        omega = max(-self.max_omega, min(self.max_omega, omega))

        # 角度偏差太大时原地转
        if abs(alpha) > math.pi / 3.0:
            v = 0.0
            omega = 0.8 * math.copysign(self.max_omega, alpha)

        return v, omega

    # ──────────────────────────────────────────
    def run(self):
        if not self.traj:
            rospy.logerr("轨迹为空，退出")
            return

        # 等待里程计
        rospy.loginfo("等待里程计数据...")
        rate = rospy.Rate(self.loop_hz)
        while not self.odom_ok and not rospy.is_shutdown():
            rate.sleep()

        # 发布参考轨迹
        self.pub_ref_path.publish(build_path_msg(self.traj, self.frame_id))
        rospy.loginfo("参考轨迹已发布，开始跟踪...")

        target_idx = 0
        goal_x = self.traj[-1][1]
        goal_y = self.traj[-1][2]

        while not rospy.is_shutdown():
            # 检查是否到达终点
            dist_to_goal = math.sqrt((self.cur_x - goal_x)**2 +
                                     (self.cur_y - goal_y)**2)
            if dist_to_goal < self.goal_tol:
                rospy.loginfo("到达终点！误差 %.3f m", dist_to_goal)
                self.pub_cmd.publish(Twist())
                break

            # 找前视目标点
            target_idx = self._find_lookahead_point(target_idx)
            tx = self.traj[target_idx][1]
            ty = self.traj[target_idx][2]

            # 发布目标点可视化
            self.target_marker.pose.position.x = tx
            self.target_marker.pose.position.y = ty
            self.target_marker.header.stamp = rospy.Time.now()
            self.pub_target.publish(self.target_marker)

            # 计算控制量
            v, omega = self._pure_pursuit(tx, ty)

            cmd = Twist()
            cmd.linear.x  = v
            cmd.angular.z = omega
            self.pub_cmd.publish(cmd)

            rate.sleep()

        rospy.loginfo("跟踪完成")
        rospy.spin()


if __name__ == '__main__':
    try:
        PurePursuitTracker().run()
    except rospy.ROSInterruptException:
        pass
