---
id: Q-2624
title: ROS2 的四个组成部分与节点模型
module: ros2
sub: 整体架构
tags: [ROS2, 节点]
priority: P1
difficulty: 1
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

ROS2 里一个机器人系统由什么组成？节点是什么？

## 口述答案

四个部分：节点（最小执行单元）、话题（发布/订阅）、服务（请求/响应）、动作（长任务）；参数作为节点配置挂在这些之上。一个节点就是一个进程里的一个可执行体，用 `rclcpp/rclpy` 初始化、spin 起来，通过名字在网络里被发现。

## 讲深一层

- 节点不是「一个程序」：一个可执行文件可以起多个节点（组合/component）。
- 生命周期节点（LifecycleNode）有 configure/activate/deactivate/cleanup 四态，适合需要安全启停的驱动。

## 高频追问

1. 一个进程里多个节点有什么好处？
2. 生命周期节点解决什么问题？
3. 节点名和命名空间怎么决定？

## 易错点

- 把节点说成「线程」；节点是进程内的实体，线程是调度单位。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「整体架构」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 1 章 1.3。
