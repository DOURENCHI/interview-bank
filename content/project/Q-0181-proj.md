---
id: Q-0181
title: 训练/验证/测试集怎么证明没泄漏？「完全一样」和「看着像」是两件事吗？
module: project
sub: YOLO 部署
priority: P0
difficulty: 3
roles: [系统工程, 感知]
companies: []
qtype: project
status: answered
source_type: self_doc
source_ref: 方向与规划/项目/YOLO_Road_Detection/docs/deployment/README.md
verified_at: 2026-12-04
tags: [项目深挖, YOLO, 数据泄漏]
appearances: []
---

## 题目

训练/验证/测试集怎么证明没泄漏？「完全一样」和「看着像」是两件事吗？

## 口述答案

跑了一次专门的泄漏检查：**494 张 train / 187 valid / 133 test**，先按**内容哈希**查「完全一样」——划分内与跨划分都是 0；再按 **dhash 感知哈希**查「画面近似」，跨划分最小距离 **15**（阈值 5 才判泄漏），也全过。

## 讲深一层

| 检查 | 判据 | 结果 |
|---|---|---|
| 字节完全相同 | 哈希一致 | 跨划分 0 对 |
| 画面近似 | dhash 距离 ≤5 | 最小 15，0 对 |

只查哈希不够：同一条路换个曝光/裁剪就是两张不同哈希的图，dhash 才能抓「同一个场景换了个角度」。测试集参与调参就是泄漏，所以这检查要在跑指标之前做。

## 高频追问

1. dhash 阈值 5 是怎么定的？
2. 视频抽帧的话，相邻帧算不算泄漏？
3. 发现泄漏了该怎么处理，重划分还是删图？

## 易错点

只说「我 random_split 了所以没问题」——随机划分恰恰最容易把同场景图分到两边；把哈希检查和感知哈希混着讲。

## 关联项目

- `YOLO_Road_Detection`：数据泄漏报告 `docs/data_leakage_report.json`。

## 来源

- 项目 `docs/deployment/README.md` 与 `docs/data_leakage_report.json`（2026-11）
