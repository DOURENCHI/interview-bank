---
id: Q-2639
title: lookupTransform 的正确用法
module: ros2
sub: TF 坐标变换
tags: [ROS2, TF]
priority: P1
difficulty: 2
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

怎么把一个点从雷达坐标系变换到地图坐标系？

## 口述答案

用 `tf2_ros::Buffer` + `TransformListener`；先 `buffer.lookupTransform("map", "laser", tf2::TimePointZero)` 拿变换，再用 `tf2::doTransform(point, out, tf)`；一次性变换点云/点列表用 `tf2_ros::MessageFilter` 或 `transformPointCloud`。

## 讲深一层

- `TimePointZero` 表示「最新可用」，回放/仿真里要显式传消息时间戳。
- 找不到变换时异常 `LookupException/ConnectivityException/ExtrapolationException`，要分别处理。

## 高频追问

1. lookupTransform 抛异常有哪几种？
2. 为什么回放时要传消息时间戳？
3. 点云变换用什么工具？

## 易错点

- 监听没 spin 就查；用 now 而不是消息时间。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「TF 坐标变换」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 15 章。
