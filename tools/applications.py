# -*- coding: utf-8 -*-
"""投递记录与漏斗统计。

用法:
  python tools/applications.py add --company 华为 --role 嵌入式软件 --channel 官网 --date 2026-12-09
  python tools/applications.py list [--status applied]
  python tools/applications.py stats
  python tools/applications.py import --csv sources/applications_template.csv
  python tools/applications.py template
  python tools/applications.py update --id 1 --status interview --note "一面 12-12"
"""
import argparse, csv, io, json, os, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "applications.json")
TEMPLATE = os.path.join(ROOT, "sources", "applications_template.csv")

STATUSES = ["applied", "screening", "interview", "offer", "rejected", "withdrawn"]
STATUS_CN = {"applied": "已投递", "screening": "筛选中", "interview": "面试中",
             "offer": "已录用", "rejected": "已拒", "withdrawn": "已撤回"}
CHANNELS = ["官网", "BOSS直聘", "牛客", "内推", "猎聘", "实习僧", "邮件", "其他"]

FIELDS = ["id", "company", "role", "city", "channel", "applied_at", "status",
          "jd_url", "jd_id", "note", "updated_at"]

def load():
    if not os.path.exists(PATH):
        return []
    with io.open(PATH, encoding="utf-8") as f:
        return json.load(f)

def save(rows):
    with io.open(PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)

def today():
    return datetime.date.today().isoformat()

def next_id(rows):
    return max([r.get("id", 0) for r in rows], default=0) + 1

def cmd_add(a):
    rows = load()
    row = {
        "id": next_id(rows),
        "company": a.company, "role": a.role, "city": a.city or "",
        "channel": a.channel, "applied_at": a.date or today(),
        "status": a.status, "jd_url": a.url or "", "jd_id": a.jd_id or "",
        "note": a.note or "", "updated_at": today(),
    }
    rows.append(row)
    save(rows)
    print("added #%d %s · %s (%s) %s" % (row["id"], row["company"], row["role"], row["status"], row["applied_at"]))

def cmd_list(a):
    rows = load()
    if a.status:
        rows = [r for r in rows if r["status"] == a.status]
    if not rows:
        print("（没有记录）先 add 或 import，或跑 template 生成模板")
        return
    print("%-4s %-14s %-22s %-8s %-10s %-10s %s" % ("id", "公司", "岗位", "渠道", "投递日", "状态", "备注"))
    for r in rows:
        print("%-4d %-14s %-22s %-8s %-10s %-10s %s" % (
            r["id"], r["company"], r["role"][:22], r["channel"], r["applied_at"],
            STATUS_CN.get(r["status"], r["status"]), (r.get("note") or "")[:30]))

def cmd_update(a):
    rows = load()
    hit = [r for r in rows if r["id"] == a.id]
    if not hit:
        print("没有 id=%d" % a.id); return
    r = hit[0]
    if a.status:
        if a.status not in STATUSES:
            print("状态非法：%s（可选 %s）" % (a.status, "/".join(STATUSES))); return
        r["status"] = a.status
    if a.note:
        r["note"] = a.note
    r["updated_at"] = today()
    save(rows)
    print("updated #%d → %s" % (r["id"], STATUS_CN.get(r["status"], r["status"])))

def cmd_stats(a):
    rows = load()
    if not rows:
        print("投递记录 0 条 → 漏斗无数据。先用 add / import 补记录。")
        return
    n = len(rows)
    st = {}
    for r in rows:
        st[r["status"]] = st.get(r["status"], 0) + 1
    print("投递总数 %d" % n)
    for s in STATUSES:
        if st.get(s):
            print("  %-6s %3d  (%4.1f%%)" % (STATUS_CN[s], st[s], 100.0 * st[s] / n))
    reached_screen = sum(1 for r in rows if r["status"] in ("screening", "interview", "offer"))
    reached_int = sum(1 for r in rows if r["status"] in ("interview", "offer"))
    offers = st.get("offer", 0)
    print("漏斗：投递 %d → 进筛选 %d (%.0f%%) → 面试 %d (%.0f%%) → 录用 %d (%.0f%%)" % (
        n, reached_screen, 100.0 * reached_screen / n,
        reached_int, 100.0 * reached_int / max(reached_screen, 1),
        offers, 100.0 * offers / max(reached_int, 1)))
    by = {}
    for r in rows:
        by[r["channel"]] = by.get(r["channel"], 0) + 1
    print("渠道分布：" + "，".join("%s %d" % kv for kv in sorted(by.items(), key=lambda x: -x[1])))

def cmd_import(a):
    rows = load()
    seen = {(r["company"], r["role"]) for r in rows}
    added = 0
    with io.open(a.csv, encoding="utf-8-sig") as f:
        for d in csv.DictReader(f):
            key = (d.get("company", "").strip(), d.get("role", "").strip())
            if not key[0] or not key[1] or key in seen:
                continue
            rows.append({
                "id": next_id(rows),
                "company": key[0], "role": key[1],
                "city": d.get("city", ""), "channel": d.get("channel", "官网"),
                "applied_at": d.get("applied_at", today()), "status": d.get("status", "applied"),
                "jd_url": d.get("jd_url", ""), "jd_id": d.get("jd_id", ""),
                "note": d.get("note", ""), "updated_at": today(),
            })
            seen.add(key); added += 1
    save(rows)
    print("imported %d 条（跳过重复/空行）" % added)

def cmd_template(a):
    os.makedirs(os.path.dirname(TEMPLATE), exist_ok=True)
    with io.open(TEMPLATE, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["company", "role", "city", "channel", "applied_at", "status", "jd_url", "note"])
        w.writerow(["华为", "嵌入式软件工程师", "东莞", "官网", "2026-12-09", "applied", "", "示例行，填完删掉"])
    print("模板已生成：%s（用 Excel 填完再 import）" % TEMPLATE)

def main():
    p = argparse.ArgumentParser(description="投递记录 / 漏斗统计")
    sub = p.add_subparsers(dest="cmd")
    pa = sub.add_parser("add"); pa.add_argument("--company", required=True); pa.add_argument("--role", required=True)
    pa.add_argument("--city", default=""); pa.add_argument("--channel", default="官网")
    pa.add_argument("--date", default=""); pa.add_argument("--status", default="applied")
    pa.add_argument("--url", default=""); pa.add_argument("--jd-id", dest="jd_id", default="")
    pa.add_argument("--note", default=""); pa.set_defaults(fn=cmd_add)
    pl = sub.add_parser("list"); pl.add_argument("--status", default=""); pl.set_defaults(fn=cmd_list)
    pu = sub.add_parser("update"); pu.add_argument("--id", type=int, required=True)
    pu.add_argument("--status", default=""); pu.add_argument("--note", default=""); pu.set_defaults(fn=cmd_update)
    ps = sub.add_parser("stats"); ps.set_defaults(fn=cmd_stats)
    pi = sub.add_parser("import"); pi.add_argument("--csv", required=True); pi.set_defaults(fn=cmd_import)
    pt = sub.add_parser("template"); pt.set_defaults(fn=cmd_template)
    a = p.parse_args()
    if not getattr(a, "fn", None):
        p.print_help(); return
    a.fn(a)

if __name__ == "__main__":
    main()
