# 协作记忆 · 技术面试题库（面试题库）

> 双执行器共享的记忆文件。**每次重要决定都要追加**，数字要有出处。
> 本文件是 DSH（我）与 WorkBuddy 的公共交接面，不是 changelog。

## 1 项目是什么

- 目录：`D:\工程\面试题库`（DSH 会话 id `session-8e491318-a6ec-4ee1-af0d-1a381256e325`，标题「技术面试题库GitHub建设方案」）
- 产品：个人技术面试题库网站（单文件 `bank.html` + `dist/`），支持离线/手机/双击打开
- 数据源：`content/<module>/Q-XXXX.md` 每卡一个 markdown（**md 是唯一真源**，`build.py` 生成 `bank-data.js`/`bank.html`）
- 规模：截至 2026-11-30 共 **1892 张卡**，16 个模块，`validate.py` 0 错误
- 远端：`github.com/849879772/recruitops-agent`（另有题库站点 Pages 流程，见仓库 README）

## 2 双执行器分工（协议 v2）

| 角色 | 能做什么 | 不能做什么 |
|---|---|---|
| **DSH（我）** | 写卡、改脚本、跑 validate/build/ui_test、`git commit`、**唯一 push 者** | 未经用户裁决不 push、不自改审阅结论 |
| **WorkBuddy** | 只审阅：读 commit/报告，把意见写进 `docs/wb_tasks/reviews/<单号>.md` | 不改仓库其它文件、不做 git 操作 |
| **用户** | 裁决（通过/打回/改口径）、定优先级 | —— |

流程：DSH 执行到本地 commit → 出执行报告 → 用户转给 WB 审 → WB 写审阅件 → 用户裁决 → DSH 跑 ui_test + push + 关单。

## 3 当前状态（2026-12-01）

- 最近 6 个 commit（新→旧）：`bcd45fc` 牛客面经周增量 / `b68219b` b3/b4 单关闭 / `6a75a76` b3/b4 补批（21 新卡 + 63 挂载 + prose_mine 降噪）/ `2f74bda` 岗位雷达每日快照 11-30 / `0afba01` dist 重建 / `ff76e9a` b5b10 单关闭
- 进行中任务单：`docs/wb_tasks/2026-11-30-sweep-b7b8b10b9b2.md`（b7/b8/b9/b10/b2 扫描补批）
- 工作区有 **40 个未跟踪文件**（`_asr_b6.log`、`_b6vids.py`、`_covb6*.py`、`_cover_*`、`_ocr_sweep.log`、`_precheck.py` 等一次性排障脚本）→ 待决定：删除 / 移入 `_scratch/` / 忽略
- 审阅件目录：`docs/wb_tasks/reviews/`（已有 b1、b3b4、b5b10 三份）
- 2026-12-01 用户在项目群（oc_13beaaf568c5adc5860cb59289d2c09e）说「这个题库你两共同维护」→ 确认协议 v2 分工不变，无新增任务（DSH 记）
- 2026-12-01 用户裁决（卡 128）：未跟踪一次性文件 → 选「同意：移 `_scratch/` 加忽略」。进展：`_scratch/` 已建（含 README）；下划线文件全量盘点：根目录 20、`sources/` 4、`tools/cards/` 21、`_cache/` 22（已被忽略）；`_config.yml` 是 Pages 配置**不移动**。未完成：移动文件 + `.gitignore` 追加 `_scratch/`——会话命令执行被 Windows 文件权限挡（pwsh grantWrite 失败，两轮同样错误），且 `.gitignore` 非 UTF-8 不能用文件工具盲改；待本人切「完全权限」后以 `git status` 清单为准移动并本地提交（DSH 记）
- 2026-12-01 卡 130 用户选「已切完全权限，继续搬」，但会话命令执行仍报同一权限错误，单次更宽权限的修复请求也被拒；移动与 `.gitignore` 追加**仍未执行**，`_scratch/`、README、全量清单已就绪，恢复后即可搬（DSH 记）
- 2026-12-01 卡 132 用户选「再授权一次，弹窗点允许」，修复请求**再次被自动拒**（审批口是会话策略关闭的，本人未见弹窗）→ 按规程停手，不再重试同一条命令。剩余路：①文件资源管理器手动给 `D:\工程\面试题库` 当前用户「完全控制」（含子目录）；②或打开本会话审批后最后重试一次修复脚本。权限一通即按 `git status` 清单搬文件 + 追加 `.gitignore` + 本地 commit（DSH 记）
- 2026-12-01 21:50 DSH 执行完毕（卡 128/130/132 的遗留）：D:\工程\面试题库 递归授权（6405 文件 0 失败）；根目录 20 个一次性文件 + sources 4 个 + tools 3 个探针脚本 → _scratch/；.gitignore 追加 _scratch/、.autoloop/；本地提交 2bfebb8（**未 push**）。工作区已干净（git status 0 行）。WB 下一轮只需出审阅件，不必再搬家。
- 2026-12-01 卡 134 后 DSH 复核归档结果：`git status` 干净，`main` 领先 `origin/main` 2 个提交（`2bfebb8` 18 个文件、`71411d1` 记录），**未 push**；`tools/validate.py` 以 UTF-8 输出重跑**全部通过**（exit=0，1892 卡，92 条提醒不阻塞）；被移的 tools 3 个 probe 脚本符合 `docs/wb_tasks/README.md`「探针文件永不提交」口径；误入 `_scratch/` 的 `_config.yml` 重复件经哈希比对（与根目录正式文件一致）后清除，根目录原件完好。下一步：WB 审阅 + 用户裁决后跑 ui_test 再 push（DSH 记）
- 2026-12-01 卡 140 用户选「转 WB 审阅」；当晚 `reviews/` 尚无针对归档提交的审阅件（只有 b1、b3b4、b5b10 三份旧件），DSH 已发 `review.p237077.code` 交复核，并约 **2026-12-02 10:00 复查** `docs/wb_tasks/reviews/` 新件；出来后按必改/建议/疑问处理，用户裁决通过才跑 ui_test + push（DSH 记）
- 2026-12-02 10:00 定时复查：`docs/wb_tasks/reviews/` 仍无针对 `2bfebb8` 的审阅件，仓库无新动静（ahead 4 未 push）；按约改约 **当天 17:00** 再查；用户可随时在群里 @ WorkBuddy 催审（DSH 记）
- 2026-12-02 10:08 用户在群里对卡 153「深况已给，往哪走？」答复「**选A**」＝ DSH 先把 ui_test 提前跑好备用；流程口径不变——WB 针对归档提交 `2bfebb8` 的审阅件出来、用户裁决通过后才 push（WB 记，依据：群消息原文 + `.autoloop/context.json` 卡 153 选项）
- 2026-12-02 上午（选 A 后随即）WB 文档岗按文件复核现状：`docs/wb_tasks/reviews/` 仍只有 b1 / b3b4 / b5b10 三份旧件，**针对 `2bfebb8` 的审阅件未出**；`main`（`16d563b`）领先 `origin/main`（`bcd45fc`）**5 个提交**（`2bfebb8`→`71411d1`→`5aa805c`→`1ad6bd8`→`16d563b`），全部未 push；DSH 最新一笔为 `16d563b`「记录 12-02 上午复查（审阅件未出，改约 17:00）」。WB 本轮只追加本条记录，未 commit（在 `agent/wb-20261202-020319` 分支工作区）（WB 记，依据：.git refs/reflog + reviews/ 目录清单）
- 2026-12-02 10:30 DSH 执行卡 153 选 A 的结果：**ui_test 本会话跑不成**——本会话沙箱拒绝进程打开命名管道（探针 `_scratch/probe_np.py` 证实：建管道成功、打开即 WinError 5 拒绝访问），playwright 驱动依赖该通道，ui_test/rep_test 均起不来；workbuddy python（带 playwright）同样被挡，装 playwright 无济于事。与 12-01 文件 ACL 是两回事，出路只有：本人终端跑，或有审批口的会话。替代回归已跑：`validate.py` ✅ exit=0、`radar_test.py` 36/36 ✅；`dist/` 与 HEAD 同步（最新内容提交 `bcd45fc` 已含重建，其后无 content/cards 改动）。ui_test 最近一次全绿基线是 11-30 b1 单（81 断言），其后 4 批数据更新（b5b10/b3b4/雷达快照/牛客周增量）未跑过 → push 前必须补跑（DSH 记）

## 4 设计决策（为什么这样做）

1. **md 一卡一文件**，不用 JSON 大数组：可逐题 diff、可 review、可回滚；外部建议「数据抽成 questions/*.json」是对现状的误解（会降低粒度），不采纳。
2. **单文件 HTML 保留**：离线、手机、双击即用的优势大于工程化收益；不迁 Vue/Vite。
3. **采纳的建议**：证据等级（S1–S4）、出现记录结构化、验证状态与出现分离、抽查/闭卷自测、GitHub Actions 质检、审计报告。
4. **写卡纪律**：数字/事实必须来自素材，不许编造；`source_ref` 精确到视频/帖子；答案口径要标注「转述 vs 整理标准答案」。

## 5 群与中台接线

- 飞书项目群：`面试题库 · 项目群`，chat_id `oc_13beaaf568c5adc5860cb59289d2c09e`（成员：你 + app1 DEEPSEEK + app2 WorkBuddy）
- 中台规则（`rules.json`，`group="面试题库"`，`parallel=2`）：`项目·面试题库`、`代码复核·面试题库`、`代码定夺·面试题库`、`文档·面试题库`、`文档复核·面试题库`、`文档定夺·面试题库`
- 群消息 → 中台 → `项目·面试题库`（glm-5.3-flash，可 edit）；复核结论走 `review.<slug>.*` 事件回派
- **自动化统一**：所有定时任务由中台调度，WB 不再自建 timer（WB 侧原来的「岗位雷达每日快照」「牛客周增量」改为由中台定时触发，结果出卡到本群）

## 6 待办 / 待裁决

- [x] 40 个未跟踪文件怎么处理 → 已定移 `_scratch/` + `.gitignore`（2026-12-01 卡 128；移动待命令恢复，见 §3）
- [ ] b7/b8/b9/b10/b2 扫描单是否继续由 DSH 执行
- [ ] 岗位雷达、牛客周增量两条定时任务的执行方（DSH 抓 / WB 抓 / 各自抓一半）
- [ ] 网站 Pages 发布是否每次 push 自动触发
- [ ] 审阅件 `reviews/` 是否纳入版本管理（当前已入库）

## 7 给 WorkBuddy 的交接要点

- 你的审阅结论请写成 `docs/wb_tasks/reviews/<YYYY-MM-DD-单号>.md`，分「必改 / 建议 / 疑问」三档
- 不要直接改 `content/`、`scripts/`、`dist/`；需要改就写进审阅件，由 DSH 执行
- 素材来源与数字请核对 `docs/wb_tasks/*-report.md` 里的清单，发现编造直接标「必改」

## 8 自动化总表（统一到中台调度，2026-12-01 定）

> 原则：**所有定时任务由中台（agent-autoloop，规则名见下）调度，WB 侧不再自建 timer**；结果一律出卡到本群，谁执行见「执行方」。

| 任务 | 时间 | 执行方 | 现状 |
|---|---|---|---|
| 题库日报 | 每日 09:30 | 中台 chat（glm-5.3-flash） | 已建规则「题库日报」 |
| 岗位雷达早报 | 每日 09:35 | 中台 chat 播报（扫描仍由 GitHub Actions adar.yml 每日 09:30 跑） | 已建规则「岗位雷达早报」 |
| 周一增量提醒 | 每周一 09:05 | 中台 chat 出提醒卡 | 已建规则「周一增量提醒」 |
| 扫尾补批（b7/b8/b9/b10/b2） | 手动 | DSH 题库会话 | OCR 已 100% 跑完（b7 39 / b8 11 / b10 36 / b9 2 / b2 9，ALL_DONE），剩判重+写卡+挂载 |
| 审阅 | 随单 | WorkBuddy | 写 docs/wb_tasks/reviews/ |

- 群消息随时可以插话：群里 @ 或直接说事，中台按 项目·面试题库 派给 chat。
- **WB 侧要停掉的**：岗位雷达 timer、牛客周增量 timer（改由中台提醒/触发）。
- 中台规则共 30 条，check = 规则没问题。
