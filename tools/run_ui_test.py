# -*- coding: utf-8 -*-
"""ui_test 自动跑：自己挑一个装了 playwright 的解释器，不依赖调用者的环境。"""
import os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEST = ROOT / "tools" / "ui_test.py"
CANDIDATES = [
    sys.executable,
    r"C:\Users\DOUDOU\.workbuddy\binaries\python\envs\default\Scripts\python.exe",
    r"D:\Miniconda\python.exe",
    r"D:\Python\python.exe",
]

def has_playwright(py: str) -> bool:
    if not py or not Path(py).exists():
        return False
    try:
        r = subprocess.run([py, "-c", "import playwright"], capture_output=True, timeout=60)
        return r.returncode == 0
    except Exception:
        return False

def main() -> int:
    py = next((p for p in CANDIDATES if has_playwright(p)), None)
    if not py:
        print("[ui_test] 找不到装了 playwright 的 python，尝试过的：")
        for p in CANDIDATES:
            print("  -", p)
        return 3
    print(f"[ui_test] 解释器：{py}")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run([py, "-X", "utf8", str(TEST)], cwd=str(ROOT), env=env)
    print(f"[ui_test] exit={r.returncode}")
    return r.returncode

if __name__ == "__main__":
    sys.exit(main())
