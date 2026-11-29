# -*- coding: utf-8 -*-
"""为周检提取生成 delta works 文件：每个博主只保留新增作品。"""
import json
from pathlib import Path

ROOT = Path(r"D:\工程\面试题库")
pairs = [("b1", "douyin_works.json"), ("b2", "douyin_works_b2.json"), ("b3", "douyin_works_b3.json"),
         ("b4", "douyin_works_b4.json"), ("b5", "douyin_works_b5.json"), ("b6", "douyin_works_b6.json"),
         ("b7", "douyin_works_b7.json"), ("b8", "douyin_works_b8.json"), ("b9", "douyin_works_b9.json"),
         ("b10", "douyin_works_b10.json"), ("b11", "douyin_works_b11.json")]

def load(p):
    data = json.loads(p.read_text(encoding="utf-8"))
    return data.get("works", []) if isinstance(data, dict) else data

for bid, oldname in pairs:
    old = load(ROOT / "sources" / oldname)
    new = load(ROOT / f"sources/douyin_works_{bid}_new.json")
    old_ids = {w.get("aweme_id") or w.get("id") for w in old}
    delta = [w for w in new if (w.get("aweme_id") or w.get("id")) not in old_ids]
    notes = [w for w in delta if w.get("type") == "note"]
    videos = [w for w in delta if w.get("type") == "video"]
    out = ROOT / f"sources/douyin_works_{bid}_delta.json"
    out.write_text(json.dumps({"profile": new[:0], "works": delta}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"[{bid}] delta={len(delta)} notes={len(notes)} videos={len(videos)}", flush=True)