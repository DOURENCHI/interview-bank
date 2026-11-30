# WorkBuddy 协作协议（docs/wb_tasks）v2（2026-11-30 用户定稿）

## 分工（v2，取代 v1 的「WorkBuddy 执行」）

- **DSH 会话（本对话）**：提出实现路线 + 执行命令，**全部实现工作由 DSH 完成**；git 唯一操作者。
- **WorkBuddy**：只负责**审阅结果内容、提出修改建议**。
  - 不直接修改仓库内任何文件，不做任何 git 操作（v1 的 `[wb]` 提交制作废）。
  - 唯一可写位置：审阅文档 `docs/wb_tasks/reviews/<任务单文件名>.md`（建议逐条编号，写「建议/理由/涉及文件」；也可以只在聊天里报，由 DSH 落档）。
- **用户**：决策门。**审阅建议经用户同意后才可继续做**（应用建议、回归、push 都算「继续做」）。

## 流程（每张任务单）

1. DSH 出任务单（实现路线 + 可复现命令 + 验收标准 + 红线）→ 本目录。
2. DSH 执行 → 回归全绿 → **本地 commit，不 push** → 结果摘要交 WorkBuddy 审阅。
3. WorkBuddy 审阅 → 写 `docs/wb_tasks/reviews/<单号>.md`（只读其他一切文件）→ DSH 把建议逐条转呈用户。
4. 用户裁决（采纳/驳回/部分采纳）→ DSH 应用被采纳建议 → 回归 → **push** → 单关闭。

## 纪律

- **一单一锁**：任务进行中 WorkBuddy 只读；DSH 不依赖 WorkBuddy 产出才能走完第 2 步。
- git 全部由 DSH 执行；WorkBuddy 未跟踪的审阅文档由 DSH 在 push 时一并提交。
- 红线沿用任务单各自规定；通用红线：不 force push、不删 tracked 文件、不碰 `_cache/`。
- 不碰、不提交的探针文件（别的任务产物）：
  `_works_peek.py`、`tools/probe_aweme.py`、`tools/probe_aweme_login.py`、`tools/grab_mascot_covers.py`、
  `sources/_naidou_probe.json`、`sources/_naidou_transcript.jsonl`、`sources/mascot_transcript.jsonl`、`sources/douyin_works_mascot.json`。

## 背景噪声（属预期，别误报）

- 本地牛客定时采集会周期性产生未提交的 `sources/nowcoder_*` + `content/` 新卡 + `tools/cards/*.cards`；
  远端雷达每日推快照（`radar: 岗位雷达每日快照 …`）。
- `_cache/` 在 .gitignore（登录态/图片），不进仓库。

## 解释器口径

- 带 playwright/rapidocr/faster-whisper 的解释器：
  `C:\Users\DOUDOU\.workbuddy\binaries\python\envs\default\Scripts\python.exe`
- 纯数据处理：`D:\Miniconda\python.exe`（3.14，有 numpy/pandas/lxml/openpyxl）
- 控制台 GBK 崩溃：设 `PYTHONIOENCODING=utf-8`