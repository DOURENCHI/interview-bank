#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""题库体检：一份可重复运行的量化审计。

产出 sources/audit_report.md，回答六个问题（外部评审建议的体检清单）：
  1. 模块 × 优先级 × 难度分布
  2. 内容状态与证据等级分布（真实面经 vs 预测题）
  3. 重复/相似题（dice + 包含率双阈值，与 nc_seed 同一套）
  4. 来源完整性（缺来源、缺核验日期）
  5. 每家公司的真实面经题数 vs 推导命中数
  6. P0 覆盖与近期维护活跃度
"""
from __future__ import annotations
import json, re, sys, collections
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from build import load_questions, MODULE_NAME  # noqa: E402
from textsim import bigrams  # noqa: E402  与采集脚本共用一份

# 证据等级：source_type → S1~S4（外部评审建议的分级，落地为本库既有字段）
EVIDENCE = {
    "official":  "S1 官方文档/JD",
    "upstream":  "S1 官方文档/JD",
    "self_doc":  "S2 本人一手（项目文档）",
    "self_exp":  "S2 本人一手（亲历）",
    "nowcoder":  "S3 社区面经",
    "video":     "S3 社区面经",
    "douyin":    "S3 社区面经",
    "inferred":  "S4 岗位推导预测",
}
REAL_EVIDENCE = ("S2", "S3")


def dup_scan(qs, threshold=0.80):
    """全库两两相似：按「标题+正文纯文本」比对（读程序题标题相同但代码不同，
    只比标题会全量误报——实测 1020 对假阳性）。dice≥0.80 视为可疑重复。
    快速路径（V2.20 提速）：df≥2 bigram 二值矩阵 + 分块 BLAS 矩阵乘得共享计数
    （1792 题 ~0.5s，旧 O(n²) frozenset 版 ~11s），宽松阈值取候选后用同一
    精确公式复核，输出与旧版完全一致；numpy 不可用/异常时回退逐对交集。"""
    def _norm(t):
        # 牛客题干常带「题目来源于XX论坛」前缀，去掉后再比标题，否则同一道题会被算成不同题
        t = re.sub(r"^题目来源于\S*?论坛\s*", "", t or "")
        return re.sub(r"[\s？?（）()：:，,。.、'\"“”‘’…—\-]+", "", t).lower()

    items = []
    skipped_pending = 0
    for q in qs:
        plain = q.get("plain", "") or ""
        # 待补充骨架卡没有真实正文，两两比对只会命中同一套骨架（实测占可疑对的大头）
        if plain.count("待补充") >= 2:
            skipped_pending += 1
            continue
        items.append((q["id"], q["title"], bigrams(_norm(q["title"]) + " " + plain[:600])))
    if skipped_pending:
        print(f"[audit] 跳过待补充骨架卡 {skipped_pending} 张（不参与相似比对）", file=sys.stderr)
    n = len(items)
    cand = None
    try:
        import numpy as np
        # 1) 词表只收 df≥2 的 bigram：单例 bigram 不可能被两题共享，去掉不改变共享计数
        df = collections.Counter()
        for _, _, s in items:
            df.update(s)
        vocab = {g: i for i, g in enumerate(g for g, c in df.items() if c >= 2)}
        if vocab:
            X = np.zeros((n, len(vocab)), dtype=np.float32)
            for i, (_, _, s) in enumerate(items):
                for g in s:
                    j = vocab.get(g)
                    if j is not None:
                        X[i, j] = 1.0
            # 2) 分块 BLAS 矩阵乘：S[i,j] = |set_i ∩ set_j|
            S = np.empty((n, n), dtype=np.float32)
            CH = 256
            for a in range(0, n, CH):
                S[a:a + CH] = X[a:a + CH] @ X.T
            sizes = np.array([len(s) for _, _, s in items], dtype=np.float32)
            # 3) 宽松阈值取候选（float32 舍入留 1e-3 裕量），下面用精确公式复核
            iu, ju = np.triu_indices(n, k=1)
            d = 2.0 * S[iu, ju] / (sizes[iu] + sizes[ju])
            cand = np.where(d >= threshold - 1e-3)[0]
    except Exception:
        print("[audit] numpy 快速路径失败，回退 O(n²) 逐对比对", file=sys.stderr)
        cand = None
    pairs = []
    if cand is None:
        # 回退：O(n²) 逐对 frozenset 交集（慢但正确）
        for i in range(n):
            ida, ta, ba = items[i]
            for j in range(i + 1, n):
                idb, tb, bb = items[j]
                inter = len(ba & bb)
                if not inter:
                    continue
                dice = 2 * inter / (len(ba) + len(bb))
                if dice >= threshold:
                    pairs.append((round(dice, 2), ida, ta, idb, tb))
    else:
        for k in cand:
            i, j = int(iu[k]), int(ju[k])
            ida, ta, ba = items[i]
            idb, tb, bb = items[j]
            inter = len(ba & bb)
            if not inter:
                continue
            dice = 2 * inter / (len(ba) + len(bb))
            if dice >= threshold:
                pairs.append((round(dice, 2), ida, ta, idb, tb))
    pairs.sort(reverse=True)
    return pairs


def main() -> int:
    qs = load_questions()
    L = []
    A = L.append
    A(f"# 题库体检报告（{date.today().isoformat()}）\n")
    A(f"总题数 **{len(qs)}**，生成方式：`python tools/audit.py`（可重复运行）\n")

    # ---- 1. 分布 ----
    A("## 1. 模块 × 优先级分布\n")
    A("| 模块 | P0 | P1 | P2 | 合计 |")
    A("|---|---:|---:|---:|---:|")
    for mod in sorted({q["module"] for q in qs}):
        sub = [q for q in qs if q["module"] == mod]
        c = collections.Counter(q["priority"] for q in sub)
        A(f"| {MODULE_NAME.get(mod, mod)} | {c['P0']} | {c['P1']} | {c['P2']} | {len(sub)} |")
    A("")
    diff = collections.Counter(q["difficulty"] for q in qs)
    A(f"难度分布：1★ {diff.get(1,0)} ｜ 2★ {diff.get(2,0)} ｜ 3★ {diff.get(3,0)} ｜ "
      f"4★ {diff.get(4,0)} ｜ 5★ {diff.get(5,0)}\n")

    # ---- 2. 证据等级 ----
    A("## 2. 证据等级（真实面经 vs 预测题）\n")
    ev = collections.Counter(EVIDENCE.get(q.get("sourceType", "inferred"), "S4 岗位推导预测") for q in qs)
    for k in sorted(ev):
        A(f"- **{k}**：{ev[k]} 道（{ev[k]*100//len(qs)}%）")
    real = sum(v for k, v in ev.items() if k.startswith(REAL_EVIDENCE))
    A(f"\n> 真实一手+社区面经共 **{real} 道**；其余为岗位推导预测题——"
      "网页已提供「隐藏预测题」开关，两者不再混淆。\n")

    # ---- 3. 重复/相似 ----
    A("## 3. 相似/重复题扫描\n")
    pairs = dup_scan(qs)
    A(f"可疑对 **{len(pairs)}** 组（阈值：dice≥0.80，标题+正文前 600 字字符 bigram；"
      "已跳过待补充骨架卡，标题去掉「题目来源于…论坛」前缀）。TOP20：\n")
    A("| 相似度 | 题A | 题B |")
    A("|---|---|---|")
    for s, ia, ta, ib, tb in pairs[:20]:
        A(f"| {s} | `{ia}` {ta[:26]} | `{ib}` {tb[:26]} |")
    A("")

    # ---- 4. 来源完整性 ----
    no_src = [q["id"] for q in qs if not q.get("sourceRef")]
    no_date = [q["id"] for q in qs if not q.get("verifiedAt")]
    A("## 4. 来源完整性\n")
    A(f"- 缺 `source_ref`：**{len(no_src)}** 道" + (f"（{', '.join(no_src[:8])}…）" if no_src else ""))
    A(f"- 缺 `verified_at`：**{len(no_date)}** 道\n")

    # ---- 5. 公司维度 ----
    A("## 5. 公司维度：真实面经题 vs 推导命中\n")
    A("| 公司 | 出现记录（真实） | 按岗位族推导命中 |")
    A("|---|---:|---:|")
    tj = json.loads((ROOT / "companies" / "targets.json").read_text(encoding="utf-8"))
    role_by_key = {r["key"]: r for r in tj["roles"]}
    always = set(tj.get("always", []))
    for c in tj["companies"]:
        app = sum(1 for q in qs
                  if any(a.split("·")[0] == c["name"] for a in (q.get("appearances") or [])))
        hit = 0
        for q in qs:
            if any(a.split("·")[0] == c["name"] for a in (q.get("appearances") or [])):
                hit += 1
                continue
            if q["module"] in always:
                continue
            if q["sub"] in (c.get("extra") or []):
                hit += 1
                continue
            if any(q["module"] in role_by_key[rk].get("mods", [])
                   or q["sub"] in role_by_key[rk].get("subs", [])
                   for rk in c.get("roles", [])):
                hit += 1
        mark = "（核心）" if c.get("tier") == "core" else ""
        A(f"| {c['name']}{mark} | {app} | {hit} |")
    A("")

    # ---- 6. P0 与维护活跃度 ----
    A("## 6. P0 覆盖与维护活跃度\n")
    p0 = [q for q in qs if q["priority"] == "P0"]
    A(f"- P0 共 **{len(p0)}** 道，占 {len(p0)*100//len(qs)}%")
    core_p0 = [q for q in p0 if q["module"] in
               ("project", "cpp", "linux", "algo")]
    A(f"- 其中「项目+C+++Linux+算法」四块核心 **{len(core_p0)}** 道"
      f"（实习笔试+一面主战场）")
    bydate = collections.Counter((q.get("verifiedAt") or "?")[:10] for q in qs)
    A("- 最近核验日期分布：" + "，".join(f"{k}×{v}" for k, v in
                                       sorted(bydate.items(), reverse=True)[:5]))

    out = ROOT / "sources" / "audit_report.md"
    # 人工复核附录不属于自动重算结果：旧报告里的「## 附：」段落原样带回，避免被覆盖丢失
    appendix = ""
    if out.exists():
        prev = out.read_text(encoding="utf-8")
        if "## 附：" in prev:
            appendix = "\n" + prev[prev.index("## 附："):].rstrip() + "\n"
    out.write_text("\n".join(L) + "\n" + appendix, encoding="utf-8")
    print(f"体检报告已生成：{out}")
    print(f"  题数 {len(qs)} | 可疑重复对 {len(pairs)} | 缺来源 {len(no_src)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
