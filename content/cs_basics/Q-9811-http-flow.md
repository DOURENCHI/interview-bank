---
id: Q-9811
title: 浏览器输入网址到页面出现发生了什么
module: cs_basics
sub: UDP 与端口
priority: P1
difficulty: 2
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/计算机基础/计算机网络教学文档.html
tags: [计算机基础, 网络]
---

## 题目

在浏览器输入 URL 回车，到页面显示，中间发生了什么？

## 口述答案

DNS 解析域名 → 建立 TCP（或 QUIC）连接 → TLS 握手 → 发 HTTP 请求 → 服务端处理返回响应 → 浏览器解析 HTML、请求子资源、渲染。

## 讲深一层

- 缓存可能跳过部分步骤（DNS 缓存、HTTP 缓存、CDN 就近）。
- 每步都可能成为瓶颈，排查要按层定位。

## 高频追问

1. DNS 解析有哪几种记录？
2. HTTP 缓存怎么控制？
3. TLS 握手几个 RTT？

## 易错点

只背「DNS+HTTP」，漏掉 TLS 与渲染。

## 关联项目

- 计算机基础教学文档对应章节的原理与面试口径。
- 与同子方向卡一起背，按「是什么—为什么—怎么用」三层讲。

## 来源

D:/工程/教学文档/计算机基础/计算机网络教学文档.html。
