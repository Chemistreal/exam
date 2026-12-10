/* ============================================================
   고전 문항분석 — «기준 기록에서 불러오기» 가 실제 선택 분포를 읽는다
   ------------------------------------------------------------
   2026-12-10. 이 화면은 «데모 코호트» 로 가짜 학생 24명을 지어내거나 손으로
   올린 responses.json 으로만 돌았다. 그런데 cohort/baseline.json 에는 28회차의
   **실제** 문항별 선택 분포(이름 없는 집계)가 이미 있었다. 그 분포로 재면 한 오답이
   정답보다 1.5배 넘게 몰린 문항이 39개 나오는데, 답지에 «확인 필요» 가 적힌 것은
   하나도 없었다.

   여기서 지키는 것:
   - 단추를 누르면 기준 기록을 읽어 그 회차의 문항별 분포를 그린다
   - 학생별 기록이 없으므로 변별도·신뢰도는 **세지 않는다고 말한다**(지어내지 않는다)
   - 쏠림 규칙(응답 20명 이상 · 오답 ≥ 정답 × 1.5)이 전 회차에서 39문항을 낸다 —
     규칙이 넓어지거나 좁아지면 여기서 걸린다(기준 기록이 늘면 수를 고쳐 적는다)
   - 복수정답·취소 문항은 «안 봄» 으로 둔다(키가 여럿이라 쏠림이 아니다)
   - 화면에 «검토 후보» 는 키가 틀렸다는 뜻이 아니라는 말이 붙어 있다

   실행:  PLAYWRIGHT_MODULE=<경로> node tests/item-analysis-base.js
   ============================================================ */
'use strict';
require('./_watchdog.js')(180);
const path = require('path');
const { serve } = require('./_serve.js');
const noSheet = require('./_nosheet.js');
const seal = require('./_seal.js');

const PLAYWRIGHT = process.env.PLAYWRIGHT_MODULE || 'playwright';
const CHROMIUM = process.env.CHROMIUM_PATH;
const ROOT = path.join(__dirname, '..');

let fail = 0;
const chk = (n, got, want) => {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  console.log((ok ? '  PASS  ' : '  FAIL  ') + n + (ok ? '' : `  → ${JSON.stringify(got)} (기대 ${JSON.stringify(want)})`));
  if (!ok) fail++;
};

let chromium;
try { ({ chromium } = require(PLAYWRIGHT)); }
catch (e) {
  if (process.env.REQUIRE_BROWSER) { console.log('실패: playwright 를 찾지 못했다 (REQUIRE_BROWSER 가 켜져 있다)'); process.exit(1); }
  console.log('건너뜀: playwright 를 찾지 못했다'); process.exit(0);
}

(async () => {
  const srv = await serve(ROOT, { port: 0 });
  const b = seal(await chromium.launch({ executablePath: CHROMIUM, args: ['--no-sandbox'] }));
  await noSheet(b);
  const ctx = await b.newContext({ serviceWorkers: 'block' });
  await ctx.route(/^https?:\/\/(?!127\.0\.0\.1|localhost)/, r => r.abort());
  const p = await ctx.newPage();
  const errs = [];
  p.on('pageerror', e => errs.push(String(e).slice(0, 120)));
  await p.goto(srv.base + 'item-analysis.html', { waitUntil: 'domcontentloaded' });

  const idx = await p.evaluate(() => EXAMS.findIndex(e => e.id === 'donghyung-1'));
  await p.selectOption('#exam', String(idx));
  await p.click('button:has-text("기준 기록에서 불러오기")');
  await p.waitForFunction(() => /기준 기록:|못 읽었습니다/.test(document.getElementById('status').textContent));

  const got = await p.evaluate(() => ({
    status: document.getElementById('status').textContent,
    summary: document.getElementById('summary').innerText,
    rows: document.querySelectorAll('#itemtbl tr').length - 1,
    crit: [...document.querySelectorAll('#itemtbl tr.crit td.qn')].map(t => +t.textContent),
    note: document.getElementById('itemtbl').innerText,
  }));
  chk('기준 기록을 읽었다', /^기준 기록:/.test(got.status), true);
  chk('기출동형 1회 60문항이 다 그려진다', got.rows, 60);
  chk('실제 인원(114명)을 적는다', /114/.test(got.summary), true);
  chk('변별도·신뢰도는 셀 수 없다고 말한다', /학생별 기록이 없어 셀 수 없음/.test(got.summary), true);
  chk('쏠림 문항(19 · 46번)을 검토 후보로 짚는다', got.crit, [19, 46]);
  chk('«검토 후보» 가 키가 틀렸다는 뜻이 아니라고 적는다', /키가 틀렸다는 뜻이 아니라/.test(got.note), true);

  /* 전 회차 — 규칙이 넓어지거나 좁아지면 수가 바뀐다. */
  const all = await p.evaluate(() => {
    let t = 0, skipped = 0;
    for (const id of Object.keys(BASE.exams)) {
      const bx = BASE.exams[id], ex = LIVE[id];
      if (!bx.q || !ex) continue;
      const multi = ex.multi || {}, v = new Set(ex.voided || []);
      bx.q.forEach((q, i) => {
        const n = i + 1, key = ex.key[i];
        if (!key || v.has(n) || multi[n]) { skipped++; return; }
        const ans = q.slice(0, 4).reduce((a, c) => a + c, 0);
        if (/검토 후보/.test(skewOf(q, key, ans))) t++;
      });
    }
    return { t, skipped };
  });
  chk('전 회차 쏠림 검토 후보 39문항', all.t, 39);
  chk('복수정답·취소 문항은 안 본다', all.skipped > 0, true);

  /* 데모로 돌아가면 예전 화면 그대로 */
  await p.click('button:has-text("데모 코호트 생성")');
  chk('데모로 돌아가면 학생 24명 화면', /24/.test(await p.evaluate(() => document.getElementById('summary').innerText)), true);
  chk('자바스크립트 오류 0', errs, []);

  await b.close(); srv.stop();
  console.log(fail ? `\n실패 ${fail}건` : '\n모두 통과');
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
