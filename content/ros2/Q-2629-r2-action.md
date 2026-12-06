---
id: Q-2629
title: 动作的三段结构与四个回调
module: ros2
sub: 动作通信
tags: [ROS2, 动作]
priority: P1
difficulty: 2
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

动作（Action）由哪三段组成？服务端要实现哪几个回调？

## 口述答案

三段：目标（Goal）、反馈（Feedback）、结果（Result）。服务端四个回调：`handle_goal`（接受/拒绝目标）、`handle_cancel`（同意/拒绝取消）、`handle_accepted`（真正执行，内部 publish_feedback 和 succeed/abort）、以及执行体本身。

## 讲深一层

- 动作底层是「服务 + 话题」组合：goal/result 走服务，feedback 走话题。
- 长任务（导航 30 秒以上）必须用动作，才能中途取消和看进度。
- `handle_accepted` 里别阻塞太久，执行放线程或 executor。

## 高频追问

1. 动作和服务的本质差别？
2. 取消请求怎么被处理？
3. feedback 丢了客户端会怎样？

## 易错点

- 把动作说成独立协议；忽略取消语义。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「动作通信」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 9 章 9.1–9.3。
