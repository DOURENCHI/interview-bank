import json
from pathlib import Path
ROOT = Path(r"D:\工程\面试题库")
d = json.loads((ROOT/"sources/douyin_works_b6.json").read_text(encoding="utf-8"))
ids = {"7685410993149708538","7710824836692176808"}
vids = [w for w in d["works"] if w["aweme_id"] in ids]
print("found:", [(v["aweme_id"], v.get("date","")[:10], (v.get("desc") or "")[:30]) for v in vids])
(ROOT/"sources/douyin_works_b6_sweep.json").write_text(json.dumps(vids, ensure_ascii=False, indent=1), encoding="utf-8")