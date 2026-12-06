---
id: Q-6317
title: 丝印和 DRC 各要检查什么
module: hardware
sub: PCB 设计
priority: P2
difficulty: 1
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/硬件基础/PCB设计速通讲义.html Ch09
tags: [硬件, PCB 设计]
---

## 题目

出图前丝印要标什么？DRC 主要查什么？

## 口述答案

丝印标：排针每脚名称、连接器方向、1 脚、版本号、关键参数（文本高 45mil、线宽 6mil 级）。DRC 查：线宽/线距、过孔尺寸、焊盘间距、板边距、未连接网络、短路。

## 讲深一层

- 丝印被焊盘盖住会看不见；DRC 全绿不代表电气正确（网表要对照原理图）。
- 出图要 Gerber + 钻孔 + 坐标文件 + 说明。

## 高频追问

1. DRC 报错哪些必须改？
2. Gerber 包含哪些层？
3. 丝印压焊盘有什么问题？

## 易错点

DRC 过了就下单；丝印不标 1 脚。

## 关联项目

- 硬件基础教学文档里对应章节的原理与实测值。
- 与同子方向的其他卡一起背，面试时按「为什么—怎么做—怎么验」三层讲。

## 来源

D:/工程/教学文档/硬件基础/PCB设计速通讲义.html Ch09。
