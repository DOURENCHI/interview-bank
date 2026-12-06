---
id: Q-5145
title: asyncio 事件循环与协程
module: python
sub: 并发
priority: P2
difficulty: 3
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/Python/Python3教程_廖雪峰.pdf
tags: [Python, 并发]
---

## 题目

async/await 是怎么并发的？和线程有什么区别？

## 口述答案

事件循环单线程调度协程，遇到 await 挂起、去跑别的任务，I/O 完成再恢复。对比线程：无锁竞争、切换开销小，但不能利用多核，阻塞调用会卡整个循环。

## 讲深一层

- 用 asyncio.gather 并发；CPU 密集用 run_in_executor。
- 别在协程里调同步阻塞函数。

## 高频追问

1. await 之后发生了什么？
2. asyncio 和多线程性能对比？
3. 事件循环被阻塞怎么发现？

## 易错点

在协程里直接调 requests 阻塞。

## 关联项目

- 对应教学文档/个人项目里的真实做法与踩坑。
- 面试时按「是什么—为什么—怎么用—怎么验」四层讲。

## 来源

D:/工程/教学文档/Python/Python3教程_廖雪峰.pdf。
