export const meta = {
  name: 'kmchc-verify-judge',
  description: '범위마다 세 검증자를 돌리고 지적이 있으면 고칠지 오탐인지 판정한다',
  phases: [{ title: '순회', detail: 'solver · defender · factchecker' }, { title: '판정', detail: '지적이 있는 범위만' }],
}
const S = { type: 'string' }
const obj = (properties, required) => ({ type: 'object', properties, required: required || Object.keys(properties) })
const arr = items => ({ type: 'array', items })
// ★빈손으로 '없음'을 낼 수 없게 한다★ — 문항마다 살핀 자취를 받는다. 앞 양식은 지적만 받았고,
// 20문항 범위에서 변호자가 오답 60개를 700토큰으로 훑고 0건을 냈다(2026-12-22). 자취가 모자라면 그 검증자는 빠진 것으로 친다.
const SOLVE = obj({ items: arr(obj({ id: S, why: S, rivals: S, answer: { type: 'integer', minimum: 1, maximum: 4 }, confidence: { type: 'string', enum: ['확실', '보통', '모호'] }, blocking: S })) })
const DEF = obj({ items: arr(obj({ id: S, tries: { type: 'array', minItems: 3, maxItems: 3, items: obj({ option: { type: 'integer', minimum: 1, maximum: 4 }, reading: S, against: S, verdict: { type: 'string', enum: ['안 섬', '보통', '높음'] } }) }, key: S, key_overreach: { type: 'boolean' } })) })
const FACT = obj({ items: arr(obj({ id: S, recount: S, weakest: S, errors: arr(obj({ sentence: S, wrong: S, fix: S })), warnings: arr(obj({ sentence: S, note: S })) })) })
const JUDGE = obj({ judge: arr(obj({ id: S, verdict: { type: 'string', enum: ['고친다', '오탐'] }, reason: S,
  edits: arr(obj({ field: { type: 'string', enum: ['stem', 'choices', 'answer_proof', 'calc_check', 'solution', 'device'] }, before: S, after: S })) })) })

const FORBID = '★절대 금지★ `/home/user/exam/kmchc/` 아래의 어떤 파일도 열지 마십시오. `master_bank.json` 에 정답과 해설이 들어 있어 검증이 무효가 됩니다. 지정한 파일 하나만 읽고, 그 디렉터리를 Grep·Glob 으로 훑지도 마십시오.'
const LEVEL = args.scope || '한국 고교 화학Ⅰ'
const SCOPE = `과정은 ${LEVEL} 입니다. 그 과정을 넘는 예외, 다른 정의나 척도처럼 범위 밖 지식으로만 서는 지적은 적지 마십시오. 지적을 위한 지적을 만들지 말고, 없으면 빈 배열을 돌려주십시오.`
const P = {
  solver: (f, t) => `당신은 고교 화학 문항의 독립 검증자입니다. 정답을 모르는 상태에서 직접 풉니다.\n읽을 파일: ${f}/items_solve.md\n${FORBID}\n단원: ${t}\n문항을 하나씩 차례로 풉니다. why 에 그 답이 옳은 근거를, rivals 에 나머지 셋이 각각 왜 거짓인지를 발문의 값과 사실로 적습니다. 나머지 선지 가운데 발문의 자료만으로 읽을 때 참이 되는 것이 있거나, 정답이 없거나, 발문의 정보로 답이 정해지지 않으면 blocking 에 까닭을 적고, 아니면 blocking 은 빈 문자열입니다.\n${SCOPE}`,
  defender: (f, t) => `당신은 4지선다 화학 문항의 적대적 검토자입니다. 오답으로 지정된 선지를 변호합니다.\n읽을 파일: ${f}/items_defend.md\n${FORBID}\n단원: ${t}\n문항을 하나씩 차례로 봅니다. 오답 셋마다 reading 에 그 선지가 참이 될 수 있는 가장 그럴듯한 독법을(주어나 한정이 빠진 자리, 발문의 세 값에서만 맞는 규칙, 낱말의 다른 뜻을 살펴서), against 에 그 독법을 물리치는 발문의 문구나 사실을 적습니다. against 가 발문이나 이 과정의 지식으로 바로 서면 verdict 는 '안 섬', 이 과정을 잘 아는 학생이 정답 대신 고를 만하면 '보통'이나 '높음'입니다. 억지 독법을 '보통'으로 올리지 않습니다. key 에는 정답이 어긋나는 반례를 찾아본 결과를 적고, 이 과정 안의 반례가 있으면 key_overreach 를 true 로 합니다.\n${SCOPE}`,
  fact: (f, t) => `당신은 화학 해설문의 사실 검증자입니다.\n읽을 파일: ${f}/items_solution.md\n${FORBID}\n단원: ${t}\n문항을 하나씩 차례로 봅니다. 근거·계산 줄·해설·단평을 문장 단위로 확인하고, recount 에 그 문항의 원자·전자·결합 수와 수치를 직접 다시 센 결과를 적습니다. weakest 에는 가장 의심스러운 문장 하나와 그것이 맞는지 틀린지의 판단을 적습니다. 사실이 틀렸거나, 정답 번호가 어긋났거나, 문항 안에서 서로 모순되면 errors 에, 학생이 실제로 잘못 일반화할 서술은 warnings 에 적습니다. 문제가 없으면 둘 다 빈 배열입니다.\n${SCOPE}`,
}
const RULES = `고침 규약
· 가장 작은 고침을 고른다. 발문에 한정어 한 마디를 더하는 편이 선지를 가는 것보다 낫다.
· 선지는 16~24자(옛 배치는 지금 길이 안팎), 네 길이가 서로 다르고 정답의 길이순위가 바뀌지 않게 원래 글자 수를 지킨다. 온점 없음.
· 오답은 독립된 진술로도 거짓이어야 한다. 한정이 빠져 참이 되는 오답은 해설로 막지 말고 문면을 고친다.
· 정답만 부정형이 되거나, 정답만 발문과 낱말이 가장 많이 겹치게 하지 않는다.
· 선지를 고치면 같은 회에 choices 고침 하나와, 해설의 인용·되받이·계산 줄 고침을 함께 낸다. 해설은 오답을 문면 그대로 인용한다.
· 계산 줄 꼬리는 오답 셋만 번호로 짚는다. ★ 와 모델 이름을 쓰지 않는다.
· before 는 파일에 지금 있는 문자열을 그대로 옮긴 것이어야 하고, 한 문장 안에서 짧게 잡는다.
· 고친 문장이 화학적으로 맞는지, 이 문항의 다른 문장과 어긋나지 않는지 다시 확인한다. 앞 회차 흠의 절반은 고침이 만들었다.`

const flat = (v) => {
  const F = {}
  const add = (id, kind, text) => { (F[id] = F[id] || []).push({ kind, text }) }
  if (v.solver) v.solver.items.forEach(b => b.blocking.trim() && add(b.id, 'solver차단', b.blocking))
  if (v.defender) v.defender.items.forEach(i => {
    i.tries.forEach(d => d.verdict !== '안 섬' && add(i.id, `defender ${d.option}번 ${d.verdict}`, `${d.reading} / 물리칠 근거: ${d.against}`))
    if (i.key_overreach) add(i.id, 'defender 정답 과잉', i.key)
  })
  if (v.fact) v.fact.items.forEach(i => {
    i.errors.forEach(e => add(i.id, 'fact오류', `${e.sentence} / ${e.wrong} / 권고: ${e.fix}`))
    i.warnings.forEach(w => add(i.id, 'fact주의', `${w.sentence} / ${w.note}`))
  })
  return F
}
// 범위 이름 M03055_M03064 에서 문항 수를 센다. 이름이 그 꼴이 아니면 n 을 준다.
const size = x => x.n || (parseInt(x.r.split('_')[1].slice(1), 10) - parseInt(x.r.split('_')[0].slice(1), 10) + 1)
const seen = d => d ? new Set(d.items.map(i => i.id)).size : 0
args.ranges.forEach(x => { if (size(x) > 10) throw new Error(`${x.r}: 한 범위는 10문항까지 — 넓히면 검증이 얕아진다`) })
const res = await pipeline(args.ranges,
  async x => {
    const f = `${args.dir}/${x.r}`
    const [solver, defender, fact] = await parallel([
      () => agent(P.solver(f, x.theme), { label: `solver:${x.r}`, phase: '순회', schema: SOLVE }),
      () => agent(P.defender(f, x.theme), { label: `defender:${x.r}`, phase: '순회', schema: DEF }),
      () => agent(P.fact(f, x.theme), { label: `fact:${x.r}`, phase: '순회', schema: FACT }),
    ])
    return { solver, defender, fact }
  },
  async (v, x) => {
    const missing = ['solver', 'defender', 'fact'].filter(k => seen(v[k]) < size(x))
    const F = flat(v)
    const ids = Object.keys(F)
    const out = { r: x.r, missing, answers: v.solver ? v.solver.items.map(i => ({ id: i.id, answer: i.answer, confidence: i.confidence })) : [], trace: v, findings: F, judge: [], judged: ids.length === 0 }
    if (!ids.length) return out
    const j = await agent(`${LEVEL} 문항 은행의 조치 담당자로서 검증자의 지적을 판정합니다.
읽을 파일은 ${args.dir}/${x.r}/items_judge.json 하나입니다(문항의 지금 문면, answer 는 1부터). ${'`/home/user/exam/kmchc/`'} 아래는 열지 않습니다.

판정
· 검증자를 그대로 따르지 않는다. 지적이 이 과정의 학생에게 실제로 성립하는지 본다.
· 범위 밖 지식으로만 서는 변호, 지금 문면에 없는 문장을 인용한 지적, 낱말을 바꿔 읽어야 서는 변호는 오탐이다.
· 답이 둘이 되는 자리, 사실이 틀린 문장, 다른 독법에서 참인 오답, 과잉 일반화한 정답은 고친다.
${RULES}

아래 문항마다 판정 하나씩을 빠짐없이 돌려준다. 오탐이면 edits 는 빈 배열이다.
${JSON.stringify(F)}`, { label: `판정:${x.r}`, phase: '판정', schema: JUDGE })
    if (j) { out.judge = j.judge; out.judged = true }
    return out
  })
const out = res.map((r, i) => r || { r: args.ranges[i].r, missing: ['전부'], judged: false })
log(out.map(o => `${o.r}: 지적 ${Object.keys(o.findings || {}).length} · 고침 ${(o.judge || []).filter(j => j.verdict === '고친다').length}${o.missing.length ? ' · 빠짐 ' + o.missing.join(',') : ''}`).join(' | '))
return { kind: 'verify', v: 2, ranges: out }
