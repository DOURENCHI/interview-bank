---
id: Q-2623
title: ROS2 和 ROS1 的根本差别是什么
module: ros2
sub: 整体架构
tags: [ROS2, 架构]
priority: P1
difficulty: 1
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

面试官问：ROS1 和 ROS2 差在哪，为什么 ROS2 要重写？

## 口述答案

三处根子上的不同：①通信中间件从自研 TCPROS 换成 DDS（去中心化，没有 master，节点自己发现彼此）；②实时性与多机：DDS 支持 QoS、零拷贝、多机器人跨机通信；③工程性：Python/C++ 生命周期管理、colcon 构建、launch 统一。ROS1 的 master 单点、单机为主是重写的主因。

## 讲深一层

- ROS1 的 `roscore` 是单点，挂了全挂；ROS2 用 DDS 的 discovery，节点上下线不需要中心。
- QoS 是 ROS2 才有的：可靠性（reliable/best_effort）、历史深度、deadline、liveliness，传感器数据常用 best_effort 省带宽。
- 不要把「ROS2 = 更快的 ROS1」挂在嘴上，被追问 QoS 或 discovery 就露馅。

## 高频追问

1. DDS 是什么？和 ROS2 的关系？
2. 什么时候该用 best_effort 而不是 reliable？
3. ROS2 去中心化后，调试时怎么发现节点？

## 易错点

- 说成「只是换了个版本号」会直接掉分。
- 误以为 ROS2 完全不需要配置网络：跨机要同网段/组播可达。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「整体架构」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 1 章 1.3–1.4。
