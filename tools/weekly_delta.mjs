// 周增量流水线：面经抓取 → 缺口答案 → 合口径构建校验 → 唯一一次 git 同步 → 弹卡（含增量看板）
// 由中台脚本执行器每周一 09:40 调用（rules.json: 周增量流水线 → expscript）
// 吸收了原「周一增量提醒」规则的职责：卡片自带看板（抖音 sweep 上次日期 / 本地未推送 / 上次面经增量），
// 用户不必再从提醒卡里三选一——面经增量每周自动跑，其它通道在看板里列出，想做在群里喊即可。
// 用法：node tools/weekly_delta.mjs [--dry]   （--dry 跳过采集/答案/git，只算看板并弹卡，用于验证）
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import net from "node:net";

const ROOT = "D:\\工程\\面试题库";
const PY = "D:\\Miniconda\\python.exe";
const ENV = { ...process.env, PYTHONIOENCODING: "utf-8" };
const DRY = process.argv.includes("--dry");

// 并发锁：同一时刻只允许一个周增补在跑（防止 cron 与手动跑、或上一轮未退干净的重叠）
const LOCK = ROOT + "\\_scratch\\exp_weekly.lock";
if (fs.existsSync(LOCK)) {
  const age = Date.now() - fs.statSync(LOCK).mtimeMs;
  if (age < 2 * 3600_000) {
    console.log(`[skip] 已有周增补在跑（锁龄 ${Math.round(age / 60000)} 分钟），本轮退出`);
    process.exit(0);
  }
  console.log(`[warn] 发现陈旧锁（${Math.round(age / 60000)} 分钟），强制接管`);
}
fs.writeFileSync(LOCK, String(process.pid), "utf8");
process.on("exit", () => { try { fs.unlinkSync(LOCK); } catch {} });

// USTC 网关（api.llm.ustc.edu.cn）只在校内/校园网可达；校外直连 TCP 443 超时。
// 先探测再调答案生成，避免 4 线程 × 6 次重试空转几小时。
function canReachUstc(host = "api.llm.ustc.edu.cn", port = 443, timeoutMs = 5000) {
  return new Promise((resolve) => {
    const s = net.connect({ host, port });
    let done = false;
    const fin = (ok) => { if (done) return; done = true; try { s.destroy(); } catch {} resolve(ok); };
    s.setTimeout(timeoutMs);
    s.once("connect", () => fin(true));
    s.once("timeout", () => fin(false));
    s.once("error", () => fin(false));
  });
}

function run(label, args, timeoutMs = 900_000) {
  const r = spawnSync(args[0], args.slice(1), { cwd: ROOT, env: ENV, encoding: "utf8", timeout: timeoutMs });
  const tail = ((r.stdout || "") + (r.stderr || "")).trim().split(/\r?\n/).filter(Boolean).slice(-3).join(" ｜ ");
  if (r.status !== 0) throw new Error(`${label} 失败(exit ${r.status}): ${tail.slice(-300)}`);
  console.log(`[ok] ${label}: ${tail.slice(-200)}`);
  return r.stdout || "";
}

function git(args, timeoutMs = 120_000) {
  return spawnSync("git", args, { cwd: ROOT, encoding: "utf8", timeout: timeoutMs });
}

// 唯一的 git 同步口：提交 → fetch → rebase -X theirs → push，失败 60 秒后整段重试一次
function gitSync(paths, msg) {
  const st = git(["status", "--short", ...paths]);
  if (!st.stdout.trim()) return "无变化不提交";
  git(["add", ...paths]);
  const cm = git(["commit", "-m", msg]);
  if (cm.status !== 0) return "无实质变化";
  for (let attempt = 1; attempt <= 2; attempt++) {
    git(["fetch", "origin"]);
    const rb = git(["rebase", "-X", "theirs", "origin/main"]);
    if (rb.status !== 0) {
      git(["rebase", "--abort"]);
    } else {
      const ph = git(["push"]);
      if (ph.status === 0) return "已推送";
    }
    if (attempt === 1) {
      console.log("[warn] git 同步首次失败（CI 快照撞车？），60 秒后重试");
      spawnSync("ping", ["-n", "61", "127.0.0.1"], { cwd: ROOT, encoding: "utf8" });
    }
  }
  return "提交本地（推送未成，下周自动重试或手动 push）";
}

// 增量看板：抖音 sweep 上次日期 / 本地未推送数 / 上次面经增量提交
function board() {
  const sw = git(["log", "--grep=抖音", "--grep=sweep", "-i", "-1", "--format=%h %ad %s", "--date=short"]).stdout.trim();
  git(["fetch", "origin"]);
  const unpushed = (git(["rev-list", "--count", "origin/main..HEAD"]).stdout.trim() || "?");
  const lastExp = git(["log", "--grep=chore(exp)", "-1", "--format=%h %ad %s", "--date=short"]).stdout.trim();
  return [
    `- 抖音 sweep 上次：${sw || "git 历史无记录（上批 12-04，要跑在群里喊）"}`,
    `- 本地未推送提交：${unpushed}${unpushed !== "0" ? "（注意）" : ""}`,
    `- 上次面经增量：${lastExp || "无"}`,
  ].join("\n");
}

let added = 0, err = 0, none = 0, gitMsg = DRY ? "（dry 试跑，未动 git）" : "";
let ansNote = "";
try {
  if (!DRY) {
    // 1. 面经增量抓取（feed 2 页 + 渲染 10 篇新帖 + 重建索引）
    run("面经抓取", [PY, "tools/nc_collect.py", "--feed", "2", "--fetch", "10", "--build"], 1800_000);
    // 2. 缺口答案（只补新题，断点续跑；量大时可超 30 分钟）
    //    USTC 网关校外不可达 → 跳过这一步，不阻断周更（题面增量照样入库）
    if (await canReachUstc()) {
      try {
        const ansOut = run("答案增补", [PY, "tools/exp_answers.py", "--all-gaps", "--flow"], 3600_000);
        const m = ansOut.match(/完成 ok=(\d+) err=(\d+)/);
        added = m ? +m[1] : 0; err = m ? +m[2] : 0;
      } catch (e) {
        ansNote = "（答案增补失败：" + String(e.message).slice(0, 120) + "）";
        err = -1;
      }
    } else {
      ansNote = "（USTC 网关不可达，本轮跳过答案增补；连校园网后重跑即可补）";
      err = -1;
    }
    // 3. 合口径 + 构建 + 校验
    const fuseOut = run("合口径", [PY, "tools/exp_fuse.py"]);
    const f = fuseOut.match(/none (\d+)/);
    none = f ? +f[1] : -1;
    run("构建", [PY, "tools/build.py"], 600_000);
    run("校验", [PY, "tools/validate.py"], 300_000);
    // 4. git 同步（合并后唯一一次）
    gitMsg = gitSync(["sources/", "dist/experiences.html", "dist/exp-answers.js"],
      "chore(exp): 面经周增补（新面经题面 + 缺口参考答案）");
  }
  const text = `本周面经增补完成：新增参考答案 ${added} 条（失败 ${err}）${ansNote || ''}，合口径缺口 none=${none}，git ${gitMsg}。\n【增量看板】\n${board()}`;
  console.log(JSON.stringify({ notice: [{ title: "周增量流水线", text }] }));
} catch (e) {
  console.log(JSON.stringify({ notice: [{ title: "周增量流水线", text: `失败：${String(e.message).slice(0, 200)}` }] }));
  process.exit(1);
}
