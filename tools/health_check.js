#!/usr/bin/env node
/* ============================================================
   세 앱의 창구가 실제로 대답하는지 확인한다
   ------------------------------------------------------------
   DT 는 한 해 내내 대답하지 않고 있었다. 통합 셸이 JSONP 로 부르는데 저쪽이
   콜백을 무시하고 순수 JSON 을 줘서, 받는 쪽 브라우저가 그걸 자바스크립트로
   실행하려다 죽었다. 화면에는 '…' 와 '—' 만 남았고, 그게 '아직 불러오는 중'
   인지 '고장' 인지 알 길이 없어 아무도 눈치채지 못했다.

   사람이 화면을 봐야 아는 고장은 안 고쳐진다. 기계가 매일 본다.

   여기서 보는 것 — 셸이 실제로 부르는 방식 그대로다:
     · 응답이 오는가 (시간 초과 아닌가)
     · **JSONP 로 감싸 주는가** (이것 하나가 그 한 해를 만들었다)
     · 감싼 안쪽이 ok:true 인가
     · 셸이 읽는 열쇠가 실제로 들어 있는가

   개인 정보는 찍지 않는다 — 로그는 공개된 곳에 남는다.

   ── 같은 소식을 두 번 말하지 않는다 ──────────────────────────────
   매일 도는 검사가 매일 실패하면, 깃허브가 매일 아침 메일을 보낸다. 그런데
   이틀째부터 그 메일에는 **새 소식이 없다.** 새 소식이 없는 알림이 쌓이면
   사람이 알림을 안 보게 되고, 그러면 진짜가 와도 안 본다 — 알림을 켠 뜻이
   사라진다. 실제로 배포 열쇠가 죽은 이틀 동안 같은 메일이 두 번 왔다.

   그래서 지난번 결과를 들고 있다가 **바뀐 것만** 빨간불로 낸다.

     처음 고장 났다        → 빨간불 (메일)
     어제도 그랬다         → 초록불 + 경고 줄 (메일 없음)
     이레가 지나도 그대로  → 빨간불 한 번 더 (잊지 않게)
     고쳐졌다              → 초록불, 통나무에만 적는다

   지난번 결과는 --state 파일에 담는다. 파일이 없으면 '처음' 으로 친다 —
   한 번은 더 알리게 되지만, 조용히 넘기는 것보다 낫다.

   ── 공개 백업이 오늘도 왔는가 · 마지막 저장이 언제인가 (2026-12-10) ────
   저장소의 backup/<날짜>.json 만 읽는다 — 창구를 안 두드리고 백업 내용도 안
   바꾼다. 백업 토큰이 만료되거나 앱스크립트 트리거가 멈추면 백업은 **조용히**
   끊기고, 그 사실은 앱스크립트 실행 기록에만 남는다. 그래서 여기서 센다.

     마지막 백업이 이틀 넘게 전이다 → 고장(«공개 백업»)
     마지막 새 채점 저장이 언제인가 → 요약에 한 줄(시험이 없는 주는 0건이
                                        정상이라 고장으로 치지 않는다 · 2주 넘으면
                                        노란 줄만)

   실행:  node tools/health_check.js [--state <파일>]
          DEPLOY_KEY=ok|dead|error|unset  배포 열쇠 판정을 밖에서 받는다(선택)
          DEPLOY_WHY=…                    error 일 때 까닭 한 줄
          GS_SYNC=same|behind|pending|unknown  main 의 .gs 가 배포된 것과 같은가
          GS_WHY=…                        behind 일 때 까닭 한 줄
          LIVE_SYNC=ok|drift              서비스되는 화면이 저장소와 같은지(선택)
          LIVE_WHY=…                      drift 일 때 어긋난 것
          BACKUP_IN_REPO=1|0              공개 백업을 볼지(백업을 옮기면 0)
   ============================================================ */
'use strict';

const fs = require('fs');

const QUIET_DAYS = 7;      // 같은 고장을 다시 짚기까지

/* 지난번과 견줘 **알릴 것이 있는지**만 정한다. 다른 것은 아무것도 안 한다 —
   그래야 검사가 이 판단을 창구 없이 그대로 확인할 수 있다. */
function decide(prev, bad, now) {
  const prevBad = (prev && prev.bad) || {};
  const nowIso = new Date(now).toISOString();
  const fresh = bad.filter(function (n) { return !(n in prevBad); });

  const lastAlert = prev && prev.alertedAt ? Date.parse(prev.alertedAt) : 0;
  const stale = bad.length > 0 && lastAlert > 0 &&
                (now - lastAlert) >= QUIET_DAYS * 86400000;

  const ring = fresh.length > 0 || stale;
  const nextBad = {};
  bad.forEach(function (n) { nextBad[n] = prevBad[n] || nowIso; });

  return {
    ring: ring,
    fresh: fresh,
    why: fresh.length ? '새로 고장났다'
       : stale ? '고장이 이레 넘게 이어진다'
       : bad.length ? '어제도 그랬다 — 다시 알리지 않는다'
       : '모두 정상',
    state: {
      at: nowIso,
      bad: nextBad,
      /* 고친 뒤에는 지워 둔다. 다음에 무엇이 깨지든 곧바로 알리게 된다. */
      alertedAt: !bad.length ? null : (ring ? nowIso : (prev && prev.alertedAt) || nowIso),
    },
  };
}

/* ── 공개 백업 · 저장 공백 ──────────────────────────────────────────
   names: backup/ 의 파일 이름들('2026-12-10.json'), latest: 가장 최근 파일의 내용.
   판단만 한다 — 파일을 읽는 것은 아래 실행부가 한다(검사가 이 규칙을 그대로 잰다).
   개인 정보는 안 꺼낸다: 날짜·건수만 센다. */
const BACKUP_LATE_DAYS = 2;     // 마지막 백업이 이만큼 전이면 고장
const SAVE_QUIET_DAYS = 14;     // 새 채점 저장이 이만큼 없으면 노란 줄(고장 아님)
const DAY_MS = 86400000;

function kstDay(ms) {             // KST 날짜 'YYYY-MM-DD'
  return new Date(ms + 9 * 3600000).toISOString().slice(0, 10);
}
function daysBetween(a, b) {      // 'YYYY-MM-DD' 둘 사이 날 수
  return Math.round((Date.parse(b + 'T00:00:00Z') - Date.parse(a + 'T00:00:00Z')) / DAY_MS);
}

function backupSignal(names, latest, now) {
  const days = (names || []).map(function (n) { return (String(n).match(/^(\d{4}-\d{2}-\d{2})\.json$/) || [])[1]; })
    .filter(Boolean).sort();
  const today = kstDay(now);
  const out = { bad: null, warn: null, lines: [] };
  if (!days.length) {
    out.bad = { name: '공개 백업', why: 'backup/ 에 백업 파일이 하나도 없다' };
    return out;
  }
  const last = days[days.length - 1];
  const gap = daysBetween(last, today);
  out.lines.push('마지막 공개 백업 ' + last + (gap <= 0 ? ' (오늘)' : ' (' + gap + '일 전)'));
  if (gap >= BACKUP_LATE_DAYS) {
    out.bad = { name: '공개 백업',
      why: '마지막 백업이 ' + last + ' — ' + gap + '일째 안 왔다(백업 토큰 만료나 앱스크립트 트리거 멈춤을 본다 · ' +
           '백업을 다른 저장소로 옮겼다면 health.yml 의 BACKUP_IN_REPO 를 0 으로)' };
  }
  const rows = (latest && Array.isArray(latest.rows)) ? latest.rows : [];
  let lastSaved = '';
  rows.forEach(function (r) { const v = r && typeof r.saved === 'string' ? r.saved : ''; if (v > lastSaved) lastSaved = v; });
  if (lastSaved && !isNaN(Date.parse(lastSaved))) {
    const savedDay = kstDay(Date.parse(lastSaved));
    const quiet = daysBetween(savedDay, today);
    out.lines.push('마지막 새 채점 저장 ' + savedDay + ' (' + (quiet <= 0 ? '오늘' : quiet + '일 전') + ') · 백업 ' + rows.length + '건');
    if (quiet >= SAVE_QUIET_DAYS) {
      out.warn = quiet + '일째 새 채점 저장이 없다 — 그동안 채점을 안 했으면 정상, 했는데도 이렇다면 시트 저장을 본다';
    }
  } else if (latest) {
    out.lines.push('백업 ' + rows.length + '건 · 저장 시각 칸이 없다');
  }
  return out;
}

/* ── 세 저장소가 함께 쓰는 자가 갈리지 않았나 (2026-12-10 · 점검 ops-12) ──────
   같은 이름의 자가 저장소마다 따로 고쳐져 한쪽에만 들어간 고침이 있었다(ci_deps).
   글자까지 같아야 하는 자들을 매일 한 번 DT · KMChC 의 공개 사본과 견준다. 갈리면
   노란 줄만 남긴다(메일은 안 간다) — 고장이 아니라 «맞춰 둘 것» 이다. */
const SHARED_TOOLS = ['ci_deps.py', 'ci_steps.py', 'font_block.py', 'input_labels.py', 'js_syntax.py'];
const SHARED_REPOS = ['DT', 'KMChC'];
function sharedDrift(local, remote) {
  /* local: {이름: 글}, remote: {저장소: {이름: 글|null}} → 갈린 [저장소 · 이름] 목록.
     저쪽에 없는 자(null)는 안 센다 — 그 저장소가 안 쓰는 것이다. */
  const out = [];
  Object.keys(remote).sort().forEach(function (repo) {
    SHARED_TOOLS.forEach(function (n) {
      const r = remote[repo][n];
      if (r == null || local[n] == null) return;
      if (r !== local[n]) out.push(repo + ' · tools/' + n);
    });
  });
  return out;
}

module.exports = { decide: decide, QUIET_DAYS: QUIET_DAYS, backupSignal: backupSignal,
                   sharedDrift: sharedDrift, SHARED_TOOLS: SHARED_TOOLS,
                   BACKUP_LATE_DAYS: BACKUP_LATE_DAYS, SAVE_QUIET_DAYS: SAVE_QUIET_DAYS };

const EP = {
  파이널: 'https://script.google.com/macros/s/AKfycbxGmSCkip0cQCyOH_JA2SiAMSxri00XObLmHyXlyXwxhG7u7w-x0FH02VN4DQySiUsv9Q/exec',
  DT:     'https://script.google.com/macros/s/AKfycbzvFaPXgEgCBQ8HowtP8tPTtdiIVFtmZSUf0KFXUOVOh3ektrFMkz4KSR4I52LDBzB8rw/exec',
  KMChC:  'https://script.google.com/macros/s/AKfycbxdD_pKlNZaHyce2mUsDcmTspMW4uh--wOr3MggvDABEDs7n64re6DLYEVOlh8ANE9-/exec',
};

/* 셸이 부르는 창구를 그대로. key 는 응답에 반드시 있어야 하는 열쇠다. */
const CHECKS = [
  { app: '파이널', action: 'all',       key: 'rows' },
  { app: 'DT',     action: 'names',     key: 'classes' },
  { app: 'DT',     action: 'pending',   key: 'pending' },
  { app: 'DT',     action: 'passed',    key: 'passed' },
  { app: 'DT',     action: 'absentees', key: 'absentees' },
  { app: 'DT',     action: 'cohortmis', key: 'rows' },
  { app: 'KMChC',  action: 'names',     key: 'students' },
];

const CB = '__health';
const TIMEOUT = 25000;

async function ask(app, action) {
  const url = EP[app] + '?action=' + encodeURIComponent(action) + '&callback=' + CB;
  const ac = new AbortController();
  const t = setTimeout(() => ac.abort(), TIMEOUT);
  try {
    const r = await fetch(url, { signal: ac.signal, redirect: 'follow' });
    return { status: r.status, text: await r.text() };
  } finally { clearTimeout(t); }
}

function arg(flag) {
  const i = process.argv.indexOf(flag);
  return i > 0 ? process.argv[i + 1] : null;
}
function readState(path) {
  if (!path) return null;
  try { return JSON.parse(fs.readFileSync(path, 'utf8')); } catch (e) { return null; }
}
function writeState(path, st) {
  if (!path) return;
  try { fs.writeFileSync(path, JSON.stringify(st, null, 2) + '\n'); } catch (e) {}
}
/* 실행 요약(초록불이어도 보이는 자리)에 늘 적어 둔다. 메일이 안 오는 대신
   여기는 채워 두어야, 궁금할 때 한 곳만 열면 된다. */
function summary(lines) {
  const f = process.env.GITHUB_STEP_SUMMARY;
  if (!f) return;
  try { fs.appendFileSync(f, lines.join('\n') + '\n'); } catch (e) {}
}

/* 검사에서 require 로 불러 판단 규칙만 확인한다 — 그때 창구를 두드리면 안 된다. */
if (require.main === module) (async () => {
  const bad = [];
  for (const c of CHECKS) {
    const name = c.app + ' · ' + c.action;
    let res;
    try { res = await ask(c.app, c.action); }
    catch (e) {
      bad.push({ name: name, why: '응답 없음 (' + (e.name === 'AbortError' ? '시간 초과' : e.message) + ')' });
      console.log('  ✗ ' + name + ' — 응답 없음'); continue;
    }
    if (res.status !== 200) {
      bad.push({ name: name, why: 'HTTP ' + res.status });
      console.log('  ✗ ' + name + ' — HTTP ' + res.status); continue;
    }
    const body = res.text.trim();
    /* 여기가 이 검사의 이유다. 콜백으로 안 감싸면 셸의 <script> 가 이 응답을
       자바스크립트로 실행하려다 죽는다 — 저쪽은 200 을 주고 있어서 겉으로는
       멀쩡해 보인다. */
    if (!body.startsWith(CB + '(')) {
      bad.push({ name: name, why: 'JSONP 로 안 감쌌다 (셸이 못 읽는다)' });
      console.log('  ✗ ' + name + ' — JSONP 로 안 감쌌다'); continue;
    }
    let j;
    try { j = JSON.parse(body.slice(CB.length + 1).replace(/\);?$/, '')); }
    catch (e) { bad.push({ name: name, why: '감싼 안쪽이 JSON 이 아니다' });
                console.log('  ✗ ' + name + ' — 안쪽이 JSON 이 아니다'); continue; }
    if (!j || j.ok !== true) {
      bad.push({ name: name, why: 'ok:true 가 아니다 (' + ((j && j.error) || '이유 없음') + ')' });
      console.log('  ✗ ' + name + ' — ok 가 아니다'); continue;
    }
    if (!(c.key in j)) {
      bad.push({ name: name, why: "'" + c.key + "' 열쇠가 없다 (셸이 읽는 자리다)" });
      console.log('  ✗ ' + name + " — '" + c.key + "' 없음"); continue;
    }
    // 개인 정보는 찍지 않는다. 크기만 적는다.
    const v = j[c.key];
    const size = Array.isArray(v) ? v.length + '건'
               : (v && typeof v === 'object') ? Object.keys(v).length + '항목' : '있음';
    console.log('  ✓ ' + name + ' · ' + size);
  }

  /* 배포 열쇠 판정은 밖(워크플로)에서 받는다 — 여기서 clasp 를 부르지 않는다.
     워크플로는 `clasp deployments` 로 **구글에 실제로 묻는다**(12/10 전에는 구글에
     안 묻는 clasp status 라 죽은 열쇠에도 «살아 있음» 이었다). */
  const key = process.env.DEPLOY_KEY || '';
  if (key === 'dead') {
    bad.push({ name: '배포 열쇠',
      why: 'clasp 인증 만료(invalid_grant) — .gs 를 고쳐도 앱스크립트에 안 올라간다 · AUTODEPLOY.md 의 «열쇠가 만료됐을 때»' });
    console.log('  ✗ 배포 열쇠 — 만료');
  } else if (key === 'error') {
    bad.push({ name: '배포 열쇠',
      why: '구글에 배포 목록을 못 물었다(두 번) — ' + (process.env.DEPLOY_WHY || '까닭 모름').trim() });
    console.log('  ✗ 배포 열쇠 — 확인 실패');
  } else if (key === 'unset') {
    console.log('  · 배포 열쇠 — 시크릿 미설정(건너뜀)');
  } else if (key === 'ok') {
    console.log('  ✓ 배포 열쇠 · 살아 있음 (구글에 물어 확인)');
  }

  /* main 의 .gs 가 운영 배포와 같은가 — 9/7~11/16 에 .gs 가 두 달 넘게 안 올라간
     일을 이 점검은 «정상» 으로 지나쳤다. */
  const gs = process.env.GS_SYNC || '';
  if (gs === 'behind') {
    bad.push({ name: '배포 밀림', why: (process.env.GS_WHY || 'main 의 .gs 가 운영 배포와 다르다').trim() });
    console.log('  ✗ 배포 밀림 — main 의 .gs 가 안 올라갔다');
  } else if (gs === 'same') {
    console.log('  ✓ 운영 배포 · main 의 .gs 와 같음');
  } else if (gs === 'pending') {
    console.log('  · 운영 배포 — 두 시간 안에 고친 .gs 라 배포를 기다리는 중');
  } else if (gs === 'unknown') {
    console.log('  · 운영 배포 — 어느 커밋인지 못 읽었다(손으로 배포했거나 설명이 다르다)');
  }

  /* 서비스되는 화면이 저장소와 같은지도 밖(워크플로)에서 받는다.
     "고쳤다" 와 "실제로 그렇게 돌고 있다" 가 어긋나면 그것도 고장이다 —
     오히려 조용해서 더 오래 간다. */
  const live = process.env.LIVE_SYNC || '';
  if (live === 'drift') {
    const lw = (process.env.LIVE_WHY || '').trim();
    bad.push({ name: '배포 반영',
      why: '서비스되는 화면이 저장소와 다르다 — 고친 것이 학부모 화면에 안 갔다' + (lw ? ' (' + lw + ')' : '') });
    console.log('  ✗ 배포 반영 — 저장소와 다름');
  } else if (live === 'ok') {
    console.log('  ✓ 배포 반영 · 저장소와 같음');
  }

  /* 공개 백업 · 저장 공백 — 저장소 파일만 읽는다. */
  let bk = null;
  if ((process.env.BACKUP_IN_REPO || '1') !== '0') {
    const path = require('path');
    const dir = path.join(__dirname, '..', 'backup');
    let names = [];
    try { names = fs.readdirSync(dir).filter(function (n) { return /^\d{4}-\d{2}-\d{2}\.json$/.test(n); }).sort(); } catch (e) { names = []; }
    let latest = null;
    if (names.length) {
      try { latest = JSON.parse(fs.readFileSync(path.join(dir, names[names.length - 1]), 'utf8')); } catch (e) { latest = null; }
    }
    bk = backupSignal(names, latest, Date.now());
    if (bk.bad) { bad.push(bk.bad); console.log('  ✗ ' + bk.bad.name + ' — ' + bk.bad.why); }
    bk.lines.forEach(function (l) { console.log('  · ' + l); });
    if (bk.warn) console.log('::warning title=저장 공백::' + bk.warn);
  } else {
    console.log('  · 공개 백업 — 다른 저장소로 옮겼다(BACKUP_IN_REPO=0) · 건너뜀');
  }

  /* 함께 쓰는 자 — 공개 저장소의 사본만 읽는다(창구를 안 두드린다). */
  let drift = null;
  try {
    const path = require('path');
    const local = {}, remote = {};
    SHARED_TOOLS.forEach(function (n) {
      try { local[n] = fs.readFileSync(path.join(__dirname, n), 'utf8'); } catch (e) { local[n] = null; }
    });
    for (const repo of SHARED_REPOS) {
      remote[repo] = {};
      for (const n of SHARED_TOOLS) {
        const ac = new AbortController(); const t = setTimeout(() => ac.abort(), 15000);
        try {
          const r = await fetch('https://raw.githubusercontent.com/Chemistreal/' + repo + '/main/tools/' + n, { signal: ac.signal });
          remote[repo][n] = r.status === 200 ? await r.text() : null;
        } catch (e) { remote[repo][n] = null; } finally { clearTimeout(t); }
      }
    }
    drift = sharedDrift(local, remote);
    const seen = SHARED_REPOS.reduce(function (a, r) {
      return a + SHARED_TOOLS.filter(function (n) { return remote[r][n] != null; }).length; }, 0);
    if (!seen) {
      console.log('  · 함께 쓰는 자 — DT·KMChC 사본을 못 받아 견주지 못했다');
    } else if (drift.length) {
      console.log('::warning title=함께 쓰는 자가 갈렸다::' + drift.join(', ') +
                  ' — exam 의 것과 글자가 다르다. 한쪽에만 고친 것이 있는지 보고 맞춘다.');
    } else {
      console.log('  ✓ 함께 쓰는 자 ' + SHARED_TOOLS.length + '개 · 세 저장소가 같음');
    }
  } catch (e) { drift = null; }

  const statePath = arg('--state');
  const d = decide(readState(statePath), bad.map(b => b.name), Date.now());
  writeState(statePath, d.state);

  const lines = ['## 앱 창구 점검', ''];
  if (bad.length) {
    console.log('\n대답하지 않는 곳 ' + bad.length + '개:');
    bad.forEach(b => console.log('  · ' + b.name + ' — ' + b.why));
    console.log('\n이 상태면 통합 셸(hub.html)의 해당 칸이 비어 있습니다.');
    lines.push('대답하지 않는 곳 **' + bad.length + '개**', '');
    bad.forEach(b => lines.push('- `' + b.name + '` — ' + b.why));
  } else {
    console.log('\n모든 창구 정상 (' + CHECKS.length + '개)');
    lines.push('모든 창구 정상 (' + CHECKS.length + '개)');
  }
  if (bk && bk.lines.length) lines.push('', '**백업·저장** — ' + bk.lines.join(' · '));
  if (drift && drift.length) lines.push('', '**함께 쓰는 자가 갈렸다**(노란 줄) — ' + drift.join(' · '));
  lines.push('', '_' + d.why + '_');
  summary(lines);

  if (d.ring) {
    /* ::error:: 를 붙여야 실행 화면 맨 위에 뜬다. 메일 본문에도 이 줄이 간다. */
    /* 메일 본문에는 이 줄만 간다 — 이름만 있으면 «시간 초과» 인지 «열쇠 만료» 인지
       실행 화면을 열어야 알았다. 까닭을 같이 적는다(새로 고장난 것을 앞에). */
    const order = bad.slice().sort(function (a, b) {
      return (d.fresh.indexOf(b.name) >= 0) - (d.fresh.indexOf(a.name) >= 0);
    });
    console.log('::error title=앱 창구 점검::' + d.why + ' — ' +
                order.map(b => b.name + ' (' + b.why + ')').join(' · '));
    process.exit(1);
  }
  if (bad.length) {
    /* 빨간불은 안 낸다(=메일이 안 간다). 그래도 실행 화면에는 노란 줄로 남는다. */
    console.log('::warning title=아직 고장난 채::' + bad.map(b => b.name).join(', ') +
                ' — 이미 알린 것이라 다시 알리지 않습니다(' + QUIET_DAYS + '일 뒤 한 번 더).');
  }
})().catch(e => { console.error('점검 자체가 실패:', e.message); process.exit(1); });
