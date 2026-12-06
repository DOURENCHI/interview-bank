---
id: Q-9820
title: 硬链接与软链接的区别
module: cs_basics
sub: Linux
priority: P2
difficulty: 1
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/计算机基础/Linux系统编程教学文档.html 第 4 章
tags: [计算机基础, Linux]
---

## 题目

ln 和 ln -s 有什么区别？删掉源文件会怎样？

## 口述答案

硬链接是同一 inode 的另一个目录项，删源文件数据仍在；软链接是独立文件存路径字符串，源删了就悬空。硬链接不能跨文件系统、不能链目录。

## 讲深一层

- inode 链接计数归零才真正删数据。
- 软链接可以跨分区、可指向目录。

## 高频追问

1. 硬链接为什么不能跨分区？
2. 怎么查看 inode？
3. 软链接断了怎么判断？

## 易错点

以为删源文件硬链接也没了。

## 关联项目

- 计算机基础教学文档对应章节的原理与面试口径。
- 与同子方向卡一起背，按「是什么—为什么—怎么用」三层讲。

## 来源

D:/工程/教学文档/计算机基础/Linux系统编程教学文档.html 第 4 章。
