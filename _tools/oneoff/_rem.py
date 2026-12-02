# -*- coding: utf-8 -*-
import io, json, glob, re, os
R = r"D:\工程\面试题库"
refs = set()
pat = re.compile(r"douyin\.com/(?:video|note)/(\d+)")
for p in glob.glob(R + "/content/**/*.md", recursive=True):
    refs.update(pat.findall(io.open(p, encoding="utf-8").read()))
lines = []
tot = 0
for w in sorted(glob.glob(R + "/sources/douyin_works_b*.json")):
    base = os.path.basename(w)
    if any(s in base for s in ("_backfill", "_video", "_notes", "_wk", "_delta", "_probe")):
        continue
    d = json.load(io.open(w, encoding="utf-8"))
    works = d.get("works", [])
    unref = [x for x in works if str(x.get("aweme_id")) not in refs]
    dated = [x for x in unref if x.get("date")]
    nodate = [x for x in unref if not x.get("date")]
    tot += len(unref)
    print("=== %s unref=%d (dated %d / nodate %d)" % (base, len(unref), len(dated), len(nodate)))
    lines.append("\n=== %s unref=%d (dated %d / nodate %d)" % (base, len(unref), len(dated), len(nodate)))
    for x in unref:
        dt = x.get("date") or "?"
        typ = x.get("type", "?")
        desc = (x.get("desc") or "").replace("\n", " ")[:50]
        s = "  %s %s %s %s" % (x.get("aweme_id"), dt, typ, desc)
        lines.append(s)
print("TOTAL unref:", tot)
lines.append("TOTAL unref: %d" % tot)
io.open(R + "/_rem.txt", "w", encoding="utf-8", newline="").write("\n".join(lines))
print("written _rem.txt", len(lines), "lines")