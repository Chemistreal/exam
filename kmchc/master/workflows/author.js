export const meta = {
  name: 'kmchc-author',
  description: '문항 배치를 짓고 규약·화학·독법으로 검토해 고친다',
  phases: [{ title: '초안', detail: '배치마다 한 명' }, { title: '검토', detail: '배치마다 한 명이 고친 전체를 돌려준다' }],
}
const S = { type: 'string' }
const ITEM = { type: 'object', properties: {
  id: S, skill: S, track: { type: 'string', enum: ['일반', '심화'] }, dok: { type: 'integer' },
  difficulty: { type: 'string', enum: ['쉬움', '중간', '어려움'] }, esr: { type: 'number' },
  stem: S, choices: { type: 'array', items: S, minItems: 4, maxItems: 4 },
  answer: { type: 'integer', minimum: 0, maximum: 3 }, proof: S,
  wrongs: { type: 'array', minItems: 3, maxItems: 3, items: { type: 'object',
    properties: { text: S, note: S, type: { type: 'string',
      enum: ['sign', 'scale', 'surface', 'overgen', 'conserv', 'causal', 'unit', 'proc'] } },
    required: ['text', 'note', 'type'] } },
  dev: S, calc: S, scenario: S, objective: S, lead: S, prose: S,
  wmap: { type: 'array', minItems: 3, maxItems: 3, items: { type: 'object',
    properties: { text: S, retort: S }, required: ['text', 'retort'] } },
  diag: S },
  required: ['id', 'skill', 'track', 'dok', 'difficulty', 'esr', 'stem', 'choices', 'answer', 'proof',
    'wrongs', 'dev', 'calc', 'scenario', 'objective', 'lead', 'prose', 'wmap', 'diag'] }
const OUT = { type: 'object', properties: { items: { type: 'array', items: ITEM }, notes: S }, required: ['items'] }

const SCOPE = args.scope || '한국 고교 화학Ⅰ'
const RULES = `■ 형식 규약 (기계 검사가 하나라도 어긋나면 배치 전체가 막힌다)
· answer 는 0부터 센 정답 자리다. 지시서의 answer 를 그대로 지킨다.
· 선지 넷은 한국어 평서문이고 공백 포함 16~24자, 네 길이가 서로 다르며 (최장-최단)÷평균 ≤ 0.20 이다. 온점을 붙이지 않는다.
· 정답의 길이순위는 지시서의 rank 다(1=가장 긴 선지). rank 3 이면 정답보다 긴 오답이 둘, 2 면 하나다. 실제로 글자를 세어라.
· 오답을 먼저 길게 짓고 정답을 짧게 다듬는다. 초안을 그대로 두면 정답이 늘 가장 길어진다.
· 정답만 부정형(않·없·아니·못·안)이면 안 된다. 어미나 표기가 정답만 홀로 다르면 안 된다.
· 정답이 발문과 겹치는 낱말 수에서 혼자 1등이면 안 된다. 오답에도 발문의 낱말을 심는다.
· 한 선지가 다른 선지 안에 통째로 들어가면 안 된다. 두 오답이 앞머리를 나눠 가져도 안 된다.
· 네 선지를 낱말 칸으로 나란히 놓고 칸마다 가장 흔한 낱말을 이었을 때 정답이 되면 안 된다(대상을 짝짓는 선지에서 잘 생긴다). 오답 둘의 대상 차례를 바꾸어 푼다.
· 두 오답이 낱말을 절반 넘게 나눠 가지면 안 된다.
· 숫자·로마자·기호(2p, sp², σ)가 정답에만 있거나 정답에만 없으면 안 된다.
· 발문의 낱말이 정답에만 들어 있는지 한 번 더 본다. '채운다', '다른' 같은 흔한 풀이말도 겹침으로 센다.
· 선지가 모두 수치면 오름차순으로 놓는다.
· wrongs 는 오답 셋을 선지 차례대로, text 는 선지 문면 그대로, type 셋은 서로 다르게 적는다. note 에는 왜 거짓인지와 어떤 오개념인지 적는다.
· wmap 의 text 도 선지 문면 그대로다. retort 는 4~14자로, 오답의 방향을 분명히 반박한다(오답을 승인하는 말로 읽히면 안 된다).
· prose 는 "정답 이유 — ③이 옳아. ①은 '선지 문면 그대로'라고 했어. 반박. ②는 '…'라고 했어. 반박. … 맺음 한 줄." 꼴의 해체 말투다. 번호는 ①②③④ 로 적고, 인용은 끝의 '다' 까지 한 글자도 줄이지 않는다('…이다'라고 했어). 전체 230~420자.
· calc 는 '→' 와 '/' 로 이은 판단 줄이고 꼬리에서 오답 셋만 번호로 짚는다. 정답 번호에는 단평을 달지 않는다.
· 해설·근거·선지에 ★ 를 쓰지 않는다. 숫자나 로마자 뒤에 조사를 띄어 쓰지 않는다('109.5도로', '8개를').
· objective 는 skill 의 되풀이가 아니라 학생이 할 수 있어야 하는 일이다. lead 는 한 줄 길잡이, diag 는 어느 오답이 어느 오개념인지다.
· 배치 전체에서 일반 트랙 7개 이상(네 문항 배치면 3개), 쉬움 3개 이하. esr 은 0.25~0.80, dok 는 1~4.

■ 내용 규약
· 과정: ${SCOPE}. 이 범위만 쓴다. 수치는 교과서 표준값이고 근사값은 '약' 을 붙인다.
· 오답은 어떤 독법으로도 거짓이어야 한다. 다음 갈래로 읽어 참이 되면 고친다.
  ㉠ 낱말이 두 뜻인 자리(자리와 쌍, 배열 이름과 모양 이름, 원자가와 원자가 전자)
  ㉡ 전자점식·구조식의 표기 규약으로 읽으면 참 ㉢ 각 분자 자신의 기준값과 견주면 참
  ㉣ 조건을 달면 참(그러면 '어느 분자든', '늘' 같은 한정을 오답 문면 안에 심는다)
  ㉤ 정답과 표현만 다르고 결과가 같음 ㉥ 옳은 방향에 수치나 배수만 틀림
· 판정하는 잣대의 차례를 다투는 문장은 오답으로 쓰지 않는다. 잣대 자체가 틀린 문장으로 바꾼다.
· 정답도 과잉 일반화가 아닌지 본다. 필요한 조건은 발문이나 정답 문면에 적는다.
· 지시서의 prior 는 같은 개념으로 이미 지은 문항이다. 같은 물음, 같은 정답 문장, 같은 오답을 되풀이하지 않는다. 배치 안에서도 되풀이하지 않는다.`

const read = b => `지시서 파일 \`${b.spec}\` 하나만 읽는다(다른 파일은 열지 않는다). items 의 원소마다 문항 하나를 짓는다:
angle 이 이 문항이 겨눌 자리이고, stmt·values·note 는 개념 설명, answer(0부터)와 rank 는 지켜야 할 값이다.
guide 와 traps 가 있으면 먼저 읽는다. guide 는 이 테마의 범위·표준 수치·표기이고 traps 는 답이 갈리는 자리다. 둘을 어기는 문항은 고친다.`

const batches = args.batches
const res = await pipeline(batches,
  b => agent(`한국 고교생 대상 4지선다 화학 문항의 출제자로서 배치 ${b.name} 을 짓는다.\n${read(b)}\n\n${RULES}\n\n다 지은 뒤 선지 글자 수를 다시 세고 규약을 하나씩 대조한 다음 돌려준다.`,
    { label: `초안:${b.name}`, phase: '초안', schema: OUT }),
  (d, b) => !d ? null : agent(`한국 고교생 대상 화학 문항의 적대적 검토자이자 교정자다. 배치 ${b.name} 의 초안을 검토하고 고친다.\n${read(b)}\n\n${RULES}\n\n할 일
1. 문항마다 정답을 모른다고 치고 직접 푼다. 답이 둘이거나 정답이 틀리면 고친다.
2. 오답 셋을 하나씩 적극 변호해 본다. 변호가 이 과정 안에서 서면 문면을 고친다.
3. 해설·근거·계산 줄의 화학 사실과 수치를 확인한다. 원자 수, 전자 수, 결합 수를 다시 센다.
4. 선지 글자 수·길이순위·인용·번호를 다시 센다. 선지를 고치면 wrongs·wmap·prose·calc·diag 를 함께 고친다.
고칠 것이 없는 문항도 포함해 문항 전체를 돌려준다. notes 에 무엇을 왜 고쳤는지 짧게 적는다.\n\n초안:\n${JSON.stringify(d.items)}`,
    { label: `검토:${b.name}`, phase: '검토', schema: OUT })
    .then(r => ({ batch: b.name, items: (r && r.items.length === d.items.length) ? r.items : d.items,
                  reviewed: !!(r && r.items.length === d.items.length), notes: r ? r.notes : '검토자가 돌아오지 않았다' })))
const out = res.map((r, i) => r || { batch: batches[i].name, items: null })
log(out.map(o => `${o.batch}: ${o.items ? o.items.length + '제' + (o.reviewed ? '' : ' (검토 없음)') : '실패'}`).join(' · '))
return { kind: 'author', batches: out }
