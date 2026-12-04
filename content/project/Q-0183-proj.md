---
id: Q-0183
title: onnxruntime-gpu 装成功了、provider 也列出来了，为什么还是跑在 CPU 上？
module: project
sub: YOLO 部署
priority: P1
difficulty: 4
roles: [系统工程, 感知]
companies: []
qtype: project
status: answered
source_type: self_doc
source_ref: 方向与规划/项目/YOLO_Road_Detection/docs/deployment/README.md
verified_at: 2026-12-04
tags: [项目深挖, YOLO, 依赖]
appearances: []
---

## 题目

onnxruntime-gpu 装成功了、provider 也列出来了，为什么还是跑在 CPU 上？

## 口述答案

因为 **ORT ≥1.23 的 Windows 轮子按 CUDA 13 编译**，而本机 torch 是 **cu128**。现象是创建 Session 时报 `Error loading "onnxruntime_providers_cuda.dll" which depends on "cublasLt64_13.dll" which is missing`，然后 **WARNING 后静默回落到 CPU**——程序不报错、结果也对，只是慢约 10 倍。处理：降到 `onnxruntime-gpu==1.22.0`（CUDA 12 线）。

## 讲深一层

这类「版本对但加载失败」的坑最隐蔽：`get_available_providers()` 会照常列出 CUDA EP（那是「编译时支持」），真正的判据是 Session 创建后 `session.get_providers()[0]` 是不是 CUDA，以及把实际生效的 EP 写进基准报告。

## 高频追问

1. 怎么在代码里断言当前真的在用 GPU？
2. CUDA 13/cu128 混装还有哪些连带问题？
3. 为什么 ORT 选择静默回落而不是抛错？

## 易错点

看到 provider 列表里有 CUDA 就认为在用 GPU；只看总耗时「感觉有点慢」而不看 EP。

## 关联项目

- `YOLO_Road_Detection`：README §6 坑 1（最隐蔽的坑）。

## 来源

- 项目 `docs/deployment/README.md` 与 `docs/data_leakage_report.json`（2026-11）
