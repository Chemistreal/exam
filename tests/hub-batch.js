/* ============================================================
   창구를 몇 번 두드리나 — 셀 수 있게 못 박는다
   ------------------------------------------------------------
   앱스크립트는 실행을 **한 줄로 세운다.** 다섯 개를 동시에 보내도 저쪽에서는
   차례로 하나씩 돈다 — 앞엣것이 끝나야 뒤엣것이 시작한다. 그래서 '몇 번
   부르나' 가 곧 '얼마나 기다리나' 다.

   실제 브라우저로 재어 보니 셸을 여는 것만으로 **DT 창구를 여덟 번** 불렀다.

       names · pending · absentees · passed · cohortmis   (다섯이 한꺼번에)
       sentlog → snoozelog → views                        (앞엣것이 와야 다음)

   뒤의 셋은 폭포였다. 창구 하나에 한 번씩 실행이 도니 한꺼번에 보내면 줄만
   길어진다고 보고 일부러 차례로 걸어 뒀는데, 묶음 창구가 생긴 지금은 반대다.

   고친 뒤: **두 번**(급한 것 한 묶음 · 꾸미는 것 한 묶음).

   여기서 지키는 것:
   - 첫 화면에서 DT 창구를 세 번 넘게 두드리지 않는다
   - 묶음이 실제로 묶여 나간다(want 에 이름이 여럿)
   - 묶음으로 받은 것이 낱개로 받은 것과 **같은 자리에 들어간다**
   - 묶음 창구가 없는 옛 배포에서도 화면이 산다 (하나씩 다시 묻는다)
   - 그때도 화면의 숫자는 같다 — 느려질 뿐 안 깨진다

   [2026-12-22 · 점검 exam-hub-8] 셸이 fetch 로 먼저 묻게 되면서 더 지키는 것:
   - 콜백을 무시하고 순수 JSON 만 주는 배포도 읽힌다(한 해 동안 고장이던 그 배포다)
   - 다른 출처의 글을 못 읽게 하는 창구(CORS)는 JSONP 로 되돌아가 읽는다
   - 막힌 까닭을 «느림 · 한도 초과 · 권한 없음» 으로 가른다
   - 묶음이 통째로 막혔을 때 낱개로 다섯 번 되묻지 않는다
   - 묶음은 갈래 수만큼 더 기다린다
   - 늦게 온 대답도 화면에 담긴다
   - 물러서는 동안에는 «다시 부르기» 로만 묻는다

   ⚠ 이 검사는 진짜 시트를 부르지 않는다. 앱스크립트로 가는 길을 전부
     가로채고 흉내 낸 답만 준다.

   실행:
       node tests/hub-batch.js
   ============================================================ */
'use strict';
require('./_watchdog.js')(240);
const seal = require('./_seal.js');
const noSheet = require('./_nosheet.js');
/* 포트를 그 자리에서 받고, 서버가 **대답할 때까지** 기다린다.
   고정 포트를 박아 두면 검사 두 벌이 겹칠 때 뒤엣것이 빈 화면을 보고
   "그게 화면에 없다" 고 말한다 — tests/_serve.js 머리말. */
const { serve } = require('./_serve.js');
const path = require('path');

const PLAYWRIGHT = process.env.PLAYWRIGHT_MODULE || 'playwright';
const CHROMIUM = process.env.CHROMIUM_PATH || undefined;
/* 번호를 안 박는다(0 이면 빈 포트를 받는다). `PORT` 를 준 자리는 그대로 쓴다.
   **서버를 띄운 뒤 실제로 받은 번호로 채운다** — 아래 `serve()` 바로 다음. */
let PORT = Number(process.env.PORT || 0);
const ROOT = path.join(__dirname, '..');
/* DT 창구의 배포 주소. KMChC 도 'names' 를 쓰므로 앱을 가려 세지 않으면
   이 검사가 무엇을 세는지 모르게 된다. */
const DT_EP = 'AKfycbzvFaPXgEgCBQ8HowtP8tPTtdiIVFtmZSUf0KFXUOVOh3ektrFMkz4KSR4I52LDBzB8rw';
/* 학습진단(KMChC) 창구. */
const KM_EP = 'AKfycbxdD_pKlNZaHyce2mUsDcmTspMW4uh--wOr3MggvDABEDs7n64re6DLYEVOlh8ANE9-';

let fail = 0;
const chk = (n, got, want) => {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  console.log((ok ? '  PASS  ' : '  FAIL  ') + n +
    (ok ? '' : `  → ${JSON.stringify(got)} (기대 ${JSON.stringify(want)})`));
  if (!ok) fail++;
};

let chromium;
try { ({ chromium } = require(PLAYWRIGHT)); }
catch (e) {
  if (process.env.REQUIRE_BROWSER) {
    console.log('실패: playwright 를 찾지 못했다 (REQUIRE_BROWSER 가 켜져 있다)');
    process.exit(1);
  }
  console.log('건너뜀: playwright 를 찾지 못했다'); process.exit(0);
}

/* 창구 하나가 주는 답. 묶음이든 낱개든 **같은 것**을 준다 — 그래야 둘을
   견줄 수 있다. 숫자는 화면에 그대로 뜨는 것들이라 자리를 확인할 수 있다. */
function partOf(action) {
  switch (action) {
    case 'names': return { ok: true, classes: [
      { label: '화학1 토1:30', course: 'ch1', students: [
        { name: '김마루', school: '휘문중', year: '2' },
        { name: '최나래', school: '역삼중', year: '2' } ] } ] };
    case 'pending': return { ok: true, pending: { activeDays: 14, generatedAt: 'T', stale: [], active: [
      { studentKey: 's1', name: '최나래', school: '역삼중', year: '2', course: 'ch1', round: 12,
        lastAttempt: '정시', nextNeeded: '재시', score: 68, days: 9, lastDate: '6/17',
        reportLink: 'https://x/report.html?student=a', active: true } ] } };
    case 'absentees': return { ok: true, absentees: { generatedAt: 'T', classes: [
      { label: '화학1 토1:30', course: 'ch1', round: 12, total: 8, present: 6,
        absent: ['김도윤', '김마루'] } ] } };
    case 'passed': return { ok: true, passed: { days: 14, generatedAt: 'T', passed: [] } };
    case 'cohortmis': return { ok: true, rows: [] };
    case 'sentlog': return { ok: true, sent: [] };
    case 'snoozelog': return { ok: true, snoozed: [] };
    case 'views': return { ok: true, views: [] };
    default: return { ok: true };
  }
}

/* 진짜 창구처럼 답한다 — 콜백 이름이 있으면 그 이름으로 감싸고, 없으면 순수
   JSON 이다. 셸은 fetch 로 먼저 묻으므로 보통은 이름이 없다. */
function answer(cb, body) {
  const json = JSON.stringify(body);
  return { status: 200, contentType: cb ? 'text/javascript' : 'application/json',
           body: cb ? cb + '(' + json + ');' : json };
}
const bundleOf = want => {
  const parts = {};
  String(want || '').split(',').filter(Boolean).forEach(a => { parts[a] = partOf(a); });
  return { ok: true, bundle: true, parts: parts, n: Object.keys(parts).length };
};

/* 창구가 말썽인 날. `dt(q, route)` 가 DT 로 온 물음에 답한다 — 돌려주는 것이
   없으면 그 물음은 매달아 둔다. 시계는 가짜라 12초·1분을 실제로 기다리지 않는다. */
async function trouble(browser, dt, act, opt) {
  const ctx = await browser.newContext({ viewport: { width: 1200, height: 900 },
                                         serviceWorkers: 'block' });
  const p = await ctx.newPage();
  const errs = [];
  p.on('pageerror', e => errs.push(String(e)));
  await p.clock.install();
  await p.addInitScript(store => {
    try {
      localStorage.setItem('chemistreal:gate', String(Date.now()));
      Object.keys(store).forEach(k => { if (localStorage.getItem(k) == null) localStorage.setItem(k, store[k]); });
    } catch (e) {}
  }, (opt && opt.store) || {});
  await p.route('**/DT/**', route => route.fulfill({
    status: 200, contentType: 'text/html; charset=utf-8', body: '<!doctype html><meta charset="utf-8">' }));
  const hits = [];
  await p.route('**/macros/s/**', route => {
    const u = new URL(route.request().url());
    const q = { cb: u.searchParams.get('callback'), action: u.searchParams.get('action') || '',
                want: u.searchParams.get('want') || '', token: u.searchParams.get('token') };
    if (opt && opt.km && u.pathname.includes(KM_EP)) return opt.km(q, route);
    if (!u.pathname.includes(DT_EP)) return route.fulfill(answer(q.cb, { ok: true, students: [], rows: [] }));
    hits.push(q);
    return dt(q, route, hits.length);
  });
  await p.goto(`http://localhost:${PORT}/hub.html`, { waitUntil: 'domcontentloaded' });
  /* 가짜 시계를 조금씩 돌리며 기다린다 — 한 번에 뛰면 답이 온 뒤의 다시 그리기가
     밀린다. */
  const tick = async ms => {
    for (let left = ms; left > 0; left -= 1000) {
      await p.clock.runFor(Math.min(1000, left)); await p.waitForTimeout(15);
    }
  };
  const look = () => p.evaluate(() => ({
    chips: [].map.call(document.querySelectorAll('#connBar .conn'),
      e => e.textContent.replace(/\s+/g, ' ').trim()).filter(t => /DT/.test(t)),
    again: document.querySelectorAll('#connBar [data-reread]').length,
    roster: (window.dtCached('names') || []).length,
    pend: (window.dtCached('pending') || []).length,
    abs: (typeof ABS_ROWS !== 'undefined' && ABS_ROWS) ? ABS_ROWS.length : -1,
  }));
  let out;
  try { out = await act({ p, hits, tick, look }); }
  finally { await ctx.close(); }
  chk('콘솔에 예외가 없다', errs, []);
  return out;
}

/* 셸을 한 번 열고, DT 창구로 나간 것을 그대로 적는다.
   bundle 을 아는 창구(묶음 배포)와 모르는 창구(옛 배포) 둘 다 흉내 낸다. */
async function run(browser, knowsBundle) {
  const ctx = await browser.newContext({ viewport: { width: 1200, height: 900 },
                                         serviceWorkers: 'block' });
  const p = await ctx.newPage();
  const errs = [];
  p.on('pageerror', e => errs.push(String(e)));
  await p.addInitScript(() => {
    try { localStorage.setItem('chemistreal:gate', String(Date.now())); } catch (e) {}
  });
  await p.route('**/DT/**', route => route.fulfill({
    status: 200, contentType: 'text/html; charset=utf-8', body: '<!doctype html><meta charset="utf-8">' }));

  const hits = [];
  await p.route('**/macros/s/**', route => {
    const u = new URL(route.request().url());
    const cb = u.searchParams.get('callback');
    const act = u.searchParams.get('action') || '';
    const isDT = u.pathname.includes(DT_EP);
    if (isDT) hits.push({ action: act, want: u.searchParams.get('want') || '', cb: !!cb });
    let body;
    if (isDT && act === 'bundle') {
      if (!knowsBundle) {
        /* 옛 배포는 bundle 을 모른다. action 이 안 걸리면 성적표 길로 가서
           엉뚱한 모양이 온다 — 셸은 그것을 '묶음 없음' 으로 보고 하나씩 다시
           물어야 한다. */
        body = { ok: true, student: null, rows: [] };
      } else {
        const parts = {};
        String(u.searchParams.get('want') || '').split(',')
          .filter(Boolean).forEach(a => { parts[a] = partOf(a); });
        body = { ok: true, bundle: true, parts: parts, n: Object.keys(parts).length };
      }
    } else if (isDT) {
      body = partOf(act);
    } else {
      body = { ok: true, students: [] };      // KMChC
    }
    return route.fulfill(answer(cb, body));
  });

  await p.goto(`http://localhost:${PORT}/hub.html`, { waitUntil: 'domcontentloaded' });
  await p.waitForTimeout(2500);
  /* 화면에 실제로 자리를 잡았는지 본다. 호출 수만 세면 '한 번 부르고 아무것도
     안 그리는' 것이 제일 좋은 점수를 받는다. */
  const seen = await p.evaluate(() => ({
    /* 반 명단이 들어왔나 (names) */
    roster: (window.dtCached ? (window.dtCached('names') || []).length : -1),
    /* 미응시가 들어왔나 (absentees) */
    abs: (typeof ABS_ROWS !== 'undefined' && ABS_ROWS) ? ABS_ROWS.length : -1,
    /* 재시 대기가 들어왔나 (pending). 셸은 이것을 **배열로 펴서** 담는다
       (DT 가 주는 {active, stale} 중 active 만 남긴다). */
    pend: (window.dtCached ? (window.dtCached('pending') || []).length : -1),
  })).catch(() => ({ roster: -1, abs: -1, pend: -1 }));
  await ctx.close();
  return { hits, errs, seen };
}

(async () => {
  const srv = await serve(ROOT, { port: PORT });
  PORT = srv.port;

  const browser = seal(await chromium.launch(
    Object.assign({ args: ['--no-sandbox'] }, CHROMIUM ? { executablePath: CHROMIUM } : {})));
  /* ⚠ **시트를 막고 시작한다**(2026-08-12). 이 검사는 `DT/**` 만 막고 있어서
     학원의 진짜 시트를 그대로 읽고 있었다 — 채점하는 자리는 거기에 줄까지
     쓴다. `tests/_nosheet.js` 는 그 일을 막으려고 진작에 만들어 둔 자인데
     여기 안 걸려 있었다. 걸지 않은 자는 없는 자와 같다. */
  await noSheet(browser);

  let neu, old;
  try {
    console.log('── 묶음 창구가 있는 배포 ──');
    neu = await run(browser, true);
    console.log('  DT 호출 ' + neu.hits.length + '회 · ' +
      JSON.stringify(neu.hits.map(h => h.action + (h.want ? '(' + h.want + ')' : ''))));
    chk('첫 화면에서 DT 창구를 세 번 넘게 두드리지 않는다', neu.hits.length <= 3, true);
    chk('묶음으로 나간다', neu.hits.every(h => h.action === 'bundle'), true);
    chk('한 묶음에 둘 이상을 담는다',
      neu.hits.some(h => h.want.split(',').filter(Boolean).length >= 2), true);
    chk('반 명단이 화면에 들어왔다', neu.seen.roster, 2);
    chk('미응시가 화면에 들어왔다', neu.seen.abs, 1);
    chk('재시 대기가 화면에 들어왔다', neu.seen.pend, 1);
    chk('콘솔에 예외가 없다', neu.errs, []);

    console.log('\n── 묶음 창구가 없는 옛 배포 ──');
    old = await run(browser, false);
    const solo = old.hits.filter(h => h.action !== 'bundle').map(h => h.action);
    console.log('  DT 호출 ' + old.hits.length + '회 · 낱개로 다시 물은 것 ' + JSON.stringify(solo));
    chk('묶음이 안 되면 하나씩 다시 묻는다', solo.length >= 2, true);
    chk('그래도 반 명단이 들어온다', old.seen.roster, 2);
    chk('그래도 미응시가 들어온다', old.seen.abs, 1);
    chk('그래도 재시 대기가 들어온다', old.seen.pend, 1);
    chk('콘솔에 예외가 없다', old.errs, []);

    console.log('\n── 두 길이 같은 것을 준다 ──');
    chk('묶음이든 낱개든 화면의 숫자가 같다', neu.seen, old.seen);
    chk('콜백 이름 없이 묻는다(fetch)', neu.hits.every(h => !h.cb), true);

    console.log('\n── 콜백을 무시하는 배포 ──');
    /* 한 해 동안 DT 가 이랬다: 콜백을 줘도 순수 JSON 만 왔고, 셸은 그것을
       스크립트로 실행하려다 죽었다. fetch 로 물으면 그것이 바라던 답이다. */
    await trouble(browser, (q, r) => r.fulfill(answer('', q.action === 'bundle' ? bundleOf(q.want) : partOf(q.action))),
      async ({ tick, look }) => {
        await tick(3000);
        chk('그래도 읽힌다', [(await look()).roster, (await look()).pend], [2, 1]);
      });

    console.log('\n── 다른 출처의 글을 못 읽게 하는 창구 ──');
    /* fetch 는 끊기고 스크립트 길만 열려 있다. 되돌아가 읽고, 그다음부터는
       헛걸음(fetch)을 되풀이하지 않는다. */
    await trouble(browser, (q, r) => q.cb
        ? r.fulfill(answer(q.cb, q.action === 'bundle' ? bundleOf(q.want) : partOf(q.action)))
        : r.abort(),
      async ({ hits, tick, look }) => {
        await tick(5000);
        const s = await look();
        chk('JSONP 로 되돌아가 읽는다', [s.roster, s.pend], [2, 1]);
        chk('fetch 헛걸음은 한 번뿐이다', hits.filter(h => !h.cb).length, 1);
      });

    console.log('\n── 묶음 안의 한 갈래만 비어 올 때 ──');
    /* 저쪽은 정한 시간을 넘기면 남은 갈래를 'slow' 로 비워 준다. 그 갈래만
       따로 묻고, 이미 받은 넷은 다시 묻지 않는다. */
    await trouble(browser, (q, r) => {
        if (q.action !== 'bundle') return r.fulfill(answer(q.cb, partOf(q.action)));
        const b = bundleOf(q.want);
        if (b.parts.pending) b.parts.pending = { ok: false, error: 'slow' };
        return r.fulfill(answer(q.cb, b));
      },
      async ({ hits, tick, look }) => {
        await tick(4000);
        const s = await look();
        chk('그 갈래까지 다 찬다', [s.roster, s.pend, s.abs], [2, 1, 1]);
        chk('비어 온 갈래만 한 번 더 묻는다',
            hits.filter(h => h.action !== 'bundle').map(h => h.action), ['pending']);
      });

    console.log('\n── 묶음이 대답을 안 할 때 ──');
    let held = null;
    await trouble(browser, (q, r) => { held = { q, r }; },
      async ({ p, hits, tick, look }) => {
        await tick(14000);
        const n = held.q.want.split(',').length;
        chk('갈래가 여럿이면 12초에 끊지 않는다', [n >= 2, /느림/.test((await look()).chips.join(' '))], [true, false]);
        await tick(5000 * n);
        const slow = await look();
        chk('제 시간을 넘기면 «느림» 이라고 적는다', slow.chips.some(t => /느림/.test(t)), true);
        const first = hits.length;
        chk('낱개로 다시 묻지 않는다', hits.filter(h => h.action !== 'bundle').map(h => h.action), []);
        /* 창에 돌아올 때마다 두드리던 자리다. */
        await p.evaluate(() => { for (let i = 0; i < 5; i++) window.dispatchEvent(new Event('focus')); });
        await tick(3000);
        chk('창에 돌아와도 물러서 있다', hits.length, first);
      });

    console.log('\n── 늦게 온 대답 ──');
    let late = null;
    await trouble(browser, (q, r) => {
        if (!late) { late = { q, r }; return; }
        return r.fulfill(answer(q.cb, q.action === 'bundle' ? bundleOf(q.want) : partOf(q.action)));
      },
      async ({ hits, tick, look }) => {
        await tick(1000);
        await tick(13000 + 5000 * late.q.want.split(',').length);
        const before = await look(), sent = hits.length;
        chk('아직은 없다', [before.roster, before.pend], [0, 0]);
        await late.r.fulfill(answer(late.q.cb, bundleOf(late.q.want)));
        await tick(2000);
        const after = await look();
        chk('뒤늦게 와도 화면에 담긴다', [after.roster, after.pend, after.abs], [2, 1, 1]);
        chk('그 갈래를 다시 묻지 않았다',
            hits.slice(sent).some(h => /names|pending|absentees/.test(h.action + h.want)), false);
        chk('«느림» 이 걷힌다', after.chips.some(t => /느림/.test(t)), false);
      });

    console.log('\n── 까닭을 가르고, 단추로만 다시 묻는다 ──');
    for (const [say, body] of [
      ['한도 초과', { ok: false, error: 'Exception: Service invoked too many times for one day: spreadsheet.' }],
      ['권한 없음', { ok: false, error: 'auth', needToken: true }],
    ]) {
      let sick = true;
      await trouble(browser, (q, r) => r.fulfill(answer(q.cb, sick ? body
          : q.action === 'bundle' ? bundleOf(q.want) : partOf(q.action))),
        async ({ p, hits, tick, look }) => {
          await tick(4000);
          const s = await look(), first = hits.length;
          chk('«' + say + '» 라고 적는다', s.chips.some(t => t.includes(say)), true);
          chk('묶음을 낱개로 되풀이하지 않는다', hits.every(h => h.action === 'bundle'), true);
          await p.evaluate(() => window.dispatchEvent(new Event('focus')));
          await tick(20000);
          chk('쉬는 동안은 안 묻는다', hits.length, first);
          sick = false;
          await p.click('#connBar [data-reread="dt:names"]');
          await tick(2000);
          const t = await look();
          chk('«다시 부르기» 로는 묻는다', [hits.length > first, t.roster], [true, 2]);
          /* 1분이 지나면 화면을 다시 볼 때 나머지도 스스로 묻는다. */
          await tick(61000);
          await p.evaluate(() => window.dispatchEvent(new Event('focus')));
          await tick(3000);
          chk('1분 뒤에는 나머지도 다시 묻는다', (await look()).pend, 1);
        });
    }

    console.log('\n── 학습진단 명단: 열쇠를 요구하는 서버와 안 하는 서버 ──');
    /* 새 서버는 스크립트 속성을 넣은 날부터 명단에 열쇠를 요구한다. 옛 서버는
       그런 것을 모른다. 배포 차례가 어긋나도 둘 다 살아야 한다. */
    const fine = (q, r) => r.fulfill(answer(q.cb, q.action === 'bundle' ? bundleOf(q.want) : partOf(q.action)));
    const KM_ANS = { ok: true, students: [{ id: 'k1', name: '가상갑', grade: '중2', link: '', ts: 0 }] };
    const locked = (seenTok, key) => (q, r) => { seenTok.push(q.token);
      return r.fulfill(answer(q.cb, q.token === key ? KM_ANS
        : { ok: false, error: '관리 열쇠가 필요합니다', needToken: true })); };
    const kmChip = p => p.evaluate(() => {
      const e = [].find.call(document.querySelectorAll('#connBar .conn'), x => /학습진단/.test(x.textContent));
      return { t: e ? e.textContent.replace(/\s+/g, ' ').trim() : '', key: !!(e && e.querySelector('[data-kmkey]')) };
    });
    {
      const tok = [];
      await trouble(browser, fine, async ({ p, tick }) => {
        await tick(3000);
        chk('열쇠가 없으면 안 싣는다', tok, [null]);
        chk('옛 서버는 그대로 읽힌다', /1건/.test((await kmChip(p)).t), true);
      }, { km: (q, r) => { tok.push(q.token); return r.fulfill(answer(q.cb, KM_ANS)); } });
    }
    {
      const tok = [];
      await trouble(browser, fine, async ({ p, tick }) => {
        await tick(3000);
        chk('이 기기의 열쇠를 실어 보낸다', tok, ['가상열쇠']);
        chk('잠근 서버에서도 명단이 온다', /1건/.test((await kmChip(p)).t), true);
      }, { km: locked(tok, '가상열쇠'), store: { chemistreal_admin_token: '가상열쇠' } });
    }
    {
      const tok = [];
      await trouble(browser, fine, async ({ p, tick }) => {
        await tick(3000);
        const c = await kmChip(p);
        chk('열쇠가 안 맞으면 «열쇠 넣기» 를 세운다', [/권한 없음/.test(c.t), c.key], [true, true]);
        chk('묻기 전에는 창을 띄우지 않는다', tok.length, 1);
        p.once('dialog', d => d.accept(' 다른열쇠 '));
        await p.click('#connBar [data-kmkey]');
        await tick(3000);
        chk('넣으면 그 열쇠로 다시 읽는다', [tok[1], /1건/.test((await kmChip(p)).t)], ['다른열쇠', true]);
        chk('파이널 열쇠는 안 건드린다',
            await p.evaluate(() => localStorage.getItem('chemistreal_admin_token')), '가상열쇠');
      }, { km: locked(tok, '다른열쇠'), store: { chemistreal_admin_token: '가상열쇠' } });
    }
  } finally {
    await browser.close();
    srv.stop();
  }

  console.log(fail ? `\nFAIL ${fail}건` : '\nPASS');
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
