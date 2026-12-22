/* ============================================================
   강의를 보고 나면 **왔던 자리로** 돌아가는가 (브라우저 필요)
   ------------------------------------------------------------
   학생이 개념강의를 여는 길은 하나다 — 자기 성적표(`final.html#r=…`)의
   '오답 개념 클리닉'. 그런데 강의 페이지의 돌아가는 단추는 `final.html` 로
   박혀 있었다. 그래서 이렇게 됐다.

       성적표 → 개념강의 → '파이널로' → **시험 목록**
                                        → 코드를 모르니 잠금 화면에 갇힌다

   학생은 자기 성적표로 돌아가려 했을 뿐인데 갈 수가 없다. 주소를 손으로 칠
   수도 없다(성적표 주소에는 답안이 통째로 실려 있다).

   여기서 지키는 것:
   - 성적표에서 강의로 나가는 링크에 **돌아올 자리가 실린다**(?from=)
   - 돌아올 자리를 실어도 **절(#s03 · 해설지 #q13)이 떨어지지 않는다**
   - 그 강의에서 돌아가는 단추가 **성적표를 가리킨다**('‹ 성적표로')
   - 목록에서 연 강의는 예전 그대로 목록으로 간다(선생님 쪽 흐름을 안 바꾼다)
   - **남이 심어 둔 주소로는 안 나간다** — 같은 곳의 성적표만 받는다
   - 시험 목록은 여전히 코드를 묻는다(0000) · 성적표는 안 묻는다
   - 성적표 → 목차 → 강의 두 걸음에도 돌아가기가 성적표다(목차 카드가 from 을 싣는다),
     강의 끝 단추 줄(이전·다음·목차)도 from 을 싣고, 읽음은 이 기기에만 남는다

   실행 (먼저 저장소 루트에서 `python3 -m http.server 8931`):
       PLAYWRIGHT_MODULE=<경로> CHROMIUM_PATH=<경로> node tests/lec-back.js
   ============================================================ */
'use strict';
require('./_watchdog.js')(180);
const seal = require('./_seal.js');
const noSheet = require('./_nosheet.js');
const PLAYWRIGHT = process.env.PLAYWRIGHT_MODULE || 'playwright';
const CHROMIUM = process.env.CHROMIUM_PATH || undefined;
const PORT = Number(process.env.PORT || 8931);
const BASE = `http://localhost:${PORT}/`;
/* 답안이 전부 0(= 다 틀림)이라 오답 개념 클리닉이 반드시 뜬다 —
   강의 링크가 없으면 검사할 것이 없다. */
const REPORT = 'final.html#r=jmchc-6.0';

let chromium;
try { ({ chromium } = require(PLAYWRIGHT)); }
catch (e) {
  if (process.env.REQUIRE_BROWSER) {
    console.log('실패: playwright 를 찾지 못했다 (REQUIRE_BROWSER 가 켜져 있다)');
    process.exit(1);
  }
  console.log('건너뜀: playwright 를 찾지 못했다'); process.exit(0);
}

let fail = 0;
const chk = (n, got, want) => {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  console.log((ok ? '  PASS  ' : '  FAIL  ') + n +
    (ok ? '' : `  → ${JSON.stringify(got)} (기대 ${JSON.stringify(want)})`));
  if (!ok) fail++;
};

(async () => {
  const browser = seal(await chromium.launch({ executablePath: CHROMIUM, args: ['--no-sandbox'] }));
  /* ⚠ **시트를 막고 시작한다.** 안 막으면 검사가 학원의 진짜 시트를 읽고,
     채점하는 검사는 **거기에 줄을 쓴다.** 2026-08-12 에 실제로 그랬다 —
     이 검사가 판을 돌 때마다 «무응답점검·분류점검·자료링크점검» 같은 이름이
     선생님 시트에 쌓이고 있었다(POST 를 세어서 확인했다).
     `tests/_nosheet.js` 머리말이 처음부터 이르던 일이다. */
  await noSheet(browser);
  const page = await browser.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(e.message));

  console.log('── 성적표에서 강의로 ──');
  await page.goto(BASE + REPORT, { waitUntil: 'networkidle' });
  await page.waitForFunction(() => !!document.getElementById('repPDF'));

  chk('성적표는 코드를 묻지 않는다',
    await page.evaluate(() => !!document.getElementById('gate')), false);

  /* 클릭을 가로채 주소만 본다 — 새 탭을 진짜로 열 필요가 없다. */
  const link = await page.evaluate(() => {
    const as = [...document.querySelectorAll('a[href^="lec-"]')];
    const a = as.find(x => /#s\d\d$/.test(x.getAttribute('href'))) || as[0];
    if (!a) return null;
    const before = a.getAttribute('href');
    a.addEventListener('click', e => e.preventDefault(), { once: true });
    a.click();
    return { before: before, after: a.getAttribute('href'), hash: location.hash };
  });
  chk('성적표에 개념강의 링크가 있다', !!link, true);
  if (!link) { console.log('\nFAIL 1건'); await browser.close(); process.exit(1); }
  chk('돌아올 자리가 실렸다', /\?from=/.test(link.after), true);
  chk('실린 것이 이 성적표다',
    decodeURIComponent((/\?from=([^&]*)/.exec(link.after) || [])[1] || '').indexOf(link.hash) > 0,
    true);
  /* 2026-12-22 부터 강의 주소에 절(#s03)이 붙는다. `?from=` 은 절 **앞**에 끼어야 한다 —
     뒤에 붙으면 브라우저가 그것까지 닻 이름으로 읽는다. */
  chk('강의 주소 자체는 그대로다', link.after.split('?')[0], link.before.split('#')[0]);
  chk('절까지 가는 링크다', /#s\d\d$/.test(link.before), true);
  chk('돌아올 자리를 실어도 절이 남는다', link.after.split('#').pop(), link.before.split('#').pop());
  const sol = await page.evaluate(() => {
    const a = document.createElement('a');
    a.href = 'sol-final-jmchc-6.html#q13';
    document.body.appendChild(a);
    a.addEventListener('click', e => e.preventDefault(), { once: true });
    a.click();
    const h = a.getAttribute('href'); a.remove(); return h;
  });
  chk('해설지로 가는 문도 문항 자리(#q13)를 잃지 않는다', /^sol-final-jmchc-6\.html\?from=[^#]+#q13$/.test(sol), true);

  console.log('\n── 그 강의에서 돌아가기 ──');
  await page.goto(BASE + link.after, { waitUntil: 'load' });
  const top = await page.evaluate(() => {
    const s = document.querySelector(location.hash);
    return s ? Math.round(s.getBoundingClientRect().top) : null;
  });
  chk('열면 그 절이 화면 맨 위에 와 있다', top !== null && top >= 0 && top < 60, true);
  const back = await page.evaluate(() => {
    const a = document.querySelector('a.back');
    return a ? { href: a.href, text: a.textContent.trim() } : null;
  });
  chk('돌아가는 단추가 있다', !!back, true);
  chk('성적표를 가리킨다', /final\.html#r=/.test(back.href), true);
  chk('성적표라고 적혀 있다', back.text, '‹ 성적표로');

  /* 진짜로 눌러 본다 — 주소만 맞고 화면이 안 뜨면 고친 것이 아니다. */
  await Promise.all([page.waitForURL(/final\.html/), page.click('a.back')]);
  /* 성적표든 잠긴 목록이든 화면이 선 뒤에 본다 — 어느 쪽이 뜨는지가 검사할 것이다. */
  await page.waitForFunction(() => !!(document.getElementById('repPDF') || document.getElementById('gate')));
  chk('눌렀더니 성적표가 떴다',
    await page.evaluate(() => !!document.getElementById('repPDF')), true);
  chk('목록으로 안 갔다',
    await page.evaluate(() => !!document.getElementById('gate')), false);

  console.log('\n── 목록에서 연 강의는 그대로 ──');
  await page.goto(BASE + 'lec-015-electronegativity.html', { waitUntil: 'load' });
  const plain = await page.evaluate(() => {
    const a = document.querySelector('a.back');
    return { href: a.getAttribute('href'), text: a.textContent.trim() };
  });
  chk('예전처럼 파이널로 간다', plain.href, 'final.html');
  chk('파이널로라고 적혀 있다', plain.text, '‹ 파이널로');

  console.log('\n── 남이 심어 둔 주소로는 안 나간다 ──');
  const bad = [
    'https://example.com/final.html#r=x',      // 다른 곳
    'final.html',                              // 성적표가 아니다(목록)
    'hub.html#r=x',                            // 다른 화면
    'javascript:alert(1)',                     // 아예 주소가 아니다
  ];
  for (const b of bad) {
    await page.goto(BASE + 'lec-015-electronegativity.html?from=' + encodeURIComponent(b),
                    { waitUntil: 'load' });
    chk('안 받는다 · ' + b.slice(0, 28),
      await page.evaluate(() => document.querySelector('a.back').getAttribute('href')),
      'final.html');
  }

  /* ── 목차를 거쳐 강의로 (2026-12-10 점검) ───────────────────────────
     성적표 → 목차 → 강의 → «돌아가기» 가 잠긴 시험 목록이었다. 목차 카드가
     from 을 안 넘겼기 때문이다. 두 걸음을 걷고, 강의 끝 단추 줄과 이웃 강의
     링크도 같은 from 을 싣는지 본다. 읽음 표시는 이 기기에만 남고 목차가 읽는다. */
  console.log('\n── 성적표 → 목차 → 강의 → 돌아가기 ──');
  const reportUrl = BASE + REPORT;
  await page.goto(BASE + 'lecture-index.html?from=' + encodeURIComponent(reportUrl),
                  { waitUntil: 'load' });
  const card = await page.evaluate(() => {
    const a = document.querySelector('a.lec[href^="lec-045-"]');
    return a ? a.getAttribute('href') : '';
  });
  chk('목차 카드가 돌아올 자리를 싣는다', /\?from=/.test(card) &&
    decodeURIComponent(card.split('from=')[1] || '') === reportUrl, true);
  await page.goto(BASE + card, { waitUntil: 'load' });
  const two = await page.evaluate(() => {
    const a = document.querySelector('a.back');
    const rep = document.querySelector('.lnav__rep');
    const nxt = document.querySelector('.lnav a[rel="next"]');
    const toc = document.querySelector('.lnav__toc');
    return { back: a.href, text: a.textContent.trim(),
             rep: rep && !rep.hidden ? rep.href : '', next: nxt ? nxt.getAttribute('href') : '',
             toc: toc ? toc.getAttribute('href') : '' };
  });
  chk('두 걸음 뒤에도 돌아가기가 성적표다', two.back === reportUrl && two.text === '‹ 성적표로', true);
  chk('강의 끝에 «성적표로 돌아가기» 가 뜬다', two.rep, reportUrl);
  chk('다음 강 링크도 from 을 싣는다', /^lec-046-[^?]+\?from=/.test(two.next), true);
  chk('목차 링크도 from 을 싣는다', /^lecture-index\.html\?from=/.test(two.toc), true);
  /* 본문의 강의 번호(«(044)») 도 누를 수 있고, 눌러 간 강의에서도 돌아가기가 성적표다. */
  const xr = await page.evaluate(() => {
    const a = document.querySelector('main a.xr');
    return a ? a.getAttribute('href') : '';
  });
  chk('본문의 강의 번호가 링크이고 from 을 싣는다', /^lec-\d{3}-[^?]+\?from=/.test(xr), true);
  await page.evaluate(() => document.getElementById('q').scrollIntoView());
  await page.waitForTimeout(300);
  const store = await page.evaluate(() => ({ last: localStorage.getItem('lec:last'),
                                            read: !!localStorage.getItem('lec:read:045') }));
  chk('이 기기에 «마지막으로 연 강의» 와 «읽음» 이 남는다', store, { last: '045', read: true });
  await page.goto(BASE + 'lecture-index.html', { waitUntil: 'load' });
  const idx = await page.evaluate(() => {
    const a = document.querySelector('a.lec[href^="lec-045-"]');
    const r = document.getElementById('lecResume');
    return { read: a.classList.contains('is-read'), resume: r && !r.hidden ? r.textContent : '',
             hrefPlain: a.getAttribute('href') };
  });
  chk('목차 카드에 읽음 표시', idx.read, true);
  chk('목차 맨 위에 «이어 읽기 045»', /이어 읽기\s*045/.test(idx.resume), true);
  chk('from 없이 연 목차는 카드 주소를 그대로 둔다', idx.hrefPlain, 'lec-045-boyle-charles.html');
  await page.fill('#lecq', '반감기');
  await page.waitForTimeout(100);
  const hit = await page.evaluate(() => [].filter.call(document.querySelectorAll('a.lec'), a => !a.hidden)
    .map(a => a.querySelector('.n').textContent));
  chk('«반감기» 로 찾으면 010·111 이 나온다', hit.includes('010') && hit.includes('111') && hit.length < 20, true);
  await page.fill('#lecq', '');

  console.log('\n── 시험 목록은 코드를 묻는다 ──');
  const ctx2 = await browser.newContext();          // 열쇠를 안 가진 브라우저
  const p2 = await ctx2.newPage();
  await p2.goto(BASE + 'final.html', { waitUntil: 'networkidle' });
  await p2.waitForTimeout(600);
  chk('목록은 잠겨 있다', await p2.evaluate(() => !!document.getElementById('gate')), true);
  await p2.fill('#gateIn', '0000');
  await p2.click('#gateGo');
  await p2.waitForTimeout(500);
  chk('0000 이면 열린다', await p2.evaluate(() => !!document.getElementById('gate')), false);
  await ctx2.close();

  chk('자바스크립트 오류 없음', errs, []);
  await browser.close();
  console.log(fail ? `\nFAIL ${fail}건` : '\nPASS');
  process.exit(fail ? 1 : 0);
})();
