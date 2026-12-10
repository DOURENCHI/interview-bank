#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""牛客选择题（任意方向）→ 题库卡，append-only。

新增卡只追加到末尾，不重排旧 ID（旧卡被 Anki / 深链引用，重排会错位）。

用法：
  python tools/nc_choice_import.py --in _scratch/nc_cs_q.jsonl --module nc_os --limit 80
  python tools/nc_choice_import.py --in _scratch/nc_cpp2_q.jsonl --module nc_cpp --limit 200
"""
from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
LETTERS = "ABCDEFGH"

# 每个模块：标题、号段基址、来源名、主题规则、追问模板、兜底主题
# 每模块可用号段：[(base, span), ...]；主段用满后顺延到溢出段
SPANS = {
    "cpp": [(600, 500), (16000, 500), (16500, 500), (17000, 500), (17500, 500)],
    "cs_basics": [(9800, 500), (12200, 500), (12700, 500), (13200, 500), (13700, 500), (14200, 500), (14700, 500)],
    "cv_pytorch": [(4600, 500), (18000, 500), (18500, 500), (19000, 500), (19500, 500), (30000, 500), (30500, 500)],
    "nc_cpp": [(10200, 2000)],
    "nc_os": [(12200, 500), (15200, 500)],
    "nc_net": [(12700, 500), (15700, 500)],
    "nc_db": [(13200, 500), (16200, 500)],
    "nc_dl": [(13700, 500), (16700, 500)],
    "nc_llm": [(14200, 500), (17200, 500), (17700, 500)],
    "hardware": [(4100, 500), (6100, 500), (26000, 500), (21500, 500), (22000, 500), (22500, 500), (23000, 500), (24000, 500), (24500, 500), (25000, 500), (25500, 500), (26500, 500), (27000, 500), (27500, 500)],
    "mech_auto": [(20000, 500), (20500, 500), (21000, 500)],
    "gongkao": [(33000, 500), (33500, 500), (34000, 500), (34500, 500)],
}

CONFIG = {
    "nc_cpp": {
        "title": "牛客选择题", "base": 10200, "source": "牛客 C++ 专项",
        "fallback": "C++ 语法基础",
        "topics": [
            ("内存管理", ("内存", "指针", "delete", "new ", "堆", "泄露", "malloc", "free")),
            ("面向对象", ("虚函数", "多态", "继承", "重载", "覆盖", "抽象类")),
            ("STL 容器", ("STL", "容器", "迭代器", "vector", "map", "list", "queue", "stack")),
            ("模板与泛型", ("模板", "泛型", "特化", "元编程")),
            ("并发与线程", ("线程", "并发", "锁", "原子", "同步", "互斥")),
            ("编译与链接", ("编译", "链接", "宏", "头文件", "预处理", "static")),
            ("位运算与类型", ("位", "进制", "溢出", "移位", "补码", "类型转换", "无符号")),
            ("异常安全", ("异常", "try", "catch", "throw", "noexcept")),
            ("对象生命周期", ("构造", "析构", "拷贝", "移动", "生命周期", "RAII", "智能指针")),
            ("数组与字符串", ("数组", "字符串", "char", "strlen", "sizeof")),
            ("const 与引用", ("const", "引用", "指针常量", "常量")),
            ("函数与参数", ("函数", "参数", "返回值", "inline")),
        ],
        "asks": {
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
        },
    },
    "nc_os": {
        "title": "牛客操作系统", "base": 12200, "source": "牛客 操作系统",
        "fallback": "操作系统基础",
        "topics": [
            ("进程与线程", ("进程", "线程", "协程", "fork", "PCB", "上下文切换")),
            ("CPU 调度", ("调度", "时间片", "优先级", "抢占", "多级队列", "多道", "资源利用率", "吞吐", "并发执行")),
            ("内存管理", ("内存", "分页", "分段", "页表", "缺页", "虚拟内存", "物理内存", "碎片", "TLB")),
            ("同步与死锁", ("锁", "互斥", "信号量", "死锁", "同步", "条件变量", "原子", "临界区", "PV 操作", "PV操作")),
            ("文件系统", ("文件", "inode", "目录", "磁盘", "文件系统", "FAT", "RAID", "记录式")),
            ("IO 与中断", ("IO", "中断", "DMA", "缓冲", "设备", "驱动", "传送方式")),
            ("体系结构与指令", ("流水线", "Cache", "缓存", "主存", "RAM", "指令", "地址空间", "32 位", "32位", "机器字长", "总线", "字符编码")),
            ("系统调用与内核", ("系统调用", "内核", "用户态", "特权", "shell")),
        ],
        "asks": {
            "进程与线程": "同一个进程里两个线程共享哪些资源、哪些是私有的？举一个踩过的例子。",
            "CPU 调度": "换成多核 + 抢占式调度，这题结论会变吗？",
            "内存管理": "页表大了怎么办？多级页表 / TLB 各解决什么问题？",
            "同步与死锁": "四个必要条件里去掉哪一个，这题就不会死锁？实际代码里怎么破？",
            "文件系统": "同样是读文件，顺序读和随机读的差异从文件系统哪一层来？",
            "IO 与中断": "中断和轮询各适合什么场景？DMA 把 CPU 的什么工作接管了？",
            "系统调用与内核": "一次 read() 从用户态到内核态，中间经过哪几步？",
            "体系结构与指令": "这条指令在流水线里会卡在哪个阶段？Cache 未命中时会发生什么？",
        },
    },
    "nc_net": {
        "title": "牛客计算机网络", "base": 12700, "source": "牛客 网络基础",
        "fallback": "网络基础",
        "topics": [
            ("TCP 与 UDP", ("TCP", "UDP", "三次握手", "四次挥手", "拥塞", "流量控制", "重传", "粘包")),
            ("HTTP 与 Web", ("HTTP", "HTTPS", "cookie", "session", "状态码", "请求头", "HTTP/2")),
            ("IP 与路由", ("IP", "子网", "路由", "CIDR", "网关", "NAT", "掩码")),
            ("链路与局域网", ("以太网", "MAC", "ARP", "交换机", "集线器", "冲突域")),
            ("DNS 与 CDN", ("DNS", "CDN", "域名", "解析")),
            ("网络安全", ("加密", "证书", "SSL", "TLS", "攻击", "防火墙", "DDoS", "XSS")),
            ("网络编程", ("socket", "epoll", "select", "端口", "阻塞", "非阻塞", "I/O 多路复用")),
        ],
        "asks": {
            "TCP 与 UDP": "这题换成 UDP 会怎样？需要可靠时上层的代价是什么？",
            "HTTP 与 Web": "同样的语义放进 HTTP/2 或 HTTP/3 会有什么变化？",
            "IP 与路由": "跨网段访问时，一个包从 A 到 B 会经历哪些设备？",
            "链路与局域网": "交换机和路由器分别在哪一层工作？这题换成二层/三层会怎么变？",
            "DNS 与 CDN": "一次域名解析要经过哪些缓存？TTL 设短了有什么副作用？",
            "网络安全": "中间人攻击在这题的场景里怎么发生？证书链怎么挡住它？",
            "网络编程": "边缘触发和水平触发在这个场景下各有什么坑？",
        },
    },
    "nc_dl": {
        "title": "牛客深度学习", "base": 13700, "source": "牛客 深度学习", "fallback": "深度学习基础",
        "topics": [
            ("神经网络基础", ("神经网络", "反向传播", "梯度", "激活", "损失函数", "全连接", "MLP")),
            ("卷积与图像", ("卷积", "CNN", "池化", "感受野", "ResNet", "图像", "BatchNorm")),
            ("Transformer 与注意力", ("Transformer", "注意力", "Self-Attention", "attention", "位置编码", "GPT", "BERT")),
            ("损失与优化", ("优化器", "SGD", "Adam", "学习率", "过拟合", "正则", "dropout", "归一化")),
            ("目标检测与分割", ("检测", "YOLO", "RCNN", "分割", "IoU", "mAP", "NMS")),
            ("训练与调参", ("训练", "预训练", "微调", "数据增强", "epoch", "batch")),
        ],
        "asks": {
            "神经网络基础": "这个梯度流在 PyTorch 里怎么验证？手动算一遍和 autograd 对过吗？",
            "卷积与图像": "换成 3×3、stride 2 的卷积，输出尺寸怎么算？FLOPs 大概多少？",
            "Transformer 与注意力": "把 attention 的复杂度从 O(n²) 降下来，有哪些工程做法？",
            "损失与优化": "同样的学习率换成 AdamW 会有什么变化？怎么判断是过拟合？",
            "目标检测与分割": "mAP 从 0.68 提到 0.7，你最先调哪个环节？为什么？",
            "训练与调参": "数据少的情况下，冻结骨干还是全量微调，怎么选？",
        },
    },
    "nc_llm": {
        "title": "牛客大模型", "base": 14200, "source": "牛客 大模型应用", "fallback": "大模型应用基础",
        "topics": [
            ("RAG 与检索", ("RAG", "检索", "向量", "embedding", "召回", "rerank", "知识库")),
            ("Agent 与工具调用", ("Agent", "工具调用", "function call", "MCP", "规划", "多智能体")),
            ("提示词工程", ("提示词", "prompt", "few-shot", "CoT", "思维链", "系统提示")),
            ("推理优化", ("推理", "量化", "KV Cache", "显存", "vLLM", "吞吐", "INT8")),
            ("微调与训练", ("微调", "LoRA", "SFT", "RLHF", "DPO", "全量微调")),
            ("服务与工程化", ("部署", "服务", "并发", "缓存", "评测", "幻觉")),
        ],
        "asks": {
            "RAG 与检索": "召回率上不去时你按什么顺序排查（切分/embedding/rerank）？",
            "Agent 与工具调用": "工具调错参数时怎么让模型自纠？失败重试的上限怎么定？",
            "提示词工程": "同一个 prompt 在换模型后失效，你怎么迁移？",
            "推理优化": "这题里的优化能带来多少吞吐提升？代价是什么？",
            "微调与训练": "LoRA 的 rank 和 alpha 怎么选？小数据下过拟合怎么发现？",
            "服务与工程化": "上线后怎么发现幻觉？人工评测怎么抽样？",
        },
    },
    "nc_db": {
        "title": "牛客数据库", "base": 13200, "source": "牛客 数据库",
        "fallback": "数据库基础",
        "topics": [
            ("索引", ("索引", "B+树", "B树", "聚簇", "回表", "覆盖索引", "联合索引")),
            ("事务", ("事务", "ACID", "隔离级别", "MVCC", "脏读", "幻读", "不可重复读")),
            ("锁与并发", ("锁", "死锁", "并发", "乐观锁", "悲观锁", "间隙锁")),
            ("SQL 与优化", ("SQL", "查询", "join", "子查询", "执行计划", "慢查询", "group by")),
            ("存储引擎与日志", ("InnoDB", "MyISAM", "存储引擎", "页", "日志", "redo", "undo", "binlog")),
            ("设计与范式", ("范式", "表设计", "主键", "外键", "分库分表", "冗余")),
        ],
        "asks": {
            "索引": "这条 SQL 走不走索引？用 explain 看哪几个字段能判断？",
            "事务": "把隔离级别换成可重复读/读已提交，这题结论怎么变？",
            "锁与并发": "两个事务并发执行这题的业务，会锁哪一行？怎么避免死锁？",
            "SQL 与优化": "把子查询改成 join 或加索引，执行计划会有什么不同？",
            "存储引擎与日志": "崩溃恢复时 redo 和 undo 分别起什么作用？",
            "设计与范式": "为了查询性能可以反范式到什么程度？代价是什么？",
        },
    },
}


def clean(s: str) -> str:
    s = html.unescape(s or "")
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"</p>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    return s.replace("\u00a0", " ").strip()


def one_line(s: str, n: int = 90) -> str:
    return re.sub(r"\s+", " ", clean(s))[:n]


def norm(s: str) -> str:
    return re.sub(r"[\s\W]+", "", clean(s))


def dedupe_key(title: str) -> str:
    """去重键：先去掉「判断：」类前缀，再取 18 字规范化窗口。
    有的卷标题被截断成「……这句话是...」，同一个题在两张卡里前缀一致但 24 字窗口
    会被前缀差异顶偏，因此固定去掉前缀后取更短的窗口。"""
    t = re.sub(r"^\s*判断\s*[:：]?", "", clean(title))
    return norm(t)[:18]


def topic_of(text: str, rules) -> str:
    low = text.lower()
    for name, keys in rules:
        if any(k.lower() in low for k in keys):
            return name
    return None


def to_md(r: dict, module: str, num: int) -> str:
    cfg = CONFIG[module]
    base = cfg["base"]
    title = re.sub(r"\s+", " ", clean(r["title"]).split("\n")[0]).strip()
    if not title.endswith(("？", "?")):
        title = title.rstrip("。.；;") + "？"
    if len(title) > 78:
        title = title[:60].rstrip("，,、；; ") + "……"

    opts = r["options"]
    if len(opts) == 2 and any(clean(o["text"]) in ("对", "正确", "错", "错误") for o in opts):
        title = "判断：" + title
    correct = [i for i, o in enumerate(opts) if o["correct"]]
    letters = [LETTERS[i] for i in correct if i < len(LETTERS)] or ["（题目未给出）"]
    correct_text = "；".join(clean(opts[i]["text"])[:90] for i in correct) or "—"

    tags = [t for t in (r.get("tags") or []) if t][:4]
    topic = topic_of(clean(r["title"]) + " " + clean(r.get("content") or "") + " " + clean(r["analysis"])[:500], cfg["topics"]) or cfg["fallback"]

    body = clean(r["analysis"])
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    if not paras:
        paras = ["牛客未给解析，答案以官方正确项为准。"]
    md_paras = []
    for p in paras:
        p = re.sub(r"\s*\n\s*", " ", p)
        if not p:
            continue
        md_paras.append("- " + p if re.match(r"^选项\s*[A-H]", p) else p)

    wrong = [f"{LETTERS[i]}（{one_line(o['text'], 40)}）" for i, o in enumerate(opts)
             if not o["correct"]]
    err = ("本题最容易错在把 " + "、".join(wrong[:3]) + " 当成答案。") if wrong else \
        "选择题的坑通常在条件细节（类型、符号、生命周期），读题时先圈出这几个词。"

    qid = r["qid"]
    url = f"https://www.nowcoder.com/questionTerminal/{qid}"
    opt_lines = "\n".join(f"- **{LETTERS[i]}.** {clean(o['text'])}" for i, o in enumerate(opts))
    stem_extra = clean(r.get("content") or "")
    if stem_extra and stem_extra not in clean(r["title"]):
        stem_extra = "\n\n" + stem_extra
    else:
        stem_extra = ""
    ask = cfg.get("asks", {}).get(topic) or "这题背后的知识点，在真实项目里最容易在什么场景踩到？"

    return f"""---
id: Q-{num:04d}
title: {title}
module: {cfg.get('target') or module}
sub: {cfg.get('submap', {}).get(topic, topic)}
priority: {"P1" if len(tags) >= 1 else "P2"}
difficulty: 2
roles: []
companies: []
qtype: choice
status: answered
source_type: nowcoder
source_ref: {url}
verified_at: 2026-12-07
tags: [{", ".join(tags)}]
auto: true
from_extract: true
---

## 题目

**问**：{clean(r['title'])}{stem_extra}

{opt_lines}

## 口述答案

> **正确选项：{" / ".join(letters)}。** {correct_text}
>
> 一句话：{one_line(paras[0], 110)}

## 讲深一层

{chr(10).join(md_paras)}

## 高频追问

{ask}

## 易错点

{err}

## 关联项目

—（{cfg['source']}选择题，暂无对应项目文档）

## 来源

{cfg['source']} #{qid} · [原题]({url})
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--module", required=True, choices=sorted(CONFIG))
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--topic", default=None, help="强制指定主题（按方向文件导入时用）")
    a = ap.parse_args()

    cfg = CONFIG[a.module]
    out = CONTENT / (cfg.get('target') or a.module)
    out.mkdir(parents=True, exist_ok=True)

    rows = []
    with open(a.src, encoding="utf-8") as fh:
        for line in fh:  # 按行读，避免 U+2028 之类被 splitlines 拆断
            if line.strip():
                rows.append(json.loads(line))

    # 已有卡：ID 与标题（append-only）
    used: set[int] = set()
    existing: set[str] = set()
    for p in out.glob("Q-*.md"):
        mt = re.search(r"^id:\s*Q-(\d+)\s*$", p.read_text(encoding="utf-8", errors="replace"), re.M)
        if mt:
            used.add(int(mt.group(1)))
        txt = p.read_text(encoding="utf-8")
        t = re.search(r"^title:\s*(.+)$", txt, re.M)
        if t:
            existing.add(dedupe_key(t.group(1)))

    picked: list[dict] = []
    per_topic: dict[str, int] = {}
    for r in rows:
        if not r.get("analysis") or len(clean(r["analysis"])) < 40:
            continue
        if not r.get("options") or not any(o["correct"] for o in r["options"]):
            continue
        if len(r["options"]) > 8:
            continue
        if "<img" in (r.get("title") or "") + (r.get("content") or ""):
            continue
        if a.module not in ("gk", "gongkao") and re.search(r"根据上述材料|资料分析|以下说法(不)?正确|下列说法正确|同比|环比", clean(r["title"])):
            continue  # 行测/资料分析混进技术卷，不算专业题
        key = dedupe_key(r["title"])
        if key in existing:
            continue
        topic = a.topic or (topic_of(clean(r["title"]) + " " + clean(r.get("content") or "") + " " + clean(r["analysis"])[:500], cfg["topics"]) or cfg["fallback"])
        cap = int(a.limit * 0.2) + 3
        if per_topic.get(topic, 0) >= cap:
            continue
        existing.add(key)
        per_topic[topic] = per_topic.get(topic, 0) + 1
        picked.append(r)
        existing.add(key)  # 同一次导入里也要互相去重，否则同一道题会出现两张新卡
        if len(picked) >= a.limit:
            break

    spans = SPANS[cfg.get('target') or a.module]
    def allowed(num: int) -> bool:
        return any(b < num < b + span for b, span in spans)

    n = 0
    for r in picked:
        nxt = None
        for b, sp in spans:
            for cand in range(b + 1, b + sp):
                if cand not in used:
                    nxt = cand
                    break
            if nxt is not None:
                break
        if nxt is None:
            raise SystemExit("号段用尽: %s" % (spans,))
        used.add(nxt)
        fp = out / f"Q-{nxt:04d}.md"
        if a.dry:
            print("WOULD", fp.name, r["qid"], topic_of(clean(r["title"]), cfg["topics"]), one_line(r["title"], 36))
        else:
            fp.write_text(to_md(r, a.module, nxt), encoding="utf-8", newline="\n")
        nxt += 1
        n += 1
    print(f"{'dry-run' if a.dry else 'wrote'} {n} cards → {out}")

    # 同步登记模块名，避免 build/校验漏认
    return 0




# ——— 并入既有模块（用户：牛客题融入已有考点，不另起新模块） ———
_CPP_SUB = {"内存管理": "指针与内存", "面向对象": "对象模型", "STL 容器": "STL 容器",
            "模板与泛型": "模板与泛型", "并发与线程": "并发", "编译与链接": "编译链接与预处理",
            "位运算与类型": "类型与语义", "异常安全": "类型与语义", "对象生命周期": "对象模型",
            "数组与字符串": "语言基础", "const 与引用": "类型与语义", "函数与参数": "语言基础",
            "C++ 语法基础": "语言基础"}
_CS_SUB = {"进程与线程": "操作系统", "CPU 调度": "操作系统", "内存管理": "操作系统",
           "同步与死锁": "操作系统", "文件系统": "操作系统", "IO 与中断": "操作系统",
           "体系结构与指令": "操作系统", "系统调用与内核": "操作系统", "操作系统基础": "操作系统",
           "TCP 与 UDP": "计算机网络", "HTTP 与 Web": "计算机网络", "IP 与路由": "计算机网络",
           "链路与局域网": "计算机网络", "DNS 与 CDN": "计算机网络", "网络安全": "计算机网络",
           "网络编程": "计算机网络", "网络基础": "计算机网络",
           "索引": "数据库", "事务": "数据库", "锁与并发": "数据库", "SQL 与优化": "数据库",
           "存储引擎与日志": "数据库", "设计与范式": "数据库", "数据库基础": "数据库"}
_CV_SUB = {"神经网络基础": "基础", "卷积与图像": "基础", "Transformer 与注意力": "大模型与推理",
           "损失与优化": "训练", "目标检测与分割": "训练", "训练与调参": "训练",
           "深度学习基础": "基础",
           "RAG 与检索": "RAG 与检索", "Agent 与工具调用": "Agent 与工具调用",
           "提示词工程": "LLM 基础与训练", "推理优化": "推理优化",
           "微调与训练": "LLM 基础与训练", "服务与工程化": "大模型与推理",
           "大模型应用基础": "大模型与推理"}
CONFIG["cpp_merge"] = {**CONFIG["nc_cpp"], "base": 600, "target": "cpp",
                       "title": "C++", "source": "牛客 C++ 专项", "submap": _CPP_SUB}
CONFIG["cs_merge"] = {**CONFIG["nc_os"], "base": 9800, "target": "cs_basics",
                      "title": "计算机基础", "source": "牛客 计算机基础",
                      "topics": CONFIG["nc_os"]["topics"] + CONFIG["nc_net"]["topics"] + CONFIG["nc_db"]["topics"],
                      "fallback": "操作系统", "submap": _CS_SUB}
CONFIG["cv_merge"] = {**CONFIG["nc_dl"], "base": 4600, "target": "cv_pytorch",
                      "title": "CV / PyTorch", "source": "牛客 AI 题库",
                      "topics": CONFIG["nc_dl"]["topics"] + CONFIG["nc_llm"]["topics"],
                      "fallback": "基础", "submap": _CV_SUB}


CONFIG["gk"] = {
    "title": "行测", "base": 33000, "source": "牛客 行测真题",
    "fallback": "常识判断",
    "topics": [
        ("常识判断", ("常识", "法律", "政治", "经济", "历史", "地理", "文化", "科技", "时政")),
        ("数学运算", ("数学", "运算", "计算", "比例", "排列组合", "概率", "工程问题", "行程", "利润")),
        ("言语理解", ("言语", "填空", "阅读", "成语", "病句", "语句", "主旨", "片段", "逻辑填空")),
        ("判断推理", ("判断", "推理", "图形", "定义", "类比", "逻辑", "论证", "削弱", "加强")),
        ("资料分析", ("资料", "增长率", "比重", "平均", "倍数", "统计", "图表")),
    ],
    "asks": {
        "常识判断": "这个选项和另外三个差在哪？换成新法条/新提法还成立吗？",
        "数学运算": "换成不用方程的解法怎么算？大概几步能看出答案？",
        "判断推理": "这题的削弱/加强点落在哪一句？如果题干多一个条件，结论怎么变？",
        "资料分析": "这类题先算哪个指标最快？同比和环比会怎么混？",
    },
}
CONFIG["gongkao"] = dict(CONFIG["gk"], target="gongkao")

_HW_SUB = {
    "工艺基础": "工程与调试", "常用接口协议": "总线协议", "常用总线": "总线协议",
    "常用网络通信协议": "总线协议", "总线通信": "总线协议", "以太网通信": "总线协议",
    "PCB": "PCB 设计", "电源基础": "电源", "电源拓扑": "电源", "器件选型": "电源",
    "信号与系统": "滤波与振荡", "电路基础": "基础电路", "数字电路": "数字电路",
    "模拟电路": "放大电路", "射频电路": "放大电路", "元器件": "半导体器件",
    "EMI/EMS": "硬件基础", "VLSI": "ARM 体系", "STA": "ARM 体系",
    "低功耗设计": "ARM 体系", "AMBA总线": "ARM 体系", "内核架构": "CPU 架构",
    "计算机体系结构": "CPU 架构", "内存技术": "CPU 架构",
    "验证/仿真工具": "工程与调试", "测试基础": "工程与调试",
    "焊接工艺": "工程与调试", "装配工艺": "工程与调试",
    "单片机": "MCU 与外设", "FPGA": "MCU 与外设", "存储器": "MCU 与外设",
    "GPIO": "MCU 与外设", "定时器": "MCU 与外设",
    "FreeRTOS": "FreeRTOS", "Linux": "嵌入式 Linux", "Alios": "嵌入式软件",
    "RT-Thread": "嵌入式软件", "ucOS": "嵌入式软件",
    "字符设备": "内核与驱动", "总线设备": "内核与驱动", "网络设备": "内核与驱动", "块开发": "内核与驱动",
    "中断": "中断与实时性", "多进程": "嵌入式软件", "多线程": "嵌入式软件",
    "文件I/O": "嵌入式软件", "图形化编程": "嵌入式软件", "网络编程": "嵌入式软件",
    "伺服电机": "硬件基础", "同步电机": "硬件基础", "异步电机": "硬件基础",
    "经典控制理论": "硬件基础", "现代控制理论": "硬件基础",
    "通信原理": "通信协议", "无线通信": "通信协议", "移动通信": "通信协议",
    "调制解调算法": "通信协议", "信道均衡算法": "通信协议", "信道编解码": "通信协议",
    "调度算法": "通信协议", "无线通信设备": "仪器与测试",
    "交换机配置与维护": "仪器与测试", "路由器配置与维护": "仪器与测试",
    "波动光学": "硬件基础", "几何光学": "硬件基础", "微纳光子学": "硬件基础",
    "光电子器件": "半导体器件", "发光学": "半导体器件", "激光器": "半导体器件",
    "电磁学": "硬件基础", "电化学": "半导体器件", "表面化学": "半导体器件",
    "机械设计": "硬件基础", "机械制图": "硬件基础", "常用接口协议 ": "总线协议",
    "布局布线": "PCB 设计", "数字信号处理": "滤波与振荡", "常用总线": "总线协议",
}
CONFIG["hw_merge"] = {"title": "硬件嵌入式", "base": 4100, "target": "hardware",
                      "source": "牛客 硬件/通信题库", "fallback": "硬件基础",
                      "topics": [("MCU 与外设", ("单片机", "MCU", "FPGA", "GPIO", "定时器", "外设")),
                                 ("总线协议", ("总线", "接口协议", "通信协议", "以太网")),
                                 ("PCB 设计", ("PCB", "布局布线", "布线")),
                                 ("电源", ("电源", "LDO", "DCDC", "纹波")),
                                 ("数字电路", ("数字电路", "逻辑门", "触发器", "时序")),
                                 ("放大电路", ("模拟电路", "运放", "放大器", "射频")),
                                 ("半导体器件", ("二极管", "三极管", "MOS", "元器件", "器件")),
                                 ("嵌入式软件", ("RTOS", "Linux", "进程", "线程")),
                                 ("FreeRTOS", ("FreeRTOS",)),
                                 ("嵌入式 Linux", ("Linux", "内核")),
                                 ("内核与驱动", ("驱动", "字符设备", "块设备")),
                                 ("中断与实时性", ("中断", "实时", "抢占")),
                                 ("工程与调试", ("工艺", "焊接", "装配", "测试", "验证", "仿真", "调试")),
                                 ("硬件基础", ("电磁兼容", "EMI", "EMS", "控制理论", "电机", "伺服", "光学", "体系结构", "流水线", "Cache")),
                                 ("通信协议", ("通信", "调制", "信道", "无线", "移动通信")),
                                 ("仪器与测试", ("交换机", "路由器", "仪器", "设备"))],
                      "asks": {}, "submap": _HW_SUB}
CONFIG["emb_merge"] = {**CONFIG["hw_merge"]}
CONFIG["comm_merge"] = {**CONFIG["hw_merge"]}
CONFIG["mech_merge"] = {"title": "机械与汽车", "base": 20000, "target": "mech_auto",
                        "source": "牛客 机械/汽车/材料题库", "fallback": "机械基础",
                        "topics": [("机械基础", ("机械原理", "机械设计", "机械制造", "机械工程材料")),
                                   ("工程力学", ("工程力学", "理论力学", "材料力学")),
                                   ("工程热力学与流体", ("工程热力学", "流体力学", "传热")),
                                   ("汽车方向", ("汽车", "车辆", "电驱动")),
                                   ("材料科学", ("材料", "半导体材料", "金属", "热处理", "高分子")),
                                   ("化学", ("化学",))],
                        "asks": {},
                        "submap": {"机械原理": "机械基础", "机械设计": "机械基础",
                                   "机械制造技术": "机械基础", "机械工程材料": "机械基础",
                                   "机械制图": "机械制图", "三维建模": "机械制图",
                                   "工程力学": "工程力学", "理论力学": "工程力学", "材料力学": "工程力学",
                                   "工程热力学": "工程热力学与流体", "流体力学": "工程热力学与流体",
                                   "传热学": "工程热力学与流体", "制冷原理": "工程热力学与流体",
                                   "汽车构造": "汽车方向", "汽车理论": "汽车方向", "汽车设计": "汽车方向",
                                   "车辆动力学": "汽车方向", "电驱动": "汽车方向", "理论力学汽车": "汽车方向",
                                   "半导体材料": "材料科学", "金属材料": "材料科学",
                                   "热处理": "材料科学", "有机高分子": "材料科学",
                                   "分析化学": "化学", "无机化学": "化学",
                                   "物理化学": "化学", "有机化学": "化学",
                                   "电子电力技术": "汽车方向", "机械基础": "机械基础", "汽车方向": "汽车方向",
                                   "材料科学": "材料科学", "化学": "化学"}}


if __name__ == "__main__":
    raise SystemExit(main())
