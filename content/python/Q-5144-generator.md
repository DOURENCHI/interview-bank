---
id: Q-5144
title: 生成器与迭代器的区别
module: python
sub: 迭代
priority: P1
difficulty: 2
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/Python/Python3教程_廖雪峰.pdf
tags: [Python, 迭代]
---

## 题目

生成器和迭代器什么关系？yield 执行到哪？

## 口述答案

迭代器实现 __iter__/__next__；生成器是写迭代器的语法糖，函数里有 yield 就返回生成器。每次 next 执行到下一个 yield 并暂停，局部变量保留。

## 讲深一层

- 生成器惰性求值，省内存；只能遍历一次。
- yield from 委托子生成器。

## 高频追问

1. 生成器能 send 吗？
2. 生成器表达式和列表推导区别？
3. 生成器怎么实现协程？

## 易错点

重复遍历已耗尽的生成器。

## 关联项目

- 对应教学文档/个人项目里的真实做法与踩坑。
- 面试时按「是什么—为什么—怎么用—怎么验」四层讲。

## 来源

D:/工程/教学文档/Python/Python3教程_廖雪峰.pdf。
