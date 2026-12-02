# -*- coding: utf-8 -*-
"""第 4 波扫尾：为 b7/b8/b10/b9/b2 建 OCR works 清单（dated 未引用），b6 建 ASR 视频清单。"""
import json, re, sys
from pathlib import Path
ROOT = Path(r"D:\工程\面试题库")
refs = set()
for p in (ROOT / "content").rglob("*.md"):
    for m in re.finditer(r"douyin\.com/(?:video|note)/(\d+)", p.read_text(encoding="utf-8")):
        refs.add(m.group(1))
print("refs:", len(refs))
BLOGGERS = ["b2", "b7", "b8", "b9", "b10"]
out = {}
for b in BLOGGERS:
    fp = ROOT / "sources" / f"douyin_works_{b}.json"
    if not fp.exists():
        print(f"!! {fp.name} missing"); continue
    d = json.loads(fp.read_text(encoding="utf-8"))
    dated, nodate = [], []
    for w in d["works"]:
        w.setdefault("date", "")
        if w["aweme_id"] in refs:
            continue
        (dated if w.get("create_time") or w.get("date") else nodate).append(w)
    d["works"] = dated
    d["sweep_meta"] = {"dated": len(dated), "nodate_skipped": len(nodate), "nodate_ids": [w["aweme_id"] for w in nodate]}
    ofp = ROOT / "sources" / f"douyin_works_{b}_sweep.json"
    ofp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    out[b] = (len(dated), len(nodate))
    print(f"{b}: dated={len(dated)} nodate_skip={len(nodate)}")
# b6 ASR 视频清单
v6 = ["7685410993149708538", "7710824836692176808"]
(ROOT / "sources" / "_sweep_asr_ids.txt").write_text(",".join(v6), encoding="utf-8")
print("asr ids:", ",".join(v6))
