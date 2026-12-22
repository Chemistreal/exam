#!/usr/bin/env python3
"""강의 본문이 다른 강의를 부르는 번호(«(045)», «039에서», «다음 강(047 부분압력)»)를
**누를 수 있는 링크**로 만든다.

왜 (2026-12-10 점검)
--------------------
본문은 다른 강의를 380번 넘게 부르는데 하나도 누를 수 없었다. 학생은 성적표가
가리킨 한 강만 연다 — «(035)» 를 보고 몰질량 강의를 찾아갈 길이 없었다.

무엇을 링크로 하나
------------------
  · 0 으로 시작하는 세 자리(001~099)로, 이 저장소에 그 강의가 있는 것
    — 본문에서 «045» 처럼 쓴 세 자리는 강의 번호뿐이다(값은 45 로 쓴다)
  · 100~149 는 값과 헷갈린다(100 mL · 100°C · 120°). 그래서 강의 번호로 쓰는 꼴만:
    괄호·가운뎃점·물결 안(«(104)», «(110·111)», «107~112») 이거나
    바로 뒤에 «에서·의·강·부터·까지» 가 붙은 것
  · 자기 자신은 링크하지 않는다
안 건드리는 곳: 확인 문제 덩이, 강의 끝 단추 줄, 이미 링크 안, 그림(SVG)·script·style,
머리·꼬리말.

성적표에서 온 학생이면 강의 끝 단추 줄의 조각(tools/lec_nav.py)이 이 링크에도
from 을 실어 돌아갈 길을 잇는다. 링크 모양(.xr)도 그 조각의 CSS 에 있다.

    python3 tools/lec_xref.py            # 몇 곳이 링크인지 / 안 된 곳
    python3 tools/lec_xref.py --write    # 링크로 만든다(이미 된 곳은 그대로)
    python3 tools/lec_xref.py --check    # 링크 안 된 번호가 남으면 빨간불
    python3 tools/lec_xref.py --list     # 바꿀 곳을 앞뒤 글과 함께 보여 준다(검토용)
"""
import glob
import html
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_BLOCKS = [
    re.compile(r'<!-- 확인문제:시작.*?확인문제:끝 -->', re.S),
    re.compile(r'<!-- lec-nav:start.*?lec-nav:end -->', re.S),
]
SKIP_TAGS = ('a', 'svg', 'script', 'style', 'title', 'h1')
TOKEN = re.compile(r'<!--.*?-->|<[^>]+>|[^<]+', re.S)

SMALL = re.compile(r'(?<![0-9A-Za-z.,×^/₀-₉⁰-⁹])(0\d\d)(?![0-9.,%°])')
BIG = re.compile(r'(?<![0-9A-Za-z.,×^/₀-₉⁰-⁹])(1[0-4]\d)(?![0-9.,%°])')
UNIT_AFTER = re.compile(r'^\s*(?:°|%|배|도\b|도 |m[LlgM]|g\b|kg|k[JP]|J\b|K\b|L\b|M\b|mmHg|atm|nm|pm|Pa|명|개|번|회|년|원|일|초|분|시간|×)')
BIG_AFTER = re.compile(r'^(?:\s?(?:에서|의 |의«|강|부터|까지|에 ))')


def lectures():
    out = {}
    for p in glob.glob(os.path.join(ROOT, 'lec-*.html')):
        m = re.match(r'lec-(\d{3})-', os.path.basename(p))
        if m:
            s = io.open(p, encoding='utf-8').read()
            t = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
            title = html.unescape(re.sub(r'<[^>]+>', '', t.group(1))).strip() if t else ''
            out[m.group(1)] = (os.path.basename(p), title)
    return out


def body_span(s):
    a = s.find('<main>')
    b = s.find('<footer>')
    return (a, b) if 0 <= a < b else (None, None)


def link(n, lecs):
    f, t = lecs[n]
    return (f'<a class="xr" href="{f}" title="{html.escape(n + " " + t, quote=True)}">{n}</a>')


def refs_in_text(text, me, lecs):
    """[(시작, 끝, 번호)] — 이 글 조각에서 링크할 번호."""
    out = []
    for m in SMALL.finditer(text):
        n = m.group(1)
        if n == me or n not in lecs or UNIT_AFTER.match(text[m.end():]):
            continue
        out.append((m.start(1), m.end(1), n))
    for m in BIG.finditer(text):
        n = m.group(1)
        if n == me or n not in lecs or UNIT_AFTER.match(text[m.end():]):
            continue
        before = text[:m.start(1)].rstrip(' ')
        after = text[m.end():]
        # 130~149 는 결합 길이(이중 결합 134 pm)와 겹친다 — «강» 이 붙은 것만(2026-12-22)
        if n >= '130' and not after.startswith('강'):
            continue
        in_list = before[-1:] in ('(', '·', '~') or (after[:1] in (')', '·', '~') and before[-1:] in ('(', '·', '~', ','))
        paren_word = before[-1:] == '(' and re.match(r'^ [가-힣]', after)
        if in_list or paren_word or BIG_AFTER.match(after) or re.match(r'^[)·~]', after) and '(' in before[-3:]:
            out.append((m.start(1), m.end(1), n))
    return sorted(out)


def process(s, me, lecs, collect=None):
    """본문 글 조각의 번호를 링크로. (새 글, 바꾼 수)"""
    a, b = body_span(s)
    if a is None:
        return s, 0
    body = s[a:b]
    # 건너뛸 덩이는 자리표로 바꿔 두었다가 되돌린다
    held = []

    def hold(m):
        held.append(m.group(0))
        return f'\x00{len(held) - 1}\x00'
    for rx in SKIP_BLOCKS:
        body = rx.sub(hold, body)
    out, depth, n = [], [], 0
    for tok in TOKEN.findall(body):
        if tok.startswith('<'):
            m = re.match(r'<(/?)([A-Za-z][A-Za-z0-9]*)', tok)
            if m and m.group(2).lower() in SKIP_TAGS and not tok.endswith('/>'):
                if m.group(1):
                    if depth and depth[-1] == m.group(2).lower():
                        depth.pop()
                else:
                    depth.append(m.group(2).lower())
            out.append(tok)
            continue
        if depth:
            out.append(tok)
            continue
        parts = re.split(r'(\x00\d+\x00)', tok)
        new = []
        for part in parts:
            if part.startswith('\x00'):
                new.append(part)
                continue
            last, buf = 0, []
            for i, j, num in refs_in_text(part, me, lecs):
                buf.append(part[last:i])
                buf.append(link(num, lecs))
                if collect is not None:
                    collect.append((me, num, part[max(0, i - 14):j + 8].replace('\n', ' ')))
                last = j
                n += 1
            buf.append(part[last:])
            new.append(''.join(buf))
        out.append(''.join(new))
    body = ''.join(out)
    body = re.sub(r'\x00(\d+)\x00', lambda m: held[int(m.group(1))], body)
    return s[:a] + body + s[b:], n


def main():
    write = '--write' in sys.argv[1:]
    check = '--check' in sys.argv[1:]
    show = '--list' in sys.argv[1:]
    lecs = lectures()
    todo, linked, pages = [], 0, 0
    for me, (f, _t) in sorted(lecs.items()):
        p = os.path.join(ROOT, f)
        s = io.open(p, encoding='utf-8').read()
        linked += len(re.findall(r'<a class="xr" ', s))
        found = []
        new, k = process(s, me, lecs, found)
        todo += found
        if k:
            pages += 1
            if write:
                io.open(p, 'w', encoding='utf-8').write(new)
    if show:
        for me, num, ctx in todo:
            print(f'{me} → {num}  …{ctx}…')
    if write:
        print(f'링크로 만든 번호 {len(todo)}곳 · {pages}장 (이미 링크였던 것 {linked}곳)')
        return 0
    print(f'강의 사이 링크 {linked}곳 · 아직 글자뿐인 번호 {len(todo)}곳')
    if check:
        if todo:
            for me, num, ctx in todo[:8]:
                print(f'  ✗ {me} → {num}  …{ctx}…')
            print('\nFAIL 누를 수 없는 강의 번호가 있다 — python3 tools/lec_xref.py --write')
            return 1
        print('\nPASS 본문이 부르는 강의 번호가 모두 링크다')
    return 0


if __name__ == '__main__':
    sys.exit(main())
