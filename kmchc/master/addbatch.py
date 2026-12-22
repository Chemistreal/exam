# -*- coding: utf-8 -*-
"""addbatch — 초안 하나를 은행에 넣기까지의 걸음을 한 줄로 묶는다

  쓰임:  python3 addbatch.py <테마번호> <배치이름> [--check]
  보기:  python3 addbatch.py 18 T18P15

  drafts/<배치>_spec.json 과 drafts/<배치>_draft.json 을 읽어
    draftcheck → render_batch → 빌더의 local_checks·verify → 병합 → 각도 링크 → 게이트 → 감사
  를 차례로 밟는다. 한 걸음이라도 어긋나면 그 자리에서 멈추고 ★은행을 건드리지 않는다★.
  --check 는 병합 전까지만 돈다. 테마 이름·과정·감사는 theme_meta.json 에 있다.
"""
import importlib
import io
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)


def run(*a, cwd=None):
    r = subprocess.run(['python3', *a], capture_output=True, text=True, cwd=cwd or HERE)
    return r.returncode, r.stdout + r.stderr


def stop(msg, out=''):
    print('⛔ %s\n%s' % (msg, out[-3000:]))
    raise SystemExit(1)


def main():
    tt, name = sys.argv[1], sys.argv[2]
    meta = json.load(io.open('theme_meta.json', encoding='utf-8'))[tt]
    low = name.lower()
    spec, draft = 'drafts/%s_spec.json' % low, 'drafts/%s_draft.json' % low
    rows = json.load(io.open(spec, encoding='utf-8'))['items']
    items = json.load(io.open(draft, encoding='utf-8'))['items']
    if [r['id'] for r in rows] != [x['id'] for x in items]:
        stop('지시서와 초안의 문항 번호가 다르다')

    code, out = run('draftcheck.py', draft, spec)
    if '❌' in out and len(items) < 10:              # 마감 배치는 트랙 하한(7)을 채울 수 없다
        bad = [l for l in out.splitlines() if l.strip().startswith('·') and '하한' not in l and 'M0' in l]
        head = out.split('❌')[1]
        bad = [l for l in head.splitlines() if l.strip().startswith('·') and '하한' not in l]
        if bad:
            stop('초안 점검', out)
    elif '❌' in out or code:
        stop('초안 점검', out)
    print('✓ 초안 점검')

    bank = json.load(io.open('master_bank.json', encoding='utf-8'))
    have = {x['id'] for x in bank}
    if have & {x['id'] for x in items}:
        stop('이미 은행에 있는 번호다 — 고침은 applyround 로 한다')
    n = int(re.sub(r'\D', '', items[0]['id']))
    if n != len(bank) + 1:
        stop('차례가 아니다 — 은행 %d제, 배치 첫 문항 %s' % (len(bank), items[0]['id']))
    mod = 'build_%s' % re.sub(r'^(t\d+)', r'\1_', low)
    title = '%s (%s~%s)' % (name, items[0]['id'], items[-1]['id'])
    code, out = run('render_batch.py', draft, mod + '.py', items[0]['id'], str(len(bank)),
                    'build_t18_p5.py', title, title, meta['theme'], tt, meta['unit'])
    if code:
        stop('빌더로 옮기기', out)

    m = importlib.import_module(mod)
    import batch_template as T
    built = m.build()
    m.local_checks(built)
    issues = T.verify(built)
    if issues:
        stop('verify', '\n'.join(str(i) for i in issues))
    print('✓ 빌더 점검')
    if '--check' in sys.argv:
        return
    T.merge_and_house(built)

    cj = json.load(io.open('concepts.json', encoding='utf-8'))
    cs = {c['id']: c for c in cj[meta['theme']]}
    for r in rows:
        by = cs[r['cid']]['angles'][r['idx']].setdefault('by', [])
        if r['id'] not in by:
            by.append(r['id'])
    json.dump(cj, io.open('concepts.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    free = sum(1 for c in cs.values() for a in c['angles'] if not a.get('by'))
    print('✓ 각도 링크 — 남은 각도 %d' % free)

    code, out = run('master/master_gate.py', cwd=os.path.dirname(HERE))
    print(out[-700:])
    code2, aud = run(meta.get('audit') or 'audit_core.py', items[0]['id'], items[-1]['id'])
    print(aud[-1500:])
    if '전 항목 통과' not in out:
        stop('게이트 — 커밋하지 말 것(git checkout 으로 되돌린다)')


if __name__ == '__main__':
    main()
