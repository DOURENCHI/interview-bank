---
id: Q-9810
title: TCP 与 UDP 怎么选
module: cs_basics
sub: TCP 机制
priority: P1
difficulty: 1
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/计算机基础/计算机网络教学文档.html
tags: [计算机基础, 网络]
---

## 题目

TCP 和 UDP 的本质区别？什么场景用 UDP？

## 口述答案

TCP 面向连接、可靠、有序、有流控与拥塞控制；UDP 无连接、不可靠、无顺序，但开销小、延迟低。实时音视频、游戏、DNS 查询用 UDP，文件传输、HTTP 用 TCP。

## 讲深一层

- 可靠可以自己在上层补（QUIC 就是 UDP+自实现可靠+加密）。
- UDP 没有拥塞控制，大流量要自己限速，否则挤爆网络。

## 高频追问

1. QUIC 为什么基于 UDP？
2. UDP 怎么保证不丢包？
3. TCP 的拥塞控制算法有哪些？

## 易错点

认为 UDP 一定更快（忽略上层补可靠的开销）。

## 关联项目

- 计算机基础教学文档对应章节的原理与面试口径。
- 与同子方向卡一起背，按「是什么—为什么—怎么用」三层讲。

## 来源

D:/工程/教学文档/计算机基础/计算机网络教学文档.html。
