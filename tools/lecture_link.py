#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""틀린 문항이 **정확히 어느 개념강의 한 강**으로 가는지 지킨다.

무슨 일이 있었나
----------------
선생님 지적(2026-08-29): «개념강의랑 틀린 문제가 잘 맞지 않는거같아.»
재어 보니 그랬다.

    문항 3,060개 · 세부개념(exams.json 의 type) 917종 · 개념강의 125강 (그때 기준)

    · final.html 의 lecFor() 는 `AREALEC[area]` 를 **먼저** 본다. area 는
      「주기율」「산화환원」처럼 넓은 이름이라, 「이온화에너지」「전기분해」 같은
      정확한 type 이 있어도 덮인다. 함수 바로 위 주석에는 「유형 우선, 없으면
      영역」이라고 적혀 있는데 코드가 반대다.
    · 활성 9회차 540문항 중 **154문항(29%)** 이 그 자리다. 전체로는
      (area,type) 조합 1,449개 중 **1,369개**가 넓은 이름만 보고 강의를 고른다.
    · 마지막 층인 lecForType() 은 글자 겹침(LCS)이라, 커브를 놓치면
      「알짜이온반응식」을 「원자이온반지름」에 붙이는 식으로 **자신 있게 틀린다.**

⚠ 한때 이 자리에 「AREA2LEC 키가 57개뿐이라 45%가 강의로 못 갔다」 고 적혀 있었다.
  그것은 index.html 의 표였다. 학부모가 여는 성적표는 final.html 이고, 그쪽
  lecFor() 는 이미 97%를 이었다. **재는 자리를 틀리면 숫자가 아니라 판단이
  통째로 틀어진다.** 여기 적힌 숫자는 전부 final.html 을 실제로 돌려 잰 값이다.

■ 왜 표기 통일로는 못 고치나

처음에는 «같은 개념이 다른 이름으로 흩어졌겠지» 라고 봤다(DT 저장소가 실제로
그랬다). 재어 보니 아니었다 — 조사·어순·공백만 다른 묶음이 **1개**뿐이고,
917종 가운데 505종(55%)이 **한 문항에만** 나온다. 이름이 갈린 것이 아니라
`type` 이 애초에 강의보다 잘게 쓰인 자유 서술 딱지다(「수소원자」·「반응의자발성」
·「용액의총괄성」). 그러니 합칠 것이 아니라 **강의로 보내는 층**이 있어야 한다.

■ 그 층이 두 몫을 한다

    ① 성적표의 틀린 문항에 붙는 «이 개념 강의 →» 링크 (1강으로)
    ② 동형문제를 고를 때 «같은 개념» 의 기준

②는 아직 안 쓴다. 동형문제는 donghyung/index.json 의 concept 로 붙고 있고
실측 커버리지는 3,060문항 중 2,869개(94%)다(tools/twin_cover.py). 강의를 기준으로
삼으면 남은 191개도 붙일 수 있지만, 그건 이 표가 다 채워진 뒤의 일이다.
(한때 여기 「39% · USNCO 2%」 라고 적혀 있었다. 엉뚱한 파일을 재고 쓴 숫자다.)

■ 이 자가 지키는 것

    · map 의 강의 번호가 실제 파일(lec-NNN-*.html)을 가리키는가
    · exams.json 의 세부개념이 map 이나 unmapped 중 **한 곳에는** 있는가
      (조용히 빠지는 길을 안 남긴다 — 빠지면 그 문항은 강의 없이 흘러간다)
    · 덮는 문항 수와 «본문에 있음» 문항 수가 **줄지 않았는가** (바닥은 늘기만 한다)
    · 본문말 칸의 말이 그 강의에 정말 나오는가

■ «이어져 있다» 와 «배울 수 있다» 는 다르다 (2026-12-22)

표에 강의 번호가 적혀 있어도 그 강의가 그 개념을 안 가르치면 학생은 헛걸음한다.
한때 네른스트 식이 104(식이 없던 강의), 용해도곱이 077 로 갔다. «이어진 문항
98%» 는 그것을 못 봤다. 그래서 강의 글을 직접 읽어 셋으로 가른다.

    본문에 있음          본문의 한 절에 그 말이 나온다
    확인 문제에만 있음    본문에는 없고 확인 문제 · 풀이에만 나온다
    없음                맞는 강의가 없거나(unmapped · 빈칸), 이어 놓은 강의 글에 안 나온다

세부개념 이름이 강의에서 쓰는 말과 다르면(「고체의점유율」 ↔ «충전율») 표의 «본문말»
칸에 본문에서 부르는 말을 적는다. 말은 실제로 강의에 있어야 한다 — 없으면 빨간불이다.
**바닥은 «본문에 있음» 문항 수로 잰다.** 가까운 강의에 붙이기만 해서는 안 오른다.

⚠ 이 자는 «배정이 옳은지» 를 안 본다. 그 말이 나온다고 잘 가르친다는 뜻은 아니다.
  「전기음성도」를 015강에 보낸 것이 맞는지는 화학을 아는 사람이 본다.

    python3 tools/lecture_link.py           # 지금 얼마나 이어져 있나
    python3 tools/lecture_link.py --check   # 끊기거나 줄면 빨간불 (CI)
    python3 tools/lecture_link.py --seal    # 지금 덮는 수를 새 바닥으로
    python3 tools/lecture_link.py --absorb  # tools/_lecwip/*.json 을 표로 옮긴다
    python3 tools/lecture_link.py --emit    # 표를 final.html 의 TYPELEC·PAIRLEC 로
"""
import collections
import glob
import html
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = os.path.join(ROOT, 'concept-lecture.json')
SEAL = os.path.join(ROOT, 'tools', 'lecture_link.json')


def types_of():
    xs = json.load(io.open(os.path.join(ROOT, 'exams.json'), encoding='utf-8'))
    c = collections.Counter()
    for e in xs:
        for t in (e.get('type') or []):
            if t:
                c[t] += 1
    return c


PAIRSEP = '|'


def by_file():
    """lec-013-….html → '013'. 표는 강의 번호로 적고, 화면은 파일 이름을 쓴다."""
    doc = json.load(io.open(MAP, encoding='utf-8'))
    return {d['file']: n for n, d in doc.get('lectures', {}).items()}, doc


def pairs_of():
    """(영역, 세부개념) 짝마다 문항 수. 같은 이름이 단원마다 다른 강의를 부를 때 쓴다."""
    xs = json.load(io.open(os.path.join(ROOT, 'exams.json'), encoding='utf-8'))
    c = collections.Counter()
    for e in xs:
        ar, ty = e.get('area') or [], e.get('type') or []
        for i in range(e.get('nQ') or 0):
            a = (ar[i] if i < len(ar) else '') or ''
            t = (ty[i] if i < len(ty) else '') or ''
            if t:
                c[a + PAIRSEP + t] += 1
    return c


# ── 그 강의가 정말 그 개념을 말하는가 ─────────────────────────────

QUIZ_RE = re.compile(r'<!-- 확인문제:시작.*?확인문제:끝 -->', re.S)
SEC_RE = re.compile(r'<div class="sec" id="(s\d\d)">(.*?)(?=<div class="sec[ "]|<!-- 확인문제:시작'
                    r'|<div class="hw">|<!-- lec-nav:start|<footer)', re.S)
BODY, ONLYQUIZ, NONE = '본문', '확인문제', '없음'


def norm(t):
    """띄어쓰기 · 가운뎃점 · 이음표를 지우고 소문자로. «기체의 밀도» 와 «기체의밀도» 는 같은 말이다."""
    return re.sub(r'[\s·\-–—()«»"“”\'‘’,./:]+', '', t).lower()


def plain(h):
    """글자만 남긴다. 아래첨자 · 굵은 글씨처럼 낱말 가운데 끼는 태그는 붙여서 지운다."""
    h = re.sub(r'<(script|style)\b.*?</\1>|<!--.*?-->', ' ', h, flags=re.S)
    h = re.sub(r'</?(?:b|sub|sup|a|span|tspan)\b[^>]*>', '', h)
    return norm(html.unescape(re.sub(r'<[^>]+>', ' ', h)))


def lecture_text(src):
    """강의 한 편 → ([(절, 본문 글)], 확인 문제 글)."""
    quiz = ' '.join(QUIZ_RE.findall(src))
    return [(i, plain(b)) for i, b in SEC_RE.findall(src)], plain(quiz)


def state_of(name, word, secs, quiz):
    """(본문 · 확인문제 · 없음, 처음 나오는 절). word 는 본문말(«말+말» 은 한 절에 다 있어야 한다)."""
    ways = [[norm(name)]]
    if word:
        ways.append([norm(w) for w in word.split('+')])
    for sid, text in secs:
        if any(all(w in text for w in way) for way in ways):
            return BODY, sid
    if any(all(w in quiz for w in way) for way in ways):
        return ONLYQUIZ, ''
    return NONE, ''


def states(doc=None):
    """(영역, 세부개념) 짝마다 {area, type, n, lec, state, sec}. 화면(lecture-usage.html)도 이것을 쓴다."""
    doc = doc or json.load(io.open(MAP, encoding='utf-8'))
    mp, pm, words = doc.get('map', {}), doc.get('pairMap', {}), doc.get('본문말', {})
    texts, out = {}, []
    for key, n in sorted(pairs_of().items()):
        ar, ty = key.split(PAIRSEP, 1)
        no = pm[key] if key in pm else mp.get(ty, '')
        st, sec = NONE, ''
        if no in doc['lectures']:
            if no not in texts:
                f = os.path.join(ROOT, doc['lectures'][no]['file'])
                texts[no] = lecture_text(io.open(f, encoding='utf-8').read()) \
                    if os.path.exists(f) else ([], '')
            st, sec = state_of(ty, words.get(no, {}).get(ty), *texts[no])
        out.append({'area': ar, 'type': ty, 'n': n, 'lec': no, 'state': st, 'sec': sec})
    return out


def tables(doc):
    """표가 final.html 에 실릴 꼴 — (PAIRLEC, TYPELEC)."""
    lec = doc.get('lectures', {})
    fn = lambda n: (lec.get(n) or {}).get('file') or ''
    tl = {t: fn(n) for t, n in sorted(doc.get('map', {}).items()) if fn(n)}
    pl = {k: fn(n) for k, n in sorted(doc.get('pairMap', {}).items()) if fn(n)}
    return pl, tl


def not_emitted(doc):
    """표와 final.html 이 갈린 칸 수. 표만 고치고 --emit 을 잊으면 화면은 옛 강의를 그대로 건다."""
    s = io.open(os.path.join(ROOT, 'final.html'), encoding='utf-8').read()
    n = 0
    for name, want in zip(('PAIRLEC', 'TYPELEC'), tables(doc)):
        m = re.search(r'const %s=(\{.*?\});\n' % name, s, re.S)
        try:
            have = json.loads(m.group(1)) if m else {}
        except ValueError:
            have = {}
        n += sum(1 for k in set(want) | set(have) if want.get(k) != have.get(k))
    return n


def torn(doc, bits):
    """조각과 표가 갈린 세부개념. 갈린 채 두면 다음 --absorb 가 표를 조용히 옛 강의로 되돌린다.

    bits 는 {세부개념: {pick, byArea?, why}}. 시험에 없어 표에도 없는 이름은 묻지 않는다.
    """
    f2n = {d['file']: n for n, d in doc.get('lectures', {}).items()}
    mp, pm, un = doc.get('map', {}), doc.get('pairMap', {}), doc.get('unmapped', {})
    shared = {k.split(PAIRSEP, 1)[1] for k in pm if PAIRSEP in k}
    out = []
    for ty, v in sorted(bits.items()):
        pick, ba = f2n.get(v.get('pick') or '', ''), v.get('byArea') or {}
        if ty in shared:
            same = not pick and all(pm.get(a + PAIRSEP + ty, '') == f2n.get(f, '') for a, f in ba.items())
        elif ty in mp:
            same = pick == mp[ty] and not ba
        else:
            same = ty not in un or (not pick and not ba)
        if not same:
            out.append(ty)
    return out


def bits_of():
    out = {}
    for p in sorted(glob.glob(os.path.join(ROOT, 'tools', '_lecwip', '*.json'))):
        out.update(json.load(io.open(p, encoding='utf-8')))
    return out


def absorb():
    """집필해 둔 배선 조각(tools/_lecwip/*.json)을 표로 옮긴다.

    조각 하나는 {세부개념: {pick, byArea?, why}} 꼴이다.
    · pick 이 있으면          map[세부개념] = 강의번호
    · byArea 가 있으면        pairMap['영역|세부개념'] = 강의번호
    · 둘 다 없으면            unmapped[세부개념] = why  (조용히 빠지는 길을 안 남긴다)
    """
    f2n, doc = by_file()
    mp = doc.setdefault('map', {})
    pm = doc.setdefault('pairMap', {})
    un = doc.setdefault('unmapped', {})
    parts = sorted(glob.glob(os.path.join(ROOT, 'tools', '_lecwip', '*.json')))
    if not parts:
        print('옮길 조각이 없다 (tools/_lecwip 가 비어 있다)')
        return 1
    added = paired = noted = ghosted = 0
    ghosts = []
    for p in parts:
        for ty, v in json.load(io.open(p, encoding='utf-8')).items():
            pick = (v or {}).get('pick') or ''
            why = (v or {}).get('why') or ''
            ba = (v or {}).get('byArea') or {}
            if pick:
                n = f2n.get(pick)
                if not n:
                    ghosted += 1
                    ghosts.append('%s → %s' % (ty, pick))
                    continue
                mp[ty] = n
                added += 1
            for ar, f in ba.items():
                if not f:            # 빈칸은 «이 단원에는 맞는 강의가 없다» 는 판정이다
                    pm[ar + PAIRSEP + ty] = ''
                    paired += 1
                    continue
                n = f2n.get(f)
                if not n:
                    ghosted += 1
                    ghosts.append('%s(%s) → %s' % (ty, ar, f))
                    continue
                pm[ar + PAIRSEP + ty] = n
                paired += 1
            if not pick and not ba:
                un[ty] = why or '맞는 강의가 목록에 없다'
                noted += 1
    # 한 이름이 두 표에 다 있으면 pairMap 에 안 적힌 단원이 조용히 map 의 한 강의로
    # 뭉개진다(lecFor 는 PAIRLEC → TYPELEC 순서로 본다). 그래서 pairMap 이 그 이름을
    # 맡기로 한 순간 map 에서는 빠져야 한다. 이 규칙을 --check 만 알고 --absorb 는
    # 몰라서, 조각을 다시 옮길 때마다 손으로 지운 이름이 되살아났다.
    moved = sorted({k.split(PAIRSEP, 1)[1] for k in pm if PAIRSEP in k} & set(mp))
    for t in moved:
        mp.pop(t, None)
    if moved:
        print('pairMap 이 맡은 이름 %d개를 map 에서 뺐다: %s'
              % (len(moved), ', '.join(moved[:10])))
    doc['map'] = dict(sorted(mp.items()))
    doc['pairMap'] = dict(sorted(pm.items()))
    doc['unmapped'] = dict(sorted(un.items()))
    io.open(MAP, 'w', encoding='utf-8').write(
        json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print('조각 %d개 → 이은 세부개념 %d · 단원별로 갈린 짝 %d · 강의 없음 %d'
          % (len(parts), added, paired, noted))
    if ghosts:
        print('없는 강의 파일을 가리킨 곳 %d: %s' % (ghosted, ', '.join(ghosts[:8])))
        return 1
    return 0


def emit():
    """표를 final.html 의 TYPELEC·PAIRLEC 상수로 내보낸다.

    두 상수는 **여기서만** 만든다. 손으로 고치면 표와 화면이 갈리고, 갈린 것을
    아무도 못 본다 — 화면은 잘못된 강의를 자신 있게 걸고 표는 옳은 것을 담고 있다.
    """
    doc = json.load(io.open(MAP, encoding='utf-8'))
    pl, tl = tables(doc)
    src = os.path.join(ROOT, 'final.html')
    s = io.open(src, encoding='utf-8').read()

    # 내보내기가 **지금 걸려 있는 것을 잃게 하지 않는다.**
    # TYPELEC 에는 손으로 적어 둔 자리가 있다(「삼투 현상」·「pH 크기 비교」…).
    # 표가 아직 그 이름을 안 담았는데 덮어쓰면, 이어져 있던 문항이 조용히 끊긴다.
    # 끊긴 자리는 화면에서 「강의 보기」 단추가 사라지는 것으로만 드러나고,
    # 아무도 그걸 안 센다. 그래서 여기서 막는다.
    now = re.search(r'const TYPELEC=\{(.*?)\n\};', s, re.S)
    if now:
        had = set(re.findall(r"'([^']+)'\s*:\s*'lec-", now.group(1)))
        lost = sorted(t for t in had
                      if t not in tl and not any(k.endswith(PAIRSEP + t) for k in pl))
        if lost:
            print('내보내면 끊긴다 — 지금 TYPELEC 에 있는데 표에 없는 세부개념 %d종:'
                  % len(lost))
            for t in lost:
                print('   %s' % t)
            print('  → concept-lecture.json 에 먼저 넣고 다시 내보낸다.')
            return 1
    out = []
    for name, table, note in (
        ('PAIRLEC', pl, '영역과 세부개념이 함께 정해 주는 강의. 같은 이름이 단원마다\n'
                        '   다른 강의를 부를 때 쓴다 — 「밀도」는 고체 단원이면 결정격자,\n'
                        '   용액 단원이면 농도 표현, 화학량론이면 몰질량이다.'),
        ('TYPELEC', tl, '세부개념 하나가 곧 강의 하나인 자리. 넓은 영역보다 먼저 본다.')):
        body = json.dumps(table, ensure_ascii=False, separators=(',', ':'))
        line = ('/* %s — tools/lecture_link.py --emit 가 concept-lecture.json 에서 만든다.\n'
                '   %s\n'
                '   ⚠ 손으로 고치지 않는다. 고치려면 concept-lecture.json 을 고치고 다시 내보낸다. */\n'
                'const %s=%s;\n') % (name, note, name, body)
        out.append((name, line))
    changed = 0
    for name, line in out:
        pat = re.compile(r'(/\* %s —.*?\*/\n)?const %s=\{.*?\};\n' % (name, name), re.S)
        if pat.search(s):
            s = pat.sub(lambda m: line, s, count=1)
        else:
            # 아직 없는 상수는 TYPELEC 자리 앞에 세운다(둘 다 lecFor 위에 있어야 한다).
            at = s.index('function lecFor(area,type){')
            s = s[:at] + line + s[at:]
        changed += 1
    io.open(src, 'w', encoding='utf-8').write(s)
    print('final.html 에 PAIRLEC %d · TYPELEC %d 를 썼다.' % (len(pl), len(tl)))
    return 0


def main():
    check = '--check' in sys.argv
    seal = '--seal' in sys.argv
    if '--absorb' in sys.argv:
        return absorb()
    if '--emit' in sys.argv:
        return emit()
    if not os.path.exists(MAP):
        print('concept-lecture.json 이 없다.')
        return 1 if check else 0
    doc = json.load(io.open(MAP, encoding='utf-8'))
    lec, mp, un = doc.get('lectures', {}), doc.get('map', {}), doc.get('unmapped', {})
    pm = doc.get('pairMap', {})
    pair_types = {k.split(PAIRSEP, 1)[1] for k in pm if PAIRSEP in k}
    pairs = pairs_of()
    types = types_of()
    nQ = sum(types.values())

    # ① 강의 번호가 실제 파일을 가리키는가
    # pairMap 값이 빈 문자열인 칸은 «이 단원·이 유형에는 맞는 강의가 없다» 는 판정이다.
    # 없는 것을 가까운 강의로 보내면 학생이 헛걸음한다. 없다고 적어 두는 편이 낫고,
    # 적어 두면 「단원을 안 적었다」 는 경고에서도 빠진다 — 안 적은 것과 없다고
    # 정한 것은 다르다.
    ghost = sorted({v for v in mp.values() if v not in lec}
                    | {v for v in pm.values() if v and v not in lec})
    dead = sorted(n for n, d in lec.items()
                  if not os.path.exists(os.path.join(ROOT, d.get('file', ''))))
    # ①-1 디스크의 강의가 lectures 칸에 다 있는가. 새 강의(126강~)를 파일로만
    #     더하고 여기를 빼먹으면, 이 표로 이을 수도 없고 DT 저장소(lec_link.py
    #     --sync 가 이 칸을 베낀다)도 그 강의를 영영 모른다.
    listed = {d.get('file') for d in lec.values()}
    unlisted = sorted(f for f in os.listdir(ROOT)
                      if re.match(r'^lec-\d{3}-.+\.html$', f) and f not in listed)
    # ①-2 한 이름이 두 표에 걸치면 안 된다
    #
    # lecFor 는 PAIRLEC 을 먼저 보고, 없으면 TYPELEC 을 본다. 그러니 「밀도」가
    # 두 표에 다 있으면 pairMap 이 적어 둔 단원만 제대로 가고 **나머지 단원은
    # 조용히 엉뚱한 강의로 간다.** 「밀도」가 단원마다 갈리는 이름이라고 판단한
    # 순간, 그 이름은 pairMap 에만 있어야 한다.
    straddle = sorted(pair_types & set(mp))
    # pairMap 이 그 이름의 **모든 단원**을 적었는지도 본다. 안 적힌 단원은
    # TYPELEC 도 못 잡으니 흐릿한 글자 맞춤(lecForType)으로 흘러간다.
    thin_pairs = []
    for t in sorted(pair_types):
        want = {k.split(PAIRSEP, 1)[0] for k in pairs if k.split(PAIRSEP, 1)[1] == t}
        have = {k.split(PAIRSEP, 1)[0] for k in pm if k.split(PAIRSEP, 1)[1] == t}
        gap = sorted(want - have)
        if gap:
            thin_pairs.append((t, gap))

    # ② 빠진 세부개념
    #
    # pairMap 에만 있는 이름을 «빠졌다» 고 세면 안 된다. 단원마다 갈리는 이름은
    # 일부러 map 에 안 넣는 것이 규칙이라, 그렇게 세면 규칙을 지킨 자리가
    # 빨간불로 뜬다(실제로 32종이 그렇게 잡혔다).
    missing = sorted(t for t in types
                     if t not in mp and t not in un and t not in pair_types)
    stale = sorted(t for t in list(mp) + list(un) if t not in types)
    # ③ 덮는 문항 — pairMap 이 짝으로 덮는 문항도 함께 센다.
    #    pairMap 의 빈칸은 «맞는 강의가 없다» 는 판정이니 덮은 것이 아니다.
    covered = set()
    for k, n in pairs.items():
        ar, ty = k.split(PAIRSEP, 1)
        if pm[k] if k in pm else ty in mp:
            covered.add(k)
    covQ = sum(pairs[k] for k in covered)
    covT = len({k.split(PAIRSEP, 1)[1] for k in covered})

    print('세부개념 %d종 · 문항 %d개 · 개념강의 %d강' % (len(types), nQ, len(lec)))
    print('이어진 세부개념 %d종(%d%%) · 이어진 문항 %d개(%d%%)'
          % (covT, round(100 * covT / max(1, len(types))),
             covQ, round(100 * covQ / max(1, nQ))))
    if un:
        unQ = sum(types.get(t, 0) for t in un)
        print('못 이은 세부개념 %d종(문항 %d개) — 까닭이 적혀 있다' % (len(un), unQ))

    # ④ 이어 놓은 강의가 정말 그 개념을 말하는가
    st = states(doc)
    stQ = collections.Counter()
    for x in st:
        stQ[x['state']] += x['n']
        if x['state'] == NONE and x['lec']:
            stQ['헛걸음'] += x['n']
    print('본문에 있음 %d문항(%d%%) · 확인 문제에만 있음 %d문항 · 없음 %d문항(그 가운데 강의는 걸려 있는데 '
          '그 말이 안 나오는 것 %d)' % (stQ[BODY], round(100 * stQ[BODY] / max(1, nQ)), stQ[ONLYQUIZ],
                                stQ[NONE], stQ['헛걸음']))
    if not check:
        for want, title in ((ONLYQUIZ, '확인 문제에만 있는 것'), (NONE, '걸린 강의에 그 말이 없는 것')):
            c = collections.Counter()
            for x in st:
                if x['state'] == want and x['lec']:
                    c[(x['type'], x['lec'])] += x['n']
            print('\n%s' % title)
            for (t, no), n in c.most_common():
                print('  %3d문항  %s → %s' % (n, t, no))
    # 본문말에 적은 말이 강의에서 사라졌거나, 강의를 옮겨 놓고 말만 남은 칸
    live = {(x['type'], x['lec']): x['state'] for x in st}
    loose = ['%s@%s' % (t, no) for no, ws in sorted(doc.get('본문말', {}).items())
             for t in sorted(ws) if live.get((t, no), NONE) == NONE]

    bad = False
    split = torn(doc, bits_of())
    if split:
        bad = True
        print('\n조각(tools/_lecwip)과 표가 갈린 세부개념 %d개: %s' % (len(split), ', '.join(split[:10])))
        print('  → 표에서 옮겼으면 조각의 pick · byArea · why 도 같이 고친다. 안 그러면 다음 --absorb 가 되돌린다.')
    if loose:
        bad = True
        print('\n본문말이 강의에 없거나 연결이 옮겨 간 칸 %d개: %s' % (len(loose), ', '.join(loose[:10])))
        print('  → 강의에서 쓰는 말로 고치거나, 옮긴 강의 번호 아래로 함께 옮긴다.')
    if ghost:
        bad = True
        print('\n없는 강의로 보내는 세부개념 %d개: %s' % (len(ghost), ', '.join(ghost[:10])))
    if dead:
        bad = True
        print('\n파일이 없는 강의 %d개: %s' % (len(dead), ', '.join(dead[:10])))
    if unlisted:
        bad = True
        print('\n파일은 있는데 lectures 칸에 없는 강의 %d개: %s' % (len(unlisted), ', '.join(unlisted[:10])))
        print('  → concept-lecture.json 의 lectures 에 file·title·areaNo·area 를 적는다.')
    if missing:
        bad = True
        print('\nmap 에도 unmapped 에도 없는 세부개념 %d종 (문항 %d개):'
              % (len(missing), sum(types[t] for t in missing)))
        for t in missing[:20]:
            print('  %-40s %d문항' % (t, types[t]))
        print('  → 강의에 잇거나, 못 잇는 까닭을 unmapped 에 적는다.')
    if stale:
        print('\n시험에 없는 세부개념이 표에 남아 있다 %d종: %s'
              % (len(stale), ', '.join(stale[:10])))
    if straddle:
        bad = True
        print('\n한 이름이 map 과 pairMap 에 둘 다 있다 %d종: %s' % (len(straddle), ', '.join(straddle[:10])))
        print('  → 단원마다 갈리는 이름이면 pairMap 에만 둔다. 안 그러면 pairMap 에')
        print('     안 적힌 단원이 조용히 엉뚱한 강의로 간다.')
    if thin_pairs:
        bad = True
        print('\npairMap 이 단원을 다 안 적은 이름 %d종:' % len(thin_pairs))
        for t, gap in thin_pairs[:10]:
            print('  %-16s 빠진 단원: %s' % (t, ', '.join(gap[:6])))

    if seal:
        json.dump({'설명': '이어진 문항 수와 «본문에 있음» 문항 수. **늘기만 한다** — 줄면 빨간불이다.',
                   '바닥': {'문항': covQ, '세부개념': covT, '본문 문항': stQ[BODY]}},
                  io.open(SEAL, 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1, sort_keys=True)
        io.open(SEAL, 'a', encoding='utf-8').write('\n')
        print('\n지금 값을 tools/lecture_link.json 에 바닥으로 적었다.')
        return 0

    if os.path.exists(SEAL):
        was = json.load(io.open(SEAL, encoding='utf-8')).get('바닥', {})
        if covQ < was.get('문항', 0):
            bad = True
            print('\n**줄었다** — 이어진 문항 %d → %d' % (was['문항'], covQ))
        elif covQ > was.get('문항', 0):
            print('\n늘었다 — 이어진 문항 %d → %d. --seal 로 새 바닥을 적는다.'
                  % (was['문항'], covQ))
        if stQ[BODY] < was.get('본문 문항', 0):
            bad = True
            print('\n**줄었다** — 본문에 있음 %d → %d. 강의 글에서 그 말이 빠졌거나 연결이 본문에 없는 강의로 갔다.'
                  % (was['본문 문항'], stQ[BODY]))
    gap = not_emitted(doc)
    if gap:
        print('\nfinal.html 이 표와 %d칸 다르다 — python3 tools/lecture_link.py --emit 으로 내보낸다.' % gap)

    if bad:
        return 1 if check else 0
    print('\n끊긴 데 없다.')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except BrokenPipeError:
        os._exit(0)
