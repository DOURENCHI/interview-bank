---
id: Q-6301
title: LDO 和 DC-DC 怎么选
module: hardware
sub: 电力电子
priority: P1
difficulty: 2
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/硬件基础/PCB设计速通讲义.html Ch06
tags: [硬件, 电源]
---

## 题目

什么时候用 LDO，什么时候必须用 DC-DC？

## 口述答案

看压差、效率、噪声：压差小、负载轻、要低噪声（模拟/射频）用 LDO；压差大、电流大、要效率用 DC-DC。LDO 的效率≈Vout/Vin，5V→3.3V 只有 66%，多余全变成热。

## 讲深一层

- LDO 关键参数：压差（dropout）、静态电流 Iq、PSRR、噪声。低功耗产品看 Iq（µA 级）。
- DC-DC 有开关噪声，要用磁珠/LC 滤波再给射频或 ADC。

## 高频追问

1. 5V 降到 3.3V、500mA，LDO 发热多少？
2. Iq 对电池产品为什么重要？
3. DC-DC 的开关噪声怎么处理？

## 易错点

只比较价格；忽略 LDO 压差与散热。

## 关联项目

- 硬件基础教学文档里对应章节的原理与实测值。
- 与同子方向的其他卡一起背，面试时按「为什么—怎么做—怎么验」三层讲。

## 来源

D:/工程/教学文档/硬件基础/PCB设计速通讲义.html Ch06。
