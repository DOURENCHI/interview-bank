---
id: Q-5143
title: 装饰器原理与带参装饰器
module: python
sub: 函数式
priority: P1
difficulty: 2
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/Python/Python3教程_廖雪峰.pdf
tags: [Python, 函数式]
---

## 题目

装饰器怎么实现的？带参数的装饰器为什么要三层嵌套？

## 口述答案

装饰器是「接收函数、返回新函数」的高阶函数，@deco 等价 f = deco(f)。带参装饰器 deco(arg) 先返回一个装饰器，再套函数，所以三层。

## 讲深一层

- functools.wraps 保留原函数元信息。
- 类也可作装饰器（实现 __call__）。

## 高频追问

1. 装饰器能改原函数行为吗？
2. 多个装饰器顺序？
3. functools.wraps 作用？

## 易错点

忘记 wraps 导致日志函数名错。

## 关联项目

- 对应教学文档/个人项目里的真实做法与踩坑。
- 面试时按「是什么—为什么—怎么用—怎么验」四层讲。

## 来源

D:/工程/教学文档/Python/Python3教程_廖雪峰.pdf。
