#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""남은 일 — 한 자리에서 **재어서** 답한다.

왜 이 자를 두나
---------------
「다 됐나?」 를 물었을 때 기억으로 답하면 틀린다. 이 세션에서만도 다 끝난 줄
알았던 자리 뒤에서 진짜 결함이 셋 나왔다(j0 단위 · 동형 은행 다섯 · 기체상수).
그래서 목록을 **글로 적어 두지 않고 세어서** 낸다. 항목마다 «무엇을 세는가» 가
코드로 박혀 있으므로, 저장소가 바뀌면 이 화면이 저절로 따라 바뀐다.

읽는 법
-------
    ✅  다 됐다
    ◻   아직이다 — 몇 개 남았는지 옆에 적힌다
    🔒  선생님 답을 기다린다 — 기계가 정할 수 없는 자리다

    python3 tools/todo_status.py            # 판을 본다
    python3 tools/todo_status.py --check    # CI 용(판이 만들어지는지만 본다)

DT 저장소 항목은 여기서 못 잰다(다른 저장소다). 재는 명령을 대신 적는다.
"""

from __future__ import annotations

import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _j(*p):
    return json.load(io.open(os.path.join(ROOT, *p), encoding='utf-8'))


def answers():
    xs = _j('exams.json')
    out = {}
    for e in xs:
        p = os.path.join(ROOT, 'answers', '%s.json' % e['id'])
        out[e['id']] = (_j('answers', '%s.json' % e['id']).get('questions', {})
                        if os.path.exists(p) else {})
    return xs, out


def no_wrong_choice(exam, q, n):
    """오답 선지가 **없는** 문항인가 — 전원정답이거나 출제가 취소된 자리.

    ⚠ 이런 문항까지 「아직 안 쓴 것」으로 세고 있었다(스무 문항). 셋 다 아니다 —
      고를 오답이 없으니 쓸 것이 없고, 억지로 써 보내면 답지 문이 되돌려 보낸다
      (answer_fill 의 「정답 번호가 섞여 있다」). 남은 일을 부풀려 세면 끝이
      안 보이는 것처럼 읽히므로 갈라 센다 (2026-09-07).
    """
    acc = [x for x in (q.get('acceptableAnswers') or []) if x]
    return (n in set(exam.get('voided') or [])
            or len(acc) >= 4
            or bool(q.get('excluded'))
            or len((exam.get('multi') or {}).get(str(n)) or []) >= 4)


def item_misc4():
    """선지별 오답 해설 — 왜 그 선지를 골랐는지."""
    xs, ans = answers()
    tot = have = 0
    short = []
    for e in xs:
        qs = ans[e['id']]
        left = 0
        for n in range(1, e['nQ'] + 1):
            q = qs.get(str(n)) or {}
            if no_wrong_choice(e, q, n):
                continue                      # 쓸 것이 없는 자리 — 분모에서도 뺀다
            tot += 1
            if q.get('misconceptions'):
                have += 1
            else:
                left += 1
        if left:
            short.append((e['id'], left))
    return have, tot, sorted(short)


def item_twins():
    """동형문제 은행 — 회차 이름의 은행이 있는가, 그리고 **어느 갈래인가**.

    은행에는 두 갈래가 있다.

      · 손으로 쓴 것 — 그 문항의 개념에 맞춰 새로 집필했다. 학생 화면에는
        「동형문제 · 같은 개념으로 새로 만든 문제」로 뜬다.
      · 자동으로 이은 것 — 같은 개념 유형의 **다른 기출**을 골라 붙였다.
        「같은 개념 유형 문제」로 뜨고 출처를 밝힌다.

    ✅ 를 「파일이 있는가」로만 매기면 뒤엣것도 다 된 것으로 세어진다.
    학생이 받는 것이 다르므로 갈라 적는다.
    """
    xs = _j('exams.json')
    miss, auto = [], []
    for e in xs:
        p = os.path.join(ROOT, 'donghyung', '%s.json' % e['id'])
        if not os.path.exists(p):
            miss.append(e['id'])
            continue
        d = _j('donghyung', '%s.json' % e['id'])
        authored = (d.get('strategy') == 'original-authored'
                    or any((q or {}).get('origin') == 'authored'
                           for q in (d.get('questions') or {}).values()))
        if not authored:
            auto.append(e['id'])
    q = sum(e['nQ'] for e in xs if e['id'] in miss)
    return len(xs) - len(miss), len(xs), miss, q, auto


def item_lecquiz():
    """강의마다 확인 문제가 붙었는가.

    ⚠ **여기서 다시 세지 않는다.** 「풀에 맞는 문항이 두 개 있는가」는
    lecture_quiz.py 가 문항 풀을 읽어서 정하는 것이라, 화면에서 표식을 찾는
    식으로 흉내내면 그 자와 **다른 수**가 나온다(처음에 그렇게 짜서 125강이
    모두 비었다고 나왔다 — 실제로는 하나였다). 두 자가 다른 말을 하면 목록을
    믿을 수 없게 되므로, 세는 일은 그 자에게 맡기고 답만 읽는다.
    """
    import subprocess
    try:
        r = subprocess.run([sys.executable,
                            os.path.join(ROOT, 'tools', 'lecture_quiz.py'), '--check'],
                           capture_output=True, text=True, timeout=300, cwd=ROOT)
    except Exception:
        return None
    out = r.stdout
    m = re.search(r'확인 문제가 붙은 강의 (\d+)강 / (\d+)강', out)
    if not m:
        return None
    have, tot = int(m.group(1)), int(m.group(2))
    e = re.search(r'비운 강의 \d+강[^:]*: (.+)', out)
    empty = [x.strip() for x in e.group(1).split(',')] if e else []
    return have, tot, empty


def item_cropcut():
    """크롭이 잘려 선지가 없는 문항 — tools/crop_cut.py 에게 묻는다."""
    import subprocess
    try:
        r = subprocess.run([sys.executable,
                            os.path.join(ROOT, 'tools', 'crop_cut.py')],
                           capture_output=True, text=True, timeout=120, cwd=ROOT)
    except Exception:
        return None
    m = re.search(r'선지가 잘린 문항 (\d+)개 \(크롭을 읽어 본 (\d+)회차', r.stdout)
    return (int(m.group(1)), int(m.group(2))) if m else None


def item_reviewnote():
    """확인 필요(reviewNote) 를 한자리에서 볼 곳이 있는가."""
    _, ans = answers()
    n, where = 0, {}
    for eid in ans:
        c = sum(1 for k in ans[eid] if str(ans[eid][k].get('reviewNote') or '').strip())
        if c:
            where[eid] = c
            n += c
    page = os.path.exists(os.path.join(ROOT, 'review-notes.html'))
    return n, len(where), page


def ledger_rows(text):
    """결정 대장의 표 줄마다 (번호, 상태 기호). 상태는 **마지막 칸의 첫 글자**다."""
    out = []
    for ln in text.splitlines():
        if not ln.startswith('|') or set(ln.replace('|', '').strip()) <= set('-: '):
            continue
        cells = [c.strip() for c in ln.strip().strip('|').split('|')]
        if len(cells) < 3 or cells[0] in ('번호', '상태'):
            continue
        mark = cells[-1][:1]
        if mark in '🔒🗂✋❓✅➖':
            out.append((cells[0], mark))
    return out


# 상태 기호 → 갈래. 허브의 카드(tools/gen_decisions.py)도 **이 표를 그대로 쓴다** —
# 두 군데서 따로 세면 판과 화면이 다른 수를 말한다.
LEDGER_KIND = {'🔒': 'decide', '✋': 'check', '❓': 'check', '🗂': 'files'}


def ledger_counts(rows):
    """[(번호, 기호)…] → {'decide': 정하실 것, 'check': 확인 필요, 'files': 주실 파일}"""
    out = {'decide': 0, 'check': 0, 'files': 0}
    for _, m in rows:
        if m in LEDGER_KIND:
            out[LEDGER_KIND[m]] += 1
    return out


def item_teacher():
    """선생님 답을 기다리는 칸 — `docs/결정-대장.md` 한 장에서 센다.

    ⚠ 예전에는 `선생님이-정할-칸.md` 의 `### A..` 머리만 셌다. 그 문서는 네 곳 가운데
      하나였고, 이미 적용한 A12(산염기 1번)에 취소선이 안 그어져 있어 «기다린다» 로,
      이 작업에서 뺀 A6 도 그대로 셌다(«11/14» — 실제와 달랐다). 2026-12-10 에 네
      문서를 결정 대장 한 장으로 모았고, 판은 그 표의 마지막 칸(상태)을 읽는다.
    돌려주는 것: (답을 기다리는 🔒, 해 보거나 물어봐야 하는 ✋❓, 파일을 기다리는 🗂, 표의 모든 줄)."""
    p = os.path.join(ROOT, 'docs', '결정-대장.md')
    if not os.path.exists(p):
        return 0, 0, 0, 0
    rows = ledger_rows(io.open(p, encoding='utf-8').read())
    n = ledger_counts(rows)
    return n['decide'], n['check'], n['files'], len(rows)


def item_papercrop():
    """시험지 페이지의 문항이 **원문 크롭**인가 — paper_crop.py 에게 묻는다.

    글자만 뽑아 만든 문항은 그림·표가 빠져 아예 못 푸는 것이 섞인다
    (kch1to2 1번 — 「다음에 있는 원소들」의 그 «다음» 이 없었다).
    여기서 다시 세지 않는 까닭은 item_lecquiz 와 같다.
    """
    import subprocess
    try:
        r = subprocess.run([sys.executable,
                            os.path.join(ROOT, 'tools', 'paper_crop.py')],
                           capture_output=True, text=True, timeout=120, cwd=ROOT)
    except Exception:
        return None
    m = re.search(r'합계 — 바꿈 (\d+) · 이미 됨 (\d+) · 크롭없음 (\d+) · 어긋남 (\d+)',
                  r.stdout)
    return tuple(int(x) for x in m.groups()) if m else None


def item_drawn():
    """크롭이 PDF 를 자른 것인가 글을 그린 것인가 — crop_drawn.py 에게 묻는다."""
    import subprocess
    try:
        r = subprocess.run([sys.executable,
                            os.path.join(ROOT, 'tools', 'crop_drawn.py')],
                           capture_output=True, text=True, timeout=600, cwd=ROOT)
    except Exception:
        return None
    m = re.search(r'크롭 (\d+)장 · 그 가운데 글로 그린 것 (\d+)장', r.stdout)
    if not m:
        return None
    waiting = len(re.findall(r'🔒', r.stdout))
    stuck = len(re.findall(r'◻', r.stdout))
    return int(m.group(1)), int(m.group(2)), waiting, stuck


def item_boki():
    """보기가 빠져 못 푸는 크롭 — crop_boki.py 에게 묻는다."""
    import subprocess
    try:
        r = subprocess.run([sys.executable,
                            os.path.join(ROOT, 'tools', 'crop_boki.py')],
                           capture_output=True, text=True, timeout=600, cwd=ROOT)
    except Exception:
        return None
    w = len(re.findall(r'^  🔒 s', r.stdout, re.M))
    f = len(re.findall(r'^  ◻  s', r.stdout, re.M))
    return w, f


ROW = '  %s %-28s %s'


def main():
    check = '--check' in sys.argv
    print('남은 일 — %s 에서 재었다\n' % os.path.basename(ROOT))

    print('exam 저장소')

    have, tot, short = item_misc4()
    ok = not short
    print(ROW % ('✅' if ok else '◻ ', '선지별 오답 해설',
                 '%d/%d문항 (%d%%)%s' % (have, tot, round(100 * have / tot),
                                        '' if ok else ' · %d문항 남음' % (tot - have))))
    if short:
        top = ', '.join('%s %d' % t for t in sorted(short, key=lambda x: -x[1])[:6])
        print('       모자란 회차 %d개 — %s …' % (len(short), top))

    hv, tt, miss, q, auto = item_twins()
    print(ROW % ('✅' if not miss else '◻ ', '동형문제 은행',
                 '%d/%d회차%s' % (hv, tt, '' if not miss
                                  else ' · %s (%d문항)' % (', '.join(miss), q))))
    if auto:
        print('       그 가운데 %d회차는 **손으로 쓴 것이 아니라** 같은 개념의 다른'
              % len(auto))
        print('       기출을 이어 붙인 것이다: %s' % ', '.join(auto))

    lq = item_lecquiz()
    if lq:
        hv, tt, empty = lq
        print(ROW % ('✅' if not empty else '◻ ', '강의별 확인 문제',
                     '%d/%d강%s' % (hv, tt, '' if not empty
                                    else ' · 비어 있는 강의 ' + ', '.join(empty))))
        if empty == ['116']:
            # 이건 고장이 아니다. 은행 전체에 「작용기」가 지문에 든 검수 문항이
            # **둘뿐**이고, 그 둘도 하나는 아미노산(→118), 하나는 탄화수소(→115)
            # 쪽이다. lecture_quiz 의 규칙이 「두 문항도 못 찾으면 비운다 —
            # 억지로 채우면 『이 강의를 들으면 이걸 풀 수 있다』가 거짓이 된다」이므로
            # 비운 것이 맞다. 채우려면 **작용기 문항을 은행에 써 넣어야** 한다.
            print('       116(작용기 개론)은 은행에 맞는 문항이 둘뿐이라 비운 것이다 —')
            print('       억지로 채우지 않는 것이 규칙이다. 채우려면 문항을 써 넣어야 한다.')

    n, r, page = item_reviewnote()
    print(ROW % ('✅' if page else '◻ ', '확인 필요를 한자리에서',
                 '%d건 · %d회차%s' % (n, r, '' if page else ' · 모아 보는 곳이 없다')))

    # 「안 한 것」과 「못 하는 것」을 갈라 적는다. 크롭이 잘려 선지가 없는
    # 문항은 사람을 더 붙인다고 줄지 않는다 — 크롭을 다시 떠야 하는 일이다.
    cut = item_cropcut()
    if cut is not None:
        n, rounds = cut
        print(ROW % ('🔒' if n else '✅', '크롭이 잘려 못 채우는 문항',
                     ('%d개 — 크롭을 다시 떠야 한다 (읽어 본 %d회차 기준)'
                      % (n, rounds)) if n else '없다'))

    dr = item_drawn()
    if dr is not None:
        tot, drawn, waiting, stuck = dr
        mark = '✅' if not drawn else ('🔒' if not stuck else '◻ ')
        print(ROW % (mark, '문항이 원문 크롭인가',
                     ('%d/%d장' % (tot - drawn, tot))
                     + ('' if not drawn else ' · 글로 그린 것 %d장' % drawn)))
        if drawn and not stuck:
            print('       남은 것은 학생마다 다른 변형본 %d회차다. 원본이 HWPX 뿐이라'
                  % waiting)
            print('       선생님이 PDF 로 내보내 주셔야 다른 회차처럼 자를 수 있다.')
        # ⚠ 여기서 「글로 그렸어도 잃은 것은 없다」고 적어 둔 적이 있다.
        #   그것은 지문(stem)에 그림·표를 가리키는 말이 있나만 보고 내린
        #   판정이었는데, 이 회차들은 **지문 자체가 답지에 없다**. 빈 것을
        #   훑고 「0건」이라 답한 것이다. 눈으로 보니 보기가 통째로 빠진
        #   문항이 실제로 있었다. 그래서 이제 세는 자에게 묻는다.
        bk = item_boki()
        if bk:
            waiting_n, fresh_n = bk
            print(ROW % ('🔒' if not fresh_n else '◻ ', '보기가 빠진 크롭',
                         ('없다' if not (waiting_n + fresh_n)
                          else '%d문항 — 학생이 못 푼다' % (waiting_n + fresh_n))))
            if waiting_n:
                print('       원본 시험지를 다시 받아야 자를 수 있다. '
                      '답지에는 확인 필요로 적어 두었다.')

    pc = item_papercrop()
    if pc is not None:
        todo, done, nocrop, bad = pc
        left = todo + nocrop + bad
        print(ROW % ('✅' if not left else '◻ ', '시험지 쪽이 원문 크롭인가',
                     '%d/%d문항%s' % (done, done + left, '' if not left
                                     else ' · 아직 글로만 %d' % left)))

    wait, look, files, allc = item_teacher()
    print(ROW % ('🔒' if (wait or files) else '✅', '선생님이 정할 칸',
                 '정하실 것 %d · 확인 필요 %d · 주실 파일 %d (결정 대장 %d줄)'
                 % (wait, look, files, allc)))
    print('       한 장에 모았다 — docs/결정-대장.md · 문항의 확인 필요 모음은 review-notes.html')

    # ⚠ 여기 적어 둔 명령이 **둘 다 없는 명령이었다**(2026-09-05에 돌려 봤다).
    #   tools/lec_link.py 는 DT 에 없고(그 일은 이 저장소의 lecture_link.py 다),
    #   node tests/run.js 는 playwright 가 안 깔려 있어 MODULE_NOT_FOUND 로 죽는다.
    #   판이 안 되는 명령을 일러 주면, 그것을 쳐 본 사람은 판 전체를 못 믿는다.
    print('\nDT 저장소 (여기서는 못 잰다 — 그 저장소에서 재세요)')
    # ⚠ 여기 「열일곱」이라고 세어 적어 두었었다. DT 의 자는 그 뒤 스물하나로
    #   늘었고, 이 판은 그 저장소를 못 보므로 **세어 볼 방법이 없다.**
    #   못 재는 수를 적으면 그 순간부터 조용히 틀린다(2026-09-09에 잡았다).
    #   그래서 수를 빼고 「전부」라고만 적는다 — 명령이 실제로 다 돈다.
    print('  ?  자 검사 전부                 cd ../dt && for f in tools/*.py; '
          'do python3 $f --check; done')
    print('  ?  브라우저 검사                cd ../dt/tests && npm install && '
          'cd .. && node tests/run.js')
    print('       (브라우저 검사는 playwright 를 먼저 깔아야 돈다. 크로뮴은 이미 있다.)')

    print('\n검사 전부                        '
          'ls tools/*.py | xargs -I{} python3 {} --check')
    print('\n✅ 다 됐다 · ◻ 아직이다 · 🔒 선생님 답을 기다린다')
    return 0 if check else 0


if __name__ == '__main__':
    sys.exit(main())
