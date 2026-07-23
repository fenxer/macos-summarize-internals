#!/usr/bin/env python3
# exp3: 全 float32 流水线模拟 SearchKit 的 LUT+浮点累加, 看能否复现 04/09 的平局翻转
import math, unicodedata, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
import numpy as np
from pysummary import segment, tokenize

f32 = np.float32

def ranks_f32(text):
    text = unicodedata.normalize('NFC', text)
    segs = segment(text)
    sents = [raw for raw, _ in segs]
    n = len(sents)
    toks = [tokenize(s) for s in sents]
    # 词项 id: 按全文首次出现顺序(模拟倒排索引建库顺序)
    tid = {}
    for ts in toks:
        for t in ts:
            if t not in tid:
                tid[t] = len(tid)
    T = len(tid)
    df = [0] * T
    for ts in toks:
        for t in set(ts):
            df[tid[t]] += 1
    qtf = [0] * T
    for ts in toks:
        for t in ts:
            qtf[tid[t]] += 1
    # LUT: idf = 1 + logf(N/df), tfw = logf(1+x)  (float32)
    idf = [f32(1.0) + np.log(f32(n) / f32(d), dtype=f32) for d in df]
    def tfw(x):
        return np.log(f32(1 + x), dtype=f32)
    # 查询向量: qv = idf * logf(1+qtf), |Q| 按词项 id 序累加
    qv = [idf[t] * tfw(qtf[t]) for t in range(T)]
    qn2 = f32(0.0)
    for t in range(T):
        qn2 = f32(qn2 + f32(qv[t] * qv[t]))
    qn = np.sqrt(qn2, dtype=f32)
    qw = [f32(qv[t] / qn) for t in range(T)]
    # 文档权重 w = idf * logf(1+tf); 句内分母按句内词序累加
    acc = [f32(0.0)] * n
    den2 = [f32(0.0)] * n
    wmap = []
    for i, ts in enumerate(toks):
        tf = {}
        for t in ts:
            tf[t] = tf.get(t, 0) + 1
        wm = {}
        for t, c in tf.items():
            wm[tid[t]] = f32(idf[tid[t]] * tfw(c))
        wmap.append(wm)
        for t in ts:  # 按句内出现序累加分母(重复词只算一次? 先去重保持插入序)
            pass
        seen = set()
        for t in ts:
            ti = tid[t]
            if ti in seen:
                continue
            seen.add(ti)
            den2[i] = f32(den2[i] + f32(wm[ti] * wm[ti]))
    # 分子: 按词项 id 序遍历查询, 命中句子累加
    for t in range(T):
        for i in range(n):
            if t in wmap[i]:
                acc[i] = f32(acc[i] + f32(qw[t] * wmap[i][t]))
    scores = []
    for i in range(n):
        if not toks[i]:
            scores.append(None)
        else:
            scores.append(f32(acc[i] / np.sqrt(den2[i], dtype=f32)))
    scored = [i for i in range(n) if scores[i] is not None]
    empty = [i for i in range(n) if scores[i] is None]
    order = sorted(scored, key=lambda i: (-scores[i], -i)) + empty
    rank = [0] * n
    for p, i in enumerate(order):
        rank[i] = p + 1
    return rank, scores

import glob, subprocess
for f in sorted(glob.glob('corpus/*.txt')):
    text = open(f, encoding='utf-8').read()
    rank, scores = ranks_f32(text)
    truth = [int(l.split()[2]) for l in subprocess.run(['tools/sk_dump', f], capture_output=True, text=True).stdout.splitlines() if l.startswith('RANK')]
    ok = rank == truth
    print(f"{'PASS' if ok else 'FAIL'} {f}  f32={rank}" + ('' if ok else f"  系统={truth}"))
    if f.endswith(('04_paragraphs.txt', '09_long.txt')):
        pairs = [(1, 4)] if '04' in f else [(9, 12)]
        for a, b in pairs:
            print(f"    s{a}={scores[a]!r} s{b}={scores[b]!r}  f32差={float(scores[a]) - float(scores[b]):.3e}")
