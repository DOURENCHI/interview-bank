import re
# -*- coding: utf-8 -*-
"""生成 dist/experiences.html：牛客面经题目速览（题面+来源+库内对应，无答案）。"""
import csv, io, json, html
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "sources" / "nowcoder_questions.csv"
OUT = ROOT / "dist" / "experiences.html"


def load_title_index():
    """题干标题 -> 题号（用于把面经里的「库内对应」变成可点的深链）。"""
    idx = {}
    import re, glob
    for p in glob.glob(str(ROOT / "content" / "*" / "Q-*.md")):
        t = io.open(p, encoding="utf-8").read()
        mid = re.search(r"^id:\s*(Q-\d+)", t, re.M)
        mt = re.search(r"^title:\s*(.+)$", t, re.M)
        if mid and mt:
            idx.setdefault(mt.group(1).strip(), mid.group(1))
    return idx


def norm(s):
    import re
    return re.sub(r"[\s，。？！、：；（）()\[\]【】“”\"'—·.?!,:;]+", "", s or "")


# 流程题（非知识型）：只按短语级命中（WB 复核后收窄，避免误伤技术题）
FLOW_KW = [
    "自我介绍", "介绍一下自己", "项目介绍", "介绍一下项目", "介绍一个项目",
    "为什么选这个", "为什么选择这个", "为什么想来", "为什么离职", "职业规划",
    "期望薪资", "期望薪", "薪资", "待遇", "反问", "有什么问", "优缺点",
    "最大的缺点", "最大的优点", "性格", "兴趣爱好", "加班", "最有成就感",
    "最失败", "最成功", "学习方法", "学习路线", "团队协作", "简历",
    "base 地", "秋招", "春招", "求职", "投递",
    "双非", "逆袭", "后来怎么", "后来如何", "怎么调整的", "后续怎么", "怎么准备", "如何准备", "面试准备", "面试经验", "上岸", "考研", "读研", "学历", "怎么学的",
]


def is_flow(q):
    s = (q or "").lower()
    return any(k in s for k in FLOW_KW)


def load():
    title_idx = load_title_index()
    norm_idx = {norm(k): v for k, v in title_idx.items()}
    rows = []
    with io.open(SRC, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            q = (r.get("题目摘要") or "").strip()
            if not q:
                continue
            try:
                sim = float(r.get("与库内最高相似") or 0)
            except ValueError:
                sim = 0.0
            try:
                cnt = int(r.get("出现次数") or 0)
            except ValueError:
                cnt = 0
            ref = (r.get("库内题号对应") or "").strip()
            refid = title_idx.get(ref) or norm_idx.get(norm(ref)) or ""
            rows.append({
                "q": q,
                "n": cnt,
                "t": (r.get("类型") or "").strip(),
                "co": (r.get("公司") or "").strip(),
                "job": (r.get("岗位") or "").strip(),
                "round": (r.get("轮次") or "").strip(),
                "sim": round(sim, 2),
                "ref": ref,
                "refid": refid,
                "kind": "flow" if is_flow(q) else "tech",
                "url": (r.get("原帖链接") or "").strip(),
            })
    # 模型整理的参考答案（_scratch/exp_answers.jsonl，按题面原文匹配）
    amap = {}
    srcmap = {}
    ansfile = ROOT / "sources" / "exp_answers.jsonl"
    if ansfile.exists():
        for line in io.open(ansfile, encoding="utf-8"):
            try:
                a = json.loads(line)
                amap[a["q"]] = a.get("ans", "")
                srcmap[a["q"]] = a.get("src", "model")
            except Exception:
                pass
    load.ANSWERS = amap
    load.ANS_SRC = srcmap
    for r in rows:
        r["hasans"] = r["q"] in amap
        r["asrc"] = srcmap.get(r["q"], "")
    return rows


PAGE = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>面经速览 · 牛客题面</title>
<link rel="manifest" href="manifest.json">
<style>
:root{--bg:#f7f5f0;--fg:#1d2430;--card:#fffdf8;--line:#e3ddd1;--muted:#7c8189;--soft:#efe9dd;--acc:#2f6fb2;--chip:#eef3f9;}
html[data-theme=dark]{--bg:#11151b;--fg:#e6e9ee;--card:#171c24;--line:#2a3039;--muted:#9aa7b4;--soft:#1d232c;--acc:#6aa9e9;--chip:#1b2430;}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.7 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
header{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(8px);border-bottom:1px solid var(--line);padding:12px clamp(12px,4vw,32px)}
h1{font-size:18px;margin:0 0 2px}
.sub{font-size:12.5px;color:var(--muted)}
.wrap{padding:14px clamp(12px,4vw,32px) 60px;max-width:1100px;margin:0 auto}
.tools{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:10px 0 6px}
input[type=search],select{font:13.5px inherit;padding:7px 10px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--fg)}
input[type=search]{min-width:250px;flex:1 1 260px}
label.chk{font-size:13px;display:flex;gap:6px;align-items:center;color:var(--muted);cursor:pointer}
.stat{font-size:12.5px;color:var(--muted);margin:4px 0 12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:0 0 10px}
.q{font-weight:600;font-size:14.5px;margin:0 0 8px;white-space:pre-wrap;word-break:break-word}
.meta{display:flex;gap:6px;flex-wrap:wrap;align-items:center}
.tag{font-size:11.5px;padding:1px 8px;border-radius:999px;background:var(--chip);color:var(--acc);border:1px solid color-mix(in srgb,var(--acc) 25%,transparent)}
.tag.nt{background:transparent;color:var(--muted);border-color:var(--line)}
.tag.co{color:var(--fg);background:var(--soft);border-color:var(--line)}
a{color:var(--acc)}
.modal{position:fixed;inset:0;background:rgba(0,0,0,.74);backdrop-filter:blur(3px);display:none;align-items:center;justify-content:center;z-index:50;padding:20px}
.modal.on{display:flex}
.mbox{max-width:760px;width:100%;max-height:84vh;overflow:auto;background:var(--bg2,var(--bg,#11151b));border:1px solid var(--line);border-radius:14px;padding:18px 22px;font-size:14.5px;box-shadow:0 18px 60px rgba(0,0,0,.55)}
.mbox h3{margin:0 0 8px;font-size:16px}
.mbox .mmeta{font-size:12px;color:var(--muted);margin-bottom:10px}
.mbox pre{white-space:pre-wrap;font:inherit;margin:0}
.mbox .mans{margin-top:12px;padding:10px 12px;border-radius:10px;background:var(--chip)}
.mclose{float:right;cursor:pointer;color:var(--muted);font-size:18px;line-height:1}
a.mini{font-size:12px;text-decoration:none;border-bottom:1px dashed color-mix(in srgb,var(--acc) 50%,transparent)}
.empty{color:var(--muted);text-align:center;padding:50px 0}
#theme{position:fixed;right:16px;bottom:16px;border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:999px;padding:8px 12px;font:13px inherit;cursor:pointer}
.ans{margin:6px 0 0}
.ans summary{cursor:pointer;font-size:13px;color:#1d4ed8;user-select:none}
.more{text-align:center;margin:18px 0 6px}
.more button{cursor:pointer;border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:10px;padding:9px 18px;font:14px inherit}
.more button:hover{border-color:var(--acc)}
html[data-theme=dark] .ans summary{color:#7dd3fc}
.ans .txt{margin:6px 0 0;font-size:14px;line-height:1.65;color:#334155;background:rgba(59,130,246,.06);border-radius:10px;padding:10px 12px}
html[data-theme=dark] .ans .txt{color:#cbd5e1;background:rgba(125,211,252,.08)}
.hnav{display:flex;gap:8px;margin:0 0 10px}
.hnav a{font-size:13px;padding:5px 12px;border-radius:999px;border:1px solid var(--line);color:var(--muted);text-decoration:none;background:var(--soft)}
.hnav a:hover{color:var(--fg);border-color:var(--accent)}
.copybtn{margin-left:8px;font:11.5px inherit;border:1px solid var(--line);background:var(--card);color:var(--muted);border-radius:6px;padding:1px 8px;cursor:pointer}
.copybtn:hover{color:var(--fg);border-color:var(--acc)}
#coagg{margin:8px 0}
#coagg summary{cursor:pointer;font-size:13px;color:var(--muted)}
.cogrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(155px,1fr));gap:8px;margin:10px 0}
.cobtn{display:flex;justify-content:space-between;gap:6px;font:13px inherit;padding:7px 10px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--fg);cursor:pointer}
.cobtn.on{border-color:var(--acc);background:var(--chip)}
.cobtn i{color:var(--muted);font-style:normal;font-size:12px}
.cobtn em{color:var(--acc);font-style:normal;font-size:11px}
@media(max-width:700px){
  .wrap{padding:10px 10px 70px}
  input[type=search]{min-width:0;flex:1 1 100%}
  select{flex:1 1 calc(50% - 4px)}
  .q{font-size:14px}
  .card{padding:10px 12px}
  #theme{padding:6px 10px;right:12px;bottom:12px}
}
</style></head><body>
<header>
  <nav class="hnav"><a href="bank.html#home">🏠 首页</a><a href="bank.html#bank">📚 题库</a><a href="bank.html#jobs">💼 岗位</a><a href="experiences.html">🗂 面经</a></nav>
  <h1>🗂 面经速览（牛客）</h1>
  <div class="sub">题面来自公开面经帖；「参考答案」为模型按面经题面整理的面试口径（非面经原文、非官方答案），库内已有完整解析的题请点「库内第 X 题」跳转。</div>
</header>
<div class="wrap">
  <div class="tools">
    <input type="search" id="q" placeholder="搜题面 / 公司 / 岗位，如 中断、大疆、嵌入式">
    <select id="co"><option value="">全部公司</option></select>
    <select id="job"><option value="">全部岗位</option></select>
    <select id="round"><option value="">全部轮次</option></select>
    <select id="sort">
      <option value="n">按出现次数</option>
      <option value="sim">按相似度</option>
      <option value="q">按字面</option>
    </select>
    <label class="chk"><input type="checkbox" id="newonly"> 只看库里没有的</label>
    <label class="chk"><input type="checkbox" id="hasans"> 只看有参考答案</label>
    <label class="chk"><input type="checkbox" id="flow"> 含流程题（自我介绍/反问/薪资）</label>
  </div>
  <details id="coagg"></details>
  <div class="stat" id="stat"></div>
  <div id="list"></div>
</div>
<button id="theme">🌙 深色</button>
<script>
const DATA = __DATA__;
const $ = id => document.getElementById(id);
const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));function opt(id, key){ const vals=[...new Set(DATA.map(d=>d[key]).filter(Boolean))].sort((a,b)=>a.localeCompare(b,"zh"));
  const el=$(id); el.innerHTML='<option value="">'+el.options[0].textContent+'</option>'+vals.map(v=>`<option>${esc(v)}</option>`).join(''); }
let CO_ON='';
function coAgg(){
  const m=new Map();
  DATA.forEach(d=>{ String(d.co||'').split(/[\/、,，]/).map(x=>x.trim()).filter(Boolean).forEach(c=>{
    const o=m.get(c)||{n:0,a:0}; o.n++; if(d.hasans)o.a++; m.set(c,o); }); });
  const arr=[...m.entries()].sort((a,b)=>b[1].n-a[1].n);
  $('coagg').innerHTML=`<summary>🏢 按公司看（${arr.length} 家，点公司名筛选）</summary><div class="cogrid">`+
    arr.slice(0,80).map(([c,o])=>`<button class="cobtn" data-co="${esc(c)}">${esc(c)} <i>${o.n}</i>${o.a?`<em>${o.a} 答案`+'</em>':''}</button>`).join('')+`</div>`;
}
function draw(){
  const kw=$('q').value.trim().toLowerCase(), co=$('co').value, job=$('job').value, round=$('round').value, sort=$('sort').value, newonly=$('newonly').checked, hasans=$('hasans').checked, showFlow=$('flow').checked;
  let rows=DATA.filter(d=>{
    if(!showFlow && d.kind==='flow') return false;
    if(co && d.co!==co) return false;
    if(CO_ON && !String(d.co||'').includes(CO_ON)) return false;
    if(job && d.job!==job) return false;
    if(round && d.round!==round) return false;
    if(newonly && d.sim>=0.9) return false;
    if(hasans && !d.hasans) return false;
    if(kw){ const t=(d.q+' '+d.co+' '+d.job+' '+d.round+' '+d.t).toLowerCase(); if(!t.includes(kw)) return false; }
    return true;
  });
  if(sort==='n') rows.sort((a,b)=>b.n-a.n||b.sim-a.sim);
  else if(sort==='sim') rows.sort((a,b)=>b.sim-a.sim||b.n-a.n);
  else rows.sort((a,b)=>a.q.localeCompare(b.q,'zh'));
  const na=DATA.filter(d=>d.hasans).length;
  $('stat').textContent = `共 ${rows.length} 道题面（其中有参考答案 ${na} 道；库内 ${DATA.length} 道，来源 ${new Set(DATA.map(d=>d.url)).size} 篇面经帖）`;
  ROWS = rows; SHOWN = Math.min(PAGE, rows.length); paint();
}
function cardHtml(d, idx){
  const inner = d.refid ? `<a class="mini" data-card="${esc(d.refid)}" data-idx="${idx}" href="bank.html?v=__VER__&q=${esc(d.refid)}">库内 ${esc(d.refid)} · ${esc(d.ref.length>24?d.ref.slice(0,24)+'…':d.ref)}</a>`
                      : (d.sim>=0.9 && d.ref ? `<span class="tag nt" title="${esc(d.ref)}">库里已有相似题</span>` : `<span class="tag nt">库里暂无</span>`);
  return `<article class="card"><p class="q">${esc(d.q)}</p>${d.hasans?`<details class="ans" data-q="${esc(d.q)}" data-src="${d.asrc||'model'}"><summary>参考答案（${d.asrc==='card'?'题库卡解析整理':'模型整理'} · 非面经原文）<button class="copybtn" data-copy="${esc(d.q)}">复制</button></summary><div class="txt">点开加载参考答案…</div></details>`:''}<div class="meta">
      <span class="tag">出现 ${d.n} 次</span>
      ${d.sim?`<span class="tag">${d.sim>=0.9?'已覆盖':'相似 '+d.sim.toFixed(2)}</span>`:''}
      ${d.co?`<span class="tag co">${esc(d.co)}</span>`:''}
      ${d.job?`<span class="tag co">${esc(d.job)}</span>`:''}
      ${d.round?`<span class="tag co">${esc(d.round)}</span>`:''}
      ${inner}
      ${d.url?`<a class="mini" href="${esc(d.url)}" target="_blank" rel="noopener">原帖 ↗</a>`:''}
    </div></article>`;
}
let ROWS = [], SHOWN = 0, PAGE = 120, _moreT = 0;
function paint(){
  const body = ROWS.length
    ? ROWS.slice(0, SHOWN).map((d, idx) => cardHtml(d, idx)).join('')
      + (SHOWN < ROWS.length ? `<div class="more"><button id="more">载入更多（还有 ${ROWS.length - SHOWN} 条）</button></div>` : '')
    : '<div class="empty">没有匹配的题面</div>';
  $('list').innerHTML = body;
}
window.addEventListener('scroll', () => {
  if (!ROWS.length || SHOWN >= ROWS.length) return;
  const now = performance.now();
  if (now - _moreT < 120) return;
  if (window.innerHeight + window.scrollY < document.documentElement.scrollHeight - 700) return;
  _moreT = now; SHOWN = Math.min(SHOWN + PAGE, ROWS.length); paint();
}, { passive: true });
document.addEventListener('click', e => {
  if (e.target && e.target.id === 'more') { SHOWN = Math.min(SHOWN + PAGE, ROWS.length); paint(); }
});

['q','co','job','round','sort','newonly','hasans','flow'].forEach(id=>$(id).addEventListener('input',draw));
$('theme').onclick=()=>{ const d=document.documentElement.getAttribute('data-theme')==='dark';
  document.documentElement.setAttribute('data-theme', d?'light':'dark');
  localStorage.setItem('exp_theme', d?'light':'dark'); $('theme').textContent = d?'🌙 深色':'☀️ 浅色'; };
let _ansLoading=false,_ansReady=false;
function loadAns(cb){ if(_ansReady){cb();return;} if(window.EXP_ANS){_ansReady=true;cb();return;}
  if(_ansLoading){setTimeout(()=>loadAns(cb),150);return;} _ansLoading=true;
  const sc=document.createElement('script'); sc.src='exp-answers.js?v=__VER__';
  sc.onload=()=>{_ansReady=true;_ansLoading=false;cb();};
  sc.onerror=()=>{_ansLoading=false;};
  document.head.appendChild(sc); }
document.addEventListener('click',e=>{ const cb=e.target.closest('.cobtn'); if(cb){ const c=cb.dataset.co; CO_ON=(CO_ON===c?'':c);
  document.querySelectorAll('.cobtn').forEach(x=>x.classList.toggle('on', x.dataset.co===CO_ON)); draw(); return; } });
document.addEventListener('click',e=>{ const b=e.target.closest('.copybtn'); if(!b) return;
  e.preventDefault(); e.stopPropagation(); const q=b.getAttribute('data-copy');
  loadAns(()=>{ const t=(window.EXP_ANS||{})[q]; if(!t) return;
    const done=()=>{b.textContent='已复制';setTimeout(()=>{b.textContent='复制';},1200);};
    if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(done,done);}else done(); }); });
document.addEventListener('keydown',e=>{ if(e.key==='/' && document.activeElement!==$('q')){e.preventDefault();$('q').focus();} else if(e.key==='Escape' && document.activeElement===$('q')){ $('q').value=''; $('q').blur(); draw(); } });
document.addEventListener('toggle',e=>{ const d=e.target;
  if(!d||!d.classList||!d.classList.contains('ans')||!d.open) return;
  const q=d.getAttribute('data-q'); const box=d.querySelector('.txt');
  if(!box||box.dataset.filled==='1') return;
  box.textContent='加载中…';
  loadAns(()=>{ box.textContent=(window.EXP_ANS||{})[q]||'（暂无参考答案）'; box.dataset.filled='1'; });
},true);
const t0=localStorage.getItem('exp_theme'); if(t0!=='light'){document.documentElement.setAttribute('data-theme','dark');$('theme').textContent='☀️ 浅色';}
opt('co','co');opt('job','job');opt('round','round');coAgg();draw();
</script><div class="modal" id="cardmodal"><div class="mbox" id="cardbox"></div></div>
<script>
const CARDS = __CARDS__;
document.addEventListener('click', e => {
  const a = e.target.closest('a.mini[data-card]'); if (!a) return;
  const id = a.getAttribute('data-card'); const C = CARDS[id]; if (!C) return;
  e.preventDefault();
  const idx = parseInt(a.getAttribute('data-idx'), 10);
  const row = (idx >= 0 && DATA[idx] && DATA[idx].refid === id) ? DATA[idx] : null;
  let h = '<span class="mclose" id="mclose">✕</span><h3>' + esc(C.t) + '</h3>';
  h += '<div class="mmeta">' + esc(id) + (row && row.co ? ' · ' + esc(row.co) : '') + (row && row.job ? ' · ' + esc(row.job) : '') + '</div>';
  h += '<pre>' + esc(C.b) + '</pre>';
  if (row && row.hasans) { h += '<div class="mans"><b>参考答案（模型整理）</b><br><span class="manstxt" data-q="' + esc(row.q) + '">加载中…</span></div>'; setTimeout(()=>loadAns(()=>{ const all=[...document.querySelectorAll('.manstxt')]; const t=all.find(x=>x.getAttribute('data-q')===row.q); if(t) t.textContent=(window.EXP_ANS||{})[row.q]||'（暂无参考答案）'; }),0); }
  document.getElementById('cardbox').innerHTML = h;
  document.getElementById('cardmodal').classList.add('on');
});
document.getElementById('cardmodal').addEventListener('click', e => { if (e.target.id === 'cardmodal') e.currentTarget.classList.remove('on'); });
document.addEventListener('click', e => { if (e.target.id === 'mclose') document.getElementById('cardmodal').classList.remove('on'); });
document.addEventListener('keydown', e => { if (e.key === 'Escape') document.getElementById('cardmodal').classList.remove('on'); });
</script>
</body></html>"""


def gen():
    rows = load()
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    refs = {r.get("refid") for r in rows if r.get("refid")}
    cards = {}
    for f in (ROOT / "content").glob("*/Q-*.md"):
        txt = io.open(f, encoding="utf-8").read()
        mid = re.search(r"^id:\s*(Q-\d+)", txt, re.M)
        cid = mid.group(1) if mid else f.stem
        if cid not in refs:
            continue
        m = re.search(r"^title:\s*(.+)$", txt, re.M)
        title = (m.group(1).strip() if m else cid)
        body = txt.split("---", 2)[2] if txt.lstrip().startswith("---") else txt
        body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
        body = re.sub(r"^#{1,6}\s*", "", body, flags=re.M)
        body = body.replace("**", "").replace("```", "")
        body = re.sub(r"^\s*>\s?", "", body, flags=re.M)
        body = re.sub(r"\n{3,}", "\n\n", body).strip()
        cards[cid] = {"t": title, "b": body[:900]}
    cardsj = json.dumps(cards, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    missing = sorted(refs - set(cards))
    if missing:
        print(f"警告：{len(missing)} 个 refid 无内联卡（降级为整页跳转）")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    import time as _t
    AA = getattr(load, "ANSWERS", {})
    SS = getattr(load, "ANS_SRC", {})
    ansj = json.dumps(AA, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    srcj = json.dumps(SS, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    io.open(OUT.parent / "exp-answers.js", "w", encoding="utf-8", newline="\n").write(
        "window.EXP_ANS=" + ansj + ";window.EXP_SRC=" + srcj + ";")
    io.open(OUT, "w", encoding="utf-8", newline="\n").write(PAGE.replace("__DATA__", data).replace("__CARDS__", cardsj).replace("__VER__", str(int(_t.time()))))
    print(f"生成 {OUT.name}  ({OUT.stat().st_size/1024:.0f} KB, {len(rows)} 条)")
    return 0


if __name__ == "__main__":
    raise SystemExit(gen())
