---
id: Q-0184
title: Python 里 ORT 找不到 cuBLAS/cuDNN，为什么？怎么修？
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
tags: [项目深挖, YOLO, dll]
appearances: []
---

## 题目

Python 里 ORT 找不到 cuBLAS/cuDNN，为什么？怎么修？

## 口述答案

dll 不在系统 PATH 上，它们躺在 **torch 的 `lib` 目录**里。修法是创建 Session 前注册目录：`os.add_dll_directory(str(Path(torch.__file__).parent / "lib"))`。脚本里的 `register_cuda_dlls()` 干的就是这件事，并把实际生效的 EP 记进报告。

## 讲深一层

Windows 的 dll 搜索顺序里，Python 进程的「已添加目录」优先于 PATH；`add_dll_directory` 是进程级、必须在 dlopen 之前调用，所以要在建 Session 之前执行。

分发到 C++ 时同理，只是换成 `collect_dlls.py` 把依赖收进 dist。

## 高频追问

1. 为什么 pip 装 torch 后这些 dll 不自动进 PATH？
2. 打包分发给别人时怎么保证不缺 dll？
3. 同样的问题在 Linux 上表现是什么？

## 易错点

把 dll 拷到 System32 或改全局 PATH（能跑但污染环境、换机器又坏）；在 Session 创建之后才注册目录。

## 关联项目

- `YOLO_Road_Detection`：README §6 坑 2 与 `scripts/11`/`12` 的 `register_cuda_dlls()`。

## 来源

- 项目 `docs/deployment/README.md` 与 `docs/data_leakage_report.json`（2026-11）
