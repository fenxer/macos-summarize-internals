#!/usr/bin/env python3
# exp_variants: 测试不同分词假设能否复现系统的 05/11 名次
import re, math, unicodedata, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
from pysummary import segment_spans

def ranks_for(text, token_re, drop=None):
    sents = segment_spans(unicodedata.normalize('NFC', text))
    toks = []
    for s in sents:
        ts = [m.group(0).lower() for m in token_re.finditer(s)]
        if drop:
            ts = [t for t in ts if not drop(t)]
        toks.append(ts)
    n = len(sents)
    df = {}
    for ts in toks:
        for t in set(ts):
            df[t] = df.get(t, 0) + 1
    idf = {t: 1.0 + math.log(n / d) for t, d in df.items()}
    qtf = {}
    for ts in toks:
        for t in ts:
            qtf[t] = qtf.get(t, 0) + 1
    qv = {t: idf[t] * math.log(1 + c) for t, c in qtf.items()}
    qn = math.sqrt(sum(v * v for v in qv.values())) or 1.0
    q = {t: v / qn for t, v in qv.items()}
    scores = []
    for ts in toks:
        tf = {}
        for t in ts:
            tf[t] = tf.get(t, 0) + 1
        w = {t: idf[t] * math.log(1 + c) for t, c in tf.items()}
        num = sum(q[t] * w[t] for t in w)
        den = math.sqrt(sum(v * v for v in w.values()))
        scores.append(num / den if den else 0.0)
    order = sorted(range(n), key=lambda i: (-scores[i], -i))
    rank = [0] * n
    for p, i in enumerate(order):
        rank[i] = p + 1
    return rank, scores

V = {
    # 当前: 连字符拆开, 小数保留
    'V0_现状': re.compile(r"\d+(?:\.\d+)*|[A-Za-z0-9]+(?:['’][A-Za-z]+)*"),
    # 连字符保留为整词
    'V1_连字符整词': re.compile(r"\d+(?:\.\d+)*|[A-Za-z0-9]+(?:['’\-][A-Za-z0-9]+)*"),
    # 邮箱整体保留 + 连字符拆开
    'V3_邮箱整词': re.compile(r"[A-Za-z0-9]+(?:[.@][A-Za-z0-9]+)+|\d+(?:\.\d+)*|[A-Za-z0-9]+(?:['’][A-Za-z]+)*"),
}
DROP = {
    '不丢': None,
    '丢小数': lambda t: '.' in t and t[0].isdigit(),
}

for f, target in [('corpus/05_numbers_case.txt', [3, 4, 2, 5, 1]),
                  ('corpus/11_hyphen_apos.txt', [3, 5, 4, 1, 2])]:
    text = open(f, encoding='utf-8').read()
    print(f"== {f}  系统名次={target}")
    for vn, rx in V.items():
        for dn, dr in DROP.items():
            r, sc = ranks_for(text, rx, dr)
            mark = ' <<<< MATCH' if r == target else ''
            print(f"  {vn}+{dn}: {r}  scores={[round(s,4) for s in sc]}{mark}")
