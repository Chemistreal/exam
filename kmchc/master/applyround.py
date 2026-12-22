# -*- coding: utf-8 -*-
"""applyround — 판정 하나를 은행에 반영하기까지의 걸음을 묶는다

  쓰임:  python3 applyround.py M03055_M03064 [--write]

  KMCHC_WORK/judge_<범위>.json (wfsave 가 둔 것)의 고침을 빌더에 붙이고, patch_batch 로 은행에
  옮기고, 게이트를 돌리고, 그 범위를 다시 prep 한다. ★고침이 한 곳이라도 빗나가면 아무것도 쓰지 않는다★.
  손으로 마저 고친 뒤에는  python3 applyround.py <범위> --write --skip-edits  로 나머지 걸음만 밟는다.
"""
import io
import json
import os
import subprocess
import sys

import kwork

HERE = os.path.dirname(os.path.abspath(__file__))


def run(*a, cwd=HERE):
    r = subprocess.run(['python3', *a], capture_output=True, text=True, cwd=cwd)
    return r.returncode, r.stdout + r.stderr


def main():
    rng = sys.argv[1]
    write = '--write' in sys.argv
    f = kwork.path('judge_%s.json' % rng)
    d = json.load(io.open(f, encoding='utf-8'))
    fix = [j for j in d['judge'] if j['verdict'] == '고친다']
    for j in d['judge']:
        print('%s %s — %s' % (j['id'], j['verdict'], j['reason'][:160]))
        for e in j['edits']:
            print('    [%s] %s\n      →  %s' % (e['field'], e['before'], e['after']))
    if '--skip-edits' not in sys.argv:
        code, out = run('apply_judgment.py', f)
        print(out)
        if '❌' in out or code:
            print('⛔ 빗나간 고침이 있다 — 빌더를 손으로 고친 뒤 --skip-edits 로 잇는다')
            raise SystemExit(1)
        if not write:
            return
        run('apply_judgment.py', f, '--write')
    if fix or '--skip-edits' in sys.argv:
        sys.path.insert(0, HERE)
        import apply_judgment as A
        for m in sorted({os.path.basename(A.find_owner(j['id']))[:-3] for j in fix}):
            code, out = run('patch_batch.py', m, '--write')
            print('── %s\n%s' % (m, out[-900:]))
            if code:
                print('⛔ 배치 검증에서 막혔다. 옛 배치의 묵은 지적이면 patch_batch %s --write --legacy' % m)
                raise SystemExit(1)
    code, out = run('master/master_gate.py', cwd=os.path.dirname(HERE))
    print(out[-500:])
    lo, hi = rng.split('_')
    run('agent_pipeline.py', 'prep', lo, hi)
    print('✓ %s 다시 깔았다' % rng)


if __name__ == '__main__':
    main()
