# -*- coding: utf-8 -*-
"""逐个核验 A 类公司的真实校招入口：HTTP 200 + 页面含招聘关键词才认。

只做「候选 URL 探测」，不采用搜索猜测；结果写 companies/_career_probe.json。
用法：python tools/probe_career_urls.py
"""
import io
import json
import os
import re
import ssl
import urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "companies", "_career_probe.json")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")

CANDS = {
    "宇树科技": ["https://unitree.zhiye.com/campus", "https://unitree.zhiye.com/"],
    "智元机器人": ["https://agirobot.jobs.feishu.cn/campusrecruitment", "https://agirobot.jobs.feishu.cn/"],
    "优必选": ["https://ubtrobot.zhiye.com/", "https://ubtrobot.zhiye.com/campus"],
    "Momenta": ["https://momenta.jobs.feishu.cn/", "https://momenta.zhiye.com/"],
    "地平线": ["https://horizon.jobs.feishu.cn/", "https://horizonai.zhiye.com/"],
    "埃斯顿": ["https://estun.zhiye.com/", "https://www.estun.com/join"],
    "埃斯顿自动化": ["https://estun.zhiye.com/", "https://www.estun.com/join"],
    "联影医疗": ["https://united-imaging.zhiye.com/", "https://campus.united-imaging.com/"],
    "迈瑞医疗": ["https://mindray.zhiye.com/", "https://career.mindray.com/"],
    "小鹏集团": ["https://xiaopeng.jobs.feishu.cn/", "https://job.xiaopeng.com/"],
    "台达电子": ["https://delta.zhiye.com/"],
    "施耐德电气": ["https://schneider.zhiye.com/"],
    "西门子": ["https://siemens.zhiye.com/", "https://jobs.siemens.com/"],
    "比亚迪": ["https://job.byd.com/", "https://byd.zhiye.com/"],
    "小米汽车": ["https://hr.xiaomi.com/", "https://xiaomi.jobs.feishu.cn/"],
    "小米集团": ["https://hr.xiaomi.com/", "https://xiaomi.jobs.feishu.cn/"],
    "吉利汽车": ["https://job.geely.com/", "https://geely.zhiye.com/"],
    "速腾聚创": ["https://robosense.jobs.feishu.cn/", "https://robosense.zhiye.com/"],
    "寒武纪": ["https://cambricon.zhiye.com/"],
    "壁仞科技": ["https://biren.jobs.feishu.cn/"],
    "摩尔线程": ["https://moorethreads.jobs.feishu.cn/"],
    "科沃斯": ["https://ecovacs.zhiye.com/"],
    "石头科技": ["https://roborock.jobs.feishu.cn/"],
    "九号公司": ["https://ninebot.zhiye.com/"],
    "海康威视": ["https://hikvision.zhiye.com/"],
    "大华股份": ["https://dahua.zhiye.com/"],
    "新华三": ["https://h3c.zhiye.com/"],
    "浪潮信息": ["https://inspur.zhiye.com/"],
    "联想": ["https://lenovo.zhiye.com/"],
    "OPPO": ["https://oppo.zhiye.com/"],
    "vivo": ["https://vivo.zhiye.com/"],
    "荣耀": ["https://honor.zhiye.com/"],
    "歌尔股份": ["https://goertek.zhiye.com/"],
    "舜宇光学": ["https://sunnyoptical.zhiye.com/"],
    "立讯精密": ["https://luxshare.zhiye.com/"],
    "中芯国际": ["https://smics.zhiye.com/"],
    "长鑫存储": ["https://cxmt.zhiye.com/"],
    "长江存储": ["https://ymtc.zhiye.com/"],
    "北方华创": ["https://naura.zhiye.com/"],
    "中微公司": ["https://amec.zhiye.com/"],
    "兆易创新": ["https://gigadevice.zhiye.com/"],
    "紫光展锐": ["https://unisoc.zhiye.com/"],
}

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
KW = re.compile(r"招聘|校招|校园招聘|职位|简历|campus|career|join", re.I)


def probe(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"})
        with urllib.request.urlopen(req, timeout=20, context=CTX) as r:
            body = r.read(400000).decode("utf-8", "ignore")
            status = r.status
            final = r.geturl()
    except Exception as e:  # noqa: BLE001
        return {"url": url, "ok": False, "err": type(e).__name__ + ": " + str(e)[:120]}
    title = ""
    m = re.search(r"<title[^>]*>(.*?)</title>", body, re.S | re.I)
    if m:
        title = re.sub(r"\s+", " ", m.group(1)).strip()[:80]
    return {"url": url, "ok": status == 200 and bool(KW.search(body)), "status": status,
            "final": final, "len": len(body), "title": title}


def main():
    out = {}
    for name, urls in CANDS.items():
        rows = [probe(u) for u in urls]
        good = [r for r in rows if r["ok"]]
        out[name] = {"candidates": rows, "pick": good[0]["url"] if good else ""}
        print(name, "->", out[name]["pick"] or "未核实", flush=True)
    json.dump(out, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ok = sum(1 for v in out.values() if v["pick"])
    print("verified", ok, "/", len(out))


if __name__ == "__main__":
    main()
