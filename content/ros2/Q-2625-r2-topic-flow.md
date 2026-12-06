---
id: Q-2625
title: 写一个话题发布者的完整五步
module: ros2
sub: 话题通信
tags: [ROS2, 话题]
priority: P1
difficulty: 2
qtype: principle
status: answered
source_type: self_doc
source_ref: D:/工程/教学文档/ROS2/ROS2全栈教程.html
---

## 题目

给你一个新功能包，从零写一个话题发布者，说完整流程。

## 口述答案

五步：①建包 `ros2 pkg create --build-type ament_cmake`；②写发布者：`rclcpp::init` → `Node` → `create_publisher<Msg>("topic", 10)` → 定时器里 `publish` → `spin`；③改 CMakeLists 加 `find_package/dependencies` 和 `install(TARGETS)`；④`colcon build --packages-select`；⑤`source install/setup.bash` 后 `ros2 run`。

## 讲深一层

- 忘 `install(TARGETS)` 时 `ros2 run` 报「找不到可执行文件」，不是编译错。
- QoS 默认 history=10、reliable；传感器高频数据改成 best_effort 更省。
- 发布频率用 `create_wall_timer(100ms, cb)`，仿真里要用 node clock。

## 高频追问

1. 为什么编译通过但 ros2 run 找不到？
2. 发布者和订阅者 QoS 不匹配会怎样？
3. 定时器周期和实际发布频率对不上是什么原因？

## 易错点

- 漏 source 环境；不写 install 规则；QoS 不匹配时静默收不到。

## 关联项目

- ROS2 教学文档（ROS2全栈教程.html）里这一章的完整推导与命令。
- 与本模块「话题通信」的其他题一起背，形成一条线。

## 来源

教学文档 `D:/工程/教学文档/ROS2/ROS2全栈教程.html`，第 7 章 7.2。
