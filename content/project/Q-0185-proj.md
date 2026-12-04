---
id: Q-0185
title: INT8 量化后精度掉多少？为什么纯推理只快了 1.5%–3%？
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
tags: [项目深挖, YOLO, INT8]
appearances: []
---

## 题目

INT8 量化后精度掉多少？为什么纯推理只快了 1.5%–3%？

## 口述答案

精度上 **mAP 掉 4.41%**（这是不可接受的量级，需要重新标定或只对部分层量化）；速度上纯推理 **INT8 1.83/1.91ms vs FP16 1.86/1.94ms**，只快 1.5%–3%。原因是这个模型在 640×640 单图下已经是显存带宽/调度开销主导，算力不是瓶颈——量化省的是算力，省不到瓶颈上就没收益。

## 讲深一层

验证报告里还有两条硬事实：**IO 完全一致**（`images [1,3,640,640] FLOAT` → `output0 [1,16,8400] FLOAT`），所以精度差异来自量化本身而不是接口；量化覆盖率报告里层信息缺失，无法给出「卷积 INT8 占比」——这个缺口要如实说，不能编。

## 高频追问

1. 4.41% 的 mAP 掉在哪几类上？
2. 什么场景下 INT8 才值得做？
3. 部分量化（只量化某几层）怎么选？

## 易错点

只说「INT8 更快」不说精度代价；把 FP16 和 INT8 的速度差当成量化收益（这里差距小于测量噪声）。

## 关联项目

- `YOLO_Road_Detection`：`engine_int8_verify_report.json` 与 export/verify 报告（2026-11-20）。

## 来源

- 项目 `docs/deployment/README.md` 与 `docs/data_leakage_report.json`（2026-11）
