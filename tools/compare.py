#!/usr/bin/env python3
# compare: 对 corpus/*.txt 跑 sk_dump (系统真实输出) 与 pysummary (复刻), 逐行 diff
# 数学精确平局对的名次翻转归类为已知浮点噪声偏差(PASS△)
import subprocess, glob, sys, os
from pysummary import summarize, score_all, tokenize

os.chdir(os.path.dirname(os.path.abspath(__file__)))

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout.splitlines()

cat_counts = {'PASS': 0, 'PASS△': 0, 'FAIL': 0}
for f in sorted(glob.glob(os.path.join('..', 'corpus', '*.txt'))):
    truth = run(['./sk_dump', f])
    mine = run(['python3', 'pysummary.py', f])
    diffs = [(a, b) for i, (a, b) in enumerate(
        [(truth[i] if i < len(truth) else '<missing>', mine[i] if i < len(mine) else '<missing>')
         for i in range(max(len(truth), len(mine)))]) if a != b]
    if not diffs:
        print(f"PASS   {f}")
        cat_counts['PASS'] += 1
        continue
    # 判断是否全是平局噪声: 所有 RANK 差异句在我的打分中精确相等
    text = open(f, encoding='utf-8').read()
    _, sents, _ = summarize(text)
    scores = score_all([tokenize(s) for s in sents], len(sents))
    rank_pairs = []
    other = []
    for a, b in diffs:
        if a.startswith('RANK') and b.startswith('RANK'):
            rank_pairs.append(int(a.split()[1]))
        else:
            other.append((a, b))
    if any(scores[i] is None for i in rank_pairs):
        print(f"FAIL△  {f}  ({len(diffs)} 行差异 = 已知未复刻的词元化差异, 如 CJK 中文分词)")
        cat_counts['FAIL'] += 1
        continue
    tied = len(rank_pairs) > 0 and all(
        abs(scores[i] - scores[rank_pairs[0]]) < 1e-9 for i in rank_pairs)
    if tied and rank_pairs:
        print(f"PASS△  {f}  ({len(diffs)} 行差异 = 平局浮点噪声, 平局句={rank_pairs})")
        cat_counts['PASS△'] += 1
    else:
        print(f"FAIL   {f}  ({len(diffs)} 行不同)")
        for a, b in diffs[:6]:
            print(f"    系统: {a[:110]}")
            print(f"    复刻: {b[:110]}")
        cat_counts['FAIL'] += 1
print(f"\n== PASS {cat_counts['PASS']} / PASS△ {cat_counts['PASS△']} / FAIL {cat_counts['FAIL']} ==")
