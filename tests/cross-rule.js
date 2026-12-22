/* ============================================================
   저장소 사이 규칙 대조(tools/cross_rule.js)가 참·거짓을 가리는가
   ------------------------------------------------------------
   그 자는 다른 저장소의 공개 파일을 망으로 읽는다. 망이 되는 날에만 도는 검사는
   «안 울렸다» 가 «맞다» 인지 «못 읽었다» 인지 헷갈린다. 그래서 여기서는 저쪽
   파일을 **작게 지어** 먹이고, 하나씩 어긋나게 했을 때 그 규칙만 우는지 본다.

   지키는 것
     · 맞으면 조용하다
     · 하나를 어긋내면 **그 규칙이** 운다(다른 규칙은 안 운다)
     · 파일을 못 읽으면 «어긋났다» 가 아니라 «못 견줬다» 다
     · 자를 직접 돌려도 — 못 읽는 날은 0 으로 끝나고 경고를 남긴다

   실행:  node tests/cross-rule.js      (망 · 브라우저 없이 돈다)
   ============================================================ */
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');
const { compare, hubFacts, FILES } = require('../tools/cross_rule.js');

let fail = 0;
const chk = (n, got, want) => {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  console.log((ok ? '  PASS  ' : '  FAIL  ') + n +
    (ok ? '' : `  → ${JSON.stringify(got)} (기대 ${JSON.stringify(want)})`));
  if (!ok) fail++;
};

const ROOT = path.join(__dirname, '..');
const HUB = fs.readFileSync(path.join(ROOT, 'hub.html'), 'utf8');
const BANNER = fs.readFileSync(path.join(ROOT, 'tools', 'lec_dt_banner.py'), 'utf8');
const H = hubFacts(HUB, BANNER);
const KM_GS = FILES.KMChC[0];

console.log('── 허브 글에서 읽어 낸 것 ──');
chk('DT 창구 주소', /^AKfycb[\w-]{40,}$/.test(H.dtEp), true);
chk('학습진단 창구 주소는 그것과 다르다', /^AKfycb[\w-]{40,}$/.test(H.kmEp) && H.kmEp !== H.dtEp, true);
chk('부르는 창구를 다 찾았다', H.dtActions.slice().sort(),
  ['absentees', 'bundle', 'cohortmis', 'income', 'mistags', 'names', 'passed', 'pending', 'sentlog', 'snoozelog', 'views']);
chk('통과선을 읽었다', H.passLines.length > 0, true);
chk('빌리는 함수를 다 찾았다', H.borrowed.slice().sort(),
  ['absentMsg', 'examLink', 'markSent', 'passMsg', 'shareMsg', 'snoozeStu', 'unmarkSent']);

/* 허브와 **맞는** 저쪽 파일을 작게 짓는다. */
function good() {
  const gas = [
    'var PASS_SCORE = ' + H.passLines[0] + ';', 'var FEE_DEFAULT = ' + H.feePer + ';',
    H.dtActions.map(a => "if (action === '" + a + "') return 1;").join('\n'),
    'computePassed_(Number(e.parameter.days || 14) || 14)', 'misNamed_(Number(e.parameter.days || 21) || 21)',
    "function linkOf_(key) { return BASE + 'report.html?student=' + key; }",
    "function cleanName_(s) { return String(s == null ? '' : s).replace(/\\s+/g, ''); }",
    "function normSchool_(s) { return cleanName_(s).replace(/중학교$/, '중').replace(/고등학교$/, '고').replace(/초등학교$/, '초'); }",
    "function schoolCore_(s) { return s.replace(/(중|고|초)$/, ''); }",
    "function schoolType_(s) { var m = s.match(/(중|고|초)$/); return m ? m[1] : ''; }",
    'function schoolAkin_(a, b) { if (a === b) return true;',
    '  var s = a.length <= b.length ? a : b, l = a.length <= b.length ? b : a;',
    '  if (s.length >= 3 && l.indexOf(s) >= 0) return true;',
    '  var ta = schoolType_(a), tb = schoolType_(b);',
    "  return schoolCore_(a) === schoolCore_(b) && (ta === '' || tb === '' || ta === tb); }",
    'function classHours_(l) { var m = l.match(/[월화수목금토일]\\s*(\\d{1,2})(?::(\\d{2}))?\\s*시?\\s*[-~]\\s*(\\d{1,2})(?::(\\d{2}))?/);',
    '  if (!m) return 0; var h = (+m[3] + (+m[4] || 0) / 60) - (+m[1] + (+m[2] || 0) / 60); return h <= 0 ? h + 12 : h; }',
    'function feeFor_(l, per) { return classHours_(l) === 3 ? per * 3 / 4 : per; }',
  ].join('\n');
  const pend = "var STATUS_URL='https://script.google.com/macros/s/" + H.dtEp + "/exec';\n" +
    H.borrowed.filter(f => f !== 'examLink').map(f => 'function ' + f + '(d){ return 1; }').join('\n') +
    "\nfunction examLink(course, round){ return siteBase()+'exam.html?c='+encodeURIComponent(course)+'&r='+encodeURIComponent(round); }" +
    "\n'통과선(" + H.passLines[0] + "점)'";
  const materials = { courses: Object.keys(H.courses).map(k => ({ key: k, name: H.courses[k],
    rounds: [1, 2, 3].map(r => ({ round: r, files: {} })) })) };
  return {
    DT: { 'apps-script.gs': gas, 'pending.html': pend, 'materials.json': JSON.stringify(materials),
          'exam.html': "q.get('c'); q.get('r')", 'report.html': "var q='from=dt'; q+='&c='+c+'&r='+r;" },
    KMChC: { [KM_GS]: 'if (p.action === "names") {}',
             'index.html': 'https://chemistreal.github.io/KMChC/report.html?id=',
             'report.html': 'q.get("id"); "https://script.google.com/macros/s/' + H.kmEp + '/exec"' },
  };
}
const wrong = files => compare(HUB, BANNER, files).filter(r => r.ok === false).map(r => r.rule);
const blind = files => compare(HUB, BANNER, files).filter(r => r.ok === null).map(r => r.rule);

console.log('\n── 맞으면 조용하다 ──');
chk('어긋난 것이 없다', compare(HUB, BANNER, good()).filter(r => !r.ok).map(r => r.rule + ' ' + r.note), []);

console.log('\n── 하나를 어긋내면 그 규칙이 운다 ──');
const bend = (repo, file, from, to) => { const f = good();
  if (!f[repo][file].includes(from)) throw new Error('고칠 자리를 못 찾았다: ' + from);
  f[repo][file] = f[repo][file].split(from).join(to); return f; };
chk('DT 서버의 통과선이 바뀌면', wrong(bend('DT', 'apps-script.gs', 'PASS_SCORE = ' + H.passLines[0], 'PASS_SCORE = 75')), ['통과선']);
chk('DT 화면의 통과선만 바뀌어도', wrong(bend('DT', 'pending.html', '통과선(' + H.passLines[0] + '점)', '통과선(85점)')), ['통과선']);
chk('DT 배포 주소가 바뀌면', wrong(bend('DT', 'pending.html', H.dtEp, 'AKfycbOTHER')), ['DT 창구 주소']);
chk('학습진단 배포 주소가 바뀌면', wrong(bend('KMChC', 'report.html', H.kmEp, 'AKfycbOTHER')), ['학습진단 창구 주소']);
chk('부르던 창구가 없어지면', wrong(bend('DT', 'apps-script.gs', "action === 'views'", "action === 'viewed'")), ['허브가 부르는 DT 창구']);
chk('통과 창구의 기간이 바뀌면', wrong(bend('DT', 'apps-script.gs', 'days || 14', 'days || 7')), ['최근 며칠']);
chk('과목 이름이 바뀌면', wrong(bend('DT', 'materials.json', H.courses.gc, '대학화학')), ['과목과 이름']);
{
  const f = good(), m = JSON.parse(f.DT['materials.json']);
  m.courses.push({ key: 'phy', name: '물리', rounds: [{ round: 1 }] }); f.DT['materials.json'] = JSON.stringify(m);
  chk('과목이 하나 늘면', wrong(f), ['과목과 이름']);
}
chk('회차가 하나 빠지면', wrong(bend('DT', 'materials.json', '{"round":2,"files":{}},', '')), ['회차 수']);
chk('기본 수업료가 바뀌면', wrong(bend('DT', 'apps-script.gs', 'FEE_DEFAULT = ' + H.feePer, 'FEE_DEFAULT = 170000')), ['수업료']);
chk('반 시간을 한쪽만 못 읽으면', wrong(bend('DT', 'apps-script.gs', '\\s*시?\\s*[-~]', '\\s*[-~]')), ['수업료']);
chk('«같은 학교» 규칙이 갈리면', wrong(bend('DT', 'apps-script.gs', 's.length >= 3 && l.indexOf(s) >= 0', 'false')), ['같은 학교 규칙']);
chk('빌리던 함수 이름이 바뀌면', wrong(bend('DT', 'pending.html', 'function passMsg(', 'function passText(')), ['빌려 쓰는 함수']);
chk('응시 링크 꼴이 바뀌면', wrong(bend('DT', 'pending.html', "'&r='", "'&round='")), ['DT 링크 꼴']);
chk('성적표 링크 꼴이 바뀌면', wrong(bend('DT', 'apps-script.gs', 'report.html?student=', 'report.html?s=')), ['DT 링크 꼴']);
chk('학습진단 리포트 링크 꼴이 바뀌면', wrong(bend('KMChC', 'index.html', 'report.html?id=', 'report.html?rid=')), ['학습진단 링크 꼴']);
chk('강의로 넘기는 표시가 바뀌면', wrong(bend('DT', 'report.html', "'from=dt'", "'src=dt'")), ['강의로 넘기는 링크']);

console.log('\n── 못 읽은 것은 어긋난 것이 아니다 ──');
{
  const f = good(); f.DT['materials.json'] = null;
  chk('못 읽은 파일에 걸린 규칙만 «못 견줬다»', [blind(f), wrong(f)], [['과목과 이름', '회차 수'], []]);
}
const empty = fs.mkdtempSync(path.join(os.tmpdir(), 'cross-'));
const run = dirs => spawnSync(process.execPath, [path.join(ROOT, 'tools', 'cross_rule.js'), '--check'],
  { encoding: 'utf8', env: Object.assign({}, process.env, dirs) });
{
  const r = run({ DT_DIR: empty, KMCHC_DIR: empty });
  chk('하나도 못 읽은 날은 0 으로 끝난다', r.status, 0);
  chk('그날은 경고를 남긴다', /::warning /.test(r.stdout) && !/::error /.test(r.stdout), true);
}
{
  const f = bend('DT', 'apps-script.gs', 'PASS_SCORE = ' + H.passLines[0], 'PASS_SCORE = 75');
  for (const repo of ['DT', 'KMChC']) { fs.mkdirSync(path.join(empty, repo));
    Object.keys(f[repo]).forEach(n => fs.writeFileSync(path.join(empty, repo, n), f[repo][n])); }
  const r = run({ DT_DIR: path.join(empty, 'DT'), KMCHC_DIR: path.join(empty, 'KMChC') });
  chk('읽었는데 어긋나면 빨간불이다', [r.status, /::error .*통과선/.test(r.stdout)], [1, true]);
}
fs.rmSync(empty, { recursive: true, force: true });

console.log(fail ? `\nFAIL ${fail}건` : '\nPASS');
process.exit(fail ? 1 : 0);
