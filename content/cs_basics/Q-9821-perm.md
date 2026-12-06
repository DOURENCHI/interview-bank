---
id: Q-9821
title: Linux 权限位与 chmod 怎么算
module: cs_basics
sub: Linux
priority: P2
difficulty: 1
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/计算机基础/Linux系统编程教学文档.html 第 5 章
tags: [计算机基础, Linux]
---

## 题目

rwxr-xr-- 对应数字多少？目录的执行权限是什么意思？

## 口述答案

r=4、w=2、x=1，所以 754。目录的 x 表示可进入（cd）和访问其中文件，r 是能列目录，w 是能在目录内增删文件。

## 讲深一层

- umask 决定新建文件默认权限；chown 改属主；SUID/SGID/sticky 是特殊位。
- root 绕过大部分权限检查。

## 高频追问

1. umask 022 新建文件是什么权限？
2. SUID 有什么用、有什么风险？
3. /tmp 为什么有 sticky 位？

## 易错点

把目录 w 当成「能改文件内容」。

## 关联项目

- 计算机基础教学文档对应章节的原理与面试口径。
- 与同子方向卡一起背，按「是什么—为什么—怎么用」三层讲。

## 来源

D:/工程/教学文档/计算机基础/Linux系统编程教学文档.html 第 5 章。
