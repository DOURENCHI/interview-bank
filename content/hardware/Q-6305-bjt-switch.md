---
id: Q-6305
title: 三极管当开关的饱和条件
module: hardware
sub: 基础电路
priority: P1
difficulty: 2
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/硬件基础/单片机原理图_零基础看懂教学文档.html 第 5 章
tags: [硬件, 基础电路]
---

## 题目

用三极管驱动继电器，怎么保证它工作在饱和区？

## 口述答案

先按负载电流定 Ic，再让 Ib > Ic/β_min（取 2–5 倍余量），基极串限流电阻 R=(Vgpio−Vbe)/Ib。Vbe≈0.7V，β 取 datasheet 最小值。

## 讲深一层

- 饱和压降 Vce(sat) 越小越不发热；放大区会烫。
- 达林顿/ MOS 适合更大电流；MOS 看 Vgs(th) 与 Rds(on)。

## 高频追问

1. β 为什么取最小值？
2. MOS 管和 BJT 驱动有什么区别？
3. 继电器线圈电流怎么估？

## 易错点

按典型 β 算导致欠驱动；忽略 Vce(sat) 功耗。

## 关联项目

- 硬件基础教学文档里对应章节的原理与实测值。
- 与同子方向的其他卡一起背，面试时按「为什么—怎么做—怎么验」三层讲。

## 来源

D:/工程/教学文档/硬件基础/单片机原理图_零基础看懂教学文档.html 第 5 章。
