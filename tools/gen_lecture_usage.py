#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""강의 ↔ DT 회차 ↔ 파이널 시험을 **한 장에 맞대어** 본다(lecture-usage.html · 선생님 화면).

왜 이 화면이 필요한가
---------------------
«이번 주에 DT 화학Ⅱ 7회를 본 반에 어떤 강의를 읽힐까», «074강을 고치면 어느 회차가
영향을 받나» 를 알려면 두 저장소의 표 두 개를 손으로 맞대야 했다. 성적표는 오답마다
링크를 따로 걸 뿐이라, DT 한 회차의 문항이 강의 스무 편 남짓으로 흩어져 있어도
«이 회차는 이 세 편부터» 라는 묶음이 없다. 여기서 두 방향을 다 낸다.

    ① DT 회차마다 · 파이널 시험마다 — 문항이 많이 걸린 순으로 함께 읽을 강의
    ② 강의마다 — 어느 DT 회차, 어느 파이널 영역에서 몇 문항이 이 강의로 오나
    ③ 강의 본문에 없는 것 — 확인 문제에만 있거나, 아예 가르치는 데가 없는 주제

상태(본문에 있음 / 확인 문제에만 있음 / 없음)는 파이널 쪽은 tools/lecture_link.py 가
강의 글을 직접 읽어 재고, DT 쪽은 DT 저장소의 표(sec 칸)가 적어 둔 것을 쓴다.

■ DT 자료는 다른 저장소에 있다

CI 에는 DT 저장소가 없다. 그래서 여기서 쓰는 만큼만 줄여 `tools/lecture_usage_dt.json`
에 담아 둔다(회차마다 강의별 문항 수와, 확인 문제에만 있는 주제 이름 — 문항 글도 학생
자료도 없다). `--write` 는 DT 저장소가 옆에 있으면 이 요약부터 새로 뜨고, 없으면 담아 둔
요약으로 화면만 다시 만든다. `--check` 는 화면이 요약과 맞는지 보고, DT 저장소가 있는데
요약이 낡았으면 **알려만 준다** — DT 쪽 일이 이 저장소의 빨간불이 되지 않게.

    python3 tools/gen_lecture_usage.py            # 세기만
    python3 tools/gen_lecture_usage.py --write    # 요약과 lecture-usage.html 을 쓴다
    python3 tools/gen_lecture_usage.py --check    # 화면이 자료와 맞는지
"""

from __future__ import annotations

import collections
import datetime
import glob
import html
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lecture_link  # noqa: E402
import theme  # noqa: E402  — 생성기가 옷을 직접 입힌다(gen_review_notes.py 와 같은 까닭)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'lecture-usage.html')
NOTE = os.path.join(ROOT, 'tools', 'lecture_usage_dt.json')
DT = os.environ.get('DT_ROOT') or '/home/user/dt'

COURSES = [('ch1', '화학Ⅰ'), ('ch1s', '화학Ⅰ 심화'), ('ch2', '화학Ⅱ'),
           ('ch2n', '화학Ⅱ 2022'), ('gc', '일반화학')]
# 이 과목의 문항은 «과목/단원|이름» 키로만 강의를 찾는다(DT tools/lec_link.py 의 SCOPED 와 같은 목록).
SCOPED = {'ch1s', 'ch2n'}
TOP = 5            # 회차마다 보여 줄 강의 수(많아야)
BODY, ONLYQUIZ, NONE = lecture_link.BODY, lecture_link.ONLYQUIZ, lecture_link.NONE


def esc(s):
    return html.escape(str(s), quote=True)


def load(p):
    return json.load(io.open(p, encoding='utf-8'))


# ── DT 요약 ──────────────────────────────────────────────────────

def dt_lookup(doc, course, unit, name):
    """DT 문항 하나 → (강의 번호, 절). 절은 '03' · 'q'(확인 문제만) · ''(강의만 적힘)."""
    key = '%s/%s|%s' % (course, unit or '', name)
    if doc.get('byUnit', {}).get(key):
        return doc['byUnit'][key], doc.get('sec', {}).get(key, '')
    if course not in SCOPED and doc.get('map', {}).get(name):
        return doc['map'][name], doc.get('sec', {}).get(name, '')
    return '', ''


def dt_summary(doc, rounds):
    """회차 자료 → 담아 둘 요약. 문항 글은 싣지 않는다."""
    out, quiz, none = [], collections.Counter(), collections.Counter()
    order = {c: i for i, (c, _) in enumerate(COURSES)}
    for r in sorted(rounds, key=lambda r: (order.get(r['course'], 99), int(r['round']))):
        items = (r.get('jeongsi') or {}).get('items') or []
        lec, miss, bare = {}, 0, 0
        for it in items:
            name = str(it.get('mis') or '').strip()
            no, sec = dt_lookup(doc, r['course'], it.get('u'), name)
            if not no:
                miss += 1
                none[(name, r['course'])] += 1
                continue
            got = lec.setdefault(no, [0, 0])
            got[0] += 1
            bare += not sec
            if sec == 'q':
                got[1] += 1
                quiz[(name, no, r['course'])] += 1
        out.append({'과목': r['course'], '회차': int(r['round']), '문항': len(items),
                    '강의': dict(sorted(lec.items())), '절없음': bare, '없음': miss})
    by_n = lambda kv: (-kv[1],) + kv[0]
    return {'회차': out,
            '확인문제만': [[k[0], k[1], k[2], n] for k, n in sorted(quiz.items(), key=by_n)],
            '없음': [[k[0], k[1], n] for k, n in sorted(none.items(), key=by_n)]}


def read_dt():
    """옆에 있는 DT 저장소에서 요약을 새로 뜬다. 없으면 None."""
    src = os.path.join(DT, 'concept-lecture-dt.json')
    files = sorted(glob.glob(os.path.join(DT, 'appdata', 'round_*.json')))
    if not (os.path.exists(src) and files):
        return None
    return dt_summary(load(src), [load(f) for f in files])


def same(a, b):
    keep = ('회차', '확인문제만', '없음')
    return a is not None and b is not None and all(a.get(k) == b.get(k) for k in keep)


def save_note(d):
    """한 줄에 한 회차씩. 바뀐 것이 없으면 날짜도 그대로 둔다."""
    rows = lambda xs: '[\n' + ',\n'.join(
        '  ' + json.dumps(x, ensure_ascii=False, separators=(', ', ': ')) for x in xs) + '\n ]'
    s = ('{\n "설명": %s,\n "기준일": %s,\n "회차": %s,\n "확인문제만": %s,\n "없음": %s\n}\n' % (
        json.dumps('DT 저장소의 회차 자료와 concept-lecture-dt.json 을 줄인 것 — tools/gen_lecture_usage.py '
                   '--write 가 쓴다. 강의: {번호: [문항 수, 그 가운데 확인 문제에만 있는 수]}. 손으로 고치지 않는다.',
                   ensure_ascii=False),
        json.dumps(d['기준일'], ensure_ascii=False),
        rows(d['회차']), rows(d['확인문제만']), rows(d['없음'])))
    io.open(NOTE, 'w', encoding='utf-8').write(s)


# ── 모으기 ──────────────────────────────────────────────────────

def spans(ns):
    """[1,2,3,7,9,10] → «1~3 · 7 · 9~10»."""
    out = []
    for n in sorted(ns):
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ' · '.join('%d' % a if a == b else '%d~%d' % (a, b) for a, b in out)


def top(lec, k=TOP):
    """{강의: [문항, 확인 문제만]} → 본문에서 배울 수 있는 문항이 많은 순으로 [(강의, 문항)]."""
    got = [(no, n - q) for no, (n, q) in lec.items() if n - q > 0]
    got.sort(key=lambda x: (-x[1], x[0]))
    many = [x for x in got if x[1] >= 2]
    return many[:k] if len(many) >= 3 else got[:3]


def collect(dt):
    doc = load(lecture_link.MAP)
    lec = doc['lectures']
    exams = load(os.path.join(ROOT, 'exams.json'))
    st = lecture_link.states(doc)
    how = {(x['area'], x['type']): x for x in st}

    final = []                        # 시험마다
    use = {no: {'dt': collections.defaultdict(dict), 'dtq': 0, 'area': collections.Counter(),
                'exam': set(), BODY: 0, ONLYQUIZ: 0, NONE: 0} for no in lec}
    for e in exams:
        if e.get('hidden'):           # 누구 한 사람에게만 준 회차는 싣지 않는다
            continue
        ar, ty = e.get('area') or [], e.get('type') or []
        got, cnt = {}, collections.Counter()
        for i in range(e.get('nQ') or 0):
            a = (ar[i] if i < len(ar) else '') or ''
            t = (ty[i] if i < len(ty) else '') or ''
            x = how.get((a, t))
            if not x:
                continue
            cnt[x['state']] += 1
            if not x['lec']:
                continue
            v = got.setdefault(x['lec'], [0, 0])
            v[0] += 1
            v[1] += x['state'] != BODY
            u = use[x['lec']]
            u['area'][a] += 1
            u['exam'].add(e['id'])
            u[x['state']] += 1
        final.append({'id': e['id'], 'title': e['title'], 'n': e.get('nQ') or 0, 'lec': got, 'cnt': cnt})
    for r in dt['회차']:
        for no, (n, q) in r['강의'].items():
            if no in use:
                use[no]['dt'][r['과목']][r['회차']] = n
                use[no]['dtq'] += q

    # DT 표에는 «확인 문제에만» 이라 적혀 있는데 지금은 본문에 생긴 것 — DT 표만 고치면 된다.
    texts = {}
    dtq = []
    for name, no, course, n in dt['확인문제만']:
        if no in lec and no not in texts:
            texts[no] = lecture_link.lecture_text(
                io.open(os.path.join(ROOT, lec[no]['file']), encoding='utf-8').read())
        state, sec = lecture_link.state_of(name, '', *texts.get(no, ([], '')))
        dtq.append({'name': name, 'lec': no, 'course': course, 'n': n, 'now': sec if state == BODY else ''})
    return {'lec': lec, 'final': final, 'use': use, 'states': st, 'dt': dt, 'dtq': dtq}


# ── 화면 ────────────────────────────────────────────────────────

CSS = """
:root{--cream:#FBFAF6;--ink:#23201b;--ink-2:#5a564d;--muted:#6f6a5e;
      --teal:#0E5A4C;--brass:#B08D57;--line:#E8E4DA;--ms:#A8502F;
      --warn-bg:#fdf6ec;--mono:ui-monospace,Menlo,monospace}
*{box-sizing:border-box}
body{margin:0;background:var(--cream);color:var(--ink);
     font-family:-apple-system,"Noto Sans KR",sans-serif;line-height:1.65}
header{background:linear-gradient(180deg,#0E5A4C,#0a3f36);color:#fff;
       padding:26px 16px;text-align:center}
header .logo{font-size:12px;letter-spacing:.2em;opacity:.8;font-weight:600}
header h1{margin:7px 0 4px;font-size:24px}
header .sub{font-size:12.5px;opacity:.86}
.wrap{max-width:1000px;margin:0 auto;padding:16px}
a{color:var(--teal)}
.back{display:inline-block;margin:14px 0 4px;font-size:12.5px;color:var(--teal);
      text-decoration:none;border-bottom:1px dotted var(--brass)}
.intro{background:var(--warn-bg);border-left:3px solid var(--ms);border-radius:9px;
       padding:12px 15px;font-size:12.5px;color:#7a4c2e;margin:12px 0 18px}
.intro b{color:#5a3520}
.toc{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 16px}
.toc a{font-size:12.5px;text-decoration:none;background:#fff;border:1px solid var(--line);
       border-radius:9px;padding:7px 12px}
.sum{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:16px}
.sum .c{background:#fff;border:1px solid var(--line);border-radius:10px;
        padding:9px 14px;font-size:12.5px;color:var(--ink-2)}
.sum .c b{display:block;font-size:19px;color:var(--teal);
          font-family:var(--mono);line-height:1.3}
h2{font-size:17px;margin:26px 0 4px;color:var(--teal)}
h3{font-size:14px;margin:18px 0 6px;color:var(--ink)}
.note{font-size:12.5px;color:var(--ink-2);margin:0 0 10px}
.scroll{overflow-x:auto;margin-bottom:12px}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--line)}
th{background:#F1EEE5;font-size:11.5px;color:var(--ink-2);text-align:left;
   padding:8px 10px;font-weight:700;white-space:nowrap}
th.r{text-align:right;width:1%}
td{border-top:1px solid #f0ece2;padding:8px 10px;font-size:12.5px;
   color:var(--ink-2);vertical-align:top;word-break:keep-all}
td.k{color:var(--ink);font-weight:700;white-space:nowrap}
td.l{color:var(--ink);min-width:150px}
td.m{min-width:170px}
td.n{font-family:var(--mono);text-align:right;white-space:nowrap}
td.n.hot{color:var(--ms);font-weight:700}
tr.g td{background:#eef5f2;color:var(--teal);font-weight:700;font-size:12.5px}
.p{display:inline-block;margin:0 10px 3px 0}
.p i{font-style:normal;font-family:var(--mono);font-size:11.5px;color:var(--muted);margin-left:3px}
.no{font-family:var(--mono);font-size:11.5px;color:var(--muted);margin-right:5px}
footer{max-width:1000px;margin:0 auto;padding:8px 16px 34px;
       font-size:11.5px;color:var(--muted)}
@media(max-width:600px){.wrap{padding:12px}td,th{padding:7px 7px}td.l,td.m{min-width:112px}.w{display:none}th{white-space:normal;word-break:keep-all}}
"""


def build(d):
    lec, use, dt = d['lec'], d['use'], d['dt']
    name = dict(COURSES)

    def link(no, text=None):
        x = lec.get(no)
        if not x:
            return esc(no)
        return '<a href="%s">%s</a>' % (esc(x['file']), esc(text or x['title']))

    def picks(got):
        return ''.join('<span class="p"><span class="no">%s</span>%s<i>%d</i></span>'
                       % (no, link(no), n) for no, n in top(got)) or '·'

    ndt = sum(r['문항'] for r in dt['회차'])
    dq = sum(r[3] for r in dt['확인문제만'])
    dn = sum(r['없음'] for r in dt['회차'])
    db = sum(r['절없음'] for r in dt['회차'])
    now = sum(x['n'] for x in d['dtq'] if x['now'])
    fq = collections.Counter()
    for x in d['states']:
        fq[x['state']] += x['n']
    nf = sum(fq.values())
    idle = [no for no in lec if not use[no]['dt'] and not use[no]['area']]

    p = ['<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=5">',
         '<meta name="robots" content="noindex,nofollow">',
         '<title>강의 대응표 · CHEMISTREAL</title>',
         '<style>%s</style></head><body>' % CSS,
         '<header><div class="logo">CHEMISTREAL</div><h1>강의 대응표</h1>',
         '<div class="sub">개념강의 %d강 ↔ DT %d회 ↔ 파이널 시험 %d개</div></header>'
         % (len(lec), len(dt['회차']), len(d['final'])),
         '<div class="wrap">',
         '<a class="back" href="hub.html#mat?g=tool">← 선생님 화면(허브)으로</a>',
         '<div class="sum">',
         '<div class="c">DT 문항<b>%s</b>본문 %s · 절이 안 적힘 %s · 확인 문제에만 %s · 없음 %s</div>'
         % tuple('{:,}'.format(x) for x in (ndt, ndt - dq - dn - db, db, dq, dn)),
         '<div class="c">파이널 문항<b>%s</b>본문 %s · 확인 문제에만 %s · 없음 %s</div>'
         % tuple('{:,}'.format(x) for x in (nf, fq[BODY], fq[ONLYQUIZ], fq[NONE])),
         '<div class="c">어디에도 안 쓰인 강의<b>%d강</b>%s</div>'
         % (len(idle), ' · '.join(idle[:8]) or '모두 한 번은 쓰인다'),
         '</div>',
         '<div class="intro"><b>숫자는 문항 수다.</b> 문항마다 붙은 개념을 강의 한 편에 이어 센다. '
         '«본문»은 강의 본문에서 그 개념을 다룬다는 뜻이고, «확인 문제에만»은 본문에는 없고 맨 아래 확인 '
         '문제와 풀이에만 나온다는 뜻이다 — <b>읽어도 배울 데가 없는 자리</b>라 따로 센다. '
         '함께 읽을 강의는 본문에 있는 문항이 많은 순으로 뽑았다. 그 말이 본문에 나온다고 늘 충분히 '
         '가르친다는 뜻은 아니다. DT 의 «절이 안 적힘»은 강의만 이어져 있고 어느 절인지 표에 없는 것이라 '
         '이 화면은 본문 쪽으로 친다. DT 자료는 %s 에 뜬 것이다.</div>' % esc(dt.get('기준일', '')),
         '<nav class="toc" aria-label="이 화면의 차례"><a href="#dt">DT 회차별</a>'
         '<a href="#final">파이널 시험별</a><a href="#lec">강의별</a><a href="#gap">본문에 없는 것</a></nav>']

    # ① 회차마다
    p.append('<h2 id="dt">DT 회차마다 함께 읽을 강의</h2>'
             '<p class="note">강의 이름 옆 숫자가 그 회차에서 이 강의로 이어지는 문항 수다.</p>'
             '<nav class="toc" aria-label="DT 과목">%s</nav>'
             % ''.join('<a href="#dt-%s">%s</a>' % (c, esc(t)) for c, t in COURSES
                       if any(r['과목'] == c for r in dt['회차'])))
    for c, title in COURSES:
        rs = [r for r in dt['회차'] if r['과목'] == c]
        if not rs:
            continue
        p.append('<h3 id="dt-%s">%s</h3><div class="scroll"><table><tr><th scope="col">회차</th>'
                 '<th scope="col">함께 읽을 강의</th><th scope="col" class="r w">강의 수</th>'
                 '<th scope="col" class="r">확인 문제에만</th><th scope="col" class="r">없음</th></tr>' % (c, esc(title)))
        for r in rs:
            q = sum(v[1] for v in r['강의'].values())
            p.append('<tr><td class="k">%d회</td><td class="m">%s</td><td class="n w">%d</td>'
                     '<td class="n%s">%s</td><td class="n%s">%s</td></tr>'
                     % (r['회차'], picks(r['강의']), len(r['강의']), ' hot' if q else '', q or '·',
                        ' hot' if r['없음'] else '', r['없음'] or '·'))
        p.append('</table></div>')

    p.append('<h2 id="final">파이널 시험마다 함께 읽을 강의</h2>'
             '<div class="scroll"><table><tr><th scope="col">시험</th><th scope="col">함께 읽을 강의</th>'
             '<th scope="col" class="r w">강의 수</th><th scope="col" class="r">확인 문제에만</th><th scope="col" class="r">없음</th></tr>')
    for e in d['final']:
        p.append('<tr><td class="l">%s</td><td class="m">%s</td><td class="n w">%d</td>'
                 '<td class="n%s">%s</td><td class="n%s">%s</td></tr>'
                 % (esc(e['title']), picks(e['lec']), len(e['lec']),
                    ' hot' if e['cnt'][ONLYQUIZ] else '', e['cnt'][ONLYQUIZ] or '·',
                    ' hot' if e['cnt'][NONE] else '', e['cnt'][NONE] or '·'))
    p.append('</table></div>')

    # ② 강의마다
    p.append('<h2 id="lec">강의마다 어디에 쓰이나</h2>'
             '<p class="note">강의를 고치기 전에 어느 회차가 영향을 받는지 여기서 본다. '
             '붉은 숫자는 이 강의로 이어지는데 본문에는 없는 문항이다(DT · 파이널 합).</p>'
             '<div class="scroll"><table><tr><th scope="col">강의</th><th scope="col">DT 회차</th>'
             '<th scope="col" class="r">DT</th><th scope="col">파이널 영역</th><th scope="col" class="r">파이널</th>'
             '<th scope="col" class="r">본문에 없음</th></tr>')
    was = None
    for no in sorted(lec, key=lambda k: (lec[k].get('areaNo', ''), k)):
        x, u = lec[no], use[no]
        if x.get('areaNo') != was:
            was = x.get('areaNo')
            p.append('<tr class="g"><td colspan="6">%s</td></tr>' % esc(x.get('area', '')))
        where = '<br>'.join('%s %s회' % (esc(t), spans(u['dt'][c])) for c, t in COURSES if u['dt'].get(c))
        nd = sum(sum(v.values()) for v in u['dt'].values())
        nfq = u[BODY] + u[ONLYQUIZ] + u[NONE]
        areas = sorted(u['area'].items(), key=lambda kv: (-kv[1], kv[0]))
        at = ' · '.join('%s %d' % (esc(a or '영역 없음'), n) for a, n in areas[:3])
        if len(areas) > 3:
            at += ' 외 %d' % (len(areas) - 3)
        gap = u['dtq'] + u[ONLYQUIZ] + u[NONE]
        p.append('<tr id="l%s"><td class="l"><span class="no">%s</span>%s</td><td class="m">%s</td>'
                 '<td class="n">%s</td><td class="m">%s</td><td class="n">%s</td><td class="n%s">%s</td></tr>'
                 % (no, no, link(no), where or '·', nd or '·', at or '·', nfq or '·',
                    ' hot' if gap else '', gap or '·'))
    p.append('</table></div>')

    # ③ 본문에 없는 것
    def rows(want):
        c = collections.Counter()
        for x in d['states']:
            if x['state'] == want:
                c[(x['type'], x['lec'])] += x['n']
        return sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))

    p.append('<h2 id="gap">본문에 없는 것</h2>'
             '<p class="note">강의를 새로 쓰거나 절을 더할 때 문항 수가 많은 위쪽부터 보면 된다.</p>')
    p.append('<h3>파이널 — 확인 문제에만 있는 것</h3><div class="scroll"><table><tr><th scope="col" class="r">문항</th>'
             '<th scope="col">개념</th><th scope="col">걸린 강의</th></tr>')
    for (t, no), n in rows(ONLYQUIZ):
        p.append('<tr><td class="n">%d</td><td class="l">%s</td><td class="m"><span class="no">%s</span>%s</td></tr>'
                 % (n, esc(t), no, link(no)))
    p.append('</table></div><h3>파이널 — 어느 강의에도 안 나오는 것</h3><div class="scroll"><table><tr>'
             '<th scope="col" class="r">문항</th><th scope="col">개념</th><th scope="col">지금 걸린 강의</th></tr>')
    for (t, no), n in rows(NONE):
        p.append('<tr><td class="n">%d</td><td class="l">%s</td><td class="m">%s</td></tr>'
                 % (n, esc(t), ('<span class="no">%s</span>%s <i>(그 말은 안 나온다)</i>' % (no, link(no)))
                    if no else '없음'))
    p.append('</table></div><h3>DT — 확인 문제에만 있다고 적힌 것</h3>')
    if now:
        p.append('<p class="note">이 가운데 <b>%d문항</b>은 그 뒤 강의가 보강되어 지금은 본문에 있다'
                 '(«지금 본문» 칸). DT 저장소의 표만 고치면 성적표가 그 절로 바로 연다.</p>' % now)
    p.append('<div class="scroll"><table><tr><th scope="col" class="r">문항</th><th scope="col">개념</th>'
             '<th scope="col">과목</th><th scope="col">걸린 강의</th><th scope="col">지금 본문</th></tr>')
    for x in d['dtq']:
        p.append('<tr><td class="n">%d</td><td class="l">%s</td><td>%s</td>'
                 '<td class="m"><span class="no">%s</span>%s</td><td>%s</td></tr>'
                 % (x['n'], esc(x['name']), esc(name.get(x['course'], x['course'])), esc(x['lec']), link(x['lec']),
                    ('<a href="%s#%s">%s절</a>' % (esc(lec[x['lec']]['file']), x['now'], x['now'][1:]))
                    if x['now'] else '·'))
    p.append('</table></div><h3>DT — 가르치는 강의가 없는 것</h3><div class="scroll"><table><tr>'
             '<th scope="col" class="r">문항</th><th scope="col">개념</th><th scope="col">과목</th></tr>')
    for t, c, n in dt['없음']:
        p.append('<tr><td class="n">%d</td><td class="l">%s</td><td>%s</td></tr>'
                 % (n, esc(t), esc(name.get(c, c))))
    p.append('</table></div></div>')
    p.append('<footer>이 화면은 <code>tools/gen_lecture_usage.py</code> 가 <code>exams.json</code> · '
             '<code>concept-lecture.json</code> · 강의 본문과, DT 저장소를 줄인 '
             '<code>tools/lecture_usage_dt.json</code> 에서 만든다. 손으로 고치지 말고 다시 만들어라. '
             '학생 자료는 쓰지 않는다.</footer></body></html>')
    return '\n'.join(p) + '\n'


def themed(page):
    return theme.apply(page, theme.plan(os.path.basename(OUT), page)) or page


def main():
    check, write = '--check' in sys.argv, '--write' in sys.argv
    kept = load(NOTE) if os.path.exists(NOTE) else None
    fresh = read_dt()
    if write and fresh and not same(kept, fresh):
        fresh['기준일'] = datetime.date.today().isoformat()
        save_note(fresh)
        kept = load(NOTE)
        print('DT 요약을 새로 떴다 — 회차 %d개' % len(kept['회차']))
    if kept is None:
        print('tools/lecture_usage_dt.json 이 없다 — DT 저장소가 있는 곳에서 --write 로 만든다.')
        return 1 if check else 0

    d = collect(kept)
    print('강의 %d강 · DT %d회 · 파이널 %d개' % (len(d['lec']), len(kept['회차']), len(d['final'])))
    want = themed(build(d))
    if write:
        io.open(OUT, 'w', encoding='utf-8').write(want)
        print('%s 에 적었다 (%.1fKB)' % (os.path.basename(OUT), len(want.encode('utf-8')) / 1024))
        return 0
    if fresh is None:
        print('DT 저장소가 옆에 없다 — 담아 둔 요약(%s)으로 본다.' % kept['기준일'])
    elif not same(kept, fresh):
        print('알림: DT 쪽 자료가 요약(%s) 뒤로 바뀌었다 — --write 로 새로 뜬다.' % kept['기준일'])
    have = io.open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else None
    if have != want:
        print('\nFAIL lecture-usage.html 이 %s — --write 로 다시 만든다.'
              % ('없다' if have is None else '자료와 어긋난다'))
        return 1 if check else 0
    print('\nPASS 화면이 자료와 맞는다.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
