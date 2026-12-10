/* ============================================================
   같은 소식을 두 번 말하지 않는다
   ------------------------------------------------------------
   매일 도는 점검이 매일 실패하면 매일 아침 메일이 온다. 그런데 이틀째부터
   그 메일에는 **새 소식이 없다.** 새 소식 없는 알림이 쌓이면 사람이 알림을
   안 보게 되고, 그러면 진짜가 와도 안 본다 — 알림을 켠 뜻이 사라진다.
   실제로 배포 열쇠가 죽은 이틀 동안 같은 메일이 두 번 왔다.

   그래서 지키는 것:
   - 처음 고장 나면 알린다
   - 어제도 같은 고장이면 **안 알린다**
   - 고장이 하나 더 늘면 그건 새 소식이니 알린다
   - 이레가 지나도 그대로면 한 번 더 알린다(잊지 않게)
   - 고쳐졌다가 다시 깨지면 다시 알린다 — '이미 알린 것' 으로 남으면 안 된다

   그리고 (2026-12-10)
   - 빨간불인 날에도 «이미 알렸다» 가 저장된다(health.yml 의 남기기가 always)
     — 이것이 빠져 10/5 부터 같은 고장을 날마다 «새로» 알렸다
   - 배포 열쇠는 구글에 실제로 묻는 `clasp deployments` 로 본다
     (`clasp status` 는 구글에 안 묻는다 — 죽은 열쇠에도 통과했다)
   - 공개 백업이 이틀째 안 오면 고장, 새 채점 저장 공백은 요약에만

   창구를 두드리지 않는다(규칙만 본다).

   실행:  node tests/health-quiet.js
   ============================================================ */
'use strict';
const fs = require('fs');
const path = require('path');
const { decide, QUIET_DAYS, backupSignal, BACKUP_LATE_DAYS, SAVE_QUIET_DAYS, sharedDrift, SHARED_TOOLS } = require('../tools/health_check.js');

let fail = 0;
const chk = (n, got, want) => {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  console.log((ok ? '  PASS  ' : '  FAIL  ') + n +
    (ok ? '' : `  → ${JSON.stringify(got)} (기대 ${JSON.stringify(want)})`));
  if (!ok) fail++;
};

const DAY = 86400000;
const T0 = Date.parse('2026-08-03T22:00:00.000Z');

console.log('── 처음과 그다음 ──');
{
  const d1 = decide(null, ['배포 열쇠'], T0);
  chk('처음 고장 나면 알린다', d1.ring, true);
  chk('무엇이 새것인지 적는다', d1.fresh, ['배포 열쇠']);

  const d2 = decide(d1.state, ['배포 열쇠'], T0 + DAY);
  chk('어제도 그랬으면 안 알린다', d2.ring, false);
  chk('그래도 고장은 들고 있다', Object.keys(d2.state.bad), ['배포 열쇠']);
  /* 언제부터 고장이었는지는 처음 본 날로 남아야 한다 — 매일 갱신하면
     '이레가 지났나' 를 영영 못 센다. */
  chk('처음 본 날을 안 덮는다', d2.state.bad['배포 열쇠'], d1.state.bad['배포 열쇠']);

  const d3 = decide(d2.state, ['배포 열쇠'], T0 + 2 * DAY);
  chk('사흘째도 조용하다', d3.ring, false);
}

console.log('\n── 새 소식이 생기면 ──');
{
  const d1 = decide(null, ['배포 열쇠'], T0);
  const d2 = decide(d1.state, ['배포 열쇠', 'KMChC · names'], T0 + DAY);
  chk('고장이 하나 늘면 알린다', d2.ring, true);
  chk('늘어난 것만 새것', d2.fresh, ['KMChC · names']);
}

console.log('\n── 이레가 지나면 ──');
{
  let st = decide(null, ['배포 열쇠'], T0).state;
  for (let i = 1; i < QUIET_DAYS; i++) {
    const d = decide(st, ['배포 열쇠'], T0 + i * DAY);
    if (d.ring) { chk(`${i}일째는 조용해야 한다`, d.ring, false); }
    st = d.state;
  }
  const last = decide(st, ['배포 열쇠'], T0 + QUIET_DAYS * DAY);
  chk('이레가 지나면 한 번 더 알린다', last.ring, true);
  chk('그 뒤 다시 조용해진다', decide(last.state, ['배포 열쇠'], T0 + (QUIET_DAYS + 1) * DAY).ring, false);
}

console.log('\n── 고쳐졌다가 다시 깨지면 ──');
{
  const d1 = decide(null, ['배포 열쇠'], T0);
  const ok = decide(d1.state, [], T0 + DAY);
  chk('고쳐지면 조용하다', ok.ring, false);
  chk('고장 목록이 빈다', ok.state.bad, {});
  /* 여기서 alertedAt 이 남아 있으면, 다음에 깨졌을 때 '이레가 안 지났다' 는
     이유로 조용히 넘어갈 수 있다. 고쳐진 순간 지워야 한다. */
  chk('알린 기록도 지운다', ok.state.alertedAt, null);
  const again = decide(ok.state, ['배포 열쇠'], T0 + 2 * DAY);
  chk('다시 깨지면 다시 알린다', again.ring, true);
}

console.log('\n── 망가진 기록에도 안 죽는다 ──');
{
  chk('빈 것', decide({}, ['A'], T0).ring, true);
  chk('bad 가 없을 때', decide({ at: 'x' }, ['A'], T0).ring, true);
  chk('alertedAt 이 쓰레기일 때', decide({ bad: { A: 'x' }, alertedAt: '???' }, ['A'], T0).ring, false);
  chk('아무 고장도 없으면 조용', decide(null, [], T0).ring, false);
}

console.log('\n── 빨간불인 날에도 상태를 남긴다 (health.yml) ──');
{
  const wf = fs.readFileSync(path.join(__dirname, '..', '.github', 'workflows', 'health.yml'), 'utf8');
  /* actions/cache 한 걸음은 판이 초록일 때만 저장한다 — 새 고장을 찾은 날(빨간불)
     «이미 알렸다» 가 사라져 다음 날 또 «새로 고장» 이 된다. */
  chk('한 걸음짜리 actions/cache 를 안 쓴다', /uses:\s*actions\/cache@/.test(wf), false);
  chk('되찾기(restore)가 있다', /uses:\s*actions\/cache\/restore@/.test(wf), true);
  const save = wf.split(/\n\s*- name:/).find(b => /actions\/cache\/save@/.test(b)) || '';
  chk('남기기(save)가 always 로 돈다', /if:\s*\$\{\{\s*always\(\)/.test(save), true);
  chk('남기기가 되찾기와 같은 파일을 남긴다', /path:\s*\.health-state\.json/.test(save), true);
  /* 구글에 안 묻는 명령으로는 죽은 열쇠를 못 가린다. */
  const run = wf.replace(/#.*$/gm, '');
  chk('배포 열쇠를 clasp status 로 재지 않는다', /clasp status/.test(run), false);
  chk('배포 열쇠를 clasp deployments 로 구글에 묻는다', /clasp deployments/.test(run), true);
  const cron = (wf.match(/cron:\s*'([^']+)'/) || [])[1] || '';
  chk('예약이 정각이 아니다(정각은 몰려 몇 시간씩 밀린다)', cron.split(/\s+/)[0] !== '0', true);
}

console.log('\n── 공개 백업 · 저장 공백 (파일만 읽는다) ──');
{
  const NOW = Date.parse('2026-12-10T00:00:00Z');          // KST 12-10 09:00
  const rows = [{ code: 'x', saved: '2026-11-22T13:16:40Z' }, { code: 'y', saved: '2026-11-20T01:00:00Z' }];
  const today = backupSignal(['2026-12-09.json', '2026-12-10.json'], { rows }, NOW);
  chk('오늘 백업이 있으면 고장이 아니다', today.bad, null);
  chk('어제까지만 있어도(하루 늦음) 고장이 아니다',
      backupSignal(['2026-12-09.json'], { rows }, NOW).bad, null);
  const late = backupSignal(['2026-12-07.json', '2026-12-08.json'], { rows }, NOW);
  chk('이틀째 안 오면 고장', late.bad && late.bad.name, '공개 백업');
  chk('고장 까닭에 마지막 날짜와 날 수가 있다', /2026-12-08.*2일째/.test(late.bad && late.bad.why), true);
  chk('까닭에 옮겼을 때 끄는 법이 있다', /BACKUP_IN_REPO/.test(late.bad && late.bad.why), true);
  chk('백업 파일이 하나도 없으면 고장', !!backupSignal([], null, NOW).bad, true);
  chk('백업이 아닌 파일 이름은 안 센다', backupSignal(['README.md', '2026-12-10.json'], { rows }, NOW).bad, null);
  chk('마지막 저장 날짜를 KST 로 적는다', today.lines.some(l => /마지막 새 채점 저장 2026-11-22 \(18일 전\)/.test(l)), true);
  chk('저장 공백이 2주를 넘으면 노란 줄', !!today.warn, true);
  chk('저장 공백은 고장으로 치지 않는다(시험 없는 주가 있다)', today.bad, null);
  const fresh = backupSignal(['2026-12-10.json'], { rows: [{ saved: '2026-12-09T05:00:00Z' }] }, NOW);
  chk('어제 저장이 있으면 노란 줄도 없다', fresh.warn, null);
  /* 로그는 공개된 곳에 남는다 — 코드·이름·답안은 줄에 안 나온다. */
  chk('요약 줄에 학생 코드가 안 나온다', today.lines.join(' ').includes('x') || today.lines.join(' ').includes('y'), false);
  chk('문턱 값', [BACKUP_LATE_DAYS, SAVE_QUIET_DAYS], [2, 14]);
}

console.log('\n── 세 저장소가 함께 쓰는 자 (사본만 견준다) ──');
{
  const local = { 'ci_deps.py': 'A', 'js_syntax.py': 'B', 'print_ink.py': 'C' };
  chk('같으면 아무것도 안 짚는다', sharedDrift(local, { DT: { 'ci_deps.py': 'A', 'js_syntax.py': 'B' } }), []);
  chk('글자가 다르면 짚는다', sharedDrift(local, { DT: { 'ci_deps.py': 'A2' }, KMChC: { 'js_syntax.py': 'B' } }), ['DT · tools/ci_deps.py']);
  chk('저쪽에 없는 자는 안 센다(그 저장소가 안 쓴다)', sharedDrift(local, { KMChC: { 'print_ink.py': null } }), []);
  chk('함께 쓰는 자 목록에 ci_deps 가 있다', SHARED_TOOLS.includes('ci_deps.py'), true);
  /* 지금 저장소의 사본이 실제로 있는지(이름이 바뀌면 조용히 안 견주게 된다) */
  chk('목록의 자가 이 저장소에 다 있다', SHARED_TOOLS.filter(n => !fs.existsSync(path.join(__dirname, '..', 'tools', n))), []);
}

console.log(fail ? `\n${fail}개 실패` : '\n모두 통과');
process.exit(fail ? 1 : 0);
