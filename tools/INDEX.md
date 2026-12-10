# tools 차례

`python3 tools/gen_tool_index.py --write` 가 자마다의 설명 첫 줄을 모아 적는다.
손으로 고치지 않는다.

- ✓ CI 에 걸려 있다 (`.github/workflows/tests.yml`)
- `--check` 를 받는 자는 어긋나면 종료 코드 1 을 낸다

## 재는 자 (103)

| | 자 | `--check` | 언제 돌리나 | 무엇을 |
|---|---|---|---|---|
| ✓ | `answer_fill.py` | ○ | 밀 때마다 · 하루 한 번 | 집필해 둔 조각을 답지(answers/<id>.json)에 채워 넣는다. |
| ✓ | `answer_sync.py` | ○ | 밀 때마다 · 하루 한 번 | 채점하는 정답과 **해설이 말하는 정답**이 같은지 본다. |
| ✓ | `area_tag.py` | ○ | 밀 때마다 · 하루 한 번 | 회차의 **영역 이름**이 성적표가 아는 이름인지 본다. |
| ✓ | `audit_pages.py` | ○ | 밀 때마다 · 하루 한 번 | 화면을 한 줄씩 재는 자. |
| ✓ | `blind_wait.py` | ○ | 밀 때마다 · 하루 한 번 | 검사가 "이쯤이면 됐겠지" 하고 재우는 시간을 잰다. |
|  | `build_wrongbook_assets.py` |  | 사람이 손으로 | Build and audit wrong-answer review assets for final.html. |
| ✓ | `ci_deps.py` | ○ | 문서를 고칠 때 · 밀 때마다 · 하루 한 번 | CI 가 부르는 자가 **거기서 실제로 돌 수 있는지** 본다. |
| ✓ | `ci_steps.py` | ○ | 문서를 고칠 때 · 밀 때마다 · 하루 한 번 | 검사 판에서 앞 걸음이 실패해도 **뒤 걸음이 끝까지 도는지** 본다 · 판 끝에 실패 표를 찍는다. |
| ✓ | `cohort_cover.py` | ○ | 밀 때마다 · 하루 한 번 | **모든 시험에 기준 기록(연도누적 인원)이 들어 있는지** 본다. |
| ✓ | `concept_table.py` | ○ | 밀 때마다 · 하루 한 번 | 개념표(개념 코드 = 강의 번호)가 **화면 스물넷에 따로** 적혀 있다 — 다 같은 말을 하는지 본다. |
| ✓ | `const_sync.py` | ○ | 밀 때마다 · 하루 한 번 | 한 회차 안에서 **문제지와 해설이 같은 상수**를 쓰는지 본다. |
| ✓ | `crop_align.py` | ○ | 밀 때마다 · 하루 한 번 | 문항 크롭이 **그 문항 자리에서** 잘렸는지 본다. |
| ✓ | `crop_answer_leak.py` | ○ | 밀 때마다 · 하루 한 번 | 크롭에 **정답이 인쇄돼 있는지** 센다. |
| ✓ | `crop_boki.py` | ○ | 밀 때마다 · 하루 한 번 | 보기(가·나·다·라)가 크롭에서 통째로 빠진 문항을 찾는다. |
| ✓ | `crop_cut.py` | ○ | 밀 때마다 · 하루 한 번 | 크롭에 **선지가 잘려 나간** 문항을 찾는다. |
| ✓ | `crop_drawn.py` | ○ | 밀 때마다 · 하루 한 번 | 크롭이 **PDF 를 자른 것인가, 글을 그린 것인가**를 잰다. |
|  | `crops_measure.py` |  | 사람이 손으로 | 문항 크롭 이미지를 다른 형식으로 바꾸면 얼마나 줄어드는지 실제로 재 본다. |
| ✓ | `css_syntax.py` | ○ | 밀 때마다 · 하루 한 번 | 화면 안 CSS 가 **닫혀 있는가**. |
| ✓ | `cut_fit.py` | ○ | 밀 때마다 · 하루 한 번 | 시상 컷이 회차의 실제 난이도와 얼마나 맞는지 잰다. |
| ✓ | `cut_link.py` | ○ | 밀 때마다 · 하루 한 번 | 늦춘 기준이 **시험지**를 보고 늦춘 것인지, 그 회차 **사람들**을 보고 늦춘 것인지. |
| ✓ | `dh_absorb.py` | ○ | 밀 때마다 · 하루 한 번 | 집필한 동형문제 조각을 은행으로 옮기면서 **개념 이름을 답지와 맞춘다.** |
|  | `dh_concept_scan.py` |  | 사람이 손으로 | 원 DB의 `concept` 라벨에서 오타 후보를 찾는다. |
| ✓ | `dh_dupe_scan.py` |  | 밀 때마다 · 하루 한 번 | 서로 같은 문항이 된 쌍을 찾는다. 한 시험 안에서도, 시험끼리도 본다. |
| ✓ | `dh_lint.py` |  | 밀 때마다 · 하루 한 번 | 동형문제 상시 검사. 사람이 볼 수 없는 규모(2400문항)를 기계가 매번 훑는다. |
|  | `dh_manifest.py` |  | 사람이 손으로 | 동형문제 재집필용 입력 매니페스트 생성. |
|  | `dh_merge.py` |  | 사람이 손으로 | 집필된 파트 JSON들을 합쳐 donghyung/<examId>.json 을 만든다. |
|  | `dh_normalize.py` |  | 사람이 손으로 | 재집필본의 ASCII 화학 표기를 유니코드로 바꾼다(원칙 9). |
| ✓ | `dh_number.py` | ○ | 밀 때마다 · 하루 한 번 | 기출동형 문항의 **셈이 고른 답과 맞는지** 본다. |
|  | `dh_rebalance.py` |  | 사람이 손으로 | 한 번호에 몰린 정답을 고르게 흩는다. |
|  | `dh_review.py` |  | 사람이 손으로 | 집필된 파트 JSON을 검수용 압축 형식으로 출력. |
| ✓ | `dh_validate.py` |  | 밀 때마다 · 하루 한 번 | 집필된 동형문제(schemaVersion 2, strategy=original-authored) 구조 검증. |
| ✓ | `doc_links.py` | ○ | 문서를 고칠 때 | 문서에 적은 **다른 문서 이름이 눌러서 열리는지** 본다. |
| ✓ | `dupe_pages.py` | ○ | 밀 때마다 · 하루 한 번 | 같은 화면이 두 이름으로 있는 것을 찾고, **한쪽만 고치는 것**을 막는다. |
| ✓ | `editor_note.py` | ○ | 밀 때마다 · 하루 한 번 | 선생님께 남긴 메모가 학생 화면으로 새어 나가지 않는지 본다. |
| ✓ | `font_block.py` | ○ | 밀 때마다 · 하루 한 번 | 바깥 글꼴이 **첫 화면을 인질로 잡는 것**을 푼다. |
| ✓ | `haeseol_index.py` | ○ | 밀 때마다 · 하루 한 번 | 해설 목차(`index_haeseol.html`)가 실제 회차와 맞는지 본다. |
| ✓ | `hub_audit.py` | ○ | 밀 때마다 · 하루 한 번 | 허브(`hub.html`)의 **0회차 표**를 다시 잰다 — 브라우저 없이. |
|  | `hwp_text.py` |  | 사람이 손으로 | HWP 5.0(바이너리) 문제지에서 글자를 뽑는다 — **수식까지 제자리에**. |
|  | `hwpx_exam.py` |  | 사람이 손으로 | 선생님이 한글(HWPX)로 만든 시험지를 읽어 구조로 바꾼다. |
|  | `hwpx_render.py` |  | 사람이 손으로 | HWPX 에서 캔 문제 덩이를 시험지 HTML 로 옮긴다. |
|  | `hwpx_unit_exam.py` |  | 사람이 손으로 | 선생님이 한글(HWPX)로 만든 **반 단위 시험지 + 해설지 한 파일**을 읽는다. |
| ✓ | `ingest_hwpx_exam.py` | ○ | 밀 때마다 · 하루 한 번 | 선생님이 한글(HWPX)로 만든 시험지를 회차로 들인다. |
| ✓ | `ingest_legacy_exam.py` | ○ | 밀 때마다 · 하루 한 번 | 단원별 모의고사 여덟 회차를 성적표 시스템에 들인다. |
| ✓ | `ingest_pdf_exam.py` | ○ | 밀 때마다 · 하루 한 번 | 선생님이 PDF 로 낸 학생별 시험지를 회차로 들인다. |
|  | `ingest_source_paper.py` |  | 사람이 손으로 | 선생님이 주신 **원본 시험지 PDF** 를 저장소에 들인다. |
| ✓ | `ingest_teacher_exam.py` | ○ | 밀 때마다 · 하루 한 번 | 선생님이 만든 시험지(Word·PDF)를 받아들인다 — 크롭·정답·회차 항목까지. |
|  | `ingest_unit_exam.py` |  | 사람이 손으로 | 선생님이 한글(HWPX) 한 파일로 준 **반 시험(문제 + 해설)** 을 파이널 회차로 들인다. |
| ✓ | `input_labels.py` | ○ | 밀 때마다 · 하루 한 번 | 입력칸에 **이름**이 있는지 보고, placeholder 로 지을 수 있으면 지어 넣는다. |
| ✓ | `install_usnco_2026_practice.py` | ○ | usnco-2026-report-upgrade.yml | USNCO 2026 National Part I의 60문항 동형 연습문제를 설치한다. |
| ✓ | `js_syntax.py` | ○ | 밀 때마다 · 하루 한 번 | 화면 안에 박아 넣은 자바스크립트가 **문법이 맞는지** 본다. |
| ✓ | `label_typo.py` |  | 밀 때마다 · 하루 한 번 | 개념·영역·유형 이름의 오타 후보를 뽑는다 (사람이 판단한다). |
| ✓ | `lec_anchor.py` | ○ | 밀 때마다 · 하루 한 번 | 강의(lec-*.html)의 **절마다 닻(id)** 을 단다 — 성적표가 «03절» 로 바로 열 수 있게. |
| ✓ | `lec_audit.py` | ○ | 밀 때마다 · 하루 한 번 | 강의(lec-*.html)를 전수로 훑는다 — **처음 보는 학생이 알아들을 수 있는가.** |
| ✓ | `lec_back.py` | ○ | 밀 때마다 · 하루 한 번 | 강의를 보고 나면 **왔던 자리로** 돌아가야 한다. |
| ✓ | `lec_content.py` | ○ | 밀 때마다 · 하루 한 번 | 강의(lec-*.html)의 **내용**을 기계가 잴 수 있는 데까지 잰다. |
| ✓ | `lec_dt_banner.py` | ○ | 밀 때마다 · 하루 한 번 | DT 성적표에서 연 강의에는 **DT 의 말**로 한 줄을 띄운다. |
| ✓ | `lec_readtime.py` | ○ | 밀 때마다 · 하루 한 번 | 강의마다 **읽는 데 얼마나 걸리는지** 적는다. |
| ✓ | `lec_selfcheck.py` | ○ | 밀 때마다 · 하루 한 번 | 숙제에 **스스로 확인할 기준**이 붙어 있는지 본다. |
| ✓ | `lecture_link.py` | ○ | 밀 때마다 · 하루 한 번 | 틀린 문항이 **정확히 어느 개념강의 한 강**으로 가는지 지킨다. |
|  | `lecture_map.py` |  | 사람이 손으로 | **어느 강의가 어느 개념인가** — 강의(lec-*.html)마다의 개념 표. |
| ✓ | `lecture_quiz.py` | ○ | 밀 때마다 · 하루 한 번 | 강의(lec-*.html)마다 **확인 문제**를 붙인다 — 은행에 이미 있는 문항에서 골라서. |
| ✓ | `lecture_sync.py` | ○ | 밀 때마다 · 하루 한 번 | 틀린 문항이 **실제로 있는 강의**로 가는지 지킨다. |
|  | `legacy_figs.py` |  | 사람이 손으로 | 단원별 여덟 회차에서 그림이 소실된 문항의 그림을 다시 그린다. |
| ✓ | `lie_check.py` | ○ | 밀 때마다 · 하루 한 번 | **자가 거짓말을 하는지** 잰다 — 참·거짓 예시를 주고 맞히는지 본다. |
| ✓ | `mis_sync.py` | ○ | 밀 때마다 · 하루 한 번 | **오개념 카탈로그와 강의의 함정이 같은 말을 하는지** 본다. |
|  | `msg_extract.py` |  | 사람이 손으로 | 대화 기록에서 **사람이 보낸 말만** 뽑아 낸다 — 이름은 가리고. |
| ✓ | `msg_ledger.py` | ○ | 밀 때마다 · 하루 한 번 | 화면이 **사람에게 하는 말**을 한 대장에 모은다. |
| ✓ | `name_guard.py` |  | 밀 때마다 · 하루 한 번 | 공개 저장소에 학생 실명이 다시 들어오는 것을 막는다. |
| ✓ | `name_key.py` | ○ | 밀 때마다 · 하루 한 번 | 네 앱이 **학생 이름을 같은 방식으로 다듬는지** 본다. |
| ✓ | `noindex.py` | ○ | 밀 때마다 · 하루 한 번 | **한 학생의 성적이 뜨는 화면**은 검색에 잡히지 않게 한다. |
| ✓ | `om_cover.py` | ○ | 밀 때마다 · 하루 한 번 | 오답 카드의 **한 줄**이 비어 나가지 않는지 센다. |
| ✓ | `orphan_scan.py` | ○ | 밀 때마다 · 하루 한 번 | 아무도 읽지 않는 자산을 찾는다. |
| ✓ | `page_doors.py` | ○ | 밀 때마다 · 하루 한 번 | **문이 없는 화면**을 찾는다 — 아무 데서도 이름이 불리지 않는 장. |
| ✓ | `page_exams.py` | ○ | 밀 때마다 · 하루 한 번 | 분석 화면들이 저마다 품고 있는 회차 목록이 `exams.json` 과 맞는지 본다. |
| ✓ | `page_honesty.py` | ○ | 밀 때마다 · 하루 한 번 | R&D 화면이 **자기 상태를 말하는지** 본다. |
| ✓ | `pages_budget.py` | ○ | 밀 때마다 · 하루 한 번 | GitHub Pages 한도에 얼마나 가까운지 잰다. |
| ✓ | `paper_crop.py` |  | 밀 때마다 · 하루 한 번 | 시험지 페이지(paper-*.html)의 문항 본문을 **PDF 원문 크롭 그림**으로 바꾼다. |
| ✓ | `pdf_answer_leak.py` | ○ | 밀 때마다 · 하루 한 번 | 문제지 PDF 에 **답이 실려 있는지** 본다. |
| ✓ | `print_styles.py` | ○ | 밀 때마다 · 하루 한 번 | 인쇄해서 쓰는 화면에 **인쇄 규칙**이 있는지 보고, 없으면 넣는다. |
| ✓ | `rate_check.py` | ○ | 밀 때마다 · 하루 한 번 | 문제지에 적혀 있던 **공식 정답률**이 성한지 본다 — `exams.json` 의 `rate`. |
|  | `regen_seed_cohort.py` |  | 사람이 손으로 | 동형 2종(kch1to3-b, kch1to2-b) 시드 코호트 영역벡터 재생성. |
|  | `regrade_kch1to3b_q11.py` |  | 사람이 손으로 | kch1to3-b Q11 재채점 스크립트 (2026-07-07) |
| ✓ | `report_data.py` | ○ | 밀 때마다 · 하루 한 번 | 회차마다 **성적표가 무엇을 말할 수 있고 무엇이 비는지** 한 판에 편다. |
| ✓ | `report_msg.py` | ○ | 밀 때마다 · 하루 한 번 | 성적표가 **아이를 어디에 세우는 말**을 할 때, 다음 걸음을 같이 말하는지 본다. |
| ✓ | `restore_next_student_button.py` |  | usnco-2026-report-upgrade.yml | 교사용 채점 결과 화면의 '다음 학생 채점' 동선을 항상 눈에 띄게 유지한다. |
|  | `review_queue.py` |  | 사람이 손으로 | 사람이 검수할 것을 **급한 순서로** 줄 세운다. |
| ✓ | `sci_notation.py` | ○ | 밀 때마다 · 하루 한 번 | 학생이 읽는 글의 **과학 표기**가 한 벌인지 잰다 — 그리고 함부로 안 고친다. |
| ✓ | `score_rule.py` | ○ | 밀 때마다 · 하루 한 번 | **시험지에 인쇄된 배점 규칙**과 채점기가 쓰는 배점을 맞대어 본다. |
| ✓ | `seed_stats.py` | ○ | 밀 때마다 · 하루 한 번 | index.html 의 두 코호트가 서로 어긋나지 않는지 본다 — SEEDS 와 STATIC_STATS. |
| ✓ | `start_index.py` | ○ | 밀 때마다 · 하루 한 번 | `START_HERE_index.html` 이 실제 파일과 맞는지 본다. |
| ✓ | `store_ledger.py` | ○ | 밀 때마다 · 하루 한 번 | 이 브라우저에 **무엇을 남기는지** 적어 두고, 늘어나면 한 번 묻게 한다. |
| ✓ | `submit_link.py` | ○ | 밀 때마다 · 하루 한 번 | 학생이 **스스로 풀고 내는 문**이 회차마다 제대로 서 있는지 본다. |
| ✓ | `sw_freshness.py` | ○ | 밀 때마다 · 하루 한 번 | **낡아도 되는 파일과 낡으면 안 되는 파일**을 서비스워커가 갈라 놓았는지 본다. |
| ✓ | `term_drift.py` | ○ | 밀 때마다 · 하루 한 번 | **본문**이 같은 말을 두 가지로 적고 있지 않은지 잰다. |
| ✓ | `test_nosheet.py` | ○ | 밀 때마다 · 하루 한 번 | 브라우저를 띄우는 검사는 **모두 시트를 막고 시작한다.** |
| ✓ | `theme.py` | ○ | 밀 때마다 · 하루 한 번 | 화면 261장에 **같은 옷**을 입힌다. |
| ✓ | `todo_status.py` | ○ | 밀 때마다 · 하루 한 번 | 남은 일 — 한 자리에서 **재어서** 답한다. |
| ✓ | `twin_cover.py` | ○ | 밀 때마다 · 하루 한 번 | 틀린 문항에 **같은 개념의 동형문제**가 붙는지 회차마다 잰다. |
| ✓ | `type_norm.py` | ○ | 밀 때마다 · 하루 한 번 | 같은 말을 두 가지로 적고 있지 않은지 본다. |
|  | `unit_unify.py` |  | 사람이 손으로 | DT 단원 표기 통일 패치 (같은 과목 내 드리프트 7건) |
| ✓ | `upgrade_usnco_2026_report.py` | ○ | usnco-2026-report-upgrade.yml | USNCO 2026 National Part I를 기존 final 리포트 품질로 통합한다. |
| ✓ | `verify_status.py` | ○ | 밀 때마다 · 하루 한 번 | 해설을 **어디까지 사람이 봤는지** 세고, 뒤로 가지 않게 막는다. |
| ✓ | `void_check.py` | ○ | 밀 때마다 · 하루 한 번 | 출제 뒤 **폐기된 문항**이 제대로 처리돼 있는지 본다 — `exams.json` 의 `voided`. |

## 만드는 자 (22)

| | 자 | `--check` | 언제 돌리나 | 무엇을 |
|---|---|---|---|---|
|  | `gen_chunks.py` |  | 만들 때 사람이 | 집필 에이전트에게 건네줄 **재료 묶음**을 저장소에서 다시 만들어 낸다. |
|  | `gen_cohort_baseline.py` |  | 만들 때 사람이 | 성적표 엑셀(.xlsm)에서 **익명 통계**만 뽑아 `cohort/baseline.json` 을 만든다. |
| ✓ | `gen_cohort_from_seeds.py` | ○ | 밀 때마다 · 하루 한 번 | 단원평가 아홉 회차의 **석차 모집단**을 index.html 안에서 되찾는다. |
| ✓ | `gen_cut_adj.py` | ○ | 밀 때마다 · 하루 한 번 | 어려웠던 회차의 시상 기준을 조금 늦춰 준다 → `exams.json` 의 `cutAdj` |
| ✓ | `gen_exam_fallback.py` |  | 밀 때마다 · 하루 한 번 · usnco-2026-report-upgrade.yml | `exams.json` 을 `final.html`·`final-submit.html` 안에 예비본으로 심는다. |
| ✓ | `gen_exam_solflag.py` |  | 밀 때마다 · 하루 한 번 · usnco-2026-report-upgrade.yml | `exams.json` 의 `solFull` 을 `answers/<id>.json` 에서 만든다. |
| ✓ | `gen_exam_titles.py` |  | 밀 때마다 · 하루 한 번 | `AppsScript-Code.gs` 의 EXAM_TITLES 를 `exams.json` + 옛 시험 목록에서 만든다. |
| ✓ | `gen_expl_html.py` | ○ | 밀 때마다 · 하루 한 번 | `explanation`(글) 에서 `explanationHtml`(해설지에 실릴 꼴) 을 만든다. |
| ✓ | `gen_gas_cohort.py` |  | 밀 때마다 · 하루 한 번 | `AppsScript-Code.gs` 의 EXAM_COHORT 를 `exams.json` + `cohort/baseline.json` 에서 만든다. |
| ✓ | `gen_gas_keys.py` |  | deploy-apps-script.yml · 밀 때마다 · 하루 한 번 | 정답표를 창구(AppsScript-Code.gs)에 실어, 보내온 점수를 서버가 **다시 세게** 한다. |
| ✓ | `gen_gas_msgexams.py` |  | 밀 때마다 · 하루 한 번 | `AppsScript-Code.gs` 의 MSG_EXAMS 를 `exams.json` 의 영역 데이터로 만든다. |
| ✓ | `gen_omlib.py` | ○ | 밀 때마다 · 하루 한 번 | 오개념 라이브러리(OMLIB)를 **한 벌로** 맞춘다 — final.html 이 원본이다. |
| ✓ | `gen_pool_cohort.py` |  | 밀 때마다 · 하루 한 번 | 같은 범위의 시험을 본 학생들과 **석차 모집단을 합친다** → `cohort/baseline.json` |
| ✓ | `gen_pool_index.py` | ○ | 밀 때마다 · 하루 한 번 · usnco-2026-report-upgrade.yml | 2400문항을 개념으로 찾을 수 있게 색인을 만든다 → `donghyung/index.json` |
| ✓ | `gen_qmatrix_tags.py` | ○ | 밀 때마다 · 하루 한 번 | `qmatrix-editor.html` 이 품고 있는 **유형 태그 표**를 exams.json 에서 다시 뽑는다. |
| ✓ | `gen_retry_pool.py` | ○ | 밀 때마다 · 하루 한 번 | 「즉시 재도전 10제」가 고를 문항 풀(`retry-pool.json`)을 만든다. |
| ✓ | `gen_review_notes.py` | ○ | 밀 때마다 · 하루 한 번 | 확인 필요(reviewNote) 를 한 장에 모은다. |
| ✓ | `gen_sol_page.py` | ○ | 밀 때마다 · 하루 한 번 · usnco-2026-report-upgrade.yml | `sol-final-<id>.html` 해설지를 `answers/<id>.json` 에서 만든다. |
| ✓ | `gen_student_final.py` | ○ | 밀 때마다 · 하루 한 번 | 학생별 파이널 시험을 짓는다 — 한 사람이 곧 한 회차다. |
| ✓ | `gen_student_packets.py` | ○ | 밀 때마다 · 하루 한 번 | 수업 한 벌에 필요한 것을 학생마다 미리 셈해 둔다 — student-packets.json. |
| ✓ | `gen_sw_version.py` | ○ | 밀 때마다 · 하루 한 번 | 서비스워커 캐시 이름을 **껍데기 파일의 내용**에서 짓는다. |
| ✓ | `gen_tool_index.py` | ○ | 문서를 고칠 때 · 밀 때마다 · 하루 한 번 | 자 예순 개의 **차례**를 만든다 — `tools/INDEX.md`. |

---

자 125개 · 판에 걸린 것 102개 · `--check` 를 받는 것 88개 · 아무도 안 돌리는 것 0개 · 표에는 있는데 없는 자물쇠 0개
