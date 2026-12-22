/* ============================================================
   허브가 «어느 화면을 여는가» 를 세고, 안 쓰는 화면을 접는다
   ------------------------------------------------------------
   도구 칸에는 화면이 스물넷 걸려 있다. 무엇을 실제로 쓰는지는 아무도 몰랐고,
   안 쓰는 화면도 쓰는 화면과 같은 줄에 서 있었다. 2026-12-22 부터 허브는
   **그 기기에만**(localStorage `chemistreal:hub:opens`) 화면별로 연 횟수 ·
   마지막으로 연 때 · 처음 본 때를 적고, 90일 넘게 안 연 화면을 도구 칸 아래
   «한동안 안 쓴 화면» 접힌 묶음으로 내린다.

   여기서 지키는 것:
   - 도구 칸의 «열기 →» · 허브 안의 다른 링크 · 가운데 단추 · 앱 탭으로 열면 센다
     (같은 탭을 다시 그리는 것은 안 센다 · 모르는 화면은 안 적는다)
   - 세는 동안 **어디로도 보내지 않는다**
   - 90일이 되기 전에는 도구 칸이 **글자 하나 안 바뀐다**
   - 100일 뒤에는 그동안 안 연 화면만 접힌 묶음으로 간다 — 연 화면은 제자리
   - 접힌 묶음에서 열면 다음부터 제자리로 올라온다
   - 찾는 말이 있으면 가르지 않는다(접힌 데 숨으면 못 찾은 것과 같다)
   - 뒤늦게 건 화면은 걸자마자 접히지 않는다(화면마다 «처음 본 때» 를 따로 센다)
   - 도구를 하나도 안 쓴 기기에서는 가르지 않는다(전부 접으면 가른 것이 아니다)
   - 저장이 막힌 기기 · 기록이 깨진 기기에서도 허브가 그대로 열린다

   ⚠ 날짜는 `Date.now` 를 밀어서 돌린다. 저장된 값을 손으로 고쳐 쓰면
     «저장 꼴을 아는 검사» 가 되어, 꼴을 바꾸는 날 검사가 코드와 같이 틀린다.
   ⚠ 짐작으로 재우지 않는다(tools/blind_wait.py). 전부 조건이 참이 될 때까지 기다린다.

   실행:
       node tests/hub-usage.js
   ============================================================ */
'use strict';
require('./_watchdog.js')(240);
const seal = require('./_seal.js');
const noSheet = require('./_nosheet.js');
const { serve } = require('./_serve.js');
const fs = require('fs');
const path = require('path');

const PLAYWRIGHT = process.env.PLAYWRIGHT_MODULE || 'playwright';
const CHROMIUM = process.env.CHROMIUM_PATH || undefined;
let PORT = Number(process.env.PORT || 0);
const ROOT = path.join(__dirname, '..');
const KEY = 'chemistreal:hub:opens';
const DAY = 864e5;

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

/* 도구 목록은 화면이 들고 있는 것을 그대로 읽는다 — 여기 베껴 두면 갈라진다. */
const SRC = fs.readFileSync(path.join(ROOT, 'hub.html'), 'utf8');
const TOOLS = ((SRC.match(/const MAT_TOOLS = \[([\s\S]*?)\n\];/) || ['', ''])[1]
  .match(/path:'([^']+)'/g) || []).map(x => x.slice(6, -1));

/* 허브 한 장을 연다. `shift` 만큼 날짜를 민다(ms). 같은 ctx 면 저장이 이어진다. */
async function open(ctx, shift, extra) {
  const p = await ctx.newPage();
  const errs = [], reqs = [];
  p.on('pageerror', e => errs.push(String(e)));
  p.on('request', r => reqs.push(r.url()));
  await p.addInitScript(arg => {
    const real = Date.now.bind(Date);
    Date.now = function () { return real() + arg.shift; };
    try { localStorage.setItem('chemistreal:gate', String(Date.now())); } catch (e) {}
    /* 저장이 꽉 찬 기기 — 문고리는 이미 지났고, 그 뒤로는 한 글자도 못 적는다. */
    if (arg.block) Storage.prototype.setItem = function () {
      throw new DOMException('quota', 'QuotaExceededError'); };
  }, { shift: shift || 0, block: !!(extra && extra.block) });
  await p.route('**/DT/**', r => r.fulfill({
    status: 200, contentType: 'text/html; charset=utf-8',
    body: '<!doctype html><meta charset="utf-8">' }));
  await p.route('**/KMChC/**', r => r.fulfill({
    status: 200, contentType: 'text/html; charset=utf-8',
    body: '<!doctype html><meta charset="utf-8">' }));
  await p.goto(`http://localhost:${PORT}/hub.html`, { waitUntil: 'domcontentloaded' });
  await p.waitForFunction(() => typeof window.show === 'function' &&
    typeof window.renderMaterials === 'function' && !!document.getElementById('t-mat'));
  p.errs = errs; p.reqs = reqs;
  return p;
}
/* 자료 → 도구 칸을 편다. */
async function toolTab(p) {
  await p.evaluate(() => {
    show('mat');
    document.querySelector('#matTabs .chip[data-mat="tool"]').click();
  });
  await p.waitForFunction(() => document.querySelectorAll('#matBody .row').length > 0);
}
const look = p => p.evaluate(() => {
  const body = document.getElementById('matBody');
  const fold = body.querySelector('details.oldscr');
  const main = [...body.querySelectorAll('.row')].filter(r => !r.closest('details.oldscr'));
  const href = r => r.querySelector('a.mini').getAttribute('href');
  return {
    html: body.innerHTML,
    main: main.map(href),
    heads: [...body.querySelectorAll('.sub2')].map(e => e.textContent),
    fold: fold ? [...fold.querySelectorAll('.row')].map(href) : null,
    foldOpen: fold ? fold.open : null,
    sum: fold ? fold.querySelector('summary').textContent : '',
    why: fold ? [...fold.querySelectorAll('.row .where')].map(e => e.textContent) : [],
    chip: document.querySelector('#matTabs .chip[data-mat="tool"] small').textContent,
  };
});
const store = p => p.evaluate(k => {
  try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return 'broken'; }
}, KEY);
/* 링크를 누르되 화면은 떠나지 않는다 — 세는 것은 capture 에서 먼저 일어난다. */
const stay = p => p.evaluate(() => {
  document.addEventListener('click', e => {
    if (e.target.closest && e.target.closest('a[href]')) e.preventDefault(); });
});
const clickTool = (p, href) => p.evaluate(h => {
  const a = [...document.querySelectorAll('#matBody a.mini')].filter(x => x.getAttribute('href') === h)[0];
  if (!a) return false;
  if (a.closest('details')) a.closest('details').open = true;
  a.click(); return true;
}, href);

(async () => {
  const srv = await serve(ROOT, { port: PORT });
  PORT = srv.port;
  const browser = seal(await chromium.launch(
    Object.assign({ args: ['--no-sandbox'] }, CHROMIUM ? { executablePath: CHROMIUM } : {})));
  await noSheet(browser);

  try {
    chk('도구가 열다섯 개는 걸려 있다(자가 빈 목록을 재지 않는다)', TOOLS.length >= 15, true);
    const A = TOOLS[0], B = TOOLS[1], C = TOOLS[2], Z = TOOLS[TOOLS.length - 1];

    console.log('── 처음 연 기기 ──');
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, serviceWorkers: 'block' });
    let p = await open(ctx, 0);
    const s0 = await store(p);
    chk('허브를 연 날부터 센다(도구 칸을 안 열어도)', !!(s0 && s0.since > 0), true);
    chk('걸린 화면마다 처음 본 때를 적는다',
        TOOLS.filter(t => !(s0.p[t] && s0.p[t].seen > 0 && s0.p[t].n === 0)), []);
    await toolTab(p);
    const base = await look(p);
    chk('도구가 모두 제 줄에 있다', base.main, TOOLS);
    chk('접힌 묶음이 없다', base.fold, null);

    console.log('── 열면 센다 ──');
    await stay(p);
    chk('누를 줄이 있다', await clickTool(p, A), true);
    await p.waitForFunction(a => {
      const v = JSON.parse(localStorage.getItem(a.k) || '{}'); return v.p && v.p[a.h] && v.p[a.h].n === 1; },
      { k: KEY, h: A });
    await clickTool(p, A);
    let s = await store(p);
    chk('두 번 열면 2', s.p[A].n, 2);
    chk('마지막으로 연 때가 적힌다', s.p[A].last >= s0.since, true);
    chk('안 연 화면은 0 그대로', s.p[B].n, 0);
    /* 허브 안의 다른 링크(꼬리가 붙은 주소) · 가운데 단추 · 모르는 화면 */
    const other = await p.evaluate(a => {
      const mk = h => { const x = document.createElement('a'); x.href = h; x.textContent = 'x';
        document.body.appendChild(x); return x; };
      mk(a.b + '#mat?g=tool').click();
      mk(a.b).dispatchEvent(new MouseEvent('auxclick', { button: 1, bubbles: true, cancelable: true }));
      mk(a.b).dispatchEvent(new MouseEvent('auxclick', { button: 2, bubbles: true, cancelable: true }));
      mk('lec-001-no-such-screen.html').click();
      const v = JSON.parse(localStorage.getItem(a.k));
      return { n: v.p[a.b].n, keys: Object.keys(v.p).length, unknown: 'lec-001-no-such-screen.html' in v.p };
    }, { k: KEY, b: B });
    chk('다른 자리의 링크 + 가운데 단추 = 2 (오른쪽 단추는 안 센다)', other.n, 2);
    chk('모르는 화면은 안 적는다', other.unknown, false);
    /* 앱 탭 — 옮겨 왔을 때만 센다 */
    const tab = await p.evaluate(k => {
      const n = () => ((JSON.parse(localStorage.getItem(k)).p['../DT/pending.html'] || {}).n) || 0;
      const out = [n()];
      show('dtp'); out.push(n());
      show('dtp'); out.push(n());
      show('dash'); show('dtp'); out.push(n());
      show('dash');
      return out;
    }, KEY);
    chk('앱 탭은 옮겨 올 때마다 한 번씩', tab, [0, 1, 1, 2]);
    /* 어디로도 보내지 않는다 — 나간 주소에 그 칸 이름도 화면 횟수도 없고,
       세는 코드에는 바깥을 부르는 말이 아예 없다. */
    chk('나간 요청에 이 기록이 실리지 않는다',
        p.reqs.filter(u => /hub(:|%3A)opens|[?&]opens=/i.test(u)), []);
    const CODE = SRC.slice(SRC.indexOf("const OPEN_KEY = '"), SRC.indexOf('/* 탭 안에 얹는 화면.'));
    chk('세는 코드를 찾았다', CODE.length > 400 && CODE.indexOf('function opensMark') > 0, true);
    chk('세는 코드는 바깥을 부르지 않는다',
        /fetch\(|XMLHttpRequest|sendBeacon|jsonp|callApp|createElement\('script'\)/.test(CODE), false);
    chk('콘솔에 예외가 없다', p.errs, []);
    await p.close();

    console.log('── 89일째: 글자 하나 안 바뀐다 ──');
    p = await open(ctx, 89 * DAY);
    await toolTab(p);
    const d89 = await look(p);
    chk('도구 칸이 처음과 똑같다', d89.html === base.html, true);
    chk('접힌 묶음이 없다', d89.fold, null);
    await p.close();

    console.log('── 50일째에 하나를 열어 둔다 ──');
    p = await open(ctx, 50 * DAY);
    await toolTab(p); await stay(p);
    await clickTool(p, C);
    await p.waitForFunction(a => JSON.parse(localStorage.getItem(a.k)).p[a.h].n === 1, { k: KEY, h: C });
    await p.close();

    console.log('── 100일 뒤 ──');
    p = await open(ctx, 100 * DAY);
    await toolTab(p);
    let d = await look(p);
    const rest = TOOLS.filter(t => t !== C);
    chk('50일째에 연 화면만 제자리에 남는다', d.main, [C]);
    chk('나머지는 접힌 묶음으로 간다', d.fold, rest);
    chk('묶음은 접혀 있다', d.foldOpen, false);
    chk('몇 개인지 말한다', d.sum, '한동안 안 쓴 화면 ' + rest.length + '개');
    chk('칩의 수는 그대로다(지운 것이 아니다)', d.chip, String(TOOLS.length));
    chk('열었던 화면은 며칠 전인지, 안 연 화면은 «연 적 없음»',
        [d.why[rest.indexOf(A)], d.why[rest.indexOf(Z)]],
        [A + ' · 100일 전에 엶', Z + ' · 연 적 없음']);
    chk('빈 갈래 제목은 안 남는다', d.heads.length, 1);
    /* 찾는 말이 있으면 가르지 않는다 */
    const found = await p.evaluate(h => {
      const row = [...document.querySelectorAll('#matBody details.oldscr .row')]
        .filter(r => r.querySelector('a.mini').getAttribute('href') === h)[0];
      const q = document.getElementById('mq');
      q.value = row.querySelector('.nm').firstChild.textContent.trim();
      q.dispatchEvent(new Event('input', { bubbles: true }));
      const body = document.getElementById('matBody');
      const out = { fold: !!body.querySelector('details.oldscr'),
        hit: [...body.querySelectorAll('.row a.mini')].map(a => a.getAttribute('href')).indexOf(h) >= 0 };
      q.value = ''; q.dispatchEvent(new Event('input', { bubbles: true }));
      return out;
    }, Z);
    chk('찾으면 접힌 화면도 바로 나온다', found, { fold: false, hit: true });

    console.log('── 접힌 묶음에서 연다 ──');
    await stay(p);
    await clickTool(p, B);
    await p.waitForFunction(a => JSON.parse(localStorage.getItem(a.k)).p[a.h].n === 3, { k: KEY, h: B });
    /* 뒤늦게 건 화면 — 기록에서 그 줄만 지우면 «오늘 처음 본 화면» 이 된다 */
    await p.evaluate(a => { const v = JSON.parse(localStorage.getItem(a.k)); delete v.p[a.h];
      localStorage.setItem(a.k, JSON.stringify(v)); }, { k: KEY, h: Z });
    await p.close();
    p = await open(ctx, 100 * DAY);
    await toolTab(p);
    d = await look(p);
    chk('연 화면은 제자리로 올라온다 · 새로 건 화면은 안 접힌다',
        d.main, TOOLS.filter(t => t === B || t === C || t === Z));
    chk('묶음은 그만큼 줄어든다', d.sum, '한동안 안 쓴 화면 ' + (TOOLS.length - 3) + '개');
    chk('목록에서 빠진 화면의 줄은 걷는다', await p.evaluate(k => {
      const v = JSON.parse(localStorage.getItem(k)); v.p['gone-screen.html'] = { n: 9, last: 1, seen: 1 };
      localStorage.setItem(k, JSON.stringify(v));
      renderMaterials();
      return 'gone-screen.html' in JSON.parse(localStorage.getItem(k)).p; }, KEY), false);
    chk('콘솔에 예외가 없다', p.errs, []);
    await p.close();
    await ctx.close();

    console.log('── 저장이 막힌 기기 · 기록이 깨진 기기 ──');
    const ctx2 = await browser.newContext({ viewport: { width: 390, height: 844 }, serviceWorkers: 'block' });
    p = await open(ctx2, 0, { block: true });
    await toolTab(p); await stay(p);
    await clickTool(p, A);
    await p.evaluate(() => { show('dtp'); show('mat'); });
    const blocked = await look(p);
    chk('막힌 기기에서도 도구가 모두 뜬다', blocked.main, TOOLS);
    chk('아무것도 안 접힌다', blocked.fold, null);
    chk('아무것도 안 적힌다', await store(p), null);
    chk('가로 스크롤이 안 생긴다',
        await p.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth), false);
    chk('콘솔에 예외가 없다', p.errs, []);
    await p.close();
    await ctx2.close();

    const ctx3 = await browser.newContext({ viewport: { width: 390, height: 844 }, serviceWorkers: 'block',
      hasTouch: true, isMobile: true });
    p = await open(ctx3, 0);
    await p.evaluate(k => { localStorage.setItem(k, '{"since":'); }, KEY);
    await p.close();
    p = await open(ctx3, 100 * DAY);
    await toolTab(p);
    const fresh = await look(p);
    chk('깨진 기록은 버리고 그날부터 다시 센다', [fresh.main, fresh.fold], [TOOLS, null]);
    chk('콘솔에 예외가 없다', p.errs, []);
    await p.close();
    /* 도구를 하나도 안 쓴 기기 — 전부 접으면 가른 것이 아니라 숨긴 것이다 */
    p = await open(ctx3, 200 * DAY);
    await toolTab(p);
    const idle = await look(p);
    chk('하나도 안 쓴 기기에서는 가르지 않는다', [idle.main, idle.fold], [TOOLS, null]);
    chk('그때도 처음과 글자 하나 안 다르다', idle.html === base.html, true);
    await stay(p);
    await clickTool(p, A);
    await p.waitForFunction(a => JSON.parse(localStorage.getItem(a.k)).p[a.h].n === 1, { k: KEY, h: A });
    await p.close();
    /* 휴대폰에서 접힌 묶음이 손가락에 맞는가 */
    p = await open(ctx3, 200 * DAY);
    await toolTab(p);
    chk('하나라도 쓰면 그때부터 가른다', (await look(p)).main, [A]);
    const phone = await p.evaluate(() => {
      const s = document.querySelector('#matBody details.oldscr summary');
      if (!s) return null;
      const h1 = Math.round(s.getBoundingClientRect().height);
      s.click();
      const de = document.documentElement;
      return { 높이충분: h1 >= 32, 펴짐: s.parentNode.open,
        가로스크롤: de.scrollWidth > de.clientWidth,
        글씨: Math.min.apply(null, [...s.parentNode.querySelectorAll('summary, p, .where')]
          .map(e => parseFloat(getComputedStyle(e).fontSize))) >= 11.5 };
    });
    chk('휴대폰에서 묶음이 눌리고 펴진다',
        phone, { 높이충분: true, 펴짐: true, 가로스크롤: false, 글씨: true });
    await p.close();
    await ctx3.close();
  } finally {
    await browser.close();
    srv.stop();
  }

  console.log(fail ? `\nFAIL ${fail}건` : '\nPASS');
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
