// 面经周增补：抓新面经 → 补缺口答案 → 合口径重建 → 提交推送 → 弹卡汇报
// 由中台脚本执行器每周一 09:40 调用（rules.json: 面经周增补 → expscript）
import { spawnSync } from "node:child_process";

const ROOT = "D:\\工程\\面试题库";
const PY = "D:\\Miniconda\\python.exe";
const ENV = { ...process.env, PYTHONIOENCODING: "utf-8" };

function run(label, args, timeoutMs = 900_000) {
  const r = spawnSync(args[0], args.slice(1), { cwd: ROOT, env: ENV, encoding: "utf8", timeout: timeoutMs });
  const tail = ((r.stdout || "") + (r.stderr || "")).trim().split(/\r?\n/).filter(Boolean).slice(-3).join(" ｜ ");
  if (r.status !== 0) throw new Error(`${label} 失败(exit ${r.status}): ${tail.slice(-300)}`);
  console.log(`[ok] ${label}: ${tail.slice(-200)}`);
  return r.stdout || "";
}

let added = 0, err = 0, none = 0, gitMsg = "";
try {
  // 1. 面经增量抓取（feed 2 页 + 渲染 10 篇新帖 + 重建索引）
  run("面经抓取", [PY, "tools/nc_collect.py", "--feed", "2", "--fetch", "10", "--build"], 1800_000);
  // 2. 缺口答案（只补新题，断点续跑；量大时可超 30 分钟）
  const ansOut = run("答案增补", [PY, "tools/exp_answers.py", "--all-gaps", "--flow"], 3600_000);
  const m = ansOut.match(/完成 ok=(\d+) err=(\d+)/);
  added = m ? +m[1] : 0; err = m ? +m[2] : 0;
  // 3. 合口径 + 构建 + 校验
  const fuseOut = run("合口径", [PY, "tools/exp_fuse.py"]);
  const f = fuseOut.match(/none (\d+)/);
  none = f ? +f[1] : -1;
  run("构建", [PY, "tools/build.py"], 600_000);
  run("校验", [PY, "tools/validate.py"], 300_000);
  // 4. 提交推送（有变化才提交；推送前变基躲 CI 快照）
  const st = spawnSync("git", ["status", "--short", "sources/", "dist/experiences.html", "dist/exp-answers.js"],
    { cwd: ROOT, encoding: "utf8" });
  if (st.stdout.trim()) {
    spawnSync("git", ["add", "sources/", "dist/experiences.html", "dist/exp-answers.js"], { cwd: ROOT, encoding: "utf8" });
    const cm = spawnSync("git", ["commit", "-m", "chore(exp): 面经周增补（新面经题面 + 缺口参考答案）"], { cwd: ROOT, encoding: "utf8" });
    if (cm.status === 0) {
      spawnSync("git", ["fetch", "origin"], { cwd: ROOT, encoding: "utf8" });
      const rb = spawnSync("git", ["rebase", "origin/main"], { cwd: ROOT, encoding: "utf8" });
      if (rb.status !== 0) { spawnSync("git", ["rebase", "--abort"], { cwd: ROOT, encoding: "utf8" }); gitMsg = "提交本地（变基失败未推送）"; }
      else {
        const ph = spawnSync("git", ["push"], { cwd: ROOT, encoding: "utf8" });
        gitMsg = ph.status === 0 ? "已推送" : "提交本地（推送被拒）";
      }
    } else gitMsg = "无实质变化";
  } else gitMsg = "无变化不提交";
  const text = `本周面经增补完成：新增参考答案 ${added} 条（失败 ${err}），合口径缺口 none=${none}，git ${gitMsg}。`;
  console.log(JSON.stringify({ notice: [{ title: "面经周增补", text }] }));
} catch (e) {
  console.log(JSON.stringify({ notice: [{ title: "面经周增补", text: `失败：${String(e.message).slice(0, 200)}` }] }));
  process.exit(1);
}
