---
id: Q-2643
title: 调试 ROS2 的「听诊器」命令
module: ros2
sub: 调试工具
tags: [ROS2, 命令行]
priority: P2
difficulty: 1
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

现场排查 ROS2 问题时，常用哪些命令行工具？

## 口述答案

`ros2 node list/info` 看节点与接口；`ros2 topic list/echo/hz/info` 看数据与频率；`ros2 service list/call`；`ros2 param list/get`；`ros2 run rqt_graph` 看连接图；`ros2 doctor` 看环境健康。

## 讲深一层

- `topic hz` 能立刻发现发布频率异常；`topic info` 看 QoS 与订阅者数。
- `ros2 doctor --report` 能查 domain、中间件、网络问题。

## 高频追问

1. topic hz 不准说明什么？
2. 怎么确认 QoS 不匹配？
3. rqt_graph 看不到线是什么原因？

## 易错点

- 一上来读代码；不用 hz/info 定位。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「调试工具」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 11 章 11.7。
