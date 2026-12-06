---
id: Q-2645
title: 轮速 + IMU 融合为什么用 EKF，怎么配
module: ros2
sub: 多传感器融合
tags: [ROS2, 融合]
priority: P2
difficulty: 3
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2多传感器开发实战教程.html
---

## 题目

机器人只有轮速计和 IMU，怎么做里程计融合？

## 口述答案

用 `robot_localization` 的 `ekf_node`：轮速计提供线速度（`twist`），IMU 提供角速度与姿态；配置 `odom0`/`imu0` 的 `*_config` 矩阵选哪些量参与，输出连续且平滑的 `odom → base_link`。

## 讲深一层

- 轮速计打滑是系统性误差，EKF 只能平滑不能消除；室外要加 GNSS。
- `two_d_mode: true` 把平面外分量约束掉；`publish_tf: true` 发布 TF。

## 高频追问

1. EKF 和 UKF 怎么选？
2. 为什么融合后还会漂？
3. IMU 的 bias 要处理吗？

## 易错点

- 把所有量都打开导致互相打架；忘了 two_d_mode。

## 关联项目

- ROS2 教学文档（ROS2多传感器开发实战教程.html）里这一章的完整推导与命令。
- 与本模块「多传感器融合」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2多传感器开发实战教程.html`，Chapter 05。
