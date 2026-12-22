# -*- coding: utf-8 -*-
"""control — 순회 방식을 바꿨을 때 돌리는 대조 묶음을 깐다 (M09901_M09910)

  쓰임:  python3 control.py   →  verify_judge.js 의 ranges 에 {"r":"M09901_M09910","theme":"분자의 구조"}

  흠이 있던 옛 문면 여섯(M03032 M03055 M03060 M03071 M03084 M03094)과 두 번 이상 지적이 없던 넷
  (M03045 M03074 M03090 M03098)을 섞는다. wfsave 는 이 묶음을 대장에 적지 않고 지적한 문항만 보인다.
  2026-12-22 v2 방식: 여섯을 모두 잡고 넷에는 지적 없음. ★이미 아는 갈래의 흠을 잡는다는 뜻일 뿐,
  모르는 갈래까지 잡는다는 보증은 아니다★ — 여섯 다 같은 검증자들이 전에 찾아낸 것이다.
"""
import json
import os
import subprocess

import agent_pipeline as A
import kwork

BAD = ['M03032', 'M03055', 'M03060', 'M03071', 'M03084', 'M03094']
OK = ['M03045', 'M03074', 'M03090', 'M03098']


def bank(c):
    r = subprocess.run(['git', 'show', c + ':./master_bank.json'], capture_output=True, cwd=A.HERE)
    return {x['id']: x for x in json.loads(r.stdout)}


if __name__ == '__main__':
    old, new = bank('ded24d0'), bank('36c58a0')
    d = kwork.path('verify', 'M09901_M09910')
    os.makedirs(d, exist_ok=True)
    A.write_inputs([(old if i in BAD else new)[i] for i in sorted(BAD + OK)], d)
    print('깔았다 —', d)
