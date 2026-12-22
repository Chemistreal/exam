# -*- coding: utf-8 -*-
"""roundstat — 순회대장에서 범위마다 '이어진 0건' 을 센다:  python3 roundstat.py [M03005 M03138]

마감은 v2 방식의 0건이 두 번 이어질 때다. 고침이 있던 순회는 0건이 아니고, 이어진 수를 끊는다.
지적이 모두 오탐이면 0건이다. 순회 밖에서 문항을 손으로 고치면 방식 칸에 '손고침' 을 적은 줄을 넣는다 —
순회로 세지 않지만 이어진 수를 끊는다. 판정까지 가지 않은 순회('함' 이 아닌 것)는 세지 않는다."""
import csv
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
lo, hi = (sys.argv + ['M00000', 'M99999'])[1:3] if len(sys.argv) == 3 else ('M00000', 'M99999')
rows = list(csv.reader(io.open(os.path.join(HERE, 'briefs', '순회대장.tsv'), encoding='utf-8'), delimiter='\t'))
run, n = {}, {}
for r in rows:
    if len(r) >= 10 and r[9] == '손고침':
        run[r[1]] = 0
        continue
    if len(r) < 10 or not r[1].startswith('M0') or r[1].startswith('M099') or r[9] != 'v2' or r[8] != '함':
        continue
    n[r[1]] = n.get(r[1], 0) + 1
    run[r[1]] = 0 if int(r[6]) else run.get(r[1], 0) + 1
done = 0
for k in sorted(run):
    if lo <= k[:6] <= hi:
        a, b = int(k[1:6]), int(k[8:13])
        done += (b - a + 1) if run[k] >= 2 else 0
        print('%s  순회 %d · 이어진 0건 %d%s' % (k, n[k], run[k], '  ✅ 마감' if run[k] >= 2 else ''))
print('v2 마감 %d제' % done)
