---
id: Q-5142
title: list 与 tuple 的区别
module: python
sub: 数据类型
priority: P2
difficulty: 1
status: answered
qtype: principle
source_type: self_doc
source_ref: D:/工程/教学文档/Python/Python3教程_廖雪峰.pdf
tags: [Python, 数据类型]
---

## 题目

list 和 tuple 有什么本质区别？什么时候用 tuple？

## 口述答案

list 可变、tuple 不可变。tuple 可作 dict 键、可哈希、更省内存、创建更快；语义上表示「固定结构的一组值」。

## 讲深一层

- 不可变不代表元素不可变（tuple 里放 list 仍可改）。
- namedtuple/dataclass 适合结构化数据。

## 高频追问

1. tuple 为什么能当 dict 键？
2. list 和 tuple 内存差多少？
3. 不可变对象怎么实现？

## 易错点

以为 tuple 完全不可修改内部对象。

## 关联项目

- 对应教学文档/个人项目里的真实做法与踩坑。
- 面试时按「是什么—为什么—怎么用—怎么验」四层讲。

## 来源

D:/工程/教学文档/Python/Python3教程_廖雪峰.pdf。
