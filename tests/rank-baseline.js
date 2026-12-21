/* ============================================================
   석차 모집단 회귀 테스트 (브라우저 필요 — CI 에서는 돌지 않는다)
   ------------------------------------------------------------
   석차·백분위는 그때까지 **이 브라우저에 채점해 둔 학생 수**를 모집단으로
   삼았다. 그래서 같은 시험인데 학생마다 숫자가 달랐다.

       김가온  3/9      ← 9명 채점했을 때 본 화면
       김나윤  8/10     ← 한 명 더 채점한 뒤
       이아솔  (없음)   ← 8명이 되기 전에 본 화면

   같은 회차를 같이 본 학생들인데 모집단이 셋 다 다르다. 이러면 석차는
   뜻이 없다. 한 회차를 실제로 응시한 사람은 성적표 엑셀에 다 들어 있으므로
   그 점수 분포(cohort/baseline.json)를 모집단으로 쓴다.

   엑셀 명단과 지금 채점하는 학생은 서로 다른 사람들이므로 **더한다.**
   대신해 버리면 새로 채점한 학생이 모집단에서 통째로 빠진다.

   여기서 지키는 것:
   - 분모 = 기준표 인원 + 그때까지 채점한 인원
   - 한 명만 채점해도 석차가 나온다(예전에는 8명 전이면 통째로 빈칸)
   - 화면 두 곳(요약·점수 분포)이 같은 숫자를 말한다
   - 기준표에 이름·학교가 새어 들어가지 않는다
   - 기준표가 없는 회차는 예전대로 이 브라우저 기록으로 센다

   실행 (먼저 저장소 루트에서 `python3 -m http.server 8931`):
       PLAYWRIGHT_MODULE=<경로> CHROMIUM_PATH=<경로> node tests/rank-baseline.js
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
const fs = require('fs');
const path = require('path');
const PLAYWRIGHT = process.env.PLAYWRIGHT_MODULE || 'playwright';
const CHROMIUM = process.env.CHROMIUM_PATH || undefined;
const PORT = Number(process.env.PORT || 8931);
const U = `http://localhost:${PORT}/final.html`;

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

/* 화면에 뜬 **연도누적 총석차**만 긁는다. 2026년 반석차는 모집단이 다르다
   (기준 기록을 안 쓰고 올해 채점한 학생만) — 그것까지 섞어 세면 이 파일이
   보려는 '기준 기록이 분모에 들어갔나' 가 흐려진다.

   innerText 로 한 번에 긁으면 안 된다: 맨 위 상자는 숫자가 이름보다 **앞**에
   오므로 '연도누적 총석차' 뒤에서 반석차 숫자를 집어 온다. 상자는 DOM 으로,
   '점수 분포 속 나의 위치' 는 그 섹션 안에서만 찾는다. */
const RANKS = `(function(){ var out=[];
  [].forEach.call(document.querySelectorAll('.fhds'),function(d){
    var v=((d.querySelector('b')||{}).textContent||'').trim();
    var L=((d.querySelector('span')||{}).textContent||'');
    if(/연도누적 총석차/.test(L)) out.push(v);
  });
  var sec=[].filter.call(document.querySelectorAll('.sec'),function(x){
    return /점수 분포 속 나의 위치/.test(x.textContent); })[0];
  if(sec){ var m=(sec.innerText||'').replace(/\\s+/g,' ').match(/연도누적 총석차 (\\d+\\/\\d+)/);
    if(m) out.push(m[1]); }
  return out; })()`;

(async () => {
  // ── 1부. 파일 자체 ──────────────────────────────────────────────
  console.log('── 기준표 파일 ──');
  const raw = fs.readFileSync(path.join(__dirname, '..', 'cohort', 'baseline.json'), 'utf8');
  const base = JSON.parse(raw);
  const ids = Object.keys(base.exams || {});
  chk('회차가 담겨 있다', ids.length > 0, true);
  // 값이 전부 숫자여야 한다. 이름이 섞이면 여기서 걸린다.
  const shapeOK = ids.every(id => {
    const e = base.exams[id];
    if (typeof e.n !== 'number') return false;
    /* from:'rate' — 공식 정답률과 응시 인원으로 세운 반쪽 기록이다. 문항별
       정답자 수(qc)는 있지만 점수 분포(hist)는 엑셀에만 있어 없다. 없는 것을
       지어내지 않았다 — 대신 있는 것이 숫자뿐인지는 여기서 그대로 본다.
       (2026-08-23, 단원별 여덟 회차) */
    if (e.from === 'rate') {
      return !e.hist && Array.isArray(e.qc) &&
        e.qc.every(v => Number.isInteger(v) && v >= 0 && v <= e.n);
    }
    /* from:'rate+seeds' — 반쪽이던 기록에 점수 분포가 뒤늦게 붙었다. 정답자
       수(qc)는 공식 정답률에서, 점수 분포(hist)는 index.html 의 SEEDS 에서
       왔다(tools/gen_cohort_from_seeds.py). 출처가 둘이라 이름도 둘이다 —
       'rate' 그대로 두면 「hist 가 없다」는 뜻의 이름이 거짓말이 된다.
       그래서 **둘 다** 성한지 본다 (2026-08-29, 단원별 여덟 회차 1,523명). */
    if (e.from === 'rate+seeds') {
      return Array.isArray(e.qc)
        && e.qc.every(v => Number.isInteger(v) && v >= 0 && v <= e.n)
        && e.hist
        && Object.entries(e.hist).every(([k, v]) =>
             /^\d+$/.test(k) && Number.isInteger(v) && v > 0);
    }
    return e.hist &&
      Object.entries(e.hist).every(([k, v]) => /^\d+$/.test(k) && Number.isInteger(v) && v > 0);
  });
  chk('히스토그램이 숫자뿐이다', shapeOK, true);
  // 사람 이름이 들어갈 자리가 없어야 한다 — exams 안에 한글이 하나도 없다
  const body = raw.slice(raw.indexOf('"exams"'));
  chk('exams 안에 한글이 없다(이름 유출 방지)', (body.match(/[가-힣]/g) || []).length, 0);
  /* 히스토그램이 있는 회차만 견준다 — from:'rate' 는 애초에 hist 가 없다. */
  const withHist = ids.filter(id => base.exams[id].hist);
  const sums = withHist.every(id => base.exams[id].n ===
    Object.values(base.exams[id].hist).reduce((a, b) => a + b, 0));
  chk('n 과 히스토그램 합이 맞는다', sums, true);
  const total = ids.reduce((a, id) => a + base.exams[id].n, 0);
  console.log(`  ${ids.length}개 회차 · ${total}명`);

  const browser = seal(await chromium.launch({ executablePath: CHROMIUM, args: ['--no-sandbox'] }));
  /* ⚠ 브라우저에 건다 — 화면 하나에 걸면 나중에 여는 화면이 샌다. */
  await noSheet(browser);
  const errs = [];

  // ── 2부. 기준표 + 이 브라우저 기록 ──────────────────────────────
  console.log('\n── 기준표 + 채점 기록 ──');
  const page = await browser.newPage();
  page.on('pageerror', e => errs.push(e.message));
  await page.goto(U, { waitUntil: 'networkidle' });
  await page.waitForTimeout(800);

  const loaded = await page.evaluate(() => ({ ok: !!BASELINE, n: BASELINE && BASELINE['jmchc-6'] && BASELINE['jmchc-6'].n }));
  chk('앱이 기준표를 읽었다', loaded.ok, true);
  chk('jmchc-6 모집단 인원', loaded.n, base.exams['jmchc-6'].n);

  // 학생을 한 명씩 채점하며, 매번 분모가 기준표 + 채점 인원인지 본다
  const seen = await page.evaluate(async (RANKS_SRC) => {
    localStorage.clear();
    const out = [];
    const students = [['이아솔', 3], ['김가온', 5], ['김나윤', 7]];
    for (const [nm, step] of students) {
      openExam('jmchc-6');
      document.getElementById('nm').value = nm;
      for (let q = 1; q <= cur.nQ; q++) setAns(q, (q % step === 0) ? ((cur.key[q - 1] % 4) + 1) : cur.key[q - 1]);
      scoreAuto();
      await new Promise(r => setTimeout(r, 2200));
      out.push({ nm, ranks: eval(RANKS_SRC), locals: subs('jmchc-6').length });
    }
    return out;
  }, RANKS);
  seen.forEach(s => console.log(`  ${s.nm}  ${s.ranks.join(' · ')}   (이 브라우저 기록 ${s.locals}명)`));

  chk('세 학생 모두 석차가 나온다', seen.every(s => s.ranks.length >= 2), true);
  chk('한 명만 채점해도 나온다(예전엔 8명 전이면 빈칸)', seen[0].ranks.length >= 2, true);
  /* 기준표와 이 브라우저 기록을 **더한다.** 엑셀에 든 사람과 지금 채점하는
     사람이 전혀 다른 학생들이라고 하셨다. 겹치지 않으면 더하는 것이 맞다 —
     대신하면 새로 채점한 학생이 모집단에서 통째로 빠진다.
     그래서 분모는 채점하는 동안 기준표 인원 + 그때까지 채점한 인원이다. */
  seen.forEach(s => {
    const denom = Number(s.ranks[0].split('/')[1]);
    chk(`분모 = 기준표 ${loaded.n} + 채점 ${s.locals} · ${s.nm}`, denom, loaded.n + s.locals);
  });
  chk('기준표만 쓰지 않는다(새 학생이 빠지면 안 된다)',
      Number(seen[seen.length - 1].ranks[0].split('/')[1]) > loaded.n, true);
  seen.forEach(s => chk(`화면 두 곳이 일치 · ${s.nm}`, Array.from(new Set(s.ranks)), s.ranks.slice(0, 1)));
  // 점수가 다르면 등수도 달라야 한다(전부 같은 등수로 나오면 뭔가 잘못된 것)
  chk('학생마다 등수가 다르다', new Set(seen.map(s => s.ranks[0])).size > 1, true);

  // ── 3부. 기준표가 없는 회차는 예전 방식 ─────────────────────────
  console.log('\n── 기준표가 없는 회차 ──');
  const noBase = await page.evaluate(async (RANKS_SRC) => {
    localStorage.clear();
    const ex = FINAL_EXAMS.find(e => !BASELINE[e.id]);
    if (!ex) return null;
    openExam(ex.id);
    document.getElementById('nm').value = '홍길동';
    for (let q = 1; q <= cur.nQ; q++) setAns(q, cur.key[q - 1]);
    scoreAuto();
    await new Promise(r => setTimeout(r, 2200));
    return { id: ex.id, ranks: eval(RANKS_SRC), body: document.body.innerText };
  }, RANKS);
  if (noBase) {
    console.log(`  ${noBase.id} → ${noBase.ranks.join(' · ') || '(이 브라우저 기록만)'}`);
    // 이 브라우저 기록 1명뿐이니 1/1 이 나온다 — 기준표를 잘못 갖다 붙이지 않았다는 뜻
    chk('기준표 인원을 빌려 쓰지 않는다', noBase.ranks.every(r => r.endsWith('/1')), true);
    /* 최소 인원(MINP)은 8에서 1로 내렸다. "8명 미만이라도 다 보여 달라" 는
       주문이었고, 그 대신 **몇 명짜리 숫자인지는 반드시 같이 보이게 한다** 는
       약속이 붙어 있다(final.html 의 MINP 주석). 기준 기록이 없는 스물세
       회차가 바로 그 자리다 — 한 명이 채점하면 '1/1 · 상위 100%' 가 나온다.
       그 옆에 표본 크기가 안 적히면 그 숫자는 거짓말이 된다. */
    chk('표본이 몇 명인지 같이 적는다', /응시 \d+명 기준의 잠정치/.test(noBase.body), true);
  }

  // ── 4부. 시트에서 만든 기준 기록(from:'sheet')은 두 번 세지 않는다 ──
  /* 밤마다 앱스크립트가 시트 줄로 기준 기록을 다시 세운다. 그건 시트에 있는
     **바로 그 학생들**이라, 시트 대답(live)을 또 더하면 18명이 36명이 됐다
     (조준모의고사 0회, 2026-12-21). */
  console.log('\n── 시트에서 만든 기준 기록 ──');
  const sh = await page.evaluate(() => {
    const ex = FINAL_EXAMS.find(e => BASELINE[cohortKey(e.id)] && BASELINE[cohortKey(e.id)].from === 'sheet');
    if (!ex) return null;
    const key = cohortKey(ex.id), keep = BASELINE[key], keepLive = LIVE_POOL;
    BASELINE[key] = { n: 3, hist: { '40': 2, '50': 1 }, from: 'sheet' };
    const out = {};
    LIVE_POOL = { id: ex.id, hist: { '40': 2, '50': 1, '55': 1 }, yhist: {} };
    out.live = rankPool(ex, { totals: [] });
    LIVE_POOL = null;
    out.local = rankPool(ex, { totals: [40, 55] });
    out.none = rankPool(ex, { totals: [] });
    BASELINE[key] = { n: 3, hist: { '40': 2, '50': 1 } };          // 엑셀에서 온 기준 기록
    out.excel = rankPool(ex, { totals: [40, 55] });
    BASELINE[key] = keep; LIVE_POOL = keepLive;
    return { id: ex.id, live: out.live.N, local: out.local.pool.join(','), none: out.none.N,
             excel: out.excel.N, liveBase: out.live.fromBaseline };
  });
  if (sh) {
    console.log('  ' + JSON.stringify(sh));
    chk('시트가 대답하면 시트만 센다(더하지 않는다)', sh.live, 4);
    chk('그때는 «응시 기록 N명 +» 라고 말하지 않는다', sh.liveBase, false);
    chk('시트가 없으면 점수마다 많은 쪽만 센다', sh.local, '40,40,50,55');
    chk('이 브라우저에 아무도 없으면 기준 기록 그대로', sh.none, 3);
    chk('엑셀에서 온 기준 기록은 예전처럼 더한다', sh.excel, 5);
  } else {
    console.log('  (시트에서 만든 기준 기록이 있는 회차가 지금은 없다 — 건너뜀)');
  }

  chk('JS 오류 없음', errs, []);
  await browser.close();
  console.log(fail ? `\n실패 ${fail}건` : '\n전부 통과');
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
