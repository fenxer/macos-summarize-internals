#!/usr/bin/env python3
# pysummary: 复刻 macOS SearchKit SKSummary 的抽取式摘要
# 输出格式与 sk_dump 完全一致, 便于逐行 diff 回归
#
# 已实证规则:
#  - 断句: [.!?]+闭引号后接空白+大写/换行才断; 小写不断; 。！？ 无条件断
#  - 分词: 小写折叠; 单字符词入索引; 连字符/点号拆开; 撇号保留;
#          邮箱在 @ 处拆开、域名保持整词; 数字(含单位数)成词; 小数按点拆
#  - 打分: TF-IDF 余弦, idf=1+ln(N/df), w=idf·ln(1+tf), q=idf·ln(1+qtf)/|Q|
#  - 名次: 得分降序, 平局后句在前, 无词句按原文顺序垫底
#  - 摘要: 名次前 k 句按原序; 同段相邻+"  ", 同段跳取+"...  ", 跨段+"\n\n"/"\n\n..."
import sys, re, math, unicodedata

TERMINALS = '.!?'
CJK_TERMINALS = '。！？'
CLOSERS = '"\'”’)]}»'
OPENERS = '"\'“‘([{«'

def segment(text):
    """返回 [(raw含尾空白, 段落号)]。段界 = 空行(\\n\\n)。"""
    n = len(text)
    spans = []
    start = 0
    i = 0
    while i < n:
        c = text[i]
        if c in CJK_TERMINALS:
            j = i + 1
            while j < n and (text[j] in CJK_TERMINALS or text[j] in CLOSERS):
                j += 1
            if j >= n:
                spans.append((start, n)); start = n; break
            k = j
            while k < n and text[k] in ' \t\n\r':
                k += 1
            spans.append((start, k))
            start = k; i = k
            continue
        if c in TERMINALS:
            j = i + 1
            while j < n and text[j] in TERMINALS:
                j += 1
            while j < n and text[j] in CLOSERS:
                j += 1
            if j < n and text[j] in ' \t\n\r':
                k = j
                saw_nl = False
                while k < n and text[k] in ' \t\n\r':
                    if text[k] in '\n\r':
                        saw_nl = True
                    k += 1
                if k >= n:
                    spans.append((start, n)); start = n; break
                m = k
                while m < n and text[m] in OPENERS:
                    m += 1
                if m < n:
                    nc = text[m]
                    if saw_nl or (nc.isalpha() and nc.upper() == nc and nc.lower() != nc):
                        spans.append((start, k))
                        start = k; i = k
                        continue
        i += 1
    if start < n:
        spans.append((start, n))
    out = []
    para = 0
    pending_break = False
    for (a, b) in spans:
        s = text[a:b]
        if not s.strip():
            continue
        if pending_break:
            para += 1
            pending_break = False
        # 本句 span 的尾部空白若含空行, 下一句进入新段落
        tail = s[len(s.rstrip()):]
        if re.search(r'\n[ \t\r]*\n', tail):
            pending_break = True
        while s.endswith('\n\n'):
            s = s[:-1]
        out.append((s, para))
    return out

def segment_spans(text):
    return [raw for raw, _ in segment(text)]

TOKEN_RE = re.compile(r"([A-Za-z0-9]+)@([A-Za-z0-9.]+)|[A-Za-z0-9]+(?:['’][A-Za-z]+)*")

def tokenize(sent):
    ts = []
    for m in TOKEN_RE.finditer(sent):
        if m.group(1):
            ts.append(m.group(1).lower())
            ts.append(m.group(2).lower())
        else:
            ts.append(m.group(0).lower())
    return ts

def score_all(toks, n):
    df = {}
    for ts in toks:
        for t in set(ts):
            df[t] = df.get(t, 0) + 1
    idf = {t: 1.0 + math.log(n / d) for t, d in df.items()}
    qtf = {}
    for ts in toks:
        for t in ts:
            qtf[t] = qtf.get(t, 0) + 1
    qvec = {t: idf[t] * math.log(1 + c) for t, c in qtf.items()}
    qnorm = math.sqrt(sum(v * v for v in qvec.values())) or 1.0
    q = {t: v / qnorm for t, v in qvec.items()}
    scores = []
    for ts in toks:
        if not ts:
            scores.append(None)
            continue
        tf = {}
        for t in ts:
            tf[t] = tf.get(t, 0) + 1
        w = {t: idf[t] * math.log(1 + c) for t, c in tf.items()}
        num = sum(q[t] * w[t] for t in w)
        den = math.sqrt(sum(v * v for v in w.values()))
        scores.append(num / den if den else 0.0)
    return scores

def summarize(text, maxk=8):
    text = unicodedata.normalize('NFC', text)
    segs = segment(text)
    sents = [raw for raw, _ in segs]
    paras = [p for _, p in segs]
    n = len(sents)
    out = [f"N {n}"]
    if n == 0:
        return out, sents, []
    toks = [tokenize(s) for s in sents]
    scores = score_all(toks, n)
    scored = [i for i in range(n) if scores[i] is not None]
    empty = [i for i in range(n) if scores[i] is None]
    order = sorted(scored, key=lambda i: (-scores[i], -i)) + empty
    rank = [0] * n
    for pos, i in enumerate(order):
        rank[i] = pos + 1
    for i in range(n):
        out.append(f"RANK {i} {rank[i]}")
    for i in range(n):
        out.append(f"SENT {i} {escape(sents[i])}")
    for k in range(1, min(n, maxk) + 1):
        chosen = sorted(i for i in range(n) if rank[i] <= k)
        parts = []
        for idx, i in enumerate(chosen):
            parts.append(sents[i])
            if idx + 1 < len(chosen):
                j = chosen[idx + 1]
                cross = paras[j] != paras[i]
                adjacent = j == i + 1
                if cross:
                    parts.append('\n\n' if adjacent else '\n\n...')
                else:
                    parts.append('  ' if adjacent else '...  ')
        out.append(f"SUMMARY {k} {escape(''.join(parts))}")
    return out, sents, rank

def escape(s):
    return s.replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t')

def main():
    with open(sys.argv[1], 'r', encoding='utf-8') as f:
        text = f.read()
    debug = '--scores' in sys.argv
    out, sents, rank = summarize(text)
    print('\n'.join(out))
    if debug:
        toks = [tokenize(s) for s in sents]
        for i, sc in enumerate(score_all(toks, len(sents))):
            print(f"SCORE {i} {sc:.9f} rank={rank[i]}", file=sys.stderr)

if __name__ == '__main__':
    main()
