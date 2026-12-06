---
id: Q-6635
title: Agent 记忆系统怎么设计
module: agent
sub: 记忆
priority: P1
difficulty: 3
status: answered
qtype: principle
source_type: self_doc
source_ref: C:/Users/DOUDOU/AppData/Roaming/dsh-desktop/harness/AGENTS.md
tags: [Agent, 记忆]
---

## 题目

长期记忆与短期记忆分别存什么、怎么取？

## 口述答案

短期=当前会话上下文；长期=事实/偏好/项目状态，落盘成结构化文件或库，按关键词/语义检索注入。写入要有触发条件与去重。

## 讲深一层

- 分库（个人/项目/规范）比一个大文件好维护。
- 写入要审，避免把错误结论固化。

## 高频追问

1. 记忆怎么检索？
2. 什么时候写记忆？
3. 记忆冲突怎么办？

## 易错点

把所有对话原文当记忆。

## 关联项目

- 中台 memory/*.md 与 memory_recall.py。
- 与上下文卡联动。

## 来源

C:/Users/DOUDOU/AppData/Roaming/dsh-desktop/harness/AGENTS.md。
