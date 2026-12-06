---
id: Q-9822
title: 僵尸进程与孤儿进程
module: cs_basics
sub: Linux
priority: P1
difficulty: 2
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/计算机基础/Linux系统编程教学文档.html 第 6 章
tags: [计算机基础, Linux]
---

## 题目

什么是僵尸进程？怎么发现和清理？

## 口述答案

子进程退出后父进程没 wait，进程表项残留（状态 Z）就是僵尸；它不占内存但占 PID。父进程 wait/waitpid 后释放；父进程已死则子进程被 init 收养成为孤儿，不会变僵尸。

## 讲深一层

- 用 ps aux | grep ' Z ' 或 ps -eo stat,ppid,pid,cmd 找；杀父进程让 init 收尸。
- 长期运行的服务要装 SIGCHLD 处理或双 fork。

## 高频追问

1. 孤儿进程会被谁收养？
2. SIGCHLD 怎么处理？
3. 僵尸会占内存吗？

## 易错点

以为 kill 僵尸进程能清掉（它已死）。

## 关联项目

- 计算机基础教学文档对应章节的原理与面试口径。
- 与同子方向卡一起背，按「是什么—为什么—怎么用」三层讲。

## 来源

D:/工程/教学文档/计算机基础/Linux系统编程教学文档.html 第 6 章。
