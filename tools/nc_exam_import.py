#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""牛客 C++ 专项（选择题）→ 题库卡。

输入：_scratch/nc_cpp_q.jsonl（tools/nc_exam_collect.py 产出）
输出：content/nc_cpp/Q-<10201..>.md

每题按站点六小节骨架重写：
题目（题干+选项）/口述答案（正确项+一句话）/讲深一层（牛客解析清洗）/高频追问（按主题派生）/
易错点（干扰项派生）/关联项目（—）/来源（原题链接）。

用法：
  python tools/nc_exam_import.py --in _scratch/nc_cpp_q.jsonl --limit 150 --dry
"""
from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "content" / "nc_cpp"
BASE = 10200
LETTERS = "ABCDEFGH"

TOPIC_RULES = [
    (("内存", "指针", "delete", "new ", "堆", "泄露", "malloc", "free"), "内存管理"),
    (("虚函数", "多态", "继承", "重载", "覆盖", "抽象类"), "面向对象"),
    (("STL", "容器", "迭代器", "vector", "map", "list", "queue", "stack"), "STL 容器"),
    (("模板", "泛型", "特化", "元编程"), "模板与泛型"),
    (("线程", "并发", "锁", "原子", "同步", "互斥"), "并发与线程"),
    (("编译", "链接", "宏", "头文件", "预处理", "static"), "编译与链接"),
    (("位", "进制", "溢出", "移位", "补码", "类型转换", "无符号"), "位运算与类型"),
    (("异常", "try", "catch", "throw", "noexcept"), "异常安全"),
    (("构造", "析构", "拷贝", "移动", "生命周期", "RAII", "智能指针"), "对象生命周期"),
    (("数组", "字符串", "char", "strlen", "sizeof"), "数组与字符串"),
    (("const", "引用", "指针常量", "常量"), "const 与引用"),
    (("函数", "参数", "返回值", "inline", "重载"), "函数与参数"),
]

ASK_BY_TOPIC = {
    "内存管理": "真实代码里最容易在什么场景踩到这个坑？说出一种你见过的写法。",
    "面向对象": "如果这里的对象改成栈上对象（而不是指针），多态还能生效吗？为什么？",
    "STL 容器": "换个容器（比如从 vector 换到 list）这题的行为会怎么变？",
    "模板与泛型": "把这里的类型换成自定义类，编译期会报什么类型的错误？",
    "并发与线程": "这段代码在多线程下还成立吗？要加什么才安全？",
    "编译与链接": "这题在「声明放头文件、定义放 .cpp」的工程结构下会有什么不同？",
    "位运算与类型": "换成无符号类型或更宽的整型，结果会变吗？",
    "异常安全": "如果这里抛异常，资源会泄露吗？析构顺序是什么？",
    "对象生命周期": "用 unique_ptr 改写这段代码，还需不需要手写释放？为什么？",
    "数组与字符串": "把数组换成 std::string 或 std::array，这题还成立吗？",
    "const 与引用": "加上 const 或改成引用传递之后，答案会变吗？分别说说。",
    "函数与参数": "如果参数改成传值/传引用，这段代码的语义有什么不同？",
    "C++ 语法基础": "这题背后的规则，在真实项目里最容易在什么场景踩到？",
}


def clean(s: str) -> str:
    s = html.unescape(s or "")
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"</p>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("\u00a0", " ")
    return s.strip()


def one_line(s: str, n: int = 90) -> str:
    return re.sub(r"\s+", " ", clean(s))[:n]


def topic_of(text: str) -> str:
    low = text.lower()
    for keys, name in TOPIC_RULES:
        if any(k in low for k in keys):
            return name
    return "C++ 语法基础"


def to_md(r: dict, num: int) -> str:
    title = re.sub(r"\s+", " ", clean(r["title"]).split("\n")[0]).strip()
    if not title.endswith(("？", "?")):
        title = title.rstrip("。.；;") + "？"
    if len(title) > 78:
        title = title[:76].rstrip("，,、 ") + "…？"

    opts = r["options"]
    correct = [i for i, o in enumerate(opts) if o["correct"]]
    letters = [LETTERS[i] for i in correct if i < len(LETTERS)] or ["（题目未给出）"]
    correct_text = "；".join(clean(opts[i]["text"])[:90] for i in correct) or "—"

    tags = [t for t in (r.get("tags") or []) if t][:4]
    topic = topic_of(clean(r["title"]) + " " + clean(r["analysis"])[:400])

    body = clean(r["analysis"])
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    if not paras:
        paras = ["牛客未给解析，答案以官方正确项为准。"]
    md_paras = []
    for p in paras:
        p = re.sub(r"\s*\n\s*", " ", p)
        if not p:
            continue
        if re.match(r"^选项\s*[A-H]", p):
            md_paras.append("- " + p)
        else:
            md_paras.append(p)

    wrong = [f"{LETTERS[i]}（{one_line(o['text'], 40)}）" for i, o in enumerate(opts)
             if not o["correct"]]
    err = ("本题最容易错在把 " + "、".join(wrong[:3]) + " 当成答案。") if wrong else \
        "选择题的坑通常在条件细节（类型、符号、生命周期），读题时先圈出这几个词。"

    qid = r["qid"]
    url = f"https://www.nowcoder.com/questionTerminal/{qid}"
    opt_lines = "\n".join(f"- **{LETTERS[i]}.** {clean(o['text'])}"
                          for i, o in enumerate(opts))

    return f"""---
id: Q-{BASE + num:04d}
title: {title}
module: nc_cpp
sub: {topic}
priority: {"P1" if len(tags) >= 2 else "P2"}
difficulty: 2
roles: []
companies: []
qtype: choice
status: answered
source_type: nowcoder
source_ref: {url}
verified_at: 2026-12-06
tags: [{", ".join(tags)}]
auto: true
from_extract: true
---

## 题目

**问**：{clean(r['title'])}

{opt_lines}

## 口述答案

> **正确选项：{" / ".join(letters)}。** {correct_text}
>
> 一句话：{one_line(paras[0], 110)}

## 讲深一层

{chr(10).join(md_paras)}

## 高频追问

{ASK_BY_TOPIC.get(topic, ASK_BY_TOPIC["C++ 语法基础"])}

## 易错点

{err}

## 关联项目

—（牛客 C++ 专项选择题，暂无对应项目文档）

## 来源

牛客 C++ 专项 #{qid} · [原题]({url})
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", default="_scratch/nc_cpp_q.jsonl")
    ap.add_argument("--limit", type=int, default=150)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--skip", default="")
    ap.add_argument("--reset", action="store_true")
    a = ap.parse_args()

    rows = [json.loads(l) for l in Path(a.src).read_text(encoding="utf-8").splitlines()
            if l.strip()]
    picked: list[dict] = []
    per_topic: dict[str, int] = {}
    def norm(s: str) -> str:
        return re.sub(r"[\s\W]+", "", clean(s))

    seen: list[str] = []
    if a.skip:
        seen = [norm(t) for t in json.loads(Path(a.skip).read_text(encoding="utf-8"))]

    for r in rows:
        if not r.get("analysis") or len(clean(r["analysis"])) < 40:
            continue
        if not r.get("options") or not any(o["correct"] for o in r["options"]):
            continue
        if len(r["options"]) > 8:
            continue
        if "<img" in (r.get("title") or "") + (r.get("content") or ""):
            continue
        topic = topic_of(clean(r["title"]) + " " + clean(r["analysis"])[:400])
        if per_topic.get(topic, 0) >= int(a.limit * 0.16) + 3:
            continue
        nt = norm(r["title"]) + "|" + norm(r.get("content") or "")[:120]
        if any(nt == x or (len(nt) > 20 and nt[:20] == x[:20]) for x in seen):
            continue
        seen.append(nt)
        per_topic[topic] = per_topic.get(topic, 0) + 1
        picked.append(r)
        if len(picked) >= a.limit:
            break

    OUT.mkdir(parents=True, exist_ok=True)
    if a.reset:
        for old in OUT.glob("Q-*.md"):
            old.unlink()
    used: set[int] = set()
    for p in OUT.glob("Q-*.md"):
        m = re.match(r"Q-(\d+)$", p.stem)
        if m:
            used.add(int(m.group(1)) - BASE)

    n = 0
    for r in picked:
        num = next(i for i in range(1, 2000) if i not in used)
        used.add(num)
        fp = OUT / f"Q-{BASE + num:04d}.md"
        if a.dry:
            print("WOULD", fp.name, r["qid"], topic_of(clean(r["title"])), one_line(r["title"], 36))
        else:
            fp.write_text(to_md(r, num), encoding="utf-8")
        n += 1
    print(f"{'dry-run' if a.dry else 'wrote'} {n} cards → {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
