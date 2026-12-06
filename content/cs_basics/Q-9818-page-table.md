---
id: Q-9818
title: Linux 虚拟内存与页表
module: cs_basics
sub: Linux
priority: P1
difficulty: 3
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/计算机基础/Linux系统编程教学文档.html 第 2 章
tags: [计算机基础, Linux]
---

## 题目

Linux 进程的虚拟地址空间怎么划分？缺页时内核做什么？

## 口述答案

用户空间（代码/数据/堆/栈/共享库）与内核空间分离；缺页异常 → 内核检查地址合法性 → 分配物理页/从文件或交换区读入 → 更新页表 → 重新执行指令。

## 讲深一层

- 写时复制（COW）：fork 后父子共享页，写时才复制。
- 内存映射文件、匿名页、交换分区共同构成虚拟内存。

## 高频追问

1. COW 在 fork 里怎么用？
2. OOM killer 是什么？
3. mmap 的用途？

## 易错点

把虚拟内存等同 swap。

## 关联项目

- 计算机基础教学文档对应章节的原理与面试口径。
- 与同子方向卡一起背，按「是什么—为什么—怎么用」三层讲。

## 来源

D:/工程/教学文档/计算机基础/Linux系统编程教学文档.html 第 2 章。
