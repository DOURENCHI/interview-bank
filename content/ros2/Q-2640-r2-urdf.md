---
id: Q-2640
title: URDF 的 link 与 joint：六种关节类型
module: ros2
sub: URDF 建模
tags: [ROS2, URDF]
priority: P2
difficulty: 2
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

URDF 里 link 和 joint 分别描述什么？六种 joint 是哪些？

## 口述答案

link 描述刚体（visual/collision/inertial），joint 描述两个 link 的连接方式和约束：revolute（限位旋转）、continuous（无限旋转）、prismatic（滑动）、fixed（固定）、floating（六自由度）、planar（平面）。

## 讲深一层

- 每个 link 要有 inertial 才能在 Gazebo 里被物理引擎算；没有惯性会报错或飘。
- joint 的 `parent/child` 决定运动学树，TF 由 `robot_state_publisher` 用关节角生成。

## 高频追问

1. continuous 和 revolute 的区别？
2. 为什么 URDF 在 Gazebo 里不动？
3. robot_state_publisher 干什么？

## 易错点

- 混 revolute/continuous；漏 inertial。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「URDF 建模」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 17 章。
