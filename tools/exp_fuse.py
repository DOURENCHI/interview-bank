import io,json,re,glob,sys
sys.path.insert(0,"tools")
import experiences
rows=experiences.load()
card_ans={}
for f in glob.glob("content/*/Q-*.md"):
    t=io.open(f,encoding="utf-8").read()
    mid=re.search(r"^id:\s*(Q-\d+)",t,re.M)
    if not mid: continue
    secs=re.split(r"^##\s*",t,flags=re.M)
    d={}
    for s in secs:
        m=re.match(r"([^\n]+)",s)
        if m: d[m.group(1).strip()]=s[len(m.group(1)):].strip()
    parts=[d.get(k,"") for k in ("口述答案","讲深一层")]
    txt="\n\n".join(x for x in parts if x).strip()
    txt=re.sub(r"!\[[^\]]*\]\([^)]*\)","",txt); txt=re.sub(r"\n{3,}","\n\n",txt).strip()
    if txt: card_ans[mid.group(1)]=txt
model={}
for line in io.open("sources/exp_answers.jsonl",encoding="utf-8"):
    if line.strip():
        o=json.loads(line); model[o["q"]]=o["ans"]
out=[]; used_card=used_model=none=0
for r in rows:
    q=r.get("q"); sim=r.get("sim") or 0; ref=r.get("refid") or ""
    txt=None; src=None
    if sim>=0.9 and ref in card_ans:
        t=card_ans[ref]
        if len(t)>=80:
            txt=t[:450].rstrip()+"…"; src="card"; used_card+=1
    if not txt and q in model:
        txt=model[q]; src="model"; used_model+=1
    if not txt: none+=1; continue
    out.append({"q":q,"co":r.get("co",""),"job":r.get("job",""),"n":r.get("n",1),"ans":txt,"src":src})
io.open("sources/exp_answers.jsonl","w",encoding="utf-8",newline="\n").write("\n".join(json.dumps(x,ensure_ascii=False) for x in out)+"\n")
print("fused",len(out),"card",used_card,"model",used_model,"none",none)
