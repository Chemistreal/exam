#!/usr/bin/env python3
"""강의 목차(lecture-index.html)의 카드가 **강의 파일과 같은 말**을 하게 맞춘다.

목차는 손으로 짠 화면이다. 그런데 카드에 실리는 몇 가지는 강의 파일에서 와야 한다.
손으로 두면 강의를 고칠 때마다 갈라진다(2026-12-10: 그림을 더한 강의에 ◆ 가 없고,
머리의 «인라인 도해 65» 가 낡아 있었다).

  · data-min   읽는 데 걸리는 분(강의 머리의 «읽는 데 약 N분», lec_readtime.py 가 적는 값)
  · data-s     절 제목들 — 목차의 «강의 찾기» 가 제목 말고 절 제목으로도 찾게
               («르샤틀리에», «반감기», «ICE» 로 찾으면 그 절이 든 강의가 나온다)
  · ◆          강의에 그림(SVG)이 있으면
  · 머리 stat   «N강 · 16영역 · 인라인 도해 M» — M = 모든 강의의 <figure + .flow 수
                (docs/새-강의-126-128.md 의 정의 그대로)

카드의 **글자**(번호·제목·◆)는 그대로 둔다 — hub.html 이 이 목차를 읽어 강의
목록을 만들고(textContent), 분·✓ 표시는 CSS 가 그린다(글자에 섞이지 않게).

    python3 tools/lec_index.py            # 무엇이 어긋났는지
    python3 tools/lec_index.py --write    # 맞춘다
    python3 tools/lec_index.py --check    # 어긋나면 빨간불
"""
import glob
import html
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, 'lecture-index.html')
CARD = re.compile(r'<a class="lec"( [^>]*)?href="(lec-(\d{3})-[^"]+\.html)"[^>]*>'
                  r'<span class="n">(\d{3})</span><span class="t">([^<]*)</span>'
                  r'(<span class="sv">◆</span>)?</a>')
QUIZ = re.compile(r'<!-- 확인문제:시작.*?확인문제:끝 -->', re.S)
SKIP_SEC = re.compile(r'한 장|함정 정리|자주 틀리는')


def lecture_facts(path):
    s = io.open(path, encoding='utf-8').read()
    m = re.search(r'읽는 데 약 (\d+)분', s)
    body = QUIZ.sub('', s)
    secs = [html.unescape(re.sub(r'<[^>]+>', '', t)).strip()
            for t in re.findall(r'<span class="sec__t">(.*?)</span>', body)]
    secs = [t for t in secs if t and not SKIP_SEC.search(t)]
    return {
        'min': m.group(1) if m else '',
        's': ' · '.join(secs),
        'svg': '<svg' in body,
        'fig': body.count('<figure') + len(re.findall(r'class="flow"', body)),
    }


def esc(s):
    return html.escape(s, quote=True)


def build(idx):
    files = {os.path.basename(p): p for p in glob.glob(os.path.join(ROOT, 'lec-*.html'))}
    facts = {f: lecture_facts(p) for f, p in files.items()}

    def card(m):
        f = m.group(2)
        if f not in facts:
            return m.group(0)
        x = facts[f]
        attrs = (f' data-min="{x["min"]}"' if x['min'] else '') + (f' data-s="{esc(x["s"])}"' if x['s'] else '')
        return (f'<a class="lec" href="{f}"{attrs}><span class="n">{m.group(4)}</span>'
                f'<span class="t">{m.group(5)}</span>'
                + ('<span class="sv">◆</span>' if x['svg'] else '') + '</a>')

    out = CARD.sub(card, idx)
    nfig = sum(x['fig'] for x in facts.values())
    out = re.sub(r'(<div class="stat">)(\d+)강 · (\d+)영역 · 인라인 도해 \d+(</div>)',
                 lambda m: f'{m.group(1)}{len(files)}강 · {m.group(3)}영역 · 인라인 도해 {nfig}{m.group(4)}', out)
    return out, len(CARD.findall(idx)), len(files)


def main():
    write = '--write' in sys.argv[1:]
    check = '--check' in sys.argv[1:]
    idx = io.open(INDEX, encoding='utf-8').read()
    out, cards, nfiles = build(idx)
    diff = out != idx
    print(f'목차 카드 {cards}장 · 강의 파일 {nfiles}장 · '
          + ('맞춤' if not diff else ('고쳤다' if write else '어긋남')))
    if write and diff:
        io.open(INDEX, 'w', encoding='utf-8').write(out)
    if check:
        if diff or cards != nfiles:
            print('\nFAIL 목차 카드의 분·절 제목·◆·도해 수가 강의 파일과 다르다 — python3 tools/lec_index.py --write')
            return 1
        print('\nPASS 목차 카드가 강의 파일과 같은 말을 한다')
    return 0


if __name__ == '__main__':
    sys.exit(main())
