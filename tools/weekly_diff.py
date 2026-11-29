# -*- coding: utf-8 -*-
"""diff 新旧 works 文件，列出每个博主的新增作品。"""
import json
from pathlib import Path

ROOT = Path(r"D:\工程\面试题库")
pairs = [("b1", "douyin_works.json"), ("b2", "douyin_works_b2.json"), ("b3", "douyin_works_b3.json"),
         ("b4", "douyin_works_b4.json"), ("b5", "douyin_works_b5.json"), ("b6", "douyin_works_b6.json"),
         ("b7", "douyin_works_b7.json"), ("b8", "douyin_works_b8.json"), ("b9", "douyin_works_b9.json"),
         ("b10", "douyin_works_b10.json"), ("b11", "douyin_works_b11.json")]

def load(p):
    if not p.exists():
        return []
    data = json.loads(p.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        return data.get("works", [])
    return data

for bid, oldname in pairs:
    old = load(ROOT / "sources" / oldname)
    new = load(ROOT / f"sources/douyin_works_{bid}_new.json")
    old_ids = {w.get("aweme_id") or w.get("id") for w in old}
    new_items = [w for w in new if (w.get("aweme_id") or w.get("id")) not in old_ids]
    print(f"[{bid}] old={len(old)} new_file={len(new)} new_items={len(new_items)}", flush=True)
    for w in sorted(new_items, key=lambda x: x.get("date") or x.get("create_time") or ""):
        aid = w.get("aweme_id") or w.get("id")
        t = w.get("type") or w.get("aweme_type") or "?"
        d = (w.get("desc") or "")[:48].replace("\n", " ")
        dt = w.get("date") or w.get("create_time") or ""
        print(f"    {aid} | {t} | {dt} | {d}", flush=True)