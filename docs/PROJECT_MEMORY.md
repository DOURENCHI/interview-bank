# 面试题库项目记忆（PROJECT_MEMORY）

> 自动生成于 2026-12-04，来源：`docs/collab-log.md` 与仓库现状。用途：让新协作方（DSH / WorkBuddy）在 5 分钟内掌握项目边界与约定。

## 1 这是什么
个人技术面试题库：Markdown 卡片 → `tools/build.py` → 静态站点 `dist/bank.html`，支持按模块/难度/标签筛选、Anki 导出、离线 PWA。当前 **2009 题 / 17 模块**，其中 AI Infra 76 张（Q-91xx–Q-92xx）。

## 2 目录
- `content/<module>/Q-xxxx.md`：卡片源文件（唯一事实来源）
- `tools/`：validate / build / audit / taxonomy / weekly_* / ui_test / run_ui_test
- `dist/`：构建产物（提交进仓库，供 GitHub Pages）
- `docs/`：协作记忆、复核件（`wb_tasks/reviews/`）、行情数据
- `sources/`：牛客/抖音增量快照

## 3 卡片格式
YAML 头（id/title/module/sub/diff/qtype/pri/tags/source_ref）+ 六小节正文：题目 / 口述答案 / 讲深一层 / 高频追问 / 易错点 / 关联项目 + 来源。缺任一小节 `validate.py` 会拦。

## 4 质量门（每次改动必跑）
`validate.py` → `build.py` → `audit.py`；UI 用 `tools/run_ui_test.py`（自动挑带 playwright 的解释器，`OK 全部通过`）。全绿才提交。

## 5 双执行器分工
- DSH：写卡、跑验证、唯一 git 操作者（分支 `agent/*`、本地 commit、用户确认后 push）
- WorkBuddy：复核（只读，写 `docs/wb_tasks/reviews/`），结论「通过 / 要求修改」，修改必须带具体凭据
- 重要决策由用户拍板；复核结论经用户确认后才执行修改

## 6 当前状态（2026-12-04）
- HEAD 已推；AI Infra 模块：68 张核心 + 8 张场景卡，WB 两轮复核 27 条硬伤全修
- 文档 `D:\工程\项目规划\实习\AI Infra\AI Infra与推理部署岗面试题库_v2.docx`（原文件未动）
- 定时：每天 09:30 题库日报（含自动 ui_test）、周一 09:10 AI Infra 周检
- 已知限制：WB 复核在 agent 沙箱内跑会因 EPERM 失败，需在沙箱外执行

## 7 约定
- 中文标点、每卡一句话答案；数字必须可追溯，来源写清版本与日期
- 不编造公司/薪资/日期；不确定标「待核实」
- 提交信息用 `feat/fix/chore(模块): …`
