# -*- coding: utf-8 -*-
"""为「面经速览」里库里没有的题生成简明参考答案（模型整理，非原文）。

用法：
  python tools/exp_answers.py --limit 100        # 只做前 100 条（预览）
  python tools/exp_answers.py                    # 全量（断点续跑，已存在答案跳过）
输出：_scratch/exp_answers.jsonl
"""
import io, os, re, csv, json, sys, time, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "sources" / "nowcoder_questions.csv"
OUT = ROOT / "sources" / "exp_answers.jsonl"
CRED = Path(r"C:\Users\DOUDOU\AppData\Roaming\dsh-desktop\harness\.credentials.yaml")

BASE = "https://api.llm.ustc.edu.cn/v1"
MODEL = "glm-5.3-flash"

try:
    from experiences import FLOW_KW  # 与面经页共用一份流程词表，避免两处漂移
except Exception:
    FLOW_KW = ["自我介绍", "介绍一下自己", "项目介绍", "介绍一下项目", "介绍一个项目",
               "为什么选这个", "为什么选择这个", "为什么想来", "为什么离职", "职业规划",
               "期望薪资", "期望薪", "薪资", "待遇", "反问", "有什么问", "优缺点",
               "最大的缺点", "最大的优点", "性格", "兴趣爱好", "加班", "最有成就感",
               "最失败", "最成功", "学习方法", "学习路线", "团队协作", "简历",
               "base 地", "秋招", "春招", "求职", "投递",
               "双非", "逆袭", "后来怎么", "后来如何", "怎么调整的", "后续怎么", "怎么准备", "如何准备", "面试准备", "面试经验", "上岸", "考研", "读研", "学历", "怎么学的"]


def key():
    env = os.environ.get("USTC_API_KEY")
    if env:
        return env.strip()
    t = io.open(CRED, encoding="utf-8").read()
    m = re.search(r"USTC_API_KEY:\s*(\S+)", t)
    if not m:
        raise SystemExit("找不到 USTC_API_KEY")
    return m.group(1).strip()


def load_gaps(limit=None, all_gaps=False, include_flow=False):
    rows, seen = [], set()
    with io.open(SRC, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            q = (r.get("题目摘要") or "").strip()
            if not q or q in seen:
                continue
            seen.add(q)
            try:
                sim = float(r.get("与库内最高相似") or 0)
            except ValueError:
                sim = 0.0
            if not all_gaps and sim >= 0.9:
                continue
            is_flow = any(k in q for k in FLOW_KW)
            if is_flow and not include_flow:
                continue
            rows.append({"q": q, "co": (r.get("公司") or "").strip(),
                         "job": (r.get("岗位") or "").strip(),
                         "n": int(r.get("出现次数") or 0),
                         "kind": "flow" if is_flow else "tech"})
            if limit and len(rows) >= limit:
                break
    return rows


def prompt(item):
    if item.get("kind") == "flow":
        return f"""你是资深校招面试教练，为下面这道**流程/HR 类面试题**写一段**简明参考回答**（中文，150-300 字）。

题目：{item['q']}
场景：{item['co']} · {item['job']} 面经里的真实提问

要求：
1. 给一个可直接口述的回答框架：先给结论/立场，再给 2-3 个支撑点，结尾一句收束；
2. 通用校招口径，用「我」的第一人称示例句式，但不编造具体公司、数字、经历细节，用「（可替换成你的真实经历）」标注需要本人填空的位置；
3. 避免空话套话堆砌，实用、真诚、简洁；
4. 如需表格，只能用不超过 3 行 × 3 列的小表，且表格后必须再写一句完整收束；
5. 只输出答案正文，不要标题、不要「答案：」前缀、不要 Markdown 代码块；全文以完整句子结尾，绝不许写到一半被截断。"""
    return f"""你是资深技术面试官，为下面这道真实面试题写一段**简明参考答案**（中文，150-350 字）。

题目：{item['q']}
来源：{item['co']} · {item['job']}（面经，只知题面，无标准答案）

要求：
1. 直接回答，先给结论/要点，再补 1-2 条关键原理或工程注意点；
2. 面试口径，可背诵，避免空话；
3. 不要编造具体数字、版本号或公司内部信息；不确定的地方用「通用做法是…」；
4. 如需表格，只能用不超过 3 行 × 3 列的小表，且表格后必须再写一句完整收束；
5. 只输出答案正文，不要标题、不要「答案：」前缀、不要 Markdown 代码块；全文以完整句子结尾，绝不许写到一半被截断。"""


def ask(item, k, retries=6):
    body = json.dumps({"model": MODEL, "temperature": 0.2,
                       "max_tokens": 2048,
                       "messages": [{"role": "user", "content": prompt(item)}]}).encode()
    req = urllib.request.Request(BASE + "/chat/completions", data=body,
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer " + k})
    for i in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                d = json.loads(resp.read().decode())
            msg = d["choices"][0].get("message") or {}
            txt = (msg.get("content") or "").strip()
            if not txt:
                raise RuntimeError(f"empty content (finish={d['choices'][0].get('finish_reason')})")
            txt = re.sub(r"^```.*?\n|```$", "", txt).strip()
            return txt
        except Exception as e:
            if i == retries - 1:
                raise
            time.sleep(8 if "429" in str(e) else 2 + 2 * i)


def main():
    limit = None
    all_gaps = include_flow = False
    argv = sys.argv[1:]
    for i, a in enumerate(argv):
        if a.startswith("--limit"):
            limit = int(a.split("=")[1] if "=" in a else argv[i + 1])
        if a == "--all-gaps":
            all_gaps = True
        if a == "--flow":
            include_flow = True
    k = key()
    gaps = load_gaps(limit, all_gaps=all_gaps, include_flow=include_flow)
    done = set()
    if OUT.exists():
        for line in io.open(OUT, encoding="utf-8"):
            try:
                done.add(json.loads(line)["q"])
            except Exception:
                pass
    todo = [g for g in gaps if g["q"] not in done]
    for a in sys.argv[1:]:
        if a.startswith("--todo"):
            n = int(a.split("=")[1] if "=" in a else sys.argv[sys.argv.index(a) + 1])
            todo = todo[:n]
    print(f"缺口 {len(gaps)} 条，待生成 {len(todo)} 条，模型 {MODEL}")
    io.open(OUT, "a", encoding="utf-8", newline="\n").close()
    lock = threading.Lock()
    ok = err = 0

    def work(g):
        nonlocal ok, err
        try:
            a = ask(g, k)
            if len(a) < 40:
                raise ValueError("过短")
            with lock:
                io.open(OUT, "a", encoding="utf-8", newline="\n").write(
                    json.dumps({"q": g["q"], "co": g["co"], "job": g["job"], "n": g["n"],
                                "kind": g.get("kind", "tech"),
                                "ans": a, "src": "model:" + MODEL}, ensure_ascii=False) + "\n")
                ok += 1
                if ok % 10 == 0:
                    print(f"  ...{ok}/{len(todo)}")
        except Exception as e:
            with lock:
                err += 1
                print(f"  ✗ {g['q'][:30]} → {e}")

    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(work, g) for g in todo]
        for f in as_completed(futs):
            f.result()
    print(f"完成 ok={ok} err={err} → {OUT}")


if __name__ == "__main__":
    main()
