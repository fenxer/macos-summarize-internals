#!/usr/bin/env python3
# exp2: 用 probe8 结论(小数按点拆)重测 05/11, 并细分邮箱假设
import re, math, unicodedata, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
from pysummary import segment_spans

def make_tokens(sents, mode):
    out = []
    for s in sents:
        ts = []
        if mode == 'T1_full_split':
            # 点号一律是分界: 小数/域名/邮箱全拆
            ts = [m.group(0).lower() for m in re.finditer(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)*", s)]
        elif mode == 'T2_mail_at':
            # @ 分界, 邮箱域名保持整体; 普通小数/域名拆
            for m in re.finditer(r"([A-Za-z0-9]+)@([A-Za-z0-9.]+)|[A-Za-z0-9]+(?:['’][A-Za-z]+)*", s):
                if m.group(1):
                    ts += [m.group(1).lower(), m.group(2).lower()]
                else:
                    ts.append(m.group(0).lower())
        out.append(ts)
    return out

def ranks_for(text, mode):
    sents = segment_spans(unicodedata.normalize('NFC', text))
    toks = make_tokens(sents, mode)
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

for f, target in [('corpus/05_numbers_case.txt', [3, 4, 2, 5, 1]),
                  ('corpus/11_hyphen_apos.txt', [3, 5, 4, 1, 2])]:
    text = open(f, encoding='utf-8').read()
    print(f"== {f}  系统名次={target}")
    for mode in ['T1_full_split', 'T2_mail_at']:
        r, sc = ranks_for(text, mode)
        mark = ' <<<< MATCH' if r == target else ''
        print(f"  {mode}: {r}  scores={[round(s, 4) for s in sc]}{mark}")
