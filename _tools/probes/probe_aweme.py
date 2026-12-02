# -*- coding: utf-8 -*-
"""打开抖音作品页，截图 + 抓 desc/图片/视频地址，用于识别角色形象。"""
import io, json, os, re, sys, time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(r"D:\工程\面试题库")
OUT = ROOT / "_cache" / "naidou_probe"
OUT.mkdir(parents=True, exist_ok=True)
AID = sys.argv[1] if len(sys.argv) > 1 else "7700549171200685497"
URL = f"https://www.douyin.com/video/{AID}"

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True,
                          args=["--disable-blink-features=AutomationControlled"])
    ctx = b.new_context(user_agent=UA, viewport={"width": 1280, "height": 1600},
                        locale="zh-CN")
    page = ctx.new_page()
    got = {}
    def on_resp(r):
        u = r.url
        if "/aweme/v1/web/aweme/detail/" in u:
            try:
                got.setdefault("detail", []).append(r.json())
            except Exception:
                pass
    page.on("response", on_resp)
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(9000)
    page.screenshot(path=str(OUT / "page.png"), full_page=False)
    html = page.content()
    io.open(OUT / "page.html", "w", encoding="utf-8").write(html)
    title = page.title()
    imgs = page.eval_on_selector_all("img", "els => els.map(e => e.currentSrc || e.src).filter(Boolean)")
    vids = page.eval_on_selector_all("video", "els => els.map(e => e.currentSrc || '').filter(Boolean)")
    descs = page.eval_on_selector_all("[data-e2e='video-desc'], [data-e2e='detail-video-desc'], h1",
                                      "els => els.map(e => e.innerText).filter(Boolean)")
    data = {"aid": AID, "url": URL, "title": title, "descs": descs,
            "imgs": imgs[:40], "videos": vids[:5],
            "detail_ok": bool(got.get("detail"))}
    io.open(OUT / "probe.json", "w", encoding="utf-8").write(json.dumps(data, ensure_ascii=False, indent=1))
    print("title:", title)
    print("descs:", descs[:3])
    print("imgs:", len(imgs), "videos:", len(vids), "detail:", data["detail_ok"])
    b.close()
