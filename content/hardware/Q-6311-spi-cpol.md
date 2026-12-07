---
id: Q-6311
title: SPI 的 CPOL/CPHA 与四种模式
module: hardware
sub: 总线协议
priority: P1
difficulty: 2
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/硬件基础/嵌入式通信总线协议教程.html Ch05
tags: [硬件, SPI]
---

## 题目

SPI 的四种模式怎么理解？接错会怎样？

## 口述答案

CPOL 决定空闲时钟电平，CPHA 决定在第一个还是第二个边沿采样；组合成 Mode0–3。主从必须同模式，否则数据错位（读到移位后的值）。

## 讲深一层

- 常见 Mode0（CPOL=0,CPHA=0）与 Mode3。
- SPI 无应答、无地址，片选 CS 必须每从机一根。

## 高频追问

1. SPI 能挂几个从机？
2. 为什么 SPI 比 I²C 快？
3. 片选拉错会怎样？

## 易错点

只记「四根线」；模式不匹配却怀疑硬件。

## 关联项目

- 硬件基础教学文档里对应章节的原理与实测值。
- 与同子方向的其他卡一起背，面试时按「为什么—怎么做—怎么验」三层讲。

## 来源

D:/工程/教学文档/硬件基础/嵌入式通信总线协议教程.html Ch05。
