import io, json, os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(r"D:\工程\面试题库")
OUT = ROOT / "_cache" / "naidou_probe"
AID = "7700549171200685497"
URL = f"https://www.douyin.com/video/{AID}"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
st = ROOT / "_cache" / "douyin_profile" / "storage.json"
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True,
                          args=["--disable-blink-features=AutomationControlled"])
    ctx = b.new_context(user_agent=UA, viewport={"width": 1400, "height": 1700},
                        locale="zh-CN", storage_state=str(st))
    page = ctx.new_page()
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(9000)
    page.screenshot(path=str(OUT / "page_login.png"))
    descs = page.eval_on_selector_all("[data-e2e='video-desc'], [data-e2e='detail-video-desc']", "e => e.map(x => x.innerText)")
    imgs = page.eval_on_selector_all("img", "els => els.map(e => e.currentSrc || e.src).filter(Boolean)")
    data = {"descs": descs, "imgs": imgs[:30], "title": page.title()}
    io.open(OUT / "probe_login.json", "w", encoding="utf-8").write(json.dumps(data, ensure_ascii=False, indent=1))
    print("title:", page.title())
    print("desc:", descs[:2])
    print("imgs:", len(imgs))
    print("first imgs:", imgs[:6])
    b.close()
