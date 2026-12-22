export const meta = {
  name: 'kmchc-ledger',
  description: '새 테마의 개념 대장 초안을 세운다 — 개념 20개, 개념마다 겨냥 각도 9개',
  phases: [{ title: '짜임', detail: '개념 20개와 범위' }, { title: '각도', detail: '갈래마다 한 명' }, { title: '검토', detail: '화학 사실·범위·겹침' }],
}
const S = { type: 'string' }
const obj = p => ({ type: 'object', properties: p, required: Object.keys(p) })
const arr = (items, n) => n ? { type: 'array', items, minItems: n, maxItems: n } : { type: 'array', items }
const PLAN = obj({ scope: S, traps: arr(S), areas: arr(obj({ area: S, title: S, concepts: arr(obj({ name: S, covers: S }), 5) }), 4) })
const CON = obj({ name: S, stmt: S, kind: S, prereq: arr(S), values: S, note: S,
  angles: arr(obj({ a: S, t: { type: 'string', enum: ['정의', '지식', '절차', '연결', '주의'] }, b: { type: 'boolean' } }), 9) })
const AREA = obj({ area: S, title: S, concepts: arr(CON, 5) })
const t = args
const base = `한국 고교생 대상 4지선다 화학 문항 은행의 새 테마 「${t.theme}」(교재 61테마 가운데 ${t.no}번)의 개념 대장을 세운다. 이 대장의 각도 하나가 문항 하나가 되고 164문항을 짓는다.
과정과 수준: ${t.scope}
이미 다른 테마가 맡은 자리(겹치지 않게 피한다): ${t.done}
다음에 따로 다룰 테마(내용을 넘겨 둔다): ${t.later}
저장소의 파일은 열지 않는다.`
const plan = await agent(`${base}\n개념 20개를 갈래 4개 × 5개로 짠다. scope 에는 이 테마가 다루는 범위와 넘기는 범위, 쓰는 표준 수치를 적고, traps 에는 정답이 둘이 되기 쉬운 자리를 적는다. 서로 겹치지 않고 164문항을 받칠 만큼 넓어야 한다.`, { label: '짜임', phase: '짜임', schema: PLAN })
if (!plan) return { kind: 'ledger', theme: t.theme, plan: null, areas: [] }
const areas = await pipeline(plan.areas,
  a => agent(`${base}\n전체 짜임: ${JSON.stringify(plan)}\n갈래 「${a.title}」의 개념 다섯을 쓴다.
· stmt 는 '이름 — 설명' 꼴 한두 문장, 범위 안의 옳은 서술. values 는 쓰는 수치와 식. note 는 학생이 자주 틀리는 자리와 문항이 깔아 둘 단서.
· angles 는 정확히 아홉: 정의 2 · 지식 2 · 절차 1~2 · 연결 1 · 주의 2~4. 각각 '…하기' 꼴 한 줄이고 문항 하나로 곧장 옮길 수 있게 구체적이다. b 는 흔한 오개념을 짚는 각도면 true.
· 각도끼리 같은 물음이 되지 않게 하고, 범위 밖 내용을 각도에 넣지 않는다(저작 단계에서 각도는 곧 지시문이다).`, { label: `각도:${a.title}`, phase: '각도', schema: AREA }),
  (d, a) => !d ? null : agent(`${base}\n전체 짜임: ${JSON.stringify(plan)}\n아래 갈래의 개념 대장을 검토하고 고친 전체를 돌려준다. 화학 사실과 수치가 틀린 곳, 수준을 벗어난 각도, 서로 같은 물음이 되는 각도, 정답이 하나로 서지 않을 각도를 고친다. 개념 5개·각도 9개씩은 지킨다.\n${JSON.stringify(d)}`, { label: `검토:${a.title}`, phase: '검토', schema: AREA }).then(r => r || d))
return { kind: 'ledger', theme: t.theme, plan, areas: areas.filter(Boolean) }
