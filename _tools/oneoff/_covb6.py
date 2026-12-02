import json
from pathlib import Path
ROOT = Path(r"D:\工程\面试题库")
d = json.loads((ROOT/"sources/douyin_works_b6.json").read_text(encoding="utf-8"))
w = [x for x in d["works"] if x["aweme_id"]=="7685410993149708538"][0]
print("cover:", w.get("cover","")[:120])
(ROOT/"_cover_inov.json").write_text(json.dumps(w, ensure_ascii=False), encoding="utf-8")