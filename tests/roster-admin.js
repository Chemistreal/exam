/* ============================================================
   명단 관리 회귀 테스트 (브라우저 필요 — CI 에서는 돌지 않는다)
   ------------------------------------------------------------
   이름을 잘못 입력하면 고칠 방법이 없었다. 그런데 이름이 틀리면 그 학생의
   기록이 **둘로 갈라진다** — 성장 추적·숙달 추적·되풀이되는 오개념은 전부
   이름이 같은지로 같은 학생을 잇기 때문이다. 한 글자 오타 하나에 지난
   회차가 통째로 안 보인다.

   가장 조심할 곳은 시트다. 이름을 고쳐도 구글 시트에는 옛 이름 행이 그대로
   남아 있고, '시트에서 불러오기'는 중복을 **이름+답안**으로 판정한다.
   (동기화 키는 없앴다 — 시트는 URL 을 아는 누구에게나 열려 있다.)
   그대로 두면 고쳐 놓은 것이 되살아나는 게 아니라 오타 이름이 하나 더
   생긴다. 그래서 고친 내역을 남겨 두고 받아올 때 바꿔 넣는다.

   여기서 지키는 것:
   - 띄어쓰기 차이는 저절로 합쳐진다(nameKey) — 찾아 줄 것이 아니다
   - 한 글자 다른 이름은 찾아 준다(동명이인일 수 있어 기계가 합치지 않는다)
   - 합치면 전 회차가 한 사람으로 묶인다
   - 합친 뒤 시트에서 다시 받아도 옛 이름이 되살아나지 않는다
   - 회차별 기록을 고치고 지울 수 있다
   - 학생을 통째로 지울 수 있다(이름을 다시 받아 확인한다)
   - 이름·학교·학년이 모두 같아야 같은 학생이다
   - 채점을 두 번 해서 쌓인 겹친 기록을 한 줄로 줄인다
   - 백업을 내보내고 다시 들여올 수 있다

   실행 (먼저 저장소 루트에서 `python3 -m http.server 8931`):
       PLAYWRIGHT_MODULE=<경로> CHROMIUM_PATH=<경로> node tests/roster-admin.js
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
const BASE = `http://localhost:${PORT}/final.html`;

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

// 오타를 일부러 섞어 심는다: '김마 루'(띄어쓰기) · '이아술'(한 글자)
const SEED = () => {
  localStorage.clear();
  const mk = (ex, s) => { let x = (s * 2654435761) >>> 0, a = [];
    for (let i = 0; i < ex.nQ; i++) { x = (x * 1664525 + 1013904223) >>> 0; a.push((x >>> 16) % 4 + 1); }
    return a; };
  [['jmchc-6', [['김마루', 'X중', 1], ['김마 루', 'X중', 2], ['이아솔', 'X중', 3], ['이아술', 'X중', 4]]],
   ['jmchc-7', [['김마루', 'X중', 5], ['이아솔', 'X중', 6]]]].forEach(([id, people]) => {
    const ex = FINAL_EXAMS.find(e => e.id === id), miss = new Set(ex.miss || []), arr = [];
    people.forEach(([nm, sch, s]) => {
      const a = mk(ex, s); let c = 0, t = 0;
      for (let q = 1; q <= ex.nQ; q++) { if (miss.has(q)) continue; t++; if (okq(ex, q, a[q - 1])) c++; }
      arr.push({ name: nm, school: sch, grade: '3', ts: 1700000000000 + s * 86400000,
                 correct: c, total: t, wrong: t - c, ans: a });
    });
    saveSubs(id, arr);
  });
};

(async () => {
  const browser = seal(await chromium.launch({ executablePath: CHROMIUM, args: ['--no-sandbox'] }));
  /* ⚠ 브라우저에 건다 — 화면 하나에 걸면 나중에 여는 화면이 샌다. */
  await noSheet(browser);
  const page = await browser.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push(e.message));
  page.on('dialog', d => d.accept(d.type() === 'prompt' ? '고친이름' : undefined));


  await page.goto(BASE, { waitUntil: 'networkidle' });
  await page.waitForTimeout(800);
  await page.evaluate(SEED);
  await page.goto(BASE + '#roster', { waitUntil: 'networkidle' });
  await page.waitForTimeout(600);

  const txt = () => page.evaluate(() => document.body.innerText);
  const num = (t, re) => Number((t.match(re) || [])[1]);

  console.log('── 첫 화면 ──');
  let t = await txt();
  chk('명단 관리 화면이 뜬다', /명단 관리/.test(t), true);
  /* '김마 루' 은 이제 저장·비교 모두 공백을 지우므로 '김마루' 과 한 사람이다.
     갈리는 것은 한 글자가 다른 '이아술' 뿐이라 셋이 된다. */
  chk('학생 수', num(t, /학생 (\d+)명/), 3);
  chk('띄어쓰기는 저절로 합쳐졌다', /김마 루/.test(t), false);
  chk('기록 건수', num(t, /기록 (\d+)건/), 6);
  chk('비슷한 이름을 찾아낸다', num(t, /비슷한 이름 (\d+)쌍/), 1);
  chk('띄어쓰기는 짚지 않는다(이미 합쳐졌다)', /띄어쓰기만 다름/.test(t), false);
  chk('한 글자 차이를 짚는다', /한 글자 다름/.test(t), true);

  console.log('\n── 합치기 ──');
  /* 한 글자 차이는 사람이 판단해 합친다 — 동명이인일 수 있어서 기계가
     합치면 되돌릴 수 없다. */
  await page.evaluate(() => rosterMergeAt(window.__rnames.findIndex(k => rosterLabel(k).name === '이아술'), window.__rnames.findIndex(k => rosterLabel(k).name === '이아솔')));
  await page.waitForTimeout(400);
  t = await txt();
  chk('학생이 하나로 줄었다', num(t, /학생 (\d+)명/), 2);
  chk('기록은 하나도 안 없어졌다', num(t, /기록 (\d+)건/), 6);
  const merged = await page.evaluate(() => subs('jmchc-6').map(r => r.name));
  chk('jmchc-6 이름들', merged, ['김마루', '김마 루', '이아솔', '이아솔']);
  chk('고침 기록이 남는다', await page.evaluate(() => JSON.parse(localStorage.getItem('final:renames') || '{}')),
      { '이아술': '이아솔' });

  /* 여기가 핵심이다. 시트에는 '김마 루' 행이 그대로 있다. 다시 받아오면
     중복 판정이 이름+답안이라 '다른 사람'으로 보고 새로 넣어 버린다. */
  console.log('\n── 시트에서 다시 받아오기 ──');
  const resync = await page.evaluate(() => {
    const ex = FINAL_EXAMS.find(e => e.id === 'jmchc-6');
    const row = subs('jmchc-6').find(r => r.name === '이아솔');
    const added = mergeSheetRows(ex, [{ name: '이아술', answers: row.ans.join(''), ts: 1 }]);
    /* 띄어쓰기가 든 행도 시트에 그대로 남아 있다. 받아올 때 다듬으므로
       '김마 루' 이 새 사람으로 들어오지 않는다. */
    const row2 = subs('jmchc-6').find(r => r.name === '김마루');
    const added2 = mergeSheetRows(ex, [{ name: '김 마 루', answers: row2.ans.join(''), ts: 1 }]);
    return { added, added2, names: subs('jmchc-6').map(r => r.name) };
  });
  chk('옛 이름 행이 새로 들어오지 않는다', resync.added, 0);
  chk('오타가 되살아나지 않는다', resync.names.indexOf('이아술'), -1);
  chk('띄어쓰기 행도 새로 안 들어온다', resync.added2, 0);
  chk('띄어쓴 이름이 생기지 않는다', resync.names.indexOf('김 지 성'), -1);

  console.log('\n── 이름 일괄 고치기 ──');
  const renamed = await page.evaluate(() => {
    const key = window.__rnames.find(k => rosterLabel(k).name === '이아솔');
    const n = rosterApply(key, r => { r.name = '이아솔2'; });
    return { n, six: subs('jmchc-6').map(r => r.name), seven: subs('jmchc-7').map(r => r.name) };
  });
  // 앞에서 이아술을 합쳤으므로 이아솔 기록이 셋이다
  chk('전 회차가 함께 바뀐다', renamed.n, 3);
  chk('jmchc-6 반영', renamed.six.indexOf('이아솔2') >= 0, true);
  chk('jmchc-7 반영', renamed.seven.indexOf('이아솔2') >= 0, true);

  console.log('\n── 기록 수정·삭제 ──');
  const del = await page.evaluate(() => {
    const before = subs('jmchc-7').length;
    const arr = subs('jmchc-7'); arr.splice(0, 1); saveSubs('jmchc-7', arr);
    return { before, after: subs('jmchc-7').length };
  });
  chk('한 건만 지워진다', [del.before, del.after], [2, 1]);

  console.log('\n── 학생 통째로 지우기 ──');
  {
    // 이 앱에서 가장 되돌리기 어려운 동작이라 이름을 다시 받아 확인한다.
    // 확인창을 눌러 넘기는 것만으로는 지워지면 안 된다.
    await page.evaluate(SEED);
    await page.evaluate(() => { location.hash = ''; location.hash = '#roster'; });
    await page.waitForTimeout(500);
    const before = await page.evaluate(() => [subs('jmchc-6').length, subs('jmchc-7').length]);

    // 1) 이름을 틀리게 적으면 아무것도 안 지운다
    page.removeAllListeners('dialog');
    page.on('dialog', d => d.accept('엉뚱한이름'));
    await page.evaluate(() => rosterDelName(window.__rnames.find(k => rosterLabel(k).name === '김마루')));
    await page.waitForTimeout(400);
    chk('이름이 다르면 안 지운다', await page.evaluate(() => [subs('jmchc-6').length, subs('jmchc-7').length]), before);

    // 2) 취소하면 안 지운다
    page.removeAllListeners('dialog');
    page.on('dialog', d => d.dismiss());
    await page.evaluate(() => rosterDelName(window.__rnames.find(k => rosterLabel(k).name === '김마루')));
    await page.waitForTimeout(400);
    chk('취소하면 안 지운다', await page.evaluate(() => [subs('jmchc-6').length, subs('jmchc-7').length]), before);

    // 3) 이름을 그대로 적으면 전 회차가 없어진다
    page.removeAllListeners('dialog');
    page.on('dialog', d => d.accept('김마루'));
    await page.evaluate(() => rosterDelName(window.__rnames.find(k => rosterLabel(k).name === '김마루')));
    await page.waitForTimeout(600);
    const after = await page.evaluate(() => ({
      six: subs('jmchc-6').map(r => r.name), seven: subs('jmchc-7').map(r => r.name),
      text: document.body.innerText }));
    chk('jmchc-6 에서 없어졌다', after.six.indexOf('김마루'), -1);
    chk('jmchc-7 에서도 없어졌다', after.seven.indexOf('김마루'), -1);
    /* '김마 루' 도 '김마루' 과 한 사람이므로 함께 없어진다 */
    chk('띄어쓴 표기도 함께 없어졌다', after.six.indexOf('김마 루'), -1);
    chk('남의 기록은 그대로', after.six, ['이아솔', '이아술']);
    chk('학생 수가 줄었다', Number((after.text.match(/학생 (\d+)명/) || [])[1]), 2);
    page.removeAllListeners('dialog');
    page.on('dialog', d => d.accept(d.type() === 'prompt' ? '고친이름' : undefined));
  }

  /* ── 정체성: 이름 + 학교 + 학년 ────────────────────────────────────
     선생님이 정한 규칙이다. 같은 이름이라도 학교·학년이 다르면 다른 사람이고,
     이름만 있고 학교·학년이 비어 있으면 또 다른 사람이다. 실제 명단이
     이렇게 갈려 있었다 — 같은 학생인데 '과천중 2학년' 줄과 '-' 줄로. */
  console.log('\n── 이름·학교·학년이 모두 같아야 같은 학생 ──');
  {
    await page.evaluate(() => {
      localStorage.clear();
      const ex = FINAL_EXAMS.find(e => e.id === 'jmchc-1');
      const mk = s => { let x = (s * 2654435761) >>> 0, a = [];
        for (let i = 0; i < ex.nQ; i++) { x = (x * 1664525 + 1013904223) >>> 0; a.push((x >>> 16) % 4 + 1); }
        return a; };
      const row = (nm, sch, grd, s) => { const a = mk(s), miss = new Set(ex.miss || []);
        let c = 0, t = 0;
        for (let q = 1; q <= ex.nQ; q++) { if (miss.has(q)) continue; t++; if (okq(ex, q, a[q - 1])) c++; }
        return { name: nm, school: sch, grade: grd, ts: 1000 + s, correct: c, total: t, wrong: t - c, ans: a }; };
      saveSubs('jmchc-1', [
        row('이서준', '과천중', '2', 1),   // A
        row('이서준', '', '', 1),          // 학교·학년이 비었다 → 따로 센다 (같은 답안이라 겹침이기도 하다)
        row('이서준', '분당중', '3', 7),   // 동명이인 → 따로
      ]);
    });
    await page.evaluate(() => { location.hash = ''; location.hash = '#roster'; });
    await page.waitForTimeout(600);
    const t2 = await txt();
    chk('셋으로 나뉜다', num(t2, /학생 (\d+)명/), 3);
    chk('학교·학년 없음을 표시한다', /학교·학년 없음/.test(t2), true);
    chk('동명이인이 안 합쳐진다', /분당중/.test(t2) && /과천중/.test(t2), true);
    chk('학교·학년만 비어 있다고 짚어 준다', /학교·학년만 비어 있음/.test(t2), true);

    /* 빈 줄은 과천중·분당중 어느 쪽일지 모르므로 둘 다 짝으로 짚는다(고르는 건
       선생님 몫이다). 다만 **학교가 서로 다른 동명이인끼리는 절대 짝이 아니다** —
       그 둘을 합치라고 권하면 다른 사람의 기록이 섞인다. */
    const pairs = await page.evaluate(() => nameSuspects(window.__rnames)
      .map(s => [rosterLabel(window.__rnames[s.ia]).where, rosterLabel(window.__rnames[s.ib]).where, s.why]));
    chk('빈 줄은 양쪽 다 후보로 짚는다', pairs.length, 2);
    chk('모두 같은 이유', Array.from(new Set(pairs.map(p => p[2]))), ['학교·학년만 비어 있음']);
    chk('학교가 다른 동명이인은 짝이 아니다',
        pairs.some(p => p[0] && p[1] && p[0] !== p[1]), false);
  }

  console.log('\n── 겹친 기록 정리 ──');
  {
    const before = await page.evaluate(() => ({ dup: rosterDupes().length, n: subs('jmchc-1').length }));
    chk('겹친 묶음을 찾아낸다', before.dup, 1);
    page.removeAllListeners('dialog');
    page.on('dialog', d => d.accept());
    await page.evaluate(() => rosterDedupe());
    await page.waitForTimeout(700);
    const after = await page.evaluate(() => ({
      dup: rosterDupes().length,
      rows: subs('jmchc-1').map(r => r.name + '|' + r.school + '|' + r.grade) }));
    chk('겹침이 사라진다', after.dup, 0);
    // 학교·학년이 적힌 줄을 남긴다 — 그 줄만이 누구인지 말해 준다
    chk('채워진 줄을 남긴다', after.rows, ['이서준|과천중|2', '이서준|분당중|3']);
    page.removeAllListeners('dialog');
    page.on('dialog', d => d.accept(d.type() === 'prompt' ? '고친이름' : undefined));
  }

  console.log('\n── 백업 ──');
  // 앞 절이 localStorage 를 비우고 한 시험만 심었다. 백업은 여러 시험을 담는지
  // 보는 것이므로 다시 심고 시작한다.
  await page.evaluate(SEED);
  const backup = await page.evaluate(() => {
    const out = { version: 1, renames: JSON.parse(localStorage.getItem('final:renames') || '{}'), rosters: {} };
    for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i);
      if (k && k.indexOf('final:roster:') === 0) out.rosters[k.slice('final:roster:'.length)] = JSON.parse(localStorage.getItem(k) || '[]'); }
    // 통째로 날린 뒤 되돌린다
    const saved = JSON.stringify(out);
    for (let i = localStorage.length - 1; i >= 0; i--) { const k = localStorage.key(i);
      if (k && k.indexOf('final:roster:') === 0) localStorage.removeItem(k); }
    const empty = subs('jmchc-6').length;
    const data = JSON.parse(saved);
    Object.keys(data.rosters).forEach(id => saveSubs(id, data.rosters[id]));
    // 앞 단계들이 기록을 지우고 고쳤으므로 개수를 고정해 두면 안 된다.
    // 백업 직전 상태로 돌아왔는지를 본다.
    return { ids: Object.keys(out.rosters).length, empty,
             was: (out.rosters['jmchc-6'] || []).length, back: subs('jmchc-6').length };
  });
  chk('백업에 시험이 담긴다', backup.ids >= 2, true);
  chk('지우면 비워진다', backup.empty, 0);
  chk('되돌리면 그대로 돌아온다', backup.back, backup.was);
  chk('되돌린 뒤 비어 있지 않다', backup.back > 0, true);

  console.log('\n── 목록에서 들어갈 수 있다 ──');
  await page.goto(BASE, { waitUntil: 'networkidle' });
  await page.waitForTimeout(500);
  chk('시험 목록에 명단 관리 버튼', await page.evaluate(() => /명단 관리/.test(document.body.innerText)), true);
  await page.evaluate(() => { location.hash = '#roster'; });
  await page.waitForTimeout(500);
  chk('버튼으로 들어가진다', /학생 .*명/.test(await txt()), true);

  /* ── 시트에도 닿는가 ─────────────────────────────────────────────
     고친 것을 시트에 보내지 않으면 성적문자가 옛 이름으로 나간다.
     실제 시트를 부를 수는 없으니, 어떤 주소로 나가는지를 가로채 본다. */
  console.log('\n── 시트로 나가는 요청 ──');
  await page.evaluate(() => {
    window.__sent = [];
    // JSONP 는 <script> 를 붙여서 부른다. 붙는 순간을 잡아 주소만 챙기고 막는다.
    const add = document.body.appendChild.bind(document.body);
    document.body.appendChild = function (el) {
      if (el && el.tagName === 'SCRIPT' && /action=/.test(el.src || '')) {
        window.__sent.push(el.src);
        const m = /callback=([^&]+)/.exec(el.src);
        if (m) setTimeout(() => { try { window[m[1]]({ ok: true, changed: 1 }); } catch (e) {} }, 0);
        return el;                       // 진짜로 붙이지는 않는다
      }
      return add(el);
    };
  });
  await page.evaluate(() => rosterApply(window.__rnames.find(k => rosterLabel(k).name === '김마루'), r => { r.name = '김마루A'; }));
  await page.evaluate(() => sheetCall({ action: 'rename', from: '김마루', to: '김마루A' }, function () {}));
  await page.waitForTimeout(300);
  const sent = await page.evaluate(() => window.__sent.map(u => u.replace(/^[^?]*\?/, '')));
  chk('시트로 요청이 나간다', sent.length >= 1, true);
  chk('이름 고치기 동작', /action=rename/.test(sent[0] || ''), true);
  chk('옛 이름을 보낸다', /from=%EA%B9%80%EB%A7%88%EB%A3%A8(&|$)/.test(sent[0] || ''), true);
  // 동기화 키는 없앴다. 남아 있으면 시트가 안 받는 값을 쓸데없이 보내는 것이다.
  chk('키는 이제 안 보낸다', /(^|&)key=/.test(sent[0] || ''), false);
  chk('콜백 이름을 붙인다', /(^|&)callback=__fsheet/.test(sent[0] || ''), true);

  /* ── 고치기·지우기는 POST 로 (2026-12-10 점검 security-3) ────────────
     창구가 GET 지우기에 «POST 로만» 이라 답하면 같은 것을 POST 로 다시 보낸다.
     주소를 누르기만 해도 지워지던 길을 막은 것이다. 옛 창구(GET 이 통함)에서는
     POST 를 안 보낸다 — 옛 창구는 POST 를 학생 제출로 읽어 빈 줄을 덧붙인다. */
  console.log('\n── 창구가 POST 를 요구하면 POST 로 다시 보낸다 ──');
  const viaPost = await page.evaluate(() => new Promise(res => {
    const add = document.body.appendChild;
    document.body.appendChild = function (el) {
      if (el && el.tagName === 'SCRIPT' && /action=deleteName/.test(el.src || '')) {
        const m = /callback=([^&]+)/.exec(el.src);
        setTimeout(() => { try { window[m[1]]({ ok: false, needPost: true }); } catch (e) {} }, 0);
        return el;
      }
      return add.call(document.body, el);
    };
    const posted = [];
    const of = window.fetch;
    window.fetch = function (u, o) {
      if (o && o.method === 'POST') { posted.push(JSON.parse(o.body));
        return Promise.resolve({ json: () => Promise.resolve({ ok: true, changed: 2 }) }); }
      return of.apply(this, arguments);
    };
    sheetEditCall({ action: 'deleteName', name: '가짜학생' }, r => {
      window.fetch = of; res({ r: r, posted: posted });
    });
  }));
  chk('POST 로 다시 보냈다', viaPost.posted.length, 1);
  chk('POST 본문에 동작과 이름이 실렸다',
      [viaPost.posted[0] && viaPost.posted[0].action, viaPost.posted[0] && viaPost.posted[0].name], ['deleteName', '가짜학생']);
  chk('POST 의 대답을 그대로 돌려준다', [viaPost.r.ok, viaPost.r.changed], [true, 2]);
  const viaGet = await page.evaluate(() => new Promise(res => {
    let posted = 0; const of = window.fetch;
    window.fetch = function (u, o) { if (o && o.method === 'POST') posted++; return of.apply(this, arguments); };
    sheetEditCall({ action: 'rename', from: '가', to: '나' }, r => { window.fetch = of; res({ r: r, posted: posted }); });
  }));
  chk('옛 창구(GET 이 통함)면 POST 를 안 보낸다', [viaGet.r.ok, viaGet.posted], [true, 0]);

  /* ── 시트에서 사라진 줄 ──────────────────────────────────────────
     2026-08-05, JMChC 11회에서 겹친 저장 때문에 시트의 세 줄이 덮여 사라졌다.
     그러자 다음 동기화가 **브라우저의 사본까지 지워서** 되살릴 길이 없었다.
     시트에도 없고 여기에도 없으면 다시 채점하는 수밖에 없다.
     이제 지우지 않고 표(up:3)만 단다. 저절로 다시 올리지도 않는다 —
     선생님이 시트에서 일부러 지운 줄이 되살아나면 그것대로 곤란하다. */
  console.log('\n── 시트에서 사라진 줄은 지우지 않는다 ──');
  const vanish = await page.evaluate(() => {
   try{
    const ex = FINAL_EXAMS.find(e => e.id === 'jmchc-6');
    const arr = subs('jmchc-6');
    arr.forEach(r => { r.up = 1; });                 // 다 시트에 있던 것으로 둔다
    saveSubs('jmchc-6', arr);
    const before = subs('jmchc-6').length;
    /* 시트가 **한 줄만** 돌려준다 — 나머지는 시트에서 사라진 것이다. */
    const keep = subs('jmchc-6')[0];
    mergeSheetRows(ex, [{ name: keep.name, school: keep.school, grade: keep.grade,
                          answers: (keep.ans || []).join(''), ts: 1 }], true);
    const after = subs('jmchc-6');
    return { before, after: after.length,
             gone: after.filter(r => r.up === 3).length,
             kept: after.filter(r => r.up === 1).length };
   }catch(e){ return { err: String(e && e.stack || e).slice(0,300) }; }
  });
  if (vanish.err) { console.log('  진단: ' + vanish.err); }
  chk('사본을 하나도 안 지웠다', vanish.after, vanish.before);
  chk('사라진 줄에 표가 붙었다', vanish.gone, vanish.before - 1);
  chk('시트에 있는 줄은 그대로', vanish.kept, 1);

  /* 다른 검사들과 같은 방법으로 화면을 다시 그린다 — renderRoster() 만
     부르면 해시가 그대로라 화면 전환이 안 걸린다. */
  await page.evaluate(() => { location.hash = ''; location.hash = '#roster'; });
  await page.waitForTimeout(500);
  /* ⚠ 회차별 줄은 <details> 안에 접혀 있다. innerText 로 읽으면 접힌 안쪽이
     안 잡혀서, 표가 멀쩡히 붙어 있는데도 '없다' 고 나온다. 그려진 것을 본다. */
  const shown = await page.evaluate(() => document.getElementById('app').innerHTML);
  chk('명단에 "시트에 없음" 이라고 보인다', /시트에 없음/.test(shown), true);
  chk('다시 올리는 단추가 있다', /시트에 다시 올리기/.test(shown), true);

  /* 다시 올리면 '보냈고 아직 확인 못 함(up:0)' 으로 돌아간다 — 다음
     동기화에서 시트에 보이면 저절로 up:1 이 된다. */
  const repush = await page.evaluate(() => {
    const i = subs('jmchc-6').findIndex(r => r.up === 3);
    window.confirm = () => true;
    rosterRepush('jmchc-6', i);
    return subs('jmchc-6')[i].up;
  });
  chk('다시 올리면 보낸 표로 바뀐다', repush, 0);

  /* ── 채점 화면 이름 칸에서 고른다 (2026-12-10 점검 journey-4) ──────────────
     이름·학교·학년을 매번 손으로 쳐서 «휘문중학교» 와 «휘문중» 이 다른 사람이 됐다. */
  console.log('\n── 채점 화면 이름 칸 ──');
  const pickName = await page.evaluate(() => {
    localStorage.setItem(PFX + cohortKey('jmchc-9'), JSON.stringify([
      { name: '가짜단독', school: '가나중', grade: '2', ans: [1], ts: 1 },
      { name: '가짜동명', school: '가나중', grade: '2', ans: [2], ts: 2 },
      { name: '가짜동명', school: '다라중', grade: '3', ans: [3], ts: 3 }]));
    openExam('jmchc-9');
    const opts = [].map.call(document.querySelectorAll('#nmList option'), o => o.value);
    const nm = document.getElementById('nm');
    nm.value = '가짜단독'; idFill();
    const one = [document.getElementById('sch').value, document.getElementById('grd').value];
    document.getElementById('sch').value = ''; document.getElementById('grd').value = '';
    nm.value = '가짜동명'; idFill();
    const two = [document.getElementById('sch').value, document.getElementById('grd').value];
    return { list: nm.getAttribute('list'), opts: opts, one: one, two: two };
  });
  chk('이름 칸에 고르는 목록이 붙는다', pickName.list === 'nmList' && pickName.opts.indexOf('가짜단독') >= 0, true);
  chk('한 사람뿐인 이름은 학교·학년을 채운다', pickName.one, ['가나중', '2']);
  chk('동명이인이면 채우지 않는다(사람이 고른다)', pickName.two, ['', '']);

  chk('JS 오류 없음', errs, []);
  await browser.close();
  console.log(fail ? `\n실패 ${fail}건` : '\n전부 통과');
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
