---
id: Q-9824
title: Linux 启动流程
module: cs_basics
sub: Linux
priority: P2
difficulty: 2
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/计算机基础/Linux系统编程教学文档.html 第 8 章
tags: [计算机基础, Linux]
---

## 题目

Linux 从通电到登录经历哪些阶段？

## 口述答案

BIOS/UEFI 自检 → 引导加载程序（GRUB）→ 加载内核与 initramfs → 内核初始化、挂根文件系统 → 启动 init（systemd）→ 拉起服务与登录界面。

## 讲深一层

- initramfs 里有驱动，用于挂载真实根分区。
- systemd 用 target 管理启动阶段；journalctl 看启动日志。

## 高频追问

1. initramfs 为什么需要？
2. systemd 和 init 区别？
3. 启动卡住怎么排查？

## 易错点

以为内核直接启动服务。

## 关联项目

- 计算机基础教学文档对应章节的原理与面试口径。
- 与同子方向卡一起背，按「是什么—为什么—怎么用」三层讲。

## 来源

D:/工程/教学文档/计算机基础/Linux系统编程教学文档.html 第 8 章。
