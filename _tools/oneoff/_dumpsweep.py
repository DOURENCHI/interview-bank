# -*- coding: utf-8 -*-
import json
from pathlib import Path
out=[]
for b in ["b7","b8","b10","b9","b2"]:
    js=Path(rf"sources\douyin_ocr_{b}_sweep.jsonl").read_text(encoding="utf-8").strip().splitlines()
    ws=json.loads(Path(rf"sources\douyin_works_{b}_sweep.json").read_text(encoding="utf-8"))["works"]
    dm={w["aweme_id"]:w for w in ws}
    for ln in js:
        r=json.loads(ln); w=dm.get(r["aweme_id"],{})
        text="\n".join(p.get("text","") for p in r.get("pages",[]))
        out.append(f"=== [{b}] {r['aweme_id']} {w.get('date','?')} | {r.get('desc','')[:60]} | pages={len(r.get('pages',[]))} chars={len(text)}")
        out.append(text)
        out.append("")
Path(r"_sweep_ocr.txt").write_text("\n".join(out),encoding="utf-8")
print("lines:",len(out),"total chars:",sum(len(x) for x in out))