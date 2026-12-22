# -*- coding: utf-8 -*-
"""applyround — 판정 하나를 은행에 반영하기까지의 걸음을 묶는다

  쓰임:  python3 applyround.py M03055_M03064 [--write]

  KMCHC_WORK/judge_<범위>.json (wfsave 가 둔 것)의 고침을 빌더에 붙이고, patch_batch 로 은행에
  옮기고, 게이트를 돌리고, 그 범위를 다시 prep 한다. ★고침이 한 곳이라도 빗나가면 아무것도 쓰지 않는다★.
  ★빌더를 손으로 고쳤으면 patch_batch.py 로 은행에 먼저 옮긴 뒤 부른다★ — 아니면 묵은 빌더로 보고 은행만 고친다(M02160).
  손으로 마저 고친 뒤에는  python3 applyround.py <범위> --write --skip-edits  로 나머지 걸음만 밟는다.
"""
import io
import json
import os
import re
import subprocess
import sys

import kwork

HERE = os.path.dirname(os.path.abspath(__file__))


def run(*a, cwd=HERE):
    r = subprocess.run(['python3', *a], capture_output=True, text=True, cwd=cwd)
    return r.returncode, r.stdout + r.stderr


BANK = os.path.join(HERE, 'master_bank.json')


def stale(m):
    """빌더로 다시 지은 배치가 ★고치기 전부터★ 은행과 다른가 — 다르면 덮어쓰기가 옛 문장을 되살린다.
    T13 과 T14 일부는 은행만 따로 고쳐 왔다(2026-12-22 에 M02143 이 이렇게 되돌아갈 뻔했다)."""
    code, out = run('patch_batch.py', m, '--legacy')
    n = re.search(r'문항 (\d+)/\d+ 갈림', out)
    return code != 0 or not n or n.group(1) != '0'


def everywhere(o, a, b):
    if isinstance(o, str):
        return o.replace(a, b)
    if isinstance(o, list):
        return [everywhere(x, a, b) for x in o]
    if isinstance(o, dict):
        return {k: everywhere(v, a, b) for k, v in o.items()}
    return o


def direct(fix, write):
    """은행을 바로 고친다. 선지는 문항 안의 인용까지 함께, 다른 칸은 그 칸에 하나뿐일 때만."""
    bank = json.load(io.open(BANK, encoding='utf-8'))
    by = {x['id']: x for x in bank}
    miss = 0
    for j in fix:
        it = by[j['id']]
        for e in j['edits']:
            f, bf, af = e['field'], e['before'], e['after']
            if f == 'choices':
                bf, af = (re.sub(r'^\s*[①②③④]\s*', '', t) for t in (bf, af))
                hit = [c for c in it['choices'] if bf in c]
                ok = len(hit) == 1
                if ok:
                    it.update(everywhere({k: v for k, v in it.items() if k != 'id'}, hit[0], hit[0].replace(bf, af)))
            else:
                v = it.get(f) or ''
                ok = isinstance(v, str) and (v.count(bf) == 1 or (bf not in v and af in v))
                if ok and bf in v:
                    it[f] = v.replace(bf, af)
            miss += not ok
            print('  %s [%s] %s' % (j['id'], f, '은행에 바로 붙임' if ok else '❌ 빗나감 — ' + bf[:60]))
    if miss:
        print('⛔ 빗나간 고침이 있다 — 은행을 손으로 고칠 것')
        raise SystemExit(1)
    if write:
        with io.open(BANK, 'w', encoding='utf-8') as g:
            json.dump(bank, g, ensure_ascii=False, indent=1)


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
    old = []
    if fix and '--skip-edits' not in sys.argv:
        sys.path.insert(0, HERE)
        import apply_judgment as A
        own = {j['id']: A.find_owner(j['id']) for j in fix}
        mods = {i: os.path.basename(p)[:-3] if p else None for i, p in own.items()}
        bad = {m for m in set(mods.values()) if m is None or stale(m)}
        old = [j for j in fix if mods[j['id']] in bad]
        if old:
            print('⚠ 묵은 빌더 %s — 은행을 바로 고친다(빌더로 덮어쓰지 않는다)' % sorted(map(str, bad)))
            direct(old, write)
            fix = [j for j in fix if j not in old]
    if old and not fix:
        if not write:
            return
    elif '--skip-edits' not in sys.argv:
        if old:
            d['judge'] = [j for j in d['judge'] if j not in old]
            f = kwork.path('judge_%s_new.json' % rng)
            json.dump(d, io.open(f, 'w', encoding='utf-8'), ensure_ascii=False)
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
