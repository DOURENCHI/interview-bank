# -*- coding: utf-8 -*-
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(r"D:\工程\面试题库\tools")))
import build as B
qs = B.load_questions()
cards = [(q["id"], q["title"], q["module"], q.get("sub","")) for q in qs]
def dice(a, b):
    sa, sb = set(a), set(b)
    if not sa or not sb: return 0.0
    return 2*len(sa&sb)/(len(sa)+len(sb))
out = []
for b in ["b7","b8","b10","b9","b2"]:
    d = json.loads(Path(rf"D:\工程\面试题库\sources\douyin_works_{b}_sweep.json").read_text(encoding="utf-8"))
    for w in d["works"]:
        desc = re.sub(r"\s+","",(w.get("desc") or ""))[:24]
        best, bs = [], 0.0
        for qid, t, mod, sub in cards:
            s = dice(desc, re.sub(r"\s+","",t))
            if s > 0.45:
                best.append((round(s,2), qid, t[:26], mod))
        best.sort(reverse=True)
        top = "; ".join(f"{q}[{s}]{t}" for s,q,t,_ in best[:3]) or "-"
        out.append(f"{b} {w['aweme_id']} ({w.get('date','')[:10]}) {desc} => {top}")
Path(r"D:\工程\面试题库\_prematch.txt").write_text("\n".join(out), encoding="utf-8")
print(len(out), "notes")