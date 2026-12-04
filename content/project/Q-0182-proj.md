---
id: Q-0182
title: Ultralytics 报 12.65ms、直接 session.run 只有 7.10ms，差的 5.5ms 是什么？
module: project
sub: YOLO 部署
priority: P0
difficulty: 4
roles: [系统工程, 感知]
companies: []
qtype: project
status: answered
source_type: self_doc
source_ref: 方向与规划/项目/YOLO_Road_Detection/docs/deployment/README.md
verified_at: 2026-12-04
tags: [项目深挖, YOLO, 计时]
appearances: []
---

## 题目

Ultralytics 报 12.65ms、直接 session.run 只有 7.10ms，差的 5.5ms 是什么？

## 口述答案

是**框架封装层开销**：`YOLO(onnx).predict()` 里包含输入张量构造、结果后包装（Results 对象、tensor 转换）等，Ultralytics 自己记的 `inference` 只算模型前向，而 `session.run()` 是裸调用。差 5.5ms —— 这正好说明换 C++ 直调 ORT 的收益不只来自「语言更快」，还有**去掉封装层**这部分。

## 讲深一层

三层时间要分清：框架自报 `inference`（只含前向）→ 裸 session.run（含张量搬运）→ 端到端（含预处理/后处理/画框）。三者不能互相减，必须在同一脚本里同条件测。

## 高频追问

1. 这 5.5ms 在 C++ 里真的没有了吗？
2. 怎么证明差的是封装而不是别的？
3. batch=1 时封装开销占比为什么更高？

## 易错点

拿框架自报的 inference 当端到端延迟去汇报；以为 5.5ms 是 GPU 算力差。

## 关联项目

- `YOLO_Road_Detection`：`docs/deployment/README.md` §5 的框架计时对照。

## 来源

- 项目 `docs/deployment/README.md` 与 `docs/data_leakage_report.json`（2026-11）
