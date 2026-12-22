#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""결정 대장을 허브가 읽을 작은 자료로 옮긴다 — `decisions.json`.

왜 있나 (2026-12-10 점검 exam-inventory-5)
-----------------------------------------
선생님이 정하실 것은 `docs/결정-대장.md` 한 장에 모였는데, 그 장은 저장소를 아는
사람만 연다. 선생님이 날마다 여는 화면(hub.html)에는 «무엇을 정하면 되는지» 가 한
글자도 없었다. 그래서 허브 첫 화면에 «정하실 것 N · 확인 필요 N · 주실 파일 N» 한
줄을 세우고, 누르면 한 줄 물음이 나오게 한다.

**수의 원천은 대장 하나다.** 여기서 따로 세지 않고 `todo_status.py` 의 `ledger_rows`
와 `ledger_counts` 를 그대로 부른다 — 판과 화면이 다른 수를 말할 수 없다.

싣지 않는 것
------------
`decisions.json` 은 공개 사이트에 그대로 올라간다. 대장도 공개 저장소의 글이지만,
화면 자료로 한 번 더 뽑아 주소를 만들어 줄 까닭은 없다. 보안 약점이나 학생을 짐작할
내용이 든 줄은 **수에만 넣고 글은 안 싣는다.** 화면은 «여기 안 적은 것 N건» 이라고
말하고 대장으로 보낸다 — 조용히 빼면 수와 목록이 안 맞아 더 헷갈린다.

  · 열쇠 · 창구 주소 · 실명 · 학생 코드가 든 줄은 `RISKY` 가 저절로 거른다
  · 말로만 드러나는 것은 `HIDE` 에 번호와 까닭을 적는다

    python3 tools/gen_decisions.py            # 몇 줄인지 · 무엇을 안 싣는지 본다
    python3 tools/gen_decisions.py --write    # decisions.json 을 다시 짓는다
    python3 tools/gen_decisions.py --check    # 대장과 어긋나면 빨간불 (CI용)
"""
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from todo_status import LEDGER_KIND, ledger_counts, ledger_rows  # noqa: E402

SRC = os.path.join(ROOT, 'docs', '결정-대장.md')
OUT = os.path.join(ROOT, 'decisions.json')

# 글에 이런 것이 들어 있으면 화면 자료로 안 뽑는다: (까닭, 규칙)
RISKY = [
    ('열쇠·자물쇠',  re.compile(r'TOKEN|SECRET|열쇠|자물쇠|문고리|비밀번호|코드 ?\d{4}')),
    ('창구 주소',    re.compile(r'\?action=|script\.google\.com')),
    ('공개 백업',    re.compile(r'BACKUP')),
    ('실명·연락처',  re.compile(r'실명|전화번호|01\d-?\d{3,4}-?\d{4}')),
    ('학생 코드',    re.compile(r'(?<![0-9a-z])s[0-9a-z]{11}(?![0-9a-z])')),
]
# 위 규칙이 못 잡는 줄: 번호 → 까닭
HIDE = {
    'S-3': '배포를 누가 막는가',
}


def plain(s):
    """표 칸의 마크다운을 걷어 글자만 남긴다(링크는 이름만)."""
    s = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', s)
    s = re.sub(r'\*\*|`', '', s)
    return re.sub(r'\s+', ' ', s).strip()


def risky(num, text):
    """이 줄을 화면에 안 싣는 까닭. 실어도 되면 빈 글자."""
    if num in HIDE:
        return HIDE[num]
    for why, rx in RISKY:
        if rx.search(text):
            return why
    return ''


def build(text):
    """대장 글 → (자료, [(번호, 안 싣는 까닭)…])"""
    rows, held, above = [], [], []
    for ln in text.splitlines():
        got = ledger_rows(ln)                 # 판이 세는 줄만, 판이 세는 방식으로
        if not got:
            continue
        num, mark = got[0]
        cells = [c.strip() for c in ln.strip().strip('|').split('|')]
        cells = [above[i] if c == '〃' and i < len(above) else c for i, c in enumerate(cells)]
        above = cells
        kind = LEDGER_KIND.get(mark)
        if not kind:
            continue
        why = risky(num, ln)
        if why:
            held.append((num, kind, why))
            continue
        c = [plain(x) for x in cells]
        # 1~5절: 번호 | 물음 | 고를 것·왜 | 안 정하면·주시면 | 날 | 상태 · 6절: 번호 | 무엇 | 까닭 | 상태
        row = {'k': kind, 'id': c[0], 'q': c[1], 'a': c[2]}
        if len(c) >= 6:
            row['b'] = c[3]
        rows.append(row)
    n = ledger_counts(ledger_rows(text))
    hid = {k: sum(1 for _, kk, _w in held if kk == k) for k in n}
    return {'src': 'docs/결정-대장.md', 'n': n, 'hidden': hid, 'rows': rows}, held


def dump(d):
    head = {k: d[k] for k in ('src', 'n', 'hidden')}
    body = ',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in d['rows'])
    return json.dumps(head, ensure_ascii=False)[:-1] + ',\n "rows": [\n' + body + '\n]}\n'


def main():
    data, held = build(io.open(SRC, encoding='utf-8').read())
    want = dump(data)
    assert json.loads(want) == data
    n = data['n']
    print('정하실 것 %d · 확인 필요 %d · 주실 파일 %d' % (n['decide'], n['check'], n['files']))
    print('화면에 글을 안 싣는 줄 %d: %s' % (
        len(held), ' · '.join('%s(%s)' % (a, w) for a, _, w in held) or '없다'))
    if '--write' in sys.argv:
        io.open(OUT, 'w', encoding='utf-8').write(want)
        print('썼다: decisions.json')
        return 0
    now = io.open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
    if now == want:
        print('PASS decisions.json 이 결정 대장과 맞는다')
        return 0
    print('\nFAIL decisions.json 이 결정 대장과 어긋난다 — 허브가 옛 물음을 보여 준다.')
    print('     고치기:  python3 tools/gen_decisions.py --write')
    return 1 if '--check' in sys.argv else 0


if __name__ == '__main__':
    sys.exit(main())
