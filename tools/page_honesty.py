#!/usr/bin/env python3
"""R&D 화면이 **자기 상태를 말하는지** 본다.

이 저장소에는 진단 R&D 화면이 서른둘 있다. 어떤 것은 실제 데이터로 돌고,
어떤 것은 데이터가 쌓이기를 기다리고, 어떤 것은 설계를 그려 둔 것이다.
셋이 겉으로는 똑같이 생겼다 — 표가 있고 숫자가 있고 색이 칠해져 있다.

시제품을 완성품처럼 보여 주면, 나중에 진짜 완성품이 와도 못 믿는다.
그래서 화면마다 **지금 무엇 위에 서 있는지** 한 줄이 있어야 한다.

    "카탈로그는 1차 초안이라 선생님 검수 대상입니다."          (오개념 카탈로그)
    "구인·예측 타당도와 규준은 아직 확정 전입니다."            (진단 리포트)
    "커버리지는 실제 문항 2,310개에서 셉니다 — 추정이 아닙니다."  (시험 설계)

세 번째처럼 **잘 돌고 있다는 말도 상태**다. 한계만 적으라는 것이 아니라,
무엇 위에 서 있는지를 적으라는 것이다.

⚠ 여기서 보는 것은 **그런 문장이 있는가**뿐이다. 그 말이 사실인지는
  기계가 모른다(넷째 원칙). 없는 것만 짚는다.

그리고 (2026-12-10) — **가짜 데이터로 도는 시안**은 그것을 크게 말한다
------------------------------------------------------------------
위 낱말 하나로는 모자랐다. «데모» 라는 말이 본문 한구석에 있어도 선생님이
허브 → 도구 → «통합 진단 리포트» 를 누르면 자기 반 결과가 아니라 빈 화면과
«데모 코호트 생성» 단추를 만났고, 거기서 «← 허브» 를 누르면 10/25 에 멈춘 옛
dashboard.html 로 빠졌다. 그래서 셋을 더 본다.

  ① 데모 단추로 **가짜 학생**을 만드는 시안(본문에 «데모» 와 Math.random 이
     함께 있는 R&D 화면)은 맨 위에 같은 모양의 «연구 시안 · 가짜 데이터» 띠를
     단다(`--write` 가 찍는다).
  ② R&D 화면의 «← 허브» 는 옛 dashboard.html 이 아니라 hub.html 도구 칸으로 간다.
  ③ hub.html 도구 칸(MAT_TOOLS)에 걸린 시안은 `demo:true` 로 따로 묶여 딱지를 단다.

    python3 tools/page_honesty.py           # 말 안 하는 화면
    python3 tools/page_honesty.py --write   # ①② 를 찍는다
    python3 tools/page_honesty.py --check   # 하나라도 어긋나면 빨간불
"""
import glob
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RND = re.compile(
    r'^(item-|cat|cdm|mirt|knowledge-|learning-|mastery-|spaced-|profile-|ontology-|'
    r'misconception-|multi-|olympiad-|conceptual-|constructed-|content-|test-blueprint|'
    r'longitudinal|diagnosis-|prereq-dag|qmatrix|calibration|response-manager|'
    r'data-import|integrated-report|batch-report|teaching-brief|system-guide)')

# 상태를 말하는 낱말. 한계만이 아니라 "실제 데이터에서 온다" 도 상태다.
SAYS = re.compile(r'초안|검수 대상|시제품|프로토타입|데모|가정|아직|한계|확정 전|'
                  r'예정|설계 가설|추정이 아닙|실제 데이터|기다')


def text(path):
    s = open(path, encoding='utf-8', errors='ignore').read()
    s = re.sub(r'<(script|style)[\s\S]*?</\1>', '', s)
    return html.unescape(re.sub(r'<[^>]+>', ' ', s))


# ① 띠. 모든 시안에 **같은 말**을 단다 — 장마다 다르게 쓰면 어느 것이 진짜 경고인지 흐려진다.
FLAG = ('<div class="proto-flag" data-proto="demo" role="note" style="background:#FFF4D6;color:#4A3800;'
        'border-bottom:1px solid #D9B65A;padding:9px 16px;font-size:13.5px;line-height:1.55;'
        'font-family:-apple-system,sans-serif"><b>연구 시안 · 가짜 데이터</b> — 이 화면은 우리 학원의 '
        '실제 기록을 스스로 읽지 않습니다. «데모» 단추가 만드는 학생·점수는 <b>지어낸 것</b>이고, '
        '실제 결과를 보려면 responses.json 을 직접 올려야 합니다. 실제 성적은 '
        '<a href="hub.html" style="color:#4A3800;font-weight:700">허브</a>에서 봅니다.</div>')
# 데모도 있지만 **실제 기록도 읽는** 시안 — 띠에 한 문장을 더하고, 허브에서는 실제
# 도구 묶음에 둔다(딱지 없음). item-analysis 는 2026-12-10 에 기준 기록(이름 없는 문항별
# 선택 분포)을 읽는 길이 생겼다.
SMALL = (' <b>표본 부족 — 보관</b>: 이 모형은 학생별 응답이 수백 명은 있어야 서는데, 온라인 '
         '기록은 회차당 8~19명이라 실제로 쓰지 않고 보관만 합니다.')
FLAG_EXTRA = {
    'item-analysis.html': ' 다만 «기준 기록에서 불러오기» 단추는 <b>실제</b> 기준 기록(이름 '
                          '없는 문항별 선택 분포)을 읽습니다.',
    'item-response-theory.html': SMALL, 'mirt.html': SMALL, 'cdm.html': SMALL,
    'cat.html': SMALL, 'knowledge-tracing.html': SMALL,
}
REAL_TOO = {'item-analysis.html'}


def flag_for(name):
    extra = FLAG_EXTRA.get(name)
    return FLAG if not extra else FLAG[:-len('</div>')] + extra + '</div>'


FLAG_RE = re.compile(r'<div class="proto-flag" data-proto="demo"[^>]*>.*?</div>(?=\s*<)', re.S)
NAV_END = re.compile(r'(<body[^>]*>\s*<nav[^>]*>.*?</nav>)', re.S)
# ② 옛 허브로 가는 문. hub.html 의 도구 칸으로 바로 연다.
OLD_HUB = 'href="dashboard.html"'
NEW_HUB = 'href="hub.html#mat?g=tool"'


# ④ 새 판으로 대체된 옛 화면(2026-12-10). 지우면 들어오는 링크·검사가 함께 흔들려서
#    지우지 않고, 맨 위에 «옛 판 — 지금은 여기» 한 줄을 단다(검색에서도 뺀다 — noindex.py).
SUPERSEDED = {
    '강의_산화수.html': ('lec-098-oxidation-number.html', '개념강의 098 산화수'),
    '강의록_미리보기.html': ('lecture-index.html', '개념강의 전체 목차(128강)'),
    'prereq-dag-prototype.html': ('prereq-dag-editor.html', '선수 개념 DAG 편집기'),
    'prereq-dag-full.html': ('prereq-dag-editor.html', '선수 개념 DAG 편집기'),
}
OLD_RE = re.compile(r'<div class="superseded"[^>]*>.*?</div>\n?', re.S)


def old_flag(new_path, label):
    return ('<div class="superseded" data-superseded="%s" role="note" style="background:#FFF4D6;'
            'color:#4A3800;border-bottom:1px solid #D9B65A;padding:9px 16px;font-size:13.5px;'
            'line-height:1.55;font-family:-apple-system,sans-serif"><b>옛 판입니다</b> — 지금 쓰는 '
            '화면은 <a href="%s" style="color:#4A3800;font-weight:700">%s</a> 입니다. 이 장은 '
            '기록으로만 남겨 두었습니다.</div>\n' % (new_path, new_path, label))


def is_demo(src):
    """데모 단추가 **가짜 학생을 지어내는** 시안인가."""
    body = re.sub(r'<style[\s\S]*?</style>', '', src)
    return '데모' in body and 'Math.random' in body


def hub_demo_paths():
    """③ hub.html 도구 칸에서 demo:true 로 묶인 화면 · 묶이지 않은 화면."""
    try:
        h = open(os.path.join(ROOT, 'hub.html'), encoding='utf-8').read()
    except OSError:
        return set(), set()
    m = re.search(r'const MAT_TOOLS = \[([\s\S]*?)\n\];', h)
    rows = re.findall(r'\{[^{}]*\}', m.group(1)) if m else []
    demo, plain = set(), set()
    for r in rows:
        pm = re.search(r"path:'([^']+)'", r)
        if pm:
            (demo if 'demo:true' in r else plain).add(pm.group(1))
    return demo, plain


def main():
    check = '--check' in sys.argv
    write = '--write' in sys.argv
    pages = [p for p in sorted(glob.glob(os.path.join(ROOT, '*.html')))
             if RND.search(os.path.basename(p))]
    bad = [os.path.basename(p) for p in pages if not SAYS.search(text(p))]
    print('R&D 화면 %d장 · 자기 상태를 말하는 것 %d장' % (len(pages), len(pages) - len(bad)))
    if bad:
        print('\n말 안 하는 화면 %d장' % len(bad))
        for n in bad:
            print('   ', n)
        print('\n한 줄이면 된다 — 무엇 위에 서 있는지, 어디까지 믿어도 되는지.')

    demos, noflag, oldhub, wrote = [], [], [], 0
    for p in pages:
        name = os.path.basename(p)
        src = open(p, encoding='utf-8').read()
        new = src
        flag = flag_for(name)
        if is_demo(src):
            demos.append(name)
            if flag not in new:
                if FLAG_RE.search(new):
                    new = FLAG_RE.sub(lambda m: flag, new, count=1)
                elif NAV_END.search(new):
                    new = NAV_END.sub(lambda m: m.group(1) + '\n' + flag, new, count=1)
        new = new.replace(OLD_HUB, NEW_HUB)
        if write and new != src:
            open(p, 'w', encoding='utf-8').write(new)
            wrote += 1
            src = new
        if is_demo(src) and flag not in src:
            noflag.append(name)
        if OLD_HUB in src:
            oldhub.append(name)
    stale = []
    for name, (newp, label) in SUPERSEDED.items():
        p = os.path.join(ROOT, name)
        if not os.path.exists(p):
            continue
        src = open(p, encoding='utf-8').read()
        flag = old_flag(newp, label)
        if flag not in src:
            if write:
                body = re.search(r'<body[^>]*>\n?', src)
                src2 = OLD_RE.sub('', src)
                body = re.search(r'<body[^>]*>\n?', src2)
                if body:
                    src2 = src2[:body.end()] + flag + src2[body.end():]
                    open(p, 'w', encoding='utf-8').write(src2)
                    wrote += 1
                    continue
            stale.append(name)
    for n in stale:
        print('   옛 판 표시 없음:', n)
    noflag += stale
    hub_demo, hub_plain = hub_demo_paths()
    unmarked = sorted(n for n in demos if n in hub_plain and n not in REAL_TOO)
    print('\n가짜 데이터로 도는 시안 %d장 · 띠 없는 것 %d장 · 옛 허브로 가는 R&D 화면 %d장 · '
          '허브 도구 칸에서 딱지 없이 걸린 시안 %d장'
          % (len(demos), len(noflag), len(oldhub), len(unmarked)))
    for n in noflag:
        print('   띠 없음:', n)
    for n in oldhub:
        print('   옛 허브(dashboard.html)로 간다:', n)
    for n in unmarked:
        print('   허브 도구 칸에 demo:true 없이 걸림:', n)
    if write:
        print('\n찍었다: %d장' % wrote)
    fail = bad or noflag or oldhub or unmarked
    if check:
        print('\n' + ('FAIL' if fail else 'PASS'))
        if noflag or oldhub:
            print('  고치기: python3 tools/page_honesty.py --write')
        return 1 if fail else 0
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except BrokenPipeError:
        os._exit(0)
