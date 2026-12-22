/* ============================================================
   오답노트 동형문제 풀이 회귀 테스트 (브라우저 필요 — CI 에서는 돌지 않는다)
   ------------------------------------------------------------
   동형문제가 읽기 전용이면 학생은 눈으로 훑고 정답을 펼쳐 보면 끝난다.
   답을 **고르게** 하면 자기 판단을 한 번 걸고 넘어가고, 틀렸을 때 "왜 하필
   그걸 골랐는지"를 그 자리에서 짚어 줄 수 있다. 2400문항 모두 오답 선택지마다
   그 선택으로 이끄는 오개념 문장(`misconceptions`)을 갖고 있다.

   그리고 이게 있어야 처음으로 **"그래서 고쳤나"** 를 잴 수 있다. 원문을 틀린
   문항의 동형문제를 맞히면 회복이다.

   여기서 지키는 것:
   - 처음엔 정답도 판정도 보이지 않는다(색칠된 보기가 먼저 보이면 뜻이 없다)
   - 고르면 즉시 맞고 틀림이 뜨고, 틀리면 그 선택지의 오개념이 나온다
   - 한 번 고르면 바꿀 수 없다(눌러 보며 정답 찾기는 푸는 것이 아니다)
   - 고른 뒤 해설이 자동으로 펼쳐진다
   - 성취가 기록되고 회복률 섹션이 그 자리에서 갱신된다
   - 새로고침해도 기록이 남는다

   실행 (먼저 저장소 루트에서 `python3 -m http.server 8931`):
       PLAYWRIGHT_MODULE=<경로> CHROMIUM_PATH=<경로> node tests/wrongbook-interactive.js
   ============================================================ */
'use strict';
/* 멈추는 검사는 실패하는 검사보다 나쁘다 — tests/_watchdog.js 주석 참고. */
require('./_watchdog.js')(240);
/* 검사가 진짜 시트에 쓰면 안 된다. 실제로 CI 가 돌 때마다 파이널 앱이
   진짜 앱스크립트로 제출해서, 홍길동·예비본 같은 줄이 학생들 석차
   모집단에 섞여 들어갔다. 브라우저를 띄우자마자 그 길을 끊는다. */
const seal = require('./_seal.js');
/* 검사가 운영 시트를 읽으면 실 데이터가 심어 둔 데이터를 덮는다.
   실제로 CI 에서 그렇게 깨졌다 — tests/_nosheet.js 의 주석 참고. */
const noSheet = require('./_nosheet.js');
const PLAYWRIGHT = process.env.PLAYWRIGHT_MODULE || 'playwright';
const CHROMIUM = process.env.CHROMIUM_PATH || undefined;
const PORT = Number(process.env.PORT || 8931);
const U = `http://localhost:${PORT}/final.html`;
const EXAM = 'hwol-2018';
const WRONG = [1, 2, 3];

let chromium;
try { ({ chromium } = require(PLAYWRIGHT)); }
catch (e) {
  /* 브라우저를 깔아 놓고도 조용히 건너뛰면 초록불이 '브라우저 검사까지
     통과했다' 로 읽힌다. 실제로 그랬다 — 통합 셸의 브라우저 검사가 몇 달
     동안 CI 에서 한 번도 안 돌았는데 초록불이었다. 깔아 둔 자리에서는 멈춘다. */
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
  /* ⚠ 브라우저에 건다 — 화면 하나에 걸면 나중에 여는 화면이 샌다. */
  await noSheet(browser);
  const page = await browser.newPage();
  await page.setViewportSize({ width: 900, height: 1200 });
  const errs = [];
  page.on('pageerror', e => errs.push(e.message));


  await page.goto(U, { waitUntil: 'networkidle' });
  await page.waitForTimeout(700);
  await page.evaluate(([examId, wrong]) => {
    localStorage.clear();
    openExam(examId);
    document.getElementById('nm').value = '클릭이';
    for (let q = 1; q <= cur.nQ; q++) {
      const acc = (cur.multi && cur.multi[q]) || [cur.key[q - 1]];
      setAns(q, acc[0] || 1);
    }
    wrong.forEach(q => setAns(q, (cur.key[q - 1] % 4) + 1));
    scoreAuto();
  }, [EXAM, WRONG]);
  await page.waitForTimeout(3000);

  const before = await page.evaluate(() => ({
    live: document.querySelectorAll('.wb-card .wb-opts.is-live').length,
    verdicts: [].slice.call(document.querySelectorAll('.wb-verdict')).filter(v => !v.hidden).length,
    keyed: document.querySelectorAll('.wb-opts li.is-key').length,
    recovery: (document.getElementById('recovery') || {}).innerHTML || '',
  }));
  chk('오답 3문항 × 동형 2벌 = 보기 6묶음', before.live, WRONG.length * 2);
  chk('처음엔 판정이 안 보임', before.verdicts, 0);
  chk('처음엔 정답 표시 없음', before.keyed, 0);
  chk('처음엔 회복률 섹션 없음', before.recovery, '');

  // 맞게 고른다
  const right = await page.evaluate(() => {
    const ol = document.querySelector('.wb-card .wb-opts.is-live');
    ol.querySelector('li[data-c="' + Number(ol.dataset.ans) + '"]').click();
    const dh = ol.closest('.wb-dh');
    return { verdict: dh.querySelector('.wb-verdict').textContent.trim(),
             marked: !!dh.querySelector('li.is-ok'),
             opened: dh.querySelector('details.wb-dh-reveal').open,
             stillLive: ol.classList.contains('is-live') };
  });
  chk('맞으면 맞았다고 알려 준다', /맞았습니다/.test(right.verdict), true);
  chk('고른 보기에 표시', right.marked, true);
  chk('해설이 자동으로 펼쳐짐', right.opened, true);
  chk('다 푼 보기는 더 이상 눌리지 않음', right.stillLive, false);

  // 오개념이 달린 오답으로 고른다
  const wrongPick = await page.evaluate(() => {
    const ols = [].slice.call(document.querySelectorAll('.wb-card .wb-opts.is-live'));
    const ol = ols.find(o => [].slice.call(o.children)
      .some(li => Number(li.dataset.c) !== Number(o.dataset.ans) && li.dataset.mis));
    const ans = Number(ol.dataset.ans);
    const bad = [].slice.call(ol.children).find(li => Number(li.dataset.c) !== ans && li.dataset.mis);
    const expected = bad.dataset.mis;
    bad.click();
    const dh = ol.closest('.wb-dh');
    return { verdict: dh.querySelector('.wb-verdict').textContent.trim(),
             why: (dh.querySelector('.wb-verdict-why') || {}).textContent || '',
             expected: expected,
             marked: !!dh.querySelector('li.is-no'),
             keyShown: !!dh.querySelector('li.is-key') };
  });
  chk('틀리면 틀렸다고 알려 준다', /틀렸습니다/.test(wrongPick.verdict), true);
  chk('고른 오답에 표시', wrongPick.marked, true);
  chk('정답도 함께 보여 준다', wrongPick.keyShown, true);
  chk('그 선택지의 오개념을 그대로 보여 준다',
    wrongPick.why.includes(wrongPick.expected.slice(0, 30)), true);

  await page.waitForTimeout(300);
  const rec = await page.evaluate(examId => ({
    shown: !!(document.getElementById('recovery') || {}).innerHTML.trim(),
    text: (document.getElementById('recovery') || {}).textContent.replace(/\s+/g, ' '),
    logged: JSON.parse(localStorage.getItem('final:dhlog:' + examId) || '[]').length,
  }), EXAM);
  chk('회복률 섹션이 그 자리에서 생김', rec.shown, true);
  chk('회복한 문항을 말해 준다', /회복한 문항/.test(rec.text), true);
  chk('시도 2건이 기록됨', rec.logged, 2);

  await page.reload({ waitUntil: 'networkidle' });
  await page.waitForTimeout(600);
  chk('새로고침해도 기록이 남는다',
    await page.evaluate(examId => JSON.parse(localStorage.getItem('final:dhlog:' + examId) || '[]').length, EXAM), 2);

  /* ── 공유 성적표에서 푼 것은 이 기기에만 남고, 다시 열면 그대로 보인다 (2026-12-10 점검 exam-student-7) ── */
  const link = await page.evaluate(([examId, wrong]) => {
    openExam(examId);
    for (let q = 1; q <= cur.nQ; q++) {
      const acc = (cur.multi && cur.multi[q]) || [cur.key[q - 1]];
      setAns(q, acc[0] || 1);
    }
    wrong.forEach(q => setAns(q, (cur.key[q - 1] % 4) + 1));
    return shareLinkFinal(cur, sel, '공유풀이');
  }, [EXAM, WRONG]);
  const sp = await browser.newPage();
  sp.on('pageerror', e => errs.push(e.message));
  await sp.goto(link.replace(/^https?:\/\/[^/]+\/[^#]*/, U), { waitUntil: 'networkidle' });
  await sp.waitForFunction(() => document.querySelectorAll('.wb-card .wb-opts.is-live').length > 0, null, { timeout: 30000 });
  const sp1 = await sp.evaluate(() => {
    const ol = document.querySelector('.wb-card .wb-opts.is-live');
    ol.querySelector('li[data-c="' + Number(ol.dataset.ans) + '"]').click();
    return { teacherLog: Object.keys(localStorage).filter(k => k.indexOf('final:dhlog:') === 0)
               .reduce((a, k) => a + JSON.parse(localStorage.getItem(k) || '[]').filter(r => r.name === '공유풀이').length, 0),
             self: Object.keys(localStorage).filter(k => k.indexOf('final:selfsolve:') === 0).length,
             note: [].map.call(document.querySelectorAll('.wb-self-note'), n => n.textContent),
             prog: (document.getElementById('wbProg') || {}).textContent || '' };
  });
  chk('공유 화면 풀이는 선생님 통계에 안 섞인다', sp1.teacherLog, 0);
  chk('공유 화면 풀이는 이 기기의 다른 칸에 남는다', sp1.self, 1);
  chk('진행 막대에 «동형문제 N개 중 M개 맞힘» 이 선다', /동형문제 1개 중 1개 맞힘/.test(sp1.prog), true);
  chk('푼 자리에서 이 기기에만 남는다고 알린다', sp1.note, ['푼 기록은 이 기기에만 남습니다.']);
  chk('진행 막대도 그렇게 적는다', /이 기기에만 남습니다/.test(sp1.prog), true);
  await sp.reload({ waitUntil: 'networkidle' });
  await sp.waitForFunction(() => document.querySelectorAll('.wb-card li.is-ok').length > 0, null, { timeout: 30000 })
    .catch(() => {});                     // 안 되살아나면 아래 검사가 그렇다고 적는다
  const sp2 = await sp.evaluate(() => ({
    ok: document.querySelectorAll('.wb-card li.is-ok').length,
    verdict: [].slice.call(document.querySelectorAll('.wb-verdict')).filter(v => !v.hidden).length,
  }));
  chk('다시 열면 고른 보기와 판정이 그대로 보인다', [sp2.ok >= 1, sp2.verdict >= 1], [true, true]);
  /* 「같은 개념 더 풀기」 는 눌러야 받아 오는 칸이라 카드보다 늦게 선다. 푼 수는 막대에
     세어지는데 다시 열면 그 문제가 안 보이던 자리다(동형 세트가 없는 회차는 전부 이쪽). */
  const more = await sp.evaluate(() => {
    const d = document.querySelector('.wb-card details.wb-more:not([open])');
    if (d) d.querySelector('summary').click();
    return !!d;
  });
  chk('「같은 개념 더 풀기」 칸이 있다', more, true);
  await sp.waitForFunction(() => !!document.querySelector('.wb-more .wb-opts.is-live'), null, { timeout: 20000 });
  const src = await sp.evaluate(() => {
    const ol = document.querySelector('.wb-more .wb-opts.is-live');
    ol.querySelector('li[data-c="' + Number(ol.dataset.ans) + '"]').click();
    return ol.closest('.wb-dh').dataset.src;
  });
  await sp.reload({ waitUntil: 'networkidle' });
  await sp.waitForFunction(() => !!document.querySelector('.wb-more li.is-ok'), null, { timeout: 20000 }).catch(() => {});
  chk('더 풀기에서 푼 문제도 다시 열면 그 자리에 그대로 있다',
    await sp.evaluate(() => [].map.call(document.querySelectorAll('.wb-more li.is-ok'), x => x.closest('.wb-dh').dataset.src)), [src]);
  await sp.close();

  /* 저장이 막힌 브라우저 — 화면이 멈추지 않고, 열려 있는 동안은 세며, 사라진다고 말한다.
     ⚠ setItem 만 막는 것(공간이 꽉 참)과 localStorage 를 부르는 순간 던지는 것(저장
     차단)은 다른 길로 넘어진다. 둘 다 본다. */
  for (const [how, block] of [
    ['저장 공간이 꽉 참', () => { Storage.prototype.setItem = function () { throw new DOMException('full', 'QuotaExceededError'); }; }],
    ['저장 차단', () => { Object.defineProperty(window, 'localStorage', { get() { throw new DOMException('denied', 'SecurityError'); } }); }],
  ]) {
    const bc = await browser.newContext();
    await bc.addInitScript(block);
    const bp = await bc.newPage();
    bp.on('pageerror', e => errs.push(how + ': ' + e.message));
    await bp.goto(link.replace(/^https?:\/\/[^/]+\/[^#]*/, U), { waitUntil: 'networkidle' });
    await bp.waitForFunction(() => document.querySelectorAll('.wb-card .wb-opts.is-live').length > 1, null, { timeout: 30000 });
    const b = await bp.evaluate(() => {
      const ols = [...document.querySelectorAll('.wb-card .wb-opts.is-live')].slice(0, 2);
      const a = ols.map(o => Number(o.dataset.ans));
      ols[0].querySelector('li[data-c="' + a[0] + '"]').click();
      ols[1].querySelector('li[data-c="' + (a[1] % 4 + 1) + '"]').click();
      return { verdict: ols.map(o => !o.nextElementSibling.hidden),
               note: [].map.call(document.querySelectorAll('.wb-self-note'), n => n.textContent),
               prog: document.getElementById('wbProg').textContent };
    });
    chk(how + ' — 판정은 그대로 뜬다', b.verdict, [true, true]);
    chk(how + ' — 열려 있는 동안은 센다', /동형문제 2개 중 1개 맞힘/.test(b.prog), true);
    chk(how + ' — 다시 열면 사라진다고 알린다',
      [b.note.length, /사라집니다/.test(b.note[0] || ''), /이 기기에만/.test(b.prog)], [1, true, false]);
    await bc.close();
  }

  chk('JS 오류 없음', errs, []);
  await browser.close();
  console.log(fail ? `\n결과: 실패 ${fail}건` : '\n결과: 전부 통과');
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
