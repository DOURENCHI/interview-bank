# -*- coding: utf-8 -*-
"""把 diff 出的新作品按日期分桶：本周新增(>=11-15) / 历史遗漏(<11-15) / 无日期。"""
import json, datetime
from pathlib import Path

ROOT = Path(r"D:\工程\面试题库")
pairs = [("b1","douyin_works.json"),("b2","douyin_works_b2.json"),("b3","douyin_works_b3.json"),
         ("b4","douyin_works_b4.json"),("b5","douyin_works_b5.json"),("b6","douyin_works_b6.json"),
         ("b7","douyin_works_b7.json"),("b8","douyin_works_b8.json"),("b9","douyin_works_b9.json"),
         ("b10","douyin_works_b10.json"),("b11","douyin_works_b11.json")]
CUTOFF = datetime.datetime(2026,11,15)

def load(p):
    d = json.loads(p.read_text(encoding="utf-8"))
    return d.get("works", []) if isinstance(d, dict) else d

def dt_of(w):
    # 优先 create_time（epoch 秒或 ms），其次 date
    ct = w.get("create_time")
    if ct:
        try:
            ct = int(ct)
            if ct > 1e12: ct /= 1000
            return datetime.datetime.fromtimestamp(ct)
        except Exception:
            pass
    d = w.get("date")
    if d:
        try:
            return datetime.datetime.strptime(str(d)[:10], "%Y-%m-%d")
        except Exception:
            pass
    return None

tot_new=tot_back=tot_und=0
for bid, oldname in pairs:
    old = load(ROOT/"sources"/oldname)
    new = load(ROOT/f"sources/douyin_works_{bid}_new.json")
    old_ids = {w.get("aweme_id") or w.get("id") for w in old}
    delta = [w for w in new if (w.get("aweme_id") or w.get("id")) not in old_ids]
    wk, back, und = [], [], []
    for w in delta:
        d = dt_of(w)
        (wk if (d and d>=CUTOFF) else back if d else und).append(w)
    tot_new+=len(wk); tot_back+=len(back); tot_und+=len(und)
    print(f"[{bid}] 新增(>=11-15)={len(wk)}  历史遗漏={len(back)}  无日期={len(und)}", flush=True)
    for w in sorted(wk, key=lambda x: dt_of(x)):
        t = w.get("type") or "?"
        print(f"    WK {t:5} {dt_of(w):%m-%d} {(w.get('desc') or '')[:40]}", flush=True)
print(f"\n合计: 本周新增 {tot_new} | 历史遗漏 {tot_back} | 无日期 {tot_und}", flush=True)