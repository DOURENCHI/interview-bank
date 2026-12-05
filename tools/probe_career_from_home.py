# -*- coding: utf-8 -*-
"""从各公司官网首页抓「招聘/校招」链接并逐个核验，产出 companies/_career_probe2.json。

思路：不猜 ATS 域名，而是在官网首页稳定存在的导航里找 job/career/join/hr 链接，
再对候选做 HTTP 探针（200 + 招聘关键词 + 非 404 壳页）。
"""
import io
import json
import os
import re
import ssl
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "companies", "_career_probe2.json")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

HOMES = {
    "比亚�": "https://www.byd.com/cn/index.html",
    "比亚迪": "https://www.byd.com/cn/index.html",
    "小米集团": "https://www.mi.com/about/",
    "小米汽车": "https://www.mi.com/about/",
    "吉利汽车": "https://www.geely.com/",
    "寒武纪": "https://www.cambricon.com/",
    "海康威视": "https://www.hikvision.com/cn/",
    "大华股份": "https://www.dahuatech.com/",
    "新华三": "https://www.h3c.com/cn/",
    "联想": "https://www.lenovo.com.cn/",
    "OPPO": "https://www.oppo.com/cn/",
    "vivo": "https://www.vivo.com.cn/",
    "荣耀": "https://www.honor.com/cn/",
    "歌尔股份": "https://www.goertek.com/",
    "中芯国际": "https://www.smics.com/",
    "长鑫存储": "https://www.cxmt.com/",
    "长江存储": "https://www.ymtc.com/",
    "北方华创": "https://www.naura.com/",
    "中微公司": "https://www.amec-inc.com/",
    "兆易创新": "https://www.gigadevice.com.cn/",
    "紫光展锐": "https://www.unisoc.com/",
    "立讯精密": "https://www.luxshare-ict.com/",
    "舜宇光学": "https://www.sunnyoptical.com/",
    "浪潮信息": "https://www.inspur.com/",
    "九号公司": "https://www.ninebot.com/",
    "科沃斯": "https://www.ecovacs.cn/",
    "石头科技": "https://www.roborock.com/",
    "速腾聚创": "https://www.robosense.cn/",
    "地平线": "https://www.horizon.ai/",
    "Momenta": "https://www.momenta.cn/",
    "小鹏集团": "https://www.xiaopeng.com/",
    "优必选": "https://www.ubtrobot.com/",
    "联影医疗": "https://www.united-imaging.com/",
    "迈瑞医疗": "https://www.mindray.com/cn/",
    "埃斯顿": "https://www.estun.com/",
    "埃斯顿自动化": "https://www.estun.com/",
    "西门子": "https://www.siemens.com/cn/zh.html",
    "壁仞科技": "https://www.birentech.com/",
    "摩尔线程": "https://www.mthreads.com/",
    "宇树科技": "https://www.unitree.com/",
}

LINK_KW = re.compile(r"(job|career|zhaopin|zhiye|mokahr|feishu|join|hr|campus|招聘|校招)", re.I)
KW = re.compile(r"招聘|校招|校园招聘|职位|简历|campus|career|join", re.I)


def fetch(url, limit=600000):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"})
    with urllib.request.urlopen(req, timeout=20, context=CTX) as r:
        return r.geturl(), r.read(limit).decode("utf-8", "ignore"), r.status


def probe(url):
    try:
        final, body, status = fetch(url, 400000)
    except Exception as e:  # noqa: BLE001
        return {"url": url, "ok": False, "err": type(e).__name__ + ": " + str(e)[:100]}
    m = re.search(r"<title[^>]*>(.*?)</title>", body, re.S | re.I)
    title = re.sub(r"\s+", " ", m.group(1)).strip()[:60] if m else ""
    bad = "Not Found" in title or (len(body) < 1500 and not KW.search(body))
    return {"url": url, "ok": status == 200 and bool(KW.search(body)) and not bad,
            "status": status, "final": final, "len": len(body), "title": title}


def links_from(home, html):
    base = home
    out = []
    for m in re.finditer(r'href=["\']([^"\']+)["\'][^>]*>([^<]{0,40})', html):
        href, text = m.group(1), m.group(2)
        if href.startswith(("javascript:", "#", "mailto:", "tel:")):
            continue
        url = urllib.parse.urljoin(base, href)
        if not url.startswith("http"):
            continue
        if LINK_KW.search(url) or LINK_KW.search(text):
            out.append(url)
    seen, uniq = set(), []
    for u in out:
        if u not in seen:
            seen.add(u)
            uniq.append(u)
    return uniq[:12]


def main():
    res = {}
    for name, home in HOMES.items():
        if name in res:
            continue
        try:
            final, html, _ = fetch(home)
            cands = links_from(final, html)
        except Exception as e:  # noqa: BLE001
            res[name] = {"home": home, "err": type(e).__name__, "pick": "", "candidates": []}
            print(name, "home error", type(e).__name__, flush=True)
            continue
        rows = [probe(u) for u in cands]
        good = [r for r in rows if r["ok"]]
        res[name] = {"home": home, "candidates": rows, "pick": good[0]["url"] if good else ""}
        print(name, "->", res[name]["pick"] or ("no-link" if not cands else "unverified"), flush=True)
    json.dump(res, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("verified", sum(1 for v in res.values() if v["pick"]), "/", len(res))


if __name__ == "__main__":
    main()
