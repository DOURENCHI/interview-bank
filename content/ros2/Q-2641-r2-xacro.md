---
id: Q-2641
title: xacro 解决什么问题
module: ros2
sub: URDF 建模
tags: [ROS2, xacro]
priority: P2
difficulty: 2
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

既然有 URDF，为什么还要 xacro？

## 口述答案

URDF 是静态 XML，重复结构（四个轮子）要复制粘贴、参数不能算。xacro 提供变量、算术、宏、文件包含，能生成 URDF；ROS2 里 `robot_state_publisher` 直接吃 xacro 或先 `xacro` 展开。

## 讲深一层

- 宏 `<xacro:macro name="wheel" params="side">` 批量生成 link/joint。
- 参数用 `$(arg xxx)`，launch 里传 `xacro` 参数。

## 高频追问

1. xacro 怎么传参数？
2. 宏和 include 的区别？
3. xacro 报错怎么定位？

## 易错点

- 把 xacro 当运行时；展开失败只看到 XML 错。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「URDF 建模」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 18 章。
