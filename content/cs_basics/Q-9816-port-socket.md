---
id: Q-9816
title: 端口、socket 与 TCP 连接的关系
module: cs_basics
sub: TCP 机制
priority: P2
difficulty: 2
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/计算机基础/计算机网络教学文档.html
tags: [计算机基础, 网络]
---

## 题目

一个 TCP 连接由什么唯一确定？同一个端口能同时有多少连接？

## 口述答案

四元组：源 IP、源端口、目的 IP、目的端口。服务端一个监听端口可接受大量连接，因为每条连接的客户端源端口不同，内核用四元组区分。

## 讲深一层

- listen 的 backlog 是未完成握手队列长度；accept 从队列取。
- 端口范围 0–65535，1024 以下需要权限。

## 高频追问

1. 如果客户端源端口复用会怎样？
2. TIME_WAIT 占端口吗？
3. UDP 有连接吗？

## 易错点

把「端口」说成唯一标识。

## 关联项目

- 计算机基础教学文档对应章节的原理与面试口径。
- 与同子方向卡一起背，按「是什么—为什么—怎么用」三层讲。

## 来源

D:/工程/教学文档/计算机基础/计算机网络教学文档.html。
