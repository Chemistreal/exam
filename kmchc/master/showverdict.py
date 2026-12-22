# -*- coding: utf-8 -*-
"""showverdict — 순회 결과에서 지적과 판정만 보인다:  python3 showverdict.py <작업.output>"""
import json
import sys

d = json.loads(open(sys.argv[1], encoding='utf-8').read())
d = d.get('result', d)
d = json.loads(d) if isinstance(d, str) else d
for r in d['ranges']:
    print('=====', r['r'], '빠진 검증자', r['missing'], '판정', r.get('judged'))
    for q, fs in (r.get('findings') or {}).items():
        for f in fs:
            print(' ·', q, f['kind'], '|', f['text'])
    for j in r.get('judge') or []:
        print(' ▸', j['id'], j['verdict'], '|', j['reason'])
        for e in j.get('edits') or []:
            print('     [%s] %s\n       → %s' % (e['field'], e['before'], e['after']))
