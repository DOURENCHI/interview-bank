# -*- coding: utf-8 -*-
"""岗位库自动抓取 · 门户源版本（直接复用 companies/radar_companies.json 里已核验的门户入口）。

与 job_radar.py 的区别：
  - job_radar 只管「雷达」（岗位清单 + 变化比对 + 下线）；
  - jd_feed 管「JD 细节」：把岗位详情页/详情接口的原文字段抓下来，落地成可检索的 JD 库；
  - jd_feed 的公司源**不另维护一份**,直接读公司池：凡是 ats_type ∈ {zhiye, hotjob, moka, html_list}
    且入口字段齐全的，就自动成为一个 JD 源；其余公司（self-built/unknown）自动退化为
    「搜索直达」（BOSS/51job/官网检索页），只给入口不抓正文 —— 这就是「100 家」的覆盖方式。

用法：
  python tools/jd_feed.py --list                 # 看当前覆盖：能直抓多少家、哪些只给入口
  python tools/jd_feed.py --scan                 # 抓全部可直抓源
  python tools/jd_feed.py --scan --company 歌尔股份
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
POOL = ROOT / "companies" / "radar_companies.json"
OUT = ROOT / "sources" / "jd_feed.json"

ADAPTERS = ("zhiye", "hotjob", "moka", "html_list", "feishu")

# 给「只给入口」的公司准备检索直达
SEARCH_LINKS = {
    "BOSS直聘": "https://www.zhipin.com/web/geek/job?query={q}",
    "51job": "https://we.51job.com/pc/search?keyword={q}",
}


FAM_KEYS = [
    ("AI Infra", ("serving", "推理服务", "mlops", "ml platform", "集群", "调度", "模型平台", "模型部署", "平台研发")),
    ("AI推理部署", ("推理", "量化", "tensorrt", "trt", "部署", "算子", "cuda", "模型优化", "编译")),
    ("VLM/VLA/视觉算法", ("视觉", "图像", "算法", "vlm", "vla", "检测", "识别", "感知算法", "多模态", "生成")),
    ("机器人软件/ROS2", ("ros", "机器人软件", "运动控制", "规划", "slam", "导航", "机械臂", "具身")),
    ("嵌入式/控制", ("嵌入式", "单片机", "mcu", "驱动", "电子", "电气", "电控", "硬件", "控制", "测试", "fpga", "电源")),
    ("C++ SDK/系统软件", ("c++", "cpp", "系统软件", "sdk", "后端", "内核", "基础架构", "中间件")),
]


def family_of(title):
    t = (title or "").lower()
    for fam, keys in FAM_KEYS:
        if any(k in t for k in keys):
            return fam
    return "其他"


def load_pool() -> list[dict]:
    data = json.loads(POOL.read_text(encoding="utf-8"))
    return data["companies"]


def direct_sources(pool: list[dict]) -> list[dict]:
    """能直接抓正文的公司源。"""
    out = []
    for c in pool:
        if c.get("enabled") is False:
            continue
        kind = c.get("ats_type")
        if kind not in ADAPTERS:
            continue
        src = c.get("source") or {}
        if kind == "zhiye" and src.get("base") and src.get("portal_id"):
            out.append({"company": c["company_name"], "kind": kind,
                        "base": src["base"].rstrip("/"), "portal_id": src["portal_id"],
                        "category": src.get("category") or "campus"})
        elif kind == "hotjob" and src.get("base") and src.get("su"):
            out.append({"company": c["company_name"], "kind": kind,
                        "base": src["base"].rstrip("/"), "su": src["su"]})
        elif kind == "moka" and src.get("url"):
            out.append({"company": c["company_name"], "kind": kind, "url": src["url"]})
        elif kind == "html_list" and src.get("url"):
            out.append({"company": c["company_name"], "kind": kind, "url": src["url"]})
        elif kind == "feishu" and src.get("url"):
            out.append({"company": c["company_name"], "kind": kind, "url": src["url"]})
    return out


def entry_only(pool: list[dict]) -> list[dict]:
    """只给入口（官网 / 搜索直达），不抓正文。"""
    out = []
    for c in pool:
        if c.get("enabled") is False:
            continue
        if c.get("ats_type") in ADAPTERS:
            continue
        name = c["company_name"]
        href = c.get("career_url") or ""
        out.append({
            "company": name,
            "kind": c.get("ats_type") or "unknown",
            "career_url": href,
            "links": {k: v.format(q=quote(name)) for k, v in SEARCH_LINKS.items()},
        })
    return out


# ---------------- 抓取 ----------------

def _get(url: str, timeout: int = 20) -> str:
    import requests
    r = requests.get(url, timeout=timeout, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120 Safari/537.36"})
    r.raise_for_status()
    return r.text


def fetch_zhiye(src: dict) -> list[dict]:
    """详情接口：/api/Jobad/GetJobAdDetail（列表已由 job_radar 抓过，这里补正文）。"""
    import requests
    body = {"JobAdId": None}
    url = f"{src['base']}/api/Jobad/GetJobAdPageList"
    _cat = src["category"]
    _cat = [_cat] if str(_cat).isdigit() else _cat  # zhiye：数字分类传数组，campus 等字符串原样传
    resp = requests.post(url, json={"Category": _cat, "PageIndex": 0, "PageSize": 100,
                                    "KeyWords": "", "SpecialType": 0,
                                    "PortalId": src["portal_id"], "DisplayFields": []},
                         timeout=25, headers={"User-Agent": "Mozilla/5.0"})
    resp.raise_for_status()
    data = resp.json().get("Data") or []
    out = []
    for j in data:
        out.append({
            "company": src["company"],
            "title": (j.get("JobAdName") or "").strip(),
            "city": (j.get("LocNames") or "").strip(),
            "duty": re.sub(r"<[^>]+>", " ", j.get("Duty") or "").strip(),
            "require": re.sub(r"<[^>]+>", " ", j.get("Require") or "").strip(),
            "url": f"{src['base']}/campusxq?jobId={j.get('JobAdId')}",
            "source": "zhiye",
        })
    return out


def fetch_html_list(src: dict) -> list[dict]:
    html = _get(src["url"])
    rows = re.findall(r'href="(/campusxq\?jobId=[^"]+)"(.*?)</a>', html, flags=re.S)
    out = []
    for href, body in rows:
        cells = [re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"<span[^>]*>(.*?)</span>", body, flags=re.S)]
        if len(cells) < 2:
            continue
        out.append({"company": src["company"], "title": cells[1], "city": cells[3] if len(cells) > 3 else "",
                    "duty": "", "require": cells[2] if len(cells) > 2 else "",
                    "url": src["url"].split("/campus")[0] + href, "source": "html_list"})
    return out


def fetch_hotjob(src: dict) -> list[dict]:
    import requests
    url = f"{src['base']}/wecruit/positionInfo/listPosition/{src['su']}?iSaJAx=isAjax&request_locale=zh_CN"
    params = {"recruitType": 1, "currentPage": 1, "pageSize": 100}
    hdr = {"User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest"}
    r = requests.post(url, data=params, timeout=25, headers=hdr)
    if r.status_code == 405:          # 部分租户（立讯/紫光）只认 GET
        r = requests.get(url, params=params, timeout=25, headers=hdr)
    r.raise_for_status()
    j = r.json()
    rows = ((j.get("data") or {}).get("pageForm") or {}).get("pageData") or []
    return [{"company": src["company"], "title": (r_.get("postName") or "").strip(),
             "city": (r_.get("workPlaceStr") or "").strip(),
             "duty": "", "require": (r_.get("postTypeName") or "").strip(),
             "url": f"{src['base']}/SU/{src['su']}/pb/school.html", "source": "hotjob"} for r_ in rows]


def fetch_moka(src: dict) -> list[dict]:
    """Moka 门户：JS 渲染列表，抓 a[href*="#/job/"] 卡片的标题/城市。"""
    from playwright.sync_api import sync_playwright
    base = src["url"].split("#")[0]
    hash_part = "#" + src["url"].split("#", 1)[1] if "#" in src["url"] else "#/jobs"
    out, seen = [], set()
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception:
            browser = p.chromium.launch(channel="msedge")
        pg = browser.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                                        "(KHTML, like Gecko) Chrome/120 Safari/537.36")
        pg.goto(base + hash_part, timeout=60000, wait_until="domcontentloaded")
        pg.wait_for_timeout(5000)
        for _ in range(6):
            pg.mouse.wheel(0, 4000)
            pg.wait_for_timeout(1200)
        cards = pg.evaluate("""() => [...document.querySelectorAll('a[href*="#/job/"]')].map(a => ({
            href: a.getAttribute('href') || '', txt: (a.innerText || '').trim()}))""")
        browser.close()
    city_re = re.compile(r"北京|上海|深圳|广州|杭州|南京|苏州|成都|武汉|西安|合肥|天津|重庆|"
                         r"长沙|郑州|厦门|青岛|大连|无锡|宁波|东莞|佛山|珠海|香港|新加坡")
    for c in cards:
        href = (c.get("href") or "").strip()
        lines = [x.strip() for x in (c.get("txt") or "").split("\n") if x.strip()]
        if not href or not lines:
            continue
        title = ""
        for x in lines:
            if len(x) >= 5 and not x.startswith(("职位描述", "投递", "收藏")):
                title = re.sub(r"^城市\s*", "", x)[:90]
                break
        if not title or title in seen:
            continue
        seen.add(title)
        city = next((x for x in lines if x != title and city_re.search(x) and len(x) <= 24), "")
        link = href if href.startswith("http") else base + href
        out.append({"company": src["company"], "title": title, "city": city,
                    "duty": " / ".join(lines[1:4])[:400], "require": "", "url": link,
                    "source": "moka"})
    return out


def fetch_feishu(src: dict) -> list[dict]:
    """飞书招聘门户：复用 job_radar 的 scan_feishu（拦截 search/job/posts 响应）。"""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from job_radar import scan_feishu  # noqa: E402
    rows = scan_feishu({"name": src["company"], "url": src["url"], "label": ""})
    out = []
    for r in rows:
        link = (r.get("links") or [src["url"]])[0]
        out.append({"company": r.get("company", src["company"]),
                    "title": (r.get("title") or "").strip(),
                    "city": (r.get("city") or "").strip(),
                    "duty": (r.get("duty") or "")[:1200],
                    "require": "",
                    "url": link, "source": "feishu"})
    return out


FETCH = {"zhiye": fetch_zhiye, "html_list": fetch_html_list,
         "hotjob": fetch_hotjob, "moka": fetch_moka, "feishu": fetch_feishu}


def scan(sources: list[dict], only: str | None = None) -> dict:
    if only:
        sources = [s for s in sources if s["company"] == only]
    result = {"built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "companies_total": len(sources), "ok": [], "failed": [], "jobs": []}
    def one(s):
        fn = FETCH.get(s["kind"])
        if not fn:
            return s["company"], "skipped", []
        try:
            return s["company"], "ok", fn(s)
        except Exception as e:  # noqa: BLE001
            return s["company"], f"failed: {type(e).__name__}: {e}", []
    with ThreadPoolExecutor(max_workers=6) as ex:
        for company, status, jobs in ex.map(one, sources):
            if status == "ok":
                result["ok"].append({"company": company, "jobs": len(jobs)})
                result["jobs"].extend(jobs)
            else:
                result["failed"].append({"company": company, "error": status})
    # 去重（同公司同标题同城市）
    seen, uniq = set(), []
    for j in result["jobs"]:
        key = (j["company"], j["title"], j["city"])
        if key in seen:
            continue
        seen.add(key)
        j["key"] = hashlib.sha1(f"{key}".encode()).hexdigest()[:12]
        j["family"] = family_of(j.get("title"))
        uniq.append(j)
    result["jobs"] = uniq
    result["job_count"] = len(uniq)
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--company")
    args = ap.parse_args(argv)

    pool = load_pool()
    direct = direct_sources(pool)
    entry = entry_only(pool)

    if args.list or not args.scan:
        print(f"公司池 {len(pool)} 家：可直抓 {len(direct)} 家 / 只给入口 {len(entry)} 家")
        for d in direct:
            print(f"  直抓  {d['company']:<12} {d['kind']}")
        for e in entry[:12]:
            print(f"  入口  {e['company']:<12} {e['kind']}")
        if len(entry) > 12:
            print(f"  …… 其余 {len(entry) - 12} 家只给入口")
        return 0

    result = scan(direct, args.company)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"公司 {result['companies_total']} 家，成功 {len(result['ok'])}，失败 {len(result['failed'])}，"
          f"岗位 {result['job_count']} 条 → {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
