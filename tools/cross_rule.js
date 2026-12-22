#!/usr/bin/env node
/* ============================================================
   저장소 셋이 나눠 쓰는 규칙이 서로 같은가 — 허브 · DT · 학습진단(KMChC)
   ------------------------------------------------------------
   허브(hub.html)는 다른 두 저장소의 창구를 부르고, 그쪽 화면의 함수를 빌려 문자를
   짓고, 통과선·수업료·과목 이름을 **제 글로 한 벌 더** 들고 있다. 같은 저장소
   안이라면 자 하나가 두 벌을 견주지만, 저장소가 다르면 아무도 안 본다. 실제로
   그렇게 어긋났다.

     · 화학Ⅰ 심화(ch1s)를 허브만 몰라 상담지에 «ch1s» 가 글자 그대로 찍혔다
     · «같은 학교» 규칙이 갈려, DT 가 한 사람으로 묶은 학생을 허브는 둘로 봤다
     · «토 6시-9시» 를 한쪽만 못 읽어 3시간 반을 4시간 값으로 셌다

   여기서 견주는 것
     창구 주소 · 허브가 부르는 창구가 저쪽에 있는지 · 통과선 · 최근 며칠 ·
     과목 열쇠와 이름 · 회차 수(1부터 빠짐없이, 강의 띠가 받는 99회 안) ·
     수업료와 반 시간 읽기 · «같은 학교» 규칙 · 빌려 쓰는 함수 ·
     링크 꼴(DT 응시 · DT 성적표 · 학습진단 리포트 · 강의로 넘기는 from=dt)

   ⚠ 이 저장소의 CI 는 다른 저장소를 **공개 주소로** 읽는다(열쇠가 없다). 깃허브가
     느리거나 저쪽 파일 이름이 바뀌어 못 읽는 날이 있다. 그것은 규칙이 어긋난 것이
     아니므로 **경고로 끝낸다**(0). 읽었는데 어긋나면 빨간불이다(1).
   ⚠ 창구(앱스크립트)는 부르지 않는다. 저장소에 올라온 글만 읽는다.

       node tools/cross_rule.js                     # 본다
       node tools/cross_rule.js --check             # 어긋나면 빨간불 (CI용)
       DT_DIR=../dt KMCHC_DIR=../kmchc node tools/cross_rule.js   # 옆에 받아 둔 사본으로

   규칙 하나하나가 참·거짓을 가리는지는 tests/cross-rule.js 가 본다(망 없이).
   ============================================================ */
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const ROOT = path.join(__dirname, '..');
const RAW = 'https://raw.githubusercontent.com/Chemistreal/';
const FILES = {
  DT: ['apps-script.gs', 'pending.html', 'materials.json', 'exam.html', 'report.html'],
  KMChC: ['AppsScript_GitHub빠른조회_정리본.gs', 'index.html', 'report.html'],
};
const DIR_ENV = { DT: 'DT_DIR', KMChC: 'KMCHC_DIR' };

/* 이름으로 함수 몸을 오려 낸다(중괄호를 센다). 없으면 ''. */
function cutFn(src, name) {
  const at = src.search(new RegExp('^\\s*function ' + name + '\\(', 'm'));
  if (at < 0) return '';
  let d = 0;
  for (let j = src.indexOf('{', at); j < src.length; j++) {
    if (src[j] === '{') d++;
    else if (src[j] === '}' && --d === 0) return src.slice(at, j + 1).trim();
  }
  return '';
}
/* 오려 낸 함수들을 빈 방에서 돌린다 — 파일도 망도 안 보이는 자리다. */
function room(parts) {
  const ctx = vm.createContext({});
  vm.runInContext(parts.join('\n'), ctx, { timeout: 1000 });
  return (name, args) => vm.runInContext(name + '.apply(null, ' + JSON.stringify(args) + ')', ctx, { timeout: 1000 });
}
const uniq = a => Array.from(new Set(a));
const all = (src, rx) => uniq(Array.from(src.matchAll(rx), m => m[1]));

/* 허브가 두 벌째로 들고 있는 것을 허브 글에서 읽는다. */
function hubFacts(hub, banner) {
  const ep = app => (hub.match(new RegExp('^  ' + app + ':\\s*\\{[\\s\\S]{0,1200}?/macros/s/([\\w-]+)/exec', 'm')) || [])[1] || '';
  const table = name => {
    const m = hub.match(new RegExp('^const ' + name + ' = (\\{[^}]*\\});', 'm'));
    return m ? vm.runInNewContext('(' + m[1] + ')') : null;
  };
  return {
    dtEp: ep('dt'), kmEp: ep('km'),
    dtActions: uniq(all(hub, /readOnce\('dt', '(\w+)'/g).concat(all(hub, /dtOnce\('(\w+)'/g), /action:'bundle'/.test(hub) ? ['bundle'] : [])),
    passLines: all(hub, /통과선\((\d+)점\)/g).map(Number),
    courses: table('DT_COURSE'),
    feePer: Number((hub.match(/^const FEE_PER = (\d+);/m) || [])[1] || 0),
    borrowed: all(hub, /\bw\.(shareMsg|passMsg|absentMsg|examLink|markSent|unmarkSent|snoozeStu)\(/g),
    bannerCourses: Object.keys(vm.runInNewContext('(' + ((banner.match(/var SUBJ = (\{[^}]*\});/) || [])[1] || '{}').replace(/\\\\/g, '\\') + ')')),
  };
}

/* 반 이름 · 학교 이름 짝. 둘에게 똑같이 묻고 답을 견준다 — 글자를 견주면 한쪽이
   변수 이름만 바꿔도 울리고, 정작 답이 갈리는 것은 못 본다. */
const LABELS = ['화학1 토1:30-5:30', '화학2 일6-10', '화학1 토6-9', '화학1 토 6시-9시', '일반화학 수7-10', '화학1 토10-2', '파이널'];
const SCHOOLS = [['문원중', '과천문원중'], ['가나', '가나중'], ['가나중', '가나고'], ['가나중학교', '가나중'],
  ['수내중', '수내중2'], ['가나중', '다라중'], ['가나고등학교', '가나고'], ['가나초', '가나']];

/* 견준다. files: { DT:{이름:글|null}, KMChC:{…} } → [{ rule, ok:true|false|null, note }]
   null 은 «못 읽어서 못 견줬다» 이다. */
function compare(hub, banner, files) {
  const H = hubFacts(hub, banner), out = [];
  const dt = n => (files.DT || {})[n], km = n => (files.KMChC || {})[n];
  const rule = (name, need, fn) => {
    if (need.some(s => s == null)) { out.push({ rule: name, ok: null, note: '저쪽 파일을 못 읽었다' }); return; }
    let r;
    try { r = fn(); } catch (e) { r = '견주다 멈췄다 — ' + e.message; }
    out.push({ rule: name, ok: !r, note: r || '' });
  };
  const gas = dt('apps-script.gs'), pend = dt('pending.html'), mat = dt('materials.json');
  const kmGas = km(FILES.KMChC[0]);

  rule('DT 창구 주소', [pend], () => !H.dtEp ? '허브에서 DT 주소를 못 찾았다'
    : pend.includes(H.dtEp) ? '' : '허브의 DT 주소가 DT 화면(pending.html)의 것과 다르다');
  rule('학습진단 창구 주소', [km('report.html')], () => !H.kmEp ? '허브에서 학습진단 주소를 못 찾았다'
    : km('report.html').includes(H.kmEp) ? '' : '허브의 학습진단 주소가 그쪽 화면(report.html)의 것과 다르다');
  rule('허브가 부르는 DT 창구', [gas], () => {
    const no = H.dtActions.filter(a => !new RegExp("action === ['\"]" + a + "['\"]").test(gas));
    return !H.dtActions.length ? '허브에서 부르는 창구를 못 찾았다' : no.length ? 'DT 서버에 없는 창구: ' + no.join(', ') : '';
  });
  rule('학습진단 명단 창구', [kmGas], () => /action === ["']names["']/.test(kmGas) ? '' : '학습진단 서버에 names 창구가 없다');

  rule('통과선', [gas, pend], () => {
    const server = Number((gas.match(/var PASS_SCORE = (\d+);/) || [])[1] || 0);
    const said = uniq(H.passLines.concat(all(pend, /통과선\((\d+)점\)/g).map(Number)));
    if (!server) return 'DT 서버에서 PASS_SCORE 를 못 찾았다';
    if (!H.passLines.length) return '허브에서 «통과선(N점)» 을 못 찾았다';
    const off = said.filter(n => n !== server);
    return off.length ? '서버는 ' + server + '점인데 화면은 ' + off.join('·') + '점이라고 한다' : '';
  });
  rule('최근 며칠', [gas], () => {
    const days = fn => Number((gas.match(new RegExp(fn + '\\(Number\\(e\\.parameter\\.days \\|\\| (\\d+)\\)')) || [])[1] || 0);
    const p = days('computePassed_'), m = days('misNamed_'), bad = [];
    if (p !== 14) bad.push('통과 창구는 ' + p + '일치인데 허브는 «최근 2주» 라고 적는다');
    if (m !== 21) bad.push('오개념 창구는 ' + m + '일치인데 허브는 «최근 3주» 라고 적는다');
    if (!/최근 2주/.test(hub) || !/최근 3주/.test(hub)) bad.push('허브에서 «최근 2주·3주» 라는 말이 사라졌다 — 이 규칙도 같이 고친다');
    return bad.join(' · ');
  });
  rule('과목과 이름', [mat], () => {
    const cs = JSON.parse(mat).courses || [], bad = [];
    cs.forEach(c => {
      if (!H.courses[c.key]) bad.push('허브가 모르는 과목 ' + c.key + '(' + c.name + ')');
      else if (H.courses[c.key] !== c.name) bad.push(c.key + ' 를 허브는 «' + H.courses[c.key] + '», DT 는 «' + c.name + '» 라고 한다');
      if (H.bannerCourses.indexOf(c.key) < 0) bad.push('강의 띠(lec_dt_banner)가 모르는 과목 ' + c.key);
    });
    Object.keys(H.courses).forEach(k => { if (!cs.some(c => c.key === k)) bad.push('DT 자료 목록에 없는 과목 ' + k); });
    return bad.join(' · ');
  });
  rule('회차 수', [mat], () => {
    const bad = [];
    (JSON.parse(mat).courses || []).forEach(c => {
      const n = (c.rounds || []).map(r => Number(r.round));
      if (!n.length) bad.push(c.name + ' 에 회차가 없다');
      else if (n.some((v, i) => v !== i + 1)) bad.push(c.name + ' 회차가 1부터 이어지지 않는다(' + n.join(',') + ')');
      else if (n.length > 99) bad.push(c.name + ' 이 99회를 넘었다 — 강의 띠는 두 자리까지만 받는다');
    });
    return bad.join(' · ');
  });
  rule('수업료', [gas], () => {
    const def = Number((gas.match(/var FEE_DEFAULT = (\d+)/) || [])[1] || 0);
    if (def !== H.feePer) return '기본 수업료가 허브 ' + H.feePer + ' · DT ' + def;
    const hubSide = room([(hub.match(/^const FEE_PER = \d+;/m) || [''])[0].replace('const', 'var'),
      (hub.match(/^const FEE_BY_HOURS = \{[^}]*\};/m) || [''])[0].replace('const', 'var'), cutFn(hub, 'classHours'), cutFn(hub, 'feeOf')]);
    const dtSide = room([cutFn(gas, 'classHours_'), cutFn(gas, 'feeFor_')]);
    return LABELS.map(l => [l, hubSide('feeOf', [l]), dtSide('feeFor_', [l, def])])
      .filter(x => x[1] !== x[2]).map(x => '«' + x[0] + '» 를 허브는 ' + x[1] + ', DT 는 ' + x[2] + ' 로 센다').join(' · ');
  });
  rule('같은 학교 규칙', [gas], () => {
    const hubSide = room(['normSchool', 'schoolCore', 'schoolType', 'schoolAkin'].map(n => cutFn(hub, n)));
    const dtSide = room(['cleanName_', 'normSchool_', 'schoolCore_', 'schoolType_', 'schoolAkin_'].map(n => cutFn(gas, n))
      .concat('function akin(a, b){ return schoolAkin_(normSchool_(a), normSchool_(b)); }'));
    return SCHOOLS.map(p => [p, !!hubSide('schoolAkin', p), !!dtSide('akin', p)]).filter(x => x[1] !== x[2])
      .map(x => x[0].join('·') + ' 를 허브는 ' + (x[1] ? '같다' : '다르다') + ', DT 는 ' + (x[2] ? '같다' : '다르다') + ' 고 한다').join(' · ');
  });

  rule('빌려 쓰는 함수', [pend], () => {
    const no = H.borrowed.filter(f => !new RegExp('^\\s*(async )?function ' + f + '\\(', 'm').test(pend));
    return !H.borrowed.length ? '허브가 빌리는 함수를 못 찾았다' : no.length ? 'DT 재시·문자 화면에 없는 함수: ' + no.join(', ') : '';
  });
  rule('DT 링크 꼴', [gas, pend, dt('exam.html')], () => {
    const bad = [];
    if (!/exam\.html\?c='\+encodeURIComponent\(course\)\+'&r='/.test(cutFn(pend, 'examLink'))) bad.push('응시 링크(examLink)가 exam.html?c=&r= 꼴이 아니다');
    if (!/get\('c'\)/.test(dt('exam.html')) || !/get\('r'\)/.test(dt('exam.html'))) bad.push('응시 화면이 c · r 을 안 읽는다');
    if (!/report\.html\?student=/.test(cutFn(gas, 'linkOf_'))) bad.push('성적표 링크가 report.html?student= 꼴이 아니다');
    return bad.join(' · ');
  });
  rule('학습진단 링크 꼴', [km('index.html'), km('report.html')], () =>
    /KMChC\/report\.html\?id=/.test(km('index.html')) && /["']id["']/.test(km('report.html')) ? '' : '학습진단 리포트 링크가 report.html?id= 꼴이 아니다');
  rule('강의로 넘기는 링크', [dt('report.html')], () =>
    /['"]from=dt['"]/.test(dt('report.html')) && /&c=/.test(dt('report.html')) && /&r=/.test(dt('report.html')) &&
    /get\('from'\) !== 'dt'/.test(banner) ? '' : 'DT 성적표가 강의에 from=dt&c=&r= 를 안 싣거나 강의 띠가 그것을 안 읽는다');
  return out;
}

async function readAll() {
  const got = {};
  for (const repo of Object.keys(FILES)) {
    got[repo] = {};
    const dir = process.env[DIR_ENV[repo]];
    await Promise.all(FILES[repo].map(async n => {
      if (dir) { try { got[repo][n] = fs.readFileSync(path.join(dir, n), 'utf8'); } catch (e) { got[repo][n] = null; } return; }
      const ac = new AbortController(), t = setTimeout(() => ac.abort(), 20000);
      try {
        const r = await fetch(RAW + repo + '/main/' + encodeURIComponent(n), { signal: ac.signal });
        got[repo][n] = r.status === 200 ? await r.text() : null;
      } catch (e) { got[repo][n] = null; } finally { clearTimeout(t); }
    }));
  }
  return got;
}

async function main() {
  const read = f => fs.readFileSync(path.join(ROOT, f), 'utf8');
  const res = compare(read('hub.html'), read('tools/lec_dt_banner.py'), await readAll());
  console.log('저장소 셋이 나눠 쓰는 규칙 ' + res.length + '가지\n');
  res.forEach(r => console.log('  ' + (r.ok === null ? '?' : r.ok ? '✓' : '✗') + ' ' + r.rule + (r.note ? ' — ' + r.note : '')));
  const bad = res.filter(r => r.ok === false), blind = res.filter(r => r.ok === null);
  if (blind.length) {
    console.log('\n::warning title=저장소 사이 규칙::' + blind.length + '가지를 못 견줬다 — 다른 저장소의 공개 파일을 못 읽었다 (' +
      blind.map(r => r.rule).join(', ') + ')');
  }
  if (bad.length) {
    console.log('\n::error title=저장소 사이 규칙::' + bad.map(r => r.rule + ': ' + r.note).join(' / '));
    console.log('어느 쪽이 맞는지는 기계가 모른다. 맞는 쪽을 보고 다른 쪽을 고친다.');
  } else if (!blind.length) console.log('\nPASS 세 저장소가 같은 말을 한다');
  return bad.length && process.argv.includes('--check') ? 1 : 0;
}

module.exports = { compare, hubFacts, FILES };
if (require.main === module) main().then(c => process.exit(c));
