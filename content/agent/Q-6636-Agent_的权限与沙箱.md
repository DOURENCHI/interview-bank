---
id: Q-6636
title: Agent 的权限与沙箱
module: agent
sub: 安全
priority: P1
difficulty: 2
status: answered
qtype: principle
source_type: self_doc
source_ref: C:/Users/DOUDOU/AppData/Roaming/dsh-desktop/harness/AGENTS.md
tags: [Agent, 安全]
---

## 题目

让 Agent 改文件/跑命令，怎么控制风险？

## 口述答案

按操作分档：只读、工作区写、完全访问；执行前校验路径在允许目录内，危险命令拦截，敏感操作要审批；日志留痕。

## 讲深一层

- 最小权限原则；默认只读，按需提升。
- 沙箱不是安全边界时，要加白名单与审计。

## 高频追问

1. 怎么防路径穿越？
2. 审批怎么做才不烦？
3. 日志要记什么？

## 易错点

给 full 权限图省事。

## 关联项目

- DSH 三档权限与审批策略。
- 与工具调用卡对照。

## 来源

C:/Users/DOUDOU/AppData/Roaming/dsh-desktop/harness/AGENTS.md。
