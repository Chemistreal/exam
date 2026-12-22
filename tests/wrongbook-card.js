/* ============================================================
   오답노트 카드가 학생에게 말해 주는 것들 (브라우저 필요)
   ------------------------------------------------------------
   오답 카드 한 장은 네 가지를 말해야 한다.

     1. 고른 ③이 왜 틀렸나   ← 답지의 `misconceptions[고른번호]`
     2. 이 문항에서 흔한 실수  ← 답지의 `misconception` (누가 풀든 같은 줄)
     3. 개념 보충            ← RX 의 처방 한 줄
     4. 그 개념 강의의 **그 절**로 가는 문 ← lecHref(area, type)

   1번과 4번은 오래 비어 있었다. 「왜 틀렸나」는 문항마다 한 줄뿐이라 ②를 고른
   학생과 ④를 고른 학생이 **같은 문장**을 읽었고, 강의 문은 개념 클리닉 절에만
   걸려 있어 정작 틀린 문항을 들여다보는 자리에는 없었다.

   여기서 지키는 것:
   - 답지에 선지별 오개념이 있는 문항을 틀리면 «고른 그 번호» 줄이 선다
   - 무응답이면 그 줄이 서지 않는다 (고른 번호가 없다)
   - 강의 문이 서고, 그 주소가 **실제로 있는 강의 파일 · 실제로 있는 절**을 가리킨다
   - 절을 못 고른 개념은 맨 위로 가고, 강의가 바뀌면 옛 절 번호를 버린다
   - 두 줄이 같은 말이면 아랫줄을 접는다

   실행 (먼저 저장소 루트에서 `python3 -m http.server 8931`):
       PLAYWRIGHT_MODULE=<경로> CHROMIUM_PATH=<경로> node tests/wrongbook-card.js
   ============================================================ */
'use strict';
require('./_watchdog.js')(240);
const seal = require('./_seal.js');
const noSheet = require('./_nosheet.js');
const fs = require('fs');
const path = require('path');
const ROOT = path.resolve(__dirname, '..');
const PLAYWRIGHT = process.env.PLAYWRIGHT_MODULE || 'playwright';
const CHROMIUM = process.env.CHROMIUM_PATH || undefined;
const PORT = Number(process.env.PORT || 8931);
const U = `http://localhost:${PORT}/final.html`;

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

/* 선지별 오개념이 실제로 들어 있는 회차·문항을 답지에서 찾는다.
   회차를 이름으로 박아 두면, 그 회차의 답지가 바뀌었을 때 검사가
   «없어서 통과» 로 조용히 넘어간다. 자료를 보고 고른다. */
function pickTarget() {
  for (const f of fs.readdirSync(path.join(ROOT, 'answers'))) {
    if (!f.endsWith('.json')) continue;
    const id = f.slice(0, -5);
    const qs = JSON.parse(fs.readFileSync(path.join(ROOT, 'answers', f), 'utf8')).questions || {};
    for (const k of Object.keys(qs).sort((a, b) => a - b)) {
      const mis = qs[k].misconceptions;
      if (mis && Object.keys(mis).length) return { id, q: Number(k), mis };
    }
  }
  return null;
}

(async () => {
  const T = pickTarget();
  if (!T) { console.log('실패: 선지별 오개념이 있는 문항이 답지에 하나도 없다'); process.exit(1); }
  const LECS = new Set(fs.readdirSync(ROOT).filter(x => /^lec-\d+.*\.html$/.test(x)));
  console.log(`대상: ${T.id} ${T.q}번 (선지별 오개념 ${Object.keys(T.mis).join('·')})`);

  const browser = seal(await chromium.launch({ executablePath: CHROMIUM, args: ['--no-sandbox'] }));
  await noSheet(browser);
  const page = await browser.newPage();
  await page.setViewportSize({ width: 900, height: 1400 });
  const errs = [];
  page.on('pageerror', e => errs.push(e.message));

  await page.goto(U, { waitUntil: 'networkidle' });
  await page.waitForTimeout(700);

  // 대상 문항은 «오개념이 적힌 번호» 로 틀리고, 그다음 문항은 무응답으로 둔다.
  const badPick = Number(Object.keys(T.mis).sort()[0]);
  const blankQ = await page.evaluate(([examId, q, pick]) => {
    localStorage.clear();
    openExam(examId);
    document.getElementById('nm').value = '카드보기';
    for (let i = 1; i <= cur.nQ; i++) {
      const acc = (cur.multi && cur.multi[i]) || [cur.key[i - 1]];
      setAns(i, acc[0] || 1);
    }
    setAns(q, pick);
    const blank = q === cur.nQ ? q - 1 : q + 1;
    setAns(blank, 0);            // 무응답
    scoreAuto();
    return blank;
  }, [T.id, T.q, badPick]);
  await page.waitForTimeout(2500);

  const got = await page.evaluate(([q, blank]) => {
    const card = c => document.querySelector(`.wb-card[data-q="${c}"]`);
    const A = card(q), B = card(blank);
    const pick = A && A.querySelector('.wb-pick');
    const lec = A && A.querySelector('.wb-lec');
    return {
      pickText: pick ? pick.textContent.trim() : '',
      pickHead: pick ? (pick.querySelector('b') || {}).textContent || '' : '',
      lecHref: lec ? lec.getAttribute('href') : '',
      lecText: lec ? lec.textContent.trim() : '',
      blankPick: B ? !!B.querySelector('.wb-pick') : null,
      blankHead: B ? (B.querySelector('.wb-head .wb-first') || {}).textContent || '' : '',
      why: A ? [].slice.call(A.querySelectorAll('.wb-why b')).map(b => b.textContent) : [],
      otext: A ? !!A.querySelector('details.wb-otext') : false,
      stem: A ? ((A.querySelector('.wb-ostem') || {}).textContent || '') : '',
      nCh: A ? A.querySelectorAll('.wb-ochoices li').length : 0,
      mine: A ? ((A.querySelector('.wb-ochoices li.is-mine') || {}).textContent || '') : '',
      key: A ? ((A.querySelector('.wb-ochoices li.is-key') || {}).textContent || '') : '',
    };
  }, [T.q, blankQ]);

  const want = T.mis[String(badPick)].replace(/\s+/g, '');
  chk('고른 번호의 오답 해설이 카드에 선다',
    got.pickText.replace(/\s+/g, '').includes(want), true);
  chk('그 줄이 고른 번호를 이름으로 부른다',
    /고른\s*[①②③④]/.test(got.pickHead), true);
  chk('무응답 문항에는 그 줄이 없다', got.blankPick, false);
  chk('무응답이라고 적혀 있다', /무응답/.test(got.blankHead), true);
  chk('강의 문이 선다', !!got.lecHref, true);
  /* 2026-12-22 부터 주소 뒤에 절(#s03)이 붙을 수 있다 — 파일과 절을 갈라 **둘 다** 본다. */
  const secIn = {};
  const hasSec = h => {
    const [f, a] = String(h).split('#');
    if (!LECS.has(f)) return false;
    if (!a) return true;
    if (!secIn[f]) secIn[f] = fs.readFileSync(path.join(ROOT, f), 'utf8');
    return new RegExp(`<div class="sec[^>]*\\sid="${a}"`).test(secIn[f]);
  };
  chk('강의 주소가 실제로 있는 파일이다', LECS.has(got.lecHref.split('#')[0]), true);
  chk('절이 적혀 있으면 그 절이 강의에 실제로 있다', hasSec(got.lecHref), true);
  chk('강의 문이 강의 이름을 부른다', /강의 보기/.test(got.lecText), true);
  chk('아랫줄은 「흔한 실수」로 이름이 갈린다',
    got.why.every(t => !/^왜 틀렸나/.test(t)), true);
  /* 크롭 그림 한 장만으로는 세 가지가 안 된다 — 그림이 못 뜨면 문항을 아예 못 보고,
     크롭이 원본의 그래프·표를 잃은 회차에서는 풀 자료가 없고, 숫자를 옮겨 적을 수 없다.
     답지에 원문이 남은 회차는 글로도 싣는다. */
  chk('원문을 글로도 싣는다', got.otext, true);
  chk('그 글이 비어 있지 않다', got.stem.length > 10, true);
  chk('보기 넷을 함께 싣는다', got.nCh, 4);
  chk('고른 보기에 이름표가 붙는다', /고른 것/.test(got.mine), true);
  chk('정답 보기에 이름표가 붙는다', /정답/.test(got.key), true);
  chk('고른 것과 정답이 서로 다른 보기다', got.mine !== got.key, true);
  /* ── «되풀이되는 오개념» 칸의 강의 문 (2026-12-10 점검 lec-sys-1) ──────────
     이 칸만 글자 겹침(lecForType)으로 강의를 골라, 손으로 이은 표(PAIRLEC·TYPELEC)
     를 건너뛰었다 — 격자에너지가 보어 모형으로 열렸다. 다른 칸과 같이 lecFor.
     2026-12-22: 링크가 절까지 가게 되어(lecHref) 견줄 것이 바뀌었다. 대신 절을 뗀
     주소가 lecFor 와 같은지도 함께 본다 — 원래 지키던 것은 그대로 지킨다. */
  const mis = await page.evaluate(() => {
    const ex = FINAL_EXAMS.filter(e => e.type && e.area && e.nQ);
    let A = null, B = null;
    for (let i = 0; i < ex.length && !A; i++) for (let j = i + 1; j < ex.length && !A; j++) {
      const shared = ex[i].type.filter(t => t && ex[j].type.indexOf(t) >= 0 && TYPELEC[t]);
      if (shared.length >= 3) { A = ex[i]; B = ex[j]; }
    }
    if (!A) return null;
    const blank = e => { const a = []; for (let q = 1; q <= e.nQ; q++) a.push(0); return a; };
    const oc = window.curName, oh = window.histOf;
    window.curName = () => '가짜학생';
    window.histOf = () => [{ e: A, r: { ans: blank(A) } }, { e: B, r: { ans: blank(B) } }];
    let out = null;
    try {
      const rows = repeatedMisses(A);
      const html = misconceptionSec(A);
      const d = document.createElement('div'); d.innerHTML = html;
      const hrefs = [...d.querySelectorAll('a')].map(a => a.getAttribute('href'));
      out = { n: rows.length, hasArea: rows.every(r => typeof r.area === 'string'),
              files: rows.map(r => lecFor(r.area, r.ty)).filter(Boolean),
              want: rows.map(r => lecHref(r.area, r.ty)).filter(Boolean), got: hrefs };
    } finally { window.curName = oc; window.histOf = oh; }
    return out;
  });
  chk('되풀이 오개념 칸이 그려진다', !!(mis && mis.n), true);
  chk('되풀이 오개념 줄이 영역을 들고 온다', !!(mis && mis.hasArea), true);
  chk('되풀이 오개념의 강의 문 == lecHref(영역, 유형)', mis ? JSON.stringify(mis.got) : '', mis ? JSON.stringify(mis.want) : 'x');
  chk('절을 떼면 lecFor(영역, 유형) 과 같은 강의다',
    mis ? JSON.stringify(mis.got.map(h => h.split('#')[0])) : '', mis ? JSON.stringify(mis.files) : 'x');

  /* ── 강의 맨 위가 아니라 그 절로 ─────────────────────────────────────── */
  const secs = await page.evaluate(() => {
    const hrefs = {}, moved = [];
    FINAL_EXAMS.forEach(e => { for (let i = 0; i < e.nQ; i++) {
      const a = (e.area || [])[i] || '', t = (e.type || [])[i] || '';
      const f = lecFor(a, t), h = lecHref(a, t);
      if (!f) { if (h) moved.push(a + '|' + t); continue; }
      if (h.split('#')[0] !== f) moved.push(a + '|' + t);
      hrefs[h] = (hrefs[h] || 0) + 1;
    } });
    const k = Object.keys(LECSEC).find(x => x.indexOf('|') < 0 && TYPELEC[x]);
    const keep = LECSEC[k], file = TYPELEC[k];
    LECSEC[k] = '999#s01'; const stale = lecHref('', k); LECSEC[k] = keep;
    return { hrefs, moved, stale, file, fresh: lecHref('', k), keep,
             odd: ['constructor', '__proto__', 'toString'].map(t => { try { lecHref('', t); return 'ok'; } catch (e) { return e.message; } }) };
  });
  const all = Object.keys(secs.hrefs);
  const nQ = f => all.filter(f).reduce((s, h) => s + secs.hrefs[h], 0);
  chk('절을 붙여도 강의는 그대로다', secs.moved, []);
  chk('모든 문항의 강의 주소가 실제로 있는 절을 가리킨다', all.filter(h => !hasSec(h)), []);
  chk('문항 열에 여덟은 절까지 간다', nQ(h => h.includes('#')) / nQ(() => true) > 0.8, true);
  chk('절을 못 고른 개념은 맨 위로 간다', nQ(h => !h.includes('#')) > 0, true);
  chk('표대로 절이 붙는다', secs.fresh, secs.file + secs.keep.slice(3));
  chk('강의 번호가 어긋난 칸은 버리고 맨 위로 연다', secs.stale, secs.file);
  chk('엉뚱한 이름에도 멈추지 않는다', secs.odd, ['ok', 'ok', 'ok']);

  chk('JS 오류 없음', errs, []);

  await browser.close();
  console.log(fail ? `\n실패 ${fail}건` : '\n결과: 전부 통과');
  process.exit(fail ? 1 : 0);
})();
