# -*- coding: utf-8 -*-
import sys, re
from pathlib import Path
sys.path.insert(0, str(Path(r"D:\工程\面试题库\tools")))
import build as B
qs = B.load_questions()
def dice(a,b):
    sa,sb=set(a),set(b)
    return 2*len(sa&sb)/(len(sa)+len(sb)) if sa and sb else 0.0
queries = {
 "看门狗":None,"大小端":None,"结构体对齐":None,"启动":None,"HardFault":None,
 "定时器":None,"输入捕获":None,"开漏":None,"推挽":None,"GPIO":None,"PWM":None,
 "bootloader":None,"Flash 擦除":None,"DMA 原理":None,"UART 帧":None,"中断 原理":None,
 "低功耗":None,"按键":None,"ADC":None,"编码器":None,"帧协议":None,"串口":None,
 "printf":None,"map 文件":None,"编译":None,"多板":None,"适配":None,"OTA":None,
 "中断嵌套":None,"回调":None,"轮询":None,"断电":None,"备份":None,
}
for q in list(queries):
    best=[]
    for x in qs:
        s=dice(q, re.sub(r"\s+","",x["title"]))
        if s>0.3: best.append((round(s,2), x["id"], x["title"][:40], x["module"]))
    best.sort(reverse=True)
    print(f"== {q}:", "; ".join(f"{i}[{s}] {t}" for s,i,t,_ in best[:3]) or "无")