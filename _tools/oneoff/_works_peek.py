import io, json
d = json.loads(io.open(r"sources\douyin_works_mascot.json", encoding="utf-8-sig").read())
items = d if isinstance(d, list) else d.get("works") or d.get("items") or []
print("count", len(items))
for i, w in enumerate(items[:20]):
    print(i, w.get("aweme_id"), w.get("type"), w.get("date"), (w.get("desc") or "")[:60].replace("\n", " "), (w.get("cover") or "")[:40])
