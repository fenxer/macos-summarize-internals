#!/usr/bin/env python3
# exp4: 用 CFStringTokenizer 的真实中文词元喂给复刻打分器, 验证打分公式对中文成立
import subprocess, math, unicodedata, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
from pysummary import score_all

text = unicodedata.normalize('NFC', open('corpus/10_chinese.txt', encoding='utf-8').read())
dump = subprocess.run(['tools/tok_dump', 'corpus/10_chinese.txt'], capture_output=True).stdout.decode('utf-8', 'replace')
sents, words = [], []
for line in dump.splitlines():
    parts = line.split(None, 3)
    if line.startswith('SENT'):
        rng = parts[2].strip('[]').split(',')
        sents.append((int(rng[0]), int(rng[0]) + int(rng[1])))
    elif line.startswith('WORD'):
        rng = parts[2].strip('[]').split(',')
        words.append((int(rng[0]), int(rng[0]) + int(rng[1])))
# CFStringTokenizer 的 range 是 UTF-16 码位; 对 BMP 中文与 Python 索引一致
toks = []
for (sa, sb) in sents:
    toks.append([text[wa:wb].lower() for (wa, wb) in words if wa >= sa and wb <= sb])
for i, ts in enumerate(toks):
    print(f"s{i} 词元: {'/'.join(ts)}")
scores = score_all(toks, len(toks))
order = sorted(range(len(toks)), key=lambda i: (-scores[i], -i))
rank = [0] * len(toks)
for p, i in enumerate(order):
    rank[i] = p + 1
print("复刻名次(苹果词元):", rank)
print("系统真实名次     :", [3, 2, 6, 5, 1, 4])
