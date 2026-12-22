#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""틀린 문항의 강의 링크가 강의 **맨 위가 아니라 그 절**로 열리게 하는 표를 지킨다.

무엇이 문제였나
---------------
`concept-lecture.json` 이 문항의 세부개념을 강의 한 편에 이어 주지만, 강의 한 편은
대여섯 절이고 6~18분이다. 학생은 자기가 틀린 자리를 찾아 손가락으로 밀어 내려가야
했다. 강의 쪽 절에는 이미 닻이 있다(본문 절 id="sNN" · 확인 문제 id="q",
`tools/lec_anchor.py`). DT 성적표도 절로 바로 연다(DT 저장소 `tools/lec_link.py`).
파이널만 첫 줄로 열고 있었다.

표를 왜 따로 두나
-----------------
`concept-lecture.json` 은 강의를 새로 지을 때마다 고치는 표다. 절은 그 위에 얹는
것이라 `concept-section.json` 에 따로 둔다.

    sec    {"세부개념" 또는 "영역|세부개념": "013#s01"}
           열쇠는 concept-lecture.json 의 map · pairMap 과 같다.
           ⚠ **강의 번호를 함께 적는다.** 강의가 다른 편으로 바뀌면 옛 절 번호는
             뜻을 잃는다. 화면(lecHref)은 번호가 어긋난 칸을 버리고 맨 위로 연다.
    titles {"013#s01": "1차 이온화에너지의 기본 경향"}
           고를 때 본 절 제목. 강의에 절이 끼어들어 번호가 밀리면 닻은 살아 있는데
           **다른 절**이 열린다 — 닻만 봐서는 못 잡아서 제목까지 견준다.
    quiz   {"027#q": "반결합"}
           본문 절에는 없고 확인 문제 풀이에만 나오는 개념은 `#q` 로 보낸다.
           확인 문제는 다시 뽑히는 것이라, 그 말이 아직 거기 있는지 낱말로 본다.

⚠ 절을 자신 있게 못 고른 개념은 표에 **넣지 않는다.** 그 문항은 예전처럼 강의 맨
  위로 간다. 없는 절을 가까운 절로 보내면 학생이 엉뚱한 대목부터 읽는다.

--check 가 보는 것
------------------
  · 열쇠가 map · pairMap 에 있고, 적힌 강의 번호가 지금 그 강의인가
  · 그 강의 파일에 그 닻(id)이 **실제로** 있는가
  · 절 제목이 고를 때 그대로인가 (확인 문제면 그 낱말이 아직 있는가)
  · final.html 의 LECSEC 이 이 표와 같은가
⚠ 배정이 옳은지는 안 본다. 그것은 화학을 아는 사람이 본다.

    python3 tools/lecture_section.py           # 지금 얼마나 절까지 가나
    python3 tools/lecture_section.py --check   # 어긋나면 빨간불 (CI)
    python3 tools/lecture_section.py --emit    # 표를 final.html 의 LECSEC 으로
    python3 tools/lecture_section.py --prune   # 강의가 바뀌어 뜻을 잃은 칸을 뺀다
"""
import html
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECFILE = os.path.join(ROOT, 'concept-section.json')
MAP = os.path.join(ROOT, 'concept-lecture.json')
PAGE = os.path.join(ROOT, 'final.html')

ANCHOR = re.compile(r'^(\d{3})#(s\d{2}|q)$')
SEC_OPEN = re.compile(r'<div class="sec(?: [^"]*)?"[^>]*\sid="(s\d{2}|q)"[^>]*>')
CONST = re.compile(r'(/\* LECSEC —.*?\*/\n)?const LECSEC=\{.*?\};\n', re.S)
NOTE = ('/* LECSEC — tools/lecture_section.py --emit 가 concept-section.json 에서 만든다.\n'
        '   세부개념 → 강의의 어느 절. 「013#s01」 처럼 강의 번호를 함께 적는다 —\n'
        '   그 개념의 강의가 다른 편으로 바뀌면 lecHref 가 이 칸을 버리고 맨 위로 연다.\n'
        '   ⚠ 손으로 고치지 않는다. 고치려면 concept-section.json 을 고치고 다시 내보낸다. */\n')


def load(p):
    return json.load(io.open(p, encoding='utf-8'))


def plain(s):
    s = re.sub(r'<(script|style)\b.*?</\1>', '', s, flags=re.S)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def sections(path):
    """{닻: (절 제목, 절 글)} — 강의 한 장."""
    src = io.open(path, encoding='utf-8').read()
    ms = list(SEC_OPEN.finditer(src))
    out = {}
    for i, m in enumerate(ms):
        body = src[m.end():ms[i + 1].start() if i + 1 < len(ms) else len(src)]
        at = body.find('<span class="sec__no">')
        end = body.find('</div>', at)
        title = plain(re.sub(r'<span class="sec__no">[^<]*</span>', '', body[at:end])) if at >= 0 else ''
        out[m.group(1)] = (title, plain(body))
    return out


def body_of(sec):
    s = json.dumps({k: sec[k] for k in sorted(sec)}, ensure_ascii=False,
                   separators=(',', ':'))
    return s.replace('<', '\\u003c')       # 화면 안의 <script> 라 닫는 태그가 새지 않게


def covered(sec, mp, pm):
    """(절까지 가는 문항 수, 강의로 가는 문항 수, 전체 문항 수)"""
    hit = lec = tot = 0
    for e in load(os.path.join(ROOT, 'exams.json')):
        ar, ty = e.get('area') or [], e.get('type') or []
        for i in range(e.get('nQ') or 0):
            tot += 1
            t = (ty[i] if i < len(ty) else '') or ''
            p = ((ar[i] if i < len(ar) else '') or '') + '|' + t
            k = p if pm.get(p) else t
            if pm.get(p) or mp.get(t):
                lec += 1
                hit += k in sec
    return hit, lec, tot


def main():
    check, emit, prune = (f in sys.argv for f in ('--check', '--emit', '--prune'))
    doc, cl = load(SECFILE), load(MAP)
    sec, titles, quiz = doc.get('sec', {}), doc.get('titles', {}), doc.get('quiz', {})
    lec, mp, pm = cl.get('lectures', {}), cl.get('map', {}), cl.get('pairMap', {})
    now = lambda k: pm.get(k) or mp.get(k)

    moved = sorted(k for k, v in sec.items() if now(k) != v.split('#')[0])
    if prune:
        for k in moved:
            del sec[k]
        used = set(sec.values())
        doc['titles'] = {k: v for k, v in titles.items() if k in used}
        doc['quiz'] = {k: v for k, v in quiz.items() if k in used}
        io.open(SECFILE, 'w', encoding='utf-8').write(
            json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
        print('뜻을 잃은 칸 %d개를 뺐다. 이어서 --emit 을 돌린다.' % len(moved))
        return 0

    page = io.open(PAGE, encoding='utf-8').read()
    line = NOTE + 'const LECSEC=' + body_of(sec) + ';\n'
    if emit:
        if CONST.search(page):
            page = CONST.sub(lambda m: line, page, count=1)
        else:
            at = page.index('function lecHref(area,type){')
            page = page[:at] + line + page[at:]
        io.open(PAGE, 'w', encoding='utf-8').write(page)
        print('final.html 에 LECSEC %d칸을 썼다.' % len(sec))
        return 0

    bad = []
    for k in moved:
        bad.append('「%s」 — 표는 %s 인데 지금 강의는 %s 다' % (k, sec[k], now(k) or '없음'))
    pages = {}
    for v in sorted(set(sec.values())):
        m = ANCHOR.match(v)
        if not m:
            bad.append('%s — 「013#s01」 꼴이 아니다' % v)
            continue
        n, a = m.groups()
        f = os.path.join(ROOT, (lec.get(n) or {}).get('file') or '-')
        if not os.path.exists(f):
            bad.append('%s — 강의 파일이 없다' % v)
            continue
        if n not in pages:
            pages[n] = sections(f)
        if a not in pages[n]:
            bad.append('%s — 그 강의에 id="%s" 가 없다' % (v, a))
            continue
        title, text = pages[n][a]
        if a == 'q':
            w = quiz.get(v)
            if not w:
                bad.append('%s — 확인 문제로 보내는 까닭(quiz 낱말)이 안 적혀 있다' % v)
            elif w not in text:
                bad.append('%s — 확인 문제에 「%s」 가 이제 없다' % (v, w))
        elif titles.get(v) != title:
            bad.append('%s — 절 제목이 바뀌었다: 「%s」 → 「%s」' % (v, titles.get(v), title))
    got = CONST.search(page)
    if not got:
        bad.append('final.html 에 LECSEC 이 없다')
    elif got.group(0) != line:
        bad.append('final.html 의 LECSEC 이 표와 다르다 — --emit 을 돌린다')

    hit, nl, tot = covered(sec, mp, pm)
    print('절까지 가는 세부개념 %d개 · 절 %d곳 (확인 문제 %d곳)'
          % (len(sec), len(set(sec.values())), sum(v.endswith('#q') for v in set(sec.values()))))
    print('문항 %d개 가운데 절로 %d개 · 강의 맨 위로 %d개 · 표에 없음 %d개'
          % (tot, hit, nl - hit, tot - nl))
    if bad:
        print('\n어긋난 자리 %d곳:' % len(bad))
        for b in bad[:40]:
            print('  ' + b)
        print('  → 강의가 바뀐 칸은 --prune 으로 빼거나 절을 다시 고르고, 제목이 바뀐 절은')
        print('     그 절이 아직 맞는지 읽어 본 뒤 titles 를 고친다. 끝으로 --emit.')
        return 1 if check else 0
    print('어긋난 자리 없음')
    return 0


if __name__ == '__main__':
    sys.exit(main())
