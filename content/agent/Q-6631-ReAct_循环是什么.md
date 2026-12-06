---
id: Q-6631
title: ReAct 循环是什么
module: agent
sub: Agent 架构
priority: P1
difficulty: 2
status: answered
qtype: principle
source_type: self_doc
source_ref: C:/Users/DOUDOU/AppData/Roaming/dsh-desktop/harness/AGENTS.md
tags: [Agent, 架构]
---

## 题目

Agent 的 ReAct 范式在做什么？

## 口述答案

把「思考（Reason）」与「行动（Act）」交替：模型先推理当前状态与下一步，再调用工具，观察结果后继续推理，直到给出最终答案。

## 讲深一层

- 关键是把工具结果作为观察喂回上下文；步数要设上限防死循环。
- 与 CoT 区别：ReAct 有外部动作与反馈。

## 高频追问

1. ReAct 和 CoT 区别？
2. 怎么防死循环？
3. 观察太长怎么办？

## 易错点

只推理不行动，退化成 CoT。

## 关联项目

- 中台自动化里规则→派单→回执的循环。
- 与工具调用卡对照。

## 来源

C:/Users/DOUDOU/AppData/Roaming/dsh-desktop/harness/AGENTS.md。
