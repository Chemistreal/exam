#!/usr/bin/env python3
"""강의 끝에 **갈 곳**을 둔다 — 이전 강 · 다음 강 · 전체 목차 · (성적표에서 왔으면) 성적표.

왜 (2026-12-10 점검)
--------------------
강의 128편에 링크가 맨 위 «‹ 파이널로» 하나뿐이었다. 다 읽고 나면 갈 곳이 없고,
목차를 거쳐 들어온 학생은 돌아가기가 «파이널로»(잠긴 시험 목록)였다 — 목차의
강의 카드가 성적표 주소(?from=)를 넘기지 않았기 때문이다(lec_back.py 머리말의
바로 그 잠금 화면).

이 조각이 하는 일
-----------------
  ① 강의 끝(꼬리말 앞)에 «이전 강의 · 다음 강의 · 전체 목차» 단추를 둔다.
     차례는 **목차(lecture-index.html)의 카드 차례**다 — 127·128 은 001 앞,
     126 은 005 뒤. 번호 차례가 아니라 가르치는 차례다.
  ② 성적표에서 온 강의(?from=final.html#r=…)면, 이 장 안의 강의·목차 링크에
     같은 from 을 실어 보낸다. 받은 주소는 lec_back.py 와 **같은 규칙**으로만
     믿는다(같은 곳의 final.html 이고 #r= 이 있을 때). 그리고 «‹ 성적표로
     돌아가기» 단추를 맨 앞에 띄운다.
     DT 성적표(?from=dt)는 싣지 않는다 — DT 한 줄(«이 회차에서 틀린 개념입니다»)은
     그 강의에만 맞는 말이고, DT 강의는 새 탭이라 성적표 탭이 그대로 있다.
  ③ 이 기기에만 «읽음» 을 적는다(localStorage — 서버로 안 간다. 오십-개-답 #19·#20:
     보고가 되는 순간 숙제 검사가 된다). 열면 'lec:last' = 번호, 확인 문제(없으면
     이 단추 줄)가 화면에 들어오면 'lec:read:번호' = 시각. 목차가 이것으로 ✓ 와
     «이어 읽기» 를 그린다. 저장이 막힌 브라우저에서도 조용히 넘어간다.

    python3 tools/lec_nav.py            # 몇 장에 붙어 있는지
    python3 tools/lec_nav.py --write    # 붙이거나 갈아 끼운다(목차 차례가 바뀌어도)
    python3 tools/lec_nav.py --check    # 빠졌거나 차례가 낡았으면 빨간불
"""
import glob
import html
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEGIN = '<!-- lec-nav:start (tools/lec_nav.py 가 넣습니다. 손으로 고치지 마세요) -->'
END = '<!-- lec-nav:end -->'
OLD = re.compile(r'\n?' + re.escape(BEGIN) + r'.*?' + re.escape(END) + r'\n?', re.S)

CSS = '''<style data-lec-nav>
.lnav{display:grid;gap:8px;margin:22px 0 4px}
.lnav [hidden]{display:none!important}
.lnav__go{display:block;padding:11px 14px;border:1px solid var(--line,#E8E4DA);border-radius:10px;
  background:#fff;color:var(--ink,#23201b);text-decoration:none;font-size:14px;font-weight:600;line-height:1.45}
.lnav__go small{display:block;font-size:11.5px;font-weight:600;color:var(--muted,#6f6a5e)}
.lnav__go:hover{border-color:var(--teal,#0E5A4C)}
.lnav__rep,.lnav__toc{color:var(--teal,#0E5A4C)}
.lnav__rep{border-color:var(--teal,#0E5A4C)}
@media (min-width:620px){.lnav{grid-template-columns:1fr 1fr}.lnav__rep,.lnav__toc{grid-column:1/-1}}
@media print{.lnav{display:none!important}}
/* 줄 안에서 옆으로 구르는 식(.fm — 줄을 바꾸면 못 읽어서 일부러 nowrap, tests/narrow.js)은
   휴대폰에서 끝(답)이 가려져도 표시가 없었다. 넘치는 식에만 가장자리 그림자를 단다(아래 JS). */
.fm.fm--more{box-shadow:inset -14px 0 10px -10px rgba(35,32,27,.45)}
.fm.fm--less{box-shadow:inset 14px 0 10px -10px rgba(35,32,27,.45)}
.fm.fm--more.fm--less{box-shadow:inset -14px 0 10px -10px rgba(35,32,27,.45),inset 14px 0 10px -10px rgba(35,32,27,.45)}
/* 휴대폰에서 그림 상자 안쪽 여백을 줄여 그림(과 그 속 글씨)을 조금이라도 크게 */
@media (max-width:420px){.fig{padding:10px 4px}}
/* 본문의 강의 번호 링크(tools/lec_xref.py) — 글 색은 그대로, 밑줄로만 누를 수 있다고 알린다 */
.xr{color:inherit;font-weight:600;text-decoration:underline;text-decoration-color:var(--teal,#0E5A4C);
  text-decoration-thickness:1.5px;text-underline-offset:2px}
</style>'''

JS = r'''<script data-lec-nav>
/* 강의 끝의 단추 줄(tools/lec_nav.py 가 넣는다) — 성적표 주소를 이어 싣고, 이 기기에만 «읽음» 을 적는다. */
(function () {
  var nav = document.querySelector('[data-lec-nav]');
  if (!nav) return;
  var me = nav.getAttribute('data-lec-nav');
  function ok(raw) {            /* lec_back.py 와 같은 규칙 — 같은 곳의 성적표만 */
    if (!raw) return null;
    try {
      var u = new URL(raw, location.href);
      if (u.origin !== location.origin) return null;
      if (!/(^|\/)final\.html$/.test(u.pathname)) return null;
      if (!/[#&]r=/.test(u.hash)) return null;
      return u.href;
    } catch (e) { return null; }
  }
  var from = null;
  try { from = ok(new URL(location.href).searchParams.get('from')); } catch (e) {}
  if (from) {
    var links = document.querySelectorAll('main a[href^="lec-"], main a[href^="lecture-index.html"]');
    for (var i = 0; i < links.length; i++) {
      var h = links[i].getAttribute('href'), j = h.indexOf('#');
      var base = j < 0 ? h : h.slice(0, j), tail = j < 0 ? '' : h.slice(j);
      if (/[?&]from=/.test(base)) continue;
      links[i].setAttribute('href', base + (base.indexOf('?') < 0 ? '?' : '&') +
        'from=' + encodeURIComponent(from) + tail);
    }
    var rep = nav.querySelector('.lnav__rep');
    if (rep) { rep.setAttribute('href', from); rep.hidden = false; }
  }
  /* 넘치는 식에 «더 있다» 그림자 — 굴리면 따라 바뀐다 */
  function fm(e) {
    var over = e.scrollWidth > e.clientWidth + 1;
    e.classList.toggle('fm--more', over && e.scrollLeft + e.clientWidth < e.scrollWidth - 1);
    e.classList.toggle('fm--less', over && e.scrollLeft > 1);
  }
  function fms() { var a = document.querySelectorAll('main .fm'); for (var i = 0; i < a.length; i++) fm(a[i]); }
  fms();
  window.addEventListener('resize', fms);
  window.addEventListener('load', fms);
  document.addEventListener('scroll', function (e) {
    var t = e.target; if (t && t.classList && t.classList.contains('fm')) fm(t);
  }, true);
  /* 열쇠 이름을 글자 그대로 쓴다 — tools/store_ledger.py 가 이 칸을 세어 대장에 올린다. */
  try { localStorage.setItem('lec:last', me); } catch (e) {}
  var end = document.getElementById('q') || nav, done = false;
  function mark() {
    if (done) return;
    done = true;
    try { localStorage.setItem('lec:read:' + me, String(Date.now())); } catch (e) {}
  }
  if ('IntersectionObserver' in window) {
    var ob = new IntersectionObserver(function (es) {
      for (var k = 0; k < es.length; k++) if (es[k].isIntersecting) { mark(); ob.disconnect(); }
    });
    ob.observe(end);
  } else {
    window.addEventListener('scroll', function () {
      if (end.getBoundingClientRect().top < window.innerHeight) mark();
    }, { passive: true });
  }
})();
</script>'''


def lectures():
    """번호 → (파일, 제목)."""
    out = {}
    for p in sorted(glob.glob(os.path.join(ROOT, 'lec-*.html'))):
        m = re.match(r'lec-(\d{3})-', os.path.basename(p))
        if not m:
            continue
        s = io.open(p, encoding='utf-8').read()
        t = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
        out[m.group(1)] = (os.path.basename(p), html.unescape(re.sub(r'<[^>]+>', '', t.group(1))).strip()
                           if t else '')
    return out


def order():
    """목차의 카드 차례(가르치는 차례)."""
    idx = io.open(os.path.join(ROOT, 'lecture-index.html'), encoding='utf-8').read()
    seen, out = set(), []
    for f in re.findall(r'<a class="lec[^"]*" href="(lec-(\d{3})-[^"]+\.html)"', idx):
        if f[1] not in seen:
            seen.add(f[1])
            out.append(f[1])
    return out


def esc(s):
    return html.escape(s, quote=True)


def snippet(n, lecs, seq):
    i = seq.index(n) if n in seq else -1
    prev = seq[i - 1] if i > 0 else None
    nxt = seq[i + 1] if 0 <= i < len(seq) - 1 else None
    parts = [BEGIN, f'<nav class="lnav" data-lec-nav="{n}" aria-label="강의 이동">',
             '<a class="lnav__go lnav__rep" href="final.html" hidden>‹ 성적표로 돌아가기</a>']
    if prev:
        f, t = lecs[prev]
        parts.append(f'<a class="lnav__go" href="{esc(f)}" rel="prev"><small>‹ 이전 강의</small>{prev} {esc(t)}</a>')
    if nxt:
        f, t = lecs[nxt]
        parts.append(f'<a class="lnav__go" href="{esc(f)}" rel="next"><small>다음 강의 ›</small>{nxt} {esc(t)}</a>')
    parts.append('<a class="lnav__go lnav__toc" href="lecture-index.html">전체 목차 · 강의 찾기</a>')
    parts += ['</nav>', CSS, JS, END]
    return '\n'.join(parts)


def place(src, snip):
    """꼬리말 바로 앞에 넣는다(예전 조각은 걷고)."""
    base = OLD.sub('\n', src)
    i = base.find('<footer>')
    if i < 0:
        return None
    return base[:i].rstrip('\n') + '\n\n' + snip + '\n\n' + base[i:]


def main():
    write = '--write' in sys.argv[1:]
    check = '--check' in sys.argv[1:]
    lecs = lectures()
    seq = order()
    missing_idx = sorted(set(lecs) - set(seq))
    stale, nofoot = [], []
    for n, (f, _t) in sorted(lecs.items()):
        p = os.path.join(ROOT, f)
        s = io.open(p, encoding='utf-8').read()
        want = place(s, snippet(n, lecs, seq))
        if want is None:
            nofoot.append(f)
            continue
        if want != s:
            stale.append(f)
            if write:
                io.open(p, 'w', encoding='utf-8').write(want)
    print(f'강의 {len(lecs)}장 · 목차 차례 {len(seq)}장 · '
          + (f'고친 장 {len(stale)}' if write else f'맞지 않는 장 {len(stale)}')
          + (f' · 꼬리말 없음 {len(nofoot)}' if nofoot else ''))
    if missing_idx:
        print('  목차에 없는 강의(차례를 모른다): ' + ', '.join(missing_idx))
    if check:
        if stale or nofoot or missing_idx:
            for x in stale[:8]:
                print('  ✗ ' + x)
            print('\nFAIL 강의 끝 단추 줄이 빠졌거나 목차 차례와 다르다 — python3 tools/lec_nav.py --write')
            return 1
        print('\nPASS 강의마다 이전·다음·목차 단추가 목차 차례대로 있다')
    return 0


if __name__ == '__main__':
    sys.exit(main())
