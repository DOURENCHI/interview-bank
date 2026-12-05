# -*- coding: utf-8 -*-
"""门户发现器：从公司池里「已填 career_url 但还没识别平台」的公司，自动找出真正的招聘门户。

思路（不猜、只认能找到的证据）：
  1. 拉官网/招聘页 HTML（含跟随常见招聘子域）；
  2. 正则找平台指纹：zhiye / hotjob / mokahr / feishu-hire / ats-apply / 自建 jobs 路径；
  3. 对找到的 zhiye 页再抽 portal_id 并试列表接口，能出岗位才算「可直抓」；
  4. 结果写 companies/_portal_discovery.json，供人工抽检 + 回填 radar_companies.json。

用法：python tools/discover_portals.py [--limit 50] [--apply]
"""
from __future__ import annotations

import argparse
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POOL = ROOT / "companies" / "radar_companies.json"
OUT = ROOT / "companies" / "_portal_discovery.json"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}

PAT = [
    ("zhiye", re.compile(r"https?://([a-z0-9-]+)\.zhiye\.com([^\"'\s]*)", re.I)),
    ("hotjob", re.compile(r"https?://([a-z0-9.-]+hotjob\.cn)([^\"'\s]*)", re.I)),
    ("moka", re.compile(r"https?://app\.mokahr\.com/(?:campus-recruitment|su)/([^\"'\s]+)", re.I)),
    ("feishu", re.compile(r"https?://([a-z0-9-]+)\.[a-z0-9-]*feishu[^\"'\s]*/?", re.I)),
]


def fetch(url: str, timeout: int = 20) -> str:
    import requests
    r = requests.get(url, timeout=timeout, headers=UA)
    r.raise_for_status()
    r.encoding = r.apparent_encoding or r.encoding
    return r.text


def probe_zhiye(base: str) -> tuple[str, int]:
    """拿到 portal_id 并试一次列表；返回 (portal_id, count)。"""
    import requests
    try:
        html = fetch(base.rstrip("/") + "/campus")
    except Exception:
        return "", 0
    ids = re.findall(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", html, re.I)
    api = base.rstrip("/") + "/api/Jobad/GetJobAdPageList"
    for pid in dict.fromkeys(ids):
        for cat in ("campus", "2"):
            try:
                r = requests.post(api, json={"Category": [cat], "PageIndex": 0, "PageSize": 5,
                                             "KeyWords": "", "SpecialType": 0,
                                             "PortalId": pid, "DisplayFields": []},
                                  timeout=20, headers=UA)
                cnt = int((r.json() or {}).get("Count") or 0)
                if cnt:
                    return pid, cnt
            except Exception:
                continue
    return "", 0


def probe_hotjob(host: str, su: str) -> int:
    import requests
    try:
        r = requests.post(f"https://{host}/wecruit/positionInfo/listPosition/{su}"
                          "?iSaJAx=isAjax&request_locale=zh_CN",
                          data={"recruitType": 1, "currentPage": 1, "pageSize": 5},
                          timeout=20, headers=UA)
        return int(((r.json().get("data") or {}).get("pageForm") or {}).get("totalRows") or 0)
    except Exception:
        return 0


def one(c: dict) -> dict:
    name = c["company_name"]
    hit = {"company": name, "career_url": c.get("career_url") or "", "found": []}
    urls = [c.get("career_url")] if c.get("career_url") else []
    for u in urls:
        try:
            html = fetch(u)
        except Exception as e:  # noqa: BLE001
            hit["error"] = f"{type(e).__name__}: {e}"
            continue
        for kind, pat in PAT:
            for m in pat.finditer(html):
                host = m.group(0).rstrip("/")
                if kind == "zhiye":
                    base = f"https://{m.group(1)}.zhiye.com"
                    if any(f["url"] == base for f in hit["found"]):
                        continue
                    pid, cnt = probe_zhiye(base)
                    if cnt:
                        hit["found"].append({"kind": "zhiye", "url": base + "/campus",
                                             "portal_id": pid, "count": cnt})
                elif kind == "moka":
                    url = f"https://app.mokahr.com/campus-recruitment/{m.group(1)}"
                    if not any(f["url"] == url for f in hit["found"]):
                        hit["found"].append({"kind": "moka", "url": url})
                elif kind == "hotjob":
                    full = m.group(0)
                    su = re.search(r"SU[0-9a-f]{20,}", full, re.I)
                    if not su:
                        inner = re.search(r"SU[0-9a-f]{20,}", html, re.I)
                        su = inner
                    if su:
                        suid = su.group(0).upper()
                        url = f"https://{m.group(1)}/SU{suid[2:]}/pb/school.html"
                        if not any(f["url"] == url for f in hit["found"]):
                            cnt = probe_hotjob(m.group(1), suid)
                            if cnt:
                                hit["found"].append({"kind": "hotjob", "url": url, "su": suid, "count": cnt})
        if hit["found"]:
            break
    return hit


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=200)
    args = ap.parse_args(argv)
    pool = json.loads(POOL.read_text(encoding="utf-8"))["companies"]
    todo = [c for c in pool
            if c.get("enabled") is not False
            and (c.get("ats_type") or "unknown") not in ("zhiye", "hotjob", "moka", "html_list")
            and c.get("career_url")][: args.limit]
    print(f"待发现 {len(todo)} 家（有 career_url 的未识别公司）")
    res = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        for hit in ex.map(one, todo):
            res.append(hit)
            tag = "✅" if hit["found"] else "—"
            print(f"{tag} {hit['company']:<12} {hit['found'][0]['url'] if hit['found'] else hit.get('error','')[:60]}")
    data = {"built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "total": len(res), "found": sum(1 for x in res if x["found"]), "items": res}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n发现 {data['found']}/{data['total']} 家 → {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
