---
id: Q-6637
title: Agent 的评测怎么做
module: agent
sub: 评测
priority: P1
difficulty: 3
status: answered
qtype: principle
source_type: self_doc
source_ref: C:/Users/DOUDOU/AppData/Roaming/dsh-desktop/harness/AGENTS.md
tags: [Agent, 评测]
---

## 题目

怎么判断一个 Agent 变好还是变坏？

## 口述答案

建任务集（覆盖典型与边界）+ 指标（成功率、步数、成本、时延、工具错误率）+ 回归（每次改动跑同一套）。人工抽检补充自动指标。

## 讲深一层

- 单轮质量与多轮稳定性分开评。
- 记录失败样本，形成 case 库。

## 高频追问

1. 指标怎么选？
2. 怎么做回归？
3. 人工抽检抽多少？

## 易错点

只看一两个 demo 就下结论。

## 关联项目

- 中台 doctor/体检/规则 diff。
- 与成本卡联动。

## 来源

C:/Users/DOUDOU/AppData/Roaming/dsh-desktop/harness/AGENTS.md。
