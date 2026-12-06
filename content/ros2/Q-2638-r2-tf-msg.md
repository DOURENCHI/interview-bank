---
id: Q-2638
title: TF 的两个消息类型
module: ros2
sub: TF 坐标变换
tags: [ROS2, TF]
priority: P2
difficulty: 2
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

TransformStamped 和 TFMessage 分别装什么？

## 口述答案

`TransformStamped` 是一条变换：header（frame_id=父、stamp）+ child_frame_id + transform（translation + quaternion）。`TFMessage` 是它的数组，`/tf` 和 `/tf_static` 的话题类型就是 TFMessage，可以一次带多条。

## 讲深一层

- 四元数顺序是 x,y,z,w，不是 w 在前；欧拉角要转换。
- 广播时必须给 `header.stamp`，用 `now()`。

## 高频追问

1. 四元数怎么转欧拉角？
2. /tf 和 /tf_static 有什么区别？
3. 为什么变换要带 stamp？

## 易错点

- 四元数顺序写错导致姿态乱转；stamp 用 0。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「TF 坐标变换」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 14 章 14.4。
