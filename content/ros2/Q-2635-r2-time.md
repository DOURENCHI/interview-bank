---
id: Q-2635
title: 仿真时间和系统时间：ROS2 时间 API
module: ros2
sub: 时间与仿真
tags: [ROS2, 时间]
priority: P2
difficulty: 2
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

Gazebo 仿真里定时器不按预期走，为什么？

## 口述答案

仿真要用仿真时钟：启动加 `use_sim_time:=true`，节点里用 `node->now()` / `this->get_clock()` 而不是 `std::chrono::system_clock`；`/clock` 话题由仿真器发布。系统时间写死会导致仿真暂停时定时器照走、回放时时间跳变。

## 讲深一层

- rosbag 回放也要 `use_sim_time:=true`，否则 TF 时间戳对不上。
- 时间源不一致时 `lookupTransform` 报 extrapolation into the future。

## 高频追问

1. use_sim_time 在哪设？
2. 时间戳不一致会报什么错？
3. 回放 bag 要注意什么？

## 易错点

- 代码里混用 system_clock；忘了 /clock。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「时间与仿真」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 11 章 11.6。
