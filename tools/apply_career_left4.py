# -*- coding: utf-8 -*-
"""把本轮核验通过的 4 家写入 radar_companies.json（歌尔/中微/科沃斯/吉利）。"""
import io
import json

P = r"D:\工程\面试题库\companies\radar_companies.json"
NEW = {
    "歌尔股份": ("https://www.hotjob.cn/wt/GoerTek/web/index", "hotjob", "热招 GoerTek 门户"),
    "中微公司": ("http://www.amec-inc.com/index/Lists/index/catid/100.html", "官网", "招贤纳士页"),
    "科沃斯": ("https://hr.ecovacs.cn/", "官网", "科沃斯机器人 HR 官网"),
    "吉利汽车": ("https://campus.geely.com", "moka", "吉利校园招聘（校招主入口）"),
}

d = json.load(io.open(P, encoding="utf-8"))
n = 0
for c in d["companies"]:
    hit = NEW.get(c["company_name"])
    if hit:
        c["career_url"], c["ats_type"], c["career_note"] = hit
        c["career_checked_at"] = "2026-12-05"
        n += 1
json.dump(d, io.open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("写入", n, "家")
miss = [c["company_name"] for c in d["companies"] if c.get("tier") == "A" and not c.get("career_url")]
print("A 类仍缺", len(miss), "：", "、".join(miss))
