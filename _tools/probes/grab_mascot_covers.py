# -*- coding: utf-8 -*-
"""下载默认头像/封面：新博主作品封面。"""
import io, json, os, sys
import urllib.request

SRC = r"D:\工程\面试题库\sources\douyin_works_mascot.json"
OUT = r"D:\工程\面试题库\_cache\mascot_covers"
os.makedirs(OUT, exist_ok=True)

d = json.loads(io.open(SRC, encoding="utf-8-sig").read())
items = d if isinstance(d, list) else (d.get("works") or d.get("items") or [])
HDR = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Referer": "https://www.douyin.com/",
}
n = 0
for i, w in enumerate(items):
    url = (w.get("cover") or "").strip()
    if not url:
        continue
    path = os.path.join(OUT, "%02d_%s.jpg" % (i, w.get("aweme_id")))
    try:
        req = urllib.request.Request(url, headers=HDR)
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read()
        if len(data) > 2000:
            io.open(path, "wb").write(data)
            n += 1
            print("ok", os.path.basename(path), len(data) // 1024, "KB")
    except Exception as e:
        print("fail", i, repr(e)[:80])
print("downloaded", n)
