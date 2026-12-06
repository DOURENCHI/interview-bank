---
id: Q-2628
title: 服务「连不上」的常见原因
module: ros2
sub: 服务通信
tags: [ROS2, 服务]
priority: P2
difficulty: 2
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

客户端调服务总是失败，说说排查顺序。

## 口述答案

先查服务在不在：`ros2 service list` 有没有这个名字；再查客户端是不是在服务端起来之前就发了请求（ROS2 服务不排队，服务端未就绪时直接失败）；然后查命名空间/重映射、QoS 不适用但域名/ROS_DOMAIN_ID 要一致；最后看服务端回调是否卡住。

## 讲深一层

- 正确写法是先 `wait_for_service(5s)` 再发。
- 跨机时 `ROS_DOMAIN_ID` 不同会「完全看不见」，不是网络问题。
- 服务端回调里再做同步服务调用容易死锁。

## 高频追问

1. wait_for_service 返回 false 说明什么？
2. 同名服务起了两个会怎样？
3. ROS_DOMAIN_ID 有什么用？

## 易错点

- 只怀疑代码，不先 `ros2 service list`；忽略等待服务就绪。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「服务通信」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 8 章 8.4。
