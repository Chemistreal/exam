# 워크플로 스크립트

세션이 바뀌어도 남도록 저장소에 둔다. Workflow 도구에 `scriptPath` 로 넘긴다.

| 파일 | 하는 일 | args |
|---|---|---|
| `author.js` | 배치마다 초안 1 + 검토 1. 검토자가 고친 열 문항 전체를 돌려준다 | `{"batches":[{"name","spec"}]}` — spec 은 `drafts/*_spec.json` 의 절대 경로 |
| `verify_judge.js` | 범위마다 solver·defender·factchecker 를 돌리고, 지적이 있으면 판정까지 한다 | `{"ranges":[{"r":"M03005_M03014","theme":"…"}],"dir":"<KMCHC_WORK>/verify"}` |

결과는 `python3 wfsave.py <워크플로 output 파일>` 로 꺼낸다(초안은 `drafts/`, 판정은 KMCHC_WORK 아래).
한 워크플로에 배치 3개·범위 3개를 넘기지 않는다. 에이전트가 죽으면 그 항목만 null 로 남고 나머지는 살아 돌아온다.
