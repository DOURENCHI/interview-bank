#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
牛客 C++ 专项题采集（本机私有，输出不进公开仓库）。

原理（2026-12 实测）：登录态下
  1. POST gw-c/api/sparta/common-practice/request-make-paper-pc 生成一张 5 题试卷
  2. POST gw-c/api/sparta/test/finish 交卷
  3. POST gw-c/api/sparta/test/report {testId, paperId} 拿题干/选项/正确答案/解析

用法：
  python tools/nc_collect.py --state _scratch/nc_state.json --out _scratch/nc_cpp_q.jsonl \
      --max 500 --sleep 2.2 --stall 25

登录态怎么来：本机 Edge 已登录牛客时，用 Playwright 打开一次
  launch_persistent_context(channel="msedge", user_data_dir=<复制出来的 Edge 配置>)
再 ctx.storage_state(path=...) 存下来（见 _scratch/nc_login.py 的做法）。

注意：会把「答题记录」写进自己账号的历史里（每张卷一题，5 题/卷），介意就别跑；
不要并发、不要低于 1.5s/卷，牛客有风控（21:20 左右触发过一次答题冻结）。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

MAKE = "https://gw-c.nowcoder.com/api/sparta/common-practice/request-make-paper-pc"
FINISH = "https://gw-c.nowcoder.com/api/sparta/test/finish"
REPORT = "https://gw-c.nowcoder.com/api/sparta/test/report"
HDR = {"content-type": "application/json",
       "referer": "https://www.nowcoder.com/exam/intelligent?questionJobId=10&tagId=21003"}
ITEM_ID = "569"          # 牛客 C++ 专项（getPCIntelligentList 里的 item.id）
JOB_ID = 3               # 通信/硬件（该试卷接口用 3，不是 10）
CLASSIFY = "通信/硬件"


def norm(q: dict) -> dict | None:
    qid = q.get("questionId") or q.get("id")
    if not qid:
        return None
    opts = q.get("answers") or q.get("chooseAnswer") or []
    return {
        "qid": qid,
        "type": q.get("type"),
        "title": q.get("title") or q.get("content"),
        "content": q.get("content"),
        "options": [{"text": o.get("content"), "correct": (o.get("type") == 1)} for o in opts],
        "referenceAnswer": q.get("referenceAnswer") or "",
        "analysis": q.get("analysis") or "",
        "tags": [t.get("name") for t in (q.get("knowledgeTags") or [])],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default="_scratch/nc_state.json", help="Playwright storage_state")
    ap.add_argument("--out", default="_scratch/nc_cpp_q.jsonl")
    ap.add_argument("--log", default="_scratch/nc_cpp_collect.log")
    ap.add_argument("--max", type=int, default=500, help="最多生成多少张试卷")
    ap.add_argument("--sleep", type=float, default=2.2, help="每张卷间隔秒数（≥1.5）")
    ap.add_argument("--stall", type=int, default=25, help="连续多少张无新题就停")
    a = ap.parse_args()

    out, logp = Path(a.out), Path(a.log)
    seen: set[str] = set()
    if out.exists():
        for line in out.open(encoding="utf-8"):
            try:
                seen.add(str(json.loads(line)["qid"]))
            except Exception:
                pass

    def log(msg: str) -> None:
        line = time.strftime("%H:%M:%S ") + msg
        print(line, flush=True)
        with logp.open("a", encoding="utf-8") as f:
            f.write(line + "\n")

    stall = 0
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)
        ctx = b.new_context(storage_state=a.state)
        req = ctx.request
        for i in range(a.max):
            try:
                body = {"tagIdSets": [ITEM_ID], "classifyName": CLASSIFY,
                        "pageType": "intelligent_page", "questionJobId": JOB_ID}
                d = req.post(MAKE, data=json.dumps(body), headers=HDR).json()["data"]
                tid, pid = d["testId"], d["paperId"]
                req.post(FINISH, data=json.dumps({"testId": tid, "elapseTime": 2000}), headers=HDR)
                rep = req.post(REPORT, data=json.dumps({"testId": tid, "paperId": pid}),
                               headers=HDR).json()
                qs = ((rep.get("data") or {}).get("doneQuestionDetails")) or []
                added = 0
                with out.open("a", encoding="utf-8") as f:
                    for q in qs:
                        n = norm(q)
                        if not n or str(n["qid"]) in seen:
                            continue
                        seen.add(str(n["qid"]))
                        added += 1
                        f.write(json.dumps(n, ensure_ascii=False) + "\n")
                stall = stall + 1 if added == 0 else 0
                if i % 10 == 0:
                    log(f"paper#{i} tid={tid} qs={len(qs)} new={added} unseen={len(seen)} stall={stall}")
                if stall >= a.stall:
                    log(f"STALL 连续 {stall} 张无新题，停止（unseen={len(seen)}）")
                    break
            except Exception as e:  # 网络/风控/接口变动都当一次失败，不中断
                log("ERR " + repr(e)[:160])
                stall = 0
            time.sleep(a.sleep)
        ctx.close()
        b.close()

    idx = out.with_name("nc_cpp_idx.json")
    idx.write_text(json.dumps(sorted(seen), ensure_ascii=False), encoding="utf-8")
    log(f"DONE unseen={len(seen)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
