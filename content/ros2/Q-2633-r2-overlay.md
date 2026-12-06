---
id: Q-2633
title: 工作空间覆盖：source 顺序决定跑的是哪个包
module: ros2
sub: 工程实践
tags: [ROS2, 工作空间]
priority: P2
difficulty: 2
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

改了代码但运行还是旧行为，可能是什么原因？

## 口述答案

`source` 顺序（或 `AMENT_PREFIX_PATH`）里旧工作空间在前，跑的是旧版本；也可能是没重编、或 `install` 目录没更新。`ros2 pkg prefix <包名>` 能看出实际用的是哪个前缀。

## 讲深一层

- overlay 机制：后 source 的覆盖先 source 的同名包。
- 改完必须 `colcon build --packages-select` 再 source，直接 run 不会自动重编。

## 高频追问

1. 怎么确认当前用的是哪个包？
2. overlay 和 underlay 是什么？
3. 多工作空间冲突怎么排查？

## 易错点

- 只重编不 source；搞不清 prefix。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「工程实践」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 11 章 11.2。
