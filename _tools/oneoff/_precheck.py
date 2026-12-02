# -*- coding: utf-8 -*-
import sys, glob
from pathlib import Path
CONTENT = Path(r"D:\工程\面试题库\content")
targets = ["Q-4107","Q-4157","Q-4158","Q-4255","Q-4259","Q-6161","Q-4153","Q-4216","Q-4323","Q-4494","Q-4192","Q-4193","Q-4194","Q-4465","Q-4192","Q-4205","Q-6196","Q-4200","Q-4179","Q-4182","Q-4169","Q-4462","Q-4144","Q-4490","Q-4488","Q-4523","Q-4280","Q-4591","Q-4217","Q-4497","Q-4508","Q-4553","Q-6117","Q-4265","Q-4211","Q-4257","Q-4174","Q-4512","Q-4505","Q-1038","Q-0640","Q-4531","Q-0902","Q-0613","Q-4119","Q-4149","Q-4144","Q-4550","Q-4543","Q-4272","Q-4101","Q-4235","Q-4111","Q-4156","Q-4283","Q-0619","Q-0945","Q-4219","Q-4143","Q-4168","Q-4135","Q-4123","Q-4106","Q-1221","Q-1509","Q-4247","Q-6145","Q-4539","Q-4498","Q-4216"]
seen=set(); lines=[]
for q in sorted(set(targets)):
    hits = list(CONTENT.glob(f"*/{q}*.md"))
    if not hits:
        lines.append(f"{q} 无文件!"); continue
    p = hits[0]
    t = p.read_text(encoding="utf-8")
    has = "## 出现记录" in t
    lines.append(f"{q} {'OK ' if has else '缺节'} {p.parent.name}/{p.name}")
print("\n".join(lines))