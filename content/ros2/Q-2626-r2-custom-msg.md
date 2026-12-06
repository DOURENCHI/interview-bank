---
id: Q-2626
title: 自定义消息接口怎么定义和使用
module: ros2
sub: 话题通信
tags: [ROS2, 接口]
priority: P2
difficulty: 2
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

自定义一个 IMU 数据消息，需要改哪些文件？

## 口述答案

三步：①包根目录建 `msg/ImuSample.msg`，写字段（如 `float64[9] cov`、`uint64 stamp_ns`）；②`package.xml` 加 `rosidl_default_generators` 依赖、`CMakeLists.txt` 加 `rosidl_generate_interfaces`；③重编译后 `#include "pkg/msg/imu_sample.hpp"` 使用。

## 讲深一层

- 字段类型要用 `.msg` 支持的（bool/byte/char/float32/64/int8..64/string/数组），不能直接写 struct。
- 改接口后依赖它的包都要重编；`ros2 interface show` 可核对定义。
- 大量小消息不如一条批量消息，减少 DDS 开销。

## 高频追问

1. msg 和 srv、action 文件有什么区别？
2. 改了 msg 要重编哪些包？
3. 数组长度定长和变长怎么声明？

## 易错点

- 忘加 rosidl 依赖导致生成头文件缺失；接口包未先编译。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「话题通信」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 7 章 7.3。
