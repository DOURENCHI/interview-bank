# WorkBuddy 协作协议（docs/wb_tasks）

任务单制：**任务单 = 唯一工作范围依据**（单上写什么做什么，2026-11-30 确认，WorkBuddy 补充条款）。
分工表仅供参考、不构成约束。

## 协议（2026-11-29 立，2026-11-30 修订）

1. **一单一锁**：任务单未验收前，对面（DSH 会话）不动单内文件；WorkBuddy 不动对面正在改的文件。
2. **任务单为准**：范围、文件、验收标准以任务单写明的为准。
3. **git 纪律**：开工 `git pull --rebase`；commit 前缀 `[wb] <任务单文件名>: 说明`；不 force push、不删 tracked 文件、遇冲突停下报告。
4. **[wb] 提交仅本地，不 push**（2026-11-30 修订）：验收通过后由对面 push，保远端与 GitHub Pages 干净。
5. **验收在对面**：WorkBuddy 完工 → 按任务单报告模板汇报 → 对面跑 validate/build/gen_taxonomy/ui_test + diff 复核，全绿才算完。

## 文件约定

- 交付物文件名一律写进任务单。
- 新临时脚本用 `_` 前缀，完工即删（任务单明确要求固化的除外）。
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