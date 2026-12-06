---
id: Q-2637
title: TF 的三条硬规则
module: ros2
sub: TF 坐标变换
tags: [ROS2, TF]
priority: P1
difficulty: 2
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

ROS2 的 TF 有哪三条必须遵守的规则？

## 口述答案

①一棵树只有一个根（通常 `map` 或 `odom`），不能有环；②每个 link 只能有一个父 frame，重复父节点会报「multiple parents」；③变换要带时间戳，查历史变换受 cache 长度限制（默认 10 秒）。

## 讲深一层

- 坐标系命名：`map → odom → base_link → sensor`，`base_footprint` 贴地。
- 静态变换用 `static_transform_publisher`，动态用 `TransformBroadcaster`。
- 时间戳不同步是 TF 最常见的错。

## 高频追问

1. TF 树有环会怎样？
2. map 和 odom 的区别？
3. cache 长度怎么改？

## 易错点

- 广播时用错时间戳；两个节点抢同一个父帧。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「TF 坐标变换」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 14 章 14.3。
