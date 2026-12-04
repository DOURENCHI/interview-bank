---
id: Q-0186
title: 15.5ms 和 11.70ms 都是「纯前向」，为什么不能相减？
module: project
sub: YOLO 部署
priority: P1
difficulty: 3
roles: [系统工程, 感知]
companies: []
qtype: project
status: answered
source_type: self_doc
source_ref: 方向与规划/项目/YOLO_Road_Detection/docs/deployment/README.md
verified_at: 2026-12-04
tags: [项目深挖, YOLO, 基准]
appearances: []
---

## 题目

15.5ms 和 11.70ms 都是「纯前向」，为什么不能相减？

## 口述答案

量的是两个东西：`docs/inference_benchmark.json` 的 15.5ms 是 `torch.cuda.Event` **卡在 GPU 上**测的纯 kernel 时间；新脚本的 11.70ms 是 `perf_counter` **包住一次调用**的中位数（含启动/调度）。两者口径不同，**不可直接相减**，只能在同一脚本内同条件比较。

## 讲深一层

基准三要素：**同条件**（同图、同机、空闲）、**足够样本**（预热 30、重复 200）、**同步**（每次前后 `cuda.synchronize()`，否则测到的是入队时间）。报告里同时给中位数/p95/均值/std，p95 才对应「每 100 帧卡一次」的体验。

## 高频追问

1. cuda.Event 和 perf_counter 各适合测什么？
2. 不加 synchronize 会测出什么数？
3. 为什么汇报用 p99 而不是平均？

## 易错点

跨口径比较得出「优化了 25%」的结论；只测均值不看尾部。

## 关联项目

- `YOLO_Road_Detection`：README §5「与旧数据的口径差异」与 §8.6 的性能测法。

## 来源

- 项目 `docs/deployment/README.md` 与 `docs/data_leakage_report.json`（2026-11）
