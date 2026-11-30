# 任务单：b1 八篇核心公司面经补批（2026-11-30）

> **v2 分工（2026-11-30）**：本单由 **DSH 会话执行**（抽取/OCR/甄别/写卡/挂载/回归/本地 commit）；
> **WorkBuddy 只走审阅环节**（结果交它审阅 → 建议写 `reviews/2026-11-30-b1-core8-backfill.md` →
> DSH 转呈用户 → 用户同意后 DSH 应用并 push）。流程详见 `README.md`。
>
> **状态（2026-11-30）：✅ 已关闭** — WorkBuddy 审阅（reviews/2026-11-30-b1-core8-backfill.md）→
> 用户裁决「照办」→ 5 条修正全部执行（空行统一 2 / 蔚来轮次按原文显式章节复核确认 / 3 卡 roles 补
> [嵌入式软件工程师] / 拆 commit / 回归全绿含 ui_test 81 断言 OK）→
> commit `39c00c3`（出现记录表全库规范化）+ `f1da76b`（b1 入库，含审阅件与报告）→ 已 push。详情见执行报告。

## 背景

题库 P1 缺口=核心公司真实面经为零（蔚来/小米/地平线/海康/华为/汇川/联发科/寒武纪 目前 0 题）。
b1（秋招博主）有 8 篇 2026-07~09 的核心公司面经图文，上周周检识别为「历史遗漏」最高价值子集。
本单=把这 8 篇按流水线入库。

## 范围（只允许动这些文件）

- 新建：`sources/douyin_works_b1_backfill.json`、`sources/douyin_ocr_b1_backfill.jsonl`、
  `sources/douyin_candidates_b1_backfill.json`、`content/<模块>/Q-xxxx.md`（新卡）、
  已有卡的「出现记录」挂载（挂载行+frontmatter appearances）
- 只读参考：`sources/douyin_works_b1_delta.json`、`tools/douyin_ocr.py`、`tools/douyin_seed.py`、
  `tools/validate.py`（号段）、`content/hardware/Q-6166.md` 与 `content/cpp/Q-0814.md`（卡模板）、
  `content/hardware/Q-4571.md`（出现记录格式样板）、`docs/douyin_pipeline.md`（流水线文档）

## 8 篇作品（从 sources/douyin_works_b1_delta.json 里按 aweme_id 过滤出来）

| aweme_id | 日期 | 公司 | 内容 |
|---|---|---|---|
| 7667518722971047411 | 2026-07-28 | 蔚来 | 车载嵌入式三面（C/Linux/RTOS 连环追问） |
| 7668219463276040650 | 2026-07-30 | 小米 | 消费电子嵌入式（南京）一面 C 底层+项目+手撕 |
| 7677031275086512115 | 2026-08-23 | 地平线 | Linux 嵌入式纯底层深挖（芯片厂） |
| 7677918086763682734 | 2026-08-25 | 海康 | 嵌入式校招，项目深挖两轮技术面 |
| 7679404664497369970 | 2026-08-29 | 华为 | 嵌入式软件三面，只考工程实力 |
| 7680879881870583881 | 2026-09-02 | 汇川 | 嵌入式三面（工控/新能源） |
| 7683110297435134538 | 2026-09-08 | 联发科 | 嵌入式软件三面连环追问 |
| 7683859157669755622 | 2026-09-10 | 寒武纪 | 端侧 AI 25-45K 一面（LLM 优化方向） |

作品 URL 格式：`https://www.douyin.com/note/<aweme_id>`

## 执行步骤（可复现）

设 `PY="C:\Users\DOUDOU\.workbuddy\binaries\python\envs\default\Scripts\python.exe"`，工作目录=仓库根。

1. **抽 8 篇**：读 `sources/douyin_works_b1_delta.json`，按上表 8 个 aweme_id 过滤，
   字段原样写入 `sources/douyin_works_b1_backfill.json`（结构照抄 delta 文件）。
2. **OCR**：`$PY tools/douyin_ocr.py --works sources/douyin_works_b1_backfill.json --out sources/douyin_ocr_b1_backfill.jsonl`
   要求 8/8 成功、0 低置信页；有低置信页→记录页码进报告（不中断）。
   若下载图报「需要登录」类错误→**停下报告**，不要自行处理。
3. **切题判重**：`$PY tools/douyin_seed.py --ocr sources/douyin_ocr_b1_backfill.jsonl --out sources/douyin_candidates_b1_backfill.json --dry`
   （三层判重：包含≥6字 / dice≥0.62 / 主题交集标记；候选带「近似题号+相似度」。）
4. **甄别+处置**（逐条过候选清单）：
   - 判重/疑似同主题 → **挂出现记录**，不重复建卡：
     - 目标卡若无 `## 出现记录` 节，按 Q-4571 样板新建（表头 `| 日期 | 公司 | 岗位 | 轮次 | 来源 | 可信度 |`）；
     - 行格式：`| 2026-07-28 发布 | 蔚来 | 车载嵌入式 | 三面 | [抖音图文](https://www.douyin.com/note/7667518722971047411) | 社区经验 |`
       （公司用真实公司名——这是真实面经，可进雷达公司视图，区别于教学图文的「抖音教学bN」；
       岗位/轮次按笔记内容写，写不准就写「嵌入式」「未注明」）；
     - frontmatter `appearances` 追加「公司·岗位」，已有同值不重复。
   - 真新题（无对应卡）→ **写新卡**：
     - 模块按技术域（hardware/cpp/deploy/algo/backend/…）；号段=该模块现有最大 ID+1
       （号段规则见 tools/validate.py 的 ID_BASE/ID_EXTRA_BASES；linux 模块已退役拆入 cpp+hardware）；
     - frontmatter 与正文结构照抄 `content/hardware/Q-6166.md`（先读一张再写）：
       必含 id/title/module/priority/status:answered/difficulty/source_type:douyin/source_ref/verified_at(当天)；
       priority 按用户目标公司给（蔚来/地平线/大疆系=P0 参考，其余 P1，拿不准 P1）；
     - 答案按笔记内容写，**不编造**笔记里没有的细节；笔记只有题面没答案→按该方向写标准答案并在
       「来源」节注明「题面来自 b1 面经，答案为整理补充」。
   - 非技术内容（HR 问/投递信息/薪资数字）→ 不入库，报告里列出。
5. **回归**：
   `D:\Miniconda\python.exe tools/validate.py`、`D:\Miniconda\python.exe tools/build.py`、
   `D:\Miniconda\python.exe tools/gen_taxonomy.py` 全绿，输出粘进报告。
   （ui_test 由对面验收时跑，你不用跑。）
6. **收工**：`git add` 只加本单范围内的文件 → DSH `git commit`
   （`feat: b1 八篇核心公司面经入库（2026-11-30-b1-core8-backfill）`）→ **不 push**（待审阅）。

## 红线

- 不碰：`dist/`、`tools/build.py`、`tools/validate.py`、`tools/job_radar.py`、`companies/`、
  `sources/douyin_works*.json`（基线）、`docs/`（本单除外）、上方 README 列出的探针文件。
- 不删 tracked 文件、不 force push、**不 push**。
- 不改 `douyin_ocr.py`/`douyin_seed.py`（发现 bug 停下报告）。
- 不重新枚举博主（8 篇已从 delta 取出，别动枚举/登录态）。

## DoD（报告模板，完工贴聊天）

```
b1 core8 完成（DSH 执行）
OCR: 8/8（低置信页：无）
候选: 真新 X / 判重 Y / 疑似同主题 Z
新卡: Q-xxxx 标题（模块）× N
挂载: Q-xxxx ← 公司·轮次 × M 行
跳过: k（原因）
回归: validate ✅ / build ✅ NNNN 题 / gen_taxonomy ✅
commit: <hash>（本地未 push）
```

## 验收（v2 流程）

DSH 执行完 + 本地全绿 → 结果交 WorkBuddy 审阅（`reviews/2026-11-30-b1-core8-backfill.md`）→
DSH 把建议逐条转呈用户 → 用户裁决 → DSH 应用被采纳建议 + ui_test → DSH push 并向用户汇报。