---
id: Q-2630
title: 参数服务：声明、读取与 yaml 批量加载
module: ros2
sub: 参数
tags: [ROS2, 参数]
priority: P2
difficulty: 2
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

ROS2 参数怎么用？为什么有的参数读出来是空的？

## 口述答案

节点里 `declare_parameter("rate", 100.0)` 再 `get_parameter`；启动时 `--ros-args -p rate:=200.0` 或 `--params-file x.yaml`。读不到通常是没 declare（未声明参数读取会抛异常或被忽略），或者 yaml 层级写错（要 `节点名: ros__parameters:`）。

## 讲深一层

- 声明后 `add_on_set_parameters_callback` 可校验范围并拒绝非法值。
- 参数不是实时总线：改了不会自动通知，要监听回调。

## 高频追问

1. 参数和话题怎么选？
2. yaml 文件的层级结构是什么？
3. 运行中改参数会立即生效吗？

## 易错点

- yaml 忘了 ros__parameters 层；未声明就读；把参数当配置热更新。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「参数」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 10 章。
