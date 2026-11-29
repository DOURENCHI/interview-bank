# -*- coding: utf-8 -*-
"""周检驱动：枚举 11 个博主最新作品到 douyin_works_<id>_new.json，逐博主汇报数量。"""
import json, subprocess, sys, time
from pathlib import Path

ROOT = Path(r"D:\工程\面试题库")
PY = r"C:\Users\DOUDOU\.workbuddy\binaries\python\envs\default\Scripts\python.exe"
watch = json.loads((ROOT / "sources/douyin_watch.json").read_text(encoding="utf-8"))
for b in watch["bloggers"]:
    bid = b["id"]
    out = ROOT / f"sources/douyin_works_{bid}_new.json"
    t0 = time.time()
    try:
        r = subprocess.run([PY, "tools/douyin_works.py", b["url"], "--out", str(out), "--headless"],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=420)
        ok = r.returncode == 0
        n = "?"
        if ok and out.exists():
            try:
                data = json.loads(out.read_text(encoding="utf-8"))
                n = len(data.get("works", data if isinstance(data, list) else []))
            except Exception as e:
                n = f"parse_err:{e}"
        print(f"[{bid}] rc={r.returncode} works={n} {time.time()-t0:.0f}s", flush=True)
        if not ok:
            print(f"[{bid}] STDERR: {(r.stderr or '')[-400:]}", flush=True)
    except subprocess.TimeoutExpired:
        print(f"[{bid}] TIMEOUT 420s", flush=True)
print("ENUM_ALL_DONE", flush=True)