---
id: Q-9823
title: 线上服务变慢，Linux 上怎么排查
module: cs_basics
sub: Linux
priority: P1
difficulty: 3
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/计算机基础/Linux系统编程教学文档.html 第 7 章
tags: [计算机基础, Linux]
---

## 题目

服务突然变慢，你会按什么顺序查？

## 口述答案

先看整体：top/uptime 看 CPU 与负载；free 看内存与 swap；iostat 看磁盘；ss -s 看连接；再用 pidstat/perf 定位到进程与函数；最后看应用日志与 GC。

## 讲深一层

- load average 高但 CPU 低，多半是 I/O 等待（D 状态）。
- 按「资源 → 进程 → 线程 → 调用栈」逐层缩小。

## 高频追问

1. load average 怎么解读？
2. 怎么找 D 状态进程？
3. strace 什么时候用？

## 易错点

一上来重启服务。

## 关联项目

- 计算机基础教学文档对应章节的原理与面试口径。
- 与同子方向卡一起背，按「是什么—为什么—怎么用」三层讲。

## 来源

D:/工程/教学文档/计算机基础/Linux系统编程教学文档.html 第 7 章。
