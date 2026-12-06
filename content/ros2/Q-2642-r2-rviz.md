---
id: Q-2642
title: RViz2 是干什么的，怎么把数据看见
module: ros2
sub: 可视化
tags: [ROS2, RViz]
priority: P2
difficulty: 1
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

RViz2 在调试里怎么用？

## 口述答案

RViz2 是可视化工具，不参与计算：加 Display 插件（LaserScan、PointCloud2、Image、TF、RobotModel、Path），设 Fixed Frame，订阅话题把数据画出来；配置存 `.rviz` 文件，launch 里 `rviz2 -d x.rviz`。

## 讲深一层

- Fixed Frame 设错（比如 map 不存在）会整屏报错。
- 点云太大要降采样（`decimate`）否则卡。

## 高频追问

1. Fixed Frame 是什么？
2. 为什么 RViz 里什么都不显示？
3. 怎么保存 RViz 配置？

## 易错点

- 把 RViz 当仿真器；忽略 Fixed Frame。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「可视化」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 16 章。
