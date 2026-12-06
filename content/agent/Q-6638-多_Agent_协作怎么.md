---
id: Q-6638
title: 多 Agent 协作怎么分工
module: agent
sub: 架构
priority: P1
difficulty: 3
status: answered
qtype: principle
source_type: self_doc
source_ref: C:/Users/DOUDOU/AppData/Roaming/dsh-desktop/harness/AGENTS.md
tags: [Agent, 架构]
---

## 题目

两个 Agent（如执行与复核）怎么协作才不互相堵？

## 口述答案

明确角色与产物：执行方产出、复核方给结论；用消息/事件传递，谁拍板按产物类型定；设并发上限与独立车道，避免长任务堵主链；冲突交人工。

## 讲深一层

- 每个 agent 只做一类事，上下文各自管。
- 交接要有结构化产物，不靠口头复述。

## 高频追问

1. 谁拍板怎么定？
2. 长任务怎么不堵？
3. 冲突怎么处理？

## 易错点

两个 agent 都改同一文件。

## 关联项目

- 中台 DSH 主 + WB 复核的双复核链。
- 与流水线卡对照。

## 来源

C:/Users/DOUDOU/AppData/Roaming/dsh-desktop/harness/AGENTS.md。
