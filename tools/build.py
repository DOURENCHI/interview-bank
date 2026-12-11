#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 content/**.md 编译成单文件题库网页 dist/bank.html。

零依赖：自己解析 frontmatter、自己渲染 Markdown，不需要 pyyaml / markdown。
产物是单个 HTML，双击即开，手机可用，可直接托管到 GitHub Pages。
"""
from __future__ import annotations

import html
import csv
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
DIST = ROOT / "dist"

MODULE_NAME = {
    "project": "项目深挖", "cpp": "C++",
    "algo": "算法机考", "deploy": "模型部署", "ros2": "ROS2",
    "imaging": "医学影像", "robot": "机器人学",
    "hardware": "硬件嵌入式", "cv_pytorch": "深度学习",
    "python": "Python", "backend": "后端基础",
    "agent": "Agent 应用",
    "scene": "场景系统设计", "ai_native": "AI-Native 能力",
    "career": "薪资和路线分享", "embodied": "具身智能",
    "ai_infra": "AI Infra", "stm32h747": "车载中控", "cs_basics": "计算机基础",
    "mech_auto": "机械与汽车",
    "gongkao": "公务员考试",
}
MODULE_ORDER = list(MODULE_NAME)
PRI_ORDER = {"P0": 0, "P1": 1, "P2": 2}


# ------------------------------------------------------------------ 解析

def parse_fm(text: str) -> tuple[dict, str]:
    """极简 YAML frontmatter 解析，只支持本项目用到的 key: value / key: [a, b]"""
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text
    head, body = text[3:end], text[end + 4:]
    meta: dict = {}
    for line in head.splitlines():
        line = line.rstrip()
        if not line or line.lstrip().startswith("#") or ":" not in line:
            continue
        k, _, v = line.partition(":")
        k, v = k.strip(), v.strip()
        # 带引号的值不做行内注释剥离：标题里可能有 "#include"、"# 和 ## 的区别"
        if v[:1] in ('"', "'"):
            v = v[1:-1] if v[-1:] == v[0] else v[1:]
        else:
            # 去掉行内注释，否则 `key: []  # 说明` 会被当成字符串
            v = re.sub(r"\s+#.*$", "", v).strip()
        if v.startswith("[") and v.endswith("]"):
            items = [x.strip().strip('"\'') for x in v[1:-1].split(",")]
            meta[k] = [x for x in items if x]
        else:
            meta[k] = v.strip('"\'')
    return meta, body.strip()


# ------------------------------------------------------------------ Markdown

def inline(s: str) -> str:
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    return s


def join_lines(buf: list[str]) -> str:
    """中文换行不加空格，中英之间保留一个空格。"""
    if not buf:
        return ""
    s = buf[0]
    for x in buf[1:]:
        if not x:
            continue
        cjk_prev = bool(re.search(r"[\u4e00-\u9fff，。；：、）】]", s[-1:] if s else ""))
        cjk_next = bool(re.search(r"[\u4e00-\u9fff（【]", x[0]))
        s += x if (cjk_prev and cjk_next) else " " + x
    return s


def render_md(md: str) -> str:
    lines = md.splitlines()
    out: list[str] = []
    i, n = 0, len(lines)
    while i < n:
        ln = lines[i]
        s = ln.strip()

        # 内联 SVG：原样输出，不能转义（题卡插图用手写 SVG，不用位图）
        if s.startswith("<svg"):
            buf = []
            while i < n:
                buf.append(lines[i])
                if "</svg>" in lines[i]:
                    break
                i += 1
            out.append("\n".join(buf))
            i += 1
            continue

        # 代码块
        if s.startswith("```"):
            j = i + 1
            buf = []
            while j < n and not lines[j].strip().startswith("```"):
                buf.append(lines[j])
                j += 1
            out.append("<pre><code>" + html.escape("\n".join(buf)) + "</code></pre>")
            i = j + 1
            continue

        # 标题
        m = re.match(r"^(#{2,4})\s+(.*)$", s)
        if m:
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>")
            i += 1
            continue

        # 表格
        if s.startswith("|") and i + 1 < n and re.match(r"^\|[\s:|-]+\|?$", lines[i + 1].strip()):
            rows = []
            j = i
            while j < n and lines[j].strip().startswith("|"):
                rows.append(lines[j].strip())
                j += 1
            head = [c.strip() for c in rows[0].strip("|").split("|")]
            body = rows[2:]
            t = ["<table><thead><tr>"]
            t += [f"<th>{inline(c)}</th>" for c in head]
            t.append("</tr></thead><tbody>")
            for r in body:
                cells = [c.strip() for c in r.strip("|").split("|")]
                t.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells) + "</tr>")
            t.append("</tbody></table>")
            out.append("".join(t))
            i = j
            continue

        # 引用块
        if s.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append("<blockquote>" + inline(join_lines(buf)) + "</blockquote>")
            continue

        # 列表
        if re.match(r"^([-*]|\d+\.)\s+", s):
            ordered = bool(re.match(r"^\d+\.", s))
            tag = "ol" if ordered else "ul"
            items = []
            while i < n and re.match(r"^([-*]|\d+\.)\s+", lines[i].strip()):
                items.append(re.sub(r"^([-*]|\d+\.)\s+", "", lines[i].strip()))
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
            continue

        # 空行
        if not s:
            i += 1
            continue

        # 段落
        buf = []
        while i < n and lines[i].strip() and not re.match(
                r"^(#{2,4}\s|```|\||>|[-*]\s|\d+\.\s)", lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        if buf:
            out.append("<p>" + inline(join_lines(buf)) + "</p>")
        else:
            # 兜底：孤儿表格行（上一行非表格、自身被段落正则排除）等
            # 未被任何分支消费的行，强制前进一行，防止外层 while 死循环
            i += 1
    body_html = "\n".join(out)
    if "<svg" in body_html:
        # 题卡内联示意图：包一层可横向滚动的框，移动端按原尺寸(860)渲染，避免字号被缩到看不清
        body_html = re.sub(r"<svg\b.*?</svg>",
                      lambda m: '<div class="svgwrap">' + m.group(0) + "</div>",
                      body_html, flags=re.S)
    return body_html


# ------------------------------------------------------------------ 装载

def extract_anchor(body: str) -> str:
    """A2 锚点背诵卡：从卡面 md 提取「记忆锚点：xxx」句。

    格式变体（行首锚定，防正文里的「精确锚点/正则锚点」等术语误命中）：
      **记忆锚点**：xxx ／ 记忆锚点：**xxx** ／ **锚点：xxx** ／ 锚点：**xxx**
    """
    for line in body.splitlines():
        s = line.strip()
        if not re.match(r"^\*{0,2}(?:记忆)?锚点\*{0,2}[：:]", s):
            continue
        t = re.sub(r"^\*{0,2}(?:记忆)?锚点\*{0,2}[：:]\s*", "", s).strip()
        t = t.strip("*").strip().strip("「」").strip()
        return t[:120]
    return ""


def load_questions() -> list[dict]:
    def _section(bd, name):
        m = re.search(rf"^## {name}.*?\n(.*?)(?=^## |\Z)", bd, re.M | re.S)
        return m.group(1).strip() if m else ""

    qs = []
    for f in sorted(CONTENT.rglob("*.md")):
        meta, body = parse_fm(f.read_text(encoding="utf-8"))
        if not meta.get("id"):
            continue
        mod = meta.get("module") or f.parent.name
        _talk = _section(body, "口述答案")
        _fol = [re.sub(r"\*\*", "", x).strip() for x in
                re.findall(r"^\d+\.\s+(.+)$", _section(body, "高频追问"), re.M)]
        # 出现记录表的日期列（C2 近 30 天加权 / E4 按最近出现排序用）
        _dates = re.findall(r"^\|\s*(\d{4}-\d{2}-\d{2})", _section(body, "出现记录"), re.M)
        # 选择题：抽选项与正确项；答案区（口述答案起）包一层 .ansbox，供前端自测时折叠
        _choice = None
        _html = render_md(body)
        if meta.get("qtype") == "choice":
            _opts = re.findall(r"^-\s+\*\*([A-H])\.\*\*\s+(.+)$", body, re.M)
            _m = re.search(r"正确选项[：:]\s*([A-H](?:[\s/、]*[A-H])*)", body)
            if len(_opts) >= 2 and _m:
                _ok = re.findall(r"[A-H]", _m.group(1))
                _cut = _html.find("<h2>口述答案</h2>")
                if _cut > 0 and _ok:
                    _html = _html[:_cut] + '<div class="ansbox">' + _html[_cut:] + "</div>"
                    _choice = {"opts": [{"k": k, "t": t.strip()} for k, t in _opts], "ok": _ok}
                    # 题面里的纯选项列表加标记，自测卡在列表里隐藏它（选项由按钮接管）
                    _html = _html.replace("<ul>", '<ul class="plainopts">', 1)
        qs.append({
            "id": meta["id"],
            "title": meta.get("title", "(无标题)"),
            "module": mod,
            "moduleName": MODULE_NAME.get(mod, mod),
            "sub": meta.get("sub", ""),
            "priority": meta.get("priority", "P1"),
            "difficulty": int(meta.get("difficulty") or 2),
            "status": meta.get("status", "indexed"),
            "qtype": meta.get("qtype", "principle"),
            "roles": meta.get("roles", []),
            "companies": meta.get("companies", []),
            "tags": meta.get("tags", []),
            "appearances": meta.get("appearances", []),
            "sourceRef": meta.get("source_ref", ""),
            "sourceType": meta.get("source_type", "inferred"),
            "verifiedAt": str(meta.get("verified_at") or ""),
            # 证据等级（外部评审建议的 S1~S4，由 source_type 派生）
            "evidence": {
                "official": "S1", "upstream": "S1",
                "self_doc": "S2", "self_exp": "S2",
                "nowcoder": "S3", "video": "S3", "douyin": "S3",
            }.get(meta.get("source_type", "inferred"), "S4"),
            "html": _html,
            "choice": _choice,
            # 搜索用纯文本
            "plain": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)).strip(),
            # A2 锚点背诵：提取卡内的「记忆锚点/锚点」句（行首锚定，排除正文里的术语误命中）
            "anchor": extract_anchor(body),
            # B3 Anki 导出用：口述答案节 + 高频追问列表
            "talk": _talk,
            "follows": _fol,
            # 出现记录日期（YYYY-MM-DD 列表，倒序无所谓）
            "dates": _dates,
            # 主线导航：主卡上标 `branches: [名称:9609-9616, CAN:9605-9608]`，
            # 值支持多段用 + 连接（BOOT:9601-9604+9617-9618）
            "branches": meta.get("branches", []),
        })
    qs.sort(key=lambda q: (MODULE_ORDER.index(q["module"]) if q["module"] in MODULE_ORDER else 99,
                           PRI_ORDER.get(q["priority"], 9), q["id"]))
    return qs


# ------------------------------------------------------------------ 模板

PAGE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CareerOS 求职功能台 · __COUNT__ 题</title>
<style>
:root{
  --bg:#faf3e2; --soft:#f3e9d2; --paper:#fffcf3; --line:#dbcba5;
  --tx:#2d2a21; --muted:#665c49; --blue:#1b5e8c; --green:#2e6b3e;
  --red:#a63a2e; --orange:#9a5a12; --purple:#6b4fa8; --yellow:#6f5520;
  --accent:#1b5e8c;
  --hover:#fdf8ea; --hover2:#f3ede0;
}
/* D1 暗色模式：变量整体翻转 + 浅底徽章批量子集覆盖 */
html[data-theme=dark]{
  --bg:#1c1a16; --soft:#26231d; --paper:#232019; --line:#3d382e;
  --tx:#e8e2d4; --muted:#a89f8c; --blue:#7db3dd; --green:#8cc79a;
  --red:#e08a7c; --orange:#dcb26b; --purple:#b79ce0; --yellow:#d6c37e;
  --accent:#7db3dc;
  --hover:#2e2a22; --hover2:#2b2820;
  --campus:#7db3dd; --campus-bg:#1f2630; --campus-line:#33506b;
  --intern:#8cc79a; --intern-bg:#1e2a20; --intern-line:#35573f;
  --social:#dcb26b; --social-bg:#2d2718; --social-line:#5c4c26;
  --unknown:#a89f8c; --unknown-bg:#26231d; --unknown-line:#454033;
  --shadow:0 1px 2px rgba(0,0,0,.4);
  --shadow-h:0 8px 22px rgba(0,0,0,.5);
}
html[data-theme=dark] .evS1,html[data-theme=dark] .rscore.m4,
html[data-theme=dark] .rscore.hi,html[data-theme=dark] .tstat.done{color:#8cc79a;background:#1e2a20;border-color:#35573f}
html[data-theme=dark] .evS2,html[data-theme=dark] .rscore.m3,
html[data-theme=dark] .fpill{color:#7db3dd;background:#1f2630;border-color:#33506b}
html[data-theme=dark] .evS3,html[data-theme=dark] .rscore.mid,
html[data-theme=dark] .tstat.doing,html[data-theme=dark] .cbadge.social{color:#d6c37e;background:#2d2718;border-color:#5c4c26}
html[data-theme=dark] .evS4{color:#a89f8c;background:#26231d;border-color:#454033}
html[data-theme=dark] .rscore.m12,html[data-theme=dark] .tag.appear,
html[data-theme=dark] .tbadge.gap,html[data-theme=dark] .tsec .schip.zero,
html[data-theme=dark] .elc.bad{color:#e08a7c;background:#2d1f1b;border-color:#5c3a30}
html[data-theme=dark] .cbadge.campus{color:#7db3dd;background:#1f2630;border-color:#33506b}
html[data-theme=dark] .cbadge.intern{color:#8cc79a;background:#1e2a20;border-color:#35573f}
html[data-theme=dark] .pri.P2{background:#4a453a}
html[data-theme=dark] .body pre{background:#262219}
html[data-theme=dark] .nccard[open]{background:#26231d}
*{box-sizing:border-box}
.tagcloud{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:baseline}
.tagcloud .tcloud{cursor:pointer;border:1px solid var(--line);background:var(--paper);border-radius:6px;padding:2px 8px;line-height:1.6}
.tagcloud .tcloud:hover{background:var(--hover);border-color:var(--blue)}
body{margin:0;background:var(--bg);color:var(--tx);
  font:16px/1.75 -apple-system,"PingFang SC","Microsoft YaHei","Noto Sans SC",sans-serif;}
.wrap{max-width:1060px;margin:0 auto;padding:0 16px 80px}
header{padding:28px 0 12px;border-bottom:2px solid var(--line);margin-bottom:16px}
h1{margin:0 0 6px;font-size:24px;letter-spacing:.5px}
.meta{color:var(--muted);font-size:13px}
.bar{position:sticky;top:0;z-index:9;background:var(--bg);
  padding:10px 0;border-bottom:1px solid var(--line);display:flex;flex-wrap:wrap;gap:8px}
input[type=search],select{
  font:14px/1.6 inherit;color:var(--tx);background:var(--paper);
  border:1px solid var(--line);border-radius:8px;padding:7px 10px;outline:none}
input[type=search]{flex:1 1 240px;min-width:180px}
input[type=search]:focus,select:focus{border-color:var(--blue)}
#mod[multiple]{display:none}
.modchips{display:flex;flex-wrap:wrap;gap:6px;flex:1 1 100%;margin-top:6px}
@media (max-width:700px){.modchips{flex-wrap:nowrap;overflow-x:auto;padding-bottom:4px;-webkit-overflow-scrolling:touch;mask-image:linear-gradient(to right,#000 88%,transparent 100%);-webkit-mask-image:linear-gradient(to right,#000 88%,transparent 100%)}.modchips .mchip{flex:0 0 auto}}
.mchip{font:13px/1.1 inherit;color:var(--tx);background:var(--paper);border:1px solid var(--line);border-radius:999px;padding:6px 11px;cursor:pointer}
.mchip b{font-weight:600;opacity:.55;margin-left:2px}
.mchip:hover{border-color:var(--blue)}
.mchip.on{background:var(--blue);border-color:var(--blue);color:#fff}
.mchip.on b{opacity:.8}
#mod[multiple] option{padding:5px 8px;border-radius:5px}
#mod[multiple] option:checked{background:var(--blue);color:#fff}
label.chk{display:flex;align-items:center;gap:5px;font-size:13px;color:var(--muted);
  background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:7px 10px;cursor:pointer}
.q{background:var(--paper);border:1px solid var(--line);border-radius:10px;
  margin:10px 0;overflow:hidden}
.qh{display:flex;align-items:flex-start;gap:8px;padding:12px 14px;cursor:pointer;
  user-select:none;flex-wrap:wrap}
.qh:hover{background:var(--hover)}
.pid{font:12px/1 ui-monospace,Consolas,monospace;color:var(--muted);
  background:var(--soft);padding:4px 6px;border-radius:5px;margin-top:4px}
.pri{font-size:11px;font-weight:700;padding:3px 7px;border-radius:5px;margin-top:5px;color:#fff}
.pri.P0{background:var(--red)} .pri.P1{background:var(--orange)} .pri.P2{background:#8a8378}
.qt{flex:1 1 320px;font-size:15.5px;font-weight:600;line-height:1.55;margin-top:2px}
.tag{font-size:11px;color:var(--muted);border:1px solid var(--line);
  border-radius:5px;padding:2px 6px;margin-top:5px;white-space:nowrap}
.tag.appear{color:var(--red);border-color:#d9a89f;background:#fdf1ee}
.body{display:none;padding:2px 16px 16px;border-top:1px dashed var(--line)}
.q.open .body{display:block}
mark{background:#ffe58a;color:inherit;border-radius:2px;padding:0 1px}
html[data-theme=dark] mark{background:#6b5a20;color:#fff}
.body h2{font-size:15px;color:var(--blue);margin:18px 0 6px;
  padding-left:9px;border-left:3px solid var(--blue)}
.body h3{font-size:14px;margin:14px 0 4px}
.body p{margin:6px 0}
.body ul,.body ol{margin:6px 0;padding-left:22px}
.body li{margin:3px 0}
.body blockquote{margin:8px 0;padding:8px 12px;background:var(--soft);
  border-left:3px solid var(--yellow);border-radius:0 6px 6px 0;color:var(--tx);font-size:14.5px}
.body code{background:var(--soft);border:1px solid var(--line);border-radius:4px;
  padding:1px 5px;font:13px/1.5 ui-monospace,Consolas,monospace}
.body pre{background:var(--soft);border:1px solid var(--line);border-radius:8px;
  padding:12px;overflow:auto}
.body pre code{background:none;border:0;padding:0}
.body table{border-collapse:collapse;width:100%;margin:8px 0;font-size:14px}
.body .svgwrap{overflow-x:auto;margin:8px 0;border-radius:10px;-webkit-overflow-scrolling:touch}
.body .svgwrap svg{display:block;width:100%;height:auto;margin:0;padding:0;border:0;background:transparent;border-radius:8px}
@media (max-width:700px){
  .body .svgwrap{border:1px solid var(--hair);background:#FFFCF3;padding:0 0 4px}
  .body .svgwrap::before{content:"← 左右滑动看图 →";display:block;position:sticky;left:0;width:100%;padding:5px 10px;font-size:11px;color:#8a8375;background:#FFFCF3;border-bottom:1px solid #efe6d2}
  .body .svgwrap svg{width:860px;max-width:none;padding:6px;background:#FFFCF3}
}
.body th,.body td{border:1px solid var(--line);padding:6px 9px;text-align:left}
.body th{background:var(--soft)}
.body svg{width:100%;height:auto;display:block;margin:14px 0;
  border:1px solid var(--line);border-radius:8px;background:var(--paper)}
.todo{color:#a63a2e;font-style:italic}
.wrongmark{font-size:12px;color:var(--red);border:1px solid var(--red);
  border-radius:5px;padding:2px 7px;margin-top:4px;cursor:pointer;background:transparent}
.wrongmark.on{background:var(--red);color:#fff}
.empty{text-align:center;color:var(--muted);padding:60px 0}
#mockov{position:fixed;inset:0;background:rgba(45,42,33,.45);z-index:50;
  display:flex;align-items:center;justify-content:center}
.mpanel{width:min(720px,92vw);max-height:86vh;overflow:auto;background:var(--bg);
  border:1px solid var(--line);border-radius:12px;padding:20px 24px;
  box-shadow:0 12px 40px rgba(0,0,0,.25)}
.mhead{display:flex;align-items:center;gap:12px;margin-bottom:12px}
.mrow{margin:10px 0;display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.mnote{font-size:12px;color:var(--muted);line-height:1.7;margin-top:10px}
/* —— 牛客宝典考点地图 —— */
.tutpanel{margin:12px 0 14px}
.tutpanel .rhead{flex-wrap:wrap}
.tuttabs{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:8px 0 12px}
.tuttabs .tchip{font:13px/1.6 inherit;border:1px solid var(--line);background:var(--soft);
  color:var(--tx);border-radius:999px;padding:5px 12px;cursor:pointer}
.tuttabs .tchip.on{background:linear-gradient(180deg,#fffdf7,#eaf1fb);border-color:var(--campus);
  color:var(--campus);font-weight:700;box-shadow:inset 0 -2px 0 var(--campus)}
.tlist{display:flex;flex-direction:column;gap:8px}
.tch{border:1px solid var(--line);border-left:4px solid var(--unknown-line);border-radius:10px;
  background:var(--paper);padding:9px 12px}
.tch.w3{border-left-color:var(--red)}
.tch.w2{border-left-color:var(--orange)}
.tch.w1{border-left-color:var(--unknown)}
.tch.na{background:var(--soft)}
.tch-top{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}
.tch-name{font-weight:700;font-size:15px}
.tch-no{font-size:11px;color:var(--muted)}
.tch-em{font-size:12px;color:var(--muted)}
.tch-w{margin-left:auto;color:var(--red);letter-spacing:1px;font-size:12px;white-space:nowrap}
.tch-mid{display:flex;align-items:center;gap:10px;margin-top:6px;flex-wrap:wrap;font-size:12px;color:var(--muted)}
.tch-mid b{color:var(--tx)}
.tch-mid .rbar2{width:90px}
.tch-act{margin-left:auto;display:flex;gap:6px;flex-wrap:wrap;align-items:center}
.tbadge{font-size:11px;border-radius:999px;padding:2px 8px;border:1px solid var(--line);
  color:var(--muted);background:var(--soft);white-space:nowrap}
.tbadge.gap{color:var(--red);border-color:#e0b4a8;background:#fdeeea}
.tbadge.zero{color:var(--orange);border-color:#e3c98a;background:var(--social-bg)}
.tbadge.mid{color:var(--blue);border-color:var(--campus-line);background:var(--campus-bg)}
.tbadge.ok{color:var(--green);border-color:var(--intern-line);background:var(--intern-bg)}
.tsec{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px;padding-top:8px;border-top:1px dashed var(--line)}
.tsec .schip{font-size:11px;color:var(--muted);border:1px solid var(--line);border-radius:6px;
  padding:2px 7px;background:var(--soft)}
.tsec .schip b{color:var(--tx)}
.tsec .schip[data-tids]{cursor:pointer}
.tsec .schip[data-tids]:hover{border-color:var(--campus);color:var(--campus)}
.tsec .schip.zero{color:var(--red);border-color:#e0b4a8;background:#fdeeea}
.tutfoot{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:12px;padding-top:10px;
  border-top:1px solid var(--line)}
.tutbanner{display:flex;align-items:center;gap:8px;background:var(--campus-bg);
  border:1px solid var(--campus-line);color:var(--campus);border-radius:8px;padding:6px 10px;
  font-size:13px;margin-top:8px}
.tutbanner[hidden]{display:none}
.tutbanner button{border:0;background:transparent;color:inherit;font-size:17px;cursor:pointer;
  line-height:1;padding:0 2px}
/* —— 岗位适配度五维（V2.0） —— */
.dgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px;margin:4px 0 10px}
.dgrid .scard{cursor:pointer;transition:transform .12s,box-shadow .12s,border-color .12s}
.dgrid .scard:hover{transform:translateY(-1px);box-shadow:var(--shadow-h)}
.dgrid .scard.on{border-color:var(--campus);box-shadow:inset 0 -3px 0 var(--campus)}
.dgrid .scard small{display:block}
.dgrid .scard em{font-style:normal;font-size:11px;color:var(--muted);display:block;margin-top:2px}
.dtag.hi{background:var(--intern-bg);border-color:var(--intern-line);color:var(--green)}
.dtag.mid{background:var(--campus-bg);border-color:var(--campus-line);color:var(--campus)}
.dtag.lo{background:var(--soft);color:var(--muted)}
.jfilter{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin:0 0 10px}
.jfilter .rnum{margin-left:auto}
.jdsnip{max-width:360px;font-size:12px;color:var(--muted);line-height:1.65}
.jdsnip span{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.jcard .rtable th{white-space:nowrap}
.jcard .rtable td:nth-child(5),.jcard .rtable td:nth-child(6),.jcard .rtable td:nth-child(7){white-space:nowrap}
.elc{display:inline-flex;gap:4px;font-size:11px;border:1px solid var(--line);border-radius:6px;
  padding:1px 6px;margin:2px 4px 2px 0;background:var(--soft);color:var(--muted)}
.elc b{color:var(--tx)}
.elc.ok{border-color:var(--intern-line);background:var(--intern-bg);color:var(--green)}
.elc.bad{border-color:#e0b4a8;background:#fdeeea;color:var(--red)}
.elc.warn{border-color:var(--social-line);background:var(--social-bg);color:var(--orange)}
.elc.unknown{border-style:dashed;color:var(--muted)}
.tag.warn{background:var(--social-bg);border-color:var(--social-line);color:var(--orange)}
.tag.ok{background:#e7f6ec;border-color:#7cc99d;color:#1e7a44}
.mbranch{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 10px}
.mbranch b{font-size:12px;color:var(--muted);font-weight:600;margin-right:2px}
.mbranch button{font-size:12.5px;padding:4px 10px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--fg);cursor:pointer}
.mbranch .blocked{font-size:12.5px;color:var(--muted)}
.mbranch button:hover{border-color:var(--accent);color:var(--accent)}
.mqtitle{font-size:17px;font-weight:700;margin:14px 0;padding:12px 14px;
  background:var(--soft);border-left:4px solid var(--accent);border-radius:6px}
#m_follows{margin:12px 0;padding:10px 14px;background:var(--soft);border-radius:6px}
#m_follows .gl{font-size:11px;color:var(--muted)}
#m_follows li{margin:6px 0;font-size:13px;line-height:1.6}
.mhead b{font-size:15px}
.ev{font-size:10px;font-weight:700;border-radius:5px;padding:2px 5px;margin-top:5px;
  white-space:nowrap;border:1px solid transparent}
.evS1{color:#1a7f37;border-color:#1a7f37;background:#eaf5ec}
.evS2{color:#0550ae;border-color:#0550ae;background:#eaf1fb}
.evS3{color:#9a6700;border-color:#9a6700;background:#fdf6e0}
.evS4{color:#665c49;border-color:#c9bda0;background:#f3ecda}
.grade{display:flex;align-items:center;gap:6px;margin-top:14px;padding-top:10px;
  border-top:1px dashed var(--line)}
.grade .gl{font-size:11px;color:var(--muted)}
.gbtn{width:auto;padding:2px 10px;height:22px;border:1px solid var(--line);background:var(--bg);
  border-radius:5px;cursor:pointer;font-size:11px;color:var(--muted)}
.gbtn:hover{border-color:var(--accent)}
.gbtn.on{background:var(--accent);color:#fff;border-color:var(--accent)}
.gstat{font-size:11px;color:var(--muted)}
.mini{font-size:11px;padding:4px 8px;border:1px solid var(--line);background:var(--bg);
  border-radius:6px;cursor:pointer;color:var(--muted)}
.mini:hover{color:var(--accent);border-color:var(--accent)}
.selftest .body{border-left:3px solid var(--accent)}
#list .q.quiz:not(.done) .ansbox{display:none}
#list .q.quiz .plainopts{display:none}
.quizbox{margin:10px 0;padding:10px 12px;border:1px dashed var(--line);border-radius:10px;background:var(--soft)}
.quizbox .qhint{font-size:12px;color:var(--muted)}
.quizbox .qopts{display:flex;flex-direction:column;gap:6px;margin:8px 0}
.quizbox .qopt{text-align:left;font:14px/1.6 inherit;color:var(--tx);background:var(--paper);
  border:1px solid var(--line);border-radius:8px;padding:6px 10px;cursor:pointer}
.quizbox .qopt:hover{border-color:var(--accent)}
.quizbox .qopt.pick{border-color:var(--accent);background:var(--hover2)}
.quizbox .qopt.good{border-color:var(--green);background:rgba(46,107,62,.10)}
.quizbox .qopt.bad{border-color:var(--red);background:rgba(166,58,46,.10)}
.quizbox .qopt[disabled]{cursor:default;opacity:.92}
.quizbox .qact{display:flex;gap:8px;flex-wrap:wrap}
.quizbox .qact button{font:13px/1.6 inherit;border:1px solid var(--line);border-radius:8px;
  background:var(--paper);color:var(--tx);padding:4px 10px;cursor:pointer}
.quizbox .qmsg{margin-top:6px;font-size:13px;color:var(--muted)}
.quizbox .qok{color:var(--green);font-weight:700}
.quizbox .qno{color:var(--red);font-weight:700}
.quizbox .qans{margin-left:10px;color:var(--tx);font-weight:600}
.hint{font-size:12.5px;color:var(--muted);padding:8px 0 0}
.hint b{color:var(--blue)}
.hint .warn{color:var(--red)}
/* ---- 顶部学习数据 ---- */
.scards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin:12px 0 0}
.scard{background:var(--paper);border:1px solid var(--line);
  border-radius:10px;padding:8px 12px;cursor:pointer;transition:border-color .15s}
.scard:hover{border-color:var(--accent)}
.scard b{display:block;font-size:20px;line-height:1.25;font-variant-numeric:tabular-nums}
.rnum,.hitem .rscore,.prow .rnum,.mv b,.hmetrics b,#h_profs .rnum{font-variant-numeric:tabular-nums}
.scard small{font-size:12px;color:var(--muted)}
.scard.warn b{color:var(--red)}
.scard.good b{color:var(--green)}
/* ---- 快捷筛选 chips ---- */
.brow{display:flex;gap:8px;flex-wrap:wrap;flex:1 1 100%}
.chips{display:flex;gap:6px;flex-wrap:wrap;align-items:center}
.chip{font-size:13px;color:var(--muted);background:var(--paper);
  border:1px solid var(--line);border-radius:999px;padding:5px 14px;cursor:pointer}
.chip:hover{border-color:var(--accent);color:var(--accent)}
.chip.on{background:var(--accent);border-color:var(--accent);color:#fff}
.chips .csep{width:1px;height:18px;background:var(--line);margin:0 2px}
/* ---- 详细筛选折叠与条件 pills ---- */
.moref{flex:1 1 100%}
.moref summary{display:inline-flex;align-items:center;gap:6px;font-size:13px;
  color:var(--muted);cursor:pointer;list-style:none;padding:4px 2px;user-select:none}
.moref summary::-webkit-details-marker{display:none}
.moref summary::before{content:'▸';transition:transform .15s}
.moref[open] summary::before{transform:rotate(90deg)}
.moref[open] summary{color:var(--accent)}
.moref summary .fc{font-size:11px;background:var(--accent);color:#fff;
  border-radius:999px;padding:1px 7px;font-weight:700}
.fgrid{display:flex;gap:8px;flex-wrap:wrap;padding:8px 0 4px}
.fpills{display:flex;gap:6px;flex-wrap:wrap}
.fpill{font-size:12px;color:var(--blue);background:#eaf1fb;border:1px solid #b9cfe8;
  border-radius:999px;padding:3px 10px;display:inline-flex;align-items:center;gap:5px}
.fpill b{font-weight:600}
.fpill i{font-style:normal;cursor:pointer;color:#5f7ea6;font-size:14px;line-height:1}
.fpill i:hover{color:var(--red)}
/* ---- 题卡掌握状态 / 收起态追问提示 ---- */
.qdot{display:inline-flex;align-items:center;gap:5px;font-size:11px;color:var(--muted);
  margin-top:6px;white-space:nowrap}
.qdot i{width:8px;height:8px;border-radius:50%;background:#c9bda0;display:inline-block}
.qdot.weak i{background:var(--red)} .qdot.due i{background:#c9930a}
.qdot.ok i{background:var(--green)}
.qf{font-size:12px;color:var(--muted);padding:0 14px 10px;display:flex;gap:6px;align-items:center}
.qf .fi{background:var(--soft);border-radius:5px;padding:2px 8px}
.qmeta{font-size:12px;color:var(--muted);margin-top:16px;padding-top:8px;
  border-top:1px dashed var(--line);display:flex;gap:14px;flex-wrap:wrap;align-items:center}
.qmeta a{color:var(--blue);text-decoration:none}
.qmeta a:hover{text-decoration:underline}
/* F1 相关题互链 */
.relq{font-size:12px;color:var(--muted);margin-top:10px;display:flex;gap:6px;flex-wrap:wrap;align-items:center}
.relq .fi{background:var(--soft);border-radius:5px;padding:2px 8px}
.relq .rq{border:1px solid var(--line);border-radius:6px;padding:2px 8px;cursor:pointer;color:var(--tx)}
.relq .rq:hover{background:var(--hover);border-color:var(--blue);color:var(--blue)}
/* ---- 模拟面试作答框 ---- */
#m_note{width:100%;min-height:88px;font:14px/1.7 inherit;color:var(--tx);
  background:var(--paper);border:1px solid var(--line);border-radius:8px;
  padding:10px 12px;outline:none;resize:vertical}
#m_note:focus{border-color:var(--accent)}
/* ---- 快捷键提示与焦点高亮 ---- */
.keys{font-size:12px;color:var(--muted);text-align:center;padding:26px 0 6px}
.keys kbd{background:var(--soft);border:1px solid var(--line);border-bottom-width:2px;
  border-radius:5px;padding:1px 6px;font:11px ui-monospace,Consolas,monospace}
.q.foc{border-color:var(--accent);box-shadow:0 0 0 2px #1b5e8c26}
/* ---- 四视图导航 ---- */
.tabs{display:flex;gap:6px;margin-top:16px;flex-wrap:wrap}
.tab{font-size:14px;padding:8px 20px;border:1px solid var(--line);background:var(--paper);
  border-radius:9px;cursor:pointer;color:var(--muted)}
.tab:hover{border-color:var(--accent);color:var(--accent)}
.tab.on{background:var(--accent);color:#fff;border-color:var(--accent);font-weight:600}
.view{display:none}
.view.on{display:block}
.bootspin{width:34px;height:34px;margin:0 auto;border-radius:50%;border:3px solid #e5d9bd;border-top-color:#1f4e79;animation:bootspin 0.9s linear infinite}
@keyframes bootspin{to{transform:rotate(360deg)}}
/* ---- 首页 / 训练视图面板 ---- */
.hdate{font-size:13px;color:var(--muted);margin:14px 0 8px}
.quick{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:10px 0 14px}
.qcard{background:var(--paper);border:1px solid var(--line);border-radius:10px;
  padding:14px 16px;cursor:pointer;transition:border-color .15s}
.qcard:hover{border-color:var(--accent)}
.qcard b{display:block;font-size:15px;margin-bottom:3px}
.qcard small{font-size:12px;color:var(--muted);line-height:1.5;display:block}
.hgrid{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:14px 0}
/* 批量勾选与批量操作条 */
.qsel{width:15px;height:15px;margin-top:6px;accent-color:var(--acc);cursor:pointer;flex:0 0 auto}
#batchbar{display:none;position:sticky;top:0;z-index:6;gap:6px;align-items:center;flex-wrap:wrap;
  padding:8px 12px;margin:0 0 8px;border-radius:10px;background:var(--card);
  border:1px solid var(--line);box-shadow:var(--shadow);font-size:13px}
#batchbar b{color:var(--acc)}
#batchbar [data-b].arm{background:var(--acc);color:#fff;border-color:var(--acc);font-weight:600}
.tabs .tab{padding:8px 16px;font-size:14px}
.tabs .tab.on{box-shadow:0 1px 0 var(--acc) inset}
.only-phone{display:none}
@media(max-width:900px){.hgrid{grid-template-columns:1fr}}
.panel{background:var(--paper);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.panel h3{margin:0 0 8px;font-size:14px;color:var(--muted)}
.titem{display:flex;align-items:center;gap:10px;padding:10px 2px;
  border-bottom:1px dashed var(--line);cursor:pointer}
.titem:last-child{border-bottom:0}
.titem:hover b{color:var(--accent)}
.titem b{font-size:14px;flex:0 0 88px}
.tnote{font-size:12px;color:var(--muted);flex:1}
.tstat{font-size:11px;padding:2px 9px;border-radius:5px;white-space:nowrap}
.tstat.done{color:#1a7f37;background:#eaf5ec}
.tstat.doing{color:#9a5a12;background:#fdf3e4}
.tstat.todo{color:var(--muted);background:var(--soft)}
.prow{padding:9px 2px;border-bottom:1px dashed var(--line);cursor:pointer}
.prow:last-child{border-bottom:0}
.prow:hover b{color:var(--accent)}
.prow>b{display:block;font-size:14px;margin-bottom:4px}
.pbarw{font-size:12px;color:var(--muted);display:flex;align-items:center;gap:8px;margin:3px 0}
.pbar{display:inline-block;width:120px;height:9px;background:var(--soft);
  border-radius:5px;overflow:hidden;vertical-align:middle}
.pbar i{display:block;height:100%;background:var(--accent)}
.pbar.mas i{background:var(--green)}
.hitem{display:flex;align-items:center;gap:9px;padding:8px 2px;
  border-bottom:1px dashed var(--line);font-size:13px}
.hitem:last-child{border-bottom:0}
.hitem .pid{margin-top:0}
.hitem b{flex:1;font-weight:400;color:var(--tx);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.rscore.m4{color:#1a7f37;background:#eaf5ec}
.rscore.m3{color:#0550ae;background:#eaf1fb}
.rscore.m12{color:#a63a2e;background:#fdf1ee}
.hempty{font-size:12.5px;color:var(--muted);line-height:1.8}
.arow{font-size:13.5px;line-height:1.7;padding:5px 8px;border-bottom:1px dashed var(--line);cursor:pointer}
.arow:hover{background:var(--hover)}
.arow code{font:12px/1 ui-monospace,Consolas,monospace;color:var(--muted);
  background:var(--soft);padding:2px 5px;border-radius:4px;margin-right:8px}
.trgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px}
.trcard{background:var(--paper);border:1px solid var(--line);border-radius:10px;
  padding:13px 15px;cursor:pointer}
.trcard:hover{border-color:var(--accent)}
.trcard b{display:block;font-size:14.5px;margin-bottom:3px}
.trcard small{font-size:12px;color:var(--muted)}
.trcard .pbar{width:100%;margin-top:8px}
/* 分析视图：rpanel 由浮层改为平铺容器 */
#view-rep .rpanel{width:auto;max-height:none;background:transparent;
  border:0;padding:0;box-shadow:none;overflow:visible}
/* ---- 岗位视图 ---- */
.jrow{display:flex;gap:8px;flex-wrap:wrap}
.jrow input,.jrow select{flex:1 1 140px;font:14px/1.6 inherit;color:var(--tx);
  background:var(--paper);border:1px solid var(--line);border-radius:8px;
  padding:7px 10px;outline:none}
.jrow input:focus{border-color:var(--blue)}
.jcard{margin:0}
#joblist{display:flex;flex-direction:column;gap:10px}
.jcard .qh{padding:13px 14px}
.jcard .rscore{font-size:14px;margin-top:3px}
.jbody{padding:4px 16px 14px;border-top:1px dashed var(--line)}
.jlink{color:var(--blue)!important;text-decoration:none;cursor:pointer}
.jlink:hover{border-color:var(--blue)}
.rgrid2{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px}
.rcard2{background:var(--paper);border:1px solid var(--line);border-radius:10px;padding:11px 13px}
.rcard2 .rh{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.rcard2 .rt{font-size:14.5px;font-weight:600;margin:2px 0;line-height:1.5}
.rcard2 small{display:block;color:var(--muted);font-size:11.5px;margin-bottom:6px;line-height:1.6}
.pipe{display:flex;align-items:center;gap:6px;flex-wrap:wrap;margin:10px 0 2px}
.pipe .ps{display:flex;align-items:center;gap:6px;border:1px solid var(--line);border-radius:999px;
  padding:2px 10px;font-size:12.5px;background:var(--paper);cursor:pointer;color:var(--tx)}
.pipe .ps b{font-size:14px}
.pipe .ps.on{border-color:var(--accent);background:var(--soft);color:var(--accent)}
.pipe .arw{color:var(--muted);font-size:12px}
.pipe .pmeta{margin-left:auto;font-size:12px;color:var(--muted)}
.pstage.on{border-color:var(--accent);color:var(--accent)}
html[data-theme=dark] .pipe .ps{background:#1f242a}
html[data-theme=dark] .pipe .ps.on{background:#26313b}
/* ---- V1.8 公司 & 岗位总览（全部公司 / 校招·实习分类） ---- */
.cstat{display:flex;gap:10px;flex-wrap:wrap;margin:10px 0 14px}
.cstat .scard{flex:1 1 140px}
.cbar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:10px}
.cbar input[type=search]{flex:1 1 280px}
.chip.rst{color:var(--red);border-color:#d9a89f}
.chip.rst.act{background:var(--red);color:#fff;border-color:var(--red)}
#comp_more summary{cursor:pointer;user-select:none;color:var(--muted);font-size:13px;padding:4px 0}
#comp_more[open] summary{color:var(--accent)}
.ncfilter{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:8px 0 10px}
.ncfilter .chips{flex:1 1 100%}
.ncfilter select{font:13px/1.6 inherit;color:var(--tx);background:var(--paper);
  border:1px solid var(--line);border-radius:8px;padding:5px 8px}
.ncfilter select.ncsel{max-width:132px}
.nccard{background:var(--paper);border:1px solid var(--line);border-radius:8px;margin:6px 0;padding:8px 12px}
.nccard summary{cursor:pointer;display:flex;gap:8px;align-items:center;flex-wrap:wrap;list-style:none}
.nccard summary::-webkit-details-marker{display:none}
.nccard .nct{flex:1 1 100%;font-size:13.5px;font-weight:600;margin-top:3px}
.nccard[open] summary .nct{color:var(--accent)}
.ncb{padding:6px 0 2px 8px;border-top:1px dashed var(--line);margin-top:6px}
.nclist{margin:6px 0;padding-left:20px}
.nch{display:flex;gap:8px;align-items:flex-start;margin:4px 0;font-size:13px;line-height:1.6}
.nchq{flex:1}
.qref{font:11px ui-monospace,Consolas,monospace;color:#fff;background:var(--blue);
  border-radius:4px;padding:1px 6px;white-space:nowrap;text-decoration:none;margin-top:2px}
.qref:hover{background:#14486b}
.qref.near{background:#9a6700}
.qref.none{background:var(--soft);color:var(--muted)}
.tierhead td{background:#eef2f7;border-top:2px solid #d5dce6;font-weight:700;color:#1f3a5f;padding:50px 12px;font-size:14px}
.ctable tbody tr{vertical-align:top}
.ncq{max-width:380px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.cfilter .flab{font-size:12px;color:var(--muted);white-space:nowrap}
.cnote{font-size:12px;color:var(--muted);line-height:1.8;margin:6px 0 10px}
.ctable{font-size:12.5px}
.ctable th,.ctable td{padding:7px 9px;vertical-align:top}
.ctable th:last-child,.ctable td:last-child{min-width:118px}
.ctable tbody tr[data-coname]{cursor:pointer}
.ctable td small{display:block;color:var(--muted);font-size:11.5px;line-height:1.5}
.ctable tbody tr{cursor:default}
.ctable .jt{font-weight:600;font-size:13px;line-height:1.5}
.cbadge{display:inline-block;font-size:11px;font-weight:700;padding:2px 8px;
  border-radius:999px;white-space:nowrap}
.cbadge.campus{color:#1b5e8c;background:#eaf1fb;border:1px solid #b9cfe8}
.cbadge.intern{color:#2e6b3e;background:#eaf5ec;border:1px solid #b6d8bd}
.cbadge.social{color:#9a5a12;background:#fdf6e0;border:1px solid #e3c98a}
.cbadge.unknown{color:var(--muted);background:var(--soft);border:1px solid var(--line)}
.conf{font-size:10.5px;white-space:nowrap}
.conf.high{color:var(--green)} .conf.medium{color:var(--orange)}
.conf.low{color:var(--muted)} .conf.none{color:var(--red)}
.cjobrow.hs-saved,.cjobrow.hs-dismissed{opacity:.68}
.cjobrow.hs-dismissed .jt{text-decoration:line-through;text-decoration-color:#c9bda0}
.rechead{font-size:12.5px;font-weight:600;color:var(--ink);margin:10px 0 6px}
.recitem{display:flex;align-items:center;gap:8px;padding:7px 10px;border:1px solid var(--line);border-radius:8px;margin-bottom:6px;background:var(--card);font-size:13px;flex-wrap:wrap}
.recitem b{font-weight:600;flex:1;min-width:180px}
.recitem .pid{font-size:11.5px;color:var(--muted);border:1px solid var(--line);border-radius:5px;padding:1px 6px}
.recitem .rnum{font-size:12px;color:var(--muted)}
html[data-theme=dark] .recitem{background:#191d22;border-color:#2a3038}
.cempty{font-size:12.5px;color:var(--muted);padding:10px 2px}
/* ---- V2.2 模块折叠壳（岗位 tab 每块默认收起，展开后再看内部表格） ---- */
.cshell{background:var(--paper);border:1px solid var(--line);border-radius:12px;margin:0 0 10px;overflow:hidden}
.cshell>summary{cursor:pointer;display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:10px 14px;font-weight:700;font-size:14px;list-style:none;background:#fbfcfe}
.cshell>summary::-webkit-details-marker{display:none}
.cshell>summary::after{content:'▾';margin-left:auto;color:var(--muted);font-size:12px;font-weight:400;display:inline-block}
.cshell[open]>summary{border-bottom:1px dashed var(--line)}
.cshell[open]>summary::after{transform:rotate(180deg)}
.cshell>.cbody{padding:10px 14px 12px}
.cosub{margin:8px 0 4px;font-size:12px;font-weight:700;color:var(--muted)}
html[data-theme=dark] .cosub{color:#9aa7b4}
.rnew{margin-left:6px;font-size:10px;font-weight:700;color:#0a7a3d;background:#daf3e3;border-radius:8px;padding:1px 5px;letter-spacing:.5px}
html[data-theme=dark] .rnew{color:#8fe0b0;background:#173a26}
.jdrow{display:flex;gap:8px;align-items:baseline;padding:3px 0;border-bottom:1px dashed #e6eaef;font-size:12px}
.jdrow .jt{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:#2b3440}
.jdrow .jc{color:#8a93a0;flex:0 0 auto}
.jdrow a{color:var(--accent);flex:0 0 auto;text-decoration:none}
.jdrow .jf{flex:0 0 auto;font-size:11px;color:#5b6b7c;background:#eef2f7;border-radius:9px;padding:1px 6px}
.jco>summary{cursor:pointer;font-weight:600;padding:4px 0;font-size:12.5px}
html[data-theme=dark] .jdrow{border-color:#2a3038} html[data-theme=dark] .jdrow .jt{color:#cfd6de}
.jjrow{display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:7px 0;border-bottom:1px dashed var(--line)}
/* 总览卡：两个视图 + 共享筛选 */
.ovtabs{display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:6px 0 10px;border-bottom:1px dashed var(--line);margin-bottom:10px}
.ovtabs .rnum{font-weight:400;font-size:12px;color:var(--muted)}
.ovpane{display:none}
.ovpane.on{display:block}
#ov_comp>.inner,#ov_radar>.inner{border:0;background:transparent;margin:0;border-radius:0}
#ov_comp>.inner>summary,#ov_radar>.inner>summary{background:transparent;padding:2px 0 8px;font-size:13px;color:var(--muted);font-weight:600}
#ov_comp>.inner>.cbody,#ov_radar>.inner>.cbody{padding:0}
/* 暗色模式：新加的卡片组件统一补一份 */
html[data-theme=dark] .body{color:#e4dfd4}
html[data-theme=dark] .body blockquote{background:#23282e;color:#e8e2d4;border-left-color:#c9a227}
html[data-theme=dark] .body p,html[data-theme=dark] .body li,html[data-theme=dark] .body td{color:#e4dfd4}
html[data-theme=dark] .body b,html[data-theme=dark] .body strong{color:#f6f2e8}
html[data-theme=dark] .body code,html[data-theme=dark] .body pre{color:#ead9a8}
html[data-theme=dark] .cshell{background:#191d22;border-color:#2a313a}
html[data-theme=dark] .cshell>summary{background:#1f242a;color:#dbe3ec}
html[data-theme=dark] .cshell>summary .rnum,html[data-theme=dark] .cshell .cnote,html[data-theme=dark] .cshell .rsec,html[data-theme=dark] .cshell small{color:#8e99a6}
html[data-theme=dark] .cshell .cbody{color:#d5dce4}
html[data-theme=dark] .cshell .chip{background:#22282f;border-color:#2f3741;color:#d5dce4}
html[data-theme=dark] .cshell .chip.on{background:#2c3a4d;border-color:#3f5a78;color:#eaf1f8}
html[data-theme=dark] .cshell .jjrow{border-bottom-color:#262c34}
html[data-theme=dark] .cshell .jjrow .jh b{color:#eaf1f8}
html[data-theme=dark] .cshell .jidle{color:#8e99a6}
html[data-theme=dark] .cshell table.rtable th{background:#22282f;color:#d5dce4;border-color:#2f3741}
html[data-theme=dark] .cshell .rtable thead th,html[data-theme=dark] .cshell .ctable thead th{background:#22282f !important;color:#d5dce4 !important;border-bottom-color:#2f3741 !important}
html[data-theme=dark] .cshell .rtable tbody tr:hover td{background:#1f242a !important}
html[data-theme=dark] .cshell .jt{color:#eaf1f8}
html[data-theme=dark] .cshell .conf{color:#c9b98a}
html[data-theme=dark] .cshell .cstat .ccard,html[data-theme=dark] .cshell .cstat>div{background:#1f242a;border-color:#2f3741}

html[data-theme=dark] .cshell table.rtable td{border-bottom-color:#262c34}
html[data-theme=dark] .cshell table.rtable tr:hover td{background:#1f242a}
html[data-theme=dark] .cshell input,html[data-theme=dark] .cshell select,html[data-theme=dark] .cshell textarea{background:#151a20;color:#dbe3ec;border-color:#2f3741}
html[data-theme=dark] .cshell .cstat b{color:#eaf1f8}
html[data-theme=dark] .ovtabs{border-bottom-color:#262c34}

.jjrow:last-child{border-bottom:none}
.tierb{display:inline-block;min-width:18px;padding:0 5px;margin-left:6px;border-radius:5px;background:#e8f0fb;color:#1f3a5f;font-size:11px;font-weight:700;text-align:center}
html[data-theme=dark] .tierb{background:#16324a;color:#8fc8ff}
.coact{margin-left:8px;display:inline-flex;gap:6px}
.ovbar{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 8px}
.ovbar .oseg{display:inline-flex;align-items:center;gap:6px;padding:5px 10px;border:1px solid var(--hair);border-radius:999px;background:var(--panel,#fff);font-size:12px;color:var(--muted);cursor:pointer}
.ovbar .oseg b{color:var(--tx);font-variant-numeric:tabular-nums}
.ovbar .oseg:hover{border-color:var(--accent)}
html[data-theme=dark] .ovbar .oseg{background:#15181d;color:var(--muted)}
.cofilter{display:flex;gap:8px;margin:4px 0 10px;flex-wrap:wrap}
.cofilter input{flex:1 1 220px;min-width:140px;padding:6px 10px;border:1px solid var(--hair);border-radius:8px;background:#fff;color:var(--tx);font-size:13px}
.cofilter select{padding:6px 10px;border:1px solid var(--hair);border-radius:8px;background:#fff;color:var(--tx);font-size:13px}
html[data-theme=dark] .cofilter input,html[data-theme=dark] .cofilter select{background:#15181d;color:var(--tx);border-color:var(--hair)}
.jjrow .jh{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
/* ---- 学习分析（平铺视图） ---- */
.rpanel{width:min(900px,94vw);max-height:88vh;overflow:auto;background:var(--bg);
  border:1px solid var(--line);border-radius:12px;padding:22px 26px;
  box-shadow:0 12px 40px rgba(0,0,0,.25)}
.rhead{display:flex;align-items:center;gap:12px;margin-bottom:6px}
.rhead b{font-size:17px}
.rsec{font-size:13px;font-weight:700;color:var(--muted);margin:18px 0 6px;
  letter-spacing:.5px}
.rcards{display:flex;gap:10px;flex-wrap:wrap}
.rcard{flex:1 1 160px;background:var(--paper);border:1px solid var(--line);
  border-radius:10px;padding:12px 14px;cursor:pointer;transition:border-color .15s}
.rcard:hover{border-color:var(--accent)}
.rcard b{display:block;font-size:26px;line-height:1.25}
.rcard small{font-size:12px;color:var(--muted)}
.rcard.warn b{color:var(--red)}
.rcard.good b{color:var(--green)}
.rchart{display:flex;align-items:flex-end;gap:7px;height:96px;
  padding:8px 4px 0;background:var(--paper);border:1px solid var(--line);border-radius:10px}
.rbar{flex:1;display:flex;flex-direction:column;justify-content:flex-end;gap:3px;
  text-align:center;min-width:0}
.rbar i{display:block;background:var(--accent);border-radius:3px 3px 0 0;min-height:2px}
.rbar.zero i{background:var(--line)}
.rbar em{font-style:normal;font-size:11px;color:var(--muted)}
.rbar u{text-decoration:none;font-size:12px;color:var(--tx);font-weight:600}
.rtable{width:100%;border-collapse:collapse;font-size:13.5px;background:var(--paper);
  border:1px solid var(--line);border-radius:10px;overflow:hidden}
.rtable th,.rtable td{border-bottom:1px solid var(--line);padding:8px 10px;text-align:left}
.rtable th{background:var(--soft);font-size:12px;color:var(--muted)}
.rtable tr:last-child td{border-bottom:0}
.rtable tbody tr{cursor:pointer}
.rtable tbody tr:hover{background:var(--hover)}
.rbar2{position:relative;background:var(--soft);border-radius:4px;height:12px;
  width:110px;display:inline-block;vertical-align:middle;overflow:hidden}
.rbar2 i{position:absolute;inset:0;right:auto;background:var(--green);border-radius:4px}
.rnum{font:12px ui-monospace,Consolas,monospace;color:var(--muted)}
.rscore{font-weight:700;padding:1px 8px;border-radius:5px;font-size:12.5px}
.rscore.hi{color:#1a7f37;background:#eaf5ec}
.rscore.mid{color:#9a6700;background:#fdf6e0}
.rscore.lo{color:#a63a2e;background:#fdf1ee}
.radv{margin:8px 0 0;padding-left:22px;font-size:14px;line-height:1.9}
.radv li{margin:2px 0}
.rfoot{display:flex;gap:8px;margin-top:18px;flex-wrap:wrap}
@media(max-width:720px){
  .only-phone{display:inline-block}
  .brow{overflow-x:auto;white-space:nowrap}
  .chips{display:none}
  .bar.filters-open .chips{display:flex;flex-wrap:wrap}
  .bar.filters-open details.moref{display:block}
  #batchbar{position:fixed;left:8px;right:8px;bottom:8px;top:auto;margin:0}
}
@media(max-width:640px){
  h1{font-size:20px}.qt{flex:1 1 100%}.wrap{padding:0 12px 60px}
  .bar{gap:6px}input[type=search]{flex:1 1 100%}
  /* 考点地图：窄屏去掉进度条，操作按钮整行换行，避免挤成一条 */
  .tutpanel{padding:12px 12px 10px}
  .tch-mid .rbar2{display:none}
  .tch-act{margin-left:0;flex:1 1 100%;margin-top:5px}
  .tch-w{font-size:11px}
  .tuttabs .tchip{font-size:12px;padding:4px 10px}
}
/* ---- V1.9 视觉层次：类别色 / 卡片质感 / 过渡 ---- */
:root{
  --campus:#1b5e8c; --campus-bg:#eaf1fb; --campus-line:#b9cfe8;
  --intern:#2e6b3e; --intern-bg:#eaf5ec; --intern-line:#b6d8bd;
  --social:#9a5a12; --social-bg:#fdf6e0; --social-line:#e3c98a;
  --unknown:#6b6250; --unknown-bg:#f2ece0; --unknown-line:#d8cdb4;
  --shadow:0 1px 2px rgba(90,70,30,.05);
  --shadow-h:0 8px 22px rgba(90,70,30,.10);
}
.panel{box-shadow:var(--shadow)}
.panel h3{padding-left:9px;border-left:3px solid var(--accent)}
#ncbox>summary{padding-left:9px;border-left:3px solid var(--campus)}
#ncbox b{color:var(--campus)}
.scard{position:relative;overflow:hidden;box-shadow:var(--shadow);transition:transform .15s,box-shadow .15s}
.scard::before{content:'';position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--accent)}
.scard:hover{transform:translateY(-2px);box-shadow:var(--shadow-h)}
.scard.sc-pool::before{background:var(--unknown)}
.scard.sc-job::before{background:var(--campus)}
.scard.sc-campus::before{background:var(--campus)}
.scard.sc-intern::before{background:var(--intern)}
.scard.sc-intern b{color:var(--intern)}
.scard.sc-campus b{color:var(--campus)}
.scard.sc-low::before{background:var(--social)}
.scard.sc-low b{color:var(--social)}
.scard.sc-nc::before{background:var(--purple)}
.scard.sc-nc b{color:var(--purple)}
.rtable th{background:linear-gradient(180deg,#f6eeda,#f1e6cd);letter-spacing:.3px}
.rtable tbody tr{transition:background .12s}
.rtable tbody tr:hover{background:var(--hover)}
.cbadge.campus{color:#fff;background:var(--campus);border-color:var(--campus)}
.cbadge.intern{color:#fff;background:var(--intern);border-color:var(--intern)}
.cbadge.social{color:#fff;background:var(--social);border-color:var(--social)}
.cbadge.unknown{color:var(--unknown);background:var(--unknown-bg);border-color:var(--unknown-line)}
.jt{transition:color .12s}
.rtable tbody tr:hover .jt{color:var(--accent)}
.chip{transition:all .15s}
.chip:hover{transform:translateY(-1px);box-shadow:var(--shadow)}
.chip.on{background:linear-gradient(135deg,#1b5e8c,#2a7ab3);box-shadow:0 2px 8px rgba(27,94,140,.28)}
.chip.rst.act{background:linear-gradient(135deg,#a63a2e,#c0503f);box-shadow:0 2px 8px rgba(166,58,46,.28)}
.nccard{transition:box-shadow .15s,transform .15s;border-left:3px solid transparent}
.nccard:hover{box-shadow:var(--shadow-h);transform:translateY(-1px)}
.nccard[open]{border-left-color:var(--campus);background:var(--paper)}
.nccard summary b{color:var(--campus)}
.qref{transition:background .12s,transform .12s}
.qref:hover{transform:translateY(-1px);background:#123f5e}
.qcard{box-shadow:var(--shadow);transition:transform .15s,box-shadow .15s,border-color .15s}
.qcard:hover{transform:translateY(-2px);box-shadow:var(--shadow-h)}
.prow:hover{background:var(--hover);border-radius:6px}
.tabs .tab{transition:all .15s}
.tab.on{background:linear-gradient(135deg,#1b5e8c,#2a7ab3);box-shadow:0 3px 10px rgba(27,94,140,.22)}
#h_nc{border-left:3px solid var(--purple)}
#h_nc .hitem b{font-weight:600}
#h_nc .hitem:hover{background:var(--hover);border-radius:6px}
.hitem a.tag{margin-top:0}
.ncfilter select.ncsel{color:var(--campus);border-color:var(--campus-line);background:var(--campus-bg)}
a.chip{text-decoration:none;display:inline-flex;align-items:center;gap:4px}
a.chip:hover{border-color:var(--accent);color:var(--accent)}
/* ── 题库导航：按考点刷题 / 企业题库 ── */
.navwrap{background:var(--paper);border:1px solid var(--line);border-radius:12px;
  padding:12px 14px;margin:8px 0 12px}
.navtabs{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.ntab{font:13px/1.6 inherit;border:1px solid var(--line);background:var(--soft);color:var(--tx);
  border-radius:999px;padding:5px 14px;cursor:pointer;display:inline-flex;align-items:center;gap:6px}
.ntab:hover{border-color:var(--accent)}
.ntab.on{background:var(--accent);color:#fffcf3;border-color:var(--accent)}
.ntn{font-size:11px;opacity:.75}
.navpane{margin-top:10px}
.navwrap.compact .navpane{display:none}
.hint2{font-size:12px;color:var(--muted);margin:0 0 8px;line-height:1.6}
.topicgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(156px,1fr));gap:8px;
  padding:2px 0}
.tcard{display:flex;flex-direction:column;gap:3px;text-align:left;background:var(--soft);
  border:1px solid var(--line);border-radius:9px;padding:9px 11px;cursor:pointer;transition:.12s}
.tcard:hover{border-color:var(--accent);background:var(--hover2);transform:translateY(-1px)}
.tcard.on{border-color:var(--accent);box-shadow:inset 0 0 0 1px var(--accent);background:var(--hover2)}
.tcard .tn{font-size:13px;font-weight:600;color:var(--tx);line-height:1.35}
.tcard .tm{font-size:11px;color:var(--muted)}
.tcard .tc{font-size:11.5px;color:var(--accent);font-variant-numeric:tabular-nums}
.corgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(236px,1fr));gap:8px;
  padding:2px 0}
.ccard{display:flex;flex-direction:column;gap:5px;text-align:left;background:var(--soft);
  border:1px solid var(--line);border-radius:9px;padding:10px 12px;cursor:pointer;transition:.12s}
.ccard:hover{border-color:var(--accent);background:var(--hover2);transform:translateY(-1px)}
.ccard.on{border-color:var(--accent);box-shadow:inset 0 0 0 1px var(--accent);background:var(--hover2)}
.ccard .cn{font-size:13.5px;font-weight:600;color:var(--tx)}
.ccard .cm{font-size:11.5px;color:var(--muted)}
.ccard .cm b{color:var(--accent);font-weight:600}
.dbar2{display:flex;height:6px;border-radius:3px;overflow:hidden;background:var(--soft)}
.dbar2 i{display:block;height:100%}
.dbar2 .d1{background:#2e6b3e}.dbar2 .d2{background:#b58a2b}.dbar2 .d3{background:#a63a2e}
.ccard .cd{font-size:11px;color:var(--muted);font-variant-numeric:tabular-nums}
.navfoot{display:flex;align-items:center;gap:10px;margin-top:10px;flex-wrap:wrap;
  border-top:1px dashed var(--line);padding-top:10px}
.navfoot .hint2{margin:0}
.navfoot .clr{font-size:12px;color:var(--accent);cursor:pointer;text-decoration:underline}
.modrow{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 10px}
.mchip{font:12.5px/1.6 inherit;border:1px solid var(--line);background:var(--paper);
  color:var(--tx);border-radius:999px;padding:4px 11px;cursor:pointer;white-space:nowrap}
.mchip:hover{border-color:var(--accent)}
.mchip.on{background:var(--accent);border-color:var(--accent);color:#fff}
html[data-theme=dark] .mchip.on{background:var(--accent-tech);border-color:var(--accent-tech);color:#04141a}
html[data-theme=dark] .jdrow .jf{color:#cfe3ef;background:#1f2a33;border-color:#2c3d4a}
.mchip b{font-weight:600}
.modrow .mchip:first-child{margin-right:2px}
.navmore{margin-top:8px}
.navmore button{font:12.5px/1.6 inherit;border:1px dashed var(--line);background:transparent;
  color:var(--accent);border-radius:8px;padding:5px 12px;cursor:pointer}
.navmore button:hover{border-color:var(--accent);background:var(--hover2)}

/* ---- 首页一屏精简（2026-12-05） ---- */
#view-home .hdate{font-size:12.5px}
#view-home .scards{margin:8px 0 0;gap:8px}
#view-home .scard{padding:8px 12px}
#view-home .scard b{font-size:20px}
#view-home .scard small{font-size:11.5px}
.hstrip{display:flex;align-items:center;gap:8px;margin:8px 0;font-size:12.5px;color:var(--muted);flex-wrap:wrap}
.hstrip #h_analysis_sum{flex:1;min-width:260px}
.hstrip .mini{padding:3px 10px;font-size:12px}
.hradar{margin:2px 0 8px}
.hmetrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border:1px solid var(--hair);
  border-radius:10px;background:var(--soft);overflow:hidden}
.hmetrics .m{padding:9px 14px;border-left:1px solid var(--hair);min-width:0}
.hmetrics .m:first-child{border-left:0}
.hmetrics .ml{display:block;font-size:11px;color:var(--muted);letter-spacing:.02em;white-space:nowrap;
  overflow:hidden;text-overflow:ellipsis}
.hmetrics .mv{display:block;margin-top:2px;font-size:17px;font-weight:700;color:var(--accent-tech);
  font-variant-numeric:tabular-nums;letter-spacing:.01em}
.hmetrics .mv small{font-size:11px;font-weight:500;color:var(--muted);margin-left:3px}
.hrfoot{margin-top:5px;font-size:11.5px;color:var(--muted);display:flex;gap:10px;align-items:center;flex-wrap:wrap}
@media(max-width:520px){.hmetrics{grid-template-columns:repeat(2,minmax(0,1fr))}
  .hmetrics .m{border-left:0;border-top:1px solid var(--hair)} .hmetrics .m:nth-child(1),.hmetrics .m:nth-child(2){border-top:0}
  .hmetrics .mv{font-size:15px}}
#view-home .quick{gap:8px;margin:6px 0 8px}
#view-home .qcard{padding:8px 12px;flex:1 1 160px}
#view-home .qcard b{font-size:13.5px;margin-bottom:1px}
#view-home .qcard small{font-size:11.5px;line-height:1.4}
#view-home .hgrid{gap:10px;margin:8px 0}
#view-home .panel{padding:9px 12px}
#view-home .panel h3{margin:0 0 2px;font-size:13.5px}
#view-home .titem{padding:6px 2px;gap:8px}
#view-home .titem b{font-size:13.5px;flex:0 0 78px}
#view-home .tnote{font-size:11.5px}
#view-home .prow{padding:4px 2px}
#view-home .prow>b{font-size:13px;margin-bottom:0}
#view-home .hitem{padding:4px 0;font-size:12.5px}
.tbar{flex:0 0 54px;height:5px;background:var(--soft);border-radius:3px;overflow:hidden}
.tbar i{display:block;height:100%;background:var(--green)}
.hweek{display:flex;align-items:flex-end;gap:8px;margin-top:6px;padding-top:6px;border-top:1px dashed var(--line)}
.hweek-l{font-size:11px;color:var(--muted);align-self:center}
.hwb{display:flex;flex-direction:column;align-items:center;gap:2px}
.hwb i{width:14px;background:var(--accent);border-radius:2px;opacity:.75}
.hwb span{font-size:10px;color:var(--muted)}

/* 岗位进度单行紧凑 */
/* 首页两列独立栈：左「任务+面经」/ 右「进度+记录」，卡片各自自然高度，不再互相拉伸 */
#view-home .hgrid.hstack{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,.95fr);gap:12px;align-items:stretch;margin:8px 0}
#view-home .hcol{display:flex;flex-direction:column;gap:12px;min-width:0}
.hwk{display:flex;align-items:flex-end;gap:6px;justify-content:space-between;padding:10px 2px 2px;border-top:1px solid var(--line);margin-top:10px}
.hwk .wcol{flex:1;display:flex;flex-direction:column;align-items:center;gap:4px}
.hwk i{display:block;width:100%;max-width:34px;border-radius:3px;background:var(--line)}
.hwk i.on{background:var(--accent)}
.hwk em{font-style:normal;font-size:11px;color:var(--muted)}
#h_hist{display:flex;flex-direction:column}
.hcta{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-top:auto;padding-top:8px;font-size:12px;color:var(--muted)}
#view-home .hcol>.panel:last-child{flex:1}
#h_hist{display:flex;flex-direction:column;flex:1}
#h_hist .hempty{flex:1;margin:0}
#view-home .prow{display:grid;grid-template-columns:minmax(96px,132px) minmax(0,1fr);align-items:center;column-gap:10px;padding:5px 2px}
#view-home .prow>b{font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin:0}
#view-home .pmet{display:flex;align-items:center;gap:10px;min-width:0;flex-wrap:nowrap}
#view-home .pm{display:flex;align-items:center;gap:5px;min-width:0}
#view-home .pm .rnum{font-size:11px;color:var(--muted);white-space:nowrap}
#view-home .pm .pbar{width:64px;flex:0 0 64px;height:6px}
#view-home .pmet .pn{font-size:11px;color:var(--muted);white-space:nowrap;margin-left:auto}
#view-home #h_profs.clamp{max-height:126px;overflow:hidden}
#view-home #h_profs.clamp.open{max-height:none}
#view-home .pmore{float:right;margin-top:-2px;padding:1px 8px;font-size:11px;border-radius:999px;line-height:1.6}
body{background-image:radial-gradient(circle at 1px 1px, rgba(70,58,36,.05) 1px, transparent 0);background-size:16px 16px}
html[data-theme=dark] body{background-image:radial-gradient(circle at 1px 1px, rgba(255,255,255,.05) 1px, transparent 0)}
@media(max-width:900px){.scards{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:700px){.quick{grid-template-columns:repeat(2,minmax(0,1fr))}body{background-image:none}}
@media(max-width:900px){#view-home .hgrid.hstack{grid-template-columns:1fr}}
@media(max-width:520px){#view-home .prow{grid-template-columns:minmax(84px,1fr) minmax(0,1.4fr)}#view-home .pm .pbar{width:44px;flex:0 0 44px}}

/* ===== 首页静默升级（2026-12-06）：去冗余 + 发丝线 + 冷调 muted + 图版 ===== */
#stat{display:none}
#view-home .panel{border-color:var(--hair);border-radius:12px;box-shadow:inset 0 1px 0 rgba(255,255,255,.025)}
#view-home .prow,#view-home .hitem,#view-home .hweek{border-bottom:1px solid var(--hair)}
#view-home .prow:last-child,#view-home .hitem:last-child{border-bottom:0}
#view-home .rnum,#view-home .pnum,#h_hist .pid,#view-home .tstat{font-variant-numeric:tabular-nums}
#home_tut{display:none}
#h_hist .hempty,#h_nc .hempty{min-height:96px;display:grid;place-items:center;border:1px solid var(--hair);border-radius:10px;padding:12px}
#view-home .pbar i{box-shadow:none}
#hmetrics .mv{text-shadow:0 0 12px rgba(34,211,238,.28)}
.body img{max-width:100%;height:auto;display:block;margin:8px 0}
html[data-theme=dark]{--muted:#9AA7B4}
html[data-theme=dark] .body img{background:#F4F4F4;padding:4px;border-radius:8px}
html[data-theme=dark] .body pre{background:#151A21;border-color:#2A333D;color:#D7E2EA}
html[data-theme=dark] .body code{background:#151A21;border-color:#2A333D;color:#9BE7F3}
html[data-theme=dark] .body pre code{background:none;border:0;color:inherit}
html[data-theme=dark] .body th{background:#1B222B;border-color:#2A333D;color:#D7E2EA}
html[data-theme=dark] .body td{background:#12171D;border-color:#2A333D;color:var(--tx)}
html[data-theme=dark] .body tbody tr:nth-child(even) td{background:#171D24}
/* M1 训练合并：题库页常驻训练条 + 右侧训练抽屉（2026-12-06） */
.trainbar{position:relative;z-index:1;display:flex;flex-wrap:wrap;gap:6px;align-items:center;padding:8px 10px;margin:8px 0 4px;background:var(--paper);border:1px solid var(--line);border-radius:10px}
.trainbar .tblab{font-weight:700;margin-right:4px}
.trainbar .tbhint{margin-left:auto;font-size:12px;color:var(--muted)}
#view-train.drawer{display:block;position:fixed;top:0;right:0;bottom:0;width:min(640px,100%);background:var(--bg);border-left:1px solid var(--line);box-shadow:-10px 0 30px rgba(0,0,0,.16);transform:translateX(103%);transition:transform .2s ease;overflow:auto;padding:14px 16px 40px;z-index:40}
#view-train.drawer.on{transform:none}
.drawerhd{display:flex;align-items:center;gap:10px;position:sticky;top:-14px;z-index:2;background:var(--bg);padding:6px 0 10px;border-bottom:1px solid var(--line);margin-bottom:10px}
.drawerhd .rnum{font-size:12px;color:var(--muted)}
.drawerhd button{margin-left:auto}
body.train-open{overflow:hidden}
html[data-theme=dark] #view-train.drawer{background:#14171b}
html[data-theme=dark] #view-train.drawer .panel{background:#191c21}
@media (max-width:720px){#view-train.drawer{width:100%}}

/* M2 雷达速报条（2026-12-06） */
.rquick{display:flex;flex-wrap:wrap;align-items:center;gap:10px;padding:8px 10px;margin-bottom:8px;background:var(--paper);border:1px solid var(--line);border-radius:10px}
.rquick .rnum{font-size:12px;color:var(--muted)}
.rquick .qstat{font-size:13px;color:var(--tx)}
.qstat.bad{color:#ff7a70;border-color:rgba(255,122,112,.45);background:rgba(255,122,112,.10)}
html[data-theme=dark] .qstat.bad{color:#ff9a92}
.rquick .qstat b{color:var(--accent);font-variant-numeric:tabular-nums}
.rquick button{margin-left:auto}

#ov_filter{position:sticky;top:0;z-index:3;background:var(--paper);padding:8px 0 10px;border-radius:8px}

/* M3 Dark Tech P1（2026-12-06）：分层背景 + 单一强调色 + 描边微光 */
:root{
  --bg-0:var(--bg); --bg-1:var(--paper); --bg-2:var(--soft);
  --hair:rgba(0,0,0,.08); --accent-tech:var(--blue);
  --glow:0 0 12px rgba(27,94,140,.22);
}
html[data-theme=dark]{
  --bg-0:#0B0F14; --bg-1:rgba(255,255,255,.04); --bg-2:rgba(255,255,255,.07);
  --hair:rgba(255,255,255,.08); --accent-tech:#22D3EE;
  --glow:0 0 12px rgba(34,211,238,.25);
}
html[data-theme=dark] body{
  background:radial-gradient(1200px 520px at 50% -12%, rgba(34,211,238,.10), transparent 62%), var(--bg-0);
}
html[data-theme=dark] .tabs{
  background:rgba(11,15,20,.72); backdrop-filter:blur(12px); -webkit-backdrop-filter:blur(12px);
  border-bottom:1px solid var(--hair); box-shadow:0 1px 0 rgba(34,211,238,.22);
}
html[data-theme=dark] .tab.on{
  color:var(--accent-tech); background:rgba(34,211,238,.08);
  box-shadow:inset 0 -2px 0 var(--accent-tech);
}
html[data-theme=dark] .panel,
html[data-theme=dark] .cshell,
html[data-theme=dark] .qcard,
html[data-theme=dark] .jcard,
html[data-theme=dark] .stat,
html[data-theme=dark] .navwrap,
html[data-theme=dark] .trainbar,
html[data-theme=dark] .rquick{
  background:var(--bg-1); border-color:var(--hair); border-radius:12px;
}
html[data-theme=dark] .bar{
  background:var(--bg-0); border-bottom:1px solid var(--hair);
}
html[data-theme=dark] .panel:hover,
html[data-theme=dark] .qcard:hover,
html[data-theme=dark] .jcard:hover{
  border-color:rgba(34,211,238,.30);
}
html[data-theme=dark] .chip{ border-color:var(--hair); background:transparent; }
html[data-theme=dark] .chip.on{
  border-color:var(--accent-tech); background:rgba(34,211,238,.10); color:var(--accent-tech);
}
html[data-theme=dark] .mini{ border-color:var(--hair); }
.rnum,.qstat b,.tblab{font-variant-numeric:tabular-nums}
@media (prefers-reduced-motion: reduce){
  *,*::before,*::after{animation:none!important; transition:none!important}
}

/* M4 Dark Tech P2：表格 / 图表 / 空态 / 等宽数字 */
html[data-theme=dark] .rtable,html[data-theme=dark] .body table{background:transparent}
html[data-theme=dark] .rtable th,html[data-theme=dark] .body th{background:rgba(255,255,255,.06);color:#cfd6dd;border-color:var(--hair)}
html[data-theme=dark] .rtable td,html[data-theme=dark] .body td{color:var(--tx);border-color:var(--hair)}
html[data-theme=dark] .rtable tbody tr:nth-child(even){background:rgba(255,255,255,.02)}
html[data-theme=dark] .hempty{display:block;border:1px dashed rgba(255,255,255,.16);border-radius:10px;padding:12px;color:var(--muted)}
html[data-theme=dark] .cempty{border:1px dashed rgba(255,255,255,.16);border-radius:10px;padding:12px;color:var(--muted)}
html[data-theme=dark] .pbar{background:rgba(255,255,255,.10)}
html[data-theme=dark] .pbar i{background:var(--accent-tech);box-shadow:0 0 8px rgba(34,211,238,.35)}
html[data-theme=dark] .hwb i{background:var(--accent-tech)}
html[data-theme=dark] .arow:hover{background:rgba(255,255,255,.04)}
td,.rnum,.qstat b,.pbarw{font-variant-numeric:tabular-nums}
/* M5 Dark Tech P3：入场与数据更新动效 */
.view.on{animation:fadeUp .18s ease both}
@keyframes fadeUp{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
.q,.jcard,.cshell,.rcard2{transition:border-color .12s ease, background-color .12s ease, transform .12s ease}
.q:hover,.jcard:hover{transform:translateY(-1px)}
.rnum,.qstat b,.pbar i{transition:transform .3s ease, width .3s ease}
</style>
</head>
<body>
<div class="wrap">
<header>
  <h1>CareerOS · 求职功能台<span style="float:right"><button id="fzm" class="mini" title="缩小字号">A-</button> <button id="fzp" class="mini" title="放大字号">A+</button> <button id="theme" class="mini" title="暗色/亮色切换（记住选择）">🌙</button></span></h1>
  <div class="meta" id="stat"></div>
  <nav class="tabs">
    <button class="tab" data-v="home">🏠 首页</button>
    <button class="tab" data-v="bank">📚 题库</button>
    <button class="tab" data-v="jobs">💼 求职</button>
    <a class="tab" href="experiences.html" style="text-decoration:none">🗂 面经速览</a>
  </nav>
</header>

<section id="view-boot" class="view on">
  <div style="text-align:center;padding:90px 20px">
    <div class="bootspin"></div>
    <p id="boot-msg" style="margin-top:18px;font-size:14px;color:var(--muted)">题库数据载入中（约 12 MB）…</p>
    <p style="margin-top:6px;font-size:12px;color:var(--muted)">网络较慢时可能需要一点时间，请勿关闭页面</p>
  </div>
</section>

<section id="view-home" class="view">
  <div class="hdate" id="h_date"></div>
  <div class="scards" id="scards"></div>
  <div class="hstrip">
    <span id="h_analysis_sum"></span>
    <button id="home_rep" class="mini">完整分析</button>
    <button id="home_tut" class="mini">考点地图</button>
  </div>
  <div id="h_radar" class="hradar"></div>
  <div class="quick" id="h_quick"></div>
  <div class="hgrid hstack">
    <div class="hcol">
      <div class="panel"><h3>今日训练任务 <span class="hint2" id="h_task_meta" style="font-weight:400"></span></h3>
        <div id="h_rec"></div><div id="h_tasks"></div><div id="h_week" class="hweek"></div></div>
      <div class="panel"><h3>📰 真实面经 <span class="hint2" id="h_nc_meta" style="font-weight:400"></span></h3><div id="h_nc"></div></div>
    </div>
    <div class="hcol">
      <div class="panel"><h3 title="按真实校招 JD 模板">岗位训练进度</h3>
        <div id="h_profs"></div></div>
      <div class="panel"><h3>最近训练记录</h3><div id="h_hist"></div></div>
    </div>
  </div>
</section>

<section id="view-bank" class="view">
<div class="bar">
  <div class="brow">
    <input type="search" id="q" placeholder="搜题目 / 正文 / 公司 / 岗位，如 Momenta、推理部署">
    <button id="mock" class="mini" title="按当前筛选/岗位模板抽题，逐题作答，高频追问揭示">🎤 模拟面试</button>
    <button id="preset_save" class="mini" title="E1：把当前筛选+chips 组合存为命名预设，随时一键恢复">⭐ 存预设</button>
    <select id="preset_sel" title="应用已存的筛选预设（Alt+点选项 = 删除该预设）" style="max-width:130px"><option value="">预设…</option></select>
    <button id="exp_md" class="mini" title="把薄弱题与错题导出成 Markdown 复习单（含追问与你的草稿）">📄 导出复习单</button>
    <button id="mfilter" class="mini only-phone" title="展开/收起筛选">筛选</button>
  </div>
  <div class="tutbanner" id="tutbanner" hidden></div>
  <div class="chips" id="chips">
    <button class="chip on" data-c="all" title="清除快捷筛选（详细筛选保留）">全部</button>
    <button class="chip" data-c="p0">P0 必答</button>
    <button class="chip" data-c="due" title="间隔复习到期，该过一遍了">今日复习</button>
    <button class="chip" data-c="weak" title="自评≤2 的薄弱题">薄弱</button>
    <button class="chip" data-c="wrong">错题</button>
    <button class="chip" data-c="real" title="只看真实面经与一手题，隐藏 S4 预测题">真实面经</button>
  </div>
  <div class="modchips" id="modchips" aria-label="模块筛选"></div>
  <details class="moref" id="moref">
    <summary>更多筛选 <span class="fc" id="fcount" style="display:none">0</span></summary>
    <div class="fgrid">
      <select id="co"><option value="">全部公司</option>__COOPTS__</select>
      <select id="prof" title="岗位模板：按真实 JD 归纳的模块权重过滤题目，并可作为模拟面试题源"><option value="">岗位模板…</option>__PROFOPTS__</select>
      <select id="mod" multiple size="5" title="模块多选：可点选多个，不选=全部"><option value="">全部模块</option>__MODOPTS__</select>
      <select id="sub"><option value="">全部子方向</option></select>
      <select id="dif" title="难度"><option value="">全部难度</option>
        <option value="1">★ 简单</option><option value="2">★★ 中等</option><option value="3">★★★ 困难</option></select>
      <label class="chk" title="搜索不再自动展开答案，先自己答"><input type="checkbox" id="selftest_v"> 自测模式</label>
      <button id="exp" class="mini" title="导出错题与自评记录（JSON）">备份↓</button>
      <button id="impb" class="mini" title="从 JSON 恢复复习数据">恢复↑</button>
      <input type="file" id="imp" accept=".json" hidden>
      <!-- 已合并/隐藏的旧筛选（保留元素与选项避免逻辑回归）：岗位族 rl 与岗位模板 prof 重复；优先级 pri 与 P0 chip 重复；状态 st 全库已答；复习状态 rev 与上方 chips 重复 -->
      <span hidden>
        <select id="rl"><option value="">全部岗位</option>__RLOPTS__</select>
        <select id="pri"><option value="">全部优先级</option>
          <option value="P0">P0 必答</option><option value="P1">P1 进阶</option><option value="P2">P2 长期</option></select>
        <select id="st"><option value="">全部状态</option>
          <option value="answered">已答</option><option value="draft">草稿</option>
          <option value="indexed">待补充</option></select>
        <select id="rev"><option value="">全部复习状态</option>
          <option value="due">今日该复习</option><option value="weak">薄弱（自评≤2）</option>
          <option value="never">从未自测</option></select>
        <select id="qsort" title="排序方式">
          <option value="">排序：默认（模块·优先级）</option>
          <option value="recent">最近真实出现</option>
          <option value="priority">优先级</option>
          <option value="review">最久未复习</option>
          <option value="weakness">薄弱优先</option>
        </select>
      </span>
    </div>
  </details>
  <div class="fpills" id="fpills"></div>
  <label hidden><input type="checkbox" id="wrong"></label>
  <label hidden><input type="checkbox" id="hidepred"></label>
  <label hidden><input type="checkbox" id="selftest"></label>
</div>
<div class="trainbar" id="train_bar">
  <span class="tblab">🎯 训练</span>
  <button class="mini" id="tb_mock" title="按当前筛选/岗位模板抽题，逐题作答">🎤 模拟面试</button>
  <button class="mini" id="tb_due" title="按间隔复习到期抽题">📋 今日该复习 <b id="tb_due_n">0</b></button>
  <button class="mini" id="tb_wrong" title="错题重练">❌ 错题本</button>
  <button class="mini" id="tb_weak" title="自评≤2 的薄弱题">🩹 薄弱</button>
  <button class="mini" id="tb_deep" title="按项目主线→支线抽 5–8 题模拟深挖">🧭 项目深挖</button>
  <button class="mini" id="tb_anchor" title="考前快速过记忆锚点">⚡ 锚点速记</button>
  <span class="tbhint" id="tb_hint">当前筛选直接喂给抽题</span>
</div>
<div class="navwrap" id="banknav">
  <div class="navtabs">
    <button class="ntab on" data-nt="topic">📚 按考点刷题<span class="ntn" id="nt_topic"></span></button>
    <button class="ntab" data-nt="corp">🏢 企业题库<span class="ntn" id="nt_corp"></span></button>
    <button class="ntab" data-nt="list">📋 直接看列表</button>
  </div>
  <div class="navpane" id="nav_topic">
    <div class="modrow" id="modrow"></div>
    <div class="hint2">点考点直接筛题；数字是题量，后面是难度分布。</div>
    <div class="topicgrid" id="topicgrid"></div>
    <div class="navmore" id="more_topic"></div>
  </div>
  <div class="navpane" id="nav_corp" hidden>
    <div class="hint2">按公司聚合成题库；点卡片只看这家公司真实问过的题。</div>
    <div class="corgrid" id="corpgrid"></div>
    <div class="navmore" id="more_corp"></div>
  </div>
  <div class="navfoot">
    <button id="drill10" class="mini">▶ 开始 10 题练习</button>
    <span class="hint2" id="drillhint"></span>
  </div>
</div>
<div class="hint" id="hint"></div>

<div id="batchbar">
  <span>已选 <b id="batch_n">0</b> 题</span>
  <button class="mini" data-b="wrong">标错</button>
  <button class="mini" data-b="unwrong">取消标错</button>
  <button class="mini" data-b="g1">完全不会</button>
  <button class="mini" data-b="g2">待熟悉</button>
  <button class="mini" data-b="g3">已掌握</button>
  <button class="mini" data-b="clear">取消选择</button>
</div>
<div id="list"></div>
<div class="empty" id="empty" style="display:none">
  <div>没有匹配的题目</div>
  <div class="hint2">试试少选几个条件，或用下面这个一次清空</div>
  <button class="mini" id="empty_clear">清除全部筛选</button>
</div>
<div class="keys">快捷键：<kbd>Ctrl+K</kbd>/<kbd>/</kbd> 搜索 · <kbd>J</kbd>/<kbd>K</kbd> 上下题 · <kbd>空格</kbd> 展开收起 · <kbd>1</kbd>–<kbd>4</kbd> 自评 · <kbd>W</kbd> 标错 · <kbd>Esc</kbd> 关闭弹层 ｜ 训练卡内：<kbd>1</kbd>–<kbd>4</kbd> 自评 · <kbd>空格</kbd> 揭示 · <kbd>←</kbd>/<kbd>→</kbd> 切题</div>
</section>

<section id="view-train" class="view drawer">
  <div class="drawerhd"><b>🎯 训练台</b><span class="rnum" id="dr_hint">按当前筛选抽题，随时收起</span><button class="mini" id="drawer_close">收起 ✕</button></div>
  <div class="hgrid">
    <div class="panel">
      <h3>🎤 模拟面试</h3>
      <div class="hempty">按当前筛选或岗位模板加权抽题，逐题作答 → 揭示高频追问 → 自评计入复习计划，结束生成掌握总结。可选不限时练习模式。</div>
      <div class="mrow"><button id="tr_mock" style="padding:8px 22px">配置并开始</button></div>
    </div>
    <div class="panel">
      <h3>🩹 复习中心</h3>
      <div class="hempty">间隔复习由 FSRS-5 模型按自评分（完全不会 / 待熟悉 / 已掌握）自适应排程：答得越差间隔越短，答得越稳间隔越长；首次评分的题从短间隔起步。自评不会的题自动进错题本。</div>
      <div class="mrow">
        <button class="mini" id="tr_due">📋 今日该复习</button>
        <button class="mini" id="tr_weak">🩹 薄弱题清单</button>
        <button class="mini" id="tr_wrong">❌ 错题本</button>
        <button class="mini" id="tr_wrongdrill" title="错题全部拉进模拟面试模式：先口述完整回答 → 揭示高频追问 → 自评，不限时">🔁 错题重练</button>
      </div>
    </div>
  </div>
  <div class="panel" id="deepbox">
    <h3>🧭 项目深挖模拟训练 <span class="hint2" style="font-weight:400">主线先答 · 支线后挖 · 一场 6–8 题</span></h3>
    <div class="hempty">按「项目主线叙事 → 支线追问」抽 6–8 题，模拟面试官连问节奏：先口述完整答案，再揭示追问，最后自评。</div>
    <div class="mrow"><select id="deep_sub" style="padding:6px 10px"></select>
      <button id="tr_deep" style="padding:8px 22px">开始深挖</button></div>
  </div>
  <div class="panel">
    <h3>📚 项目连环问（顺序过题 · 不限时 · 面试官就是这个问法）</h3>
    <div class="trgrid" id="tr_projects"></div>
  </div>
  <details class="panel" id="anchorbox">
    <summary>⚡ 锚点速记 <span class="rnum" id="anchor_meta"></span> — 每张卡一句话的「记忆锚点」，考前快速过一遍</summary>
    <div id="anchor_body" style="margin-top:10px"></div>
  </details>
</section>

<section id="view-jobs" class="view">
  <div class="panel" style="margin-bottom:14px">
    <h3>💼 岗位收藏 · 点卡片看「JD → 题库」技能匹配分析
      <button class="mini" data-goall="1" style="margin-left:8px">🏢 查看全部公司 / 全部岗位 →</button></h3>
    <details id="jobform">
      <summary>➕ 添加岗位（人工登记，存本机浏览器，随备份导出）</summary>
      <div style="display:flex;flex-direction:column;gap:8px;padding:8px 0">
        <div class="jrow">
          <input id="j_co" placeholder="公司 *">
          <input id="j_ti" placeholder="岗位名称 *">
          <input id="j_city" placeholder="城市">
          <select id="j_ty"><option>校招</option><option>实习</option><option>社招</option></select>
          <input id="j_url" placeholder="JD 链接（官网/招聘页）">
        </div>
        <textarea id="j_jd" placeholder="粘贴 JD 原文，用于技能匹配分析（命中 C++/Linux/部署/ROS2/感知等技能表，对照你的题库自评数据给出缺口判断）" style="min-height:110px;font:14px/1.7 inherit;color:var(--tx);background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:10px 12px;outline:none;resize:vertical"></textarea>
        <div class="mrow"><button id="j_save" style="padding:7px 18px">保存岗位</button>
          <span class="rnum">自动采集后续接入（官方招聘页低频增量监控），先人工登记最高优先级的</span></div>
      </div>
    </details>
  </div>
  <details id="radarbox" class="cshell">
    <summary>🛰 岗位雷达 <span class="rnum" id="radar_meta"></span></summary>
    <div class="cbody">
      <div class="cnote">筛选在总览顶部，雷达与公司视图共用。</div>
      <div class="cnote">雷达每天 09:30 由 GitHub Actions 自动扫描官方招聘页；这里是「自动发现的新岗位」，收藏后进「投递决策」里的岗位列表。</div>
      <div id="radarlist"></div>
    </div>
  </details>
  <details id="jdbox" class="cshell">
    <summary>🏢 校招 JD 库 · 公司池直抓 <span class="rnum" id="jd_meta"></span></summary>
    <div class="cbody">
      <div class="mnote">直接抓自公司官方招聘门户（北森 / Moka / 飞书招聘 / hotjob），每天随雷达快照刷新；只放标题与链接，正文请点「去看原文」。</div>
      <div class="jfilter">
        <input id="jd_q" placeholder="搜公司 / 岗位（如 C++、嵌入式、算法）">
        <select id="jd_src"><option value="all">全部来源</option></select>
        <select id="jd_fam"><option value="all">全部岗位族</option></select>
        <select id="jd_tier" title="公司等级">
          <option value="all">全部公司等级</option>
          <option value="A">A 类（重点投）</option>
          <option value="B">B 类</option>
          <option value="C">C 类</option>
        </select>
      </div>
      <div id="jd_list"></div>
    </div>
  </details>
  <details id="decidebox" class="cshell">
    <summary>🎯 投递决策 · 已收藏岗位 <span class="rnum" id="decide_meta"></span></summary>
    <div class="cbody">
      <div class="mnote">资格先出局 → 再看相关度 → 最后看证据，不做「匹配度 75%」这种加权。
        四类卡片只统计<b>已收藏岗位</b>（想去投的才值得决策）；点卡片筛下方列表。</div>
      <div class="pipe" id="decide_pipe"></div>
      <div class="mnote">进程数据只在本机浏览器里；点「导出投递进度」会把漏斗快照存成 JSON，日报脚本会读 `sources/pipeline.json` 并写进飞书文档。
        <button class="chip" id="pipe_export" title="导出投递漏斗快照，给每日文档用">⬇ 导出投递进度.json</button>
        <button class="chip" id="pipe_link" title="选一次 sources 目录，以后漏斗变化自动写 pipeline.json">🔗 连接题库目录（自动保存）</button>
        <span class="rnum" id="pipe_link_msg"></span></div>
      <div class="dgrid" id="decide_cards"></div>
      <div id="decide_fams"></div>
      <div class="jfilter" id="jobfilter">
        <span class="flab">适配</span>
        <button class="chip on" data-jf="rel" data-v="all">全部</button>
        <button class="chip" data-jf="rel" data-v="high">高相关</button>
        <button class="chip" data-jf="rel" data-v="gap">有缺口 / 资格不符</button>
        <span class="rnum" id="job_meta"></span>
      </div>
      <div class="trgrid" id="joblist"></div>
    </div>
  </details>
  <details id="ovbox" class="cshell" open>
    <summary>🗂 岗位总览 <span class="rnum" id="ov_meta"></span></summary>
    <div class="cbody">
      <div class="ovbar" id="ov_bar"></div>
      <div class="jfilter" id="ov_filter">
        <input type="search" id="ov_q" placeholder="搜公司 / 岗位 / 岗位族 / 关键词（两个视图共用）">
        <select id="ov_fam" title="岗位族"><option value="all">全部岗位族</option></select>
        <select id="ov_city" title="城市"><option value="all">全部城市</option></select>
        <select id="ov_batch" title="批次"><option value="all">全部批次</option></select>
        <select id="ov_tier" title="公司等级（雷达）">
          <option value="all">全部公司等级</option>
          <option value="A">A 类（重点投）</option>
          <option value="B">B 类（对口有波动）</option>
          <option value="C">C 类（观察池）</option>
        </select>
        <select id="ov_st" title="在招状态">
          <option value="all">全部在招状态</option>
          <option value="new">本周新增</option>
          <option value="open">在招</option>
          <option value="suspect">疑似下线</option>
          <option value="todo">待处理</option>
          <option value="saved">已收藏</option>
          <option value="dismissed">已忽略</option>
        </select>
        <button class="chip rst" id="comp_reset" title="清空全部筛选条件（两个视图一起重置）">↩ 重置</button>
      </div>
      <div class="ovtabs" id="ov_tabs">
        <button class="chip on" data-ov="co">🧩 公司一屏（推荐）</button>
        <button class="chip" data-ov="radar">📡 雷达列表</button>
        <button class="chip" data-ov="comp">📋 公司表 / 岗位表</button>
        <span class="rnum" id="ov_tip">同一份快照、同一套筛选；一屏=每家公司「雷达发现 + 官网 JD」放一起，公司表=老式表格。</span>
      </div>
      <div id="ov_comp" class="ovpane"></div>
      <div id="ov_radar" class="ovpane"></div>
      <div id="ov_co" class="ovpane on"></div>
    </div>
  </details>

</section>

<section id="view-comp" class="view">
  <details id="compbox" class="cshell">
    <summary>🏢 全部公司 · 💼 全部岗位 <span class="rnum" id="comp_meta"></span></summary>
    <div class="cbody">
      <div class="cnote" id="comp_note"></div>
      <div class="cstat" id="comp_stat"></div>
      <div class="chips" id="comp_chips_main">
        <span class="flab">性质</span>
        <button class="chip on" data-k="cls" data-v="all">全部</button>
        <button class="chip" data-k="cls" data-v="校招">校招 <b>0</b></button>
        <button class="chip" data-k="cls" data-v="实习">实习 <b>0</b></button>
        <button class="chip" data-k="cls" data-v="社招">社招 <b>0</b></button>
        <button class="chip" data-k="cls" data-v="未标明">未标明 <b>0</b></button>
        <span class="csep"></span><span class="flab">岗位族</span>
        <button class="chip on" data-k="fam" data-v="all">全部</button>
        <span id="fam_chips" style="display:contents"></span>
        <span class="csep"></span><span class="flab">公司</span>
        <button class="chip on" data-k="src" data-v="all">全部公司</button>
        <button class="chip" data-k="src" data-v="pool">雷达池</button>
        <button class="chip" data-k="src" data-v="enabled">已接入</button>
        <span class="csep"></span><span class="flab">JD 数据</span>
        <button class="chip on" data-k="cov" data-v="all">全部</button>
        <button class="chip" data-k="cov" data-v="jd">有 JD 直抓 <b>0</b></button>
        <button class="chip" data-k="cov" data-v="entry">无 JD 直抓 <b>0</b></button>
        <button class="chip" data-k="src" data-v="unset">未接入</button>
        <button class="chip" data-k="src" data-v="targets">仅目标池</button>
        <span class="csep"></span><span class="flab">入口</span>
        <button class="chip on" data-k="entry" data-v="all">全部</button>
        <button class="chip" data-k="entry" data-v="site">有官网入口 <b>0</b></button>
        <button class="chip" data-k="entry" data-v="plat">仅平台链接 <b>0</b></button>
      </div>
      <details class="moref" id="comp_more">
        <summary>⚙ 更多筛选（岗位状态 / 城市）<span class="fc" id="comp_more_n" hidden>0</span></summary>
        <div class="chips" id="comp_chips_more" style="padding:8px 0 2px">
          <span class="flab">岗位状态</span>
          <button class="chip on" data-k="st" data-v="all">全部</button>
          <button class="chip" data-k="st" data-v="open">在招</button>
          <button class="chip" data-k="st" data-v="suspect">疑似下线</button>
          <button class="chip" data-k="st" data-v="todo">待处理</button>
          <button class="chip" data-k="st" data-v="saved">已收藏</button>
          <button class="chip" data-k="st" data-v="dismissed">已忽略</button>
          <span class="csep"></span>
          <span class="flab">城市</span>
          <button class="chip on" data-k="city" data-v="all">全部</button>
          <span id="city_chips" style="display:contents"></span>
        </div>
      </details>
      <div class="rsec">全部公司（按 tier 分组，点开看公司表）</div>
      <div id="comp_tiers"></div>
      <div class="rsec">全部岗位（含已收藏 / 已忽略；按性质分组）</div>
      <div id="comp_jobs"></div>
    </div>
  </details>
  <details id="ncbox" class="cshell">
    <summary>📰 真实面经 · 📄 公司真题卷 <span class="rnum" id="nc_meta"></span></summary>
    <div class="cbody">
      <div class="cnote">面经帖来自牛客公开版块，只保留「公司 × 岗位 × 轮次 × 题目原文摘录 × 原帖链接」，不含发帖人信息。
        题目右侧 <b>Q-xxxx</b> 是题库里的同考点题号，点它直接跳到题库复习；「近似」是同考点不同措辞，「未入库」可点原帖看正文。</div>
      <div class="ncfilter">
        <div class="chips" id="nc_chips">
          <span class="flab">公司</span>
          <span id="nc_co_chips" style="display:contents"></span>
          <select id="nc_co_all" title="全部面经公司（含未显示的）"><option value="all">更多公司…</option></select>
        </div>
        <select id="nc_round"><option value="all">全部轮次</option></select>
        <select id="nc_role"><option value="all">全部方向</option></select>
        <label class="chk"><input type="checkbox" id="nc_onlyref"> 只看有题号</label>
      </div>
      <div id="nc_exp"></div>
      <div class="rsec">📄 公司真题卷（点链接去牛客在线作答；题干有版权限制，这里只登记元数据）</div>
      <div class="cbar">
        <input type="search" id="paper_q" placeholder="搜公司 / 卷名 / 岗位族">
        <select id="paper_co"><option value="all">全部公司</option></select>
        <select id="paper_fam"><option value="all">全部岗位族</option></select>
        <span class="rnum" id="paper_meta"></span>
      </div>
      <div id="nc_papers"></div>
    </div>
  </details>
  <details id="topicbox" class="cshell">
    <summary>🎯 牛客专项题库 · 选择题导航 <span class="rnum" id="topic_meta"></span></summary>
    <div class="cbody">
      <div class="cnote">题干与答案在牛客站内需登录且有版权限制，这里只做按方向的刷题导航与计数。</div>
      <div class="chips" id="nc_topics" style="gap:6px"></div>
    </div>
  </details>
</section>

<section id="view-rep" class="view">
<div class="mrow" style="margin-bottom:10px"><button class="mini" id="rep_back">← 返回首页</button>
  <span class="hint2">分析已并入首页入口，这里是完整版</span></div>
  <div class="panel tutpanel" id="tutbox">
    <div class="rhead"><b>📚 牛客面试宝典 · 考点地图</b>
      <span class="rnum" id="tut_meta"></span></div>
    <div class="mnote" id="tut_lead"></div>
    <div class="tuttabs" id="tut_tabs"></div>
    <div id="tut_body"></div>
    <div class="tutfoot">
      <span class="flab">刷题入口</span>
      <span id="tut_practice" style="display:contents"></span>
      <span class="mnote" style="flex:1 1 100%;margin:4px 0 0">
        宝典目录与「学习说明」抓自牛客公开页（未登录可读）；<b>权重 ★</b> 是按原文强调程度的人工标注
        （原文：必考且占比最大的是 C++ 基础与算法；决定 sp offer / 名企的是项目与算法），不是官方分值。
        题干与参考答案在牛客站内需登录且有版权限制，这里只做目录对齐与进度统计，不转载内容。
      </span>
    </div>
  </div>
  <div class="rpanel">
    <div class="rhead"><b>📈 学习分析</b>
      <span id="r_gen" class="rnum"></span></div>
    <div class="mnote">全部数据来自本机浏览器（自评记录 + 错题本），换设备请先用题库页「备份↓」导出。点数字卡或模块行可跳到对应筛选。</div>
    <div class="rsec">总览</div>
    <div class="rcards" id="r_cards"></div>
    <div class="rsec">近 8 周自测节奏（每周自评次数）</div>
    <div class="rchart" id="r_weeks"></div>
    <div class="rsec">模块掌握度（按平均分升序，最弱的排最前）</div>
    <table class="rtable"><thead><tr>
      <th>模块</th><th>已自测 / 总数</th><th>覆盖</th><th>平均分</th><th>薄弱</th><th>到期</th>
    </tr></thead><tbody id="r_mods"></tbody></table>
    <div class="rsec">高频标签（点击进题库搜索 · 字号越大出现越多）</div>
    <div class="tagcloud" id="r_tags"></div>
    <div class="rsec">下一步建议</div>
    <ul class="radv" id="r_adv"></ul>
    <div class="rfoot">
      <button class="mini" id="r_due">📋 今日该复习</button>
      <button class="mini" id="r_weak">🩹 薄弱题清单</button>
      <button class="mini" id="r_clean" title="把已自评 ≥3 且未到期的题移出错题本">🧹 清理错题本</button>
    </div>
  </div>

  <div class="panel" id="loopbox" style="margin-top:14px">
    <div class="rhead"><b>🔁 训练闭环</b><span class="rnum" id="loop_meta"></span></div>
    <div class="mnote">不看「做了多少题」，看「有没有变强」：7 天均值变化 / P0 掌握率 / 连续两次低分 /
      跨 7 天复测通过率 / 卡点模块。复测指同一题间隔 ≥7 天再自评，第一次评「已掌握」不代表长期掌握。</div>
    <div id="loop_body"></div>
    <div class="mrow" style="margin-top:8px">
      <button class="mini" id="loop_drill">🎯 生成今日训练（12 题）</button>
      <span class="rnum">顺序：到期 P0 → 未自测 P0 → 连续两次低分 → 薄弱 → 其他到期</span>
    </div>
  </div>

  <div class="panel" id="projbox" style="margin-top:14px">
    <div class="rhead"><b>🧩 项目证据链</b><span class="rnum" id="proj_meta"></span></div>
    <div class="mnote">每项技能都要能回答「凭什么说我会」：代码 → 指标 → 测试 → 面试表达。
      仓库/测试为空的项目按「证据不完整」处理，<b>不计入岗位卡的工程证据</b>。数据源：<code>companies/projects.json</code>。</div>
    <div id="proj_body"></div>
  </div>

  <div class="panel" id="healthbox" style="margin-top:14px">
    <div class="rhead"><b>🩺 系统健康</b><span class="rnum" id="health_meta"></span></div>
    <div class="mnote">数据质量比数量重要：红色 = 必须处理，黄色 = 需要人工看一眼。构建期指标在 <code>build.py</code> 里算，本地数据在浏览器里现算。</div>
    <div id="health_body"></div>
  </div>
</section>
</div>

<div id="mockov" style="display:none">
  <div class="mpanel">
    <div class="mhead"><b>🎤 模拟面试</b>
      <span id="m_conf"></span>
      <button class="mini" id="m_close">退出</button></div>
    <div id="m_setup">
      <div class="mrow">题源：<b id="m_src"></b> ｜ 抽题范围：
        <select id="m_pool">
          <option value="cur" selected>当前筛选结果</option>
          <option value="wrong">错题本</option>
          <option value="weak">薄弱题（自评≤待熟悉）</option>
          <option value="all">全部题库</option>
        </select>
      </div>
      <div class="mrow">题数：
        <select id="m_n"><option>5</option><option selected>10</option><option>15</option></select>
        ／ 每题限时：
        <select id="m_sec"><option value="180">3 分钟</option><option value="300" selected>5 分钟</option><option value="480">8 分钟</option><option value="0">不限时（练习）</option></select>
        ／ <label class="chk"><input type="checkbox" id="m_follow" checked> 作答后揭示高频追问</label>
      </div>
      <div class="mrow"><button id="m_start" style="padding:8px 20px">开始面试</button></div>
      <div class="mnote">作答方式：对着每道题**先口述完整回答**（自测纪律），再看「高频追问」自检有没有被问倒；每题自评三档——完全不会 / 待熟悉 / 已掌握，评分会计入间隔复习。抽题按当前筛选与岗位模板权重进行。</div>
    </div>
    <div id="m_run" style="display:none">
      <div class="mrow"><span id="m_pos"></span> ｜ 剩余 <b id="m_clock"></b>
        <button class="mini" id="m_prev">上一题</button>
        <button class="mini" id="m_skip">跳过本题</button></div>
      <div class="mqtitle" id="m_title"></div>
      <div class="mbranch" id="m_branches" style="display:none"></div>
      <textarea id="m_note" placeholder="作答要点草稿：口述前敲几个关键词提醒自己（仅本场保留，切题不丢）"></textarea>
      <div id="m_follows" style="display:none"><div class="gl">高频追问（自检）</div><ol id="m_flist"></ol></div>
      <div class="mrow"><button class="mini" id="m_reveal">揭示追问</button>
        <span class="gl">自评：</span>
        <button class="gbtn" data-v="1">完全不会</button>
        <button class="gbtn" data-v="2">待熟悉</button>
        <button class="gbtn" data-v="3">已掌握</button>
        <button id="m_next" style="margin-left:auto">下一题 →</button></div>
    </div>
    <div id="m_end" style="display:none"></div>
  </div>
</div>

<script src="fsrs-5.4.2.umd.js"></script>
<script src="bank-data.js"></script>
<script>
(function(){
  var files = (typeof MODFILES !== 'undefined') ? MODFILES : [];
  var left = files.length, done = false;
  function finish(){ if (done) return; done = true; window.__META_DONE__ = true; if (window.__bootApp) window.__bootApp(); }
  if (!left) { finish(); return; }
  files.forEach(function(f){
    var s = document.createElement('script');
    s.src = f;
    s.onload = s.onerror = function(){ if (--left <= 0) finish(); };
    document.head.appendChild(s);
  });
})();
</script>
<script>
// 壳层错误提示：数据就绪前脚本报错 → 加载屏显示原因（不再一片空白）
window.addEventListener('error', function(){
  var b = document.getElementById('view-boot');
  var m = document.getElementById('boot-msg');
  if (b && m && b.classList.contains('on'))
    m.textContent = '页面加载出错，请刷新重试（Ctrl+F5 强制刷新）';
});
</script>
<script>
// D1 暗色模式：主题初始化放在最前，避免亮色闪一下再变暗
(function(){
  try{
    if ((localStorage.getItem('ib_theme') || 'light') === 'dark')
      document.documentElement.dataset.theme = 'dark';
  }catch{}
})();
// 11 个数据常量（DATA/TARGETS/PROFILES/JOBS_SEED/HQ_CITY/RADAR/POOL/NC/TUT/PROJD/HEALTH）
// 由 bank-data.js 提供（本脚本之前加载）——壳先行渲染，数据独立加载；
// 慢网络下先显示「载入中」加载屏，而不是空白内容区。
const PROF_BY_ID = {}; PROFILES.forEach(p => PROF_BY_ID[p.id] = p);
const WRONG_KEY = 'ib_wrong_v1';
const REV_KEY = 'ib_review_v1';
// 间隔复习：自评分 1~4 → 下次复习间隔天数（SM-2 简化版）
const REV_DAYS = {1: 1, 2: 3, 3: 7, 4: 21};
// A1 FSRS-5 排程（vendored ts-fsrs 5.4.2，UMD 全局 window.FSRS，MIT）：
// 自评 1~4 → repeat() 由模型算下次到期，答得越差间隔越短并自适应；
// 存量自评只有 REV_DAYS 记录、无 FSRS 状态 → 回退旧固定间隔，兼容旧数据。
const FSRS_KEY = 'ib_fsrs_v1';
const FSRS_LIB = window.FSRS || null;
const fsrs = FSRS_LIB ? new FSRS_LIB.FSRS() : null;
let fsrsCards = {};
if (fsrs) {
  const _raw = lsGet(FSRS_KEY, {});
  Object.keys(_raw).forEach(id => {
    const c = _raw[id];
    c.due = new Date(c.due);
    if (c.last_review) c.last_review = new Date(c.last_review);
    fsrsCards[id] = c;
  });
}
function fsrsSave(){
  const out = {};
  Object.keys(fsrsCards).forEach(id => {
    const c = fsrsCards[id];
    out[id] = { due: c.due.toISOString(), stability: c.stability, difficulty: c.difficulty,
      state: c.state, reps: c.reps, lapses: c.lapses, learning_steps: c.learning_steps,
      scheduled_days: c.scheduled_days, last_review: c.last_review ? c.last_review.toISOString() : null };
  });
  lsSet(FSRS_KEY, out);
  return out;
}
function fsrsGrade(qid, grade, nowMs){
  if (!fsrs) return null;
  let card = fsrsCards[qid];
  if (!card) {
    card = { due: new Date(nowMs), stability: 0, difficulty: 0, state: FSRS_LIB.State.New,
      reps: 0, lapses: 0, learning_steps: 0, scheduled_days: 0, last_review: null };
  }
  card = fsrs.next(card, new Date(nowMs), grade).card;   // ts-fsrs 5.x: next() 按评分返回 {card, log}
  fsrsCards[qid] = card;
  fsrsSave();
  return card;
}
const OPEN_ALL = location.hash === '#all';   // 调试用：全部展开
const SCHEMA_VERSION = 2;                     // 本地数据/备份格式版本，导入时校验与迁移

// 统一封装浏览器存储：读失败降级为空，写失败必须让用户知道（不能假装已保存）
// 外链白名单：只允许 http/https，挡住 javascript:/data: 这类注入
function safeUrl(u){
  if (!u) return '';
  try {
    const x = new URL(u, location.href);
    return (x.protocol === 'http:' || x.protocol === 'https:') ? x.href : '';
  } catch (e) { return ''; }
}
function lsGet(k, dflt){
  try { const v = localStorage.getItem(k); return v == null ? dflt : JSON.parse(v); }
  catch (e) { console.warn('localStorage 读取失败', k, e); return dflt; }
}
function lsSet(k, v){
  try { localStorage.setItem(k, typeof v === 'string' ? v : JSON.stringify(v)); return true; }
  catch (e) {
    alert('本地存储写入失败：' + (e && e.message ? e.message : e) +
      '\n常见原因：隐私/无痕模式、存储空间已满、浏览器禁用了站点数据。\n本次修改没有保存，请先「备份↓」再换浏览器。');
    return false;
  }
}
let wrong = new Set(lsGet(WRONG_KEY, []));
let review = lsGet(REV_KEY, {});

// 复习/错题只保留两个写入入口，避免四处各写一遍造成不同步
function saveReview(){ lsSet(REV_KEY, review); _jmV++; _hitCache.sig = null; }
function saveWrong(){ lsSet(WRONG_KEY, [...wrong]); }
function toggleWrong(id){
  if (wrong.has(id)) wrong.delete(id); else wrong.add(id);
  saveWrong();
}
let SELFTEST = false;
let LASTHIT = [];            // 最近一次渲染命中的题，供模拟面试抽题
let tutFilter = null;        // 宝典章节筛选：{ids:Set, label}（点「练这一章」写入）
let corpFilter = '';         // 企业题库筛选：公司名；不走 TARGETS 下拉，覆盖面经里出现的全部公司
let tutTab = ((TUT.tutorials || [])[0] || {}).id;
// 术语同义词：搜一个词也能命中它的常见叫法（够用即可，不求全）
const SYN = {
  '显存': ['oom', 'kv', 'vram', 'hbm', 'memory'],
  'oom': ['显存', 'ooms', 'memory'],
  'kv': ['kv cache', 'pagedattention', '缓存'],
  '推理': ['serving', 'inference', 'vllm', '部署'],
  '并行': ['tp', 'pp', 'ep', 'dp', 'allreduce'],
  '量化': ['int8', 'fp8', 'awq', 'gptq', 'int4'],
  '调度': ['batching', 'scheduler', '排队'],
  '算子': ['kernel', 'cuda', 'triton'],
  '性能': ['latency', 'throughput', 'mfu', '瓶颈'],
  '多态': ['virtual', 'vtable', '虚函数'],
  '智能指针': ['shared_ptr', 'unique_ptr', 'weak_ptr', 'raii'],
};
function revState(q){
  const r = review[q.id];
  if (!r) return 'never';
  if (r.g <= 2) return 'weak';
  const due = (fsrs && fsrsCards[q.id])
    ? fsrsCards[q.id].due.getTime() <= Date.now()
    : (Date.now() - r.ts) >= REV_DAYS[r.g] * 864e5;
  return due ? 'due' : 'ok';
}

const ROLE_BY_KEY = {};
TARGETS.roles.forEach(r => ROLE_BY_KEY[r.key] = r);
const ALWAYS = new Set(TARGETS.always || []);

// 岗位口径：命中模块或子方向即算对口；算法机考与项目深挖所有岗位都要
function roleHit(q, r){
  if (!r) return false;
  if (ALWAYS.has(q.module)) return true;
  return (r.mods || []).includes(q.module) || (r.subs || []).includes(q.sub);
}
// 公司口径：主投岗位族 + 该公司额外列出的子方向 + 出现记录真实命中
// appearances 格式 "公司·岗位"——出现过该公司面试题的题卡，选该公司时必中
function coHit(q, c){
  if (!c) return false;
  if ((q.appearances || []).some(a => a.split("·")[0] === c.name)) return true;
  if ((c.extra || []).includes(q.sub)) return true;
  return (c.roles || []).some(k => roleHit(q, ROLE_BY_KEY[k]));
}

const $ = id => document.getElementById(id);
const list = $('list');

function esc(s){return String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
let SEARCHKW = '';
function hl(s){
  const text = esc(s);
  if (!SEARCHKW) return text;
  const k = SEARCHKW.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  try { return text.replace(new RegExp(k, 'gi'), m => '<mark>' + m + '</mark>'); } catch (e) { return text; }
}

const GRADES = [
  {v: 3, label: '已掌握', title: '能独立讲清原理、关键参数和取舍，也能接住追问'},
  {v: 2, label: '待熟悉', title: '知道大方向，但细节讲不完整、举例说不出'},
  {v: 1, label: '完全不会', title: '基本没思路，需要重新学'},
];
function gradeBar(q){
  const r = review[q.id];
  const cur = r ? (r.g >= 3 ? 3 : r.g === 2 ? 2 : 1) : 0;
  const when = r ? `上次：${GRADES.find(g => g.v === cur).label} · ${new Date(r.ts).toLocaleDateString()}` : '未自测';
  return `<div class="grade" data-q="${q.id}"><span class="gl">自评</span>
    ${GRADES.map(g => `<button class="gbtn ${cur === g.v ? 'on' : ''}" data-g="${q.id}" data-v="${g.v}"
      title="${g.title}">${g.label}</button>`).join('')}
    <span class="gstat">${when}</span></div>`;
}
const ST_NAME = {official: '官方文档', upstream: '上游项目', self_doc: '本人项目文档',
  self_exp: '本人实测', nowcoder: '牛客面经', video: '视频面经', inferred: '岗位推导'};

const QUIZ_KEY = 'ib_quiz_v1';
let QUIZ = {};
try { QUIZ = JSON.parse(localStorage.getItem(QUIZ_KEY) || '{}') || {}; } catch (e) { QUIZ = {}; }
function saveQuiz(){ try { localStorage.setItem(QUIZ_KEY, JSON.stringify(QUIZ)); } catch (e) {} }
function quizHtml(q){
  const c = q.choice; if (!c) return '';
  const st = QUIZ[q.id] || { p: [], d: 0, c: 0 };
  const pick = new Set(st.p || []);
  const btns = c.opts.map(o => {
    let cls = 'qopt';
    if (st.d){ if (c.ok.indexOf(o.k) >= 0) cls += ' good'; else if (pick.has(o.k)) cls += ' bad'; }
    else if (pick.has(o.k)) cls += ' pick';
    return `<button type="button" class="${cls}" data-qk="${o.k}" ${st.d ? 'disabled' : ''}><b>${o.k}.</b> ${esc(o.t)}</button>`;
  }).join('');
  const msg = st.d
    ? (st.c ? '<span class="qok">✓ 答对了</span>' : '<span class="qno">✗ 答错了</span>')
      + `<span class="qans">正确答案：${c.ok.join(' / ')}</span>`
    : '先自己选（可多选），再点「对答案」。';
  return `<div class="quizbox"><div class="qhint">选择题自测 · ${c.opts.length} 选 ${c.ok.length}</div>`
    + `<div class="qopts">${btns}</div>`
    + `<div class="qact"><button type="button" class="qsub"${st.d ? ' disabled' : ''}>对答案</button>`
    + `<button type="button" class="qshuf">打乱选项</button>`
    + (st.d ? '<button type="button" class="qagain">再试一次</button>' : '')
    + `</div><div class="qmsg">${msg}</div></div>`;
}

function card(q){
  const isW = wrong.has(q.id);
  const st = q.status === 'indexed' ? '<span class="tag">待补充</span>' : '';
  const ev = `<span class="ev ev${q.evidence}" title="证据等级：${{S1:'官方文档/JD',S2:'本人一手',S3:'社区面经',S4:'岗位推导预测'}[q.evidence]}">${q.evidence}</span>`;
  // 掌握状态点：自测模式下隐藏，避免提前泄露难度感
  const rs = revState(q);
  const dmap = {never: ['', '待学习'], weak: ['weak', '薄弱'],
                due: ['due', '今日复习'], ok: ['ok', '已掌握']};
  const dot = SELFTEST ? '' :
    `<span class="qdot ${dmap[rs][0]}" title="掌握状态来自你的自评记录"><i></i>${dmap[rs][1]}</span>`;
  // 收起态就能看到追问数量与第一条，不必展开全文
  const fs = followOf(q);
  const fq = (!SELFTEST && fs.length)
    ? `<div class="qf"><span class="fi">追问 ${fs.length} 条</span>` +
      `<span title="${esc(fs[0])}">${esc(fs[0].slice(0, 46))}${fs[0].length > 46 ? '…' : ''}</span></div>`
    : '';
  const aps = q.appearances || [];
  const qmeta = (q.sourceRef || aps.length)
    ? `<div class="qmeta">` +
      (q.sourceRef
        ? `<span>来源：<a href="${esc(q.sourceRef)}" target="_blank" rel="noopener">` +
          `${esc(q.sourceRef.length > 64 ? q.sourceRef.slice(0, 64) + '…' : q.sourceRef)}</a>` +
          `<span>（${ST_NAME[q.sourceType] || q.sourceType}）</span></span>`
        : '') +
      (aps.length
        ? `<span>真实出现：${aps.map(a => `<span class="tag appear">${esc(a)}</span>`).join(' ')}</span>`
        : '') +
      `</div>`
    : '';
  let body = qHtml(q);
  if (q.choice) {
    const qi = body.indexOf('<div class="ansbox">');
    body = qi >= 0 ? body.slice(0, qi) + quizHtml(q) + body.slice(qi) : quizHtml(q) + body;
  }
  const df = q.difficulty || 2;
  const stars = '★'.repeat(df) + '☆'.repeat(Math.max(0, 3 - df));
  return `<article class="q${q.choice ? ' quiz' : ''}${q.choice && (QUIZ[q.id] || {}).d ? ' done' : ''}" data-id="${q.id}">
    <div class="qh">
      <input type="checkbox" class="qsel" data-sel="${q.id}" title="选中后可批量操作"
        ${batchSel.has(q.id) ? 'checked' : ''}>
      <span class="pid">${q.id}</span>
      <span class="pri ${q.priority}">${q.priority}</span>
      <div class="qt">${hl(q.title)}</div>
      <span class="tag">${hl(q.sub || q.moduleName)}</span>
      <span class="tag" title="难度">${stars}</span>
      ${ev}${st}${dot}
      <button class="wrongmark ${isW?'on':''}" data-w="${q.id}">${isW?'已标错':'标错'}</button>
    </div>
    ${fq}
    <div class="body">${body}${qmeta}${relq(q)}${gradeBar(q)}</div>
  </article>`;
}

// F1 相关题互链：build 期按 tags 交集预计算的 q.related（top3）
function relq(q){
  const rel = q.related || [];
  if (!rel.length) return '';
  const chips = rel.map(id => {
    const r = QBY[id];
    if (!r) return '';
    return `<span class="rq" data-rq="${id}" title="${esc(r.title)}">${id} ${esc(r.title.slice(0, 18))}${r.title.length > 18 ? '…' : ''}</span>`;
  }).filter(Boolean).join('');
  return chips ? `<div class="relq"><span class="fi">相关</span>${chips}</div>` : '';
}

function modSel(){ return new Set(Array.from($('mod').selectedOptions).map(o => o.value).filter(v => v !== '')); }

const MODS_KEY = 'ib_mods';
let modsRestored = false;
let CHIPS_SIG = '';
function paintModChips(){
  if (!modsRestored) { modsRestored = true; applySavedMods(); }
  const box = $('modchips'); if (!box) return;
  const opts = [...$('mod').options].filter(o => o.value);
  const sel = new Set(opts.filter(o => o.selected).map(o => o.value));
  const sig = [...sel].sort().join(',') + '|' + opts.map(o => o.value + ':' + (o.dataset.count || '')).join(',');
  if (sig === CHIPS_SIG) return;   // 每次 render 都重建 DOM 太浪费
  CHIPS_SIG = sig;
  const one = (m, label, n) => `<button type="button" class="mchip${sel.has(m) ? ' on' : ''}" data-m="${esc(m)}" title="再点一次取消">${esc(label)}${n ? ` <b>${esc(String(n))}</b>` : ''}</button>`;
  box.innerHTML = `<button type="button" class="mchip${sel.size ? '' : ' on'}" data-m="__all">全部</button>` +
    opts.map(o => one(o.value, o.textContent.trim(), o.dataset.count)).join('');
}
function applySavedMods(){
  try {
    const saved = lsGet(MODS_KEY, null);
    if (!Array.isArray(saved)) return;
    const sel = $('mod');
    for (const o of sel.options) o.selected = saved.includes(o.value);
  } catch (e) { console.warn('模块筛选恢复失败', e); }
}
$('modchips').addEventListener('click', (event) => {
  const btn = event.target.closest('.mchip'); if (!btn) return;
  const m = btn.dataset.m, sel = $('mod');
  if (m === '__all') for (const o of sel.options) o.selected = false;
  else { const o = [...sel.options].find(x => x.value === m); if (o) o.selected = !o.selected; }
  lsSet(MODS_KEY, [...sel.options].filter(o => o.selected && o.value).map(o => o.value));
  paintModChips(); render();
});
function refreshSubs(){
  const ms = modSel();
  const cur = $('sub').value;
  const set = [...new Set(DATA.filter(q => !ms.size || ms.has(q.module))
                                .map(q => q.sub).filter(Boolean))].sort();
  $('sub').innerHTML = '<option value="">全部子方向</option>' +
    set.map(s => `<option value="${esc(s)}">${esc(s)}</option>`).join('');
  if (set.includes(cur)) $('sub').value = cur;
}

$('empty_clear').addEventListener('click', () => {
  $('q').value = '';
  ['pri', 'st', 'sub', 'dif', 'co', 'rl', 'prof', 'rev', 'qsort'].forEach(id => {
    const el = $(id); if (el) el.value = '';
  });
  [...$('mod').options].forEach(o => o.selected = false);
  $('wrong').checked = false; $('hidepred').checked = false; $('selftest').checked = false;
  corpFilter = ''; tutFilter = null;
  lsSet(MODS_KEY, []);
  CHIPS_SIG = ''; render();
});

// ── 题库导航：按考点 / 企业题库（对应截图里的分类卡片）──
function corpOf(q){
  const s = new Set();
  (q.appearances || []).forEach(a => { const n = String(a).split('·')[0].trim(); if (n) s.add(n); });
  (q.companies || []).forEach(n => { const t = String(n).split('·')[0].trim(); if (t) s.add(t); });
  return [...s];
}

let NAV_ALL = null;
let NAV_MORE_T = false, NAV_MORE_C = false;
let NAV_MOD = '';
const NAV_TOPIC_LIMIT = 18, NAV_CORP_LIMIT = 8;

function bankNavData(){
  const TM = new Map(), CM = new Map();
  const all = { name: '', label: '通用题库（全部）', n: 0, d: [0, 0, 0], subs: new Set() };
  DATA.forEach(q => {
    const d = Math.min(2, Math.max(0, (q.difficulty || 2) - 1));
    all.n++; all.d[d]++; all.subs.add(q.module + '|' + (q.sub || '未分类'));
    const k = q.module + '|' + (q.sub || '未分类');
    let t = TM.get(k);
    if (!t) { t = { module: q.module, moduleName: q.moduleName, sub: q.sub || '未分类', n: 0, d: [0, 0, 0] }; TM.set(k, t); }
    t.n++; t.d[d]++;
    corpOf(q).forEach(c => {
      let o = CM.get(c);
      if (!o) { o = { name: c, n: 0, d: [0, 0, 0], subs: new Set() }; CM.set(c, o); }
      o.n++; o.d[d]++; o.subs.add(q.sub || '未分类');
    });
  });
  return {
    topics: [...TM.values()].sort((a, b) => b.n - a.n || a.sub.localeCompare(b.sub)),
    corps: [...CM.values()].sort((a, b) => b.n - a.n || a.name.localeCompare(b.name)),
    all
  };
}

function renderBankNav(){
  const { topics, corps, all } = bankNavData();
  NAV_ALL = all;
  const modCnt = new Map();
  topics.forEach(t => modCnt.set(t.module, (modCnt.get(t.module) || 0) + t.n));
  const mods = [...modCnt.entries()].sort((a, b) => b[1] - a[1]);
  $('modrow').innerHTML =
    `<button class="mchip${NAV_MOD ? '' : ' on'}" data-m="">全部 <b>${topics.reduce((s, t) => s + t.n, 0)}</b></button>`
    + mods.map(([m, n]) => {
        const nm = (topics.find(t => t.module === m) || {}).moduleName || m;
        return `<button class="mchip${NAV_MOD === m ? ' on' : ''}" data-m="${esc(m)}">${esc(nm)} <b>${n}</b></button>`;
      }).join('');
  const tFiltered = NAV_MOD ? topics.filter(t => t.module === NAV_MOD) : topics;
  const tShow = NAV_MORE_T ? tFiltered : tFiltered.slice(0, NAV_TOPIC_LIMIT);
  $('topicgrid').innerHTML = tShow.map(t =>
    `<button class="tcard" data-mod="${esc(t.module)}" data-sub="${esc(t.sub)}">`
    + `<span class="tn">${esc(t.sub)}</span><span class="tm">${esc(t.moduleName)}</span>`
    + `<span class="tc">${t.n} 题 · 易 ${t.d[0]} 中 ${t.d[1]} 难 ${t.d[2]}</span></button>`).join('');
  $('more_topic').innerHTML = tFiltered.length > NAV_TOPIC_LIMIT
    ? `<button data-more="t">${NAV_MORE_T ? '收起' : `展开全部 ${tFiltered.length} 个考点`}</button>` : '';
  const cAll = [all, ...corps];
  const cShow = NAV_MORE_C ? cAll : cAll.slice(0, NAV_CORP_LIMIT);
  $('corpgrid').innerHTML = cShow.map(o => {
    const tot = o.n || 1;
    const p = o.d.map(x => (x / tot * 100).toFixed(1));
    return `<button class="ccard" data-co="${esc(o.name)}">`
      + `<span class="cn">${o.name ? esc(o.name) : o.label}</span>`
      + `<span class="cm"><b>${o.n}</b> 题 · ${o.subs.size} 个考点</span>`
      + `<span class="dbar2"><i class="d1" style="width:${p[0]}%"></i>`
      + `<i class="d2" style="width:${p[1]}%"></i><i class="d3" style="width:${p[2]}%"></i></span>`
      + `<span class="cd">易 ${o.d[0]} · 中 ${o.d[1]} · 难 ${o.d[2]}</span></button>`;
  }).join('');
  $('more_corp').innerHTML = cAll.length > NAV_CORP_LIMIT
    ? `<button data-more="c">${NAV_MORE_C ? '收起' : `展开全部 ${cAll.length} 个题库`}</button>` : '';
  $('nt_topic').textContent = topics.length + ' 个';
  $('nt_corp').textContent = corps.length + ' 家';
  syncNavSel();
}

function syncNavSel(){
  const ms = modSel(), sub = $('sub').value;
  document.querySelectorAll('#topicgrid .tcard').forEach(el =>
    el.classList.toggle('on', ms.has(el.dataset.mod) && el.dataset.sub === sub));
  document.querySelectorAll('#corpgrid .ccard').forEach(el =>
    el.classList.toggle('on', (el.dataset.co || '') === corpFilter));
  const hint = $('drillhint');
  if (!hint) return;
  const co = corpFilter ? `企业「${corpFilter}」` : '';
  const tp = (!corpFilter && sub) ? `考点「${sub}」` : '';
  hint.innerHTML = (co || tp)
    ? `当前范围：${co || tp} · ${LASTHIT.length} 题　<a class="clr" id="navclr">清除</a>`
    : `当前范围：全部 ${DATA.length} 题`;
  const c = navclrEl();
  if (c) c.addEventListener('click', () => { corpFilter = ''; render(); });
}
function navclrEl(){ return document.getElementById('navclr'); }

document.querySelectorAll('.ntab').forEach(b => b.addEventListener('click', () => {
  document.querySelectorAll('.ntab').forEach(x => x.classList.toggle('on', x === b));
  const t = b.dataset.nt;
  $('nav_topic').hidden = t !== 'topic';
  $('nav_corp').hidden = t !== 'corp';
  $('banknav').classList.toggle('compact', t === 'list');
}));

$('topicgrid').addEventListener('click', e => {
  const b = e.target.closest('.tcard'); if (!b) return;
  corpFilter = ''; $('co').value = '';
  $('mod').value = b.dataset.mod; refreshSubs(); $('sub').value = b.dataset.sub;
  render();
  $('list').scrollIntoView({ behavior: 'smooth', block: 'start' });
});

$('corpgrid').addEventListener('click', e => {
  const b = e.target.closest('.ccard'); if (!b) return;
  corpFilter = b.dataset.co || '';
  $('co').value = ''; $('mod').value = ''; refreshSubs(); $('sub').value = ''; $('dif').value = '';
  render();
  $('list').scrollIntoView({ behavior: 'smooth', block: 'start' });
});

$('modrow').addEventListener('click', e => {
  const b = e.target.closest('.mchip'); if (!b) return;
  NAV_MOD = b.dataset.m || ''; NAV_MORE_T = false; renderBankNav();
});
$('more_topic').addEventListener('click', () => { NAV_MORE_T = !NAV_MORE_T; renderBankNav(); });
$('more_corp').addEventListener('click', () => { NAV_MORE_C = !NAV_MORE_C; renderBankNav(); });

$('drill10').addEventListener('click', () => {
  if (!LASTHIT.length) { alert('当前范围没有题，先选一个考点或企业'); return; }
  $('m_n').value = '10';
  openMock();
  $('m_start').click();
});

var _hitCache = {sig: null, hit: null};
function render(){
  syncModNames();
  paintModChips();
  const kw = $('q').value.trim().toLowerCase();
  SEARCHKW = kw;
  const ms = modSel(), pri = $('pri').value, st = $('st').value;
  const sub = $('sub').value, dif = $('dif').value;
  const onlyW = $('wrong').checked;
  const coDef = TARGETS.companies.find(c => c.name === $('co').value);
  const rlDef = ROLE_BY_KEY[$('rl').value];
  SELFTEST = $('selftest').checked;

  // 关键词命中公司名/岗位名时，按那套口径过滤（这样直接搜 "Momenta" 也能用）
  let kwCo = null, kwRl = null, kwPlain = false;
var SEARCH_TEXT = window.__SEARCH__ || null;
var _searchState = 'idle';
function ensureSearchText(){
  if (_searchState !== 'idle') return;
  _searchState = 'loading';
  var s = document.createElement('script');
  s.src = 'bank-search.js';
  s.onload = function(){ SEARCH_TEXT = window.__SEARCH__ || null; _searchState = 'ready'; render(); };
  s.onerror = function(){ _searchState = 'idle'; };
  document.head.appendChild(s);
}
function qText(q){  // 检索文本（build 期生成，首次搜索时加载一次）；未加载时用元数据兜底
  if (SEARCH_TEXT && SEARCH_TEXT[q.id] !== undefined) return SEARCH_TEXT[q.id];
  if (q._t === undefined) {
    q._t = (q.title || '') + ' ' + q.id + ' ' + (q.tags || []).join(' ') + ' ' +
           (q.sub || '') + ' ' + (q.moduleName || '');
    q._t = q._t.replace(/\s+/g, ' ').toLowerCase();
  }
  return q._t;
}
  if (kw) {
    kwCo = TARGETS.companies.find(c =>
      c.name.toLowerCase().includes(kw) ||
      (c.aliases || []).some(a => a.toLowerCase().includes(kw)));
    kwRl = TARGETS.roles.find(r =>
      r.name.toLowerCase().includes(kw) ||
      (r.aliases || []).some(a => a.toLowerCase().includes(kw)));
  }

  const _hidePred = $('hidepred').checked, _revVal = $('rev').value, _profKey = $('prof').value;
  const _profDef = PROF_BY_ID[_profKey];
  function hayOf(q) {
    if (q._hay === undefined) {
      q._hay = (q.title + ' ' + q.id.toLowerCase() + ' ' + q.tags.join(' ') +
                ' ' + (q.sub || '') + ' ' + (q.appearances || []).join(' ') +
                ' ' + qText(q));
    }
    return q._hay;
  }
  const _sig = kw + '|' + Array.from(ms).sort().join(',') + '|' + (corpFilter || '') + '|' +
    sub + '|' + pri + '|' + st + '|' + dif + '|' + (onlyW ? 1 : 0) + '|' + wrong.size + '|' +
    (tutFilter ? tutFilter.ids.size : 0) + '|' + (_hidePred ? 1 : 0) + '|' + _revVal + '|' +
    (_profDef ? _profKey : '') + '|' + $('co').value + '|' + $('rl').value;
  let hit;
  if (_hitCache.sig === _sig && _hitCache.hit) { hit = _hitCache.hit.slice(); }
  else {
  hit = DATA.filter(q => {
    if (ms.size && !ms.has(q.module)) return false;
    if (corpFilter && !corpOf(q).includes(corpFilter)) return false;
    if (sub && q.sub !== sub) return false;
    if (pri && q.priority !== pri) return false;
    if (dif && q.difficulty !== +dif) return false;
    if (st && q.status !== st) return false;
    if (onlyW && !wrong.has(q.id)) return false;
    if (tutFilter && !tutFilter.ids.has(q.id)) return false;
    if (_hidePred && q.evidence === 'S4') return false;
    if (_revVal && revState(q) !== _revVal) return false;
    if (_profDef && (_profDef.weights[q.module] || 0) <= 0) return false;
    if (coDef && !coHit(q, coDef)) return false;
    if (rlDef && !roleHit(q, rlDef)) return false;
    if (!kw) return true;
    const hay = hayOf(q);  // 每题检索串只拼一次
    // 空格分隔 = AND；每个词再按同义词表扩展（2026-12-04）
    const terms = kw.replace(/[，。、；：？！,.;:?!()（）【】\[\]"'“”‘’]/g, ' ')
                     .split(/\s+/).filter(Boolean);
    return terms.every(term => {
      const cands = [term, ...(SYN[term] || [])];
      return cands.some(x => hay.includes(x)) ||
             (kwCo && coHit(q, kwCo)) || (kwRl && roleHit(q, kwRl));
    });
  });
    _hitCache = {sig: _sig, hit: hit.slice()};
  }

  // E4 排序（默认保持原有顺序；qsort 选择后重排 LASTHIT 前的 hit）
  const qsort = $('qsort').value;
  if (qsort === 'recent') {
    // C2/E4 修正：按出现记录日期排序（build 期从「## 出现记录」表抽取）
    const lastApp = q => ((q.dates || []).length ? (q.dates).reduce((m, d) => d > m ? d : m, '') : '');
    hit.sort((a, b) => lastApp(b).localeCompare(lastApp(a)));
  } else if (qsort === 'priority') {
    const po = { P0: 0, P1: 1, P2: 2 };
    hit.sort((a, b) => (po[a.priority] ?? 9) - (po[b.priority] ?? 9));
  } else if (qsort === 'review') {
    const lastRev = q => (review[q.id] ? review[q.id].ts : 0);
    hit.sort((a, b) => lastRev(a) - lastRev(b));
  } else if (qsort === 'weakness') {
    const sc = q => (review[q.id] ? review[q.id].score : 9);
    hit.sort((a, b) => sc(a) - sc(b));
  }

  // 增量渲染：先出前 100 题，底部「加载更多」继续追加（2041 题全量建 DOM 会卡）
  const STEP = 100;
  LASTHIT = hit; fcur = -1; shown = Math.min(STEP, hit.length);
  list.innerHTML = hit.slice(0, shown).map(card).join('') + moreBar(hit.length);
  ensureChunksFor(hit.slice(0, shown).map(q => q.id));
  if (kw && !SEARCH_TEXT && _searchState === 'idle') ensureSearchText();
  syncBatch();
  $('empty').style.display = hit.length ? 'none' : 'block';
  // 搜索/筛选时自动展开，省一次点击；自测模式下不展开，先自己答
  if (!SELFTEST && (kw || mod || pri || st || sub || dif || onlyW || coDef || rlDef || corpFilter || OPEN_ALL)) {
    [...list.querySelectorAll('.q')].slice(0, 20).forEach(el => el.classList.add('open'));
  }
  if (SELFTEST) list.classList.add('selftest'); else list.classList.remove('selftest');
  let _nAns = 0, _nDraft = 0, _nApp = 0, _nDue = 0;
  for (let _i = 0; _i < DATA.length; _i++) {
    const _q = DATA[_i], _s = _q.status;
    if (_s === 'answered' || _s === 'verified') _nAns++; else if (_s === 'draft') _nDraft++;
    if ((_q.appearances || []).length) _nApp++;
    if (revState(_q) === 'due') _nDue++;
  }
  $('stat').textContent = `共 ${DATA.length} 题 ｜ 当前 ${hit.length} 题 ｜ `
    + `已答 ${_nAns} ｜ 草稿 ${_nDraft} ｜ 错题 ${wrong.size} ｜ `
    + `有出现记录 ${_nApp} ｜ `
    + `已自测 ${Object.keys(review).length} ｜ 今日该复习 ${_nDue}`;
  $('scards').title = $('stat').textContent;
  syncChips(); syncPills(); renderScards(); syncNavSel();

  // 宝典章节筛选提示条（从「分析 → 考点地图」跳进来时显示）
  const tb = $('tutbanner');
  if (tutFilter) {
    tb.hidden = false;
    const kindTxt = tutFilter.kind === 'today' ? '🎯 今日训练' : '📚 宝典章节';
    tb.innerHTML = `${kindTxt}：<b>${esc(tutFilter.label || '')}</b> · ${tutFilter.ids.size} 题`
      + ` <button id="tutclear" title="取消章节筛选，回到全部题目">×</button>`;
  } else {
    tb.hidden = true;
  }

  // 口径说明：让人知道"为什么这些题被算进来"
  const tips = [];
  const tCo = coDef || kwCo, tRl = rlDef || kwRl;
  if (tCo) tips.push(`公司 <b>${esc(tCo.name)}</b>（主投 ${esc(tCo.main || '—')}）`);
  if (tRl) tips.push(`岗位族 <b>${esc(tRl.name)}</b>：${esc(tRl.focus || '')}`);
  if (tips.length) {
    const uni = (TARGETS.universal || [])
      .map(m => DATA.filter(q => q.module === m).length).reduce((a, b) => a + b, 0);
    tips.push(`另有 <b>${uni}</b> 道算法机考为所有人的门槛项，不参与上面的口径`);
    tips.push('口径按 JD 推导，<span class="warn">不是该公司真实考题</span>');
  }
  $('hint').innerHTML = tips.join('　·　');
  syncURL();
}

// E5+B2：筛选与深链进 URL。#bank?q=..&mod=..&chip=p0,wrong 可分享/收藏；
// #Q-0635 单卡直达。syncURL 在题库视图每次 render 后回写（replaceState 不产生历史）。
// E1 筛选预设：把当前筛选+chips 组合存成命名预设，一键恢复（localStorage ib_presets）
const PRESET_KEY = 'ib_presets';
function filterState(){
  const p = new URLSearchParams();
  const q = $('q').value.trim(); if (q) p.set('q', q);
  ['mod','sub','dif','co','prof','rev'].forEach(k => { if ($(k).value) p.set(k, $(k).value); });
  const chips = [...document.querySelectorAll('#chips .chip.on')]
    .map(c => c.dataset.c).filter(c => c !== 'all');
  if (chips.length) p.set('chip', chips.join(','));
  if ($('wrong').checked) p.set('wrong', '1');
  if ($('selftest').checked) p.set('selftest', '1');
  return p.toString();
}
function applyFilterState(s){
  const p = new URLSearchParams(s);
  $('q').value = p.get('q') || '';
  ['mod','sub','dif','co','prof','rev'].forEach(k => { $(k).value = p.get(k) || ''; });
  $('wrong').checked = p.get('wrong') === '1';
  $('selftest').checked = p.get('selftest') === '1';
  const chips = (p.get('chip') || '').split(',').filter(Boolean);
  document.querySelectorAll('#chips .chip').forEach(c =>
    c.classList.toggle('on', c.dataset.c === 'all' ? !chips.length : chips.includes(c.dataset.c)));
  render();
}
function refreshPresets(){
  const ps = lsGet(PRESET_KEY, {});
  $('preset_sel').innerHTML = '<option value="">预设…</option>' +
    Object.keys(ps).sort().map(n => `<option value="${esc(n)}">${esc(n)}</option>`).join('');
}
$('preset_save').addEventListener('click', () => {
  const name = prompt('预设名称（如：Momenta 冲刺）：');
  if (!name) return;
  const ps = lsGet(PRESET_KEY, {});
  ps[name] = filterState();
  lsSet(PRESET_KEY, ps);
  refreshPresets();
  $('preset_sel').value = name;
});
$('preset_sel').addEventListener('change', e => {
  const n = e.target.value; if (!n) return;
  const ps = lsGet(PRESET_KEY, {});
  if (e.altKey) {                                   // Alt+点选项 = 删除
    if (confirm(`删除预设「${n}」？`)) { delete ps[n]; lsSet(PRESET_KEY, ps); refreshPresets(); }
    return;
  }
  if (ps[n]) applyFilterState(ps[n]);
});

function syncURL(){
  if (curView !== 'bank') return;
  const p = new URLSearchParams();
  const q = $('q').value.trim(); if (q) p.set('q', q);
  ['mod','sub','dif','co','prof','rev'].forEach(k => { if ($(k).value) p.set(k, $(k).value); });
  const chips = [...document.querySelectorAll('#chips .chip.on')]
    .map(c => c.dataset.c).filter(c => c !== 'all');
  if (chips.length) p.set('chip', chips.join(','));
  if ($('wrong').checked) p.set('wrong', '1');
  if ($('selftest').checked) p.set('selftest', '1');
  const s = p.toString();
  const h = '#bank' + (s ? '?' + s : '');
  if (location.hash !== h) { try { history.replaceState(null, '', h); } catch {} }
}
function applyURL(){
  const h = decodeURIComponent(location.hash || '');
  let m = h.match(/^#([Qq]-\d{3,4})$/);          // B2 单卡深链
  if (m) {
    showView('bank'); $('q').value = m[1].toUpperCase();
    render(); window.scrollTo(0, 0);
    return;
  }
  m = h.match(/^#bank(?:\?(.*))?$/);              // E5 筛选恢复
  if (m && m[1]) {
    showView('bank');
    const p = new URLSearchParams(m[1]);
    if (p.get('q') != null) $('q').value = p.get('q');
    ['mod','sub','dif','co','prof','rev'].forEach(k => { if (p.get(k) != null) $(k).value = p.get(k); });
    if (p.get('wrong') === '1') $('wrong').checked = true;
    if (p.get('selftest') === '1') $('selftest').checked = true;
    const chips = (p.get('chip') || '').split(',').filter(Boolean);
    if (chips.length) document.querySelectorAll('#chips .chip').forEach(c =>
      c.classList.toggle('on', chips.includes(c.dataset.c)));
    render();
  }
}
window.addEventListener('hashchange', () => {
  const h = location.hash || '';
  const _v = h.slice(1).split('?')[0];
  if (['home', 'bank', 'jobs', 'comp', 'rep'].includes(_v)) { showView(_v); return; }
  if (/^#[Qq]-\d{3,4}$/.test(h) || h.startsWith('#bank?')) applyURL();
});

// 自评 1~4 写入复习计划；不会/想不起自动进错题本（卡片按钮与快捷键共用）
// 每次自评同时追加训练历史（首页「最近训练记录」与「今日任务」的完成度来源）
const HIST_KEY = 'ib_hist_v1';
let hist = lsGet(HIST_KEY, []);
function pushHist(qid, v){
  hist.push({ i: qid, g: v, t: Date.now(), m: MOCK.live ? 1 : 0 });
  if (hist.length > 600) hist = hist.slice(-500);
  lsSet(HIST_KEY, hist);
}
function setGrade(qid, v){
  review[qid] = { g: v, ts: Date.now() };
  saveReview();
  pushHist(qid, v);
  const fcard = fsrsGrade(qid, v, Date.now());   // A1: FSRS 排程
  if (v <= 2 && !wrong.has(qid)) {
    wrong.add(qid);
    saveWrong();
  }
  return fcard;
}

// ---- 批量操作 ----
const batchSel = new Set();
function updateBatchBar(){
  const bar = $('batchbar');
  if (!bar) return;
  bar.style.display = batchSel.size ? 'flex' : 'none';
  $('batch_n').textContent = batchSel.size;
}
function syncBatch(){
  [...document.querySelectorAll('.qsel')].forEach(cb => {
    cb.checked = batchSel.has(cb.dataset.sel);
  });
  updateBatchBar();
}
let batchArm = null;
function disarmBatch(){
  batchArm = null;
  document.querySelectorAll('#batchbar [data-b]').forEach(b => {
    b.classList.remove('arm');
    if (b.dataset.label) b.textContent = b.dataset.label;
  });
}
$('batchbar').addEventListener('click', e => {
  const btn = e.target.closest('[data-b]'); if (!btn) return;
  const act = btn.dataset.b;
  if (act === 'clear') { disarmBatch(); batchSel.clear(); syncBatch(); return; }
  if (batchSel.size === 0) return;
  // 两段式：第一次只“上膛”，同键再点一次才执行；点别的键会换目标
  if (batchArm !== act) {
    disarmBatch();
    batchArm = act;
    btn.classList.add('arm');
    if (!btn.dataset.label) btn.dataset.label = btn.textContent;
    btn.textContent = btn.dataset.label + ' ✓ 再点确认';
    return;
  }
  disarmBatch();
  const ids = [...batchSel].filter(id => QBY[id]);
  if (act === 'wrong') {
    ids.forEach(id => wrong.add(id));
    saveWrong();
  } else if (act === 'unwrong') {
    ids.forEach(id => wrong.delete(id));
    saveWrong();
  } else if (act[0] === 'g') {
    const v = +act.slice(1);
    ids.forEach(id => setGrade(id, v));
  }
  batchSel.clear();
  render();
});

// ---- 导出 Markdown 复习单 ----
function exportReviewMarkdown(){
  const ids = [...new Set([...wrong, ...Object.keys(review).filter(id => review[id].g <= 2)])]
    .filter(id => QBY[id]);
  if (!ids.length) { alert('还没有薄弱题或错题——先在训练卡或题库里自评 1~2 分试试。'); return; }
  const d = new Date();
  const pad = n => String(n).padStart(2, '0');
  const lines = [`# 面试复习单 ${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`,
    '', `共 ${ids.length} 题（错题本 + 自评≤2）。每题：题目、追问、来源、你的草稿。`, ''];
  ids.sort().forEach(id => {
    const q = QBY[id];
    lines.push(`## ${q.id} ${q.title}`, '');
    lines.push(`- 模块：${q.moduleName || q.module} ｜ 子方向：${q.sub || '-'} ｜ 优先级：${q.priority}`);
    if (review[id]) lines.push(`- 上次自评：${review[id].g}`);
    if (wrong.has(id)) lines.push('- 在错题本中');
    const fs = followOf(q);
    if (fs.length) {
      lines.push('', '**高频追问**');
      fs.forEach((x, i) => lines.push(`${i + 1}. ${x}`));
    }
    const note = (MOCK && MOCK.notes && MOCK.notes[id]) ? MOCK.notes[id] : '';
    if (note.trim()) lines.push('', '**我的草稿**', '', '```', note.trim(), '```');
    if (q.sourceRef) lines.push('', `来源：${q.sourceRef}`);
    lines.push('');
  });
  const blob = new Blob([lines.join('\n')], { type: 'text/markdown;charset=utf-8' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `面试复习单_${d.getFullYear()}${pad(d.getMonth() + 1)}${pad(d.getDate())}.md`;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
}
$('exp_md').addEventListener('click', exportReviewMarkdown);
function pipelineExportData(){
  const jobs = loadJobs();
  const rows = jobs.map(j => {
    const stage = pipeOf(j);
    if (!stage) return null;
    return {company: j.company || '', title: j.title || '', city: j.city || '',
            stage: stage, stage_label: (PIPE_STAGES.find(s => s.k === stage) || {}).label || stage,
            events: pipeEvents(j)};
  }).filter(Boolean);
  const counts = {};
  PIPE_STAGES.forEach(s => counts[s.k] = rows.filter(r => r.stage === s.k).length);
  return {exported_at: new Date().toISOString(), total_saved: jobs.length, total_in_pipeline: rows.length,
          counts: counts, jobs: rows};
}
function exportPipeline(){
  const data = pipelineExportData();
  const blob = new Blob([JSON.stringify(data, null, 2)], {type: 'application/json;charset=utf-8'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `pipeline_${new Date().toISOString().slice(0, 10)}.json`;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
}
$('pipe_export').addEventListener('click', exportPipeline);

// File System Access API：连接一次 sources 目录，之后漏斗一变化就自动写 pipeline.json
var pipeDirHandle = null;
const FS_DB = 'ib_fs', FS_STORE = 'kv';
function fsOpen(){ return new Promise(function(res, rej){ var r = indexedDB.open(FS_DB, 1); r.onupgradeneeded = function(){ r.result.createObjectStore(FS_STORE); }; r.onsuccess = function(){ res(r.result); }; r.onerror = function(){ rej(r.error); }; }); }
function fsGet(k){ return fsOpen().then(function(db){ return new Promise(function(res){ var q = db.transaction(FS_STORE).objectStore(FS_STORE).get(k); q.onsuccess = function(){ res(q.result); }; q.onerror = function(){ res(null); }; }); }); }
function fsSet(k, v){ return fsOpen().then(function(db){ return new Promise(function(res){ var q = db.transaction(FS_STORE, 'readwrite').objectStore(FS_STORE).put(v, k); q.onsuccess = function(){ res(); }; q.onerror = function(){ res(); }; }); }); }
function pipeMsg(t){ var el = $('pipe_link_msg'); if (el) el.textContent = t || ''; }
function paintPipeLink(){ var b = $('pipe_link'); if (!b) return; if (pipeDirHandle) { b.textContent = '🔗 已连接目录'; b.classList.add('on'); } else { b.textContent = '🔗 连接题库目录（自动保存）'; b.classList.remove('on'); } }
async function connectPipeDir(){
  if (!window.showDirectoryPicker) { alert('这个浏览器不支持目录写入（要用 Edge/Chrome 通过 http(s) 打开）'); return; }
  try {
    var h = await window.showDirectoryPicker({ mode: 'readwrite' });
    pipeDirHandle = h; await fsSet('pipeDir', h); paintPipeLink(); await autoWritePipeline(); pipeMsg('已连接，漏斗变化会自动保存');
  } catch (e) { /* 用户取消 */ }
}
var pipeWriteTimer = null;
function scheduleAutoWrite(){ if (!pipeDirHandle) return; clearTimeout(pipeWriteTimer); pipeWriteTimer = setTimeout(function(){ autoWritePipeline(); }, 1200); }
async function autoWritePipeline(){
  if (!pipeDirHandle) return;
  try {
    var perm = await pipeDirHandle.queryPermission({ mode: 'readwrite' });
    if (perm !== 'granted') { perm = await pipeDirHandle.requestPermission({ mode: 'readwrite' }); if (perm !== 'granted') { pipeMsg('没有写权限'); return; } }
    var fh = await pipeDirHandle.getFileHandle('pipeline.json', { create: true });
    var w = await fh.createWritable();
    await w.write(JSON.stringify(pipelineExportData(), null, 2));
    await w.close();
    pipeMsg('已自动保存 ' + new Date().toLocaleTimeString('zh-CN', { hour12: false }));
  } catch (e) { pipeMsg('自动保存失败：' + (e && e.message ? e.message : e)); }
}
$('pipe_link').addEventListener('click', connectPipeDir);
fsGet('pipeDir').then(function(h){ if (h) { pipeDirHandle = h; paintPipeLink(); autoWritePipeline(); } });

$('home_rep').addEventListener('click', () => showView('rep'));
$('home_tut').addEventListener('click', () => { showView('rep'); renderTut(); $('tutbox').scrollIntoView({ block: 'center' }); });
$('rep_back').addEventListener('click', () => showView('home'));
$('mfilter').addEventListener('click', () => {
  document.querySelector('.bar').classList.toggle('filters-open');
});

list.addEventListener('click', e => {
  const qopt = e.target.closest('.qopt');
  if (qopt) {
    const art = qopt.closest('article'), id = art && art.dataset.id, q = id && QBY[id];
    if (!q || !q.choice) return;
    const st = QUIZ[id] || (QUIZ[id] = { p: [], d: 0, c: 0 });
    if (st.d) return;
    const k = qopt.dataset.qk, at = st.p.indexOf(k);
    at >= 0 ? st.p.splice(at, 1) : st.p.push(k);
    saveQuiz(); repaintCards([id]);
    return;
  }
  const qsub = e.target.closest('.qsub');
  if (qsub) {
    const art = qsub.closest('article'), id = art && art.dataset.id, q = id && QBY[id];
    if (!q || !q.choice) return;
    const st = QUIZ[id] || (QUIZ[id] = { p: [], d: 0, c: 0 });
    if (st.d) return;
    const a = st.p.slice().sort().join(','), b = q.choice.ok.slice().sort().join(',');
    st.d = 1; st.c = (a === b && a !== '') ? 1 : 0;
    saveQuiz(); repaintCards([id]);
    return;
  }
  const qshuf = e.target.closest('.qshuf');
  if (qshuf) {
    const box = qshuf.closest('.quizbox'), wrap = box && box.querySelector('.qopts');
    if (wrap) {
      const kids = [...wrap.children];
      for (let i = kids.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        wrap.appendChild(kids[j]); kids.splice(j, 1);
      }
    }
    return;
  }
  const qagain = e.target.closest('.qagain');
  if (qagain) {
    const art = qagain.closest('article'), id = art && art.dataset.id;
    if (id) { delete QUIZ[id]; saveQuiz(); repaintCards([id]); }
    return;
  }
  // 批量勾选：只切选中态，不触发展开
  const sel = e.target.closest('.qsel');
  if (sel) {
    e.stopPropagation();
    const id = sel.dataset.sel;
    sel.checked ? batchSel.add(id) : batchSel.delete(id);
    updateBatchBar();
    return;
  }
  // F1 相关题互链：点击 → 题库搜索定位该题
  const rq = e.target.closest('.rq[data-rq]');
  if (rq) {
    $('q').value = rq.dataset.rq;
    render();
    window.scrollTo({ top: 0, behavior: 'smooth' });
    return;
  }
  const wb = e.target.closest('[data-w]');
  if (wb) {
    const id = wb.dataset.w;
    toggleWrong(id);
    wb.classList.toggle('on');
    wb.textContent = wrong.has(id) ? '已标错' : '标错';
    $('stat').textContent = $('stat').textContent.replace(/错题 \d+/, '错题 ' + wrong.size);
    return;
  }
  // 自评分按钮：1 不会 / 2 想不起来 / 3 基本掌握 / 4 可答追问 → 安排间隔复习
  const gbtn = e.target.closest('.gbtn');
  if (gbtn) {
    const qid = gbtn.dataset.g, v = +gbtn.dataset.v;
    const fcard = setGrade(qid, v);
    const bar = gbtn.closest('.grade');
    bar.querySelectorAll('.gbtn').forEach(b =>
      b.classList.toggle('on', +b.dataset.v === v));
    const gs = bar.querySelector('.gstat');
    let nextTxt;
    if (v <= 2) nextTxt = ' · 已标薄弱';
    else if (fcard) {
      const days = Math.max(0, Math.round((fcard.due.getTime() - Date.now()) / 864e5));
      nextTxt = days <= 0 ? ' · 今日复训' : ` · ${days} 天后复习（FSRS）`;
    } else nextTxt = ` · ${REV_DAYS[v]} 天后复习`;
    if (gs) gs.textContent = `上次自评 ${v} · ${new Date().toLocaleDateString()}` + nextTxt;
    render();
    return;
  }
  const head = e.target.closest('.qh');
  if (head) head.parentElement.classList.toggle('open');
});

// ---- 顶部学习数据卡：点击跳对应筛选 ----
function renderScards(){
  const tested = Object.keys(review).filter(id => QBY[id]);
  const dueN  = tested.filter(id => isDue(id)).length;
  const weakN = tested.filter(id => review[id].g <= 2).length;
  $('scards').innerHTML = `
    <div class="scard" data-s="none"><b>${DATA.length}</b><small>总题目 · 已自测 ${tested.length}</small></div>
    <div class="scard ${dueN ? 'warn' : ''}" data-s="due"><b>${dueN}</b><small>今日待复习</small></div>
    <div class="scard ${weakN ? 'warn' : ''}" data-s="weak"><b>${weakN}</b><small>薄弱题目</small></div>
    <div class="scard ${wrong.size ? 'warn' : ''}" data-s="wrong"><b>${wrong.size}</b><small>错题本</small></div>`;
}
$('scards').addEventListener('click', e => {
  const c = e.target.closest('.scard'); if (!c) return;
  const s = c.dataset.s;
  if (s === 'due' || s === 'weak') $('rev').value = s;
  else if (s === 'wrong') $('wrong').checked = true;
  else return;
  showView('bank'); window.scrollTo(0, 0); render();
});

// ---- 快捷筛选 chips：一级高频条件，与详细筛选控件双向同步 ----
function syncChips(){
  const on = {
    p0: $('pri').value === 'P0',
    due: $('rev').value === 'due', weak: $('rev').value === 'weak',
    wrong: $('wrong').checked, real: $('hidepred').checked,
    selftest: $('selftest').checked };
  $('selftest_v').checked = $('selftest').checked;
  document.querySelectorAll('#chips .chip').forEach(ch => {
    const c = ch.dataset.c;
    ch.classList.toggle('on', c === 'all' ? !Object.values(on).some(Boolean) : !!on[c]);
  });
}
$('chips').addEventListener('click', e => {
  const ch = e.target.closest('.chip'); if (!ch) return;
  const c = ch.dataset.c;
  if (c === 'all') {
    $('pri').value = ''; $('rev').value = '';
    $('wrong').checked = $('hidepred').checked = $('selftest').checked = false;
    tutFilter = null;
  } else if (c === 'p0') $('pri').value = $('pri').value === 'P0' ? '' : 'P0';
  else if (c === 'due' || c === 'weak') $('rev').value = $('rev').value === c ? '' : c;
  else if (c === 'wrong') $('wrong').checked = !$('wrong').checked;
  else if (c === 'real') $('hidepred').checked = !$('hidepred').checked;
  else if (c === 'selftest') $('selftest').checked = !$('selftest').checked;
  render();
});
// 更多筛选里的「自测模式」开关：与内部隐藏 checkbox 双向同步
$('selftest_v').addEventListener('change', e => {
  $('selftest').checked = e.target.checked;
  render();
});

// ---- 详细筛选的条件 pills：可单独移除，不必整体重置 ----
function syncPills(){
  const defs = [
    ['co', '公司', $('co').value],
    ['rl', '岗位', $('rl').value && (ROLE_BY_KEY[$('rl').value] || {}).name],
    ['prof', '模板', $('prof').value && (PROF_BY_ID[$('prof').value] || {}).name],
    ['mod', '模块', (()=>{const m=modSel();return m.size?(m.size===1?MODNAME[[...m][0]]:[...m].slice(0,2).map(x=>MODNAME[x]||x).join('、')+(m.size>2?' '+m.size+'个':'')):''})()],
    ['sub', '子方向', $('sub').value],
    ['pri', '优先级', $('pri').value],
    ['dif', '难度', $('dif').value && '★'.repeat(+$('dif').value)],
    ['st', '状态', $('st').value], ['rev', '复习', $('rev').value],
  ];
  const pills = defs.filter(d => d[2]).map(([id, label, val]) =>
    `<span class="fpill"><b>${label}：${esc(val)}</b><i data-p="${id}" title="单独移除这个条件">×</i></span>`);
  $('fpills').innerHTML = pills.join('');
  $('fcount').textContent = pills.length;
  $('fcount').style.display = pills.length ? 'inline-block' : 'none';
}
$('fpills').addEventListener('click', e => {
  const i = e.target.closest('[data-p]'); if (!i) return;
  $(i.dataset.p).value = '';
  render();
});

// ---- 桌面快捷键：/ 搜索 · J/K 上下题 · 空格展开 · 1-4 自评 · W 标错 ----
let fcur = -1;
function moveFocus(d){
  if (!LASTHIT.length) return;
  fcur = Math.min(LASTHIT.length - 1, Math.max(0, fcur + d));
  const el = list.children[fcur];
  if (!el) return;
  list.querySelectorAll('.q.foc').forEach(x => x.classList.remove('foc'));
  el.classList.add('foc');
  el.scrollIntoView({ block: 'center' });
}
document.addEventListener('keydown', e => {
  if ((e.ctrlKey || e.metaKey) && (e.key === 'k' || e.key === 'K')) {
    e.preventDefault(); showView('bank'); $('q').focus(); $('q').select(); return;   // B1
  }
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  const tag = e.target.tagName;
  if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') {
    if (e.key === 'Escape') {
      if (e.target.value) { e.target.value = ''; render(); }
      e.target.blur();
    }
    return;
  }
  if (e.key === 'Escape') {
    if ($('mockov').style.display === 'block') {
      clearInterval(MOCK.timer); MOCK.live = false; $('mockov').style.display = 'none';
    }
    return;
  }
  if ($('mockov').style.display === 'block') {
    // 训练卡内：1–4 自评 · 空格/回车 揭示追问 · ←/→ 切题（2026-12-04）
    if ($('m_run').style.display === 'none') return;
    if (e.key >= '1' && e.key <= '4') { e.preventDefault(); gradeMock(e.key === '4' ? 3 : +e.key); return; }
    if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); $('m_reveal').click(); return; }
    if (e.key === 'ArrowRight') { e.preventDefault(); nextQ(); return; }
    if (e.key === 'ArrowLeft') { e.preventDefault(); prevQ(); return; }
    return;
  }
  if (e.key === '/') { e.preventDefault(); $('q').focus(); $('q').select(); }
  else if (e.key === 'j' || e.key === 'J') moveFocus(fcur < 0 ? 0 : 1);
  else if (e.key === 'k' || e.key === 'K') moveFocus(-1);
  else if (e.key === 'Enter' || e.key === ' ') {
    const el = list.children[fcur];
    if (el) { e.preventDefault(); el.classList.toggle('open'); }
  }
  else if (['1', '2', '3', '4'].includes(e.key)) {
    const el = list.children[fcur];
    if (el) {
      setGrade(el.dataset.id, +e.key);
      const v = +e.key, bar = el.querySelector('.grade');
      if (bar) {
        bar.querySelectorAll('.gbtn').forEach(b => b.classList.toggle('on', +b.dataset.v === v));
        const gs = bar.querySelector('.gstat');
        if (gs) gs.textContent = `上次自评 ${v} · ${new Date().toLocaleDateString()}`
          + (v <= 2 ? ' · 已标薄弱' : ` · ${REV_DAYS[v]} 天后复习`);
      }
      render();
      const el2 = list.children[fcur];
      if (el2) el2.classList.add('foc');
    }
  }
  else if (e.key === 'w' || e.key === 'W') {
    const el = list.children[fcur];
    if (el) {
      const id = el.dataset.id;
      toggleWrong(id);
      render();
      const el2 = list.children[fcur];
      if (el2) el2.classList.add('foc');
    }
  }
});

// 复习数据备份：导出/导入（schema_version=2；导入前校验 → 预览 → 默认合并）
function backupPayload(){
  const jobs = lsGet(LOCAL_JOBS_KEY, []);
  return {
    app: 'CareerOS', schema_version: SCHEMA_VERSION,
    exported_at: new Date().toISOString(),
    counts: {review: Object.keys(review).length, wrong: wrong.size,
             hist: hist.length, jobs: jobs.length, fsrs: Object.keys(fsrsCards).length,
             dismiss: [...loadDismiss()].length},
    data: {wrong: [...wrong], review, hist, jobs, fsrs: fsrsSave(), dismiss: [...loadDismiss()], pipe: loadPipe()}
  };
}
$('exp').addEventListener('click', () => {
  const blob = new Blob([JSON.stringify(backupPayload(), null, 1)], {type: 'application/json'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `careeros-backup-v${SCHEMA_VERSION}-${new Date().toISOString().slice(0, 10)}.json`;
  a.click();
});

// 校验 + 归一化：返回 {errs, warns, review, wrong, hist, jobs, dismiss, ver}
function parseBackup(text){
  const out = {errs: [], warns: [], review: {}, wrong: [], hist: [], jobs: [], fsrs: {}, dismiss: [], pipe: {}, ver: 0};
  let d;
  try { d = JSON.parse(text); } catch { out.errs.push('不是合法 JSON'); return out; }
  if (!d || typeof d !== 'object' || Array.isArray(d)) { out.errs.push('顶层不是对象'); return out; }
  out.ver = Number(d.schema_version || ((d.wrong || d.review) ? 1 : 0));
  if (!out.ver) { out.errs.push('缺少 schema_version，也不是 v1 备份（无 wrong/review）'); return out; }
  if (out.ver > SCHEMA_VERSION) {
    out.errs.push(`备份版本 v${out.ver} 高于当前页面 v${SCHEMA_VERSION}，请先更新页面再导入`);
    return out;
  }
  const data = (d.data && typeof d.data === 'object') ? d.data : d;   // v1 兼容
  const valid = new Set(DATA.map(q => q.id));
  if (data.review != null) {
    if (typeof data.review !== 'object' || Array.isArray(data.review)) out.errs.push('review 应为对象');
    else Object.entries(data.review).forEach(([id, v]) => {
      if (!v || typeof v !== 'object' || [1, 2, 3, 4].indexOf(v.g) < 0 || typeof v.ts !== 'number') {
        out.warns.push('跳过格式异常的自测记录'); return;
      }
      if (!valid.has(id)) { out.warns.push('跳过题库里不存在的题号'); return; }
      out.review[id] = {g: v.g, ts: v.ts};
    });
  }
  if (data.wrong != null) {
    if (!Array.isArray(data.wrong)) out.errs.push('wrong 应为数组');
    else out.wrong = data.wrong.filter(id => typeof id === 'string' && valid.has(id));
  }
  if (data.hist != null && Array.isArray(data.hist)) out.hist = data.hist.filter(x => x && typeof x === 'object');
  if (data.jobs != null) {
    if (!Array.isArray(data.jobs)) out.errs.push('jobs 应为数组');
    else out.jobs = data.jobs.filter(j => j && typeof j === 'object' && (j.company || j.title));
  }
  if (data.pipe != null) {
    if (typeof data.pipe !== 'object' || Array.isArray(data.pipe)) out.errs.push('pipe 应为对象');
    else Object.entries(data.pipe).forEach(([k, v]) => {
      if (v && typeof v === 'object' && typeof v.stage === 'string') out.pipe[k] = v;
    });
  }
  if (data.dismiss != null && Array.isArray(data.dismiss)) {
    out.dismiss = data.dismiss.filter(k => typeof k === 'string');
  }
  if (data.fsrs != null) {
    if (typeof data.fsrs !== 'object' || Array.isArray(data.fsrs)) out.errs.push('fsrs 应为对象');
    else Object.entries(data.fsrs).forEach(([id, v]) => {
      if (!v || typeof v !== 'object' || !v.due || [0, 1, 2, 3].indexOf(Number(v.state)) < 0) {
        out.warns.push('跳过格式异常的 FSRS 记录'); return;
      }
      if (!valid.has(id)) { out.warns.push('跳过题库里不存在的题号'); return; }
      out.fsrs[id] = v;
    });
  }
  return out;
}

const jobKeyOf = j => j.id || j.key || ((j.company || '') + '|' + (j.title || ''));

// ---- 投递漏斗（人工维护，只存本机；键 = jobKeyOf(job)，与收藏列表解耦） ----
const PIPE_KEY = 'ib_pipe_v1';
const PIPE_STAGES = [
  {k: 'applied', label: '已投'},
  {k: 'written', label: '笔试'},
  {k: 'i1', label: '一面'},
  {k: 'i2', label: '二面'},
  {k: 'offer', label: 'Offer'},
  {k: 'rej', label: '挂了'},
];
const PIPE_LABEL = Object.fromEntries(PIPE_STAGES.map(s => [s.k, s.label]));
function loadPipe(){ try { return JSON.parse(localStorage.getItem(PIPE_KEY) || '{}'); } catch { return {}; } }
function pipeOf(job){ const p = loadPipe()[jobKeyOf(job)]; return p ? p.stage : ''; }
function pipeEvents(job){ const p = loadPipe()[jobKeyOf(job)]; return (p && p.events) || []; }
function setPipe(job, stage){
  const all = loadPipe(), key = jobKeyOf(job);
  const cur = all[key] || {stage: '', events: []};
  if (!stage) delete all[key];
  else {
    if (cur.stage !== stage) cur.events = (cur.events || []).concat([{s: stage, d: new Date().toISOString().slice(0, 10)}]);
    cur.stage = stage;
    all[key] = cur;
  }
  lsSet(PIPE_KEY, all);
  if (typeof scheduleAutoWrite === "function") scheduleAutoWrite();
  renderJobs();
}
function pipeCounts(jobs){
  const cnt = Object.fromEntries(PIPE_STAGES.map(s => [s.k, 0]));
  jobs.forEach(j => { const st = pipeOf(j); if (st && cnt[st] !== undefined) cnt[st] += 1; });
  return cnt;
}

function planImport(p){
  const revAdd = [], revUpd = [];
  Object.entries(p.review).forEach(([id, v]) => {
    if (!review[id]) revAdd.push(id);
    else if (v.ts > (review[id].ts || 0)) revUpd.push(id);
  });
  const wrongAdd = p.wrong.filter(id => !wrong.has(id));
  const curJobs = lsGet(LOCAL_JOBS_KEY, []);
  const curKeys = new Set(curJobs.map(jobKeyOf));
  const jobsAdd = p.jobs.filter(j => !curKeys.has(jobKeyOf(j)));
  const histKeys = new Set(hist.map(x => JSON.stringify(x)));
  const histAdd = p.hist.filter(x => !histKeys.has(JSON.stringify(x)));
  const dis = loadDismiss();
  const disAdd = p.dismiss.filter(k => !dis.has(k));
  const fsrsAdd = Object.keys(p.fsrs).filter(id => !fsrsCards[id]);
  const curPipe = loadPipe();
  const pipeAdd = Object.keys(p.pipe).filter(k => {
    const a = curPipe[k], b = p.pipe[k];
    if (!a || !b) return true;
    return (b.events || []).length > (a.events || []).length;
  });
  return {revAdd, revUpd, wrongAdd, jobsAdd, histAdd, fsrsAdd, disAdd, pipeAdd};
}

$('impb').addEventListener('click', () => $('imp').click());
$('imp').addEventListener('change', e => {
  const f = e.target.files[0];
  e.target.value = '';                       // 允许重复选同一个文件
  if (!f) return;
  const rd = new FileReader();
  rd.onload = () => {
    const p = parseBackup(rd.result);
    if (p.errs.length) { alert('导入失败：\n· ' + p.errs.join('\n· ')); return; }
    const plan = planImport(p);
    const warn = p.warns.length ? `\n\n已忽略 ${p.warns.length} 条（${[...new Set(p.warns)].join('、')}）` : '';
    const msg = `备份版本 v${p.ver}，共 ${Object.keys(p.review).length} 条自测、${p.wrong.length} 条错题、${p.jobs.length} 个岗位、${p.hist.length} 条训练记录。\n\n`
      + `将合并到本机（不覆盖较新的记录）：\n`
      + `· 自测：新增 ${plan.revAdd.length} 条，更新 ${plan.revUpd.length} 条\n`
      + `· 错题：新增 ${plan.wrongAdd.length} 条\n`
      + `· FSRS 排程：新增 ${plan.fsrsAdd.length} 条\n`
      + `· 岗位：新增 ${plan.jobsAdd.length} 个\n`
      + `· 训练记录：新增 ${plan.histAdd.length} 条\n`
      + `· 忽略清单：新增 ${plan.disAdd.length} 条\n`
      + `· 投递进度：新增/更新 ${plan.pipeAdd.length} 条`
      + warn + `\n\n确定导入？`;
    if (!confirm(msg)) return;
    // 合并：自测按 ts 取新，其余取并集
    const merged = Object.assign({}, review);
    Object.entries(p.review).forEach(([id, v]) => {
      if (!merged[id] || v.ts > (merged[id].ts || 0)) merged[id] = v;
    });
    review = merged;
    p.wrong.forEach(id => wrong.add(id));
    const histSeen = new Set(hist.map(x => JSON.stringify(x)));
    p.hist.forEach(x => { const k = JSON.stringify(x); if (!histSeen.has(k)) { histSeen.add(k); hist.push(x); } });
    const curJobs = lsGet(LOCAL_JOBS_KEY, []);
    const curKeys = new Set(curJobs.map(jobKeyOf));
    p.jobs.forEach(j => { if (!curKeys.has(jobKeyOf(j))) { curJobs.push(j); curKeys.add(jobKeyOf(j)); } });
    const curPipe = loadPipe();
    Object.entries(p.pipe).forEach(([k, v]) => {
      const a = curPipe[k];
      if (!a || (v.events || []).length >= (a.events || []).length) curPipe[k] = v;
    });
    lsSet(PIPE_KEY, curPipe);
    const dis = loadDismiss();
    p.dismiss.forEach(k => dis.add(k));
    if (fsrs) {
      Object.entries(p.fsrs).forEach(([id, v]) => {
        if (!fsrsCards[id]) fsrsCards[id] = Object.assign({}, v, {
          due: new Date(v.due), last_review: v.last_review ? new Date(v.last_review) : null });
      });
      fsrsSave();
    }

    const okAll = lsSet(REV_KEY, review) & lsSet(WRONG_KEY, [...wrong]) &
      lsSet(HIST_KEY, hist) & lsSet(LOCAL_JOBS_KEY, curJobs) & lsSet(DISMISS_KEY, [...dis]);
    render();
    alert(okAll ? `已导入：自测 ${Object.keys(review).length} 条（新增 ${plan.revAdd.length}）｜错题 ${wrong.size}｜岗位 ${curJobs.length}｜训练记录 ${hist.length}`
                : '部分数据写入失败，见上方提示；建议先导出备份再换浏览器');
  };
  rd.readAsText(f);
});

// 支持 ?co=Momenta&rl=C&q=关键字，链接可直接分享
const _p = new URLSearchParams(location.search);
[['co','co'],['rl','rl'],['mod','mod'],['q','q']].forEach(([k, id]) => {
  const v = _p.get(k);
  if (v) $(id).value = v;
});

let shown = 100;
function moreBar(total){
  if (shown >= total) return '';
  return `<div id="morewrap" style="text-align:center;padding:14px 0 4px">
    <button class="mini" id="loadmore">加载更多（还有 ${total - shown} 题）</button></div>`;
}
function renderMore(){
  const hit = LASTHIT || [];
  const step = 100, from = shown, to = Math.min(shown + step, hit.length);
  if (from >= hit.length) return;
  const wrap = $('morewrap');
  const holder = document.createElement('div');
  holder.innerHTML = hit.slice(from, to).map(card).join('');
  while (holder.firstChild) list.insertBefore(holder.firstChild, wrap || null);
  shown = to;
  if (wrap) wrap.outerHTML = moreBar(hit.length);
  ensureChunksFor(hit.slice(from, to).map(q => q.id));
  syncBatch();
}
document.addEventListener('click', e => {
  if (e.target.closest('#loadmore')) { e.preventDefault(); renderMore(); }
});
let renderT = 0;
['jd_q'].forEach(id => { const el = $(id); if (el) el.addEventListener('input', () => { clearTimeout(renderT); renderT = setTimeout(renderJD, 180); }); });
const _jdList = $('jd_list');
if (_jdList) _jdList.addEventListener('click', function(e) {
  var b = e.target.closest('[data-jdsave]'); if (!b) return;
  var job = (JDFEED.jobs || []).find(function(j) { return (j.c + '|' + j.t) === b.dataset.jdsave; });
  if (job) saveJD(job);
});
const _jdSrc = $('jd_src'); if (_jdSrc) _jdSrc.addEventListener('change', renderJD);
const _jdTier = $('jd_tier'); if (_jdTier) _jdTier.addEventListener('change', renderJD);
const _jdFam = $('jd_fam'); if (_jdFam) _jdFam.addEventListener('change', renderJD);
['q','mod','pri','st','sub','co','rl','wrong','hidepred','selftest','rev','prof','dif','qsort'].forEach(id =>
  $(id).addEventListener('input', () => {
    if (id === 'co') corpFilter = '';
    if (id === 'q') { clearTimeout(renderT); renderT = setTimeout(render, 180); return; }
    render();
  }));
$('mod').addEventListener('input', () => { refreshSubs(); render(); });

// ---- 模拟面试：抽题 → 逐题计时 → 揭示追问 → 自评 → 总结 ----
const MODNAME = {};
function syncModNames(){ // 懒加载：meta 分批 push 完成后再构建，否则首屏时 DATA 还是空的
  if (MODNAME.__done || !DATA.length) return;
  DATA.forEach(q => { if (!(q.module in MODNAME)) MODNAME[q.module] = q.moduleName; });
  MODNAME.__done = true;
}
const MOCK = { list: [], i: 0, left: 0, timer: null, secs: 300, live: false, notes: {} };

$('prof').addEventListener('input', () => {
  // 岗位模板选中时，把权重写进提示行
  const p = PROF_BY_ID[$('prof').value];
  if (!p) return;
  const bars = Object.entries(p.weights).sort((a, b) => b[1] - a[1])
    .map(([m, w]) => `${MODNAME[m] || m} ${w}%`).join(' ｜ ');
  $('hint').innerHTML = `岗位模板 <b>${esc(p.name)}</b>（按真实校招 JD 归纳的配比）：${bars}`
    + `　·　<button class="mini" id="m_quick">🎤 直接开一场</button>`;
  $('m_quick').addEventListener('click', openMock);
});

function mockPool(){
  const mode = ($('m_pool') || {value: 'cur'}).value || 'cur';
  if (mode === 'wrong') return DATA.filter(q => wrong.has(q.id));
  if (mode === 'weak') return DATA.filter(q => { const r = review[q.id]; return r && r.g <= 2; });
  if (mode === 'all') return DATA.filter(q => q.status !== 'indexed');
  return LASTHIT;
}
const MOCK_POOL_NAME = {cur: '当前筛选结果', wrong: '错题本', weak: '薄弱题', all: '全部题库'};
function openMock(){
  const prof = PROF_BY_ID[$('prof').value];
  const src = mockPool();
  // 面试官不会问"这段代码输出什么"——读程序自测题默认排除，仅当池为空才兜底
  const real = src.filter(q => q.qtype !== 'coding');
  const pool = real.length ? real
    : (src.length ? src : DATA.filter(q => q.status !== 'indexed'));
  const mode = ($('m_pool') || {value: 'cur'}).value || 'cur';
  $('m_src').textContent = (prof ? `岗位模板「${prof.name}」 · ` : '')
    + `${MOCK_POOL_NAME[mode] || ''}，池 ${pool.length} 题`;
  $('m_conf').textContent = '';
  $('m_setup').style.display = 'block';
  $('m_run').style.display = 'none';
  $('m_end').style.display = 'none';
  $('mockov').style.display = 'block';
  MOCK.pool = pool;
  MOCK.mode = null;
  MOCK.branchPool = null;
}
$('mock').addEventListener('click', openMock);
$('m_pool').addEventListener('change', () => openMock());
$('m_close').addEventListener('click', () => {
  clearInterval(MOCK.timer); MOCK.live = false; $('mockov').style.display = 'none';
  MOCK.mode = null; MOCK.branchPool = null;
});

// ---- 项目连环问：按项目顺序过全部题，不限时（面试官就是这么连环问的） ----
const PROJ = {};
DATA.forEach(q => {
  if (q.module === 'project' && q.sub) (PROJ[q.sub] = PROJ[q.sub] || []).push(q);
  // 车载中控是独立模块（sub 细分到「UDS 诊断」等），连环问按整个项目串成 25 题
  else if (q.module === 'stm32h747') (PROJ['车载中控'] = PROJ['车载中控'] || []).push(q);
});

function openDrill(sub){
  // 主线优先：带「主线叙事」标签的卡排第一（先讲整体，再钻细节），其余按 ID
  const isMain = q => Array.isArray(q.tags) && q.tags.indexOf('主线叙事') >= 0;
  const qs = (PROJ[sub] || []).slice().sort((a, b) =>
    (isMain(b) ? 1 : 0) - (isMain(a) ? 1 : 0) || (a.id < b.id ? -1 : 1));
  if (!qs.length) return;
  MOCK.branchPool = qs.slice();
  MOCK.list = qs; MOCK.i = 0; MOCK.graded = []; MOCK.notes = {};
  MOCK.secs = 0; MOCK.live = true; MOCK.drill = sub; MOCK.mode = null;
  $('m_src').textContent = `项目连环问 · ${sub} · 顺序 ${qs.length} 题 · 不限时`;
  $('m_conf').textContent = '';
  $('m_setup').style.display = 'none';
  $('m_run').style.display = 'block';
  $('m_end').style.display = 'none';
  $('mockov').style.display = 'block';
  showQ();
}


// ---- 主线导航：主卡挂支线（branches: ["UDS 诊断:9609-9616", ...]） ----
function parseBranchSpec(spec){
  const i = spec.lastIndexOf(':');
  const name = spec.slice(0, i), rng = spec.slice(i + 1);
  const segs = rng.split('+').map(x => {
    const [a, b] = x.split('-');
    return [parseInt(a, 10), parseInt(b || a, 10)];
  });
  return { name, segs };
}

function openBranch(name, spec){
  const { segs } = parseBranchSpec(spec);
  const num = q => parseInt(String(q.id).replace(/^Q-/, '').replace(/\D/g, ''), 10);
  const qs = MOCK.branchPool.filter(q => segs.some(([a, b]) => num(q) >= a && num(q) <= b));
  if (!qs.length) { alert('这条支线没有匹配到题目（检查卡片编号区间）'); return; }
  MOCK.list = qs.sort((a, b) => a.id < b.id ? -1 : 1);
  MOCK.i = 0; MOCK.graded = []; MOCK.notes = {};
  MOCK.secs = 0; MOCK.live = true;
  MOCK.drill = name;
  $('m_src').textContent = `支线 · ${name} · ${qs.length} 题 · 不限时`;
  $('m_conf').textContent = '';
  $('m_setup').style.display = 'none';
  $('m_run').style.display = 'block';
  $('m_end').style.display = 'none';
  showQ();
}

function shuffle(a){ for (let i = a.length - 1; i > 0; --i) {
  const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }

function weightedPick(pool, prof, n){
  // 按模块权重加权抽题：P0 优先入池，权重大的模块概率高
  let bag = [];
  pool.forEach(q => {
    const w = prof ? (prof.weights[q.module] || 0) : (q.priority === 'P0' ? 3 : 1);
    let bonus = q.priority === 'P0' ? 2 : 1;
    // C2：近 30 天真实出现过的题 ×1.5（公司近期在面 = 优先练）
    if ((q.dates || []).some(d => Date.now() - Date.parse(d) < 30 * 864e5)) bonus *= 1.5;
    for (let k = 0; k < Math.max(1, Math.round(w * bonus / 10)); ++k) bag.push(q);
  });
  if (!bag.length) bag = pool.slice();
  const seen = new Set(), out = [];
  for (const q of shuffle(bag)) {
    if (seen.has(q.id)) continue;
    seen.add(q.id); out.push(q);
    if (out.length >= n) break;
  }
  return out;
}

function followOf(q){
  // 从卡面 html 里抽「高频追问」节的列表项
  const _h = qHtml(q); const i = _h.indexOf('高频追问');
  if (i < 0) return [];
  const seg = _h.slice(i, _h.indexOf('<h2', i) > 0 ? _h.indexOf('<h2', i) : undefined);
  return [...seg.matchAll(/<li>([\s\S]*?)<\/li>/g)].map(m =>
    m[1].replace(/<[^>]+>/g, '').trim()).filter(x => x && x !== '待补充').slice(0, 6);
}

$('m_start').addEventListener('click', () => {
  const prof = PROF_BY_ID[$('prof').value];
  const n = +$('m_n').value;
  MOCK.secs = +$('m_sec').value;
  MOCK.list = weightedPick(MOCK.pool, prof, n);
  if (!MOCK.list.length) { alert('题池为空：先调整筛选或选择岗位模板'); return; }
  MOCK.i = 0; MOCK.graded = []; MOCK.notes = {}; MOCK.live = true; MOCK.drill = null; MOCK.mode = null;
  MOCK.branchPool = MOCK.list.slice();
  $('m_setup').style.display = 'none';
  $('m_run').style.display = 'block';
  showQ();
});

// ---- 支线解锁：主线卡「背完 + 揭示追问」之后才亮支线 ----
const MAIN_KEY = 'ib_main_v1';
function mainDone(id){ try { return !!lsGet(MAIN_KEY, {})[id]; } catch { return false; } }
function markMain(id){
  try { const m = lsGet(MAIN_KEY, {}); if (!m[id]) { m[id] = Date.now(); lsSet(MAIN_KEY, m); } } catch {}
}
function isMainCard(q){ return Array.isArray(q.tags) && q.tags.indexOf('主线叙事') >= 0; }

function renderBranches(q){
  const br = $('m_branches');
  if (!br) return;
  if (MOCK.mode === 'deep') { br.innerHTML = ''; br.style.display = 'none'; return; }
  const specs = Array.isArray(q.branches) ? q.branches : [];
  if (!specs.length) { br.innerHTML = ''; br.style.display = 'none'; return; }
  if (isMainCard(q) && !mainDone(q.id)){
    br.innerHTML = '<b>支线深入：</b><span class="blocked">背完主线、点「揭示追问」后解锁支线</span>';
    br.style.display = 'flex';
    return;
  }
  br.innerHTML = '<b>支线深入：</b>' + specs.map(x => {
    const nm = x.slice(0, x.lastIndexOf(':'));
    return `<button data-br="${esc(x)}">${esc(nm)}</button>`;
  }).join('');
  br.style.display = 'flex';
  br.querySelectorAll('button').forEach(b =>
    b.addEventListener('click', () => openBranch(b.textContent, b.dataset.br)));
}

function showQ(){
  const q = MOCK.list[MOCK.i];
  $('m_pos').textContent = `第 ${MOCK.i + 1} / ${MOCK.list.length} 题 ｜ ${q.id} ｜ ${MODNAME[q.module] || q.module}`;
  $('m_title').textContent = q.title;
  renderBranches(q);
  $('m_note').value = MOCK.notes[q.id] || '';
  $('m_follows').style.display = 'none';
  MOCK.left = MOCK.secs;
  clearInterval(MOCK.timer);
  if (MOCK.secs > 0) {
    $('m_clock').textContent = `${MOCK.secs / 60}:00`;
    MOCK.timer = setInterval(() => {
      MOCK.left--;
      const m = Math.floor(MOCK.left / 60), s = MOCK.left % 60;
      $('m_clock').textContent = `${m}:${String(s).padStart(2, '0')}`;
      if (MOCK.left <= 0) { clearInterval(MOCK.timer); $('m_clock').textContent = '时间到'; }
    }, 1000);
  } else {
    $('m_clock').textContent = '不限时';
  }
}
$('m_note').addEventListener('input', () => {
  const q = MOCK.list[MOCK.i];
  if (q) MOCK.notes[q.id] = $('m_note').value;
});

$('m_reveal').addEventListener('click', () => {
  const q = MOCK.list[MOCK.i];
  const fs = followOf(q);
  $('m_flist').innerHTML = fs.length
    ? fs.map(x => `<li>${esc(x)}</li>`).join('')
    : '<li>本题卡未配置高频追问，去题库页面看「讲深一层」自检</li>';
  $('m_follows').style.display = 'block';
  if (isMainCard(q)) { markMain(q.id); renderBranches(q); }
});

function gradeMock(v){
  const q0 = MOCK.list[MOCK.i];
  if (isMainCard(q0)) markMain(q0.id);
  setGrade(q0.id, v);
  // 错题联动：自评「待熟悉/完全不会」→ 自动进错题本；「已掌握」→ 移出错题本
  if (v <= 2) wrong.add(q0.id); else wrong.delete(q0.id);
  saveWrong();
  MOCK.graded.push(v);
  nextQ();
}
document.querySelectorAll('#m_run .gbtn').forEach(b =>
  b.addEventListener('click', () => gradeMock(+b.dataset.v)));
$('m_skip').addEventListener('click', () => { wrong.add(MOCK.list[MOCK.i].id); saveWrong(); MOCK.graded.push(1); nextQ(); });
$('m_prev').addEventListener('click', () => prevQ());
function prevQ(){
  if (MOCK.i <= 0) return;
  MOCK.i--;
  $('m_end').style.display = 'none';
  $('m_run').style.display = 'block';
  showQ();
}
$('m_next').addEventListener('click', () => nextQ());

function nextQ(){
  clearInterval(MOCK.timer);
  MOCK.i++;
  if (MOCK.i < MOCK.list.length) { showQ(); return; }
  MOCK.live = false;
  // 总结
  $('m_run').style.display = 'none';
  $('m_end').style.display = 'block';
  const c = [1, 2, 3, 4].map(v => MOCK.graded.filter(x => x === v).length);
  const weak = MOCK.graded.map((g, i) => g <= 2 ? MOCK.list[i] : null).filter(Boolean);
  $('m_end').innerHTML = `<b>本场结束</b>：${MOCK.list.length} 题 ｜ 不会 ${c[0]} · 想不起 ${c[1]} · 掌握 ${c[2]} · 牢固 ${c[3]}
    ${weak.length ? `<div class="mrow">薄弱题（已计入复习与错题本）：${weak.map(q => esc(q.id)).join('、')}</div>` : ''}
    <div class="mrow"><button class="mini" id="m_again">再来一场</button>
    <button class="mini" id="m_done">关闭</button></div>`;
  $('m_again').addEventListener('click', () =>
    MOCK.mode === 'deep' ? openDeepDrill(MOCK.deepSub)
      : MOCK.drill ? openDrill(MOCK.drill) : openMock());
  $('m_done').addEventListener('click', () => { $('mockov').style.display = 'none'; MOCK.mode = null; MOCK.branchPool = null; render(); });
}
// ---- 学习报告：自测覆盖 / 节奏 / 模块掌握度 / 错题本健康度 ----
function weekStart(ts){
  const d = new Date(ts); d.setHours(0, 0, 0, 0);
  d.setDate(d.getDate() - (d.getDay() + 6) % 7);   // 回到本周一 0 点
  return d.getTime();
}
var MODQ = {};
var QBY = {};
function rebuildIndex(){
  QBY = {}; MODQ = {};
  DATA.forEach(q => { QBY[q.id] = q; (MODQ[q.module] = MODQ[q.module] || []).push(q); });
}

// 题卡正文分块：首屏只带 metadata + plain，html 在渲染到该批题时才注入
var CARDS = window.__CARDS__ || {};
var _chunkState = {};
function qHtml(q){
  if (q.html) return q.html;
  var h = CARDS[q.id];
  return h != null ? h : '<div class="cload">正文载入中…</div>';
}
function repaintCards(ids){
  var list = $("list");
  if (!list) return;
  ids.forEach(function(id){
    var q = QBY[id];
    if (!q) return;
    var el = list.querySelector('article[data-id="' + id + '"]');
    if (!el) return;
    var det = el.querySelector("details");
    var wasOpen = el.classList.contains("open") || !!(det && det.open);
    var tmp = document.createElement("div");
    tmp.innerHTML = card(q);
    var neu = tmp.firstElementChild;
    if (!neu) return;
    if (wasOpen) {
      neu.classList.add("open");
      var d2 = neu.querySelector("details"); if (d2) d2.open = true;
    }
    el.replaceWith(neu);
  });
}
function ensureChunksFor(ids){
  var need = {};
  ids.forEach(function(id){
    var q = QBY[id];
    if (q && CARDS[id] == null && !_chunkState[q._c]) need[q._c] = 1;
  });
  Object.keys(need).forEach(function(ci){
    ci = Number(ci);            // 关键：Object.keys 给的是字符串，_c 是数字，别拿 === 比
    _chunkState[ci] = "loading";
    loadChunk(ci, 0);
  });
}
function loadChunk(ci, attempt){
  ci = Number(ci);
  var s = document.createElement("script");
  s.src = "bank-cards-" + ci + ".js" + (location.protocol === "file:" ? "" : "?v=" + (window.__DATAV__ || "0"));
  s.onload = function(){
    var batch = Object.keys(window.__CARDS__ || {});
    Object.assign(CARDS, window.__CARDS__ || {});
    _chunkState[ci] = "ready";
    // 只重绘这一块里的卡，不整页重建（保留其它卡的展开状态与滚动位置）
    repaintCards(batch.filter(function(id){ return QBY[id] && QBY[id]._c === ci; }).concat(
      Object.keys(QBY).filter(function(id){ return QBY[id]._c === ci && CARDS[id] != null && batch.indexOf(id) < 0; })));
  };
  s.onerror = function(){
    if (attempt < 2) { setTimeout(function(){ loadChunk(ci, attempt + 1); }, 800 * (attempt + 1)); return; }
    delete _chunkState[ci];
    var ids = Object.keys(QBY).filter(function(id){ return QBY[id]._c === ci; });
    var list = $("list");
    if (list) ids.forEach(function(id){
      var el = list.querySelector('article[data-id="' + id + '"] .cload');
      if (el) el.textContent = "正文加载失败，刷新页面重试";
    });
  };
  document.head.appendChild(s);
}

// 岗位雷达（RADAR）体积最大且只有首页/岗位页用，延迟到需要时再注入 radar-data.js
var RADAR = {updated: null, sources: [], pool_stats: {}, family_stats: {}, class_stats: {}, class_basis_stats: {}, jobs: []};
var JDFEED = {updated: null, jobs: []};
var _radarState = 'idle';
function ensureRadar(){
  if (_radarState !== 'idle') return;
  _radarState = 'loading';
  var s = document.createElement('script');
  s.src = 'radar-data.js';
  s.onload = function(){
    Object.assign(RADAR, window.__RADAR__ || {});
    Object.assign(JDFEED, window.__JDFEED__ || {});
    _radarState = 'ready'; _arjCache = null;
    repaintForRadar();
  };
  s.onerror = function(){ _radarState = 'idle'; };
  document.head.appendChild(s);
}
var _jobsSig = null, _jobsTimer = 0, _jobsGen = 0;
function jobsSignature(){
  try {
    return JSON.stringify({f: jobFilter, u: RADAR.updated || '', j: (JDFEED && JDFEED.updated) || '',
      d: loadDismiss().size, s: loadJobs().length, r: review && Object.keys(review).length});
  } catch (e) { return String(Math.random()); }
}
// 岗位页数据量大（2900+ 岗 / 225 公司 / JD 全量），首屏只画雷达与状态条，公司/岗位/JD 列表延后一帧
function lazyJobs(force){
  var sig = jobsSignature();
  if (!force && sig === _jobsSig) { paintOvBar(); return; }
  _jobsSig = sig;
  clearTimeout(_jobsTimer);
  var meta = $('radar_meta'); if (meta && (!RADAR.updated)) meta.textContent = '雷达载入中…';
  var gen = ++_jobsGen;
  function stage(fns, delay){
    setTimeout(function(){ if (gen !== _jobsGen) return; fns.forEach(function(f){ try{ f(); }catch(e){} }); }, delay);
  }
  stage([renderRadar], 30);
  stage([renderCompanies], 140);
  stage([renderJobs, renderJD, function(){ if (typeof renderCo === 'function') renderCo(); }], 280);
}
function repaintForRadar(){
  if (curView === 'jobs') { lazyJobs(false); }
  if (curView === 'home') { renderHome(); renderAnalysisSum(); }
}
const isDue = id => {
  const r = review[id];
  if (!r || r.g <= 2) return false;
  if (fsrs && fsrsCards[id]) return fsrsCards[id].due.getTime() <= Date.now();
  return (Date.now() - r.ts) >= REV_DAYS[r.g] * 864e5;
};

function renderRep(){
  const now = Date.now();
  const valid = new Set(DATA.map(q => q.id));
  const tested = Object.keys(review).filter(id => valid.has(id));
  const weakIds = tested.filter(id => review[id].g <= 2);
  const dueIds  = tested.filter(id => isDue(id));
  const strongIds = tested.filter(id => review[id].g === 4);
  const cov = Math.round(tested.length / DATA.length * 100);
  $('r_gen').textContent = '生成于 ' + new Date(now).toLocaleString();

  // 总览卡：点卡跳对应筛选
  $('r_cards').innerHTML = `
    <div class="rcard ${cov >= 80 ? 'good' : ''}" data-act="none">
      <b>${tested.length}<small> / ${DATA.length}</small></b><small>已自测 · 覆盖 ${cov}%</small></div>
    <div class="rcard ${wrong.size ? 'warn' : ''}" data-act="wrong">
      <b>${wrong.size}</b><small>错题本</small></div>
    <div class="rcard ${dueIds.length ? 'warn' : ''}" data-act="due">
      <b>${dueIds.length}</b><small>今日该复习</small></div>
    <div class="rcard ${weakIds.length ? 'warn' : ''}" data-act="weak">
      <b>${weakIds.length}</b><small>薄弱（自评≤2）</small></div>
    <div class="rcard ${strongIds.length ? 'good' : ''}" data-act="none">
      <b>${strongIds.length}</b><small>牢固掌握（自评4）</small></div>`;

  // 近 8 周节奏：review 每题只存最新一次自评，按 ts 归周
  const ws0 = weekStart(now);
  const wk = [];
  for (let i = 7; i >= 0; --i) {
    const s = ws0 - i * 7 * 864e5;
    const c = tested.filter(id => { const t = review[id].ts; return t >= s && t < s + 7 * 864e5; }).length;
    wk.push([`${new Date(s).getMonth() + 1}/${new Date(s).getDate()}`, c]);
  }
  const mx = Math.max(1, ...wk.map(x => x[1]));
  $('r_weeks').innerHTML = wk.map(([l, c]) =>
    `<div class="rbar ${c ? '' : 'zero'}"><u>${c || ''}</u>` +
    `<i style="height:${Math.round(c / mx * 56)}px"></i><em>${l}</em></div>`).join('');

  // 模块掌握度：平均分升序，最弱排最前；从未自测的模块垫底
  const rows = Object.keys(MODQ).map(m => {
    const qs = MODQ[m];
    const done = qs.filter(q => review[q.id]);
    const avg = done.length ? done.reduce((a, q) => a + review[q.id].g, 0) / done.length : null;
    return { m, name: MODNAME[m] || m, total: qs.length, tested: done.length, avg,
      weak: done.filter(q => review[q.id].g <= 2).length,
      due: done.filter(q => isDue(q.id)).length };
  }).sort((a, b) => (a.avg == null ? 9 : a.avg) - (b.avg == null ? 9 : b.avg));
  $('r_mods').innerHTML = rows.map(r => {
    const pct = Math.round(r.tested / r.total * 100);
    const cls = r.avg == null ? '' : (r.avg >= 3.3 ? 'hi' : r.avg >= 2.5 ? 'mid' : 'lo');
    return `<tr data-mod="${esc(r.m)}">
      <td>${esc(r.name)}</td>
      <td class="rnum">${r.tested} / ${r.total}</td>
      <td><span class="rbar2"><i style="width:${pct}%"></i></span> <span class="rnum">${pct}%</span></td>
      <td><span class="rscore ${cls}">${r.avg == null ? '未测' : r.avg.toFixed(1)}</span></td>
      <td>${r.weak || '—'}</td><td>${r.due || '—'}</td></tr>`;
  }).join('');

  // 行动建议
  const adv = [];
  const pri0 = ids => ids.filter(id => QBY[id] && QBY[id].priority === 'P0').length;
  if (dueIds.length)
    adv.push(`今天有 <b>${dueIds.length}</b> 题到期复习（P0 ${pri0(dueIds)} 道），点下方「今日该复习」开始，约 ${Math.max(5, dueIds.length * 2)} 分钟`);
  if (weakIds.length)
    adv.push(`薄弱题 <b>${weakIds.length}</b> 道（P0 ${pri0(weakIds)}）：重口述一遍再自评 3 分以上，才能移出薄弱区`);
  const worst = rows.find(r => r.avg != null);
  if (worst && worst.avg < 3)
    adv.push(`最弱模块是 <b>${esc(worst.name)}</b>（平均 ${worst.avg.toFixed(1)}、薄弱 ${worst.weak} 道），面试前优先补它的 P0/P1`);
  if (cov < 60)
    adv.push(`还有 <b>${DATA.length - tested.length}</b> 道从未自测（覆盖 ${cov}%）：每天开一场 10 题模拟面试，一周可新增约 70 题覆盖`);
  const healed = [...wrong].filter(id => review[id] && review[id].g >= 3).length;
  if (healed >= 3)
    adv.push(`错题本里有 <b>${healed}</b> 道已自评 ≥3，点「清理错题本」移出，让它只装真不会的`);
  if (!adv.length)
    adv.push('状态良好：无到期、无薄弱。保持每天一场模拟面试的节奏即可。');
  $('r_adv').innerHTML = adv.map(x => `<li>${x}</li>`).join('');

  // E3 高频标签云：全库 tag 计数 top 40，点击进题库搜索该 tag
  const tagCnt = {};
  DATA.forEach(q => (q.tags || []).forEach(t => { tagCnt[t] = (tagCnt[t] || 0) + 1; }));
  const topTags = Object.entries(tagCnt).filter(([, n]) => n >= 3)
    .sort((a, b) => b[1] - a[1]).slice(0, 40);
  const tmax = topTags.length ? topTags[0][1] : 1;
  $('r_tags').innerHTML = topTags.map(([t, n]) =>
    `<span class="tcloud" data-tag="${esc(t)}" style="font-size:${(12 + Math.round(n / tmax * 8))}px">${esc(t)} <small>${n}</small></span>`
  ).join('') || '<span class="muted">暂无出现 ≥3 次的标签</span>';

  // A3 复习负荷：未来 7 天到期分布 + 逾期堆积（g>2 才算正常复习流，g≤2 是薄弱区）
  const testedIds = tested.filter(q => review[q.id] && review[q.id].g > 2);
  const nowMs = Date.now();
  let overdue3 = 0; const dueNext7 = [0, 0, 0, 0, 0, 0, 0];
  testedIds.forEach(q => {
    const r = review[q.id];
    const due = (fsrs && fsrsCards[q.id]) ? fsrsCards[q.id].due.getTime() : r.ts + REV_DAYS[r.g] * 864e5;   // A1
    if (due <= nowMs) { if (nowMs - due >= 3 * 864e5) overdue3++; return; }
    const d = Math.floor((due - nowMs) / 864e5); if (d < 7) dueNext7[d]++;
  });
  const loadMax = Math.max(1, ...dueNext7);
  $('r_adv').insertAdjacentHTML('beforebegin',
    `<div class="rsec">复习负荷（未来 7 天到期分布）</div><div class="rchart">` +
    dueNext7.map((n, i) => `<div class="rbar" style="height:${Math.round(n / loadMax * 100)}%" title="第 ${i + 1} 天到期 ${n} 张"></div>`).join('') +
    `</div><div class="muted" style="margin:4px 0 12px">今日到期 ${dueIds.length} 张 · 逾期 ≥3 天未复习 ${overdue3} 张（逾期多＝复习积压，先清「今日该复习」）</div>`);
}

// ---------------- 牛客宝典考点地图（sources/tutorial_map.json） ----------------
const EV_LABEL = {code: '代码', metric: '指标', test: '测试', doc: '文档'};

// 训练闭环：只看变化与复测，不看刷题量
function histById(){
  const m = {};
  hist.forEach(h => { (m[h.i] = m[h.i] || []).push(h); });
  Object.keys(m).forEach(k => m[k].sort((a, b) => a.t - b.t));
  return m;
}
function loopStats(){
  const now = Date.now(), D7 = 7 * 864e5;
  const avg = a => a.length ? a.reduce((x, h) => x + h.g, 0) / a.length : null;
  const recent = hist.filter(h => h.t >= now - D7);
  const prev = hist.filter(h => h.t >= now - 2 * D7 && h.t < now - D7);
  const a1 = avg(recent), a0 = avg(prev);
  const by = histById();
  const p0 = DATA.filter(q => q.priority === 'P0');
  const p0ok = p0.filter(q => review[q.id] && review[q.id].g >= 3).length;
  const twice = DATA.filter(q => {
    const hs = by[q.id] || [];
    if (hs.length < 2) return false;
    const [x, y] = hs.slice(-2);
    return x.g < 3 && y.g < 3;
  });
  let tests = 0, pass = 0;
  DATA.forEach(q => {
    const hs = by[q.id] || [];
    for (let i = 1; i < hs.length; i++) {
      if (hs[i].t - hs[i - 1].t >= D7) { tests++; if (hs[i].g >= 3) pass++; }
    }
  });
  const lowByMod = {};
  hist.filter(h => h.g <= 2).forEach(h => {
    const q = QBY[h.i]; if (q) lowByMod[q.module] = (lowByMod[q.module] || 0) + 1;
  });
  const hotMods = Object.entries(lowByMod).sort((a, b) => b[1] - a[1]).slice(0, 3);
  return {a0, a1, delta: (a1 != null && a0 != null) ? a1 - a0 : null,
    nRecent: recent.length, p0, p0ok, twice, tests, pass, hotMods};
}
function renderLoop(){
  const st = loopStats();
  const deltaTxt = st.delta == null ? '样本不足（需要两周记录）'
    : (st.delta >= 0.2 ? '↑ +' + st.delta.toFixed(2) : st.delta <= -0.2 ? '↓ ' + st.delta.toFixed(2) : '→ 持平');
  const dCls = st.delta == null ? 'mid' : st.delta >= 0.2 ? 'hi' : st.delta <= -0.2 ? 'lo' : 'mid';
  const rate = st.tests ? Math.round(st.pass / st.tests * 100) : null;
  const rows = [
    ['近 7 天均值', st.a1 == null ? '无记录' : st.a1.toFixed(2) + ' / 4',
      `前 7 天 ${st.a0 == null ? '—' : st.a0.toFixed(2)} · ${deltaTxt}`, dCls],
    ['P0 掌握率', st.p0ok + ' / ' + st.p0.length,
      Math.round(st.p0ok / Math.max(1, st.p0.length) * 100) + '%（自评 ≥3 算掌握）',
      st.p0ok / Math.max(1, st.p0.length) >= 0.6 ? 'hi' : 'mid'],
    ['连续两次低分', st.twice.length + ' 题',
      st.twice.length ? '同一题最近两次都 <3，属于「讲了还是不会」' : '没有反复卡住的题', st.twice.length ? 'lo' : 'hi'],
    ['跨 7 天复测', rate == null ? '还没有复测' : rate + '%',
      st.tests ? `${st.pass} / ${st.tests} 次复测仍 ≥3 分` : '隔 7 天再自评一次，才能验证长期掌握', rate == null ? 'mid' : rate >= 70 ? 'hi' : 'lo'],
  ];
  $('loop_meta').textContent = `近 7 天 ${st.nRecent} 次自评 · 历史 ${hist.length} 条`;
  $('loop_body').innerHTML = `<table class="rtable"><thead><tr>
      <th>指标</th><th>当前</th><th>说明</th></tr></thead><tbody>` +
    rows.map(r => `<tr><td><b>${r[0]}</b></td>
      <td><span class="rscore ${r[3]}">${esc(r[1])}</span></td>
      <td>${esc(r[2])}</td></tr>`).join('') +
    (st.hotMods.length ? `<tr><td><b>卡点模块</b></td><td>${st.hotMods.length} 个</td>
      <td>${st.hotMods.map(([m, n]) => esc(MODNAME[m] || m) + ' ' + n + ' 次低分').join('；')}</td></tr>` : '') +
    `</tbody></table>`;
}
function todayPlan(n){
  n = n || 12;
  const by = histById(), picked = [], seen = new Set();
  const add = q => { if (q && !seen.has(q.id) && picked.length < n) { seen.add(q.id); picked.push(q); } };
  const p0 = DATA.filter(q => q.priority === 'P0');
  p0.filter(q => revState(q) === 'due').forEach(add);
  p0.filter(q => !review[q.id]).forEach(add);
  DATA.filter(q => {
    const hs = by[q.id] || [];
    return hs.length >= 2 && hs[hs.length - 1].g < 3 && hs[hs.length - 2].g < 3;
  }).forEach(add);
  p0.filter(q => review[q.id] && review[q.id].g <= 2).forEach(add);
  DATA.filter(q => revState(q) === 'due').forEach(add);
  return picked.slice(0, n);
}
function renderProj(){
  const ps = PROJD.projects || [];
  if (!ps.length) { $('proj_meta').textContent = '未配置 companies/projects.json'; return; }
  const cnt = st => ps.filter(p => ((p.evidence || {}).code || {}).status === st).length;
  $('proj_meta').textContent = `${ps.length} 个项目 · 代码证据 完整 ${cnt('present')} / 部分 ${cnt('partial')} / 缺 ${cnt('missing')}`
    + ` · 仓库已登记 ${ps.filter(p => p.repo).length} 个`;
  $('proj_body').innerHTML = `<div class="tlist">` + ps.map(p => {
    const ev = p.evidence || {};
    const chips = Object.keys(EV_LABEL).map(k => {
      const v = ev[k] || {};
      const cls = v.status === 'present' ? 'ok' : v.status === 'partial' ? 'warn' : 'unknown';
      const txt = v.status === 'present' ? '有' : v.status === 'partial' ? '部分' : '缺';
      return `<span class="elc ${cls}" title="${esc(v.note || '')}">${EV_LABEL[k]} ${txt}</span>`;
    }).join('');
    return `<div class="tch w1">
      <div class="tch-top">
        <span class="tch-name">${esc(p.name)}</span>
        <span class="tag">${esc(p.tier || '')}</span>
        <span class="tch-em">${esc((p.stack || []).join(' / '))}</span>
        <span class="tch-w">${esc(p.repo ? '仓库已登记' : '仓库未登记')}</span>
      </div>
      <div class="tch-mid">
        ${chips}
        <span>项目深挖 <b>${p.interview_count || 0}</b> 题</span>
        <span class="tch-act">
          ${p.repo ? `<a class="mini" href="${esc(safeUrl(p.repo))}" target="_blank" rel="noopener">仓库 ↗</a>` : ''}
          <button class="mini" data-pdrill="${esc(p.sub || '')}">过题 ${p.interview_count || 0}</button>
        </span>
      </div>
      <div class="tsec">${(p.gaps || []).map(g => `<span class="schip zero">缺口 ${esc(g)}</span>`).join('') || '<span class="schip">无明显缺口</span>'}</div>
    </div>`;
  }).join('') + `</div>`;
}

function renderHealth(){
  const H = HEALTH;
  let bytes = 0, keys = 0;
  try {
    Object.keys(localStorage).forEach(k => {
      if (k.indexOf('ib_') === 0) { keys++; bytes += (localStorage.getItem(k) || '').length; }
    });
  } catch (e) { /* 隐私模式读不到就不显示体积 */ }
  const rows = (H.checks || []).slice();
  rows.push({name: '本地数据', status: bytes > 3.5e6 ? 'warn' : 'ok',
             detail: `${keys} 个键 · ${Math.round(bytes / 1024)} KB · 备份格式 v${SCHEMA_VERSION}`});
  rows.push({name: '你的自测', status: Object.keys(review).length ? 'ok' : 'warn',
             detail: `${Object.keys(review).length} 题已自测 · 错题 ${wrong.size} · 训练记录 ${hist.length} 条`});
  const bad = rows.filter(r => r.status === 'bad').length;
  const warn = rows.filter(r => r.status === 'warn').length;
  $('health_meta').textContent = `生成于 ${H.built_at} · ${bad ? bad + ' 项必须处理' : '无阻断项'} · ${warn} 项待观察`;
  $('health_body').innerHTML = `<table class="rtable"><thead><tr>
      <th>检查项</th><th>状态</th><th>明细</th></tr></thead><tbody>` +
    rows.map(r => `<tr><td>${esc(r.name)}</td>
      <td><span class="elc ${r.status}">${r.status === 'ok' ? '正常' : r.status === 'warn' ? '待观察' : '需处理'}</span></td>
      <td style="text-align:left">${esc(r.detail)}</td></tr>`).join('') + `</tbody></table>`;
}

function tutOf(id){ return (TUT.tutorials || []).find(t => t.id === id) || {}; }
function tutStat(ids){
  const arr = ids || [];
  const done = arr.filter(id => review[id]);
  const avg = done.length ? done.reduce((a, id) => a + review[id].g, 0) / done.length : null;
  return {n: arr.length, done: done.length, avg};
}
function tutBadge(s, tech){
  if (tech === false) return ['非技术章', 'na'];
  if (!s.n) return ['题库空', 'gap'];
  if (s.n < 5) return ['题库缺口', 'gap'];
  if (!s.done) return ['未自测', 'zero'];
  if (s.avg != null && s.avg < 2.5) return ['均分偏低', 'zero'];
  if (s.done / s.n >= 0.6) return ['已覆盖', 'ok'];
  return ['进行中', 'mid'];
}
// 加权准备度：Σ 权重×(0.4×自测覆盖 + 0.6×均分/4) ÷ Σ 权重，只算技术章
function tutScore(t){
  let w = 0, acc = 0;
  (t.chapters || []).forEach(ch => {
    if (!ch.weight) return;
    const s = tutStat(ch.ids);
    const cov = s.n ? Math.min(1, s.done / s.n) : 0;
    const avg = s.avg == null ? 0 : s.avg / 4;
    w += ch.weight;
    acc += ch.weight * (0.4 * cov + 0.6 * avg);
  });
  return w ? Math.round(acc / w * 100) : 0;
}
function tutDone(t){
  const s = new Set();
  (t.chapters || []).forEach(ch => (ch.ids || []).forEach(id => { if (review[id]) s.add(id); }));
  return s.size;
}
function renderTut(){
  const tabs = TUT.tutorials || [];
  if (!tabs.length) { $('tut_meta').textContent = '考点地图数据缺失（sources/tutorial_map.json）'; return; }
  const t = tutOf(tutTab) || tabs[0];
  $('tut_tabs').innerHTML = tabs.map(x =>
    `<button class="tchip ${x.id === t.id ? 'on' : ''}" data-tut="${x.id}">` +
    `${esc(x.short)} · ${x.articles} 篇 <b>${tutDone(x) ? tutScore(x) + '%' : '未开始'}</b></button>`).join('')
    + `<span class="mnote" style="margin:0">${esc(t.fit || '')}</span>`;

  // 各章有重叠（网络⊂操作系统、设计模式⊂C++基础），总量按题号去重
  const uni = new Set();
  (t.chapters || []).forEach(ch => (ch.ids || []).forEach(id => uni.add(id)));
  let done = 0;
  uni.forEach(id => { if (review[id]) done += 1; });
  const tot = uni.size;
  const score = tutScore(t);
  const gaps = (t.chapters || []).filter(ch => ch.weight && (ch.ids || []).length < 5).map(ch => ch.name);
  const noTest = (t.chapters || []).filter(ch => ch.weight && (ch.ids || []).length >= 5
    && !tutStat(ch.ids).done).map(ch => ch.name);

  $('tut_meta').textContent = `${t.title} · ${t.articles} 篇 · ${t.learners} 人学习`;
  $('tut_lead').innerHTML =
    (done
      ? `按这套目录加权，你的准备度是 <b>${score}%</b>（Σ 权重 ×（0.4×自测覆盖 + 0.6×均分/4）÷ Σ 权重，只算技术章）；`
      : `还没开始自测，所以准备度暂不算分（公式：Σ 权重 ×（0.4×自测覆盖 + 0.6×均分/4）÷ Σ 权重，只算技术章）；`)
    + `本书映射到题库 <b>${tot}</b> 题，已自测 <b>${done}</b> 题。<br>`
    + (gaps.length
        ? `⚠ <b>题库明显缺口</b>：${gaps.map(esc).join('、')}（题量 &lt; 5）—— 这几章别指望题库，直接读宝典 + 面经原文补。`
        : '✅ 题库对本书各章都有基础覆盖，重心转向自测与口述。')
    + (noTest.length
        ? `<br>🕳 <b>有题但一次没自测</b>：${noTest.map(esc).join('、')} —— 各抽 5 题口述一遍再自评，才知道真会不会。`
        : '');

  $('tut_body').innerHTML = `<div class="tlist">` + (t.chapters || []).map(ch => {
    const s = tutStat(ch.ids);
    const [bt, bc] = tutBadge(s, ch.tech);
    const pct = s.n ? Math.round(s.done / s.n * 100) : 0;
    const stars = ch.weight ? '★'.repeat(ch.weight) + '☆'.repeat(3 - ch.weight) : '—';
    const secs = (ch.sections || []).map(sec => {
      const has = sec.ids && sec.ids.length;
      const attr = has ? ` data-tids="${sec.ids.join(',')}" data-tname="${esc(ch.name + ' · ' + sec.n)}"`
                       : '';
      const cnt = sec.ids ? ` <b>${sec.ids.length}</b>` : '';
      const zc = (sec.ids && !sec.ids.length) ? ' zero' : '';
      return `<span class="schip${zc}"${attr} title="${has ? '点这一节筛出这 ' + sec.ids.length + ' 题'
        : (sec.ids === null ? '这一节暂无可映射题号' : '这一节题库没有对应题')}">${esc(sec.n)}${cnt}</span>`;
    }).join('');
    const act = (s.n ? `<button class="mini" data-tids="${ch.ids.join(',')}" `
      + `data-tname="${esc(ch.name)}">练这一章 ${s.n} 题</button>` : '')
      + (ch.name === '项目相关' ? '<button class="mini" data-drill="1">项目连环问</button>' : '');
    return `<div class="tch w${ch.weight || 0}${ch.tech === false ? ' na' : ''}">
      <div class="tch-top">
        <span class="tch-no">${esc(ch.no)}</span>
        <span class="tch-name">${esc(ch.name)}</span>
        <span class="tch-em">${esc(ch.emphasis || '')}</span>
        <span class="tch-w" title="按原文强调程度标注，非官方分值">${stars}</span>
      </div>
      ${ch.tech === false ? '' : `<div class="tch-mid">
        <span class="tbadge ${bc}">${bt}</span>
        <span>题库 <b>${s.n}</b> 题${ch.weak ? `（P0 ${ch.weak}）` : ''}</span>
        <span>已自测 <b>${s.done}</b></span>
        <span class="rbar2"><i style="width:${pct}%"></i></span>
        <span>均分 <b>${s.avg == null ? '未测' : s.avg.toFixed(1)}</b></span>
        <span class="tch-act">${act}<a class="mini" href="${esc(t.url)}" target="_blank"
          rel="noopener">读宝典 ↗</a></span>
      </div>`}
      <div class="tsec">${secs}</div>
    </div>`;
  }).join('') + `</div>`;

  $('tut_practice').innerHTML = (TUT.practice || []).map(p =>
    `<a class="chip" href="${esc(p.url)}" target="_blank" rel="noopener">${esc(p.label)} <b>${esc(p.n)}</b> ↗</a>`).join('');
}
function tutOpen(ids, label){
  if (!ids || !ids.length) return;
  tutFilter = {ids: new Set(ids), label: label || '宝典章节', kind: 'tut'};
  ['q', 'co', 'rl', 'prof', 'mod', 'sub', 'pri', 'st', 'rev', 'dif'].forEach(k => {
    const el = $(k); if (el) el.value = '';
  });
  if ($('wrong')) $('wrong').checked = false;
  if ($('hidepred')) $('hidepred').checked = false;
  document.querySelectorAll('#chips .chip').forEach(c =>
    c.classList.toggle('on', c.dataset.c === 'all'));
  showView('bank'); render(); window.scrollTo(0, 0);
}
$('loop_drill').addEventListener('click', () => {
  const list = todayPlan(12);
  if (!list.length) { alert('题库里没有需要补的题：要么已全部掌握，要么还没自测记录。'); return; }
  tutFilter = {ids: new Set(list.map(q => q.id)), label: `${list.length} 题`, kind: 'today'};
  showView('bank'); render(); window.scrollTo(0, 0);
});

document.addEventListener('click', e => {
  const b = e.target.closest('[data-pdrill]'); if (!b) return;
  showView('train');
  const h = [...document.querySelectorAll('#view-train h3')].find(x => x.innerText.includes('项目连环问'));
  if (h) h.scrollIntoView({block: 'start'});
});

$('tut_tabs').addEventListener('click', e => {
  const b = e.target.closest('[data-tut]'); if (!b) return;
  tutTab = +b.dataset.tut; renderTut();
});
$('tut_body').addEventListener('click', e => {
  if (e.target.closest('[data-drill]')) {
    showView('train');
    const h = [...document.querySelectorAll('#view-train h3')]
      .find(x => x.innerText.includes('项目连环问'));
    if (h) h.scrollIntoView({block: 'start'});
    return;
  }
  const el = e.target.closest('[data-tids]'); if (!el) return;
  tutOpen(el.dataset.tids.split(',').filter(Boolean), el.dataset.tname || '宝典章节');
});
$('tutbanner').addEventListener('click', e => {
  if (!e.target.closest('#tutclear')) return;
  tutFilter = null; render();
});
// 学习报告/考点地图按钮已并入首页（2026-12-04），这里只保留兜底
const repBtn = $('rep');
if (repBtn) repBtn.addEventListener('click', () => showView('rep'));
const repTutBtn = $('rep_tut');
if (repTutBtn) repTutBtn.addEventListener('click', () => {
  showView('rep'); renderTut();
  const el = $('tutbox'); if (el) el.scrollIntoView({block: 'start'});
});
$('r_cards').addEventListener('click', e => {
  const c = e.target.closest('.rcard'); if (!c) return;
  const act = c.dataset.act;
  if (act === 'wrong') $('wrong').checked = true;
  else if (act === 'due' || act === 'weak') $('rev').value = act;
  else return;
  showView('bank'); render();
});
$('r_mods').addEventListener('click', e => {
  const tr = e.target.closest('tr[data-mod]'); if (!tr) return;
  $('mod').value = tr.dataset.mod; refreshSubs();
  showView('bank'); render();
});
$('r_due').addEventListener('click', () => {
  $('rev').value = 'due'; showView('bank'); render();
});
$('r_weak').addEventListener('click', () => {
  $('rev').value = 'weak'; showView('bank'); render();
});
$('r_clean').addEventListener('click', () => {
  const healed = [...wrong].filter(id => review[id] && review[id].g >= 3);
  if (!healed.length) { alert('错题本没有「自评≥3」的题，无需清理'); return; }
  if (!confirm(`把 ${healed.length} 道已自评 ≥3 的题移出错题本？\n（只影响错题标记，复习计划保留）`)) return;
  healed.forEach(id => wrong.delete(id));
  saveWrong();
  renderRep();
});

// ---- 四视图导航：首页 / 题库 / 训练 / 分析 ----
document.querySelectorAll('.tab').forEach(t =>
  t.addEventListener('click', () => showView(t.dataset.v)));
let curView = 'home';
// G2：JD→简历双向对照。贴入简历文本（仅本地保存），对每个命中技能做字面匹配，
// 标「简历有/未提及」。字面匹配没命中≠真缺，用于人工复核真实差距。
function jdResumeHTML(job, m){
  const key = 'ib_res_' + String(job.id || (job.company + '|' + job.title)).replace(/[^\w-]/g, '_');
  const cv = localStorage.getItem(key) || '';
  const rows = m.hits.map(h => {
    let st = '<span class="muted">—</span>';
    if (cv) {
      const low = cv.toLowerCase();
      const kws = [h.name, ...(h.kws || [])].map(k => String(k).toLowerCase()).filter(Boolean);
      const has = kws.some(k => low.includes(k));
      st = has ? '<span class="tstat done">简历有</span>'
        : `<span class="tstat doing" title="按关键词字面匹配：${esc(kws.join('、'))}；没命中不代表简历里真没有">未提及</span>`;
    }
    return `<tr><td>${esc(h.name)}</td><td>${st}</td></tr>`;
  }).join('');
  return `<details class="jdchk" style="margin:8px 0">
    <summary class="muted">📋 JD→简历对照（贴入简历文本逐条核对；仅存本地，不上传）</summary>
    <textarea data-cv="${esc(key)}" rows="4" style="width:100%;margin:6px 0;padding:6px;font:13px/1.5 inherit;color:inherit;background:var(--paper);border:1px solid var(--line);border-radius:6px" placeholder="粘贴简历里项目/技能段落即可">${esc(cv)}</textarea>
    <table class="rtable"><tbody>${rows}</tbody></table>
    <div class="qmeta muted" style="margin-top:4px"><span>按关键词字面匹配，「未提及」≠真缺——对照后把真实差距记进下周计划。</span></div>
  </details>`;
}
function showView(v){
  if (v === 'comp') v = 'jobs';          // 公司已并入岗位页
  if (v === 'train') { openTrainDrawer(); return; }
  { const _d = document.getElementById('view-train'); if (_d) _d.classList.remove('on'); document.body.classList.remove('train-open'); }
  if (v === 'rep') v = 'rep';
  curView = v;
  document.querySelectorAll('.view').forEach(s =>
    s.classList.toggle('on', s.id === 'view-' + v));
  document.querySelectorAll('.tab').forEach(t =>
    t.classList.toggle('on', t.dataset.v === v));
  if (v === 'bank') { if (typeof render === 'function') render(); }
  if (v === 'home') { renderHome(); ensureRadar(); }
  if (v === 'train') renderTrain();
  if (v === 'jobs') { ensureRadar(); lazyJobs(false); }
  if (v === 'rep') { renderRep(); renderTut(); renderLoop(); renderProj(); renderHealth(); }
  if (v === 'home') { renderAnalysisSum(); }
  // 回到题库时保留筛选（syncURL 负责序列化），其它视图只留 #视图名
  if (v === 'bank') { syncURL(); paintTrainBar(); }
  else { try { history.replaceState(null, '', '#' + v); } catch {} }
}

// 公司页并入岗位页（一次性挪 DOM，保留全部 id 与逻辑）
(function mergeCompaniesIntoJobs(){
  const src = document.getElementById('view-comp');
  const dst = document.getElementById('view-jobs');
  if (src && dst) {
    const holder = document.createElement('div');
    holder.id = 'jobs_comp';
    holder.className = 'mergesec';
    // 用节点搬运而不是 innerHTML：直接绑在子元素上的事件监听不会丢
    while (src.firstChild) holder.appendChild(src.firstChild);
    dst.appendChild(holder);
    src.remove();
  }
})();

// ---- 首页：数据卡 + 快速开始 + 今日任务 + 岗位进度 + 最近记录 ----
const ACT_LABEL = {due: '今日复习', weak: '薄弱补强', mock: '模拟面试', drill: '项目连环问'};
function runAct(act){
  if (act === 'due') { $('rev').value = 'due'; showView('bank'); render(); }
  else if (act === 'weak') { $('rev').value = 'weak'; showView('bank'); render(); }
  else if (act === 'mock') { showView('bank'); openMock(); }
  else if (act === 'drill') showView('train');
  else if (act === 'comp') { showView('jobs'); const el = $('corpgrid'); if (el) el.scrollIntoView({ block: 'start' }); }
}
function renderAnalysisSum(){
  const box = $('h_analysis_sum'); if (!box) return;
  const tested = Object.keys(review).filter(id => QBY[id]);
  const weak = tested.filter(id => review[id].g <= 2).length;
  const due = tested.filter(id => isDue(id)).length;
  const cov = DATA.length ? Math.round(tested.length / DATA.length * 100) : 0;
  box.innerHTML = `已自测 <b>${tested.length}</b> / ${DATA.length}（覆盖 ${cov}%） ｜ 薄弱 <b>${weak}</b> ｜ 今日到期 <b>${due}</b> ｜ 错题 <b>${wrong.size}</b> <button class="mini" id="h_review">📝 生成周复盘</button>`;
}
function recJobs(n){
  const pipe = loadPipe();
  const NON_TECH_TITLE = /(专员|助理|商务|品牌|编辑|咨询|培训|人力|财务|法务|运营|销售|产品经理|市场|行政|采购|供应链|售后|UI设计|技术员[（(])/i;
  const jobs = (RADAR.jobs || []).filter(j => j.status === "open" && !pipe[jobKeyOf(j)]
    && j.tech_relevant !== false
    && (j.families || []).some(f => f && f !== "其他")
    && !NON_TECH_TITLE.test(j.title || ""));
  const _tm = tierMap();
  jobs.sort((a, b) => (tierRank(_tm[coKey(a.company)] || '?') - tierRank(_tm[coKey(b.company)] || '?'))
    || (((b.req && b.req.skill_match) || 0) - ((a.req && a.req.skill_match) || 0)));
  // 同一家公司最多 1 条，避免推荐全是同一家的相近岗位
  const seen = new Set(), out = [];
  for (const j of jobs) {
    const co = j.company || "";
    if (seen.has(co)) continue;
    seen.add(co); out.push(j);
    if (out.length >= n) break;
  }
  return out;
}
function renderRec(){
  const el = $("h_rec"); if (!el) return;
  const jobs = recJobs(3);
  if (!jobs.length) { el.innerHTML = ""; return; }
  // 本周投递目标：按 pipeline 事件里最近 7 天的「已投」计数
  const GOAL = Number(localStorage.getItem("ib_weekgoal") || 10);
  const t0 = Date.now() - 7 * 864e5;
  let wk = 0;
  try {
    Object.values(loadPipe()).forEach(p => (p.events || []).forEach(ev => {
      if (ev.s === "applied" && new Date(ev.d + "T00:00:00").getTime() >= t0) wk++;
    }));
  } catch {}
  const goalLine = `<span class="rnum" style="margin-left:8px">本周投递目标 ${GOAL} · 已完成 <b>${wk}</b> · 还差 ${Math.max(0, GOAL - wk)}</span>`;
  el.innerHTML = `<div class="rechead">🎯 今日推荐 · 从 ${(RADAR.jobs||[]).filter(j=>j.status==="open").length} 个在招岗里挑的匹配项${goalLine}</div>`
    + jobs.map(j => `<div class="recitem"><span class="pid">${esc(j.company)}</span><b>${esc(j.title)}</b>
        <span class="rnum">${esc(j.city || "")}${j.families && j.families[0] ? " · " + esc(j.families[0]) : ""}</span>
        <button class="mini" data-recpipe="${esc(j.key)}">标记已投</button>
        ${(j.links && (j.links.apply || j.links.url)) ? `<a class="tag jlink" href="${esc(j.links.apply || j.links.url)}" target="_blank" rel="noopener">去投 ↗</a>` : ""}
      </div>`).join("");
}
function weekReview(){
  const pipe = loadPipe(), jobs = (RADAR.jobs || []);
  const byStage = {};
  jobs.forEach(j => { const st = (pipe[jobKeyOf(j)] || {}).stage; if (st) byStage[st] = (byStage[st] || 0) + 1; });
  const tested = Object.keys(review).filter(id => QBY[id]).length;
  const names = {applied:"已投",written:"笔试",i1:"一面",i2:"二面",offer:"Offer",rej:"挂了"};
  const lines = [
    "# 本周复盘（" + new Date().toISOString().slice(0, 10) + "）", "",
    "## 投递漏斗",
    "| 阶段 | 数量 |", "| --- | --- |",
    ...["applied","written","i1","i2","offer","rej"].map(k => `| ${names[k]} | ${byStage[k] || 0} |`),
    "", "## 题库进度", `- 已自测 ${tested} / ${DATA.length}（${DATA.length ? Math.round(tested / DATA.length * 100) : 0}%）`,
    `- 错题 ${wrong.size} ｜ 今日到期 ${Object.keys(review).filter(id => QBY[id] && isDue(id)).length}`, "",
    "## 雷达", `- 在招 ${jobs.filter(j => j.status === "open").length} 岗 · 公司 ${allCompanies().length} 家`, "",
    "## 下一步", "- 按 A 类公司优先补齐投递；缺口族继续练。",
  ];
  const blob = new Blob([lines.join("\n")], { type: "text/markdown;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "周复盘-" + new Date().toISOString().slice(0, 10) + ".md";
  a.click();
}
document.addEventListener("click", e => {
  const rp = e.target.closest("[data-recpipe]");
  if (rp) {
    const j = (RADAR.jobs || []).find(x => x.key === rp.dataset.recpipe);
    if (j) { setPipe(j, "applied"); renderRec(); }
    return;
  }
  if (e.target.closest("#h_review")) { weekReview(); return; }
});
function renderHome(){
  const d = new Date();
  const wk = '日一二三四五六'[d.getDay()];
  // C3 面试倒计时：目标存本地 ib_deadline = JSON {label, date}；点 chip 设置，Shift+点清除
  let dlTxt = '', dlAttr = 'data-setdl="1" style="cursor:pointer" title="点击设置目标日期（Shift+点击清除）"';
  try {
    const raw = localStorage.getItem('ib_deadline');
    if (raw) {
      const o = JSON.parse(raw);
      const dd = Math.ceil((new Date(o.date + 'T23:59:59') - d) / 864e5);
      dlTxt = dd >= 0 ? ` · <span style="cursor:pointer" ${dlAttr}>⏳ 距 <b>${esc(o.label)}</b> 还有 <b>${dd}</b> 天</span>`
                      : ` · <span style="cursor:pointer" ${dlAttr}>⏳ ${esc(o.label)} 已过 ${-dd} 天（点击重设）</span>`;
    } else {
      dlTxt = ` · <span style="cursor:pointer" ${dlAttr}>⏳ 设定目标日期</span>`;
    }
  } catch {}
  $('h_date').innerHTML = `${d.getFullYear()}.${d.getMonth() + 1}.${d.getDate()} · 周${wk} · 数据都在本机浏览器，换设备先备份${dlTxt}`;
  const srcs = RADAR.sources || [];
  const okN = srcs.filter(x => x.status === 'success').length;
  const all = RADAR.jobs || [];
  // 三段拆分：可关注（届别匹配/未标注/实习）· 技能参考（届别不符但方向相关）· 待核实（suspect/届别未知）
  let canGo = 0, refN = 0, suspectN = 0;
  all.forEach(j => {
    if (j.status === 'suspect') { suspectN++; return; }
    const gy = j.grad_year;
    if (gy && gy !== USER_GRAD && !(j.type || '').includes('实习')) refN++;
    else canGo++;
  });
  const ps = RADAR.pool_stats || {};
  const openN = all.filter(x => x.status === 'open').length;
  const targetN = all.filter(x => x.status === 'open' && (x.families || []).some(f => f !== '其他')).length;
  const csx = RADAR.class_stats || {}, bsx = RADAR.class_basis_stats || {};
  const clsLine = `招聘性质：<b>校招 ${csx['校招'] || 0}</b> · <b>实习 ${csx['实习'] || 0}</b> · 社招 ${csx['社招'] || 0} · 未标明 ${csx['未标明'] || 0} · 入口推定待核实 ${bsx['校园招聘入口推定'] || 0}<br>` +
    `<button class="mini" id="h_allco">🏢 查看全部 ${allCompanies().length} 家公司 / 全部 ${all.length} 岗（按校招 · 实习分类）→</button>`;
  if (!srcs.length) {
    $('h_radar').innerHTML = '<div class="hempty">🛰 岗位雷达尚未运行（GitHub Actions 每日 09:30 自动扫描官方招聘门户）</div>';
  } else {
    const newSnapN = radarNewN();
    const aN = allCompanies().filter(e => e.tier === 'A').length;
    const okRate = `${okN}/${srcs.length}`;
    $('h_radar').innerHTML =
      '<div class="hmetrics">' +
        `<div class="m"><span class="ml">A 类公司</span><span class="mv">${aN}<small>/ ${allCompanies().length}</small></span></div>` +
        `<div class="m"><span class="ml">官方在招</span><span class="mv">${openN}<small>/ ${all.length}</small></span></div>` +
        `<div class="m"><span class="ml">本次新增</span><span class="mv">${newSnapN}</span></div>` +
        `<div class="m"><span class="ml">来源成功</span><span class="mv">${okRate}</span></div>` +
      '</div>' +
      `<div class="hrfoot"><span>最近扫描 ${esc((RADAR.updated || '—').replace('T', ' ').slice(0, 16))} · 本次新增 ${newSnapN} · 本周新增 ${radarWeekN()} · 快照距今 ${radarSnapAge() === null ? '—' : radarSnapAge()} 天 · 目标方向命中 ${targetN} · 目标届别 ${USER_GRAD}</span>` +
      `<button class="mini" id="h_allco">🏢 全部 ${allCompanies().length} 家公司 / ${all.length} 岗 →</button></div>`;
  }
  // 首页：最近真实面经（3 条）+ 全部入口
  const exps = (NC.experiences || []).slice()
    .sort((a, b) => (b.collected_at || '').localeCompare(a.collected_at || ''));
  const ncOk = exps.filter(x => (x.highlights || []).some(h => h.ref)).length;
  $('h_nc_meta').innerHTML = `牛客同步 · ${exps.length} 篇（有题号 ${ncOk}）` +
    ` <button class="mini" id="h_nc_more" style="margin-left:6px">全部 →</button>`;
  $('h_nc').innerHTML = exps.slice(0, 2).map(x => `<div class="hitem">
      <span class="pid">${esc(x.company)}</span>
      <b title="${esc(x.title)}">${esc(x.title)}</b>
      <span class="rnum">${x.n_questions || 0} 题</span>
      ${safeUrl(x.url) ? `<a class="tag jlink" href="${esc(safeUrl(x.url))}" target="_blank" rel="noopener">原帖 ↗</a>` : '—'}
    </div>`).join('') || '<div class="hempty">还没有同步到面经</div>';
  renderScards();
  renderRec();
  $('h_quick').innerHTML = `
    <div class="qcard" data-a="due"><b>📋 今日复习</b><small>处理间隔复习到期的题目</small></div>
    <div class="qcard" data-a="drill"><b>🎯 岗位专项训练</b><small>按真实 JD 模板选题训练</small></div>
    <div class="qcard" data-a="mock"><b>🎤 模拟面试</b><small>连续答题、追问揭示、训练总结</small></div>
    <div class="qcard" data-a="tut"><b>📚 宝典考点地图</b><small>牛客 C++ / 算法两套宝典 × 题库覆盖与缺口</small></div>
    <div class="qcard" data-a="radar"><b>📡 雷达速报</b><small>本次新增 ${radarNewN()} · 本周新增 ${radarWeekN()} · 在招 ${(RADAR.jobs || []).filter(j => j.status === 'open').length}</small></div>
    <div class="qcard" data-a="bank"><b>📚 全部题库</b><small>搜索与筛选全部 ${DATA.length} 题</small></div>`;
  // 今日任务：need 为今日目标量，done 从训练历史统计
  const t0 = new Date(); t0.setHours(0, 0, 0, 0);
  const today = hist.filter(h => h.t >= t0.getTime());
  const dueIds = DATA.filter(q => revState(q) === 'due').map(q => q.id);
  const weakIds = DATA.filter(q => revState(q) === 'weak').map(q => q.id);
  const dueSet = new Set(dueIds), weakSet = new Set(weakIds);
  const projIds = new Set(DATA.filter(q => q.module === 'project').map(q => q.id));
  const mockIds = new Set(today.filter(h => h.m).map(h => h.i));
  const projToday = new Set(today.filter(h => projIds.has(h.i)).map(h => h.i));
  const tasks = [
    { act: 'due', need: dueIds.length, done: today.filter(h => dueSet.has(h.i)).length,
      note: dueIds.length ? `${dueIds.length} 道到期（P0 ${dueIds.filter(id => QBY[id].priority === 'P0').length}）` : '今日无到期，保持节奏' },
    { act: 'weak', need: Math.min(weakIds.length, 8), done: today.filter(h => weakSet.has(h.i)).length,
      note: weakIds.length ? `${weakIds.length} 道薄弱，先攻 8 道` : '没有薄弱题' },
    { act: 'mock', need: 8, done: mockIds.size, note: '一场 10 题 · 自评 8 题算完成' },
    { act: 'drill', need: 3, done: projToday.size, note: '项目题顺序过 3 道算打卡' },
  ];
  $('h_tasks').innerHTML = tasks.map(t => {
    const st = t.need === 0 ? 'done' : t.done >= t.need ? 'done' : t.done > 0 ? 'doing' : 'todo';
    const stTxt = st === 'done' ? '已完成' : st === 'doing' ? `进行中 ${t.done}/${t.need}` : t.need === 0 ? '无任务' : '待开始';
    const pct = t.need ? Math.min(100, Math.round(t.done / t.need * 100)) : 100;
    return `<div class="titem" data-a="${t.act}">
      <b>${ACT_LABEL[t.act]}</b><span class="tnote">${t.note}</span>
      <span class="tbar"><i style="width:${pct}%"></i></span>
      <span class="tstat ${st}">${stTxt}</span></div>`;
  }).join('');
  // 本周节奏：近 7 天每天的训练量（柱高按最大值归一）
  const wkDays = [];
  for (let k = 6; k >= 0; k--) {
    const d0 = new Date(); d0.setHours(0, 0, 0, 0); d0.setDate(d0.getDate() - k);
    const d1 = d0.getTime() + 864e5;
    wkDays.push({ n: hist.filter(h => h.t >= d0.getTime() && h.t < d1).length,
                  lb: k === 0 ? '今' : '日一二三四五六'[(6 - k + 7) % 7] });
  }
  const wkMax = Math.max(1, ...wkDays.map(x => x.n));
  const wkSum = wkDays.reduce((a, x) => a + x.n, 0);
  $('h_task_meta').textContent = `本周 ${wkSum} 次`;
  $('h_week').innerHTML = `<div class="hweek-l">近 7 天</div>` + wkDays.map(x =>
    `<div class="hwb" title="${x.n} 次"><i style="height:${Math.max(4, Math.round(x.n / wkMax * 26))}px"></i><span>${x.lb}</span></div>`).join('');
  // 岗位训练进度：对口 = 模板有权重的模块 + 通用门槛（算法机考）
  $('h_profs').innerHTML = PROFILES.map(p => {
    const pool = DATA.filter(q => (p.weights[q.module] || 0) > 0 || ALWAYS.has(q.module));
    const done = pool.filter(q => review[q.id]);
    const cov = pool.length ? Math.round(done.length / pool.length * 100) : 0;
    const mas = done.length ? Math.round(done.filter(q => review[q.id].g >= 3).length / done.length * 100) : 0;
    return `<div class="prow" data-p="${esc(p.id)}" title="${esc(p.name)}：覆盖 ${cov}% · 掌握 ${mas}%（自评≥3） · 对口 ${pool.length} 题">
      <b>${esc(p.name)}</b>
      <span class="pmet">
        <span class="pm"><span class="rnum">覆盖 ${cov}%</span><span class="pbar"><i style="width:${cov}%"></i></span></span>
        <span class="pm"><span class="rnum">掌握 ${mas}%</span><span class="pbar mas"><i style="width:${mas}%"></i></span></span>
        <span class="rnum pn">${pool.length} 题</span>
      </span>
    </div>`;
  }).join('');
  const pmBtn = $('h_profs_more');
  if (pmBtn && !pmBtn.dataset.bound) {
    pmBtn.dataset.bound = '1';
    pmBtn.addEventListener('click', () => {
      const bx = $('h_profs'); bx.classList.toggle('open');
      pmBtn.textContent = bx.classList.contains('open') ? '收起' : ('展开全部 ' + PROFILES.length);
    });
  }
  // 最近训练记录：有 hist 用 hist，没有就用 review 最新时间兜底
  let items;
  if (hist.length) {
    items = hist.slice(-3).reverse().map(h => {
      const q = QBY[h.i]; if (!q) return '';
      const d2 = new Date(h.t);
      const sameDay = d2.toDateString() === new Date().toDateString();
      const when = sameDay ? `${String(d2.getHours()).padStart(2, '0')}:${String(d2.getMinutes()).padStart(2, '0')}`
        : `${d2.getMonth() + 1}/${d2.getDate()}`;
      const cls = h.g === 4 ? 'm4' : h.g === 3 ? 'm3' : 'm12';
      const tag = h.m ? ' · 模拟面试' : '';
      return `<div class="hitem"><span class="pid">${q.id}</span><b title="${esc(q.title)}">${esc(q.title)}</b>
        <span class="rscore ${cls}">自评 ${h.g}</span><span class="rnum">${when}${tag}</span></div>`;
    });
  } else {
    const recent = Object.keys(review).filter(id => QBY[id])
      .sort((a, b) => review[b].ts - review[a].ts).slice(0, 3);
    items = recent.length
      ? recent.map(id => {
          const q = QBY[id], r = review[id], d2 = new Date(r.ts);
          const cls = r.g === 4 ? 'm4' : r.g === 3 ? 'm3' : 'm12';
          return `<div class="hitem"><span class="pid">${q.id}</span><b title="${esc(q.title)}">${esc(q.title)}</b>
            <span class="rscore ${cls}">自评 ${r.g}</span><span class="rnum">${d2.getMonth() + 1}/${d2.getDate()}</span></div>`;
        })
      : ['<div class="hempty">还没有训练记录。去题库页给题目打自评分，或开一场模拟面试，这里会开始积累。</div>'];
    if (recent.length) items.push('<div class="hempty" style="margin-top:6px">（升级前只有每题最新一次自评；从现在起每次训练都会留痕）</div>');
  }
  const hbwDays = Array.from({ length: 7 }, (_, i) => { const d = new Date(); d.setDate(d.getDate() - (6 - i)); return d; });
  const hbwLbl = ['一', '二', '三', '四', '五', '六', '日'];
  const hbwCnt = d => hist.filter(h => new Date(h.t).toDateString() === d.toDateString()).length;
  const hbwSum = hbwDays.reduce((n, d) => n + hbwCnt(d), 0);
  const hbwMax = Math.max(1, ...hbwDays.map(d => hbwCnt(d)));
  items.push('<div class="hwk">' + hbwDays.map((d, i) => {
    const n = hbwCnt(d), hgt = 6 + Math.round(26 * n / hbwMax);
    return '<span class="wcol" title="' + (d.getMonth() + 1) + '/' + d.getDate() + ' 训练 ' + n + ' 次"><i style="height:' + hgt + 'px"' + (n ? ' class="on"' : '') + '></i><em>' + hbwLbl[i] + '</em></span>';
  }).join('') + '</div>');
  items.push('<div class="hcta"><span>本周训练 ' + hbwSum + ' 次</span><button class="mini" type="button" data-go="bank">去练一题 →</button></div>');
  $('h_hist').innerHTML = items.join('');
  const hbwGo = $('h_hist').querySelector('[data-go="bank"]');
  if (hbwGo) hbwGo.addEventListener('click', () => { showView('bank'); window.scrollTo(0, 0); });
}
$('h_quick').addEventListener('click', e => {
  const c = e.target.closest('.qcard'); if (!c) return;
  const a = c.dataset.a;
  if (a === 'radar') { showView('jobs'); const ov = $('ovbox'); if (ov) ov.open = true; const t = document.querySelector('#ov_tabs [data-ov="radar"]'); if (t) t.click(); const box = $('ov_radar'); if (box) box.scrollIntoView({ block: 'start' }); }
  else if (a === 'bank') { showView('bank'); window.scrollTo(0, 0); }
  else if (a === 'tut') {
    showView('rep'); renderTut();
    const el = $('tutbox'); if (el) el.scrollIntoView({block: 'start'});
  }
  else runAct(a);
});
$('h_tasks').addEventListener('click', e => {
  const c = e.target.closest('.titem'); if (!c) return;
  runAct(c.dataset.a);
});
$('h_profs').addEventListener('click', e => {
  const c = e.target.closest('.prow'); if (!c) return;
  $('prof').value = c.dataset.p;
  showView('bank'); window.scrollTo(0, 0); render();
});

// ---- 训练视图：入口 + 项目连环问列表 ----
function fillDeepSubs(){
  const sel = $('deep_sub'); if (!sel) return;
  const subs = Object.keys(PROJ).sort((a, b) => PROJ[b].length - PROJ[a].length);
  const cur = sel.value;
  sel.innerHTML = subs.map(s => `<option value="${esc(s)}">${esc(s)}（${PROJ[s].length} 题）</option>`).join('');
  if (cur && subs.indexOf(cur) >= 0) sel.value = cur;
}

function openDeepDrill(sub){
  const all = (PROJ[sub] || []).slice().sort((a, b) =>
    (isMainCard(b) ? 1 : 0) - (isMainCard(a) ? 1 : 0) || (a.id < b.id ? -1 : 1));
  if (!all.length) return;
  const mains = all.filter(isMainCard), rest = all.filter(q => !isMainCard(q));
  let picked = mains.slice(0, 3);
  for (const q of rest) { if (picked.length >= 8) break; picked.push(q); }
  if (picked.length < 5) picked = all.slice(0, Math.min(8, all.length));
  ensureChunksFor(picked.map(q => q.id));
  MOCK.branchPool = picked.slice();
  MOCK.list = picked; MOCK.i = 0; MOCK.graded = []; MOCK.notes = {};
  MOCK.secs = 0; MOCK.live = true; MOCK.drill = null;
  MOCK.mode = 'deep'; MOCK.deepSub = sub;
  $('m_src').textContent = `项目深挖 · ${sub} · ${picked.length} 题 · 主线先答、支线后挖`;
  $('m_conf').textContent = '';
  $('m_setup').style.display = 'none';
  $('m_run').style.display = 'block';
  $('m_end').style.display = 'none';
  $('mockov').style.display = 'block';
  showQ();
}

function wrongDrill(){
  // B5+G6 错题重练：错题本整体拉进模拟面试流——先口述完整回答，再揭示高频追问自评
  const qs = shuffle([...wrong].map(id => DATA.find(q => q.id === id)).filter(Boolean));
  if (!qs.length) { alert('错题本是空的，没有需要重练的题。\n（自评 1~2 分的题会自动进错题本）'); return; }
  MOCK.list = qs; MOCK.i = 0; MOCK.graded = []; MOCK.notes = {};
  MOCK.secs = 0; MOCK.live = true; MOCK.drill = '错题重练'; MOCK.mode = null; MOCK.branchPool = qs.slice();
  $('m_src').textContent = `错题重练 · ${qs.length} 题 · 不限时 · 先口述再揭示追问`;
  $('m_conf').textContent = '';
  $('m_setup').style.display = 'none';
  $('m_run').style.display = 'block';
  $('m_end').style.display = 'none';
  $('mockov').style.display = 'block';
  showQ();
}

function renderAnchors(){
  // A2 锚点速记：把每张卡的「记忆锚点」按模块列出，考前快速过
  const cards = DATA.filter(q => q.anchor);
  $('anchor_meta').textContent = `${cards.length} 张卡有锚点`;
  if (!cards.length) { $('anchor_body').innerHTML = '<div class="hempty">还没有卡写「记忆锚点」句。</div>'; return; }
  const by = {};
  cards.forEach(q => { (by[q.moduleName] = by[q.moduleName] || []).push(q); });
  $('anchor_body').innerHTML = Object.entries(by).map(([m, qs]) =>
    `<div style="margin-bottom:10px"><b style="color:var(--blue)">${esc(m)}</b>` +
    qs.map(q => `<div class="arow" data-aid="${esc(q.id)}" title="点击在题库中打开"><code>${esc(q.id)}</code>${esc(q.anchor)}</div>`).join('') +
    `</div>`).join('');
}

function paintTrainBar(){
  const dueN = $('tb_due_n'); if (!dueN) return;
  const tested = Object.keys(review).filter(id => QBY[id]);
  dueN.textContent = tested.filter(id => isDue(id)).length;
  const wn = $('tb_weak'); if (wn) wn.title = `薄弱 ${tested.filter(id => review[id].g <= 2).length} 题`;
}
function openTrainDrawer(){
  const d = $('view-train'); if (!d) return;
  d.classList.add('on'); document.body.classList.add('train-open');
  renderTrain(); paintTrainBar();
  try { history.replaceState(null, '', '#train'); } catch (e) {}
}
function closeTrainDrawer(){
  const d = $('view-train'); if (!d) return;
  d.classList.remove('on'); document.body.classList.remove('train-open');
  try { history.replaceState(null, '', '#' + curView); } catch (e) {}
}
function renderTrain(){
  fillDeepSubs();
  const subs = Object.keys(PROJ).sort((a, b) => PROJ[b].length - PROJ[a].length);
  $('tr_projects').innerHTML = subs.map(s => {
    const qs = PROJ[s];
    const done = qs.filter(q => review[q.id]).length;
    const pct = Math.round(done / qs.length * 100);
    return `<div class="trcard" data-s="${esc(s)}">
      <b>${esc(s)}</b><small>${qs.length} 题 · 已自测 ${done}</small>
      <span class="pbar"><i style="width:${pct}%"></i></span>
    </div>`;
  }).join('');
  renderAnchors();
}
$('tr_projects').addEventListener('click', e => {
  const c = e.target.closest('.trcard'); if (!c) return;
  openDrill(c.dataset.s);
});
$('tr_mock').addEventListener('click', () => { showView('bank'); openMock(); });
if ($('tr_deep')) $('tr_deep').addEventListener('click', () => {
  const sub = $('deep_sub') && $('deep_sub').value;
  if (sub) openDeepDrill(sub);
});
if ($('tb_deep')) $('tb_deep').addEventListener('click', () => {
  openTrainDrawer();
  const box = $('deepbox'); if (box) box.scrollIntoView({ block: 'center' });
});
$('tr_due').addEventListener('click', () => runAct('due'));
$('tr_weak').addEventListener('click', () => runAct('weak'));
$('tr_wrong').addEventListener('click', () => {
  $('wrong').checked = true; showView('bank'); render();
});
$('tr_wrongdrill').addEventListener('click', wrongDrill);
// M1 训练条 → 抽屉
if ($('drawer_close')) $('drawer_close').addEventListener('click', closeTrainDrawer);
if ($('tb_mock')) $('tb_mock').addEventListener('click', () => { openTrainDrawer(); const m = $('tr_mock'); if (m) m.click(); });
if ($('tb_due')) $('tb_due').addEventListener('click', () => { openTrainDrawer(); const b = $('tr_due'); if (b) b.click(); });
if ($('tb_weak')) $('tb_weak').addEventListener('click', () => { openTrainDrawer(); const b = $('tr_weak'); if (b) b.click(); });
if ($('tb_wrong')) $('tb_wrong').addEventListener('click', () => { closeTrainDrawer(); $('wrong').checked = true; showView('bank'); render(); });
if ($('tb_anchor')) $('tb_anchor').addEventListener('click', () => { openTrainDrawer(); const ab = $('anchorbox'); if (ab) { ab.open = true; ab.scrollIntoView({ block: 'start' }); } });
document.addEventListener('keydown', e => { if (e.key === 'Escape' && $('view-train') && $('view-train').classList.contains('on')) closeTrainDrawer(); });
$('anchor_body').addEventListener('click', e => {
  const r = e.target.closest('[data-aid]'); if (!r) return;
  $('q').value = r.dataset.aid; showView('bank'); render();
});
// D1 主题切换
$('theme').textContent = document.documentElement.dataset.theme === 'dark' ? '☀️' : '🌙';
$('theme').addEventListener('click', () => {
  const el = document.documentElement;
  if (el.dataset.theme === 'dark') {
    delete el.dataset.theme; localStorage.setItem('ib_theme', 'light');
    $('theme').textContent = '🌙';
  } else {
    el.dataset.theme = 'dark'; localStorage.setItem('ib_theme', 'dark');
    $('theme').textContent = '☀️';
  }
});
// D2 字号（85%~125%，存本地）
function applyFz(v){
  v = Math.min(125, Math.max(85, v));
  document.body.style.fontSize = v + '%';
  localStorage.setItem('ib_fz', v);
}
applyFz(+(localStorage.getItem('ib_fz') || 100));
$('fzp').addEventListener('click', () => applyFz(+(localStorage.getItem('ib_fz') || 100) + 5));
$('fzm').addEventListener('click', () => applyFz(+(localStorage.getItem('ib_fz') || 100) - 5));
// C3 倒计时 chip（首页）设置/清除
document.addEventListener('click', e => {
  if (!e.target.closest('[data-setdl]')) return;
  if (e.shiftKey) { localStorage.removeItem('ib_deadline'); renderHome(); return; }
  let prev = null; try { prev = JSON.parse(localStorage.getItem('ib_deadline') || 'null'); } catch {}
  const label = prompt('目标名称（如：Momenta 一面）', (prev && prev.label) || '目标面试');
  if (!label) return;
  const date = prompt('目标日期（YYYY-MM-DD）', new Date(Date.now() + 30 * 864e5).toISOString().slice(0, 10));
  if (!date || !/^\d{4}-\d{2}-\d{2}$/.test(date)) { alert('日期格式应为 YYYY-MM-DD'); return; }
  localStorage.setItem('ib_deadline', JSON.stringify({label, date}));
  renderHome();
});
// E3 标签云点击 → 题库搜索
document.addEventListener('click', e => {
  const tc = e.target.closest('[data-tag]');
  if (!tc) return;
  showView('bank'); $('q').value = tc.dataset.tag; render();
});
// C4 公司冲刺包：下载该公司关联题清单（md，按优先级分组）
function sprintPack(coName){
  const coDef = (TARGETS.companies || []).find(c => c.name === coName);
  const kw = coName.toLowerCase();
  const hits = DATA.filter(q => {
    if (coDef && coHit(q, coDef)) return true;
    return (q.companies || []).some(c => (c || '').toLowerCase().includes(kw)) ||
           (q.appearances || []).some(a => a.split('·')[0].toLowerCase().includes(kw)) ||
           (q.tags || []).some(t => (t || '').toLowerCase().includes(kw));
  });
  if (!hits.length) { alert('「' + coName + '」在题库没有直接关联题'); return; }
  const lines = ['# ' + coName + ' 冲刺包', '',
    '> 生成于 ' + new Date().toLocaleDateString('zh-CN') + ' · 共 ' + hits.length + ' 题 · 来自题库公司视图「📦 冲刺包」', ''];
  ['P0', 'P1', 'P2'].forEach(p => {
    const grp = hits.filter(q => q.priority === p);
    if (!grp.length) return;
    lines.push('## ' + p + '（' + grp.length + ' 题）', '');
    grp.forEach(q => {
      lines.push('- **' + q.title + '**（' + q.id + ' · ' + q.moduleName + (q.sub ? ' · ' + q.sub : '') + '）');
      if (q.anchor) lines.push('  - 锚点：' + q.anchor);
      const apps = (q.appearances || []).filter(a => a.toLowerCase().includes(kw));
      if (apps.length) lines.push('  - 出现：' + apps.join('；'));
    });
    lines.push('');
  });
  const blob = new Blob([lines.join('\n')], {type: 'text/markdown'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = coName + '_冲刺包.md';
  a.click();
  URL.revokeObjectURL(a.href);
}
document.addEventListener('click', e => {
  const b = e.target.closest('[data-sprint]');
  if (b) sprintPack(b.dataset.sprint);
});
document.addEventListener('click', e => {
  const b = e.target.closest('[data-jpipe]');
  if (b) {
    const job = loadJobs()[+b.dataset.jpipe];
    if (job) setPipe(job, b.dataset.stage);
    return;
  }
  const f = e.target.closest('[data-pfilter]');
  if (f) {
    jobFilter.pipe = jobFilter.pipe === f.dataset.pfilter ? 'all' : f.dataset.pfilter;
    renderJobs();
  }
});

// ---- 岗位视图：收藏 + JD 技能匹配分析（规则版，JD → 题库缺口联动） ----
const LOCAL_JOBS_KEY = 'ib_jobs_v1';
function loadJobs(){
  let local = [];
  try { local = JSON.parse(localStorage.getItem(LOCAL_JOBS_KEY) || '[]'); } catch {}
  return JOBS_SEED.concat(local);
}
// 总部城市推定（companies/hq_city.json → HQ_CITY 常量）：岗位 city 缺失时的展示层兜底。
// 红线：city 是雷达岗位键成分，推定只进 UI，永不写回 jobs_radar.json（换键会导致疑似下线误报）。
function dispCity(job){
  const c = String((job && job.city) || '');
  if (c && c.indexOf('待核实') < 0 && c.trim()) return {c: c, inf: false};
  const hq = (HQ_CITY || {})[job && job.company];
  return hq ? {c: hq + '（推定）', inf: true} : {c: '待核实', inf: false};
}
// 手动核实标记（A3）：localStorage 本地覆盖「待核实」状态，只影响展示，不动采集数据
const VER_KEY = 'ib_verified_v1';
function loadVerified(){ try { return JSON.parse(localStorage.getItem(VER_KEY) || '{}'); } catch { return {}; } }
function jobVerified(job){ return loadVerified()[job && job.id] || 0; }
// 技能规则表：JD 关键词 → 题库模块。匹配分析的核心映射，随题库方向扩展
const SKILLS = [
  {name: 'C++', tier: 'core', kws: ['c++', 'c/c++', 'stl', '多线程', '内存管理', '智能指针', '模板', 'cmake', '编译', '链接', 'abi', '跨平台'], mods: ['cpp']},
  {name: 'Linux', tier: 'core', kws: ['linux', 'shell', 'gdb', 'makefile', '系统编程', '进程', 'epoll'], mods: ['cpp', 'hardware']},
  {name: '算法机考', tier: 'eng', kws: ['算法', '数据结构', '手撕', '机考', '编程题'], mods: ['algo']},
  {name: '模型部署', tier: 'core', kws: ['tensorrt', 'onnx', '推理', '部署', '量化', 'cuda', '边缘计算', '性能优化', 'fp16', 'int8'], mods: ['deploy']},
  {name: 'ROS2/中间件', tier: 'core', kws: ['ros2', 'ros', 'dds', '中间件', 'ethercat', 'can总线', '串口', '通信'], mods: ['ros2']},
  {name: '深度学习/感知', tier: 'domain', kws: ['pytorch', '目标检测', '分割', 'yolo', 'opencv', '感知', '融合', '深度学习', '视觉'], mods: ['cv_pytorch', 'imaging']},
  {name: 'Python', tier: 'eng', kws: ['python'], mods: ['python']},
  {name: '硬件/嵌入式', tier: 'core', kws: ['单片机', 'uart', 'spi', 'i2c', '嵌入式', 'fpga', 'mcu', 'rtos', '原理图'], mods: ['hardware']},
  {name: '机器人学', tier: 'domain', kws: ['运动学', '动力学', 'slam', '轨迹规划', '标定', '机械臂'], mods: ['robot']},
  {name: '数据库/缓存', tier: 'eng', kws: ['mysql', '数据库', 'sql', 'redis', '缓存', '索引', '事务', 'mvcc', '消息队列', 'kafka', 'rabbitmq'], mods: ['backend']},
  {name: '工业通信/现场总线', tier: 'eng', kws: ['profinet', 'mrp', 'plc', 'modbus', 'canopen', '现场总线', '工业以太网', 'opc ua'], mods: ['ros2', 'hardware']},
];
const TIER_LABEL = {core: '核心', eng: '工程', domain: '场景'};
const TARGET_FAMS = ['AI Infra', 'AI推理部署', '机器人软件/ROS2', 'C++ SDK/系统软件', 'VLM/VLA/视觉算法', '嵌入式/控制'];

// 取 JD 里第一处命中词的前后原文，作为「为什么判它命中」的证据
function jdSnippet(jd, kws){
  const t = jd || '';
  if (!t) return '';
  const low = t.toLowerCase();
  let best = -1, hit = '';
  kws.forEach(k => {
    const i = low.indexOf(k.toLowerCase());
    if (i >= 0 && (best < 0 || i < best)) { best = i; hit = k; }
  });
  if (best < 0) return '';
  const a = Math.max(0, best - 30), b = Math.min(t.length, best + hit.length + 42);
  return (a > 0 ? '…' : '') + t.slice(a, b).replace(/\s+/g, ' ').trim() + (b < t.length ? '…' : '');
}

// 只产出「命中事实」，不再算总分：无自评就是 null，不拿 50 分充数
function jobScore(job){
  const jd = job.jd || '';
  const text = (jd + ' ' + (job.skills || []).join(' ')).toLowerCase();
  const hits = [];
  SKILLS.forEach(s => {
    const kws = s.kws.filter(k => text.includes(k));
    if (!kws.length) return;
    const pool = [];
    s.mods.forEach(m => (MODQ[m] || []).forEach(q => pool.push(q)));
    const done = pool.filter(q => review[q.id]);
    const avg = done.length ? done.reduce((a, q) => a + review[q.id].g, 0) / done.length : null;
    hits.push({name: s.name, tier: s.tier, kws, mods: s.mods, snip: jdSnippet(jd, kws),
      pool: pool.length, done: done.length,
      cov: pool.length ? Math.round(done.length / pool.length * 100) : 0, avg});
  });
  return hits;
}

// 招聘资格：多字段独立判断；抽不到的字段一律「未说明」，不算符合
const USER_INFO = {grad: 2029, degree: '硕士'};
const USER_GRAD = USER_INFO.grad;          // 兼容旧引用

function eligibilityOf(job){
  const r = job.req || {};
  const gr = (r.grad_range && r.grad_range.length) ? r.grad_range
           : (job.grad_year ? [job.grad_year, job.grad_year] : null);
  const fields = [], bad = [], unknown = [];
  if (r.education){
    const needDoc = r.education.indexOf('博士') === 0;
    fields.push(['学历要求', r.education, needDoc ? 'bad' : 'ok']);
    if (needDoc) bad.push(`要求${r.education}（你是${USER_INFO.degree}）`);
  } else { fields.push(['学历要求', '未说明', 'unknown']); unknown.push('学历'); }
  if (gr){
    const ok = gr[0] <= USER_INFO.grad && USER_INFO.grad <= gr[1];
    const txt = gr[0] === gr[1] ? gr[0] + ' 届' : gr[0] + '–' + gr[1] + ' 届';
    fields.push(['毕业届别', txt, ok ? 'ok' : 'bad']);
    if (!ok) bad.push(`限 ${txt}（你是 ${USER_INFO.grad} 届）`);
  } else { fields.push(['毕业届别', '未说明', 'unknown']); unknown.push('届别'); }
  if (r.student_status){
    fields.push(['在校身份', r.student_status, r.student_status === '在校生' ? 'warn' : 'ok']);
    if (r.student_status === '在校生') unknown.push('在校/注册证明');
  } else { fields.push(['在校身份', '未说明', 'unknown']); unknown.push('在校身份'); }
  if (r.intern_duration){
    fields.push(['实习时长', '≥ ' + r.intern_duration + ' 个月', 'warn']);
    unknown.push('可投入时长');
  } else fields.push(['实习时长', '未说明', 'unknown']);
  if (r.weekly_days){
    fields.push(['每周到岗', r.weekly_days + ' 天', 'warn']);
    unknown.push('每周可到岗');
  } else fields.push(['每周到岗', '未说明', 'unknown']);

  if (bad.length) return {cls: 'lo', txt: '不符合', fields, bad, unknown};
  const keyUnknown = unknown.filter(x => x === '学历' || x === '届别');
  if (keyUnknown.length) return {cls: 'mid', txt: '资格未说明', fields, bad: [], unknown};
  if (unknown.length) return {cls: 'mid', txt: '待确认 ' + unknown.length + ' 项', fields, bad: [], unknown};
  return {cls: 'hi', txt: '条件齐备', fields, bad: [], unknown: []};
}

// 岗位适配度：相关度 / 知识覆盖 / 理论掌握 / 工程证据 / 招聘资格 —— 五个维度独立，不合成单一百分比
function jobMatch(job){
  var k = job.key || job.id || job.title || '';
  var sig = _jmV + '|' + (RADAR.updated || '') + '|' + (review ? Object.keys(review).length : 0);
  if (sig !== _jmSig) { _jmSig = sig; _jmMap = new Map(); }
  var hit = _jmMap.get(k);
  if (hit !== undefined) return hit;
  hit = _jobMatchRaw(job); _jmMap.set(k, hit); return hit;
}
var _jmV = 0, _jmSig = null, _jmMap = new Map();
function _jobMatchRaw(job){
  const hits = jobScore(job);
  const core = hits.filter(h => h.tier === 'core').length;
  const eng = hits.filter(h => h.tier === 'eng').length;
  const fams = (job.families || []).filter(f => TARGET_FAMS.indexOf(f) >= 0);
  let relevance;
  if (core >= 2) relevance = {lvl: '高相关', cls: 'hi', why: `命中 ${core} 项核心技能` + (fams.length ? '，方向属 ' + fams.join('/') : '')};
  else if (core === 1 && (eng >= 1 || fams.length)) relevance = {lvl: '中相关', cls: 'mid', why: `1 项核心 + ${eng} 项工程技能`};
  else if (core === 1) relevance = {lvl: '弱相关', cls: 'mid', why: '仅 1 项核心技能，工程侧证据少'};
  else if (eng >= 2) relevance = {lvl: '弱相关', cls: 'mid', why: '只命中工程技能，未命中核心技术栈'};
  else relevance = {lvl: '不相关', cls: 'lo', why: '未命中核心技术栈'};

  const cover = hits.length ? Math.round(hits.filter(h => h.pool > 0).length / hits.length * 100) : 0;
  const tested = hits.filter(h => h.avg != null);
  const mastery = tested.length
    ? {pct: Math.round(tested.reduce((a, h) => a + h.avg, 0) / tested.length / 4 * 100),
       txt: (tested.reduce((a, h) => a + h.avg, 0) / tested.length).toFixed(1)}
    : {pct: null, txt: '数据不足'};

  const evRows = hits.map(h => {
    const ps = (PROJD.projects || []).filter(p => (p.stack || []).indexOf(h.name) >= 0);
    const codeOk = ps.some(p => ['present', 'partial'].indexOf(((p.evidence || {}).code || {}).status) >= 0);
    return {name: h.name, projects: ps.map(p => p.name), codeOk};
  });
  const evidence = {rows: evRows, covered: evRows.filter(r => r.codeOk).length, total: hits.length};

  hits.forEach((h, i) => {
    const ev = evRows[i];
    if (ev.codeOk) h.state = ['项目证据', 'done'];
    else if (ev.projects.length) h.state = ['项目提到·证据待补', 'doing'];
    else if (h.done > 0) h.state = ['仅自测·无项目', 'doing'];
    else if (h.pool > 0) h.state = ['仅题库储备', 'todo'];
    else h.state = ['尚无证据', 'todo'];
    h.projects = ev.projects;
  });

  const gaps = [];
  hits.forEach(h => {
    if (!h.pool && !h.projects.length) gaps.push(`${h.name}：题库与项目都没有`);
    else if (h.avg != null && h.avg < 2.5) gaps.push(`${h.name}：自测均分 ${h.avg.toFixed(1)}，需重练`);
    else if (!h.projects.length) gaps.push(`${h.name}：缺项目证据`);
  });
  return {hits, relevance, cover, mastery, evidence, eligibility: eligibilityOf(job), gaps};
}
function masteryCls(m){ return m.pct == null ? 'mid' : m.pct >= 80 ? 'hi' : m.pct >= 60 ? 'mid' : 'lo'; }
let jobFilter = {scope: 'tech', rel: 'all', decide: 'all', pipe: 'all'};
let radarLimit = 18;
const DECIDE_ORDER = ['apply', 'watch', 'ref', 'no'];
const DECIDE_META = {
  apply: ['优先投递', '高相关 + 有证据或掌握≥3', 'hi'],
  watch: ['持续关注', '相关，但资格或证据待补', 'mid'],
  ref: ['仅供学习', '弱相关 / 不在五大目标方向', 'lo'],
  no: ['不符合', '届别/学历硬性冲突', 'lo'],
};

// 决策规则：资格先出局 → 相关度 → 证据/掌握。顺序固定，避免「总分高但根本不能投」
function decideOf(job, m){
  if (m.eligibility.cls === 'lo')
    return {k: 'no', label: '不符合', cls: 'lo', why: m.eligibility.bad[0] || '硬性条件不符'};
  const fams = (job.families || []).filter(f => TARGET_FAMS.indexOf(f) >= 0);
  const strong = m.relevance.lvl === '高相关' &&
    (m.evidence.covered >= 1 || (m.mastery.pct != null && m.mastery.pct >= 60));
  if (strong && fams.length)
    return {k: 'apply', label: '优先投递', cls: 'hi',
      why: '高相关 + ' + (m.evidence.covered ? `有 ${m.evidence.covered} 项工程证据` : `掌握 ${m.mastery.txt}/4`)};
  if (m.relevance.lvl === '高相关' || (m.relevance.lvl === '中相关' && fams.length))
    return {k: 'watch', label: '持续关注', cls: 'mid',
      why: m.eligibility.cls === 'mid' ? '资格待确认，先核实 JD' : '相关，但证据或掌握不足'};
  return {k: 'ref', label: '仅供学习', cls: 'lo', why: '弱相关或不在五大目标方向'};
}

// 五大岗位族：市场供给（雷达）vs 我的准备（题库覆盖/自评），按自评数量缓存
let famCache = {key: -1, rows: []};
function famStats(){
  const key = Object.keys(review).length;
  if (famCache.key === key) return famCache.rows;
  const jobs = (RADAR.jobs || []).filter(j => j.tech_relevant !== false);
  const rows = TARGET_FAMS.map(f => {
    const js = jobs.filter(j => (j.families || []).indexOf(f) >= 0);
    const ms = js.map(j => jobMatch(j));
    const high = ms.filter(m => m.relevance.lvl === '高相关').length;
    const cov = ms.length ? Math.round(ms.reduce((a, m) => a + m.cover, 0) / ms.length) : 0;
    const tested = ms.filter(m => m.mastery.pct != null);
    const mastery = tested.length
      ? (tested.reduce((a, m) => a + m.mastery.pct, 0) / tested.length / 25).toFixed(1) : null;
    return {f, n: js.length, high, cov, mastery};
  });
  famCache = {key, rows};
  return rows;
}

function renderJD(){
  var box = $('jd_list'); if (!box) return;
  var meta = $('jd_meta');
  var jobs = JDFEED.jobs || [];
  if (meta) meta.textContent = jobs.length ? (jobs.length + ' 个在招岗位 · ' + (JDFEED.updated || '').slice(0, 10)) : '等待数据…';
  if (!jobs.length) { box.innerHTML = '<div class="cempty">JD 库还没生成：跑 tools/jd_feed.py --scan</div>'; return; }
  var srcs = {}; jobs.forEach(function(j) { if (j.s) srcs[j.s] = 1; });
  var sel = $('jd_src');
  if (sel && sel.options.length === 1) {
    Object.keys(srcs).forEach(function(k) {
      var o = document.createElement('option'); o.value = k; o.textContent = k; sel.appendChild(o);
    });
  }
  var kw = (($('jd_q') && $('jd_q').value) || '').trim().toLowerCase();
  var fams = {}; jobs.forEach(function(j) { if (j.f) fams[j.f] = (fams[j.f] || 0) + 1; });
  var famSel = $('jd_fam');
  if (famSel && famSel.options.length === 1) {
    Object.keys(fams).sort(function(a, b) { return fams[b] - fams[a]; }).forEach(function(k) {
      var o = document.createElement('option'); o.value = k; o.textContent = k + '（' + fams[k] + '）'; famSel.appendChild(o);
    });
  }
  var src = (sel && sel.value) || 'all';
  var fam = (famSel && famSel.value) || 'all';
  var tierSel2 = $('jd_tier');
  var tier = (tierSel2 && tierSel2.value) || 'all';
  var tMap = tierMap();
  var hit = jobs.filter(function(j) {
    if (src !== 'all' && j.s !== src) return false;
    if (fam !== 'all' && j.f !== fam) return false;
    if (tier !== 'all' && (tMap[coKey(j.c)] || '?') !== tier) return false;
    if (!kw) return true;
    return (j.c + ' ' + j.t + ' ' + j.ci).toLowerCase().indexOf(kw) >= 0;
  });
  var byCo = {};
  hit.forEach(function(j) { (byCo[j.c] = byCo[j.c] || []).push(j); });
  var names = Object.keys(byCo).sort(function(a, b) { return byCo[b].length - byCo[a].length; });
  box.innerHTML = names.map(function(co) {
    var list = byCo[co];
    return '<details class="jco' + (names.length <= 6 ? '" open="' : '') + '"><summary>' + esc(co) +
      ' <span class="rnum">' + list.length + '</span></summary><div class="jbody">' +
      list.slice(0, 60).map(function(j) {
        return '<div class="jdrow"><span class="jt">' + esc(j.t) + '</span>' +
          (j.ci ? '<span class="jc">' + esc(j.ci) + '</span>' : '') +
          (j.u ? ' <a href="' + esc(j.u) + '" target="_blank" rel="noopener">去看原文 ↗</a>' : '') +
          ' <a class="jz" href="https://www.zhipin.com/web/geek/job?query=' + encodeURIComponent(j.c + ' ' + j.t) + '" target="_blank" rel="noopener">BOSS↗</a>' +
          '<button class="mini" data-jdsave="' + esc(j.c + '|' + j.t) + '">' + (jdSaved(j) ? '✓ 已收藏' : '⭐ 收藏') + '</button></div>';
      }).join('') + (list.length > 60 ? '<div class="cnote">还有 ' + (list.length - 60) + ' 条，用搜索缩小</div>' : '') +
      '</div></details>';
  }).join('');
}
function jdSaved(j){
  var id = 'jd_' + j.c + '|' + j.t;
  try {
    var local = JSON.parse(localStorage.getItem(LOCAL_JOBS_KEY) || '[]');
    return local.some(function(x) { return x.id === id; });
  } catch (e) { return false; }
}
function saveJD(j){
  var id = 'jd_' + j.c + '|' + j.t;
  var local = [];
  try { local = JSON.parse(localStorage.getItem(LOCAL_JOBS_KEY) || '[]'); } catch (e) {}
  if (local.some(function(x) { return x.id === id; })) return;
  local.push({id: id, key: id, company: j.c, title: j.t, city: j.ci || '', url: j.u || '',
              links: j.u ? [j.u] : [], families: j.f ? [j.f] : [], family: j.f || '',
              status: '待核实', src: 'local', source: j.s || ''});
  localStorage.setItem(LOCAL_JOBS_KEY, JSON.stringify(local));
  renderJD(); renderJobs();
}
function renderDecide(){
  const jobs = loadJobs();
  const cnt = {apply: 0, watch: 0, ref: 0, no: 0};
  jobs.forEach(j => { cnt[decideOf(j, jobMatch(j)).k] += 1; });
  $('decide_cards').innerHTML = DECIDE_ORDER.map(k =>
    `<div class="scard ${jobFilter.decide === k ? 'on' : ''}" data-decide="${k}" title="${DECIDE_META[k][1]}">
      <b>${cnt[k]}</b><small>${DECIDE_META[k][0]}</small><em>${DECIDE_META[k][1]}</em></div>`).join('');
  const cntPipe = pipeCounts(jobs);
  const visited = PIPE_STAGES.reduce((a, s) => a + cntPipe[s.k], 0);
  $('decide_pipe').innerHTML = PIPE_STAGES.map((s, i) =>
    (i ? '<span class="arw">→</span>' : '') +
    `<span class="ps ${jobFilter.pipe === s.k ? 'on' : ''}" data-pfilter="${s.k}"
       title="只显示${s.label}的岗位（再点取消）"><b>${cntPipe[s.k]}</b> ${s.label}</span>`).join('')
    + `<span class="pmeta">已进入流程 ${visited} 岗 · 点击阶段筛下方列表</span>`;
  $('decide_meta').textContent = `已收藏 ${jobs.length} 岗 · 已投 ${visited} · Offer ${cntPipe.offer}`;
  clearTimeout(_famT);
  _famT = setTimeout(function(){ if (!$('decide_fams')) return;
  const rows = famStats();
  const total = rows.reduce((a, r) => a + r.n, 0) || 1;
  $('decide_fams').innerHTML = `<div class="rsec">${TARGET_FAMS.length} 个目标岗位族 · 市场供给 vs 我的准备（雷达 ${(RADAR.jobs || []).filter(j => j.tech_relevant !== false).length} 个技术岗）</div>
    <table class="rtable"><thead><tr>
      <th>岗位族</th><th>在招</th><th>高相关</th><th>我的知识覆盖</th><th>我的掌握</th><th>判断</th>
    </tr></thead><tbody>` + rows.map(r => {
      const share = Math.round(r.n / total * 100);
      const advice = r.mastery == null ? '还没自测，覆盖再高也不算会'
        : (Number(r.mastery) < 2.5 ? '掌握偏低，优先补'
          : (r.high >= 30 ? '供给多且能对上，主投' : '能对上，但岗位偏少'));
      return `<tr><td><b>${esc(r.f)}</b></td>
        <td class="rnum">${r.n} <small>(${share}%)</small></td>
        <td class="rnum">${r.high}</td>
        <td><span class="rbar2"><i style="width:${r.cov}%"></i></span> <span class="rnum">${r.cov}%</span></td>
        <td>${r.mastery == null ? '<span class="muted">数据不足</span>' : r.mastery + '/4'}</td>
        <td>${advice}</td></tr>`;
    }).join('') + `</tbody></table>`;

  }, 60);
}
var _famT = 0;

function renderJobs(){
  paintOvBar();
  renderDecide();
  const all = loadJobs();
  const jobs = all.filter(j => {
    if (jobFilter.decide !== 'all' && decideOf(j, jobMatch(j)).k !== jobFilter.decide) return false;
    if (jobFilter.pipe !== 'all' && pipeOf(j) !== jobFilter.pipe) return false;
    if (jobFilter.rel === 'all') return true;
    const m = jobMatch(j);
    if (jobFilter.rel === 'high') return m.relevance.lvl === '高相关';
    if (jobFilter.rel === 'gap') return m.gaps.length > 0 || m.eligibility.cls === 'lo';
    return true;
  });
  $('job_meta').textContent = `${jobs.length} / ${all.length} 岗` +
    (jobFilter.rel !== 'all' ? ` ｜ 筛选：${jobFilter.rel === 'high' ? '高相关' : '有缺口/资格不符'}` : '');

  $('joblist').innerHTML = jobs.length ? jobs.map((job) => {
    const m = jobMatch(job), el = m.eligibility, rel = m.relevance, isLocal = job.src === 'local';
    const idx = all.indexOf(job);
    const rows = m.hits.map((h, hi) => `<tr>
      <td><b>${esc(h.name)}</b><small>${TIER_LABEL[h.tier] ? ' · ' + TIER_LABEL[h.tier] : ''}</small></td>
      <td class="jdsnip">${h.snip ? `<span title="${esc(h.kws.join('、'))}">${esc(h.snip)}</span>`
        : `<span class="muted">JD 无原文，仅按技能标签命中（${esc(h.kws.slice(0, 3).join('、'))}）</span>`}</td>
      <td>${h.projects.length ? esc(h.projects.join('、')) : '—'}</td>
      <td><span class="tstat ${h.state[1]}">${h.state[0]}</span></td>
      <td class="rnum">${h.done} / ${h.pool}</td>
      <td><span class="rscore ${h.avg == null ? '' : h.avg >= 3.3 ? 'hi' : h.avg >= 2.5 ? 'mid' : 'lo'}">${h.avg == null ? '未自测' : h.avg.toFixed(1)}</span></td>
      <td><button class="mini" data-jtrain="${hi}">训练</button></td>
    </tr>`).join('');
    const elChips = el.fields.map(([k, v, st]) =>
      `<span class="elc ${st}" title="${st === 'unknown' ? 'JD 未写，不能默认符合' : ''}">${esc(k)} <b>${esc(v)}</b></span>`).join('');
    return `<article class="q jcard" data-ji="${idx}">
      <div class="qh">
        <span class="pid">${esc(job.company)}</span>
        ${job.src === 'job_profiles' ? '<span class="tag warn" title="参考岗：由 JD 档案合成（gen_jobs.py），供训练与缺口分析，不是真实在招岗位">参考岗</span>' : ''}
        <span class="tag dtag ${decideOf(job, m).cls}" title="${esc(decideOf(job, m).why)}">🎯 ${esc(decideOf(job, m).label)}</span>
        <span class="rscore ${rel.cls}" title="${esc(rel.why)}">相关度 ${esc(rel.lvl)}</span>
        <span class="rscore ${m.cover >= 60 ? 'hi' : m.cover >= 30 ? 'mid' : 'lo'}" title="知识覆盖：命中技能里题库有对应题目的比例，只代表「有资料」">知识覆盖 ${m.cover}%</span>
        <span class="rscore ${masteryCls(m.mastery)}" title="理论掌握：自评均值，仅统计已自测技能；无数据如实显示「数据不足」">掌握 ${esc(m.mastery.txt)}</span>
        <span class="rscore ${m.evidence.total && m.evidence.covered / m.evidence.total >= 0.5 ? 'hi' : 'mid'}" title="工程证据：命中技能中，有项目档案（含代码证据）覆盖的项数">工程证据 ${m.evidence.covered}/${m.evidence.total}</span>
        <span class="rscore ${el.cls}" title="${esc(el.fields.map(f => f[0] + ':' + f[1]).join(' ｜ '))}">资格 ${esc(el.txt)}</span>
        <div class="qt">${esc(job.title)}</div>
        ${(() => { const dc = dispCity(job);
          return dc.inf
            ? `<span class="tag" title="按公司总部城市推定（HQ_CITY），非雇主声明">${esc(dc.c)}</span>`
            : `<span class="tag">${esc(dc.c)}</span>`; })()}
        <span class="tag">${esc(job.type || '')}</span>
        ${job.family_conf === 'low' ? '<span class="tag warn" title="未归入目标岗位族（含 AI Infra），需人工复核">岗位族待复核</span>' : ''}
        ${jobVerified(job)
          ? `<span class="tag ok" title="手动标记已核实 ${new Date(jobVerified(job)).toLocaleDateString('zh-CN')}（本地标记）">✓ 已核实</span>`
          : `<span class="tag" title="招聘状态（采集/核实后更新）">${esc(job.status || '待核实')}</span>`}
        ${job.id ? `<button class="mini" data-jverify="${esc(job.id)}" title="${jobVerified(job) ? '清除已核实标记' : '核实过这个岗位（如官网看过）？点一下标记（本地生效）'}">✓</button>` : ''}
        ${(job.links || []).length && safeUrl(job.links[0]) ? `<a class="tag jlink" href="${esc(safeUrl(job.links[0]))}" target="_blank" rel="noopener">JD 原文 ↗</a>` : ''}
        ${isLocal ? `<button class="wrongmark" data-jdel="${esc(job.id)}" title="删除本地岗位">删除</button>` : ''}
      </div>
      <div class="jbody" style="display:none">
        <div class="qmeta" style="margin-top:0"><span><b>投递进度：</b>${
          PIPE_STAGES.map(st => `<button class="mini pstage ${pipeOf(job) === st.k ? 'on' : ''}"
            data-jpipe="${idx}" data-stage="${st.k}">${st.label}</button>`).join(' ')
        }${pipeOf(job) ? ` <button class="mini" data-jpipe="${idx}" data-stage="">清除</button>` : ''}
        ${(() => { const ev = pipeEvents(job); return ev.length
          ? `<span class="muted">${esc(ev.map(e => e.d + ' ' + (PIPE_LABEL[e.s] || e.s)).slice(-2).join(' ｜ '))}</span>` : ''; })()}</span></div>
        <div class="qmeta" style="margin-top:0"><span><b>相关度依据：</b>${esc(rel.why)}</span></div>
        ${m.hits.length
          ? `<table class="rtable"><thead><tr>
              <th>技能要求</th><th>JD 原文依据</th><th>项目证据</th><th>证据状态</th>
              <th>题库（自测/总数）</th><th>掌握</th><th></th>
            </tr></thead><tbody>${rows}</tbody></table>
            <div class="qmeta"><span><b>缺口：</b>${m.gaps.length ? esc(m.gaps.slice(0, 4).join('；')) : '无结构性缺口（仍需按 JD 原文复核）'}</span></div>`
          : `<div class="hempty" style="padding:6px 0 2px">JD 未命中内置技能表（C++/Linux/模型部署/ROS2/感知/嵌入式/机器人学/工业通信…），先人工判断；粘贴完整 JD 原文能提高命中率。</div>`}
        <div class="qmeta"><span><b>招聘资格：</b>${elChips}</span></div>
        ${el.bad.length ? `<div class="qmeta"><span class="lo">硬性不符：${esc(el.bad.join('；'))}</span></div>` : ''}
        ${el.unknown.length ? `<div class="qmeta"><span class="muted">待你确认：${esc(el.unknown.join('、'))}</span></div>` : ''}
        ${job.jd ? `<div class="qmeta"><span title="${esc(job.jd)}">JD 摘要：${esc(job.jd.slice(0, 130))}${job.jd.length > 130 ? '…' : ''}</span></div>` : ''}
        ${m.hits.length ? jdResumeHTML(job, m) : ''}
      </div>
    </article>`;
  }).join('') : '<div class="hempty">当前筛选下没有岗位。放宽「适配」筛选试试。</div>';
}

$('joblist').addEventListener('input', e => {
  const t = e.target.closest('[data-cv]'); if (!t) return;
  localStorage.setItem(t.dataset.cv, t.value); t.dataset.dirty = '1';
});
$('joblist').addEventListener('focusout', e => {
  const t = e.target.closest ? e.target.closest('[data-cv]') : null;
  if (t && t.dataset.dirty) { delete t.dataset.dirty; renderJobs(); }
});

$('decide_cards').addEventListener('click', e => {
  const c = e.target.closest('[data-decide]'); if (!c) return;
  jobFilter.decide = jobFilter.decide === c.dataset.decide ? 'all' : c.dataset.decide;
  renderJobs();
  const el = $('joblist'); if (el) el.scrollIntoView({behavior: 'smooth', block: 'start'});
});

$('jobfilter').addEventListener('click', e => {
  const ch = e.target.closest('.chip'); if (!ch) return;
  jobFilter[ch.dataset.jf] = ch.dataset.v;
  document.querySelectorAll(`#jobfilter .chip[data-jf="${ch.dataset.jf}"]`)
    .forEach(x => x.classList.toggle('on', x === ch));
  renderJobs();
  renderRadar();
});

$('joblist').addEventListener('click', e => {
  if (e.target.closest('a')) return;               // 链接不触发展开
  const vf = e.target.closest('[data-jverify]');
  if (vf) {
    const m = loadVerified();
    if (m[vf.dataset.jverify]) delete m[vf.dataset.jverify];
    else m[vf.dataset.jverify] = Date.now();
    localStorage.setItem(VER_KEY, JSON.stringify(m));
    renderJobs(); return;
  }
  const del = e.target.closest('[data-jdel]');
  if (del) {
    if (!confirm('删除这个本地岗位？')) return;
    const local = JSON.parse(localStorage.getItem(LOCAL_JOBS_KEY) || '[]')
      .filter(j => j.id !== del.dataset.jdel);
    localStorage.setItem(LOCAL_JOBS_KEY, JSON.stringify(local));
    renderJobs(); return;
  }
  const tr = e.target.closest('[data-jtrain]');
  if (tr) {
    const job = loadJobs()[+tr.closest('.jcard').dataset.ji];
    const h = jobMatch(job).hits[+tr.dataset.jtrain];
    if (h && h.mods) {
      $('mod').value = h.mods[0]; refreshSubs();
      showView('bank'); window.scrollTo(0, 0); render();
    }
    return;
  }
  const head = e.target.closest('.qh');
  if (head) {
    const jb = head.parentElement.querySelector('.jbody');
    jb.style.display = jb.style.display === 'none' ? 'block' : 'none';
  }
});

$('j_save').addEventListener('click', () => {
  const co = $('j_co').value.trim(), ti = $('j_ti').value.trim();
  if (!co || !ti) { alert('公司与岗位名称必填'); return; }
  const local = JSON.parse(localStorage.getItem(LOCAL_JOBS_KEY) || '[]');
  local.push({
    id: 'local_' + Date.now(),
    company: co, title: ti,
    city: $('j_city').value.trim() || '待核实',
    type: $('j_ty').value, status: '待核实',
    jd: $('j_jd').value.trim(),
    links: $('j_url').value.trim() ? [$('j_url').value.trim()] : [],
    skills: [], src: 'local',
    found: new Date().toISOString().slice(0, 10),
  });
  localStorage.setItem(LOCAL_JOBS_KEY, JSON.stringify(local));
  ['j_co', 'j_ti', 'j_city', 'j_url', 'j_jd'].forEach(id => $(id).value = '');
  $('jobform').open = false;
  renderJobs(); renderRadar();
});

// ---- 岗位雷达：自动发现的新岗位 → 收藏转正 / 忽略（V2.2 紧凑公司折叠 + 五维筛选）----
const DISMISS_KEY = 'ib_jobs_dismiss_v1';
function loadDismiss(){
  try { return new Set(JSON.parse(localStorage.getItem(DISMISS_KEY) || '[]')); }
  catch { return new Set(); }
}
let radarFilter = {q: '', fam: 'all', city: 'all', batch: 'all', st: 'all', tier: 'all'};
let radarOptsReady = false;
function coKey(name){ return 'ib_co_open'; }
function coPickRadar(){
  const jobs = allRadarJobs(), dis = loadDismiss();
  const have = new Set(loadJobs().map(j => j.key).filter(Boolean));
  const f = radarFilter, q = (f.q || '').toLowerCase();
  return jobs.filter(j => {
    const dish = dis.has(j.key), hv = have.has(j.key);
    if (f.st === 'open' && j.status !== 'open') return false;
    if (f.st === 'suspect' && j.status !== 'suspect') return false;
    if (f.st === 'todo' && (dish || hv)) return false;
    if (f.st === 'saved' && !hv) return false;
    if (f.st === 'dismissed' && !dish) return false;
    if (f.st === 'new' && !isNewJob(j)) return false;
    if (f.fam !== 'all' && (j.families || []).indexOf(f.fam) < 0) return false;
    if (f.city !== 'all' && dispCity(j).c !== f.city) return false;
    if (f.batch !== 'all' && (j.batch || '未标注') !== f.batch) return false;
    if (f.tier !== 'all' && (tierMap()[coKey(j.company)] || '?') !== f.tier) return false;
    if (q) {
      const hay = (j.company + ' ' + j.title + ' ' + (j.families || []).join(' ') + ' ' + (j.duty || '')).toLowerCase();
      if (hay.indexOf(q) < 0) return false;
    }
    return true;
  });
}
function coPickJD(){
  const f = radarFilter, q = (f.q || '').toLowerCase();
  return (JDFEED.jobs || []).filter(j => {
    if (f.fam !== 'all' && j.f !== f.fam) return false;
    if (f.city !== 'all' && (j.ci || '') !== f.city) return false;
    if (q) {
      const hay = (j.c + ' ' + j.t + ' ' + (j.f || '')).toLowerCase();
      if (hay.indexOf(q) < 0) return false;
    }
    return true;
  });
}
var coFilter = {q: '', tier: 'all'};
function paintOvBar(){
  const bar = $('ov_bar'); if (!bar) return;
  const jobs = allRadarJobs();
  const tM = tierMap();
  const openJ = jobs.filter(j => (j.status || 'open') === 'open');
  const aOpen = openJ.filter(j => (tM[coKey(j.company)] || '—') === 'A').length;
  const nw = openJ.filter(isNewJob).length;
  const jd = (window.__JDFEED__ && JDFEED.jobs) ? JDFEED.jobs.length : 0;
  const jdCo = (window.__JDFEED__ && JDFEED.jobs) ? new Set(JDFEED.jobs.map(j => j.c)).size : 0;
  const saved = loadJobs().length;
  let pipeN = 0; try { pipeN = jobs.filter(j => !!pipeOf(j)).length; } catch (e) {}
  bar.innerHTML =
    '<span class="oseg" data-obar="radar">📡 雷达总量 <b>' + jobs.length + '</b></span>' +
    '<span class="oseg" data-obar="radar">A 类在招 <b>' + aOpen + '</b></span>' +
    '<span class="oseg" data-obar="radar">本周新增 <b>' + nw + '</b></span>' +
    '<span class="oseg" data-obar="jd">🏢 JD 库 <b>' + jd + '</b> 条 · 覆盖 <b>' + jdCo + '</b> 家（按 JD 去重）</span>' +
    '<span class="oseg" data-obar="decide">⭐ 收藏 <b>' + saved + '</b></span>' +
    '<span class="oseg" data-obar="decide">📮 在流程 <b>' + pipeN + '</b></span>';
}
document.addEventListener('click', function (e) {
  const a = e.target.closest('.coact a'); if (!a) return;
  e.stopPropagation();
});
document.addEventListener('click', function (e) {
  const seg = e.target.closest('[data-obar]'); if (!seg) return;
  const t = seg.dataset.obar;
  if (t === 'radar') { const b = document.querySelector('#ov_tabs [data-ov=radar]'); if (b) b.click(); }
  else if (t === 'jd') { const d = $('jdbox'); if (d) { d.open = true; d.scrollIntoView({behavior:'smooth', block:'start'}); } }
  else if (t === 'decide') { const d = $('decidebox'); if (d) { d.open = true; d.scrollIntoView({behavior:'smooth', block:'start'}); } }
});
function renderCo(){
  const box = $('ov_co'); if (!box) return;
  const meta = $('ov_tip');
  const rJobs = coPickRadar(), jJobs = coPickJD();
  const co = {};
  rJobs.forEach(j => { (co[j.company] = co[j.company] || {r: [], j: []}).r.push(j); });
  jJobs.forEach(j => { (co[j.c] = co[j.c] || {r: [], j: []}).j.push(j); });
  const tierM = tierMap();
  const qco = (coFilter.q || '').trim().toLowerCase();
  let names = Object.keys(co).sort((a, b) => (co[b].r.length + co[b].j.length) - (co[a].r.length + co[a].j.length) || a.localeCompare(b, 'zh'));
  names = names.filter(name => {
    if (coFilter.tier !== 'all' && (tierM[coKey(name)] || '—') !== coFilter.tier) return false;
    if (!qco) return true;
    const g = co[name] || {r: [], j: []};
    const hay = (name + ' ' + g.r.map(j => j.title).join(' ') + ' ' + g.j.map(j => j.t).join(' ')).toLowerCase();
    return hay.indexOf(qco) >= 0;
  });
  const tierCnt = {all: Object.keys(co).length};
  Object.keys(co).forEach(nm => { const t = tierM[coKey(nm)] || '—'; tierCnt[t] = (tierCnt[t] || 0) + 1; });
  const bar = '<div class="cofilter">' +
    '<input id="co_q" placeholder="公司 / 岗位关键词" value="' + esc(coFilter.q) + '">' +
    '<select id="co_tier"><option value="all">全部等级（' + tierCnt.all + '）</option>' +
    ['A', 'B', 'C', '—'].filter(t => tierCnt[t]).map(t => '<option value="' + t + '"' + (coFilter.tier === t ? ' selected' : '') + '>' + (t === '—' ? '未定级' : t + ' 类') + '（' + tierCnt[t] + '）</option>').join('') +
    '</select></div>';
  if (meta) meta.textContent = `${rJobs.length} 个雷达岗位 + ${jJobs.length} 条 JD，覆盖 ${names.length} 家公司；点公司看两边的岗位。`;
  const have = new Set(loadJobs().map(j => j.key).filter(Boolean));
  const savedCo = (function(){ try { return JSON.parse(localStorage.getItem('ib_co_open_v1') || '{}'); } catch (e) { return {}; } })();
  const CO_ENTRY = new Map();
  allCompanies().forEach(x => CO_ENTRY.set(coKey(x.name), x));
  const coLinks = (name) => {
    const e = CO_ENTRY.get(coKey(name)) || null;
    const c = e && (e.pool || []).find(x => (x.career_url || '').trim());
    const url = c ? safeUrl(c.career_url) : '';
    const boss = 'https://www.zhipin.com/web/geek/job?query=' + encodeURIComponent(name);
    return (url ? `<a class="tag jlink" href="${esc(url)}" target="_blank" rel="noopener">官网 ↗</a>` : '') +
           `<a class="tag jlink" href="${esc(boss)}" target="_blank" rel="noopener">BOSS↗</a>`;
  };
  const rowsHtml = (list, dis) => list.slice(0, 40).map(j => {
    const h = handleOf(j, dis, have);
    const link = (j.links || []).length && safeUrl(j.links[0])
      ? `<a class="tag jlink" href="${esc(safeUrl(j.links[0]))}" target="_blank" rel="noopener">原文 ↗</a>` : '';
    return `<div class="jjrow"><span class="jh"><b>${esc(j.title)}</b>${isNewJob(j) ? '<span class="rnew">NEW</span>' : ''}
      <span class="rnum">${esc(dispCity(j).c)} ｜ ${esc((j.families || []).join('/'))}</span>
      <span class="tstat ${h[1]}">${h[0]}</span>${link}</span>
      <button class="mini" data-rcollect="${esc(j.key)}">${h[1] === 'hs-save' ? '⭐ 收藏' : h[0]}</button></div>`;
  }).join('');
  const jdHtml = (list) => list.slice(0, 40).map(j => `<div class="jjrow"><span class="jh"><b>${esc(j.t)}</b>
      <span class="rnum">${esc(j.ci || '')} ｜ ${esc(j.f || '')}</span>
      ${j.u ? `<a class="tag jlink" href="${esc(safeUrl(j.u))}" target="_blank" rel="noopener">原文 ↗</a>` : ''}</span>
      <button class="mini" data-cosave="${esc(j.c)}|${esc(j.t)}|${esc(j.ci || '')}|${esc(j.u || '')}">⭐ 收藏</button></div>`).join('');
  box.innerHTML = bar + (names.length ? names.map((name, i) => {
    const g = co[name];
    const open = savedCo[name] !== false && i < 3 ? ' open' : '';
    const t = tierM[coKey(name)] || '—';
    return `<details class="cshell jco"${open}><summary><b>${esc(name)}</b>${t !== '—' ? `<span class="tierb">${esc(t)}</span>` : ''}
      <span class="rnum">雷达 ${g.r.length} ｜ JD ${g.j.length}</span>
      <span class="coact">${coLinks(name)}</span></summary>
      <div class="cbody">${g.r.length ? `<div class="cosub">📡 雷达发现</div>${rowsHtml(g.r, loadDismiss())}` : ''}
      ${g.j.length ? `<div class="cosub">🏢 官网 JD</div>${jdHtml(g.j)}` : ''}</div></details>`;
  }).join('') : '<div class="cempty">当前筛选下没有公司</div>');
}
document.addEventListener('input', function (e) {
  if (e.target && e.target.id === 'co_q') {
    if (e.isComposing) return;
    var v = e.target.value; clearTimeout(window.__coT);
    window.__coT = setTimeout(function(){ coFilter.q = v; renderCo(); var el = $('co_q'); if (el) { el.focus(); el.selectionStart = el.value.length; } }, 180);
  }
});
document.addEventListener('change', function (e) {
  if (e.target && e.target.id === 'co_tier') { coFilter.tier = e.target.value; renderCo(); var sel = document.getElementById('co_tier'); if (sel) sel.focus(); }
});
document.addEventListener('click', function (e) {
  var cs = e.target.closest('[data-cosave]');
  if (!cs) return;
  var parts = cs.dataset.cosave.split('|');
  var c = parts[0] || '', t = parts[1] || '', ci = parts[2] || '', u = parts[3] || '';
  var id = 'jd_' + c + '|' + t;
  var local = [];
  try { local = JSON.parse(localStorage.getItem(LOCAL_JOBS_KEY) || '[]'); } catch (err) {}
  if (!local.some(function (x) { return x.id === id; })) {
    local.push({id: id, key: id, company: c, title: t, city: ci, url: u, links: u ? [u] : [], families: [], family: '', status: '待核实', src: 'local'});
    lsSet(LOCAL_JOBS_KEY, local);
  }
  cs.textContent = '✓ 已收藏'; cs.disabled = true;
  renderJobs();
});
function radarOptions(jobs){
  if (radarOptsReady) return;
  radarOptsReady = true;
  const fams = {}, cities = {}, batches = {};
  jobs.forEach(j => {
    (j.families || []).forEach(f => fams[f] = (fams[f] || 0) + 1);
    const c = dispCity(j).c; cities[c] = (cities[c] || 0) + 1;
    const b = j.batch || '未标注'; batches[b] = (batches[b] || 0) + 1;
  });
  const fill = (id, obj, allLabel) => {
    const sel = $(id); if (!sel) return;
    sel.innerHTML = `<option value="all">${allLabel}</option>` +
      Object.keys(obj).sort((a, b) => obj[b] - obj[a] || a.localeCompare(b, 'zh'))
        .map(k => `<option value="${esc(k)}">${esc(k)}（${obj[k]}）</option>`).join('');
  };
  fill('ov_fam', fams, '全部岗位族');
  fill('ov_city', cities, '全部城市');
  fill('ov_batch', batches, '全部批次');
}
function jdCountOf(co){
  var n = 0; (JDFEED.jobs || []).forEach(function(j) { if (j.c === co) n++; });
  return n;
}
var CO_TIER = null;
function tierMap(){
  if (CO_TIER) return CO_TIER;
  CO_TIER = {};
  allCompanies().forEach(e => { CO_TIER[e.name] = String(e.tier || '').toUpperCase() || '?'; });
  return CO_TIER;
}
function radarSnapDay(){ return String((RADAR && RADAR.updated) || '').slice(0, 10); }
function radarNewN(){ const d = radarSnapDay(); const all = (RADAR && RADAR.jobs) || []; return d ? all.filter(j => String(j.first_seen || '').slice(0, 10) === d).length : 0; }
function radarWeekN(){
  const d = radarSnapDay(); if (!d) return 0;
  const t = Date.parse(d + 'T00:00:00') - 6 * 864e5, u = Date.parse(d + 'T00:00:00');
  const all = (RADAR && RADAR.jobs) || [];
  return all.filter(j => { const f = Date.parse(String(j.first_seen || '').slice(0, 10) + 'T00:00:00'); return isFinite(f) && f >= t && f <= u; }).length;
}
function radarSnapAge(){
  const d = radarSnapDay(); if (!d) return null;
  const today = new Date(); const t0 = Date.parse(today.getFullYear() + '-' + String(today.getMonth()+1).padStart(2,'0') + '-' + String(today.getDate()).padStart(2,'0') + 'T00:00:00');
  const t1 = Date.parse(d + 'T00:00:00'); return isFinite(t1) ? Math.round((t0 - t1) / 864e5) : null;
}
function isNewJob(j){
  const d = radarSnapDay(); if (!d) return false;
  const t = Date.parse(d + 'T00:00:00') - 6 * 864e5, u = Date.parse(d + 'T00:00:00');
  const f = Date.parse(String(j.first_seen || '').slice(0, 10) + 'T00:00:00');
  return isFinite(f) && f >= t && f <= u;
}
function radarRows(){
  const jobs = allRadarJobs(), dis = loadDismiss();
  const have = new Set(loadJobs().map(j => j.key).filter(Boolean));
  const f = radarFilter, q = (f.q || '').toLowerCase();
  const TM0 = tierMap();
  return jobs.filter(j => {
    const dish = dis.has(j.key), hv = have.has(j.key);
    if (f.st === 'open' && j.status !== 'open') return false;
    if (f.st === 'suspect' && j.status !== 'suspect') return false;
    if (f.st === 'todo' && (dish || hv)) return false;
    if (f.st === 'saved' && !hv) return false;
    if (f.st === 'dismissed' && !dish) return false;
    if (f.st === 'new' && !isNewJob(j)) return false;
    if (f.fam !== 'all' && (j.families || []).indexOf(f.fam) < 0) return false;
    if (f.city !== 'all' && dispCity(j).c !== f.city) return false;
    if (f.batch !== 'all' && (j.batch || '未标注') !== f.batch) return false;
    if (f.tier !== 'all' && (TM0[coKey(j.company)] || '?') !== f.tier) return false;
    if (q) {
      const hay = (j.company + ' ' + j.title + ' ' + (j.families || []).join(' ') + ' '
        + (j.duty || '') + ' ' + (j.require || '') + ' ' + (j.jd || '')).toLowerCase();
      if (hay.indexOf(q) < 0) return false;
    }
    return true;
  }).sort((a, b) => {
    const tm = tierMap();
    const r = tierRank(tm[coKey(a.company)] || '?') - tierRank(tm[coKey(b.company)] || '?');
    if (r) return r;
    const sa = a.status === 'open' ? 0 : 1, sb = b.status === 'open' ? 0 : 1;
    if (sa !== sb) return sa - sb;
    return String(b.first_seen || '').localeCompare(String(a.first_seen || ''));
  });
}
function renderRadar(){
  const jobs = allRadarJobs(), dis = loadDismiss();
  const have = new Set(loadJobs().map(j => j.key).filter(Boolean));
  radarOptions(jobs);
  const rows = radarRows();
  const shown = rows.slice(0, radarLimit);
  const groups = {};
  shown.forEach(j => (groups[j.company] = groups[j.company] || []).push(j));
  const todoN = rows.filter(j => !dis.has(j.key) && !have.has(j.key)).length;
  $('radar_meta').textContent = `${rows.length} 岗 · 待处理 ${todoN} · 快照 ${(RADAR.updated || '').slice(0, 10)}`;
  const newToday = radarNewN();
  const newWeek = radarWeekN();
  const TM = tierMap();
  const quick = `<div class="rquick">
    <b>📣 今日速报</b><span class="rnum">09:30 快照 diff，A 类置顶</span>
    <span class="qstat" title="按整份雷达快照统计，不受下方筛选影响"><b>${newToday}</b> 本次新增（未筛选）</span>
    <span class="qstat" title="快照日往前 7 个日历日，不受下方筛选影响"><b>${newWeek}</b> 本周新增（未筛选）</span>
    <span class="qstat"><b>${rows.length}</b> 筛选命中</span>
    ${(() => { const s = RADAR.sources || []; const ok = s.filter(x => x.status === "success").length;
      return s.length > 0 && ok < s.length * 0.9 ? `<span class="qstat bad">⚠ 仅 ${ok}/${s.length} 源成功，数据可能陈旧</span>` : ''; })()}
    ${(() => { const a = radarSnapAge(); return a !== null && a > 2 ? `<span class="qstat bad">⚠ 快照已 ${a} 天未更新，「本周新增」指快照前 7 天</span>` : ''; })()}
    <button class="mini" data-openall="1">展开全部公司</button>
  </div>`;
  const order = Object.keys(groups).sort((a, b) =>
    tierRank(TM[a] || '?') - tierRank(TM[b] || '?') || groups[b].length - groups[a].length);
  const groupsHtml = order.map(co => {
    const list = groups[co];
    const cities = [...new Set(list.map(j => dispCity(j).c))].slice(0, 3).join('/');
    const body = list.map(j => {
      const m = jobMatch(j), h = handleOf(j, dis, have);
      const link = (j.links || []).length && safeUrl(j.links[0])
        ? `<a class="tag jlink" href="${esc(safeUrl(j.links[0]))}" target="_blank" rel="noopener">投递入口 ↗</a>` : '';
      return `<div class="jjrow">
        <span class="jh"><b>${esc(j.title)}</b>${cbadge(jobClass(j))}
          <span class="rscore ${m.relevance.cls}" title="${esc(m.relevance.why)}">${esc(m.relevance.lvl)}</span>
          <span class="rscore ${m.cover >= 60 ? 'hi' : m.cover >= 30 ? 'mid' : 'lo'}" title="知识覆盖 ${m.cover}% ｜ 资格 ${esc(m.eligibility.txt)}">覆盖 ${m.cover}%</span>${isNewJob(j) ? '<span class="rnew">NEW</span>' : ''}</span>
        <span class="rnum">${esc(dispCity(j).c)} ｜ ${esc((j.families || []).join('/'))}${j.family_conf === 'low' ? '（待复核）' : ''} ｜ 资格 ${esc(m.eligibility.txt)} ｜ ${esc(j.class_basis || '分类待重算')}</span>
        <span class="tstat ${h[1]}">${h[0]}</span>
        <button class="mini" data-rcollect="${esc(j.key)}">${h[1] === 'hs-saved' ? '✓ 已收藏' : '⭐ 收藏转正'}</button>
        <button class="mini" data-rdismiss="${esc(j.key)}">忽略</button>${link}</div>`;
    }).join('');
    return `<details class="cshell"><summary><b>${esc(co)}</b><span class="rnum">${list.length} 岗 · ${esc(cities)}</span></summary>
      <div class="cbody">${body}</div></details>`;
  }).join('');
  $('radarlist').innerHTML = quick + (rows.length ? groupsHtml
    : '<div class="hempty">当前筛选下没有岗位。切到「全部在招状态」并清空筛选试试；雷达由 GitHub Actions 每日 09:30 自动扫描。</div>');
}
$('radarlist').addEventListener('click', e => {
  if (e.target.closest('[data-openall]')) { document.querySelectorAll('#radarlist details').forEach(d => d.open = true); return; }
  if (e.target.closest('[data-rmore]')) { radarLimit += 18; renderRadar(); return; }
  const jc = e.target.closest('[data-jdco]');
  if (jc) {
    const box = $('jdbox'); if (box) box.open = true;
    const qi = $('jd_q'); if (qi) qi.value = jc.dataset.jdco;
    const fs = $('jd_fam'); if (fs) fs.value = 'all';
    const ss = $('jd_src'); if (ss) ss.value = 'all';
    const st = $('jd_tier'); if (st) st.value = 'all';
    renderJD();
    if (box) box.scrollIntoView({ behavior: 'smooth', block: 'start' });
    return;
  }
  const c = e.target.closest('[data-rcollect], [data-rdismiss]'); if (!c) return;
  const key = c.dataset.rcollect ?? c.dataset.rdismiss;
  const j = allRadarJobs().find(x => x.key === key); if (!j) return;
  if (c.dataset.rcollect !== undefined) {
    const local = JSON.parse(localStorage.getItem(LOCAL_JOBS_KEY) || '[]');
    if (!local.some(x => x.id === 'radar_' + key)) {
      local.push(Object.assign({}, j, {id: 'radar_' + key, src: 'local', status: '待核实'}));
      localStorage.setItem(LOCAL_JOBS_KEY, JSON.stringify(local));
    }
  } else {
    const dis = loadDismiss(); dis.add(key);
    localStorage.setItem(DISMISS_KEY, JSON.stringify([...dis]));
  }
  renderJobs(); renderRadar();
});
let _ovT = 0;
$('ov_q').addEventListener('input', e => {
  radarFilter.q = compFilter.q = e.target.value.trim(); radarLimit = 18;
  clearTimeout(_ovT);
  _ovT = setTimeout(function(){ renderRadar(); renderCompanies(); }, 150);
});
['ov_fam', 'ov_city', 'ov_batch', 'ov_st', 'ov_tier'].forEach(id =>
  $(id).addEventListener('change', e => {
    radarFilter[id.slice(3)] = e.target.value; radarLimit = 18;
    if (id.slice(3) === 'fam') compFilter.fam = e.target.value;
    renderRadar(); renderCompanies();
  }));
$('ov_tabs').addEventListener('click', e => {
  const b = e.target.closest('[data-ov]'); if (!b) return;
  const v = b.dataset.ov;
  document.querySelectorAll('#ov_tabs [data-ov]').forEach(x => x.classList.toggle('on', x === b));
  $('ov_comp').classList.toggle('on', v === 'comp');
  $('ov_radar').classList.toggle('on', v === 'radar');
  $('ov_co').classList.toggle('on', v === 'co');
  if (v === 'radar') renderRadar(); else if (v === 'co') renderCo(); else renderCompanies();
});
// 把雷达卡与公司内容搬进总览卡的两个视图
(function mountOverview(){
  const box = $('ovbox'); if (!box) return;
  const radar = $('radarbox'), comp = $('jobs_comp') || $('view-comp');
  if (radar) { radar.classList.add('inner'); $('ov_radar').appendChild(radar); radar.open = true; }
  if (comp) { comp.id = 'jobs_comp'; comp.classList.add('inner'); $('ov_comp').appendChild(comp); }
})();

// ---- V1.8 全部公司 & 全部岗位总览：公司池全量 + 校招/实习/社招分类 ----
const NAME_ALIAS = {'小鹏集团': '小鹏'};
const CLS_CSS = {'校招': 'campus', '实习': 'intern', '社招': 'social', '未标明': 'unknown'};
const CLASS_ORDER = ['实习', '校招', '社招', '未标明'];
function coKey(n){ return NAME_ALIAS[n] || n; }
function tierRank(t){ return t === 'A' ? 0 : t === 'B' ? 1 : t === 'C' ? 2 : 9; }
function cbadge(c){ return `<span class="cbadge ${CLS_CSS[c] || 'unknown'}">${c}</span>`; }

// 兼容尚未重分类的历史快照：前端兜底按标题 / 批次判一次，标成「历史快照未分类」
function jobClass(j){
  if (j.job_class) return j.job_class;
  if (/实习|intern|见习|暑期/i.test(j.title || '')) return '实习';
  if (/社招|社会招聘/i.test(j.title || '')) return '社招';
  if (/校招|届/.test((j.title || '') + ' ' + (j.batch || '') + ' ' + (j.type || ''))) return '校招';
  return '未标明';
}
var _arjCache = null;
function allRadarJobs(){ if (_arjCache) return _arjCache; return (_arjCache = _allRadarJobsRaw()); }
function _allRadarJobsRaw(){
  return (RADAR.jobs || []).map(j => Object.assign({}, j, {
    job_class: jobClass(j),
    class_basis: j.class_basis || '历史快照未分类',
    class_conf: j.class_conf || 'none',
    class_evidence: j.class_evidence || ''}));
}
function allCompanies(){
  const map = new Map();
  (POOL || []).forEach(c => {
    const k = coKey(c.company_name);
    let e = map.get(k);
    if (!e) { e = {name: k, cat: c.category || '—', tier: c.tier || '—', pool: [], target: null}; map.set(k, e); }
    e.pool.push(c);
    if (tierRank(c.tier) < tierRank(e.tier)) e.tier = c.tier;
  });
  ((TARGETS && TARGETS.companies) || []).forEach(t => {
    const k = coKey(t.name);
    let e = map.get(k);
    if (!e) { e = {name: k, cat: t.main || '目标公司池', tier: '—', pool: [], target: null}; map.set(k, e); }
    e.target = t;
  });
  return [...map.values()].sort((a, b) => (tierRank(a.tier) - tierRank(b.tier)) || a.name.localeCompare(b.name, 'zh'));
}
function handleOf(j, dis, have){
  // 第二项加 hs- 前缀：避免与题卡全局 .todo（红色斜体）等类名冲突
  if (dis.has(j.key)) return ['已忽略', 'hs-dismissed'];
  if (have.has(j.key)) return ['已收藏', 'hs-saved'];
  return ['待处理', 'hs-todo'];
}
let compFilter = {cls: 'all', src: 'all', st: 'all', city: 'all', fam: 'all', cov: 'all', entry: 'all', q: ''};
let compJobLimit = 150;
document.addEventListener('click', function(e){
  var b = e.target && e.target.closest && e.target.closest('[data-cjmore]');
  if (!b) return;
  compJobLimit += parseInt(b.getAttribute('data-cjmore'), 10) || 150;
  renderCompanies();
});
// 城市归一：岗位 city 串（「北京、苏州、上海」「广东·深圳市」「上海等」）→ 命中的重点城市列表
const CITY_LIST = ['苏州', '南京', '无锡', '常州', '合肥', '上海', '北京', '深圳', '广州',
  '杭州', '成都', '西安', '武汉', '宁波', '天津', '重庆', '东莞', '佛山', '珠海',
  '长沙', '香港', '昆山', '惠州', '济南', '郑州', '厦门', '南通'];
function citiesOf(s){
  const t = String(s || '');
  if (t.indexOf('待核实') >= 0 || !t.trim()) return ['待核实'];
  const hit = CITY_LIST.filter(c => t.indexOf(c) >= 0);
  return hit.length ? hit : ['其他'];
}

function ovMatch(j){
  const f = radarFilter, q = (f.q || '').toLowerCase();
  if (f.fam !== 'all' && (j.families || []).indexOf(f.fam) < 0) return false;
  if (f.city !== 'all' && dispCity(j).c !== f.city) return false;
  if (f.batch !== 'all' && (j.batch || '未标注') !== f.batch) return false;
  if (f.st !== 'all') {
    const h = handleOf(j, loadDismiss(), new Set(loadJobs().map(x => x.key)))[1];
    if (f.st === 'open' && j.status !== 'open') return false;
    if (f.st === 'suspect' && j.status !== 'suspect') return false;
    if (['todo', 'saved', 'dismissed'].indexOf(f.st) >= 0 && h !== 'hs-' + f.st) return false;
  }
  if (q) {
    const hay = (j.company + ' ' + j.title + ' ' + (j.city || '') + ' ' + (j.batch || '') + ' '
      + (j.families || []).join(' ') + ' ' + (j.duty || '') + ' ' + (j.require || '') + ' ' + (j.jd || '')).toLowerCase();
    if (hay.indexOf(q) < 0) return false;
  }
  return true;
}
function renderCompanies(){
  const all = allRadarJobs(), dis = loadDismiss();
  const have = new Set(loadJobs().map(j => j.key).filter(Boolean));
  const cs = {};
  all.forEach(j => cs[j.job_class] = (cs[j.job_class] || 0) + 1);
  document.querySelectorAll('.chip[data-k="cls"]').forEach(ch => {
    const b = ch.querySelector('b');
    if (b) b.textContent = cs[ch.dataset.v] || 0;
  });
  const cityCnt = {};
  all.forEach(j => citiesOf(dispCity(j).c).forEach(c => cityCnt[c] = (cityCnt[c] || 0) + 1));
  // 城市 chips 动态生成：苏南五城 + 实习五城优先固定，其余按岗位数降序，保证计数全覆盖
  const CITY_PRI = ['苏州', '南京', '无锡', '常州', '合肥', '上海', '北京', '深圳', '杭州'];
  const cityOrder = [
    ...CITY_PRI.filter(c => cityCnt[c]),
    ...Object.keys(cityCnt).filter(c => !CITY_PRI.includes(c) && c !== '待核实')
      .sort((a, b) => (cityCnt[b] - cityCnt[a]) || a.localeCompare(b, 'zh')),
    ...(cityCnt['待核实'] ? ['待核实'] : [])];
  $('city_chips').innerHTML = cityOrder.map(c =>
    `<button class="chip ${compFilter.city === c ? 'on' : ''}" data-k="city" data-v="${esc(c)}">${esc(c)} <b>${cityCnt[c]}</b></button>`).join('');
  // 牛客面经 / 真题卷 → 按公司聚合（公司名做宽松匹配：「华为HUAWEI」↔「华为」）
  const NC_BY_CO = {};
  (NC.experiences || []).forEach(x => {
    const b = NC_BY_CO[x.company] || (NC_BY_CO[x.company] = {exp: 0, papers: 0, last: null});
    b.exp++;
    if (!b.last || (x.collected_at || '') > (b.last.collected_at || '')) b.last = x;
  });
  (NC.papers || []).forEach(p => {
    if (p.company) (NC_BY_CO[p.company] = NC_BY_CO[p.company] || {exp: 0, papers: 0, last: null}).papers++;
  });
  function ncOf(name){
    if (NC_BY_CO[name]) return NC_BY_CO[name];
    let best = null;
    for (const [k, v] of Object.entries(NC_BY_CO)) {
      const hit = k.indexOf(name) >= 0 || (name.indexOf(k) >= 0 && k.length >= 2);
      if (hit && (!best || v.exp + v.papers > best.exp + best.papers)) best = v;
    }
    return best;
  }
  const jobsByCo = {};
  const byCo = {};
  all.forEach(j => {
    const k = coKey(j.company);
    (jobsByCo[k] || (jobsByCo[k] = [])).push(j);
    const c = byCo[k] || (byCo[k] = {'校招': 0, '实习': 0, '社招': 0, '未标明': 0});
    c[j.job_class]++;
  });
  const cos = allCompanies();
  const poolEntries = (POOL || []).length;
  const enabledEntries = (POOL || []).filter(c => c.enabled && c.source).length;
  const lowN = all.filter(j => j.class_conf === 'low').length;
  const savedN = all.filter(j => have.has(j.key)).length;
  const disN = all.filter(j => dis.has(j.key)).length;

  // 公司表：性质 / 岗位族 / 公司来源 / 搜索；按 tier 分组成折叠卡，点开才看公司表
  const q = (compFilter.q || '').toLowerCase();
  // 「有 JD 直抓」：雷达池里有已启用且带 source 的已知 ATS（zhiye/moka/hotjob/feishu/html_list）
  const DIRECT_ATS = ['zhiye', 'moka', 'hotjob', 'feishu', 'html_list'];
  const hasDirect = (e) => e.pool.some(c => c.enabled && c.source && DIRECT_ATS.indexOf(c.ats_type) >= 0);
  const covJdN = cos.filter(e => hasDirect(e)).length;
  const covEntryN = cos.length - covJdN;
  const hasSite = (e) => (e.pool || []).some(c => (c.career_url || '').trim());
  const siteN = cos.filter(hasSite).length;
  try {
    const cj = document.querySelector('#comp_chips_main [data-k="cov"][data-v="jd"] b');
    if (cj) cj.textContent = covJdN;
    const ce = document.querySelector('#comp_chips_main [data-k="cov"][data-v="entry"] b');
    if (ce) ce.textContent = covEntryN;
    const cs2 = document.querySelector('#comp_chips_main [data-k="entry"][data-v="site"] b');
    if (cs2) cs2.textContent = siteN;
    const cp2 = document.querySelector('#comp_chips_main [data-k="entry"][data-v="plat"] b');
    if (cp2) cp2.textContent = cos.length - siteN;
  } catch (e) {}
  const famSeen = {};
  all.forEach(j => (j.families || []).forEach(f => famSeen[f] = (famSeen[f] || 0) + 1));
  $('fam_chips').innerHTML = TARGET_FAMS.map(f =>
    `<button class="chip ${compFilter.fam === f ? 'on' : ''}" data-k="fam" data-v="${esc(f)}">${esc(f)} <b>${famSeen[f] || 0}</b></button>`).join('');
  const famsOfCo = (name) => {
    const s = new Set();
    (jobsByCo[name] || []).forEach(j => (j.families || []).forEach(f => s.add(f)));
    return s;
  };
  const shownCo = cos.filter(e => {
    const enabled = e.pool.filter(c => c.enabled && c.source).length;
    const hay = (e.name + ' ' + e.cat + ' ' + (e.target ? (e.target.main || '') : '') + ' '
                 + e.pool.map(c => (c.ats_type || '') + ' ' + (c.directions || []).join(' ')).join(' ')).toLowerCase();
    if (q && hay.indexOf(q) < 0) return false;
    if (compFilter.fam !== 'all' && !famsOfCo(e.name).has(compFilter.fam)) return false;
    if (compFilter.city !== 'all') {
      const set = new Set((jobsByCo[e.name] || []).flatMap(j => citiesOf(dispCity(j).c)));
      if (!set.has(compFilter.city)) return false;
    }
    if (compFilter.cov === 'jd' && !hasDirect(e)) return false;
    if (compFilter.cov === 'entry' && hasDirect(e)) return false;
    if (compFilter.entry === 'site' && !hasSite(e)) return false;
    if (compFilter.entry === 'plat' && hasSite(e)) return false;
    const s = compFilter.src;
    if (s === 'pool') return e.pool.length > 0;
    if (s === 'enabled') return enabled > 0;
    if (s === 'unset') return e.pool.length > 0 && enabled === 0;
    if (s === 'targets') return e.pool.length === 0 && !!e.target;
    return true;
  });
  const TIER_ORDER = ['A', 'B', 'C'];
  const TIER_LABEL = {
    A: 'A 类 · 主力池（长期大量招人、方向对口）',
    B: 'B 类 · 对口但岗位有波动（规模较小或季节性）',
    C: 'C 类 · 观察池（先挂着，出现对口岗再动）'
  };
  const tierOf = (e) => {
    const t = String(e.tier || '').toUpperCase();
    return TIER_ORDER.indexOf(t) < 0 ? '?' : t;
  };
  shownCo.sort((a, b) => (TIER_ORDER.indexOf(tierOf(a)) < 0 ? 9 : TIER_ORDER.indexOf(tierOf(a)))
    - (TIER_ORDER.indexOf(tierOf(b)) < 0 ? 9 : TIER_ORDER.indexOf(tierOf(b)))
    || String(a.name).localeCompare(String(b.name), 'zh'));
  const rowOf = (e) => {
    const c = byCo[e.name] || {'校招': 0, '实习': 0, '社招': 0, '未标明': 0};
    const total = CLASS_ORDER.reduce((a, k) => a + (c[k] || 0), 0);
    const enabled = e.pool.filter(x => x.enabled && x.source).length;
    const ats = [...new Set(e.pool.map(x => x.ats_type || 'unknown'))].join(' / ') || '—';
    const src = [e.pool.length ? '雷达池' : '', e.target ? '目标池' : ''].filter(Boolean).join(' + ');
    const acc = enabled ? `<b>已接入 ${enabled} 源</b>`
      : e.pool.length ? '未接入（入口待适配）' : '仅目标池（无入口）';
    const labels = [...new Set(e.pool.map(x => (x.source || {}).label || (x.source || {}).type_label || ''))]
      .filter(Boolean).join(' / ') || (e.pool.length ? '校园招聘入口' : '—');
    const kinds = [...new Set((jobsByCo[e.name] || []).map(x => x.job_class))].join(' / ') || '—';
    const cities = {};
    (jobsByCo[e.name] || []).forEach(j => citiesOf(dispCity(j).c).forEach(c => cities[c] = (cities[c] || 0) + 1));
    const cityTxt = Object.entries(cities).sort((a, b) => b[1] - a[1])
      .slice(0, 5).map(x => `${x[0]}${x[1] > 1 ? ' ' + x[1] : ''}`).join(' · ') || '—（尚未采集）';
    const nc = ncOf(e.name);
    const ncTxt = nc
      ? `牛客：面经 <b>${nc.exp}</b> · 真题卷 <b>${nc.papers}</b>` +
        (nc.last ? ` <a class="jlink" href="${esc(nc.last.url)}" target="_blank" rel="noopener">最近面经 ↗</a>` : '')
      : '牛客：暂无命中面经';
    const link = e.pool.find(x => x.enabled && x.source) || e.pool[0] || {};
    const url = link.career_url || (link.source || {}).url || (link.source || {}).base || '';
    return `<tr data-coname="${esc(e.name)}" title="点这行只看该公司的岗位；清空搜索恢复全部">
      <td><b>${esc(e.name)}</b><small>${esc(src)} · 档 ${esc(e.tier)}</small></td>
      <td>${esc(e.cat)}<small>${esc((e.pool[0] && (e.pool[0].directions || []).join(' / ')) || (e.target ? (e.target.roles || []).join(' / ') : ''))}</small></td>
      <td>${acc}<small>${esc(ats)} · 池内 ${e.pool.length} 条</small></td>
      <td>${esc(cityTxt)}<small>按已采集岗位聚合</small></td>
      <td>${total ? CLASS_ORDER.filter(k => c[k]).map(k => `${k} <b>${c[k]}</b>`).join(' · ') : '—（尚未采集）'}
          <small>入口性质：${esc(kinds)} · 批次 ${esc(labels)}</small>
          <small>${ncTxt}</small></td>
      <td>${url && safeUrl(url) ? `<a class="tag jlink" href="${esc(safeUrl(url))}" target="_blank" rel="noopener">招聘入口 ↗</a>` : '—'}
          <a class="tag jlink" href="https://www.zhipin.com/web/geek/job?query=${encodeURIComponent(e.name)}" target="_blank" rel="noopener" title="BOSS 直聘搜该公司（只跳转，不抓取）">BOSS ↗</a>
          <a class="tag jlink" href="https://we.51job.com/pc/search?keyword=${encodeURIComponent(e.name)}" target="_blank" rel="noopener" title="前程无忧搜该公司（只跳转，不抓取）">51job ↗</a>
          <button class="mini" data-sprint="${esc(e.name)}" title="下载该公司关联题的冲刺清单（Markdown，按优先级分组，含锚点与出现记录）">📦 冲刺包</button>
          ${e.target ? '<small>目标公司池有题目/面经索引</small>' : ''}</td>
    </tr>`;
  };
  const TIER_GROUPS = TIER_ORDER.concat(['?']).map(t => [t, shownCo.filter(e => tierOf(e) === t)])
    .filter(g => g[1].length);
  $('comp_meta').textContent = `${cos.length} 家 · ${shownCo.length} 家命中 · ${all.length} 岗`;
  $('comp_tiers').innerHTML = TIER_GROUPS.length ? TIER_GROUPS.map(([t, list]) =>
    `<details class="cshell"><summary><b>${esc((TIER_LABEL[t] || (t + ' 类 · 未分级')).split(' · ')[0])}</b><span class="rnum">${list.length} 家</span></summary>
      <div class="cbody"><table class="rtable ctable"><thead><tr>
        <th>公司</th><th>方向 / 类别</th><th>接入情况</th><th>主要城市</th><th>在招岗位（性质 / 牛客）</th><th>入口</th>
      </tr></thead><tbody>${list.map(rowOf).join('')}</tbody></table></div></details>`).join('')
    : '<div class="cempty">没有匹配的公司</div>';

  // 岗位表：性质 / 状态 / 搜索；含已收藏、已忽略，按性质分组
  const techOf = j => (j.families || []).some(f => f && f !== '其他');
  const jobs = all.filter(j => {
    if (compFilter.fam !== 'all' && (j.families || []).indexOf(compFilter.fam) < 0) return false;
    if (compFilter.cls !== 'all' && j.job_class !== compFilter.cls) return false;
    if (!ovMatch(j)) return false;
    const h = handleOf(j, dis, have)[1];
    const st = compFilter.st;
    if (st === 'open' && j.status !== 'open') return false;
    if (st === 'suspect' && j.status !== 'suspect') return false;
    if (['todo', 'saved', 'dismissed'].indexOf(st) >= 0 && h !== 'hs-' + st) return false;
    if (compFilter.city !== 'all' && citiesOf(dispCity(j).c).indexOf(compFilter.city) < 0) return false;
    if (q) {
      const hay = (j.company + ' ' + j.title + ' ' + (j.city || '') + ' ' + (j.batch || '') + ' '
                   + (j.label || '') + ' ' + (j.families || []).join(' ') + ' '
                   + j.class_basis + ' ' + (j.source_id || '')).toLowerCase();
      if (hay.indexOf(q) < 0) return false;
    }
    return true;
  });
  const groups = CLASS_ORDER.map(c => ({c: c, list: jobs.filter(j => j.job_class === c)}))
    .filter(g => g.list.length);
  var _budget = compJobLimit;
  const shownGroups = groups.map(function(g){
    var take = Math.max(0, Math.min(g.list.length, _budget)); _budget -= take;
    return {c: g.c, list: g.list.slice(0, take)};
  }).filter(function(g){ return g.list.length; });
  var _shownN = shownGroups.reduce(function(a2, g){ return a2 + g.list.length; }, 0);
  var _moreHtml = jobs.length > _shownN
    ? '<div class="cempty" style="padding:10px 0"><button class="mini" data-cjmore="150">显示更多岗位（还有 ' + (jobs.length - _shownN) + ' 条）</button></div>' : '';
  $('comp_jobs').innerHTML = shownGroups.length ? (shownGroups.map(g => {
    const rows = g.list.map(j => {
      const h = handleOf(j, dis, have);
      const gy = j.grad_year ? j.grad_year + '届' : '届别未标注';
      const eli = j.job_class === '实习' ? '实习可投 · 不限届别'
        : j.grad_year && j.grad_year !== USER_GRAD ? '面向' + j.grad_year + '届 · 仅作 JD 参考'
        : j.grad_year === USER_GRAD ? USER_GRAD + '届匹配' : '届别未标注 · 待核实';
      return `<tr class="cjobrow ${h[1]}">
        <td>${cbadge(g.c)}</td>
        <td><div class="jt">${esc(j.title)}</div><small>${esc(j.company)} · ${esc(dispCity(j).c)} · ${esc((j.families || []).join('/') || '其他')}</small></td>
        <td>${esc(j.batch || j.label || '—')}<small>${gy} · ${eli}${j.jd ? '' : ' · 该源列表无 JD 正文，点入口看原文'}</small></td>
        <td><span class="conf ${j.class_conf}">${esc(j.class_basis)}</span><small>${esc(j.class_evidence || '')}${j.grad_year_raw ? ' · 已清除入口批次届别' : ''}</small></td>
        <td>${j.status === 'suspect' ? `<span class="rscore lo" title="连续 ${j.consecutive_missing || 2} 次成功扫描未见（≥2 次才标疑似下线）">疑似下线 · ${j.consecutive_missing || 2} 次未见</span>` : '<span class="rscore hi">在招</span>'}
            <small>${h[0]} · 发现 ${esc(j.first_seen || '—')}</small></td>
        <td>${(j.links || []).length ? `<a class="tag jlink" href="${esc(j.links[0])}" target="_blank" rel="noopener">JD ↗</a>` : '—'}</td>
      </tr>`;
    }).join('');
    const gc = CLS_CSS[g.c] === 'campus' ? 'var(--campus)' : CLS_CSS[g.c] === 'intern' ? 'var(--intern)'
      : CLS_CSS[g.c] === 'social' ? 'var(--social)' : 'var(--unknown)';
    return `<div class="rsec" style="border-left:4px solid ${gc};padding-left:8px">${cbadge(g.c)} ${g.list.length} 岗</div>
      <table class="rtable ctable"><thead><tr>
        <th>性质</th><th>公司 · 岗位</th><th>批次 / 届别</th><th>判定依据</th><th>状态 · 处理</th><th>入口</th>
      </tr></thead><tbody>${rows}</tbody></table>`;
  }).join('') + _moreHtml) : '<div class="cempty">当前筛选下没有岗位（试试切到「全部」或清空搜索）。</div>';

  $('comp_stat').innerHTML = [
    [cos.length, '公司合计（两池去重）', 'sc-co'],
    [poolEntries, '公司池条目 · 启用 ' + enabledEntries + ' 源', 'sc-pool'],
    [all.length, '全部岗位（含已处理）', 'sc-job'],
    [cs['校招'] || 0, '校招', 'sc-campus'],
    [cs['实习'] || 0, '实习', 'sc-intern'],
    [lowN, '入口推定 · 待核实', 'sc-low'],
    [(NC.experiences || []).length + ' / ' + (NC.papers || []).length, '牛客面经 / 真题卷', 'sc-nc'],
  ].map(x => `<div class="scard ${x[2]}"><b>${x[0]}</b><small>${x[1]}</small></div>`).join('');
  const poolNames = new Set((POOL || []).map(c => coKey(c.company_name)));
  $('comp_note').innerHTML =
    `全部 <b>${cos.length} 家公司 / ${all.length} 个岗位</b>都在这里（含已收藏、已忽略，标注处理状态），` +
    `不再被岗位雷达折叠区「只列 40 条待处理」挡住：公司表 ${shownCo.length} 行 · 岗位表 ${jobs.length} 行（已收藏 ${savedN} · 已忽略 ${disN}）。` +
    `真实面经与公司真题卷在下方「📰 真实面经」面板，随搜索词联动。<br>` +
    `筛选时点 <b>↩ 重置</b> 一键清空全部条件；岗位状态与城市筛选收在「⚙ 更多筛选」里，点公司行可只看该公司岗位。<br>` +
    `分类依据：<b>岗位标题明确 &gt; 来源批次标签 &gt; 校园招聘入口推定</b>；「入口推定」不等于官方写明校招批次，` +
    `投递前点 JD 原文核实。实习岗不套用入口批次的届别；校招 2027 届对 ${USER_GRAD} 届仅作 JD 参考。`;
  renderNC(compFilter.q);
  updateReset();
}

// 真实面经 + 公司真题卷面板（牛客同步数据，随搜索词与自身筛选联动）
let ncFilter = {co: 'all', round: 'all', role: 'all', onlyRef: false, limit: 10};
let paperFilter = {q: '', co: 'all', fam: 'all'};
let paperOptsReady = false;
function renderNC(q){
  const all = NC.experiences || [];
  const cos = {};
  all.forEach(x => cos[x.company] = (cos[x.company] || 0) + 1);
  // 公司 chips：目标池公司优先，其余按篇数；避免只显示篇数最多的互联网大厂
  const isTargetCo = c => (POOL || []).some(p => p.company_name === c)
    || ((TARGETS && TARGETS.companies) || []).some(t => t.name === c);
  const topCo = Object.entries(cos)
    .sort((a, b) => (isTargetCo(b[0]) - isTargetCo(a[0])) || (b[1] - a[1]))
    .slice(0, 10);
  const allCo = Object.entries(cos).sort((a, b) => b[1] - a[1]);
  const selAll = $('nc_co_all');
  selAll.innerHTML = '<option value="all">更多公司…</option>' +
    allCo.map(([c, n]) => `<option value="${esc(c)}">${esc(c)}（${n} 篇）</option>`).join('');
  selAll.value = ncFilter.co;
  const chipsCo = topCo.slice();
  if (ncFilter.co !== 'all' && !chipsCo.some(x => x[0] === ncFilter.co) && cos[ncFilter.co]) {
    chipsCo.unshift([ncFilter.co, cos[ncFilter.co]]);   // 选中的公司不在前十也要显示
  }
  $('nc_co_chips').innerHTML =
    `<button class="chip ${ncFilter.co === 'all' ? 'on' : ''}" data-nk="co" data-v="all">全部 <b>${all.length}</b></button>` +
    chipsCo.map(([c, n]) => `<button class="chip ${ncFilter.co === c ? 'on' : ''}" data-nk="co" data-v="${esc(c)}">${esc(c)} <b>${n}</b></button>`).join('');
  const rSel = $('nc_round'), dSel = $('nc_role');
  if (rSel.options.length <= 1) {
    [...new Set(all.map(x => x.round).filter(Boolean))].forEach(r => rSel.add(new Option(r, r)));
  }
  if (dSel.options.length <= 1) {
    [...new Set(all.map(x => x.role).filter(Boolean))].forEach(r => dSel.add(new Option(r, r)));
  }
  const exps = all.filter(x => {
    if (ncFilter.co !== 'all' && x.company !== ncFilter.co) return false;
    if (ncFilter.round !== 'all' && (x.round || '') !== ncFilter.round) return false;
    if (ncFilter.role !== 'all' && (x.role || '') !== ncFilter.role) return false;
    if (ncFilter.onlyRef && !(x.highlights || []).some(h => h.ref)) return false;
    if (q) {
      const hay = (x.company + ' ' + x.title + ' ' + (x.role || '') + ' ' + (x.round || '') + ' '
                   + (x.highlights || []).map(h => h.q + ' ' + (h.ref || '')).join(' ')).toLowerCase();
      if (hay.indexOf(q) < 0) return false;
    }
    return true;
  });
  const famOfCo = {};
  allRadarJobs().forEach(j => (j.families || []).forEach(f => {
    if (!famOfCo[j.company]) famOfCo[j.company] = new Set();
    famOfCo[j.company].add(f);
  }));
  const pco = p => p.company || '通用';
  if (!paperOptsReady) {
    paperOptsReady = true;
    const coSel = $('paper_co'), famSel = $('paper_fam');
    const pcos = {};
    (NC.papers || []).forEach(p => pcos[pco(p)] = (pcos[pco(p)] || 0) + 1);
    coSel.innerHTML = '<option value="all">全部公司</option>' +
      Object.keys(pcos).sort((x, y) => pcos[y] - pcos[x]).map(c =>
        `<option value="${esc(c)}">${esc(c)}（${pcos[c]} 套）</option>`).join('');
    famSel.innerHTML = '<option value="all">全部岗位族</option>' +
      TARGET_FAMS.map(f => `<option value="${esc(f)}">${esc(f)}</option>`).join('');
  }
  const pf = paperFilter, pq = (pf.q || q || '').toLowerCase();
  const papers = (NC.papers || []).filter(p => {
    if (pf.co !== 'all' && pco(p) !== pf.co) return false;
    if (pf.fam !== 'all' && !(famOfCo[pco(p)] || new Set()).has(pf.fam)) return false;
    if (pq && (pco(p) + ' ' + p.paperName).toLowerCase().indexOf(pq) < 0) return false;
    return true;
  });
  const last = all.reduce((a, x) => (x.collected_at || '') > a ? x.collected_at : a, '');
  const refN = exps.filter(x => (x.highlights || []).some(h => h.ref)).length;
  $('nc_meta').textContent = `面经 ${exps.length} / ${all.length} 篇（含题号 ${refN}）· 真题卷 ${papers.length} / ${(NC.papers || []).length} 套 · 最近同步 ${(last || '—').slice(0, 10)}`;
  const roundTxt = x => esc(x.round || '轮次未标注');
  const shown = exps.slice(0, ncFilter.limit);
  $('nc_exp').innerHTML = exps.length ? shown.map(x => {
    const hs = x.highlights || [];
    const refs = hs.filter(h => h.ref).map(h => h.ref);
    const rows = hs.map(h => `<li class="nch">
        ${h.ref ? `<a class="qref" href="#bank" data-q="${h.ref}" title="跳到题库做这道题">${h.ref}</a>`
                : h.near ? `<span class="qref near" title="近似题号：考点相近但题干不同">~${h.near}</span>`
                         : '<span class="qref none">未入库</span>'}
        <span class="nchq">${esc(h.q)}</span>
        <span class="rnum">${h.sim ? h.sim.toFixed(2) : ''}</span>
      </li>`).join('');
    return `<details class="nccard">
      <summary>
        <b>${esc(x.company)}</b>
        <span class="tag">${roundTxt(x)}</span>
        <span class="tag">${x.n_questions || 0} 题</span>
        ${x.role ? `<span class="tag">${esc(x.role)}</span>` : ''}
        <span class="rnum">${esc((x.date_raw || x.collected_at || '').slice(0, 10))}</span>
        <div class="nct">${esc(x.title)}</div>
      </summary>
      <div class="ncb">
        ${rows ? `<ol class="nclist">${rows}</ol>` : '<div class="cempty">这篇没有提取到可用题目，点原帖看完整正文。</div>'}
        <div class="mrow" style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
          ${refs.length ? `<button class="mini" data-ncdrill="${esc(refs.join(','))}" title="进入题库，按本卷题号连着练">▶ 题库练本卷（${refs.length} 题）</button>` : ''}
          <a class="tag jlink" href="${esc(x.url)}" target="_blank" rel="noopener">原帖全文 ↗</a>
          <span class="rnum">共 ${x.n_questions || 0} 题${x.n_reverses ? ' · 反问 ' + x.n_reverses : ''}；上面是前 ${hs.length} 道原文摘录</span>
        </div>
      </div>
    </details>`;
  }).join('') +
    (exps.length > shown.length
      ? `<div class="mrow" style="margin:8px 0"><button class="mini" data-ncmore="1">显示更多（还有 ${exps.length - shown.length} 篇）</button></div>`
      : '')
    : '<div class="cempty">当前筛选下没有面经（换个公司/轮次，或清空搜索）。</div>';
  const TOPICS = [['C++', 1612], ['操作系统', 1617], ['网络基础', 1820], ['Linux', 638],
    ['推理优化', 190], ['RAG', 192], ['Agent', 191], ['计算机视觉', 199]];
  const TOPIC_URL = 'https://www.nowcoder.com/exam/intelligent?questionJobId=3&subTabName=intelligent_page&tagId=273590';
  $('nc_topics').innerHTML = TOPICS.map(([t, n]) =>
    `<a class="chip" href="${TOPIC_URL}" target="_blank" rel="noopener" title="进入牛客专项练习后按左侧分类选择">${t} <b>${n}</b> ↗</a>`).join('');
  $('nc_papers').innerHTML = papers.length ? `<table class="rtable ctable"><thead><tr>
      <th>公司</th><th>卷名</th><th>题量</th><th>练习人数</th><th>在线作答</th>
    </tr></thead><tbody>${papers.map(p => `<tr>
      <td><b>${esc(p.company || '通用')}</b></td>
      <td>${esc(p.paperName)}</td>
      <td class="rnum">${esc(p.questionCount || '—')}</td>
      <td class="rnum">${esc(p.practiceCnt || '—')}</td>
      <td>${safeUrl(p.summaryUrl) ? `<a class="tag jlink" href="${esc(safeUrl(p.summaryUrl))}" target="_blank" rel="noopener">牛客 ↗</a>` : '—'}</td>
    </tr>`).join('')}</tbody></table>`
    : '<div class="cempty">暂无命中的真题卷。</div>';
}
$('nc_chips').addEventListener('click', e => {
  const ch = e.target.closest('.chip[data-nk]'); if (!ch) return;
  ncFilter[ch.dataset.nk] = ch.dataset.v;
  renderNC(compFilter.q);
});
$('nc_round').addEventListener('change', e => { ncFilter.round = e.target.value; renderNC(compFilter.q); });
$('nc_role').addEventListener('change', e => { ncFilter.role = e.target.value; renderNC(compFilter.q); });
$('nc_co_all').addEventListener('change', e => { ncFilter.co = e.target.value; renderNC(compFilter.q); });
document.addEventListener('click', e => {
  if (!e.target.closest('[data-ncmore]')) return;
  ncFilter.limit += 20;
  renderNC(compFilter.q);
});
// C1 真题卷直达：按卷内已入库题号连着练
document.addEventListener('click', e => {
  const b = e.target.closest('[data-ncdrill]'); if (!b) return;
  const ids = b.dataset.ncdrill.split(',').map(s => s.trim()).filter(s => QBY[s]);
  if (!ids.length) { alert('本卷题目尚未入库'); return; }
  const ncCard = b.closest('.nccard');
  const ncCo = ncCard ? (ncCard.querySelector('b') || {}).textContent || '' : '';
  tutOpen(ids, (ncCo || '面经卷') + ' · 题库练本卷');
});
$('nc_onlyref').addEventListener('change', e => { ncFilter.onlyRef = e.target.checked; renderNC(compFilter.q); });
$('paper_q').addEventListener('input', e => { paperFilter.q = e.target.value.trim(); renderNC(compFilter.q); });
$('paper_co').addEventListener('change', e => { paperFilter.co = e.target.value; renderNC(compFilter.q); });
$('paper_fam').addEventListener('change', e => { paperFilter.fam = e.target.value; renderNC(compFilter.q); });
document.addEventListener('click', e => {
  const a = e.target.closest('a.qref[data-q]'); if (!a) return;
  e.preventDefault();
  showView('bank');
  $('q').value = a.dataset.q;
  window.scrollTo(0, 0);
  render();
});
$('comp_tiers').addEventListener('click', e => {
  if (e.target.closest('a')) return;
  const tr = e.target.closest('tr[data-coname]'); if (!tr) return;
  compFilter.q = radarFilter.q = tr.dataset.coname.toLowerCase();
  if ($('ov_q')) $('ov_q').value = tr.dataset.coname;
  renderCompanies();
  $('comp_jobs').scrollIntoView({behavior: 'smooth', block: 'start'});
});
document.addEventListener('click', e => {
  const ch = e.target.closest('.chip[data-k]');
  if (!ch || !ch.closest('#view-comp, #view-jobs')) return;
  compFilter[ch.dataset.k] = ch.dataset.v;
  document.querySelectorAll(`.chip[data-k="${ch.dataset.k}"]`)
    .forEach(x => x.classList.toggle('on', x === ch));
  renderCompanies();
});
function updateReset(){
  const n = ['cls', 'src', 'st', 'city', 'fam', 'cov', 'entry'].filter(k => compFilter[k] !== 'all').length
            + (compFilter.q ? 1 : 0);
  const btn = $('comp_reset');
  btn.classList.toggle('act', n > 0);
  btn.textContent = n > 0 ? `↩ 重置(${n})` : '↩ 重置';
  const more = $('comp_more_n');
  const mn = (compFilter.st !== 'all' ? 1 : 0) + (compFilter.city !== 'all' ? 1 : 0);
  more.hidden = mn === 0;
  more.textContent = String(mn);
}
$('comp_reset').addEventListener('click', () => {
  compFilter = {cls: 'all', src: 'all', st: 'all', city: 'all', fam: 'all', cov: 'all', entry: 'all', q: ''};
  radarFilter = {q: '', fam: 'all', city: 'all', batch: 'all', st: 'all', tier: 'all'};
  ['ov_q'].forEach(id => { const el = $(id); if (el) el.value = ''; });
  ['ov_fam', 'ov_city', 'ov_batch', 'ov_st', 'ov_tier'].forEach(id => { const el = $(id); if (el) el.value = 'all'; });
  ncFilter = {co: 'all', round: 'all', role: 'all', onlyRef: false, limit: 10};
  paperFilter = {q: '', co: 'all', fam: 'all'};
  if ($('ov_q')) $('ov_q').value = '';
  if ($('nc_round')) $('nc_round').value = 'all';
  if ($('nc_role')) $('nc_role').value = 'all';
  if ($('nc_onlyref')) $('nc_onlyref').checked = false;
  if ($('paper_q')) $('paper_q').value = '';
  if ($('paper_co')) $('paper_co').value = 'all';
  if ($('paper_fam')) $('paper_fam').value = 'all';
  document.querySelectorAll('#view-comp .chip[data-k]').forEach(x =>
    x.classList.toggle('on', x.dataset.v === 'all'));
  renderCompanies();
  window.scrollTo(0, 0);
});
document.addEventListener('click', e => {
  if (e.target.closest('#h_nc_more')) {
    showView('comp');
    setTimeout(() => $('ncbox').scrollIntoView({behavior: 'smooth', block: 'start'}), 60);
    return;
  }
  if (e.target.closest('#h_allco, [data-goall], [data-rall]')) {
    showView('comp'); window.scrollTo(0, 0);
  }
});

function __bootApp(){
  const sp = new URLSearchParams(location.search);
  let qq = sp.get('q');
  if(!qq){ try{ const so = sessionStorage.getItem('ib_open'); if(so){ qq = so; sessionStorage.removeItem('ib_open'); } }catch(e){} }
  if(!qq){ const m = location.hash.match(/[?&]q=([^&]+)/); if(m){ try{ qq = decodeURIComponent(m[1]); }catch(e){} } }
  refreshSubs();
  refreshPresets();
  render();
  renderBankNav();
  rebuildIndex();
  showView(['home', 'bank', 'train', 'jobs', 'comp', 'rep'].includes(location.hash.slice(1).split('?')[0])
    ? location.hash.slice(1).split('?')[0] : 'home');
  applyURL();
  if (qq){ $('q').value = qq; showView('bank'); render();
    if (/^[Qq]-\d+$/.test(qq)){ const a = document.querySelector('#list article.q'); if (a){ a.classList.add('open'); a.scrollIntoView({block:'center'}); } }
  }
}
window.__bootApp = __bootApp;
if (window.__META_DONE__) __bootApp();
</script>
</body>
</html>
"""


_JD_FAM = [
    ("AI Infra", ("serving", "推理服务", "mlops", "ml platform", "集群", "调度", "模型平台", "模型部署", "平台研发")),
    ("AI推理部署", ("推理", "量化", "tensorrt", "trt", "部署", "算子", "cuda", "模型优化", "编译")),
    ("VLM/VLA/视觉算法", ("视觉", "图像", "算法", "vlm", "vla", "检测", "识别", "感知算法", "多模态", "生成")),
    ("机器人软件/ROS2", ("ros", "机器人软件", "运动控制", "规划", "slam", "导航", "机械臂", "具身")),
    ("嵌入式/控制", ("嵌入式", "单片机", "mcu", "驱动", "电子", "电气", "电控", "硬件", "控制", "测试", "fpga", "电源")),
    ("C++ SDK/系统软件", ("c++", "cpp", "系统软件", "sdk", "后端", "内核", "基础架构", "中间件")),
]


def _jd_family(title):
    t = (title or "").lower()
    for fam, keys in _JD_FAM:
        if any(k in t for k in keys):
            return fam
    return "其他"


def _write_anki(qs: list):
    """B3 Anki 导出：TSV（制表符分隔、允许 HTML；正面=题干+ID，背面=口述答案+追问+锚点）。"""
    # B3 Anki 导出：TSV（Anki 导入选「制表符分隔 / 允许 HTML」；正面=题干+ID，背面=口述答案+追问+锚点）
    def _anki(s):
        return (s or "").replace("\r", "").replace("\n", "<br>").replace("\t", "　")
    tsv = ["#separator:tab", "#html:true", "#tags column:3"]
    for q in qs:
        front = q["title"]
        back = q.get("talk") or "(卡内无口述答案节，请回网页查看全文)"
        if q.get("choice"):
            front += "<br>" + "<br>".join(
                f"&nbsp;&nbsp;{o['k']}. {o['t']}" for o in q["choice"]["opts"])
            back = "**正确选项：" + " / ".join(q["choice"]["ok"]) + "**<br><br>" + back
        if q.get("follows"):
            back += "\n\n高频追问：\n" + "\n".join("- " + x for x in q["follows"])
        if q.get("anchor"):
            back += "\n\n记忆锚点：" + q["anchor"]
        back += f"\n\n题库定位：dist/bank.html#Q-{q['id'][2:]}"
        tsv.append("\t".join([
            _anki(front),
            _anki(back),
            _anki(" ".join([q["module"], q.get("sub") or "", q["priority"],
                            q["id"]]).strip()),
        ]))
    anki_path = DIST / "anki_export.tsv"
    anki_path.write_text("\n".join(tsv), encoding="utf-8")
    return anki_path


def _write_pwa(out: str, target, data_js: str, qs: list, radar) -> str:
    """PWA：写 manifest.json / sw.js，并把 manifest 与注册脚本注入 bank.html（file:// 下静默跳过）。"""
    # B4 PWA：manifest + Service Worker（仅 http(s) 下注册；file:// 本地打开不受影响）
    ver = "bank-" + hashlib.sha256((out + data_js + str(len(qs)) + str(radar and radar.get("updated") or "")).encode("utf-8")).hexdigest()[:8]
    manifest = {
        "name": "面试题库 · CareerOS",
        "short_name": "面试题库",
        "start_url": "./bank.html",
        "scope": "./",
        "display": "standalone",
        "background_color": "#fbf4e2",
        "theme_color": "#1f4e79",
    }
    try:  # 图标：Pillow 画 192/512 两档（无 Pillow 时跳过，manifest 仍可用）
        from PIL import Image, ImageDraw, ImageFont
        for size in (192, 512):
            img = Image.new("RGB", (size, size), "#1f4e79")
            d = ImageDraw.Draw(img)
            r = size // 5
            d.rounded_rectangle([size//10, size//10, size*9//10, size*9//10],
                                radius=r, fill="#1f4e79")
            f = None
            for fp in ("C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/msyh.ttc"):
                try:
                    f = ImageFont.truetype(fp, size // 2)
                    break
                except OSError:
                    continue
            d.text((size/2, size/2), "面", font=f, fill="#fbf4e2", anchor="mm")
            img.save(DIST / f"icon-{size}.png")
        manifest["icons"] = [{"src": f"icon-{s}.png", "sizes": f"{s}x{s}", "type": "image/png"}
                             for s in (192, 512)]
    except Exception as e:
        print(f"  (PWA 图标跳过：{e})")
    (DIST / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    meta_list = ", ".join('"%s"' % p.name for p in sorted(DIST.glob("bank-meta-*.js")))
    # 正文分片也预缓存：否则首次离线访问时，没看过的卡正文拿不到（fetch 只有运行时缓存）
    cards_list = ", ".join('"%s"' % p.name for p in sorted(DIST.glob("bank-cards-*.js")))
    sw = f"""// 由 tools/build.py 生成，勿手改；版本 {ver}
const V = "{ver}";
self.addEventListener("install", e => {{
  const META = [{meta_list}];
  const CARDS = [{cards_list}];
  e.waitUntil(caches.open(V).then(c => c.addAll(["./bank.html", "./bank-data.js", "./fsrs-5.4.2.umd.js"].concat(META).concat(CARDS))));
  self.skipWaiting();
}});
self.addEventListener("activate", e => {{
  e.waitUntil(caches.keys().then(ks =>
    Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k)))).then(() => self.clients.claim()));
}});
// network-first：每次联网都拿最新 bank.html 并更新缓存；断网时回退缓存
self.addEventListener("fetch", e => {{
  if (e.request.method !== "GET") return;
  e.respondWith(fetch(e.request).then(r => {{
    if (r.ok && new URL(e.request.url).origin === location.origin) {{
      const cp = r.clone();
      caches.open(V).then(c => c.put(e.request, cp));
    }}
    return r;
  }}).catch(() => caches.match(e.request, {{ignoreSearch: true}})));
}});
"""
    (DIST / "sw.js").write_text(sw, encoding="utf-8")
    # 注册代码：只在 http(s) 环境生效（file:// 打开静默跳过）
    out = out.replace("</head>",
        '<link rel="manifest" href="manifest.json">\n'
        '<meta name="theme-color" content="#1f4e79">\n</head>', 1)
    out = out.replace("</body>",
        "<script>if('serviceWorker' in navigator && /^https?:$/.test(location.protocol))"
        "{addEventListener('load',()=>navigator.serviceWorker.register('./sw.js').catch(()=>{}))}</script>\n</body>", 1)
    target.write_text(out, encoding="utf-8")  # 重写：带 manifest/SW 注册的最终版
    print(f"PWA manifest.json / sw.js ({ver}) 已生成")
    return out


def _write_card_js(qs, targets, profiles, jobs, hqc, pool, nc, tut, proj, health):
    """bank-data.js（元数据）+ bank-cards-<n>.js（正文分块）。返回 data_js 供 PWA 版本号使用。"""
    CHUNK = 200
    for i, q in enumerate(qs):
        q["_c"] = i // CHUNK
    shipped = [{k: v for k, v in q.items() if k not in ("html", "plain")} for q in qs]
    # 分模块懒加载：DATA 置空，按模块写 bank-meta-<mod>.js，页面启动时并行注入
    meta_by_mod = {}
    for q in shipped:
        meta_by_mod.setdefault(q["module"], []).append(q)
    for mod, rows in meta_by_mod.items():
        (DIST / ("bank-meta-%s.js" % mod)).write_text(
            "// 由 tools/build.py 生成，勿手改\nDATA.push(...%s);\n" % json.dumps(
                rows, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    mod_files = ["bank-meta-%s.js" % m for m in meta_by_mod]
    _pairs = [("DATA", "[]"),
              ("MODFILES", json.dumps(mod_files, ensure_ascii=False)),
              ("TARGETS", json.dumps(targets, ensure_ascii=False, separators=(",", ":"))),
              ("PROFILES", json.dumps(profiles, ensure_ascii=False, separators=(",", ":"))),
              ("JOBS_SEED", json.dumps(jobs, ensure_ascii=False, separators=(",", ":"))),
              ("HQ_CITY", json.dumps(hqc, ensure_ascii=False, separators=(",", ":"))),
              ("POOL", json.dumps(pool, ensure_ascii=False, separators=(",", ":"))),
              ("NC", json.dumps(nc, ensure_ascii=False, separators=(",", ":"))),
              ("TUT", json.dumps(tut, ensure_ascii=False, separators=(",", ":"))),
              ("PROJD", json.dumps(proj, ensure_ascii=False, separators=(",", ":"))),
              ("HEALTH", json.dumps(health, ensure_ascii=False, separators=(",", ":")))]
    data_js = "// 由 tools/build.py 生成，勿手改\n" + \
              "\n".join("const %s = %s;" % (k, v) for k, v in _pairs) + "\n"
    (DIST / "bank-data.js").write_text(data_js, encoding="utf-8")

    chunks = {}
    for i, q in enumerate(qs):
        chunks.setdefault(i // CHUNK, {})[q["id"]] = q.get("html") or ""
    for ci, mp in chunks.items():
        body = "window.__CARDS__ = Object.assign(window.__CARDS__ || {}, %s);\n" % json.dumps(
            mp, ensure_ascii=False, separators=(",", ":"))
        (DIST / ("bank-cards-%d.js" % ci)).write_text(
            "// 由 tools/build.py 生成，勿手改\n" + body, encoding="utf-8")
    (DIST / "bank-data.js").open("a", encoding="utf-8").write(
        "window.__CHUNK_COUNT__ = %d;\n" % len(chunks))
    (DIST / "bank-data.js").open("a", encoding="utf-8").write(
        "window.__DATAV__ = \"%s\";\n" % hashlib.sha256(data_js.encode("utf-8")).hexdigest()[:8])
    return data_js


def _write_radar_js(radar):
    """岗位雷达 + 校招 JD 库（按需加载，题库首屏不依赖）。"""
    jd_src = ROOT / "sources" / "jd_feed.json"
    jdfeed = {"updated": None, "jobs": []}
    if jd_src.exists():
        try:
            raw = json.loads(jd_src.read_text(encoding="utf-8"))
            jdfeed = {"updated": raw.get("updated") or raw.get("built_at") or raw.get("generated_at"),
                      "jobs": [{"c": j.get("company") or "", "t": j.get("title") or "",
                                "ci": j.get("city") or "", "u": j.get("url") or "",
                                "s": j.get("source") or "",
                                "f": _jd_family(j.get("title") or "")} for j in raw.get("jobs") or []
                               if j.get("title")]}
        except Exception:
            pass
    (DIST / "radar-data.js").write_text(
        "// 由 tools/build.py 生成，勿手改\nwindow.__RADAR__ = "
        + json.dumps(radar, ensure_ascii=False, separators=(",", ":")) + ";\n"
        + "window.__JDFEED__ = "
        + json.dumps(jdfeed, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8")


def _write_search_js(qs):
    """检索文本（搜索与 html 分块解耦，首次搜索时加载）。"""
    search_map = {}
    for q in qs:
        txt = " ".join([q.get("title") or "", q["id"], " ".join(q.get("tags") or []),
                        q.get("sub") or "", q.get("moduleName") or "", (q.get("plain") or "")[:300]])
        search_map[q["id"]] = " ".join(txt.split()).lower()
    (DIST / "bank-search.js").write_text(
        "// 由 tools/build.py 生成，勿手改\nwindow.__SEARCH__ = %s;\n" % json.dumps(
            search_map, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def main() -> int:
    qs = load_questions()
    if not qs:
        print("content/ 下没有题卡")
        return 1
    DIST.mkdir(parents=True, exist_ok=True)

    # F1 相关题互链：tags 交集 top3，build 期预计算（前端零成本）
    for q in qs:
        my = set(q.get("tags") or [])
        rel = []
        if my:
            scored = []
            for x in qs:
                if x is q:
                    continue
                inter = len(my & set(x.get("tags") or []))
                if inter:
                    scored.append((-inter, x["id"]))
            scored.sort()
            rel = [i for _, i in scored[:3]]
        q["related"] = rel

    modcnt = {}
    for q in qs:
        modcnt[q["module"]] = modcnt.get(q["module"], 0) + 1
    modopts = "\n".join(
        f'<option value="{m}" data-count="{modcnt[m]}">{MODULE_NAME[m]}</option>'
        for m in MODULE_ORDER if any(q["module"] == m for q in qs))

    # 公司 / 岗位口径：companies/targets.json，缺失时降级为空，不影响构建
    tj = ROOT / "companies" / "targets.json"
    targets = json.loads(tj.read_text(encoding="utf-8")) if tj.exists() else {
        "always": [], "roles": [], "companies": []}
    coopts = "\n".join(f'<option value="{html.escape(c["name"], quote=True)}">'
                       f'{html.escape(c["name"])}</option>'
                       for c in targets.get("companies", []))
    rlopts = "\n".join(f'<option value="{html.escape(r["key"], quote=True)}">'
                       f'{html.escape(r["name"])}</option>'
                       for r in targets.get("roles", []))

    # 岗位三层体系的中层：具体岗位模板（权重 + JD 依据）
    pj = ROOT / "companies" / "job_profiles.json"
    profiles = json.loads(pj.read_text(encoding="utf-8")).get("profiles", []) if pj.exists() else []
    profopts = "\n".join(f'<option value="{html.escape(p["id"], quote=True)}">'
                         f'{html.escape(p["name"])}</option>' for p in profiles)

    # 岗位收藏种子（gen_jobs.py 由 job_profiles 生成；网页上人工添加的存 localStorage）
    jo = ROOT / "companies" / "jobs.json"
    jobs = json.loads(jo.read_text(encoding="utf-8")).get("jobs", []) if jo.exists() else []

    # 岗位雷达快照（tools/job_radar.py 定时产出；缺失时降级为空）
    rr = ROOT / "sources" / "jobs_radar.json"
    radar = json.loads(rr.read_text(encoding="utf-8")) if rr.exists() else {"jobs": []}

    # V1.8 全量公司池（含未接入的源），供「🏢 公司」视图展示全部公司
    cp = ROOT / "companies" / "radar_companies.json"
    pool = json.loads(cp.read_text(encoding="utf-8")).get("companies", []) if cp.exists() else []

    # 总部城市推定表（A1：仅展示层兜底；city 是雷达岗位键成分，永不写回 jobs_radar.json）
    hj = ROOT / "companies" / "hq_city.json"
    hqc = json.loads(hj.read_text(encoding="utf-8")).get("cities", {}) if hj.exists() else {}

    # 牛客同步数据：面经索引（公开帖，含题目与原帖链接）+ 公司真题卷元数据（不抓题干）
    nc = {"experiences": [], "papers": []}
    ne = ROOT / "sources" / "nowcoder_experiences.jsonl"
    if ne.exists():
        nc["experiences"] = [json.loads(x) for x in
                             ne.read_text(encoding="utf-8").splitlines() if x.strip()]
    npp = ROOT / "sources" / "nowcoder_papers.csv"
    if npp.exists():
        with npp.open(encoding="utf-8-sig", newline="") as f:
            nc["papers"] = list(csv.DictReader(f))

    # 牛客面试宝典考点地图（sources/tutorial_map.json）：章/节 → 命中题号，
    # 在构建期算好，页面「章题数」与点进去的筛选结果完全一致
    def _rule_hit(q, rule):
        if not rule:
            return False
        if "modules" in rule and q["module"] not in rule["modules"]:
            return False
        if "subs" in rule and (q.get("sub") or "") not in rule["subs"]:
            return False
        if "terms" in rule:
            # 只匹配 标题 + 标签 + 子方向：正文里「加锁/梯度/期望」这类词太泛，
            # 会把无关题全卷进来（曾把数据库算成 113 题）
            hay = " ".join([q.get("title") or "", q.get("sub") or "",
                            " ".join(q.get("tags") or [])]).lower()
            if not any(t.lower() in hay for t in rule["terms"]):
                return False
        return True

    tut = {"note": "", "tutorials": [], "practice": []}
    tp = ROOT / "sources" / "tutorial_map.json"
    if tp.exists():
        tut = json.loads(tp.read_text(encoding="utf-8"))
        for t in tut["tutorials"]:
            for ch in t["chapters"]:
                ch["ids"] = [q["id"] for q in qs if _rule_hit(q, ch.get("rule"))]
                for sec in ch.get("sections", []):
                    r = sec.get("rule")
                    sec["ids"] = [q["id"] for q in qs if _rule_hit(q, r)] if r else None
                ch["weak"] = sum(1 for q in qs
                                 if q["id"] in set(ch["ids"]) and q["priority"] == "P0")

    # 项目证据档案：技能栈 → 题库项目深挖题量，供「工程证据」维度使用
    proj = {"projects": []}
    pp = ROOT / "companies" / "projects.json"
    if pp.exists():
        proj = json.loads(pp.read_text(encoding="utf-8"))
        sub_n = {}
        for q in qs:
            if q["module"] == "project":
                sub_n[q.get("sub") or ""] = sub_n.get(q.get("sub") or "", 0) + 1
        for pr in proj.get("projects", []):
            pr["interview_count"] = sub_n.get(pr.get("sub") or "", 0)

    # 系统健康：数据质量指标（构建期），页面只负责展示 + 补运行时项
    from datetime import date as _date
    jl = radar.get("jobs", []) if isinstance(radar, dict) else []
    hq = {"total": len(qs),
          "dup_id": len(qs) - len({q["id"] for q in qs}),
          "no_answer": sum(1 for q in qs if q.get("status") not in ("answered", "verified")),
          "no_source": sum(1 for q in qs if not (q.get("sourceRef") or q.get("sourceType"))),
          "p0": sum(1 for q in qs if q.get("priority") == "P0")}
    hjob = {"total": len(jl),
            "jd": sum(1 for j in jl if (j.get("jd") or "").strip()),
            "city_unknown": sum(1 for j in jl
                                if "待核实" in (j.get("city") or "")
                                and j.get("company") not in hqc),
            "city_inferred": sum(1 for j in jl
                                 if "待核实" in (j.get("city") or "")
                                 and j.get("company") in hqc),
            "class_low": sum(1 for j in jl if j.get("class_conf") == "low"),
            "family_low": sum(1 for j in jl if j.get("family_conf") == "low"),
            "non_tech": sum(1 for j in jl if j.get("tech_relevant") is False),
            "req_known": sum(1 for j in jl if (j.get("req") or {}).get("education")
                             or (j.get("req") or {}).get("grad_range")),
            "suspect": sum(1 for j in jl if j.get("status") == "suspect"),
            "sources_ok": sum(1 for x in radar.get("sources", []) if x.get("status") == "success"),
            "sources": len(radar.get("sources", [])),
            "updated": (radar.get("updated") or "")[:19]}
    hco = {"entries": len(pool),
           "enabled": sum(1 for c in pool if c.get("enabled")),
           "no_url": sum(1 for c in pool
                         if not (c.get("career_url") or (c.get("source") or {}).get("url")))}
    _exps = nc.get("experiences") or []
    hnc = {"exps": len(_exps), "papers": len(nc.get("papers") or []),
           "quotes": sum(len(e.get("highlights") or []) for e in _exps),
           "refs": sum(1 for e in _exps for h in (e.get("highlights") or []) if h.get("ref")),
           "last": max([(e.get("collected_at") or "")[:10] for e in _exps] or [""])}
    checks = []
    def _chk(name, status, detail):
        checks.append({"name": name, "status": status, "detail": detail})
    _chk("题库 ID 唯一", "ok" if hq["dup_id"] == 0 else "bad", f"重复 {hq['dup_id']} 个")
    _chk("题卡全部有答案", "ok" if hq["no_answer"] == 0 else "bad",
         f"{hq['total'] - hq['no_answer']} / {hq['total']} 已答")
    _chk("每题有来源", "ok" if hq["no_source"] == 0 else "warn", f"缺来源 {hq['no_source']} 题")
    # P1 数据可信：证据分级透明化 + 核心公司真实面经缺口
    _evc = {"S1": 0, "S2": 0, "S3": 0, "S4": 0}
    for q in qs:
        _k = q.get("evidence", "S4")
        _evc[_k] = _evc.get(_k, 0) + 1
    _ev4 = _evc.get("S4", 0)
    _chk("证据分级", "ok" if _ev4 * 100 <= hq["total"] * 20 else "warn",
         f"S1 官方 {_evc.get('S1',0)} · S2 一手 {_evc.get('S2',0)} · S3 社区 {_evc.get('S3',0)} · S4 预测 {_ev4}（{_ev4*100//max(1, hq['total'])}%）")
    _zero = []
    for _c in targets.get("companies", []):
        if _c.get("tier") != "core":
            continue
        _real = sum(1 for q in qs
                    if any((a or "").split("·")[0] == _c["name"]
                           for a in (q.get("appearances") or [])))
        if _real == 0:
            _zero.append(_c["name"])
    _chk("核心公司真实面经", "ok" if not _zero else "warn",
         ("真实面经 0 道：" + "、".join(_zero)) if _zero else "核心公司均有真实面经")
    _chk("采集源成功率", "ok" if hjob["sources_ok"] >= hjob["sources"] * 0.9 else "warn",
         f"{hjob['sources_ok']} / {hjob['sources']} 成功")
    try:
        _age = (_date.today() - _date.fromisoformat(hjob["updated"][:10])).days
    except Exception:
        _age = 999
    _chk("岗位快照新鲜度", "ok" if _age <= 2 else ("warn" if _age <= 7 else "bad"),
         f"{hjob['updated'][:10] or '无快照'}（{_age} 天前）")
    _chk("JD 原文完整率", "ok" if hjob["total"] and hjob["jd"] / hjob["total"] >= 0.9 else "warn",
         f"{hjob['jd']} / {hjob['total']}（{round(hjob['jd'] / max(1, hjob['total']) * 100)}%）")
    _chk("岗位城市完整", "ok" if hjob["city_unknown"] == 0 else "warn",
         f"真未知 {hjob['city_unknown']} · 总部城市推定补齐 {hjob['city_inferred']} / {hjob['total']}（推定≠雇主声明，公司可改 hq_city.json）")
    _chk("招聘条件可抽取", "ok" if hjob["total"] and hjob["req_known"] / hjob["total"] >= 0.6 else "warn",
         f"{hjob['req_known']} / {hjob['total']}（其余「未说明」，不当成符合）")
    _chk("岗位族待复核", "ok" if hjob["family_low"] <= hjob["total"] * 0.3 else "warn",
         f"{hjob['family_low']} 岗未归入五大目标族")
    _chk("非技术岗隔离", "ok", f"{hjob['non_tech']} 岗默认隐藏（可切「含非技术岗」）")
    _chk("公司入口完整", "ok" if hco["no_url"] == 0 else "warn",
         f"{hco['entries']} 条 / 启用 {hco['enabled']} 源 / 缺入口 {hco['no_url']}")
    _chk("面经题号关联", "ok" if hnc["refs"] else "warn",
         f"{hnc['exps']} 篇 · {hnc['quotes']} 条原文 · 命中题号 {hnc['refs']} 条")
    health = {"built_at": __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M"),
              "q": hq, "job": hjob, "co": hco, "nc": hnc, "checks": checks}

    anki_path = _write_anki(qs)


    # 剥离仅 Anki 需要的大字段，防止 bank-data.js 膨胀（口述答案全文 1.7MB 级）
    for q in qs:
        q.pop("talk", None)
        q.pop("follows", None)
    # 数据落盘拆成三个纯函数（P1 拆分 main）：数据/分块、雷达+JD、检索文本
    data_js = _write_card_js(qs, targets, profiles, jobs, hqc, pool, nc, tut, proj, health)
    _write_radar_js(radar)
    # A1 FSRS：vendored ts-fsrs 5.4.2 UMD 进 dist（window.FSRS），bank.html 在 bank-data.js 之前加载
    shutil.copy2(Path(__file__).resolve().parent.parent / "vendor" / "ts-fsrs" / "dist_index.umd.js",
                 DIST / "fsrs-5.4.2.umd.js")
    _write_search_js(qs)

    out = (PAGE
                .replace("__PROFOPTS__", profopts)
                .replace("__COOPTS__", coopts)
                .replace("__RLOPTS__", rlopts)
                .replace("__MODOPTS__", modopts)
                .replace("__COUNT__", str(len(qs))))

    target = DIST / "bank.html"

    out = _write_pwa(out, target, data_js, qs, radar)


    from collections import Counter
    c_mod = Counter(q["module"] for q in qs)
    c_pri = Counter(q["priority"] for q in qs)
    c_st = Counter(q["status"] for q in qs)
    print(f"生成 {target}  ({target.stat().st_size/1024:.0f} KB)")
    print(f"生成 {anki_path}  ({len(qs)} 行)")
    print(f"题数 {len(qs)}   " + "  ".join(f"{k}:{v}" for k, v in sorted(c_pri.items())))
    print("已答 {} / 待补充 {}".format(
        sum(v for k, v in c_st.items() if k != "indexed"), c_st.get("indexed", 0)))
    print("\n模块分布：")
    for m in MODULE_ORDER:
        if c_mod.get(m):
            print(f"  {MODULE_NAME[m]:<8}{c_mod[m]:>4}")
    try:
        import experiences  # 同目录：面经速览页
        experiences.gen()
    except Exception as exc:  # 面经源缺失不应阻断题库构建
        print(f"面经速览页生成跳过：{exc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
