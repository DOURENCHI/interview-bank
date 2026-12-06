---
id: Q-3615
title: A* 与 Dijkstra、RRT 的区别
module: robot
sub: 路径规划
priority: P1
difficulty: 2
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2移动机器人教学文档.html
tags: [机器人, 规划]
---

## 题目

栅格地图上 A*、Dijkstra、RRT 各适合什么场景？

## 口述答案

Dijkstra 无启发、保证最短但扩撒多；A* 加启发（曼哈顿/欧氏）快很多且最优（启发可采纳）；RRT 随机采样、适合高维/连续空间，不保证最优但快。

## 讲深一层

- 启发函数高估会失去最优性；地图动态变化要重规划。
- 实际栈：全局 A*/Dijkstra + 局部 DWA/TEB。

## 高频追问

1. 启发函数怎么选？
2. A* 为什么比 Dijkstra 快？
3. RRT* 改进了什么？

## 易错点

把 RRT 说成一定最优。

## 关联项目

- ROS2 Nav2 的 planner/controller 分离。
- 与代价地图卡对照。

## 来源

D:/工程/教学文档/ROS2/ROS2移动机器人教学文档.html。
