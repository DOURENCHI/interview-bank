# -*- coding: utf-8 -*-
"""核验剩余候选：歌尔/中微/科沃斯 + 再试海康/寒武纪/九号/吉利/台达/施耐德。"""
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
try:  # 老 TLS 服务器（如 job.geely.com）
    CTX.options |= ssl.OP_LEGACY_SERVER_CONNECT
except Exception:  # noqa: BLE001
    pass
GOOD = re.compile(r"招聘|校园|校招|网申|career|careers|jobs?|join|加入我们|招贤", re.I)
BAD = re.compile(r"加盟|经销|招商|产品中心|解决方案|销售|下载|wiki", re.I)

CANDS = {
    "歌尔股份": ["https://www.hotjob.cn/wt/GoerTek/web/index",
              "https://www.hotjob.cn/wt/GoerTek/web/index/campus",
              "https://goertek.hotjob.cn/"],
    "中微公司": ["http://www.amec-inc.com/index/Lists/index/catid/100.html",
              "https://amec.hotjob.cn/"],
    "科沃斯": ["https://hr.ecovacs.cn/", "https://ecovacs.hotjob.cn/",
            "https://career.ecovacs.cn/"],
    "海康威视": ["https://job.hikvision.com/", "https://hikvision.hotjob.cn/",
              "https://www.hikvision.com/cn/career/", "https://hr.hikvision.com/"],
    "寒武纪": ["https://cambricon.hotjob.cn/", "https://job.cambricon.com/",
            "https://www.cambricon.com/index.php?m=content&c=index&a=lists&catid=57"],
    "九号公司": ["https://ninebot.hotjob.cn/", "https://job.ninebot.com/",
              "https://www.ninebot.com/about/careers"],
    "吉利汽车": ["https://job.geely.com/", "https://careers.geely.com/",
              "https://geely.hotjob.cn/"],
    "台达电子": ["https://www.delta-china.com.cn/join/", "https://delta.hotjob.cn/",
              "https://www.delta-china.com.cn/careers/"],
    "施耐德电气": ["https://www.se.com/cn/zh/about-us/careers/",
               "https://careers.schneider-electric.com.cn/",
               "https://schneider.hotjob.cn/"],
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"})
    with urllib.request.urlopen(req, timeout=25, context=CTX) as r:
        return r.status, r.read(300000).decode("utf-8", "ignore")


def title_of(html):
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    return re.sub(r"\s+", " ", m.group(1)).strip()[:70] if m else ""


res = {}
for name, urls in CANDS.items():
    pick = None
    for u in urls:
        try:
            st, html = get(u)
        except Exception as e:  # noqa: BLE001
            print(name, "x", u, type(e).__name__, flush=True)
            continue
        t = title_of(html)
        ok = st == 200 and GOOD.search(t or "") and not BAD.search(t or "") and len(html) > 3000
        print(name, "?", u, st, (t or "")[:40], "OK" if ok else "", flush=True)
        if ok:
            pick = {"url": u, "title": t, "len": len(html)}
            break
    res[name] = pick or {}
json.dump(res, io.open(r"D:\工程\面试题库\companies\_career_probe5.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("got", sum(1 for v in res.values() if v))
