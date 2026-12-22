# -*- coding: utf-8 -*-
"""apply_judgment — 조치 담당 에이전트가 돌려준 edits 를 ★배치 빌더 안의 문항 블록★ 에 붙인다

  쓰임:  python3 apply_judgment.py <워크플로 출력.json> [--write]

  왜 빌더에 붙이는가
    은행(master_bank.json)을 직접 고치면 빌더와 은행이 갈리고, 다음 조치 회차에 patch_batch 가
    ★내가 고친 자리를 되돌린다★. 그래서 고침은 언제나 빌더에 붙이고 patch_batch 로 옮긴다.

  왜 ★문항 블록 안에서만★ 바꾸는가
    같은 문면이 다른 문항에도 있을 수 있다. 블록은 `q('MID'` 부터 다음 `it.append(` 까지다.

  ★칸 이름을 옮기지 않는다★
    에이전트는 은행의 칸 이름(stem·choices·answer_proof·calc_check·solution·device)으로 적어 오지만,
    빌더에는 solution 이라는 칸이 없다 — lead·prose·wmap·diag 가 모여 solution 이 된다.
    그래서 ★칸을 보지 않고 블록 안의 문자열을 그대로 찾아 바꾼다★. 어느 칸이든 블록 안에 있다.

  ★두 번 돌려도 되게★
    before 가 없고 after 가 이미 있으면 '이미 고쳐져 있다' 로 넘긴다(회차가 겹칠 수 있다).
"""
import ast
import glob
import io
import json
import os
import re
import sys
import tokenize

HERE = os.path.dirname(os.path.abspath(__file__))


#  ★빌더의 문자열은 여러 줄로 접혀 있다★ — '…앞부분 '\n        '뒷부분…' 꼴이라 문장 하나가
#  이어진 문자열이 아니다. 그래서 글자 사이에 ★접힘★ 이 끼어도 찾도록 정규식을 만든다.
BREAK = r"(?:['\"]\s*\n\s*['\"])?"


def fold_re(text):
    return re.compile(BREAK.join(re.escape(ch) for ch in text))


#  ★해설의 오답 단평은 빌더에 그 꼴로 없다★ — '③ 선지문면: 되받이' 는 T.sol 이 wmap 에서
#  지어 내는 줄이다. 그래서 단평 꼴이 오면 ★되받이만★ 떼어 바꾼다.
#  ▸ 번호가 없는 꼴('자가진단: …' · '…본다: 손으로 할 일이야')도 같은 셈이다 — 번호를 뺀다.
LABEL = re.compile(r'^\s*(?:\[정답\]\s*)?[①②③④]\s*(?=\S)')
NOTE = re.compile(r'^\s*(?:[①②③④]\s*)?(?P<txt>.+?)\s*:\s*(?P<ret>.+?)\.?\s*$')


def bare(text):
    """★인용의 따옴표·번호·조사는 T.quote 가 렌더 때 채운다★ — 빌더에는 없을 수 있으니 뺀 꼴도 찾는다.
    (따옴표만 뺀 꼴, 번호만 뺀 꼴, 둘 다 뺀 꼴)"""
    q = re.sub(r"'([^'\n]+)'(?=라고 했)", r'\1', text)
    n = re.sub(r"[①②③④][은는] (?='[^'\n]+'라고 했)", '', text)
    nq = re.sub(r"'([^'\n]+)'(?=라고 했)", r'\1', n)
    return [t for t in dict.fromkeys((q, n, nq)) if t != text]


def smart_replace(seg, before, after):
    """붙였으면 (새 seg, True), 못 붙였으면 (seg, False)."""
    pairs = [(before, after)] + (list(zip(bare(before), bare(after)))
                                 if len(bare(before)) == len(bare(after)) else [])
    for bf, af in pairs:
        #  ★고친 말 안에 앞말이 들어 있으면(af 가 bf 를 품으면) 두 번 붙는다★ — 한 문항의 여러 칸에 같은
        #  고침이 오면 '비활성 기체처럼 비활성 기체처럼' 이 된다(M02474 · M02803). 이미 붙은 자리는 건너뛴다.
        done = [m.span() for m in fold_re(af).finditer(seg)] if bf in af else []
        free = [m for m in fold_re(bf).finditer(seg)
                if not any(x <= m.start() and m.end() <= y for x, y in done)]
        if free and any(m.group(0) == bf for m in free):
            for m in reversed(free):
                if m.group(0) == bf:
                    seg = seg[:m.start()] + af + seg[m.end():]
            return seg, True
        if free:                                       # 접힌 문자열
            m = free[0]
            return seg[:m.start()] + af + seg[m.end():], True
        if done:
            return seg, None
    if any(af in seg for _, af in pairs[1:]):
        return seg, None                               # 선지를 고칠 때 인용도 함께 바뀌었다
    #  ★해설의 '— ' 는 T.sol 이 붙이는 이음표다★ — 빌더의 prose 는 그 뒤부터 시작한다.
    for lead in ('— ', '-- ', '– '):
        if before.startswith(lead) and after.startswith(lead):
            seg2, ok2 = smart_replace(seg, before[len(lead):], after[len(lead):])
            if ok2 is not False:
                return seg2, ok2
    #  ★단평의 앞머리만 온 꼴★ — '② 선지문면:' 까지만 적혀 되받이가 없다(M02321). 번호와 쌍점을 떼고 본다.
    ha, hb = (LABEL.sub('', t).rstrip().rstrip(':').rstrip() for t in (before, after))
    if before.rstrip().endswith(':') and after.rstrip().endswith(':') and ha != hb:
        if fold_re(hb).search(seg):
            return seg, None                            # 선지를 고칠 때 함께 바뀌었다
        if fold_re(ha).search(seg):
            return smart_replace(seg, ha, hb)
    a, b = NOTE.match(before), NOTE.match(after)        # 오답 단평 → 되받이만
    if a and b:
        ra, rb = a.group('ret'), b.group('ret')
        if ra != rb and ra in seg:
            #  ★되받이는 짧아서 계산 줄·해설에도 같은 말이 있다★ — 모두 바꾸면 '③ 깨지는 때도 있다
            #  짝이 선다' 처럼 다른 문장이 조용히 망가진다(M03019). wmap 의 값 자리 하나만 바꾼다.
            hits = list(re.finditer(r'(?P<h>["\']\s*:\s*["\'])' + re.escape(ra) + r'(?=\.?["\'])', seg))
            if len(hits) == 1:
                m = hits[0]
                return seg[:m.end('h')] + rb + seg[m.end('h') + len(ra):], True
            if seg.count(ra) == 1:
                return seg.replace(ra, rb), True
            return seg, False                           # 어느 자리인지 모른다 — 손으로
        if rb in seg:
            return seg, None                            # 이미 고쳐져 있다
    #  ★앞선 선지 치환이 이미 인용을 바꿔 버린 자리★ — 그러면 남은 것은 되받이 한 마디다.
    #  '…라고 했어. ' 뒤의 꼬리만 떼어 바꾼다(규약 ⓖ의 그 자리다).
    for sep in ('라고 했어. ', '했어. ', '. '):
        pa, pb = before.rsplit(sep, 1), after.rsplit(sep, 1)
        if len(pa) == 2 and len(pb) == 2 and pa[1] != pb[1]:
            if seg.count(pa[1]) == 1:
                return seg.replace(pa[1], pb[1]), True
            if pa[1] in seg:
                return seg, False                       # 여러 자리다 — 손으로
            if pb[1] in seg:
                return seg, None
    return seg, False


#  ★칸이 분명한 고침은 그 칸 안에서만 바꾼다★ — 계산 줄의 '세기가 아니라' 를 고치다가 해설의 같은 말까지
#  바뀌어 문장이 겹쳤다(M02478). 은행의 칸 값과 글자가 똑같은 문자열 뭉치를 그 칸의 자리로 본다.
ONE = ('stem', 'answer_proof', 'calc_check', 'device', 'scenario', 'objective')


def groups(seg):
    """블록 안에서 이어 붙은 문자열 뭉치의 (시작, 끝, 값) — 차례는 고침 뒤에도 그대로다."""
    starts = [0]
    for ln in seg.split('\n'):
        starts.append(starts[-1] + len(ln) + 1)
    out, cur = [], None
    try:
        for t in tokenize.generate_tokens(io.StringIO(seg).readline):
            if t.type == tokenize.STRING:
                a, b = starts[t.start[0] - 1] + t.start[1], starts[t.end[0] - 1] + t.end[1]
                v = ast.literal_eval(t.string)
                cur = (cur[0], b, cur[2] + v) if cur else (a, b, v)
            elif t.type not in (tokenize.NL, tokenize.COMMENT, tokenize.NEWLINE):
                if cur:
                    out.append(cur)
                cur = None
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return out


def field_replace(seg, home, field, before, after):
    """home: {칸: 뭉치 차례}. 칸을 알면 그 뭉치만, 해설이면 다른 칸의 뭉치를 뺀 나머지만 고친다."""
    gs = groups(seg)
    if field in home and home[field] < len(gs):
        a, b, _ = gs[home[field]]
        new, ok = smart_replace(seg[a:b], before, after)
        if ok is not False:
            return seg[:a] + new + seg[b:], ok
    elif field == 'solution' and home:
        keep = sorted(gs[i][:2] for i in home.values() if i < len(gs))
        parts, p, seen = [], 0, False
        for a, b in keep + [(len(seg), len(seg))]:
            new, ok = smart_replace(seg[p:a], before, after)
            seen = seen or ok is True
            parts += [new if ok is True else seg[p:a], seg[a:b]]
            p = b
        if seen:
            return ''.join(parts), True
    return smart_replace(seg, before, after)


def block(src, mid):
    #  ★배치마다 문항을 부르는 꼴이 다르다★ — 뒤 테마는 `q('M…'`, T15 는 `T.mk('M…'` 다.
    #  둘을 다 보지 않으면 T15 의 조치가 '빌더를 찾지 못했다' 로 조용히 빠진다(세 건이 그랬다).
    for qt in ("'%s'" % mid, '"%s"' % mid):
        for pre in ('q(', 'mk('):
            k = src.find(pre + qt)
            if k >= 0:
                nxt = [x for x in (src.find('it.append(', k + 4), src.find('T.mk(', k + 4),
                                   src.find('return it', k)) if x > 0]
                return k, min(nxt) if nxt else len(src)
    return None


def find_owner(mid, cache={}):
    if not cache:
        for f in glob.glob(os.path.join(HERE, 'build_*.py')):
            s = io.open(f, encoding='utf-8').read()
            for tok in ("q('M", 'q("M', "mk('M", 'mk("M'):
                i = 0
                while True:
                    i = s.find(tok, i)
                    if i < 0:
                        break
                    #  ★토큰 길이만큼 밀어야 id 가 잡힌다★ — "q('M" 는 3, "mk('M" 는 4 다.
                    #  자리를 고정해 두면 mk 꼴에서 한 글자 밀려 캐시가 비고, 조치가 조용히 빠진다.
                    j = i + len(tok) - 1
                    cache.setdefault(s[j:j + 6], f)
                    i += 1
    return cache.get(mid)


def main():
    src = sys.argv[1]
    write = '--write' in sys.argv
    res = json.load(open(src, encoding='utf-8'))
    res = res.get('result', res)
    rows = [(x, 'judge') for x in res.get('judge', [])] + [(x, 'calc') for x in res.get('calc', [])]

    bank = json.load(io.open(os.path.join(HERE, 'master_bank.json'), encoding='utf-8'))
    bank = {i['id']: i for i in (bank if isinstance(bank, list) else bank['items'])}
    per_file, hit, skip, miss = {}, 0, 0, []
    for x, kind in rows:
        if x['verdict'] != '고친다' or not x['edits']:
            continue
        f = find_owner(x['id'])
        if not f:
            miss.append('%s — 빌더를 찾지 못했다' % x['id'])
            continue
        s = per_file.get(f) or io.open(f, encoding='utf-8').read()
        a, b = block(s, x['id'])
        seg = s[a:b]
        it = bank.get(x['id'], {})
        home = {}
        for i, (_, _, v) in enumerate(groups(seg)):
            for k in ONE:
                if k not in home and it.get(k) == v:
                    home[k] = i
        for e in x['edits']:
            before, after = e.get('before', ''), e.get('after', '')
            if not before or before == after:
                continue
            seg, ok = field_replace(seg, home, e.get('field'), before, after)
            if ok is True:
                hit += 1
            elif ok is None or (after and after in seg) or (
                    #  정답 라벨 '② …' 은 T.sol 이 선지에서 짓는다 — 선지가 고쳐졌으면 할 일이 없다
                    LABEL.match(after) and LABEL.sub('', after).strip() in seg):
                skip += 1
            else:
                miss.append('%s %s — 찾지 못했다: %s' % (x['id'], e.get('field'), before[:46]))
        per_file[f] = s[:a] + seg + s[b:]

    print('붙인 자리 %d · 이미 있던 자리 %d · 빗나감 %d · 파일 %d'
          % (hit, skip, len(miss), len(per_file)))
    for m in miss:
        print('  ❌', m)
    if write:
        for f, s in per_file.items():
            io.open(f, 'w', encoding='utf-8').write(s)
        print('✅ %d 파일에 썼다 — patch_batch 로 은행에 옮긴다' % len(per_file))
        print('   모듈:', ' '.join(sorted(os.path.basename(f)[:-3] for f in per_file)))
    else:
        print('※ 쓰지 않았다 — --write 를 붙일 것')
        print('   모듈:', ' '.join(sorted(os.path.basename(f)[:-3] for f in per_file)))


if __name__ == '__main__':
    main()
