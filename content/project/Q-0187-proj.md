---
id: Q-0187
title: 如果只给你 90 秒讲这个 YOLO 项目，你怎么把「越换越慢/越快」讲成一条线？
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
tags: [项目深挖, YOLO, 主线叙事]
appearances: []
branches: [链路与导出:0101-0110, 性能与计时:0102-0103+0182+0186, 踩坑与依赖:0183-0184, 精度与量化:0106-0107+0185, 数据:0181]
---

## 题目

**背景**：road-traffic 道路场景 12 类、YOLO26n、RTX 5060 Laptop 8GB。项目里有 11.70 / 7.10 / 7.94 / 3.22 四个「毫秒数」，面试官会顺着问「到底哪个是真的」。

## 口述答案

> 我按**四段**讲，每段一个数、一个结论：
> ① PyTorch 纯前向 **11.70ms**（同图、预热 30、n=200、每次同步）；
> ② 导 ONNX 后用 ORT 原生跑 **7.10ms**——纯推理快 39%，但端到端只快 15%（12.71 vs 14.96），因为前后处理占了约 2.5ms，**瓶颈从模型挪到了前后处理**；
> ③ 换 C++ 直调 ORT 后纯推理 **3.22ms**、端到端 **7.94ms**——收益一半来自去掉框架封装（同一模型走框架是 12.65ms，裸 session.run 7.10ms，差 5.5ms 全是张量构造与结果包装）；
> ④ 再上 TensorRT FP16 到 **1.86ms**，但 INT8 只有 1.83ms、mAP 还掉 4.41%——**说明这个模型在 640×640 单图下已经是带宽/调度主导，量化省不到瓶颈上**。
> 四个数不是「越换越快」的流水账，每一步都回答「这次瓶颈在哪、下一步该动什么」。

## 讲深一层

| 阶段 | 纯推理 | 端到端 | 这一步真正解决的事 |
|---|---|---|---|
| PyTorch | 11.70 | 14.96 | 基线；口径必须写清（perf_counter 包住调用） |
| ONNX/ORT Python | 7.10 | 12.71 | 图优化 + 算子融合；瓶颈转向前后处理 |
| C++ 直调 ORT | 3.22 | 7.94 | 去封装层（5.5ms）+ 前处理用 OpenCV |
| TensorRT FP16 | 1.86 | — | 引擎级融合；engine 绑显卡，交付给 ONNX 现场生成 |
| TensorRT INT8 | 1.83 | — | 验证后**否决**：快 1.5%–3%、mAP −4.41% |

三个「差点被数骗了」的点：① 15.5ms（cuda.Event）与 11.70ms（perf_counter）**不可相减**；② 拿未 fuse 的 pt 比已 fuse 的导出图，最大差 4.92 → fuse 后 0.907（像素坐标量级，相对误差 1.07e-4）；③ ORT 1.31 是 CUDA 13 构建、本机 cu128，**不报错但静默跑 CPU，慢 10 倍**。

## 高频追问

1. 「端到端只快 15%」如果继续优化，你下一步动哪？——前后处理：OpenCV 解码/缩放、letterbox 免拷贝、NMS 上 GPU 或换 trtexec 的 EfficientNMS。
2. 为什么 INT8 反而不值得？——单图小模型算力不饱和；INT8 收益要在 batch/大分辨率或用满算力的场景才明显，而且这里精度代价不可接受。
3. C++ 那 3.22ms 和 TRT 的 1.86ms 差在哪？——ORT 的 TRT EP 有图切分与 fallback 开销；纯 TRT 省掉这层，但代价是 engine 绑机器、交付变复杂。
4. 这些数怎么保证可信？——同条件（同图/同机/空闲）、预热 30、n=200、每次前后 synchronize，报中位数+p95，并把生效 EP 写进报告。

## 易错点

- 把 11.70 和 15.5 相减得出「快了 25%」——跨口径。
- 只讲模型量化，不提「C++ 去掉封装层」这笔收益。
- 说 INT8「更快所以更好」，忽略 −4.41% mAP 与 1.5% 的噪声级差距。

## 关联项目

- `YOLO_Road_Detection`：`docs/deployment/README.md` §5 性能对比、§6 四个坑、§8.6 TRT、`engine_int8_verify_report.json`。

## 来源

- 项目 `docs/deployment/README.md` 与 `docs/inference_benchmark.json`（2026-10～11 实测）。
