#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把牛客专项采集结果生成「本地私有」刷题页。

输入  _scratch/nc_cpp_q.jsonl（collect 脚本产出，每行一题）
输出  dist/_nc_cpp.html（dist/_*.html 已在 .gitignore，不进公开仓库）

只在本机用，不做发布。题干/解析版权归牛客，采集仅自用。
"""
from __future__ import annotations

import html as H
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "_scratch" / "nc_cpp_q.jsonl"
OUT = ROOT / "dist" / "_nc_cpp.html"


def clean(s: str) -> str:
    s = s or ""
    s = re.sub(
        r'<pre[^>]*class="[^"]*lang-([a-zA-Z0-9]+)[^"]*"[^>]*>(.*?)</pre>',
        lambda m: "\n```" + m.group(1) + "\n" + H.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip() + "\n```\n",
        s, flags=re.S)
    s = re.sub(
        r"<pre[^>]*>(.*?)</pre>",
        lambda m: "\n```\n" + H.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() + "\n```\n",
        s, flags=re.S)
    s = re.sub(r'<img[^>]*src="([^"]+)"[^>]*>', lambda m: "![](" + m.group(1) + ")", s)
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"</(div|p|li|h[1-6])>", "\n", s)
    s = re.sub(r"<li[^>]*>", "- ", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = H.unescape(s)
    s = re.sub(r"[ \t]+\n", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def plain(s: str) -> str:
    """题干压成一行，给搜索用"""
    return re.sub(r"\s+", " ", s or "").strip()


def build() -> int:
    rows = []
    for line in io.open(SRC, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        opts = r.get("options") or []
        rows.append({
            "qid": r.get("qid"),
            "type": r.get("type"),
            "title": plain(clean(r.get("content") or r.get("title") or "")),
            "options": [{"t": plain(clean(o.get("text") or "")), "ok": bool(o.get("correct"))} for o in opts],
            "answer": plain(clean(r.get("referenceAnswer") or "")),
            "analysis": clean(r.get("analysis") or ""),
            "tags": [t for t in (r.get("tags") or []) if t],
        })
    rows.sort(key=lambda r: (r["type"] != 1, r["qid"]))
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    from collections import Counter
    freq = Counter(t for r in rows for t in r["tags"]
                   if not re.fullmatch(r"\d{4}", t) and len(t) <= 12 and not t.endswith("工程师"))
    tags = [t for t, _ in freq.most_common(30)]
    tag_json = json.dumps(tags, ensure_ascii=False)

    tmpl = """<!DOCTYPE html>
<html lang="zh-CN" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>牛客 C++ 专项 · 本地题库</title>
<style>
:root{--bg:#0B0F14;--paper:#11161D;--soft:#161D26;--line:#26303B;--hair:#22303C;
 --ink:#E4DFD4;--muted:#9AA6B2;--accent:#E8B04B;--ok:#5FBF8F;--bad:#E06C5A;
 --mono:ui-monospace,"Cascadia Mono",Consolas,monospace;--sans:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
html[data-theme=light]{--bg:#FAF7F0;--paper:#FFFFFF;--soft:#F4EFE4;--line:#E4DCCB;--hair:#E8E0CF;
 --ink:#2A2620;--muted:#6B6357;--accent:#B4771B;--ok:#1E7F5C;--bad:#B33B2A}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:14.5px/1.7 var(--sans);
 font-variant-numeric:tabular-nums}
header{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 88%,transparent);
 backdrop-filter:blur(8px);border-bottom:1px solid var(--hair);padding:12px 18px}
.h1{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
.h1 b{font-size:16px}
.h1 .n{font:12px var(--mono);color:var(--muted)}
.only{font:11.5px var(--mono);color:var(--bad);border:1px solid var(--bad);border-radius:20px;
 padding:1px 8px;opacity:.85}
.bar{display:flex;gap:8px;margin-top:8px;flex-wrap:wrap;align-items:center}
input[type=search]{flex:1 1 260px;min-width:0;background:var(--paper);border:1px solid var(--line);
 color:var(--ink);border-radius:8px;padding:7px 11px;font:13.5px var(--sans)}
select,.tbtn{background:var(--paper);border:1px solid var(--line);color:var(--ink);border-radius:8px;
 padding:6px 10px;font:12.5px var(--sans);cursor:pointer}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}
.chip{font:11.5px var(--mono);border:1px solid var(--hair);border-radius:20px;padding:2px 9px;
 color:var(--muted);cursor:pointer;background:transparent}
.chip.on{color:var(--bg);background:var(--accent);border-color:var(--accent)}
main{max-width:980px;margin:0 auto;padding:14px 18px 60px}
.card{background:var(--paper);border:1px solid var(--hair);border-radius:12px;padding:14px 16px;
 margin-top:12px}
.meta{display:flex;gap:8px;align-items:center;flex-wrap:wrap;font:11.5px var(--mono);color:var(--muted)}
.tp{border:1px solid var(--hair);border-radius:5px;padding:0 5px}
.tp.m{color:var(--accent);border-color:var(--accent)}
.q{margin:8px 0 0;font-size:15.5px;line-height:1.75;white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-word}
.q code,.an code,.oli code{font:12.5px var(--mono);background:var(--soft);border-radius:4px;padding:0 4px}
.q pre,.an pre{font:12.5px/1.6 var(--mono);background:var(--soft);border:1px solid var(--hair);
 border-radius:8px;padding:8px 10px;overflow:auto;max-width:100%}
.olist{margin:10px 0 0;padding:0;list-style:none;display:grid;gap:6px}
.oli{display:flex;gap:8px;align-items:flex-start;border:1px solid var(--hair);border-radius:8px;
 padding:6px 10px;background:transparent;overflow-wrap:anywhere;word-break:break-word}
.oli b{font:11.5px var(--mono);color:var(--muted);min-width:14px}
.oli.ok{border-color:var(--ok)}
.oli.ok b,.oli.ok .t{color:var(--ok)}
.ans{margin-top:10px;border-top:1px dashed var(--hair);padding-top:8px;display:none}
.card.open .ans{display:block}
.ans .lab{font:11.5px var(--mono);color:var(--accent)}
.an{white-space:pre-wrap;margin-top:4px;overflow-wrap:anywhere;word-break:break-word}
.btns{display:flex;gap:8px;margin-top:10px}
.mini{background:transparent;border:1px solid var(--line);color:var(--muted);border-radius:7px;
 padding:4px 10px;font:12px var(--sans);cursor:pointer}
.mini:hover{color:var(--ink);border-color:var(--accent)}
a{color:var(--accent);text-decoration:none}
.empty{color:var(--muted);text-align:center;padding:40px 0}
@media(max-width:700px){header{padding:10px 12px}main{padding:10px 12px 50px}
 .card{padding:12px}.q{font-size:15px}}
</style>
</head>
<body>
<header>
  <div class="h1"><b>牛客 C++ 专项 · 本地题库</b><span class="n" id="stat"></span>
    <span class="only">私有 · 不发布</span>
    <button class="tbtn" id="theme" style="margin-left:auto">切换主题</button></div>
  <div class="bar">
    <input type="search" id="q" placeholder="搜题干 / 解析 / 标签…">
    <select id="type"><option value="all">全部题型</option><option value="1">单选</option><option value="2">多选</option></select>
    <select id="tag"><option value="all">全部标签</option></select>
  </div>
  <div class="chips" id="chips"></div>
</header>
<main id="list"></main>
<script>
const DATA=__DATA__, TAGS=__TAGS__;
const $=id=>document.getElementById(id);
let st={q:"",type:"all",tag:"all"};
function esc(s){return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")}
function md(s){
  s=esc(s);
  s=s.replace(/```([a-zA-Z0-9]*)\\n([\\s\\S]*?)```/g,(m,l,c)=>"<pre>"+c+"</pre>");
  s=s.replace(/`([^`]+)`/g,"<code>$1</code>");
  s=s.replace(/\\*\\*([^*]+)\\*\\*/g,"<strong>$1</strong>");
  s=s.replace(/!\\[\\]\\((https?:[^)]+)\\)/g,'<img src="$1" loading="lazy" referrerpolicy="no-referrer" style="max-width:100%;border-radius:8px;margin:6px 0">');
  return s;
}
const L="ABCDEFGH";
function card(r,i){
  const opts=r.options.map((o,j)=>`<li class="oli ${o.ok?"ok":""}"><b>${L[j]||j+1}</b><span class="t">${md(o.t)}</span></li>`).join("");
  const ok=r.options.map((o,j)=>o.ok?(L[j]||j+1):null).filter(Boolean).join(" ");
  const tp=r.type===2?"多选":"单选";
  const tags=r.tags.map(t=>`<span class="tp">${esc(t)}</span>`).join("");
  const ans = r.analysis ? md(r.analysis) : "（原题无解析）";
  return `<article class="card" data-i="${i}">
    <div class="meta"><span class="tp ${r.type===2?"m":""}">${tp}</span>${tags}
      <span>#${r.qid}</span><a href="https://www.nowcoder.com/questionTerminal/${r.qid}" target="_blank" rel="noreferrer">看原题</a></div>
    <div class="q">${md(r.title)}</div>
    ${opts?`<ul class="olist">${opts}</ul>`:""}
    <div class="btns"><button class="mini" data-t="an">${ok?"看解析（答案 "+ok+"）":"看解析"}</button></div>
    <div class="ans"><span class="lab">正确答案：${ok||"-"}</span><div class="an">${ans}</div></div>
  </article>`;
}
function render(){
  const qs=st.q.trim().toLowerCase();
  const hit=DATA.filter(r=>{
    if(st.type!=="all"&&String(r.type)!==st.type)return false;
    if(st.tag!=="all"&&!r.tags.includes(st.tag))return false;
    if(!qs)return true;
    return (r.title+" "+r.analysis+" "+r.tags.join(" ")+" "+r.qid).toLowerCase().includes(qs);
  });
  $("stat").textContent=`${hit.length} / ${DATA.length} 题`;
  $("list").innerHTML=hit.length?hit.map(card).join(""):`<div class="empty">没有匹配的题</div>`;
}
$("q").oninput=e=>{st.q=e.target.value;render()};
$("type").onchange=e=>{st.type=e.target.value;render()};
$("tag").onchange=e=>{st.tag=e.target.value;render()};
$("theme").onclick=()=>{const h=document.documentElement;h.dataset.theme=h.dataset.theme==="dark"?"light":"dark";localStorage.ncTheme=h.dataset.theme};
if(localStorage.ncTheme)document.documentElement.dataset.theme=localStorage.ncTheme;
const tsel=$("tag");TAGS.forEach(t=>{const o=document.createElement("option");o.value=t;o.textContent=t;tsel.appendChild(o)});
const chips=$("chips");["all",...TAGS.slice(0,12)].forEach(t=>{
  const b=document.createElement("button");b.className="chip"+(t==="all"?" on":"");b.textContent=t==="all"?"全部标签":t;
  b.onclick=()=>{st.tag=t;[...chips.children].forEach(c=>c.classList.toggle("on",c===b));tsel.value=t;render()};
  chips.appendChild(b);
});
$("list").addEventListener("click",e=>{
  const b=e.target.closest("[data-t=an]");if(!b)return;
  b.closest(".card").classList.toggle("open");
});
render();
</script>
</body>
</html>
"""
    html = tmpl.replace("__DATA__", data).replace("__TAGS__", tag_json)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    io.open(OUT, "w", encoding="utf-8").write(html)
    size = len(html.encode("utf-8"))
    print(f"写出 {OUT}（{len(rows)} 题，{size/1024:.0f} KB）")
    return 0


if __name__ == "__main__":
    sys.exit(build())
