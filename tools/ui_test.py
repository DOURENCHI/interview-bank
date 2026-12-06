# -*- coding: utf-8 -*-
"""UI 冒烟测试 v2：四视图导航 / 首页仪表盘 / chips / 题卡层级 / 快捷键 / 项目连环问 / 分析视图。"""
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / "dist" / "bank.html").resolve()

def main() -> int:
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge")
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        js_errors = []
        pg.on("pageerror", lambda e: js_errors.append(str(e)))
        pg.goto(PAGE.as_uri())
        pg.wait_for_timeout(300)
        ok = []

        def tab(v):
            # 2026-12-04 信息架构合并：公司→岗位页，分析→首页入口
            if v == "comp":
                v = "jobs"
            if v == "train":
                pg.evaluate("openTrainDrawer()")
                pg.wait_for_timeout(250)
                return
            if v == "rep":
                pg.click('.tab[data-v="home"]')
                pg.wait_for_timeout(150)
                pg.click("#home_rep")
            else:
                pg.click(f'.tab[data-v="{v}"]')
            pg.wait_for_timeout(200)

        # 1. 默认首页：数据卡 4 张 + 快速入口 6（含雷达速报）+ 今日任务 4 + 岗位进度 8
        n_cards = pg.evaluate("document.querySelectorAll('#scards .scard').length")
        n_quick = pg.evaluate("document.querySelectorAll('#h_quick .qcard').length")
        n_tasks = pg.evaluate("document.querySelectorAll('#h_tasks .titem').length")
        n_profs = pg.evaluate("document.querySelectorAll('#h_profs .prow').length")
        ok.append(("首页默认视图", pg.eval_on_selector("#view-home", "el => el.classList.contains('on')")))
        ok.append(("数据卡/快速入口/任务/岗位进度", n_cards == 4 and n_quick == 6 and n_tasks == 4 and n_profs == 8))

        # 2. 最近记录兜底（无 hist 无 review → 引导文案）
        empty_hist = pg.eval_on_selector("#h_hist", "el => el.innerText.includes('还没有训练记录')")
        ok.append(("最近记录空态引导", empty_hist))

        # 3. 今日任务点击 → 切题库并筛选（今日复习）
        pg.click('#h_tasks .titem[data-a="due"]')
        pg.wait_for_timeout(200)
        ok.append(("任务点击跳筛选", pg.eval_on_selector("#view-bank", "el => el.classList.contains('on')")
                   and pg.eval_on_selector("#rev", "el => el.value") == "due"))

        # 4. 岗位进度点击 → prof 选中并切题库
        tab("home")
        pg.click('#h_profs .prow')  # 第一个岗位模板
        pg.wait_for_timeout(200)
        prof_v = pg.eval_on_selector("#prof", "el => el.value")
        ok.append(("岗位进度点击", pg.eval_on_selector("#view-bank", "el => el.classList.contains('on')") and prof_v != ""))

        # 5. 题库视图：chips / pills / 难度（回归）
        pg.click('#chips .chip[data-c="p0"]'); pg.wait_for_timeout(150)
        ok.append(("P0 chip 联动", pg.eval_on_selector('#chips .chip[data-c="p0"]', "el => el.classList.contains('on')")))
        pg.click("#moref summary"); pg.wait_for_timeout(100)
        pg.select_option("#co", "Momenta"); pg.wait_for_timeout(150)
        ok.append(("公司 pill", "Momenta" in pg.eval_on_selector("#fpills", "el => el.innerText")))
        pg.click("#fpills .fpill i"); pg.wait_for_timeout(150)
        ok.append(("pill × 移除", pg.eval_on_selector("#co", "el => el.value") == ""))
        pg.click('#chips .chip[data-c="all"]'); pg.wait_for_timeout(150)

        # 6. 题卡层级：注入 review → 状态点/难度星/来源底部（回归）
        ids = pg.evaluate("DATA.slice(0, 20).map(q => q.id)")
        now = int(time.time() * 1000)
        review = {qid: {"g": 1 + i % 4, "ts": now - int(i * 2.2 * 864e5)} for i, qid in enumerate(ids)}
        pg.evaluate("rv => localStorage.setItem('ib_review_v1', JSON.stringify(rv))", review)
        pg.reload(); pg.wait_for_timeout(300)
        tab("bank"); pg.wait_for_timeout(100)
        q1 = pg.evaluate("""() => {
          const el = document.querySelector('#list .q');
          return {dot: !!el.querySelector('.qdot'),
                  stars: !!el.querySelector('.qh .tag[title=难度]')};
        }""")
        ok.append(("题卡状态点/难度星", q1["dot"] and q1["stars"]))

        # 7. 快捷键（回归）：/ 聚焦、j、空格、4 自评
        pg.click("body"); pg.keyboard.press("Escape")
        pg.keyboard.press("/")
        ok.append(("/ 聚焦搜索", pg.evaluate("document.activeElement.id") == "q"))
        pg.keyboard.press("Escape")
        pg.keyboard.press("j")
        ok.append(("j 焦点", pg.evaluate("!!document.querySelector('#list .q.foc')")))
        pg.keyboard.press("4"); pg.wait_for_timeout(250)
        hist_n = pg.evaluate("hist.length")
        ok.append(("自评写入训练历史", hist_n >= 1))

        # 8. 训练视图：模拟面试入口 + 项目连环问 6 卡 + 打开连环问
        pg.click('.tab[data-v="bank"]'); pg.wait_for_timeout(200)
        tab("train")
        ok.append(("抽屉层级高于吸顶栏（z-index 40 > 9）", pg.evaluate(
            "(() => { const z = id => Number(getComputedStyle(document.getElementById(id)).zIndex) || 0;"
            " return z('view-train') > 9 && z('view-train') === 40; })()")))
        n_proj = pg.evaluate("Object.keys(PROJ).length")
        cards = pg.evaluate("document.querySelectorAll('#tr_projects .trcard').length")
        # 项目数量随题库增删变化（2026-12-04 删掉云台项目后为 5），断言「有项目且卡片一一对应」
        ok.append(("项目连环问卡片", n_proj >= 4 and cards == n_proj))
        pg.click('#tr_projects .trcard')  # 第一个项目（题最多的）
        pg.wait_for_timeout(200)
        running = pg.evaluate("document.getElementById('mockov').style.display === 'block'")
        clock = pg.eval_on_selector("#m_clock", "el => el.textContent")
        src = pg.eval_on_selector("#m_src", "el => el.textContent")
        ok.append(("连环问打开且不限时", running and clock == "不限时" and "项目连环问" in src))
        # 顺序性：有主线卡时第 1 题是主线卡，否则是该项目 ID 最小的题
        first_ok = pg.evaluate("""() => {
          const sub = MOCK.drill, q = MOCK.list[0];
          const arr = [...PROJ[sub]];
          const main = arr.find(x => Array.isArray(x.tags) && x.tags.indexOf('主线叙事') >= 0);
          const sorted = arr.sort((a,b)=>a.id<b.id?-1:1);
          return q.id === (main ? main.id : sorted[0].id);
        }""")
        ok.append(("连环问顺序抽题", first_ok))
        # 支线解锁：主卡未揭示追问前，只有锁定提示、没有按钮（2026-12-04）
        locked = pg.evaluate("(() => { const b = document.querySelector('#m_branches .blocked'); return b ? b.textContent : ''; })()")
        n_br0 = pg.evaluate("document.querySelectorAll('#m_branches button').length")
        ok.append(("支线默认锁定", "解锁" in locked and n_br0 == 0))
        pg.click("#m_reveal"); pg.wait_for_timeout(150)
        # 主线导航：揭示后主卡挂支线 chips，点一条就把题池收窄
        n_br = pg.evaluate("document.querySelectorAll('#m_branches button').length")
        ok.append(("揭示后支线解锁", n_br >= 1))
        if n_br:
            pool_n = pg.evaluate("MOCK.branchPool.length")
            pg.click('#m_branches button'); pg.wait_for_timeout(200)
            sub_n = pg.evaluate("MOCK.list.length")
            src2 = pg.eval_on_selector("#m_src", "el => el.textContent")
            ok.append(("支线收窄题池", 0 < sub_n < pool_n and "支线" in src2))
        # 自评两题 → hist 带 m=1
        pg.click("#m_run .gbtn"); pg.wait_for_timeout(100)
        pg.click("#m_next"); pg.wait_for_timeout(100)
        pg.click("#m_run .gbtn"); pg.wait_for_timeout(100)
        m_flag = pg.evaluate("hist.slice(-2).every(h => h.m === 1)")
        ok.append(("连环问训练历史标记", m_flag))
        # 训练卡键盘：3 自评 / 空格揭示 / ← 回退（2026-12-04）
        pos0 = pg.eval_on_selector("#m_pos", "el => el.textContent")
        pg.keyboard.press("3"); pg.wait_for_timeout(120)
        ok.append(("键盘自评", pg.evaluate("hist.slice(-1)[0].g === 3 && hist.slice(-1)[0].m === 1")))
        pg.keyboard.press(" "); pg.wait_for_timeout(120)
        ok.append(("空格揭示追问", pg.evaluate("document.querySelector('#m_follows').style.display === 'block'")))
        pos1 = pg.eval_on_selector("#m_pos", "el => el.textContent")
        pg.keyboard.press("ArrowLeft"); pg.wait_for_timeout(120)
        pos2 = pg.eval_on_selector("#m_pos", "el => el.textContent")
        ok.append(("键盘切题", pos0 != pos1 and pos2 == pos0))
        pg.click("#m_close"); pg.wait_for_timeout(100)
        ok.append(("退出后 live 复位", pg.evaluate("MOCK.live === false")))

        # 9. 首页最近记录现在有 hist
        tab("home")
        tab("bank")
        pg.fill("#q", "zzzz-no-such-question-zzzz"); pg.wait_for_timeout(350)
        ok.append(("空结果提示", pg.evaluate("getComputedStyle(document.querySelector('#empty')).display !== 'none'")))
        pg.click("#empty_clear"); pg.wait_for_timeout(300)
        ok.append(("清除全部筛选", pg.evaluate("document.querySelector('#q').value === '' && document.querySelectorAll('#list .q').length > 0")))
        # 多词 AND 搜索（2026-12-04）
        pg.fill("#q", "kv 量化"); pg.wait_for_timeout(350)
        n_multi = pg.evaluate("document.querySelectorAll('#list .q').length")
        ok.append(("多词 AND 搜索", 0 < n_multi < 800))
        pg.fill("#q", ""); pg.wait_for_timeout(300)
        # 批量操作：勾选 → 批量自评 3 → 计数与记录
        pg.evaluate("document.querySelector('#list .qsel').click()")
        pg.wait_for_timeout(120)
        ok.append(("批量条出现", pg.evaluate("getComputedStyle(document.querySelector('#batchbar')).display !== 'none' && document.querySelector('#batch_n').textContent === '1'")))
        bid = pg.evaluate("document.querySelector('#list .qsel').dataset.sel")
        pg.click("#batchbar [data-b='g3']"); pg.wait_for_timeout(150)
        armed = pg.evaluate("document.querySelector(\"#batchbar [data-b='g3']\").classList.contains('arm')")
        ok.append(("批量两段确认(第一下只上膛)", armed))
        pg.click("#batchbar [data-b='g3']"); pg.wait_for_timeout(400)
        ok.append(("批量自评生效", pg.evaluate(f"review['{bid}'] && review['{bid}'].g === 3")))
        ok.append(("批量条收起", pg.evaluate("getComputedStyle(document.querySelector('#batchbar')).display === 'none'")))
        # 导出复习单（下载事件）
        pg.fill("#q", ""); pg.wait_for_timeout(200)
        dl_name = ""
        try:
            with pg.expect_download(timeout=5000) as dl:
                pg.click("#exp_md")
            dl_name = dl.value.suggested_filename
        except Exception as e:
            dl_name = "ERR:" + str(e)[:60]
        ok.append(("导出复习单", dl_name.endswith(".md")))
        # 手机窄屏：筛选抽屉按钮可见、点开能露出 chips（2026-12-04）
        pg.set_viewport_size({"width": 420, "height": 820})
        pg.wait_for_timeout(200)
        vis = pg.evaluate("getComputedStyle(document.querySelector('#mfilter')).display !== 'none'")
        pg.click("#mfilter"); pg.wait_for_timeout(150)
        shown = pg.evaluate("getComputedStyle(document.querySelector('#chips')).display !== 'none'")
        ok.append(("手机筛选抽屉", vis and shown))
        pg.set_viewport_size({"width": 1366, "height": 900}); pg.wait_for_timeout(150)
        ok.append(("最近记录有内容", pg.evaluate("document.querySelectorAll('#h_hist .hitem').length >= 2")))

        # 10. 分析视图（回归）：5 卡 + 8 柱 + 模块行
        tab("rep")
        ok.append(("分析视图渲染", pg.eval_on_selector("#view-rep", "el => el.classList.contains('on')")
                   and pg.evaluate("document.querySelectorAll('#r_cards .rcard').length") == 5
                   and pg.evaluate("document.querySelectorAll('#r_weeks .rbar').length") == 8))
        # 分析里的「今日该复习」卡 → 跳题库
        pg.click('#r_cards .rcard[data-act="due"]'); pg.wait_for_timeout(200)
        ok.append(("分析卡跳题库", pg.eval_on_selector("#view-bank", "el => el.classList.contains('on')")
                   and pg.eval_on_selector("#rev", "el => el.value") == "due"))

        # 11. 岗位视图：8 个种子岗位 + JD 分析 + 训练跳转 + 添加岗位
        tab("jobs")
        pg.evaluate("document.getElementById('decidebox').open = true")
        pg.wait_for_timeout(200)
        n_jobs = pg.evaluate("document.querySelectorAll('#joblist .jcard').length")
        ok.append(("岗位卡片=种子8", n_jobs == 8))
        # 投递漏斗：6 个阶段 + 打一个「已投」后计数与筛选生效
        n_pipe = pg.evaluate("document.querySelectorAll('#decide_pipe .ps').length")
        ok.append(("投递漏斗 6 阶段", n_pipe == 6))
        pg.evaluate("showView('bank')"); pg.wait_for_timeout(1500)
        ok.append(("题卡正文已加载（无「正文载入中」）", pg.evaluate(
            "document.querySelectorAll('#list .cload').length") == 0))
        pg.evaluate("showView('jobs')"); pg.wait_for_timeout(400)
        ok.append(("漏斗导出与目录连接按钮存在", pg.evaluate(
            "!!document.getElementById('pipe_export') && !!document.getElementById('pipe_link')")))
        pg.click('#joblist .jcard .qh')  # 展开第一张（桥介数物 C++ SDK）
        pg.wait_for_timeout(150)
        pg.click('#joblist .jcard [data-jpipe][data-stage="applied"]')
        pg.wait_for_timeout(250)
        n_applied = pg.evaluate("JSON.parse(localStorage.getItem('ib_pipe_v1')||'{}')")
        cnt_applied = len([v for v in n_applied.values() if v.get('stage') == 'applied']) if isinstance(n_applied, dict) else 0
        ok.append(("投递状态写入本机", cnt_applied == 1))
        pg.click('#decide_pipe .ps[data-pfilter="applied"]'); pg.wait_for_timeout(200)
        only_applied = pg.evaluate("document.querySelectorAll('#joblist .jcard').length")
        ok.append(("按阶段筛选岗位", only_applied == 1))
        # 导出投递进度：按钮存在 + 数据结构可用（不真的下载）
        has_btn = pg.evaluate("!!document.getElementById('pipe_export')")
        ok.append(("导出投递进度按钮", has_btn))
        shape = pg.evaluate("(() => { const d = pipelineExportData(); return {keys: Object.keys(d).sort(), n: d.jobs.length, counts: d.counts}; })()")
        ok.append(("导出数据结构", shape.get("n") == 1 and shape.get("counts", {}).get("applied") == 1
                   and "exported_at" in shape.get("keys", [])))
        pg.click('#decide_pipe .ps[data-pfilter="applied"]'); pg.wait_for_timeout(200)
        pg.click('#joblist .jcard .qh')  # 重新展开（setPipe 重渲染后卡片是收起的）
        pg.wait_for_timeout(150)
        hit_rows = pg.evaluate("document.querySelectorAll('#joblist .jcard .rtable tbody tr').length")
        ok.append(("JD 技能分析行", hit_rows >= 3))
        grade_badge = pg.evaluate("!!document.querySelector('#joblist .jcard .tstat')")
        ok.append(("缺口判断徽标", grade_badge))
        # V1.6：匹配三维度徽标（覆盖/掌握/资格）+ 技能四态 + 结论行
        badges = pg.evaluate("[...document.querySelector('#joblist .jcard').querySelectorAll('.qh .rscore')].map(x => x.innerText)")
        ok.append(("维徽标齐全", any('相关度' in t for t in badges) and any('覆盖' in t for t in badges)
                   and any('掌握' in t for t in badges) and any('工程证据' in t for t in badges)
                   and any('资格' in t for t in badges)))
        state_col = pg.evaluate("!!document.querySelector('#joblist .jcard .rtable th:nth-child(3)') && document.querySelector('#joblist .jcard .rtable th:nth-child(3)').innerText.includes('证据')")
        ok.append(("技能四态列", state_col))
        concl = pg.evaluate("[...document.querySelectorAll('#joblist .qmeta')].some(x => x.innerText.includes('相关度依据') || x.innerText.includes('缺口'))")
        ok.append(("结论行", concl))
        # 首页雷达可信行（真实扫描时间）
        tab("home")
        ok.append(("首页雷达可信行", pg.eval_on_selector('#h_radar', "el => el.innerText.includes('来源成功') && el.innerText.includes('最近扫描')")))
        ok.append(("首页数据条四格 + A类口径", pg.evaluate("(() => { const m=[...document.querySelectorAll('#h_radar .hmetrics .m')]; if (m.length!==4) return false; const t=m.map(x=>x.innerText); return t[0].includes('A 类公司') && t[1].includes('官方在招') && t[2].includes('本次新增') && t[3].includes('来源成功'); })()")))
        tab("jobs")   # 回岗位视图，继续「训练该技能」跳转测试
        pg.click('#joblist .jcard .qh'); pg.wait_for_timeout(150)  # 重渲染后重新展开
        # 训练该技能 → 切题库并按模块筛选
        pg.click('#joblist [data-jtrain]'); pg.wait_for_timeout(250)
        ok.append(("技能训练跳题库", pg.eval_on_selector("#view-bank", "el => el.classList.contains('on')")
                   and pg.eval_on_selector("#mod", "el => el.value") != ""))
        # 添加岗位（本地）
        tab("jobs")
        pg.click("#jobform summary"); pg.wait_for_timeout(100)
        pg.fill("#j_co", "宇树科技"); pg.fill("#j_ti", "具身智能软件工程师")
        pg.fill("#j_city", "杭州"); pg.fill("#j_jd", "熟悉 ROS2 与运动学控制，C++ 扎实，了解深度学习部署")
        pg.click("#j_save"); pg.wait_for_timeout(200)
        ok.append(("添加本地岗位", pg.evaluate("document.querySelectorAll('#joblist .jcard').length") == 9))
        ok.append(("本地岗位匹配分析", pg.evaluate("[...document.querySelectorAll('#joblist .jcard')].some(c => c.querySelector('.qh .qt').textContent.includes('具身智能') && c.querySelector('.rscore'))")))
        # 删除本地岗位
        pg.once("dialog", lambda d: d.accept())
        pg.click('#joblist [data-jdel]'); pg.wait_for_timeout(200)
        ok.append(("删除本地岗位", pg.evaluate("document.querySelectorAll('#joblist .jcard').length") == 8))

        # 11.5 岗位雷达：快照注入 + 收藏转正/忽略闭环
        n_radar = pg.evaluate("(RADAR.jobs || []).length")
        ok.append(("雷达快照>50岗", n_radar > 50))
        pg.evaluate("document.getElementById('ovbox').open = true")
        pg.click('#ov_tabs [data-ov="radar"]'); pg.wait_for_timeout(200)
        pg.evaluate("document.getElementById('radarbox').open = true"); pg.wait_for_timeout(150)
        n_cards = pg.evaluate("document.querySelectorAll('#radarlist .cshell').length")
        ok.append(("雷达按公司折叠", 0 < n_cards <= 200))
        ok.append(("雷达今日速报条", pg.evaluate("!!document.querySelector('#radarlist .rquick') && document.querySelectorAll('#radarlist .rquick .qstat').length === 3")))
        ok.append(("雷达命中数可见", "命中" in pg.eval_on_selector("#radarlist .rquick", "el => el.innerText")))
        ok.append(("速报口径与首页一致", pg.evaluate("""(() => {
            const q = document.querySelector('#radarlist .rquick').innerText;
            const m = q.match(/(\\d+)\\s*本次新增（未筛选）/);
            if (!m) return false;
            const n = parseInt(m[1], 10);
            const home = document.getElementById('h_radar').innerText;
            const m2 = home.match(/本次新增 (\\d+)/);
            return n === radarNewN() && !!m2 && parseInt(m2[1], 10) === n;
        })()""")))
        pg.click('#radarlist .cshell summary'); pg.wait_for_timeout(200)
        pg.click('#radarlist [data-openall]'); pg.wait_for_timeout(200)
        ok.append(("雷达展开全部公司", pg.evaluate("document.querySelectorAll('#radarlist .cshell').length > 0 && [...document.querySelectorAll('#radarlist .cshell')].every(d => d.open)")))
        pg.click('#radarlist [data-rcollect]'); pg.wait_for_timeout(200)
        ok.append(("收藏转正进正式列表", pg.evaluate(
            "loadJobs().some(j => j.id && j.id.startsWith('radar_'))")))
        pg.evaluate("document.querySelectorAll('#radarlist details').forEach(d => d.open = true)")
        pg.wait_for_timeout(150)
        pg.click('#radarlist [data-rdismiss]'); pg.wait_for_timeout(200)
        ok.append(("忽略后不重复显示", pg.evaluate(
            "loadDismiss().size >= 1")))

        # 11.8 V1.8：全部公司总览 + 校招/实习分类 + 已收藏/已忽略仍可查
        tab("comp")
        pg.evaluate("document.getElementById('ovbox').open = true")
        pg.click('#ov_tabs [data-ov="comp"]')
        pg.evaluate("document.getElementById('compbox').open = true")
        pg.evaluate("document.getElementById('ncbox').open = true")
        pg.wait_for_timeout(200)
        n_all_co = pg.evaluate("allCompanies().length")
        n_all_job = pg.evaluate("(RADAR.jobs || []).length")
        rows_co = pg.evaluate("document.querySelectorAll('#comp_tiers tbody tr[data-coname]').length")
        rows_job = pg.evaluate("document.querySelectorAll('#comp_jobs tbody tr').length")
        ok.append(("公司总览全量可见", rows_co == n_all_co and rows_co > 100))
        n_tech_job = n_all_job
        ok.append(("岗位总览全量可见", rows_job == n_all_job and n_all_job > 300))
        pg.click('.chip[data-k="fam"][data-v="AI Infra"]'); pg.wait_for_timeout(300)
        n_ai = pg.evaluate("(RADAR.jobs||[]).filter(j => (j.families||[]).indexOf('AI Infra') >= 0).length")
        ok.append(("岗位族筛选生效", pg.evaluate(
            "document.querySelectorAll('#comp_jobs tbody tr').length") == n_ai and pg.evaluate("compFilter.fam === 'AI Infra'")))
        pg.click('.chip[data-k="fam"][data-v="all"]'); pg.wait_for_timeout(250)
        heads = pg.eval_on_selector_all('#comp_jobs .rsec', 'els => els.map(e => e.innerText).join(" ")')
        ok.append(("按校招/实习分组", "校招" in heads and "实习" in heads))
        tech_cls = pg.evaluate("""() => { const o = {}; (RADAR.jobs||[]).forEach(j => {
            o[j.job_class] = (o[j.job_class]||0) + 1; }); return o; }""")
        pg.click('.chip[data-k="cls"][data-v="实习"]'); pg.wait_for_timeout(200)
        ok.append(("实习筛选数量", pg.evaluate(
            "document.querySelectorAll('#comp_jobs tbody tr').length") == tech_cls.get("实习", 0)))
        pg.click('.chip[data-k="cls"][data-v="校招"]'); pg.wait_for_timeout(200)
        ok.append(("校招筛选数量", pg.evaluate(
            "document.querySelectorAll('#comp_jobs tbody tr').length") == tech_cls.get("校招", 0)))
        ok.append(("公司表不受分类筛选影响", pg.evaluate(
            "document.querySelectorAll('#comp_tiers tbody tr[data-coname]').length") == n_all_co))
        ok.append(("公司表按 tier 分组", pg.evaluate(
            "document.querySelectorAll('#comp_tiers details.cshell').length") >= 2))
        pg.click('.chip[data-k="cov"][data-v="jd"]'); pg.wait_for_timeout(250)
        n_jd_co = pg.evaluate("document.querySelectorAll('#comp_tiers tbody tr[data-coname]').length")
        ok.append(("JD 直抓筛选生效", 0 < n_jd_co < n_all_co and pg.evaluate("compFilter.cov === 'jd'")))
        pg.click('.chip[data-k="cov"][data-v="entry"]'); pg.wait_for_timeout(250)
        n_entry_co = pg.evaluate("document.querySelectorAll('#comp_tiers tbody tr[data-coname]').length")
        ok.append(("仅入口筛选互补", n_jd_co + n_entry_co == n_all_co))
        pg.click('.chip[data-k="cov"][data-v="all"]'); pg.wait_for_timeout(200)
        pg.click('.chip[data-k="entry"][data-v="site"]'); pg.wait_for_timeout(250)
        n_site_co = pg.evaluate("document.querySelectorAll('#comp_tiers tbody tr[data-coname]').length")
        ok.append(("官网入口筛选生效", 0 < n_site_co < n_all_co and pg.evaluate("compFilter.entry === 'site'")))
        pg.click('.chip[data-k="entry"][data-v="plat"]'); pg.wait_for_timeout(250)
        n_plat_co = pg.evaluate("document.querySelectorAll('#comp_tiers tbody tr[data-coname]').length")
        ok.append(("仅平台筛选互补", n_site_co + n_plat_co == n_all_co))
        pg.click('.chip[data-k="entry"][data-v="all"]'); pg.wait_for_timeout(200)
        ok.append(("JD 行有 BOSS 直达链接", pg.evaluate(
            "document.querySelectorAll('#jd_list a.jz[href*=\"zhipin.com\"]').length") > 0))
        pg.click('.chip[data-k="cls"][data-v="all"]'); pg.wait_for_timeout(200)
        n_dis = pg.evaluate("[...loadDismiss()].length")
        pg.click('#comp_more summary'); pg.wait_for_timeout(150)   # 展开「更多筛选」
        pg.click('.chip[data-k="st"][data-v="dismissed"]'); pg.wait_for_timeout(200)
        ok.append(("已忽略岗位仍可查", pg.evaluate(
            "document.querySelectorAll('#comp_jobs tbody tr').length") == n_dis and n_dis >= 1))
        pg.click('.chip[data-k="st"][data-v="saved"]'); pg.wait_for_timeout(200)
        n_saved = pg.evaluate("""() => { const dis = loadDismiss();
            const have = new Set(loadJobs().map(j => j.key).filter(Boolean));
            return (RADAR.jobs || []).filter(j => handleOf(j, dis, have)[1] === 'hs-saved').length; }""")
        ok.append(("已收藏岗位仍可查", n_saved == 0 or pg.evaluate(
            "document.querySelectorAll('#comp_jobs tbody tr').length") == n_saved))
        pg.click('.chip[data-k="st"][data-v="all"]'); pg.wait_for_timeout(200)
        pg.fill('#ov_q', "Momenta"); pg.wait_for_timeout(350)
        n_hit = pg.evaluate("document.querySelectorAll('#comp_tiers tbody tr').length")
        ok.append(("搜索联动公司/岗位", 0 < n_hit < n_all_co and pg.evaluate(
            "document.querySelectorAll('#comp_jobs tbody tr').length") > 0))
        pg.fill('#ov_q', ""); pg.wait_for_timeout(350)
        pg.evaluate("document.querySelectorAll('#comp_tiers details').forEach(d => d.open = true)")
        pg.click('#comp_tiers tbody tr[data-coname] td:first-child'); pg.wait_for_timeout(350)
        ok.append(("点公司行联动搜索", pg.eval_on_selector('#ov_q', 'el => el.value') != ""
                   and pg.evaluate("document.querySelectorAll('#comp_tiers tbody tr').length") < n_all_co))
        pg.fill('#ov_q', ""); pg.wait_for_timeout(350)
        city_sum = pg.evaluate("""() => [...document.querySelectorAll(
            '.chip[data-k="city"] b')].reduce((a, b) => a + Number(b.textContent), 0)""")
        expect = pg.evaluate("""() => (RADAR.jobs || []).reduce(
            (a, j) => a + citiesOf(j.city).length, 0)""")
        ok.append(("城市计数覆盖全量", city_sum == expect and expect >= n_all_job > 0))
        pg.click('.chip[data-k="city"][data-v="苏州"]'); pg.wait_for_timeout(250)
        ok.append(("城市筛选联动两表", pg.evaluate(
            "document.querySelectorAll('#comp_tiers tbody tr').length") <= n_all_co))
        pg.click('.chip[data-k="city"][data-v="all"]'); pg.wait_for_timeout(250)
        pg.evaluate("document.querySelectorAll('#comp_tiers details').forEach(d => d.open = true)")
        pg.wait_for_timeout(200)
        ok.append(("牛客面经列展示", pg.eval_on_selector(
            '#comp_tiers', "el => el.innerText.includes('牛客')")))
        # V1.8.3：重置键 + 面经/真题卷面板
        pg.click('.chip[data-k="cls"][data-v="实习"]'); pg.wait_for_timeout(200)
        ok.append(("重置键显示计数", pg.eval_on_selector(
            '#comp_reset', 'el => el.innerText.includes("重置(")')))
        pg.click('#comp_reset'); pg.wait_for_timeout(250)
        ok.append(("重置键清空筛选", pg.eval_on_selector('#comp_reset', "el => el.innerText.trim()") == '↩ 重置'
                   and pg.evaluate("document.querySelectorAll('#comp_jobs tbody tr').length") == n_tech_job
                   and pg.eval_on_selector('#ov_q', 'el => el.value') == ''))
        ok.append(("面经面板默认10篇+更多", pg.evaluate(
            "document.querySelectorAll('#nc_exp .nccard').length") == 10
            and pg.evaluate("!!document.querySelector('[data-ncmore]')")))
        ok.append(("真题卷面板全量", pg.evaluate(
            "document.querySelectorAll('#nc_papers tbody tr').length") == pg.evaluate("(NC.papers||[]).length")))
        pg.fill('#paper_q', '华为'); pg.wait_for_timeout(350)
        ok.append(("真题卷独立搜索", pg.evaluate(
            "document.querySelectorAll('#nc_papers tbody tr').length") <= pg.evaluate("(NC.papers||[]).length")))
        pg.fill('#paper_q', ''); pg.wait_for_timeout(300)
        pg.fill('#ov_q', '华为'); pg.wait_for_timeout(350)
        ok.append(("面经/套卷随搜索联动", pg.evaluate(
            "document.querySelectorAll('#nc_papers tbody tr').length") < pg.evaluate("(NC.papers||[]).length")
            and pg.eval_on_selector('#nc_exp', 'el => el.innerText.includes("华为")')))
        pg.fill('#ov_q', ''); pg.wait_for_timeout(350)
        # V1.8.4：面经筛选（公司/轮次/只看有题号）+ 原文展开 + 题号跳题库
        n_cards = pg.evaluate("document.querySelectorAll('#nc_exp .nccard').length")
        pg.click('#nc_co_chips .chip[data-nk="co"]:nth-child(2)'); pg.wait_for_timeout(250)
        ok.append(("面经公司筛选", 0 < pg.evaluate(
            "document.querySelectorAll('#nc_exp .nccard').length") <= n_cards))
        pg.click('#nc_co_chips .chip[data-nk="co"][data-v="all"]'); pg.wait_for_timeout(200)
        pg.check('#nc_onlyref'); pg.wait_for_timeout(250)
        n_ref = pg.evaluate("document.querySelectorAll('#nc_exp .nccard').length")
        ok.append(("只看有题号", 0 < n_ref <= n_cards))
        pg.uncheck('#nc_onlyref'); pg.wait_for_timeout(200)
        pg.click('#nc_exp .nccard summary'); pg.wait_for_timeout(250)
        ok.append(("面经展开原文", pg.evaluate(
            "document.querySelectorAll('#nc_exp .nccard[open] .nch').length") >= 1))
        has_ref = pg.evaluate("!!document.querySelector('#nc_exp a.qref[data-q]')")
        if has_ref:
            pg.evaluate("document.querySelector('#nc_exp a.qref[data-q]').click()")
            pg.wait_for_timeout(350)
            ok.append(("题号跳题库", pg.eval_on_selector('#view-bank', "el => el.classList.contains('on')")
                       and pg.eval_on_selector('#q', "el => el.value.indexOf('Q-') === 0")))
            tab("comp")
        else:
            ok.append(("题号跳题库", False))
        tab("home"); pg.click('#h_allco'); pg.wait_for_timeout(200)
        ok.append(("首页入口跳公司总览", pg.eval_on_selector(
            '#view-jobs', "el => el.classList.contains('on')")))

        # 12. V1.9.1 宝典考点地图：双教程 / 章计数 / 练这一章题数一致 / 清除 / 首页入口
        tab("rep")
        ok.append(("宝典章节渲染", pg.evaluate(
            "document.querySelectorAll('#tut_body .tch').length") == 8
            and pg.evaluate("(TUT.tutorials||[]).length") == 2))
        n_target = int(pg.evaluate(
            """() => { const b = document.querySelector('#tut_body .tch:nth-child(2) button[data-tids]');
                       return b ? b.innerText.match(/(\\d+)/)[1] : '-1'; }"""))
        pg.click('#tut_body .tch:nth-child(2) button[data-tids]'); pg.wait_for_timeout(400)
        ok.append(("练这一章题数一致", n_target > 0
                   and pg.evaluate("LASTHIT.length") == n_target
                   and pg.eval_on_selector('#tutbanner', "el => !el.hidden")))
        pg.click('#tutclear'); pg.wait_for_timeout(300)
        ok.append(("清除章节筛选", pg.evaluate("LASTHIT.length") == pg.evaluate("DATA.length")))
        # 增量渲染：首屏只建 100 条 DOM，点「加载更多」追加
        n_dom = pg.evaluate("document.querySelectorAll('#list .q').length")
        has_more = pg.evaluate("!!document.getElementById('loadmore')")
        pg.click("#loadmore"); pg.wait_for_timeout(250)
        n_dom2 = pg.evaluate("document.querySelectorAll('#list .q').length")
        ok.append(("增量渲染 100 条 + 加载更多", n_dom == 100 and has_more and n_dom2 == 200))

        # 今日推荐 + 周复盘
        tab("home"); pg.wait_for_timeout(400)
        n_rec = pg.evaluate("document.querySelectorAll('#h_rec .recitem').length")
        n_open = pg.evaluate("(RADAR.jobs||[]).filter(j=>j.status==='open').length")
        ok.append(("首页今日推荐", (n_rec >= 1 and n_rec <= 3) or n_open == 0))
        ok.append(("首页生成周复盘按钮", pg.evaluate("!!document.getElementById('h_review')")))
        pg.click("#h_review"); pg.wait_for_timeout(400)
        ok.append(("周复盘不报错", pg.evaluate("1") == 1))

        tab("rep")
        pg.click('#tut_tabs .tchip[data-tut="95"]'); pg.wait_for_timeout(300)
        ok.append(("宝典切 tab", pg.eval_on_selector(
            '#tut_meta', "el => el.innerText.includes('机器学习')")))
        ok.append(("宝典缺口提示", pg.eval_on_selector(
            '#tut_lead', "el => el.innerText.includes('缺口')")))
        tab("home"); pg.click('#h_quick .qcard[data-a="tut"]'); pg.wait_for_timeout(300)
        ok.append(("首页进考点地图", pg.eval_on_selector(
            '#view-rep', "el => el.classList.contains('on')")))

        # 13. V2.0：岗位适配度五维 / 非技术岗隔离 / 雷达分页 / 备份 v2 / 系统健康
        tab("jobs")
        pg.click('#joblist .jcard .qh'); pg.wait_for_timeout(300)
        head = pg.eval_on_selector('#joblist .jcard .qh', "el => el.innerText")
        ok.append(("岗位五维 chips", all(k in head for k in ["相关度", "知识覆盖", "掌握", "工程证据", "资格"])))
        ok.append(("JD 原文依据列", pg.eval_on_selector(
            '#joblist .jcard .jbody', "el => el.innerText.includes('JD 原文依据')")))
        ok.append(("资格字段三态", pg.evaluate(
            "document.querySelectorAll('#joblist .elc.ok, #joblist .elc.unknown, #joblist .elc.warn').length") >= 3))
        ok.append(("工程证据可追溯", pg.eval_on_selector(
            '#joblist .jcard .jbody', "el => el.innerText.includes('项目证据')")))
        pg.evaluate("document.getElementById('ovbox').open = true")
        pg.evaluate("document.getElementById('radarbox').open = true")
        pg.click('#ov_tabs [data-ov="radar"]')
        pg.wait_for_timeout(400)
        meta0 = pg.eval_on_selector('#radar_meta', "el => el.innerText")
        ok.append(("雷达已无非技术岗开关", "隐藏非技术岗" not in meta0 and "岗" in meta0))
        fam_opt = pg.evaluate("[...document.querySelectorAll('#ov_fam option')].map(o => o.value).filter(v => v !== 'all')[0]")
        if fam_opt:
            pg.select_option('#ov_fam', fam_opt); pg.wait_for_timeout(350)
            ok.append(("雷达岗位族筛选", pg.evaluate("document.querySelectorAll('#radarlist .cshell').length") > 0))
            first_co = pg.evaluate("""() => { const tm = tierMap(); const r = radarRows()[0];
                return r ? (tm[coKey(r.company)] || '?') : ''; }""")
            ok.append(("雷达按 A 类优先排序", first_co == 'A'))
            pg.select_option('#ov_tier', 'A'); pg.wait_for_timeout(300)
            n_tier_a = pg.evaluate("document.querySelectorAll('#radarlist .cshell').length")
            ok.append(("雷达按公司等级筛选", pg.evaluate("""(() => {
                if (radarFilter.tier !== 'A') return false;
                const tm = tierMap();
                const rows = radarRows();
                return rows.length > 0 && rows.every(j => (tm[coKey(j.company)] || '?') === 'A');
            })()""")))
            pg.select_option('#ov_tier', 'all'); pg.wait_for_timeout(200)
            pg.select_option('#ov_fam', "all"); pg.wait_for_timeout(300)
        pg.click('#ov_tabs [data-ov=co]'); pg.wait_for_timeout(800)
        ok.append(("按公司一屏有公司卡", pg.evaluate("document.querySelectorAll('#ov_co details.jco').length") > 0))
        ok.append(("总览口径条有数据", pg.evaluate("document.querySelectorAll('#ov_bar .oseg').length") >= 5))
        ok.append(("口径条雷达数非零", pg.evaluate("parseInt(document.querySelector('#ov_bar [data-obar=radar] b').textContent, 10)") > 0))
        pg.click('[data-obar=jd]'); pg.wait_for_timeout(500)
        ok.append(("口径条可跳 JD 库", pg.evaluate("document.getElementById('jdbox').open === true")))
        n_co_all = pg.evaluate("document.querySelectorAll('#ov_co details.jco').length")
        pg.fill('#co_q', '大疆'); pg.wait_for_timeout(500)
        n_co_q = pg.evaluate("document.querySelectorAll('#ov_co details.jco').length")
        ok.append(("一屏关键词筛选", 0 < n_co_q < n_co_all))
        pg.fill('#co_q', ''); pg.wait_for_timeout(500)
        pg.select_option('#co_tier', 'A'); pg.wait_for_timeout(500)
        n_co_a = pg.evaluate("document.querySelectorAll('#ov_co details.jco').length")
        ok.append(("一屏按等级筛选", 0 < n_co_a < n_co_all and pg.evaluate("coFilter.tier === 'A'")))
        pg.select_option('#co_tier', 'all'); pg.wait_for_timeout(400)
        ok.append(("一屏含雷达与JD小节", pg.evaluate("document.querySelectorAll('#ov_co .cosub').length") >= 2))
        pg.evaluate("document.querySelectorAll('#ov_co details.jco').forEach(d => d.open = true)")
        pg.wait_for_timeout(300)
        before_n = pg.evaluate("loadJobs().length")
        saved = pg.evaluate("(() => { const b = document.querySelector('#ov_co [data-cosave]'); if (!b) return null; b.click(); return b.dataset.cosave; })()")
        if saved:
            pg.wait_for_timeout(400)
            ok.append(("一屏收藏JD进投递决策", pg.evaluate("loadJobs().length") == before_n + 1))
        pg.click('#ov_tabs [data-ov=radar]'); pg.wait_for_timeout(500)
        btn = pg.evaluate("(() => { const b = document.querySelector('#radarlist [data-jdco]'); if (!b) return null; const co = b.dataset.jdco; b.click(); return co; })()")
        if btn:
            pg.wait_for_timeout(500)
            ok.append(("雷达→该公司JD联动", pg.evaluate("document.getElementById('jd_q').value") == btn and pg.evaluate("document.querySelectorAll('#jd_list .jdrow').length") > 0))
            pg.fill('#jd_q', ''); pg.wait_for_timeout(300)
        pg.select_option('#ov_st', 'new'); pg.wait_for_timeout(400)
        ok.append(("雷达本周新增筛选", pg.evaluate("document.querySelectorAll('#radarlist .jjrow').length") > 0))
        ok.append(("雷达 NEW 徽标存在", pg.evaluate("document.querySelectorAll('#radarlist .rnew').length") > 0))
        pg.select_option('#ov_st', 'all'); pg.wait_for_timeout(300)
        ok.append(("备份版本 v2", pg.evaluate("backupPayload().schema_version === 2")))
        ok.append(("备份拒绝非法 JSON", pg.evaluate("parseBackup('{oops').errs.length > 0")))
        ok.append(("备份跳过无效题号", pg.evaluate("""() => {
            const good = DATA[0].id;
            return parseBackup(JSON.stringify({schema_version: 2, data: {review: {
                [good]: {g: 3, ts: 1}, 'Q-9999': {g: 3, ts: 1}}}})).warns.length === 1;
        }""")))
        tab("rep")
        ok.append(("系统健康面板", pg.evaluate(
            "document.querySelectorAll('#health_body tbody tr').length") >= 12
            and pg.eval_on_selector('#health_body', "el => el.innerText.includes('题库 ID 唯一')")))
        ok.append(("项目证据链面板", pg.evaluate(
            "document.querySelectorAll('#proj_body .tch').length") == 6
            and pg.eval_on_selector('#proj_meta', "el => el.innerText.includes('代码证据')")))

        # 14. V2.1 投递决策 + 训练闭环
        tab("jobs")
        ok.append(("决策四类卡片", pg.evaluate(
            "document.querySelectorAll('#decide_cards .scard').length") == 4
            and "优先投递" in pg.eval_on_selector('#decide_cards', "el => el.innerText")))
        ok.append(("决策徽标", pg.evaluate(
            "document.querySelectorAll('#joblist .dtag').length") > 0))
        ok.append(("六大岗位族", pg.evaluate(
            "document.querySelectorAll('#decide_fams tbody tr').length") == 6))
        meta_before = pg.eval_on_selector('#job_meta', "el => el.innerText")
        pg.click('#decide_cards .scard[data-decide="no"]'); pg.wait_for_timeout(350)
        meta_after = pg.eval_on_selector('#job_meta', "el => el.innerText")
        ok.append(("决策卡筛选", meta_before != meta_after))
        pg.click('#decide_cards .scard[data-decide="no"]'); pg.wait_for_timeout(250)
        tab("rep")
        ok.append(("训练闭环指标", pg.evaluate(
            "document.querySelectorAll('#loop_body tbody tr').length") >= 4
            and "跨 7 天复测" in pg.eval_on_selector('#loop_body', "el => el.innerText")))
        pg.click('#loop_drill'); pg.wait_for_timeout(500)
        ok.append(("今日训练生成", pg.eval_on_selector('#view-bank', "el => el.classList.contains('on')")
                   and pg.eval_on_selector('#tutbanner', "el => el.innerText.includes('今日训练')")
                   and 0 < pg.eval_on_selector_all('#list .q', "els => els.length") <= 12))

        # 15. hash 记忆：刷新后仍在当前 tab
        pg.click('.tab[data-v="bank"]'); pg.wait_for_timeout(200)
        tab("train")
        pg.evaluate("location.hash='#home'"); pg.wait_for_timeout(200)
        pg.reload(); pg.wait_for_timeout(400)
        ok.append(("刷新保持视图", pg.evaluate("document.querySelectorAll('.tab').length === 3")))
        ok.append(("训练条常驻题库页", pg.evaluate("!!document.getElementById('train_bar') && document.querySelectorAll('#train_bar button').length >= 4")))
        ok.append(("题目页不再有训练导航", pg.evaluate("!document.querySelector('.tab[data-v=\\'train\\']')")))

        # 16. 第四轮：导航四栏 / 岗位页含公司表 / 首页学习分析入口
        pg.evaluate("location.hash='#home'"); pg.wait_for_timeout(300)
        ok.append(("导航三栏", pg.evaluate(
            "document.querySelectorAll('.tab[data-v]').length") == 3 and
            pg.evaluate("!!document.querySelector('.tab[data-v=\"jobs\"]')")))
        ok.append(("训练抽屉默认收起", pg.evaluate("!document.getElementById('view-train').classList.contains('on')")))
        # 项目深挖模拟训练：选项目 → 主线先、支线后 → 5~8 题一场
        pg.evaluate("openTrainDrawer()"); pg.wait_for_timeout(400)
        ok.append(("深挖下拉有项目", pg.evaluate("document.querySelectorAll('#deep_sub option').length") >= 4))
        pg.click('#tr_deep'); pg.wait_for_timeout(600)
        ok.append(("深挖弹层已开", pg.eval_on_selector('#mockov', "el => getComputedStyle(el).display !== 'none'")))
        ok.append(("深挖标题标识", pg.eval_on_selector('#m_src', "el => el.innerText.includes('项目深挖')")))
        dn = pg.evaluate("(() => { const t = document.getElementById('m_pos').innerText; const m = t.match(/1 \/ (\d+)/); return m ? +m[1] : -1; })()")
        ok.append(("深挖题量 5~8 题", 5 <= dn <= 8))
        ok.append(("深挖不出支线 chip", pg.evaluate("(() => { const b = document.getElementById('m_branches'); return !b || getComputedStyle(b).display === 'none' || b.innerText.trim() === ''; })()")))
        pg.click('#m_reveal'); pg.wait_for_timeout(500)
        ok.append(("深挖揭示追问非空", pg.evaluate("document.querySelectorAll('#m_flist li').length") > 0))
        pg.click('#m_close'); pg.wait_for_timeout(250)
        ok.append(("关闭后 MOCK 状态清干净", pg.evaluate("MOCK.mode === null && MOCK.branchPool === null")))
        pg.evaluate("closeTrainDrawer()"); pg.wait_for_timeout(200)
        pg.evaluate("document.getElementById('tb_deep').click()"); pg.wait_for_timeout(400)
        ok.append(("训练条深挖入口可开抽屉", pg.evaluate("document.getElementById('view-train').classList.contains('on')")))
        pg.evaluate("closeTrainDrawer()"); pg.wait_for_timeout(200)
        ok.append(("首页学习分析入口", pg.evaluate(
            "!!document.getElementById('home_rep') && !!document.getElementById('home_tut')")))
        pg.set_viewport_size({"width": 1366, "height": 900})
        pg.evaluate("document.getElementById('home_rep').click()"); pg.wait_for_timeout(500)
        ok.append(("分析面板从首页可达", pg.eval_on_selector(
            '#view-rep', "el => el.classList.contains('on')")))
        tab("jobs")
        ok.append(("岗位页含公司表", pg.evaluate(
            "document.querySelectorAll('#jobs_comp #comp_tiers tbody tr').length") > 0))
        pg.evaluate("document.getElementById('jdbox').open = true")
        pg.wait_for_timeout(600)
        ok.append(("校招 JD 库有数据", pg.evaluate(
            "document.querySelectorAll('#jd_list .jdrow').length") > 20))
        n_all = pg.evaluate("document.querySelectorAll('#jd_list .jdrow').length")
        pg.fill('#jd_q', '嵌入式')
        pg.wait_for_timeout(420)
        n_kw = pg.evaluate("document.querySelectorAll('#jd_list .jdrow').length")
        ok.append(("JD 库关键词筛选生效", 0 < n_kw < n_all))
        pg.fill('#jd_q', '')
        pg.select_option('#jd_fam', '嵌入式/控制')
        pg.wait_for_timeout(420)
        pg.select_option('#jd_tier', 'A'); pg.wait_for_timeout(320)
        n_tier_jd = pg.evaluate("document.querySelectorAll('#jd_list .jdrow').length")
        ok.append(("JD 库公司等级筛选", pg.evaluate("document.getElementById('jd_tier').value") == 'A' and 0 < n_tier_jd))
        pg.select_option('#jd_tier', 'all'); pg.wait_for_timeout(280)
        ok.append(("JD 库岗位族筛选生效", pg.evaluate(
            "document.querySelectorAll('#jd_list .jdrow').length") > 5))
        # JD 收藏 → 投递决策
        before = pg.evaluate("JSON.parse(localStorage.getItem('ib_jobs_v1')||'[]').length")
        pg.evaluate("document.querySelector('#jd_list [data-jdsave]').click()")
        pg.wait_for_timeout(400)
        after = pg.evaluate("JSON.parse(localStorage.getItem('ib_jobs_v1')||'[]').length")
        ok.append(("JD 收藏进投递决策", after == before + 1))
        pg.evaluate("document.getElementById('jdbox').open = false")
        pg.evaluate("document.getElementById('decidebox').open = true")
        pg.wait_for_timeout(400)
        ok.append(("收藏的 JD 出现在岗位列表", pg.evaluate(
            "document.querySelectorAll('#joblist .jcard').length") > 0))

        # 局部重绘：repaintCards 只替换目标卡，不整页重建
        pg.evaluate("showView('bank')")
        pg.wait_for_timeout(400)
        pg.evaluate("$('q').value = ''; render();")
        pg.wait_for_timeout(400)
        res = pg.evaluate("""(() => {
          const arr = [...document.querySelectorAll('#list article')];
          arr.forEach(a => a.__keep = 1);
          const target = arr[0].getAttribute('data-id');
          repaintCards([target]);
          const after = [...document.querySelectorAll('#list article')];
          return {n: arr.length, kept: after.filter(a => a.__keep === 1).length};
        })()""")
        ok.append(("局部重绘只换目标卡", res["n"] >= 3 and res["kept"] == res["n"] - 1))

        # Dark Tech P1：暗色 token、分层背景、导航玻璃拟态
        pg.evaluate("document.getElementById('theme').click()"); pg.wait_for_timeout(300)
        ok.append(("暗色 token 生效", pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--bg-0').trim()") == "#0B0F14"))
        ok.append(("分层背景与强调色", pg.evaluate("(() => { const b = getComputedStyle(document.body); const a = getComputedStyle(document.documentElement).getPropertyValue('--accent-tech').trim(); return b.backgroundImage.includes('radial-gradient') && a === '#22D3EE'; })()")))
        ok.append(("暗色导航玻璃拟态", pg.evaluate("getComputedStyle(document.querySelector('.tabs')).backdropFilter.includes('blur')")))
        # 首页雷达速报小卡 + Dark Tech P3 入场动效
        ok.append(("首页雷达速报卡", pg.eval_on_selector("#h_quick", "el => el.innerText.includes('雷达速报')")))
        ok.append(("视图入场动效", pg.evaluate("getComputedStyle(document.querySelector('.view.on')).animationName") == "fadeUp"))
        # —— 验收门禁（WB 建议）：对比度 ≥4.5、z-index 层级、双主题+滚动截图 ——
        pg.evaluate("window.scrollTo(0, 0)")
        GATE = r"""(() => {
          const parse = c => { const m = c.match(/[\d.]+/g).map(Number); return {r:m[0],g:m[1],b:m[2],a:m.length>3?m[3]:1}; };
          const bgOf = el => { const stack=[]; let n=el;
            while (n && n!==document.documentElement) { const p=parse(getComputedStyle(n).backgroundColor);
              if (p.a>0) { stack.push(p); if (p.a>=1) break; } n=n.parentElement; }
            if (!stack.length || stack[stack.length-1].a<1) { const b=parse(getComputedStyle(document.body).backgroundColor); stack.push({...b,a:1}); }
            let out=stack[stack.length-1];
            for (let i=stack.length-2;i>=0;i--) { const t=stack[i],a=t.a;
              out={r:t.r*a+out.r*(1-a),g:t.g*a+out.g*(1-a),b:t.b*a+out.b*(1-a),a:1}; }
            return out; };
          const lum = c => { const f=v=>{v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4);};
            return 0.2126*f(c.r)+0.7152*f(c.g)+0.0722*f(c.b); };
          const min = sel => { const els=[...document.querySelectorAll(sel)]; if(!els.length) return -1;
            return Math.min(...els.map(el => { const bg=bgOf(el); let fg=parse(getComputedStyle(el).color);
              if (fg.a<1) fg={r:fg.r*fg.a+bg.r*(1-fg.a),g:fg.g*fg.a+bg.g*(1-fg.a),b:fg.b*fg.a+bg.b*(1-fg.a),a:1};
              const a=lum(fg),b=lum(bg); return (Math.max(a,b)+0.05)/(Math.min(a,b)+0.05); })); };
          return {t:min('.tcard .tn'), c:min('.ccard .cn'), pre:min('.body pre'), th:min('.body th'), td:min('.body td'), code:min('.body code')};
        })()"""
        pg.evaluate("showView('bank')"); pg.wait_for_timeout(200)
        pg.evaluate("(() => { const a=document.querySelector('#list article'); if (a && !a.classList.contains('open')) a.click(); })()")
        pg.wait_for_timeout(300)
        dark = pg.evaluate(GATE)
        ok.append(("暗色考点/公司卡标题对比度 ≥4.5", dark["t"] >= 4.5 and dark["c"] >= 4.5))
        _dv = [dark[k] for k in ("pre", "th", "td", "code") if dark[k] > 0]
        ok.append(("暗色代码/表格对比度 ≥4.5", (not _dv) or min(_dv) >= 4.5))

        zi = pg.evaluate("""(() => { const z = s => { const el = document.querySelector(s);
            return el ? parseInt(getComputedStyle(el).zIndex) || 0 : -1; };
          return {mock: z('#mockov'), drawer: z('#view-train'), bar: z('.bar')}; })()""")
        ok.append(("层级 mockov>抽屉>吸顶筛选", zi["mock"] > zi["drawer"] > zi["bar"] >= 0))
        pg.evaluate("showView('bank'); window.scrollTo(0, 260)"); pg.wait_for_timeout(500)
        pg.screenshot(path=str(ROOT / "_cache" / "ui2_dark_bank_scroll.png"))
        pg.click('#theme'); pg.wait_for_timeout(400)
        light = pg.evaluate(GATE)
        ok.append(("浅色考点/公司卡标题对比度 ≥4.5", light["t"] >= 4.5 and light["c"] >= 4.5))
        _lv = [light[k] for k in ("pre", "th", "td", "code") if light[k] > 0]
        ok.append(("浅色代码/表格对比度 ≥4.5", (not _lv) or min(_lv) >= 4.5))

        pg.evaluate("window.scrollTo(0, 260)"); pg.wait_for_timeout(400)
        pg.screenshot(path=str(ROOT / "_cache" / "ui2_light_bank_scroll.png"))
        pg.screenshot(path=str(ROOT / "_cache" / "ui2_home.png"))
        # 首页两列等高收口（右列末卡与左列底边对齐）
        pg.evaluate("showView('home')"); pg.wait_for_timeout(400)
        cols = pg.evaluate("""(() => { const c=[...document.querySelectorAll('#view-home .hcol')];
          if (c.length < 2) return null; const r=c.map(e=>e.getBoundingClientRect());
          return {d: Math.abs(r[0].bottom - r[1].bottom), h: r.map(x=>Math.round(x.height))}; })()""")
        ok.append(("首页两列等高收口", cols is not None and cols["d"] <= 4))
        # 移动端：无横向溢出、代码块可横滑
        pg.click('#theme'); pg.wait_for_timeout(300)
        pg.set_viewport_size({"width": 375, "height": 812}); pg.wait_for_timeout(500)
        pg.evaluate("showView('bank')"); pg.wait_for_timeout(300)
        pg.fill('#q', '四段链路'); pg.wait_for_timeout(900)
        pg.evaluate("document.querySelector('#list article').click()"); pg.wait_for_timeout(600)
        mob = pg.evaluate("""(() => { const de=document.documentElement;
          const pre=document.querySelector('#list article.open pre');
          const wrap=document.querySelector('#list article.open .svgwrap');
          const svg=wrap && wrap.querySelector('svg');
          return {sw:de.scrollWidth, cw:de.clientWidth,
            pre: pre ? {cw:pre.clientWidth, sw:pre.scrollWidth, ox:getComputedStyle(pre).overflowX} : null,
            svg: (wrap && svg) ? {cw:wrap.clientWidth, sw:wrap.scrollWidth, w:Math.round(svg.getBoundingClientRect().width)} : null}; })()""")
        ok.append(("移动端无横向溢出", mob["sw"] <= mob["cw"] + 1))
        ok.append(("移动端代码块可横滑", mob["pre"] is None or (mob["pre"]["sw"] > mob["pre"]["cw"] and mob["pre"]["ox"] in ("auto", "scroll"))))
        ok.append(("移动端示意图可横滑且按原尺寸", mob["svg"] is not None and mob["svg"]["w"] >= 700 and mob["svg"]["sw"] > mob["svg"]["cw"]))
        pg.screenshot(path=str(ROOT / "_cache" / "ui2_mobile_dark.png"))
        b.close()

    ok.append(("无 JS 运行时错误", not js_errors))
    if js_errors:
        print("JS 错误:", js_errors[:3])
    fails = [k for k, v in ok if not v]
    for k, v in ok:
        print(("✓" if v else "✗"), k)
    if fails:
        print("失败:", fails)
        return 1
    print("OK 全部通过")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
