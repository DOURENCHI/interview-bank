---
id: Q-2632
title: 两台机器怎么让 ROS2 节点互通
module: ros2
sub: 分布式
tags: [ROS2, 分布式]
priority: P2
difficulty: 2
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

上位机和机器人两台电脑，怎么让 ROS2 通信？

## 口述答案

同一网段、同一 `ROS_DOMAIN_ID`（默认 0）、组播可达即可互相发现；必要时设 `ROS_STATIC_PEERS` 或换 DDS 配置。先 `ros2 node list` 在另一台能不能看到，再 `ros2 topic echo` 验证数据。

## 讲深一层

- 防火墙挡组播是常见原因；DDS 默认用 UDP 组播发现。
- 时间要同步（chrony/NTP），否则 TF 和 rosbag 对时出错。

## 高频追问

1. ROS_DOMAIN_ID 的作用？
2. 为什么 node list 看不到对方？
3. 多机时间不同步会有什么现象？

## 易错点

- 只改 IP 不管 domain；忽略防火墙。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「分布式」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 11 章 11.1。
