# -*- coding: utf-8 -*-
"""对剩余 A 类公司试 m.zhiye.com 校招页变体，只认标题含招聘/校园的。"""
import io
import json
import re
import ssl
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
GOOD = re.compile(r"招聘|校园|校招|career|jobs?|网申", re.I)

SUBS = {
    "智元机器人": ["agibot", "agibotrobot"],
    "埃斯顿": ["estun"],
    "埃斯顿自动化": ["estun"],
    "小鹏集团": ["xiaopeng", "xpeng"],
    "台达电子": ["delta", "deltaww"],
    "施耐德电气": ["schneider", "se"],
    "西门子": ["siemens"],
    "寒武纪": ["cambricon"],
    "摩尔线程": ["mthreads", "moorethreads"],
    "科沃斯": ["ecovacs"],
    "石头科技": ["roborock"],
    "九号公司": ["ninebot", "segway"],
    "海康威视": ["hikvision"],
    "联想": ["lenovo"],
    "OPPO": ["oppo"],
    "歌尔股份": ["goertek"],
    "舜宇光学": ["sunny", "sunnyoptical"],
    "中芯国际": ["smics"],
    "北方华创": ["naura"],
    "中微公司": ["amec", "amecinc"],
}
EXTRA = {
    "地平线": ["https://sp.wintalent.cn/Horizon/campus/index.html"],
    "中芯国际": ["https://smics.m.zhiye.com/campus.html"],
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
        return r.status, r.read(300000).decode("utf-8", "ignore")


def title_of(html):
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    return re.sub(r"\s+", " ", m.group(1)).strip()[:60] if m else ""


res = {}
for name, subs in SUBS.items():
    urls = EXTRA.get(name, [])[:]
    for s in subs:
        urls += [f"https://{s}.m.zhiye.com/campus.html", f"https://{s}.zhiye.com/campus"]
    pick = ""
    for u in urls:
        try:
            st, html = get(u)
            t = title_of(html)
            if st == 200 and GOOD.search(t) and "Not Found" not in t and len(html) > 2000:
                pick = u
                res[name] = {"url": u, "title": t}
                break
        except Exception:  # noqa: BLE001
            continue
    print(name, "->", pick or "未核实", flush=True)

for name, urls in EXTRA.items():
    if name in res:
        continue
    for u in urls:
        try:
            st, html = get(u)
            t = title_of(html)
            if st == 200 and GOOD.search(t):
                res[name] = {"url": u, "title": t}
                break
        except Exception:  # noqa: BLE001
            continue
    print(name, "->", res.get(name, {}).get("url", "未核实"), flush=True)

json.dump(res, io.open(r"D:\工程\面试题库\companies\_career_probe3.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("got", len(res))
