# -*- coding: utf-8 -*-
"""对剩余 13 家 A 类公司做多候选探针（zhiye/wintalent/moka/官网 careers），只认标题像招聘的。"""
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
GOOD = re.compile(r"招聘|校园|校招|网申|career|careers|jobs?|join us|加入我们", re.I)
BAD = re.compile(r"加盟|经销|招商|产品|解决方案|销售|下载|devops|wiki", re.I)

CANDS = {
    "海康威视": ["https://hikvision.zhiye.com/campus", "https://hikvision.wintalent.cn/",
              "https://job.hikvision.com/", "https://www.hikvision.com/cn/career/",
              "https://hikvision.m.zhiye.com/campus.html"],
    "联想": ["https://career.lenovo.com/", "https://lenovo.wintalent.cn/",
           "https://jobs.lenovo.com/", "https://talent.lenovo.com.cn/",
           "https://lenovo.zhiye.com/campus"],
    "OPPO": ["https://careers.oppo.com/", "https://oppo.wintalent.cn/",
           "https://oppo.m.zhiye.com/campus.html", "https://www.oppo.com/cn/careers/",
           "https://job.oppo.com/"],
    "歌尔股份": ["https://goertek.wintalent.cn/", "https://career.goertek.com/",
              "https://goertek.m.zhiye.com/campus.html", "https://www.goertek.com/join/"],
    "北方华创": ["https://naura.wintalent.cn/", "https://naura.m.zhiye.com/campus.html",
              "https://career.naura.com/", "https://www.naura.com/join"],
    "中微公司": ["https://amec.wintalent.cn/", "https://amec.m.zhiye.com/campus.html",
              "https://career.amec-inc.com/", "https://www.amec-inc.com/careers/"],
    "寒武纪": ["https://cambricon.wintalent.cn/", "https://cambricon.m.zhiye.com/campus.html",
            "https://job.cambricon.com/", "https://www.cambricon.com/join.html"],
    "科沃斯": ["https://ecovacs.wintalent.cn/", "https://ecovacs.m.zhiye.com/campus.html",
            "https://career.ecovacs.com/", "https://www.ecovacs.cn/careers/"],
    "九号公司": ["https://ninebot.wintalent.cn/", "https://ninebot.m.zhiye.com/campus.html",
              "https://career.ninebot.com/", "https://www.ninebot.com/careers"],
    "吉利汽车": ["https://job.geely.com/", "https://geely.wintalent.cn/",
              "https://geely.m.zhiye.com/campus.html", "https://career.geely.com/"],
    "台达电子": ["https://delta.wintalent.cn/", "https://delta.m.zhiye.com/campus.html",
              "https://www.delta-china.com.cn/careers", "https://career.delta-china.com.cn/"],
    "施耐德电气": ["https://schneider.wintalent.cn/", "https://schneider.m.zhiye.com/campus.html",
               "https://www.se.com/cn/zh/about-us/careers/", "https://careers.schneider-electric.cn/"],
    "西门子": ["https://jobs.siemens.com/careers", "https://siemens.wintalent.cn/",
            "https://siemens.m.zhiye.com/campus.html", "https://www.siemens.com/cn/zh/company/jobs.html"],
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"})
    with urllib.request.urlopen(req, timeout=18, context=CTX) as r:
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
            continue
        t = title_of(html)
        if st == 200 and GOOD.search(t) and not BAD.search(t) and "Not Found" not in t and len(html) > 3000:
            pick = {"url": u, "title": t, "len": len(html)}
            break
    res[name] = pick or {}
    print(name, "->", (pick or {}).get("url", "未核实"), "|", (pick or {}).get("title", "")[:40], flush=True)

json.dump(res, io.open(r"D:\工程\面试题库\companies\_career_probe4.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("got", sum(1 for v in res.values() if v))
