---
id: Q-6323
title: 走线宽度和电流的关系
module: hardware
sub: PCB 设计
priority: P2
difficulty: 2
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/硬件基础/PCB设计速通讲义.html Ch08
tags: [硬件, PCB 设计]
---

## 题目

1A 电流需要多宽的走线？

## 口述答案

按 IPC-2221：1oz 铜、10°C 温升，1A 约需 0.5mm（20mil）；实际留余量取 0.8–1mm。内层散热差，要比外层宽。

## 讲深一层

- 电源线按电流算，信号线按阻抗/工艺算（0.15–0.2mm 常见）。
- 大电流用铺铜/多过孔并联。

## 高频追问

1. 铜厚 1oz 是多少？
2. 过孔载流怎么算？
3. 线宽不够会怎样？

## 易错点

只按「习惯 0.2mm」；忽略温升。

## 关联项目

- 硬件基础教学文档里对应章节的原理与实测值。
- 与同子方向的其他卡一起背，面试时按「为什么—怎么做—怎么验」三层讲。

## 来源

D:/工程/教学文档/硬件基础/PCB设计速通讲义.html Ch08。
