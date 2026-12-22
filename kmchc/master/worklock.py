# -*- coding: utf-8 -*-
"""worklock — 자동 실행 둘이 같은 브랜치를 동시에 고치지 않게 한다

  쓰임:  python3 worklock.py take "<누구>"      잠금을 얻고 푸시한다. 0 = 얻음, 3 = 다른 실행이 일하는 중
         python3 worklock.py beat "<누구>"      긴 작업 중간에 때를 새로 찍는다
         python3 worklock.py free "<누구>"      푼다(자기 것만)

  잠금은 저장소의 WORKLOCK.json 이고 ★푸시가 받아들여져야 얻은 것★ 이다 — 둘이 동시에 잡으면
  늦은 쪽의 푸시가 거절된다. 강제 푸시는 하지 않는다. 3시간 넘게 때가 찍히지 않은 잠금은
  죽은 실행의 것으로 보고 넘겨받는다.
"""
import io
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(HERE, 'WORKLOCK.json')
BR = 'claude/handoff-file-usage-bsdh9w'
STALE = 3 * 3600


def git(*a):
    return subprocess.run(['git', '-C', HERE, *a], capture_output=True, text=True)


def push(msg):
    git('add', F)
    c = git('commit', '-q', '-m', msg, '--', F)
    if c.returncode:
        print(c.stdout + c.stderr)
        return False
    p = git('push', 'origin', 'HEAD:' + BR)
    if p.returncode:
        git('reset', '-q', '--mixed', 'HEAD~1')
        git('checkout', '--', F)
        print(p.stderr[-400:])
        return False
    return True


def main():
    act, who = sys.argv[1], sys.argv[2]
    d = json.load(io.open(F, encoding='utf-8')) if os.path.exists(F) else {}
    now = int(time.time())
    if act == 'take' and d.get('who') and d['who'] != who and now - d['at'] < STALE:
        print('다른 실행이 일하는 중 — %s (%d분 전)' % (d['who'], (now - d['at']) // 60))
        raise SystemExit(3)
    if act in ('beat', 'free') and d.get('who') != who:
        print('내 잠금이 아니다 — %s' % d.get('who'))
        raise SystemExit(3)
    json.dump({} if act == 'free' else {'who': who, 'at': now}, io.open(F, 'w', encoding='utf-8'), ensure_ascii=False)
    if not push('작업 잠금 %s — %s' % ({'take': '얻음', 'beat': '갱신', 'free': '풀림'}[act], who)):
        raise SystemExit(3)
    print('잠금 %s' % act)


if __name__ == '__main__':
    main()
