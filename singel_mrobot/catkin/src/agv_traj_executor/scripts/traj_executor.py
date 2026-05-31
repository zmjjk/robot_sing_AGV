#!/usr/bin/env python
# -*- coding: utf-8 -*-
import rospy
import csv
import math
import os
import tf
import threading

from geometry_msgs.msg import PoseStamped, Point
from nav_msgs.msg import Path
from visualization_msgs.msg import Marker, MarkerArray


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
    rospy.loginfo("轨迹加载: %d 点", len(data))
    return data


def yaw_to_quat(yaw):
    return tf.transformations.quaternion_from_euler(0, 0, yaw)


def build_path_msg(points_xyt, frame_id):
    """points_xyt: list of (x, y, theta)"""
    path = Path()
    path.header.frame_id = frame_id
    path.header.stamp = rospy.Time.now()
    for x, y, th in points_xyt:
        ps = PoseStamped()
        ps.header.frame_id = frame_id
        ps.pose.position.x = x
        ps.pose.position.y = y
        q = yaw_to_quat(th)
        ps.pose.orientation.x = q[0]
        ps.pose.orientation.y = q[1]
        ps.pose.orientation.z = q[2]
        ps.pose.orientation.w = q[3]
        path.poses.append(ps)
    return path


def make_trace_marker(frame_id, mid, ns, r, g, b):
    m = Marker()
    m.header.frame_id = frame_id
    m.ns = ns
    m.id = mid
    m.type = Marker.LINE_STRIP
    m.action = Marker.ADD
    m.scale.x = 0.08
    m.color.r = r
    m.color.g = g
    m.color.b = b
    m.color.a = 1.0
    m.pose.orientation.w = 1.0
    return m


def center_to_agv(xc, yc, thc, L):
    """虚拟中心 → agv1(左), agv2(右)"""
    x1 = xc - L * math.sin(thc)
    y1 = yc + L * math.cos(thc)
    x2 = xc + L * math.sin(thc)
    y2 = yc - L * math.cos(thc)
    return x1, y1, x2, y2


class TrajExecutor:

    def __init__(self):
        rospy.init_node('traj_executor', anonymous=False)

        self.csv_path       = rospy.get_param('~csv_path', '')
        self.frame_id       = rospy.get_param('~frame_id', 'map')
        self.dual_mode      = rospy.get_param('~dual_mode', False)
        self.execute        = rospy.get_param('~execute', True)
        self.loop_hz        = rospy.get_param('~loop_hz', 10.0)
        self.formation_dy   = rospy.get_param('~formation_dy', 1.0)
        self.playback_speed = rospy.get_param('~playback_speed', 1.0)

        rospy.loginfo("模式: %s", "双车" if self.dual_mode else "单车")

        self.br = tf.TransformBroadcaster()

        # 当前位姿（TF 线程持续发布）
        self._pose1 = (0.0, 0.0, 0.0)
        self._pose2 = (0.0, 0.0, 0.0)
        self._lock  = threading.Lock()

        self.pub_ref1  = rospy.Publisher('/agv1/ref_path',  Path,        queue_size=1, latch=True)
        self.pub_ref2  = rospy.Publisher('/agv2/ref_path',  Path,        queue_size=1, latch=True)
        self.pub_trace = rospy.Publisher('/actual_traces',  MarkerArray, queue_size=1)

        self.trace1 = make_trace_marker(self.frame_id, 0, 'agv1_trace', 1.0, 0.4, 0.0)  # 橙
        self.trace2 = make_trace_marker(self.frame_id, 1, 'agv2_trace', 0.0, 0.8, 0.8)  # 青

        self.traj = load_csv(self.csv_path)

    # ------------------------------------------------------------------ TF 线程
    def _tf_thread(self):
        rate = rospy.Rate(50)
        while not rospy.is_shutdown():
            with self._lock:
                x1, y1, th1 = self._pose1
                x2, y2, th2 = self._pose2
            now = rospy.Time.now()
            q1 = yaw_to_quat(th1)
            self.br.sendTransform(
                (x1, y1, 0.0), (q1[0], q1[1], q1[2], q1[3]),
                now, 'agv1_base_footprint', 'map')
            if self.dual_mode:
                q2 = yaw_to_quat(th2)
                self.br.sendTransform(
                    (x2, y2, 0.0), (q2[0], q2[1], q2[2], q2[3]),
                    now, 'agv2_base_footprint', 'map')
            rate.sleep()

    def _set_poses(self, x1, y1, th1, x2=None, y2=None, th2=None):
        with self._lock:
            self._pose1 = (x1, y1, th1)
            if x2 is not None:
                self._pose2 = (x2, y2, th2)

    # ------------------------------------------------------------------ 参考轨迹发布
    def _publish_ref_paths(self, traj):
        L = self.formation_dy
        if self.dual_mode:
            # 双车：虚拟中心映射为 agv1/agv2 各自轨迹
            pts1, pts2 = [], []
            for row in traj:
                if len(row) < 4:
                    continue
                xc, yc, thc = row[1], row[2], row[3]
                x1, y1, x2, y2 = center_to_agv(xc, yc, thc, L)
                pts1.append((x1, y1, thc))
                pts2.append((x2, y2, thc))
            self.pub_ref1.publish(build_path_msg(pts1, self.frame_id))
            self.pub_ref2.publish(build_path_msg(pts2, self.frame_id))
            rospy.loginfo("双车参考轨迹已发布（L=%.2f m）", L)
        else:
            # 单车：agv1 完全按参考轨迹
            pts = [(row[1], row[2], row[3]) for row in traj if len(row) >= 4]
            self.pub_ref1.publish(build_path_msg(pts, self.frame_id))
            rospy.loginfo("单车参考轨迹已发布")

    # ------------------------------------------------------------------ 主循环
    def run(self):
        if not self.traj:
            rospy.logerr("轨迹为空，退出")
            return

        # 跳过第1行（theta=0 异常点）
        traj = self.traj[1:] if len(self.traj) > 1 else self.traj

        # 设置起点
        row0 = traj[0]
        xc0, yc0, thc0 = row0[1], row0[2], row0[3]
        L = self.formation_dy
        if self.dual_mode:
            x1, y1, x2, y2 = center_to_agv(xc0, yc0, thc0, L)
            self._set_poses(x1, y1, thc0, x2, y2, thc0)
        else:
            self._set_poses(xc0, yc0, thc0)

        # 启动 TF 线程
        t = threading.Thread(target=self._tf_thread)
        t.daemon = True
        t.start()
        rospy.sleep(0.5)

        # 发布参考轨迹
        self._publish_ref_paths(traj)

        if not self.execute:
            rospy.loginfo("execute=false，模型静止在起点")
            rospy.spin()
            return

        rospy.loginfo("开始执行轨迹，共 %d 步，速度倍率 %.1fx",
                      len(traj) - 1, self.playback_speed)

        for i in range(len(traj) - 1):
            if rospy.is_shutdown():
                break

            row      = traj[i]
            row_next = traj[i + 1]
            dt = (row_next[0] - row[0]) / self.playback_speed
            if dt <= 0:
                dt = 1.0 / self.loop_hz

            xc, yc, thc = row[1], row[2], row[3]

            if self.dual_mode:
                x1, y1, x2, y2 = center_to_agv(xc, yc, thc, L)
                self._set_poses(x1, y1, thc, x2, y2, thc)
                p1 = Point(); p1.x = x1; p1.y = y1
                p2 = Point(); p2.x = x2; p2.y = y2
                self.trace2.points.append(p2)
                self.trace2.header.stamp = rospy.Time.now()
            else:
                self._set_poses(xc, yc, thc)
                p1 = Point(); p1.x = xc; p1.y = yc

            self.trace1.points.append(p1)
            self.trace1.header.stamp = rospy.Time.now()

            ma = MarkerArray()
            ma.markers.append(self.trace1)
            if self.dual_mode:
                ma.markers.append(self.trace2)
            self.pub_trace.publish(ma)

            rospy.sleep(dt)

        # 停在终点
        last = traj[-1]
        xc, yc, thc = last[1], last[2], last[3]
        if self.dual_mode:
            x1, y1, x2, y2 = center_to_agv(xc, yc, thc, L)
            self._set_poses(x1, y1, thc, x2, y2, thc)
        else:
            self._set_poses(xc, yc, thc)

        rospy.loginfo("轨迹执行完毕")
        rospy.spin()


if __name__ == '__main__':
    try:
        TrajExecutor().run()
    except rospy.ROSInterruptException:
        pass
