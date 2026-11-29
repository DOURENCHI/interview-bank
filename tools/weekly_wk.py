# -*- coding: utf-8 -*-
"""本周文件 = 不在旧文件 且 日期>=11-15。"""
import json, datetime
from pathlib import Path

ROOT = Path(r"D:\工程\面试题库")
CUTOFF = datetime.datetime(2026,11,15)
targets = [("b2","douyin_works_b2.json"),("b3","douyin_works_b3.json"),("b6","douyin_works_b6.json"),
           ("b8","douyin_works_b8.json"),("b10","douyin_works_b10.json"),("b11","douyin_works_b11.json")]

def load(p):
    d = json.loads(p.read_text(encoding="utf-8"))
    return d if isinstance(d, dict) else {"works": d}

def dt_of(w):
    ct = w.get("create_time")
    if ct:
        try:
            ct = int(ct)
            if ct > 1e12: ct /= 1000
            return datetime.datetime.fromtimestamp(ct)
        except Exception: pass
    d = w.get("date")
    if d:
        try: return datetime.datetime.strptime(str(d)[:10], "%Y-%m-%d")
        except Exception: pass
    return None

for bid, oldname in targets:
    old = load(ROOT/"sources"/oldname)
    newf = load(ROOT/f"sources/douyin_works_{bid}_new.json")
    old_ids = {w.get("aweme_id") or w.get("id") for w in old.get("works", [])}
    wk = [w for w in newf["works"]
          if (w.get("aweme_id") or w.get("id")) not in old_ids
          and (d := dt_of(w)) and d >= CUTOFF]
    out = ROOT/f"sources/douyin_works_{bid}_wk.json"
    out.write_text(json.dumps({"profile_url": newf.get("profile_url",""), "works": wk}, ensure_ascii=False, indent=1), encoding="utf-8")
    notes = sum(1 for w in wk if w.get("type")=="note")
    vids = sum(1 for w in wk if w.get("type")=="video")
    print(f"[{bid}] wk={len(wk)} notes={notes} videos={vids}", flush=True)
    for w in wk:
        print(f"    {(w.get('aweme_id') or w.get('id'))} {w.get('type')} dur={w.get('duration_s','')} {(w.get('desc') or '')[:45]}", flush=True)