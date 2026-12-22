# -*- coding: utf-8 -*-
"""wfsave — 워크플로 결과를 꺼내 제자리에 둔다

  쓰임:  python3 wfsave.py <워크플로 output 파일>

  author        → drafts/<배치>_draft.json (저장소에 남는다)
  verify_judge  → KMCHC_WORK/judge_<범위>.json (apply_judgment 이 읽는 꼴) 과 순회 요약.
                  briefs/순회대장.tsv 에 한 줄씩 적는다 — 두 순회 연속 0건을 이 대장으로 센다.
                  ★조치가 있었으면 그 줄은 0건이 아니다.★ 정답이 출제 정답과 어긋나면 큰소리로 알린다.
"""
import io
import json
import os
import subprocess
import sys

import kwork

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, 'briefs', '순회대장.tsv')


def main():
    raw = io.open(sys.argv[1], encoding='utf-8').read()
    d = json.loads(raw[raw.index('{'):raw.rindex('}') + 1])
    r = d.get('result', d)
    if isinstance(r, str):
        r = json.loads(r)
    if r['kind'] == 'ledger':
        f = os.path.join(HERE, 'drafts', 'ledger_%s.json' % r['theme'].replace(' ', '_'))
        json.dump(r['areas'], io.open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        json.dump(r['plan'], io.open(f.replace('.json', '_plan.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('갈래 %d/4 · 개념 %d → %s' % (len(r['areas']), sum(len(a['concepts']) for a in r['areas']), f))
        return
    if r['kind'] == 'author':
        for b in r['batches']:
            if not b.get('items'):
                print('⛔ %s 초안 없음' % b['batch'])
                continue
            f = os.path.join(HERE, 'drafts', '%s_draft.json' % b['batch'].lower())
            json.dump({'items': b['items']}, io.open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print('✅ %s %d제 · 검토 %s → %s\n   %s' % (b['batch'], len(b['items']),
                  '있음' if b.get('reviewed') else '없음', f, (b.get('notes') or '')[:1500]))
        return
    bank = {x['id']: x for x in json.load(io.open(os.path.join(HERE, 'master_bank.json'), encoding='utf-8'))}
    day = subprocess.run(['date', '-u', '+%Y-%m-%dT%H:%M'], capture_output=True, text=True).stdout.strip()
    new = not os.path.exists(LEDGER)
    with io.open(LEDGER, 'a', encoding='utf-8') as L:
        if new:
            L.write('때(UTC)\t범위\t차단\tdefender\tfact오류\tfact주의\t고침\t오탐\t판정\t방식\n')
        for x in r['ranges']:
            if x['r'].startswith('M099'):               # 대조 시험 — 일부러 흠을 심은 묶음
                json.dump(x, io.open(kwork.path('control.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                print('대조 시험 — 지적한 문항:', {i: [f['kind'] for f in v] for i, v in x['findings'].items()})
                continue
            if x.get('missing'):
                print('⛔ %s — 빠진 검증자 %s · 대장에 적지 않는다' % (x['r'], x['missing']))
                continue
            n = {'solver차단': 0, 'defender': 0, 'fact오류': 0, 'fact주의': 0}
            for v in x['findings'].values():
                for f in v:
                    n[f['kind'].split()[0]] += 1
            bad = [a for a in x['answers'] if a['id'] in bank and bank[a['id']]['answer'] + 1 != a['answer']]
            n['solver차단'] += len(bad)
            for a in bad:
                print('‼ %s solver 답 %d ≠ 출제 정답 %d' % (a['id'], a['answer'], bank[a['id']]['answer'] + 1))
            fix = [j for j in x['judge'] if j['verdict'] == '고친다']
            L.write('\t'.join(str(v) for v in (day, x['r'], n['solver차단'], n['defender'], n['fact오류'],
                    n['fact주의'], len(fix), len(x['judge']) - len(fix), '함' if x['judged'] else '안 됨', 'v%d' % r.get('v', 1))) + '\n')
            f = kwork.path('judge_%s.json' % x['r'])
            json.dump(x, io.open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print('%s 차단%d defender%d ✗%d △%d · 고침 %s · %s' % (x['r'], n['solver차단'], n['defender'],
                  n['fact오류'], n['fact주의'], [j['id'] for j in fix], f))
            if not x['judged']:
                print('  ⚠ 판정이 돌아오지 않았다 — 지적은 위 파일의 findings 에 있다')


if __name__ == '__main__':
    main()
