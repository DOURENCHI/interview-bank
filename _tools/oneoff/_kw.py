# -*- coding: utf-8 -*-
import sys
from pathlib import Path
sys.path.insert(0, str(Path(r"D:\工程\面试题库\tools")))
import build as B
qs = B.load_questions()
for kw in ["启动","复位","定时器","捕获","开漏","推挽","低功耗","按键","编码器","OTA","升级","帧","串口","打印","Map","map","编译","链接","适配","电源","调试","Bug","bug","架构","轮询","中断","死机","跳","滤波","采样","波特率","中断优先级","嵌套","栈","中断向量"]:
    hits=[(x["id"],x["title"][:42],x["module"]) for x in qs if kw in x["title"]]
    if hits:
        for h in hits[:6]: print(f"[{kw}] {h[0]} {h[1]} ({h[2]})")
    else:
        print(f"[{kw}] 无")