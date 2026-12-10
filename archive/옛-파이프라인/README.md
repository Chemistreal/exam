# 옛 파이프라인 (2026년 7월 · «7개 시험» 시절)

이 폴더의 파일은 **지금 아무도 부르지 않는다**(2026-12-10 에 tools · tests · 판 · 화면을
훑어 확인). 루트에 있어서 `00_START_HERE.md` 를 따라온 사람이 지금 쓰는 길로 오해했다.

| 파일 | 그때 하던 일 | 지금은 |
|---|---|---|
| `patch_addexams.py` · `chem1_data.py` · `chem21_data.py` · `cfg_chem21.json` | `index.html` 에 `Q_XXX` 배열을 직접 패치해 회차를 넣었다 | 회차는 `exams.json` 에 들어간다 — `docs/선생님-시험지-올리는-법.md` |
| `extract_answers.py` | 해설 PDF 에서 정답을 뽑았다 | `answers/<회차>.json` · `tools/ingest_*.py` |
| `gen_haeseol.py` (밑틀 `_haeseol_template.html` 은 루트에 남음) | `해설-{id}.html` 을 만들었다 | `tools/gen_sol_page.py` 가 `sol-final-*.html` 을 만든다 |
| `exams.example.json` | `exams.json` 의 옛 예시 | `exams.json` 이 정본 |

지우지 않은 까닭은 이 저장소가 어디서 왔는지의 기록이라서다. 다시 쓰지 않는다.
