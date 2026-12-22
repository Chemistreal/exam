#!/usr/bin/env python3
"""강의(lec-*.html)마다 **확인 문제**를 붙인다 — 은행에 이미 있는 문항에서 골라서.

무엇을 하나
-----------
`tools/lecture_map.py` 의 표를 보고, `donghyung/` 에서 검수 표시(`verified`)가
붙은 문항 가운데 강의마다 **세 문항**을 골라 `lec-*.html` 안에 박아 넣는다.

⚠ `verified` 는 집필해 들일 때 붙는 표시다(tools/dh_absorb.py). 사람이 정답을
  가린 채 다시 푼 은행은 일부뿐이다 — 그래서 강의 끝의 출처 줄도 «사람이 확인한»
  이 아니라 «검수 표시가 붙은» 이라고 적는다(2026-12-10, 정답이 틀린 문항이
  077 확인 문제로 «정답 ①» 이 되어 나가고 있었다).

    python3 tools/lecture_quiz.py            # 넣는다(고쳐 쓴다)
    python3 tools/lecture_quiz.py --check    # 어긋나면 종료 코드 1

왜 파일 안에 박나 (바깥에서 안 받아 오나)
-----------------------------------------
이 저장소의 규칙이다 — **바깥 stylesheet·script 를 만나면 브라우저는 그리기를
멈추고 기다린다.** 글꼴 한 줄 때문에 첫 화면이 13초였던 일을 겪었다. 확인
문제도 마찬가지라, 받아 오지 않고 처음부터 글 안에 있게 한다. 세 문항이
2.4KB 남짓이라 20KB짜리 강의록에 얹어도 첫 그림이 안 늦는다. 덤으로
**오프라인에서도 열린다** — 서비스워커가 강의록을 통째로 들고 있으므로.

어떻게 고르나
-------------
  1. `lecture_map.matches()` 가 준 순위대로 (개념이 먼저, 지문이 나중)
  2. 같은 순위면 **출처를 돌아가며** 뽑는다 — 세 문항이 한 시험에서만 나오면
     그 시험을 본 학생에게는 셋 다 이미 푼 문제다
  3. 한 문항은 **최대 두 강의**까지만 쓴다. 안 그러면 종합 강의 열 개가
     같은 문항을 돌려 쓴다
  4. 뽑은 것은 **고정이다** — 같은 강의는 늘 같은 세 문항이다. 그래야
     선생님이 한 번 보고 «이건 아니다» 를 말할 수 있다

무엇을 안 하나
--------------
  · 문항을 **짓지 않는다.** 고르기만 한다
  · 정답을 처음부터 보여 주지 않는다. 학생이 고른 뒤에 펼친다
    (오답 노트가 이미 쓰는 규칙이다 — "먼저 스스로 풀게 하고")
  · 두 문항도 못 찾은 강의는 **비운다.** 억지로 채우면 «이 강의를 들으면
    이걸 풀 수 있다» 가 거짓이 된다

머리말을 사실대로 (2026-12-10)
------------------------------
머리말은 «방금 배운 것으로 풀 수 있는 3문항» 이었다. 그런데 개념 꼬리표로
고르다 보니 **본문이 가르치지 않은 말**(Ksp · 압축 인자 · 격자 에너지 · 반감기 …)
이 든 문항이 섞였다 — 084(pH 기초)의 세 문항이 다 Ka·완충 계산이었다.
문항을 빼면 DT 성적표가 «확인 문제에만 있는 개념» 으로 걸어 둔 자리(#q)가
비고 강의가 빈다. 그래서 **문항은 두고 말을 고친다.**

  · 문항마다 `TERMS` 의 낱말이 지문·보기에 있는데 **이 강의와 그 앞 강의들**의
    본문(확인 문제 덩이 밖)에 한 번도 없으면 «한 걸음 더 · 아직 안 나온 말: Ksp»
    딱지를 붙인다. 뒤 강의가 그 말을 가르치면 그 절로 가는 링크를 단다(→ 110).
    «앞» 은 가르치는 차례다 — 127·128 은 맨 앞, 126 은 005 뒤(목차 차례)
  · 딱지가 하나라도 있으면 머리말을 «이 강의에서 이어지는 N문항» 으로 바꾸고
    딱지의 뜻을 한 줄 적는다. 하나도 없을 때만 «방금 배운 것으로 풀 수 있는»
  · `--check` 는 딱지 목록을 «선생님이 볼 줄» 로 찍는다(빨간불이 아니다).
    본문에 그 내용을 더하면(예: 110·111 의 속도식·반감기 절) 딱지가 저절로 빠진다
"""

import glob
import html
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lecture_map import LECTURE_MAP, matches, area_of   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PER_LECTURE = 3          # 한 강의에 세 문항 — 강의 끝나고 실제로 풀 만한 양
MIN_LECTURE = 2          # 두 개도 못 채우면 아예 안 붙인다
MAX_REUSE = 2            # 한 문항이 설 수 있는 강의 수

# 본문에 없으면 «한 걸음 더» 로 표시할 낱말. (이름, [찾을 꼴 — 띄어쓰기를 지우고 맞춘다])
# 흔한 낱말(밀도·농도 …)은 넣지 않는다 — 본문에 거의 늘 있어 아무것도 못 가른다.
TERMS = [
    ('용해도곱', ['Ksp', '용해도곱']), ('Kp', ['Kp']), ('평형 상수', ['평형상수', 'Kc']),
    ('부분 압력', ['부분압력', '분압']), ('압축 인자', ['압축인자']),
    ('반데르발스 식', ['반데르발스', '판데르발스']), ('격자 에너지', ['격자에너지']),
    ('보른-하버 순환', ['보른-하버', '본-하버', '보른하버']), ('라울 법칙', ['라울']),
    ('헨더슨-하셀바흐', ['헨더슨']), ('완충', ['완충']), ('반당량점', ['반당량점', '반중화점']),
    ('Ka·Kb', ['Ka', 'Kb']), ('이온화도', ['이온화도']), ('반감기', ['반감기']),
    ('속도 상수', ['속도상수']), ('반응 차수', ['반응차수', '0차반응', '1차반응', '2차반응']),
    ('아레니우스', ['아레니우스']), ('패러데이', ['패러데이']), ('네른스트', ['네른스트']),
    ('환원 전위', ['환원전위', '표준전위']), ('핵융합', ['핵융합']),
    ('증기압 내림', ['증기압내림', '증기압력내림']), ('삼투압', ['삼투압']), ('몰랄 농도', ['몰랄']),
    ('단위 세포', ['단위세포', '단위격자']), ('시소형·T자형', ['시소', 'T자']),
    ('쌍극자 모멘트', ['쌍극자모멘트']), ('분자 오비탈', ['분자오비탈', '반결합성']),
    ('결합 차수', ['결합차수']), ('혼성 오비탈', ['혼성']), ('자유 에너지', ['자유에너지', 'ΔG']),
    ('엔트로피', ['엔트로피', 'ΔS']),
]


def _flat(t):
    return re.sub(r'\s+', '', html.unescape(t or ''))


# «다음 강(…)에서는 Ka·Kb 를 …» 같은 예고 문단은 가르친 것이 아니다 — 걷는다.
PREVIEW = re.compile(r'<p>(?:(?!</p>).)*다음 (?:강|영역)(?:(?!</p>).)*</p>'
                     r'|<!-- lec-nav:start.*?lec-nav:end -->', re.S)   # 끝 단추 줄의 강의 제목도 걷는다


def body_text(page_src):
    """강의 본문 — 확인 문제 덩이·예고 문단·script·style·태그를 걷고 띄어쓰기를 지운 글."""
    s = PREVIEW.sub(' ', strip_block(page_src))
    s = re.sub(r'<(script|style)\b[^>]*>.*?</\1>', ' ', s, flags=re.S)
    # 아래첨자는 밑줄로 남긴다 — 056 의 K<sub>b</sub>(끓는점 오름 상수)가 «Kb»(염기 이온화
    # 상수)로 읽혀 «Ka·Kb 를 배웠다» 가 되면 안 된다.
    s = re.sub(r'<sub>(.*?)</sub>', r'_\1', s, flags=re.S)
    s = re.sub(r'<[^>]+>', ' ', s)
    return _flat(s)


# 가르치는 차례(목차 차례). 번호는 뒤에 붙었지만 127·128 은 001 앞, 126 은 005 뒤다.
ORDER = {128: 0.1, 127: 0.2, 135: 0.3, 133: 1.5, 126: 5.5, 136: 10.5, 139: 25.5, 138: 27.5, 140: 33.5, 134: 33.9, 137: 65.5,
         132: 96.5, 129: 106.1, 130: 106.2, 131: 106.3}


def order(n):
    return ORDER.get(n, float(n))


SEC_RE = re.compile(r'<div class="sec" id="(s\d\d)">(.*?)(?=<div class="sec[ "]|<!-- 확인문제:시작|<footer)', re.S)


def sections(page_src):
    """[(sNN, 띄어쓰기 지운 글)] — 뒤 강의의 어느 절이 그 말을 가르치는지 찾을 때 쓴다."""
    s = PREVIEW.sub(' ', strip_block(page_src))
    out = []
    for m in SEC_RE.finditer(s):
        if '한 장' in re.sub(r'<[^>]+>', ' ', m.group(2)[:300]):
            continue          # «한 장 정리» 는 가르치는 절이 아니라 모으는 절이다
        t = re.sub(r'<(script|style)\b[^>]*>.*?</\1>', ' ', m.group(2), flags=re.S)
        t = re.sub(r'<sub>(.*?)</sub>', r'_\1', t, flags=re.S)
        out.append((m.group(1), _flat(re.sub(r'<[^>]+>', ' ', t))))
    return out


def beyond(q, known):
    """지문·보기에 있는데 이 강의·앞 강의 본문(known)에 없는 낱말 [(이름, 꼴들)]."""
    t = _flat(q.get('stem', '') + ' ' + ' '.join(q.get('choices') or []))
    return [(name, forms) for name, forms in TERMS
            if any(f in t for f in forms) and not any(f in known for f in forms)]


def where_taught(n, forms, secs, files):
    """n 뒤(가르치는 차례)에서 그 말을 처음 가르치는 강의의 절 → (번호, 'lec-….html#sNN')."""
    for m in sorted(secs, key=order):
        if order(m) <= order(n):
            continue
        for sid, txt in secs[m]:
            if any(f in txt for f in forms):
                return m, os.path.basename(files[m]) + '#' + sid
    return None


def far_html(items):
    """딱지 한 줄. 뒤 강의가 가르치면 그 절로 가는 링크."""
    bits = []
    for name, at in items:
        if at:
            bits.append(esc(name) + ' <a class="lq__go" href="' + esc(at[1]) + '">→ '
                        + f'{at[0]:03d}</a>')
        else:
            bits.append(esc(name))
    return ('<p class="lq__far" data-lq-far>한 걸음 더 · 아직 안 나온 말: '
            + ' · '.join(bits) + '</p>')


BEGIN = '<!-- 확인문제:시작 (tools/lecture_quiz.py 가 넣습니다. 손으로 고치지 마세요) -->'
END = '<!-- 확인문제:끝 -->'


def load_pool():
    """검수된 문항만 모은다. 순서는 파일 이름 · 문항 번호로 **고정**한다."""
    pool = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'donghyung', '*.json'))):
        if '_template' in f:
            continue
        with io.open(f, encoding='utf-8') as fh:
            d = json.load(fh)
        qs = d.get('questions') if isinstance(d, dict) and 'questions' in d else d
        if not isinstance(qs, dict):
            continue
        src = os.path.basename(f)[:-5]
        for k in sorted((x for x in qs if str(x).isdigit()), key=int):
            v = qs[k]
            if not isinstance(v, dict) or not v.get('verified'):
                continue
            if not (v.get('stem') and v.get('choices') and v.get('answer')):
                continue
            v = dict(v)
            v['_id'] = src + '#' + str(k)
            v['_src'] = src
            pool.append(v)
    return pool


def lecture_pages():
    """강의번호 → 파일 경로. **디스크에 있는 강의가 곧 목록이다.**

    예전에는 1~125 를 코드에 박아 두었다. 126강을 더하자 파일은 있는데 확인
    문제를 영영 못 받는 자리가 생겼다 — 번호의 끝은 파일이 정한다.
    """
    num = {}
    for p in sorted(glob.glob(os.path.join(ROOT, 'lec-*.html'))):
        m = re.match(r'lec-(\d{3})-', os.path.basename(p))
        if m:
            num[int(m.group(1))] = p
    return num


def choose(pool, lectures=None):
    """강의번호 → 뽑은 문항들. 붙이는 차례가 뒤에 오지 않게 **작은 강의부터** 준다.

    ⚠ 후보가 적은 강의부터 고른다. 큰 강의가 먼저 집어 가면 후보가 셋뿐인
      강의가 빈손이 된다 — 많이 가진 쪽이 나중에 고르는 것이 맞다.
    """
    if lectures is None:
        lectures = sorted(lecture_pages())
    cand = {}
    for n in lectures:
        hits = []
        for q in pool:
            r = matches(n, q)
            if r is not None:
                hits.append((r, q))
        hits.sort(key=lambda rq: (rq[0], rq[1]['_id']))
        cand[n] = hits

    used = {}
    out = {}
    for n in sorted(cand, key=lambda x: (len(cand[x]), x)):
        picked, seen_src = [], set()
        # 첫 바퀴 — 출처를 돌아가며(같은 시험에서 몰아 뽑지 않는다)
        for _r, q in cand[n]:
            if len(picked) >= PER_LECTURE:
                break
            if used.get(q['_id'], 0) >= MAX_REUSE or q['_src'] in seen_src:
                continue
            picked.append(q)
            seen_src.add(q['_src'])
        # 둘째 바퀴 — 그래도 모자라면 같은 출처도 받는다
        for _r, q in cand[n]:
            if len(picked) >= PER_LECTURE:
                break
            if used.get(q['_id'], 0) >= MAX_REUSE or q in picked:
                continue
            picked.append(q)
        if len(picked) >= MIN_LECTURE:
            for q in picked:
                used[q['_id']] = used.get(q['_id'], 0) + 1
            out[n] = picked
    return out, cand


def esc(s):
    return html.escape(str(s or ''), quote=True)


# ── 밑줄 기호를 아래첨자로 ─────────────────────────────────────────────
#  은행은 «K_f · ΔH_융해 · n_처음²» 처럼 밑줄로 적는다(글자만 오가는 자리라
#  그게 맞다). 강의 본문은 K<sub>f</sub> 로 적는데 확인 문제만 K_f 로 나오면
#  학생은 다른 기호로 안다(점검 lec-a-9). **문항은 그대로 두고 그릴 때만** 바꾼다.
#
#  확실한 꼴만 손댄다. 밑줄 앞이 기호(글자 · Δ · °)이고 뒤가
#    · 영어·숫자(A · rms · a1 · eff · NH₃ · 1/2), 또는
#    · 아래 KSUB 에 적힌 우리말(뒤에 «는·이므로» 같은 조사가 붙어도 된다)
#  일 때만이다. 모르는 꼴은 그대로 두고 tools/lec_content.py 가 빨간불로 알린다.
KSUB = ('아레니우스', '무촉매', '에탄올', '융해', '전이', '나중', '처음', '최종', '증발',
        '기화', '용해', '수화', '혼합', '전체', '촉매', '전지', '저온', '고온', '낮음',
        '높음', '사방', '단사', '광자', '도착', '출발', '용액', '용매', '용질', '외부',
        '물', '정', '역')
UNDER = re.compile(
    r'(?<=[A-Za-zΑ-ωūΔ°])_(1/2|x²−y²|V,m|(?:[A-Z][a-z]?[₀-₉]*)+(?![a-z])|'
    r'[a-z]{1,5}\d?(?![a-z])|\d(?!\d)|' + '|'.join(KSUB) + ')')


def subs(markup):
    """이미 이스케이프된 글에서 태그 밖의 밑줄 기호만 <sub> 로 바꾼다."""
    return ''.join(part if part.startswith('<') else UNDER.sub(r'<sub>\1</sub>', part)
                   for part in re.split(r'(<[^>]*>)', markup))


def block_html(n, picks, far=None):
    """확인 문제 한 덩이. 정답은 학생이 고른 뒤에 펼친다.

    ⚠ 옷(CSS)과 손(JS)을 **이 덩이 안에** 넣는다. `<head>` 에 넣었더니
      `tools/theme.py` 가 124장을 «옷이 안 맞는다» 고 잡았다 — 그 자가 옳다.
      머리는 그 자가 맡은 자리다. 본문 안의 `<style>` 은 HTML5 에서 성한
      것이고, 덩이를 지우면 옷도 같이 지워져 자국이 안 남는다.
    """
    # id="q" — 성적표가 «확인 문제» 로 바로 열 수 있는 닻. 본문 절의 id="sNN" 과
    # 같은 약속이고(tools/lec_anchor.py), 이 덩이는 여기서 다시 만들어지므로
    # 그쪽에서만 달면 다음 생성에서 사라진다. 두 자가 같은 바이트를 낸다.
    far = far or [[] for _ in picks]
    if any(far):
        lead = ('<p class="lq__lead">이 강의에서 이어지는 '
                f'{len(picks)}문항입니다. <b>한 걸음 더</b> 표시가 붙은 문항에는 아직 '
                '안 배운 말이 나와요 — 막히면 해설로 배우거나 표시된 강의를 먼저 보세요. '
                '답을 고르면 해설이 열립니다 — <b>먼저 스스로 고르고</b> 나서 보세요.</p>')
    else:
        lead = ('<p class="lq__lead">방금 배운 것으로 풀 수 있는 '
                f'{len(picks)}문항입니다. 답을 고르면 해설이 열립니다 — '
                '<b>먼저 스스로 고르고</b> 나서 보세요.</p>')
    parts = [BEGIN, CSS, JS,
             f'<div class="sec lq" id="q" data-lecture-quiz data-lq-n="{n:03d}">',
             '<div class="sec__h"><span class="sec__no">✓</span>'
             '<span class="sec__t">확인 문제</span></div>',
             lead]
    for i, q in enumerate(picks, 1):
        parts.append(f'<div class="lq__q" data-lq="{i}">')
        if far[i - 1]:
            parts.append(far_html(far[i - 1]))
        parts.append(f'<div class="lq__stem"><b>{i}.</b> '
                     + subs(esc(q['stem'])).replace('\n', '<br>') + '</div>')
        parts.append(f'<ol class="lq__opts" data-ans="{int(q["answer"])}">')
        for c in q['choices']:
            parts.append('<li><button type="button" class="lq__opt">'
                         + subs(esc(c)) + '</button></li>')
        parts.append('</ol>')
        why = q.get('explanationHtml') or ('<p>' + esc(q.get('explanation', '')) + '</p>')
        parts.append('<div class="lq__why" hidden>')
        parts.append('<div class="lq__ans">정답 <b>'
                     + '①②③④⑤'[int(q['answer']) - 1] + '</b></div>')
        parts.append(subs(why))
        if q.get('misconception'):
            parts.append('<div class="lq__miss"><b>자주 걸리는 자리</b> '
                         + subs(esc(q['misconception'])) + '</div>')
        parts.append('</div></div>')
    parts.append('<p class="lq__src">기출동형 은행에서 골랐습니다 '
                 f'(검수 표시가 붙은 {POOL_N:,}문항). '
                 '정답이 이상하면 선생님께 알려 주세요.</p>')
    parts.append('</div>')
    parts.append(END)
    return '\n'.join(parts)


CSS = """<style data-lq-css>
.lq__lead{font-size:14px;opacity:.85}
.lq__q{border:1px solid var(--line,#E8E4DA);border-radius:12px;padding:14px 16px;margin:12px 0}
.lq__stem{margin-bottom:10px;line-height:1.7}
.lq__opts{list-style:none;margin:0;padding:0;display:grid;gap:6px}
.lq__opts li{margin:0}
.lq__opt{display:block;width:100%;text-align:left;padding:9px 12px;font:inherit;line-height:1.55;
  border:1px solid var(--line,#E8E4DA);border-radius:9px;background:transparent;cursor:pointer}
.lq__opt:hover{border-color:var(--teal,#0E5A4C)}
.lq__opt:focus-visible{outline:2px solid var(--teal,#0E5A4C);outline-offset:2px}
.lq__opt.is-key{border-color:var(--teal,#0E5A4C);box-shadow:inset 3px 0 0 var(--teal,#0E5A4C)}
.lq__opt.is-miss{opacity:.55;text-decoration:line-through}
.lq__why{margin-top:11px;padding-top:11px;border-top:1px dashed var(--line,#E8E4DA);font-size:14px;line-height:1.75}
.lq__why p{white-space:pre-line}
.lq__ans{font-weight:700;margin-bottom:6px}
.lq__miss{margin-top:8px;font-size:13.5px;opacity:.88}
.lq__src{font-size:12.5px;opacity:.6;margin-top:10px}
.lq__mem{font-size:13px;margin:4px 0 8px;color:var(--teal,#0E5A4C);font-weight:600}
.lq__again{font:inherit;font-size:12.5px;margin-left:6px;padding:3px 10px;border:1px solid var(--teal,#0E5A4C);
  border-radius:999px;background:transparent;color:var(--teal,#0E5A4C);cursor:pointer}
@media print{.lq__mem{display:none}}
.lq__far{display:inline-block;margin:0 0 8px;padding:2px 9px;font-size:12px;font-weight:600;
  color:var(--brass-ink,#856738);background:#faf6e8;border:1px solid #e8ddb8;border-radius:999px}
.lq__go{color:var(--teal,#0E5A4C);font-weight:700;text-underline-offset:2px}
@media print{.lq__go{color:inherit;text-decoration:none}}
@media print{.lq__why{display:block!important}}
</style>"""

JS = """<script data-lq-js>
/* 고르면 그때 해설이 열린다. 처음부터 열어 두면 학생은 읽고 지나간다 —
   자기 판단을 한 번 걸고 넘어가야 «왜 하필 그걸 골랐는지» 를 짚을 수 있다.
   인쇄할 때는 CSS 가 해설을 펼친다(종이에는 누를 것이 없다).
   고른 답은 **이 기기에만** 남긴다(localStorage 'lq:번호' — 서버로 안 간다,
   docs/오십-개-답.md #19·#20). 다시 열면 «지난번 · 3문항 중 2개 맞음» 과
   «다시 풀기» 가 뜬다. 저장이 막힌 브라우저에서는 예전처럼 그 자리에서만 산다. */
(function () {
  function box() { return document.querySelector('[data-lecture-quiz]'); }
  function num() { var b = box(); return (b && b.getAttribute('data-lq-n')) || location.pathname; }
  /* 열쇠 이름을 글자 그대로 쓴다 — tools/store_ledger.py 가 이 칸을 세어 대장에 올린다. */
  function load() { try { return JSON.parse(localStorage.getItem('lq:' + num()) || '{}') || {}; } catch (e) { return {}; } }
  function save(o) { try { localStorage.setItem('lq:' + num(), JSON.stringify(o)); } catch (e) {} }
  function pick(q, b) {
    var ol = q.querySelector('.lq__opts');
    if (!ol || ol.dataset.done) return null;
    ol.dataset.done = '1';
    var k = Number(ol.dataset.ans), opts = ol.querySelectorAll('.lq__opt'), mine = 0;
    [].forEach.call(opts, function (o, i) {
      if (i + 1 === k) o.classList.add('is-key');
      else if (o === b) o.classList.add('is-miss');
      if (o === b) mine = i + 1;
    });
    var why = q.querySelector('.lq__why');
    if (why) why.hidden = false;
    return mine;
  }
  function summary() {
    var b = box(); if (!b) return;
    var got = load(), qs = b.querySelectorAll('.lq__q'), n = 0, ok = 0;
    [].forEach.call(qs, function (q) {
      var a = got[q.getAttribute('data-lq')];
      if (a) { n++; if (Number(a) === Number(q.querySelector('.lq__opts').dataset.ans)) ok++; }
    });
    var line = b.querySelector('.lq__mem');
    if (!n) { if (line) line.hidden = true; return; }
    if (!line) {
      line = document.createElement('p'); line.className = 'lq__mem';
      var t = document.createElement('span'), r = document.createElement('button');
      r.type = 'button'; r.className = 'lq__again'; r.textContent = '\ub2e4\uc2dc \ud480\uae30';   /* 다시 풀기 */
      r.addEventListener('click', function () {
        save({});
        [].forEach.call(b.querySelectorAll('.lq__q'), function (q) {
          var ol = q.querySelector('.lq__opts'); if (ol) delete ol.dataset.done;
          [].forEach.call(q.querySelectorAll('.lq__opt'), function (o) { o.classList.remove('is-key', 'is-miss'); });
          var w = q.querySelector('.lq__why'); if (w) w.hidden = true;
        });
        line.hidden = true;
      });
      line.appendChild(t); line.appendChild(r);
      var lead = b.querySelector('.lq__lead');
      if (lead && lead.parentNode) lead.parentNode.insertBefore(line, lead.nextSibling);
    }
    line.hidden = false;
    /* 이 기기에 남은 기록 · N문항 중 M개 맞음 */
    line.firstChild.textContent = '\uc774 \uae30\uae30\uc5d0 \ub0a8\uc740 \uae30\ub85d \u00b7 ' + qs.length +
      '\ubb38\ud56d \uc911 ' + n + '\uac1c \ud480\uc5c8\uace0 ' + ok + '\uac1c \ub9de\uc74c ';
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('.lq__opt');
    if (!b) return;
    var q = b.closest('.lq__q');
    if (!q) return;
    var mine = pick(q, b);
    if (mine) { var got = load(); got[q.getAttribute('data-lq')] = mine; save(got); summary(); }
  });
  function restore() {
    var b = box(); if (!b) return;
    var got = load();
    [].forEach.call(b.querySelectorAll('.lq__q'), function (q) {
      var a = Number(got[q.getAttribute('data-lq')] || 0);
      var o = a && q.querySelectorAll('.lq__opt')[a - 1];
      if (o) pick(q, o);
    });
    summary();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', restore);
  else restore();
})();
</script>"""


def strip_block(s):
    """덩이를 걷어낸다 — **앞뒤 빈 줄까지** 같이.

    ⚠ 처음에는 덩이만 지웠다. 그랬더니 넣을 때마다 빈 줄이 하나씩 늘어서
      **두 번 돌리면 결과가 달라졌다**(자가 124장을 «어긋난다» 고 잡았다 —
      옳은 말이었다). 넣는 자와 재는 자가 같은 글을 만들지 못하면 그 자는
      영영 빨간불이다. 앞뒤 줄바꿈을 먹고 한 줄로 되돌린다.
    """
    return re.sub(r'\n*' + re.escape(BEGIN) + r'.*?' + re.escape(END) + r'\n*',
                  '\n', s, flags=re.S)


def apply_to_page(path, block):
    with io.open(path, encoding='utf-8') as fh:
        s = fh.read()
    base = strip_block(s)
    if block is None:
        return base, base != s
    # 「직접 해보기(숙제)」 앞에 넣는다 — 확인 문제를 풀고 나서 숙제로 간다.
    hw = base.rfind('<div class="hw">')
    if hw < 0:
        hw = base.rfind('</body>')
    out = base[:hw] + block + '\n\n' + base[hw:]
    return out, out != s


POOL_N = 0   # 출처 줄에 적는 풀 크기 — main() 이 채운다


def main():
    global POOL_N
    check = '--check' in sys.argv
    pool = load_pool()
    POOL_N = len(pool)
    num = lecture_pages()
    picks, cand = choose(pool, sorted(num))

    srcs = {}
    for n in num:
        with io.open(num[n], encoding='utf-8') as fh:
            srcs[n] = fh.read()
    bodies = {n: body_text(srcs[n]) for n in num}
    secs = {n: sections(srcs[n]) for n in num}

    changed, missing, far = [], [], []
    for n in sorted(num):
        p = num[n]
        got = picks.get(n)
        if not got:
            missing.append(n)
        known = ''.join(bodies[m] for m in num if order(m) <= order(n))
        tags = []
        for i, q in enumerate(got or [], 1):
            items = [(name, where_taught(n, forms, secs, num)) for name, forms in beyond(q, known)]
            tags.append(items)
            if items:
                far.append(f'{n:03d}-{i} {q["_id"]}: ' + ' · '.join(
                    name + (f' (→ {at[1]})' if at else ' (가르치는 강의 없음)') for name, at in items))
        block = block_html(n, got, tags) if got else None
        out, diff = apply_to_page(p, block)
        if diff:
            changed.append(os.path.basename(p))
            if not check:
                with io.open(p, 'w', encoding='utf-8') as fh:
                    fh.write(out)

    have = len(num) - len(missing)
    print(f'확인 문제가 붙은 강의 {have}강 / {len(num)}강 · 쓴 문항 '
          f'{len({q["_id"] for v in picks.values() for q in v})}개')
    if missing:
        print(f'  비운 강의 {len(missing)}강 — 풀에 맞는 문항이 {MIN_LECTURE}개도 없다: '
              + ', '.join(f'{n:03d}' for n in missing))
    if far:
        lec = sorted({x[:3] for x in far})
        print(f'  «한 걸음 더» 딱지 {len(far)}문항 · {len(lec)}강 — 본문에 없는 말이 든 문항'
              ' (선생님이 볼 줄 · 빨간불 아님):')
        for x in far:
            print('    ' + x)
    if check:
        if changed:
            print(f'\n어긋난 강의 {len(changed)}장 — `python3 tools/lecture_quiz.py` 로 다시 넣으세요.')
            for c in changed[:10]:
                print('   ', c)
            return 1
        print('\n강의록의 확인 문제가 표와 맞습니다.')
        return 0
    print(f'\n고친 강의록 {len(changed)}장')
    return 0


if __name__ == '__main__':
    sys.exit(main())
