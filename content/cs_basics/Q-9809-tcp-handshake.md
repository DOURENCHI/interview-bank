---
id: Q-9809
title: TCP 为什么三次握手、四次挥手
module: cs_basics
sub: TCP 机制
priority: P1
difficulty: 2
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/计算机基础/计算机网络教学文档.html
tags: [计算机基础, 网络]
---

## 题目

TCP 建连为什么是三次、断开为什么是四次？

## 口述答案

三次：双方都要确认「我能发、你能收」并同步初始序号（SYN、SYN+ACK、ACK）；两次无法确认客户端收到服务端的序号。四次：TCP 全双工，一方发 FIN 只关自己方向，另一方还要把数据发完再发 FIN。

## 讲深一层

- TIME_WAIT 等 2MSL：确保最后 ACK 可达并让旧报文消散；SO_REUSEADDR 处理端口占用。
- 半关闭（shutdown）是四次挥手的实际形态。

## 高频追问

1. SYN 泛洪怎么防？
2. TIME_WAIT 太多怎么处理？
3. 为什么不能两次握手？

## 易错点

把挥手说成三次。

## 关联项目

- 计算机基础教学文档对应章节的原理与面试口径。
- 与同子方向卡一起背，按「是什么—为什么—怎么用」三层讲。

## 来源

D:/工程/教学文档/计算机基础/计算机网络教学文档.html。
