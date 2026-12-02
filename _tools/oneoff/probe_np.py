# -*- coding: utf-8 -*-
"""探针：确认本会话沙箱是否拒绝打开命名管道（playwright 驱动传输依赖它）。"""
import _winapi

ADDR = r"\\.\pipe\dsh_np_probe_167"
try:
    srv = _winapi.CreateNamedPipe(ADDR, 3, 0, 255, 4096, 4096, 0, 0)
except OSError as e:
    print("CreateNamedPipe: FAIL ->", e)
    raise SystemExit(0)
try:
    try:
        cli = _winapi.CreateFile(ADDR, 0xC0000000, 0, 0, 3, 0, 0)
        print("named pipe client open: OK")
        _winapi.CloseHandle(cli)
    except OSError as e:
        print("named pipe client open: FAIL ->", e)
finally:
    _winapi.CloseHandle(srv)
