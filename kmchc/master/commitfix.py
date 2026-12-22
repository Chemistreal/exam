# -*- coding: utf-8 -*-
"""commitfix — 메시지가 '고쳤다'고 적은 문항이 ★은행에서 실제로 바뀌었을 때만★ 커밋·푸시한다

  쓰임:  python3 commitfix.py M03051,M03052 < 메시지        (바뀐 문항이 없으면 '-' 를 적는다)

  반영이 막혔는데 커밋만 나가 메시지가 사실과 달라진 일이 두 번 있었다(882df24 · ab53119).
  적은 문항과 HEAD 대비 바뀐 문항이 다르거나, 은행이 줄었거나, 게이트가 막히면 커밋하지 않는다.
"""
import io
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BR = 'claude/handoff-file-usage-bsdh9w'
TWICE = re.compile(r'(?<!\S)([가-힣][^\n/→①②③④]{7,90}?)[ ,.]+\1(?=[\s.,])')


def sh(*a, **k):
    return subprocess.run(a, capture_output=True, text=True, cwd=k.get('cwd', HERE), input=k.get('input'))


def main():
    said = set() if sys.argv[1] == '-' else set(sys.argv[1].split(','))
    msg = sys.stdin.read()
    old = {x['id']: x for x in json.loads(sh('git', 'show', 'HEAD:./master_bank.json').stdout)}
    new = {x['id']: x for x in json.load(io.open(os.path.join(HERE, 'master_bank.json'), encoding='utf-8'))}
    real = {i for i in new if i in old and new[i] != old[i]}
    added = set(new) - set(old)
    bad = []
    if set(old) - set(new):
        bad.append('은행에서 사라진 문항 %s' % sorted(set(old) - set(new)))
    if said - real - added:
        bad.append('고쳤다고 했으나 그대로인 문항 %s' % sorted(said - real - added))
    if real - said:
        bad.append('바뀌었는데 적지 않은 문항 %s' % sorted(real - said))
    #  ★같은 구절이 잇달아 두 번 붙은 자리★ — 고침 도구가 한 고침을 여러 칸에 겹쳐 붙인 일이 있었다(M02474 · M02803)
    for i in sorted(real | added):
        for k in ('stem', 'answer_proof', 'calc_check', 'device', 'solution'):
            m = TWICE.search(new[i].get(k) or '')
            if m:
                bad.append('겹친 구절 %s %s — 「%s」' % (i, k, m.group(0)[:70]))
    if '전 항목 통과' not in sh('python3', 'master/master_gate.py', cwd=os.path.dirname(HERE)).stdout:
        bad.append('게이트가 막혔다')
    if bad:
        print('⛔ 커밋하지 않았다\n  · ' + '\n  · '.join(bad))
        raise SystemExit(1)
    top = sh('git', 'rev-parse', '--show-toplevel').stdout.strip()
    sh('git', 'add', '-A', cwd=top)
    c = sh('git', 'commit', '-q', '-F', '-', input=msg)
    if c.returncode:
        print(c.stdout + c.stderr)
        raise SystemExit(1)
    p = sh('git', 'push', 'origin', 'HEAD:' + BR)
    print('✅ 고침 %d · 새 문항 %d · 은행 %d제\n%s' % (len(real), len(added), len(new), p.stderr.strip()[-200:]))
    raise SystemExit(p.returncode)


if __name__ == '__main__':
    main()
