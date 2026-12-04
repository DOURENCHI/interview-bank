#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""文本相似度：全库唯一一份 bigram / dice 实现。

原先 audit.py、nc_collect.py、nc_seed.py 各写一份，标点集合还不一致；
2026-12-04 合并到此处（标点为三处并集），改口径只改这一个文件。
"""
from __future__ import annotations

import re

_PUNCT = re.compile(r"[\s，。、？！：:（）()\[\]【】“”\"'…·—+,.?《》/\\\-]")


def bigrams(s: str) -> frozenset:
    """去标点小写后的二元组集合；不足两字时返回单字集合。"""
    t = _PUNCT.sub("", (s or "").lower())
    return frozenset(t[i:i + 2] for i in range(len(t) - 1)) or frozenset([t])


def dice(a: str, b: str) -> float:
    """两组 bigram 的 Dice 系数，0.0～1.0。"""
    A, B = bigrams(a), bigrams(b)
    return 2 * len(A & B) / (len(A) + len(B)) if A and B else 0.0
