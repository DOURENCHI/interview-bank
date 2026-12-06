---
id: Q-2631
title: launch 文件三种格式与选型
module: ros2
sub: launch
tags: [ROS2, launch]
priority: P2
difficulty: 2
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

launch 有几种写法？你怎么选？

## 口述答案

三种：Python、XML、YAML。复杂逻辑（条件、循环、参数计算）用 Python；简单固定组合用 XML/YAML。内容一样：起节点、传参数、重映射、include 其他 launch、起 rviz。

## 讲深一层

- `ros2 launch pkg file.launch.py`；调试加 `--show-args` 看参数。
- 用 `TimerAction` 延迟起节点解决「驱动没起来就订阅」的问题。
- launch 里 `Node(package=..., executable=...)` 名字必须和 install 的一致。

## 高频追问

1. launch 起不来怎么查？
2. 怎么在 launch 里按条件启节点？
3. launch 和 systemd 有什么区别？

## 易错点

- XML 里写复杂逻辑；executable 名写错。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「launch」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 12 章。
