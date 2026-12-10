#!/usr/bin/env python3
"""검사 판에서 앞 걸음이 실패해도 **뒤 걸음이 끝까지 도는지** 본다 · 판 끝에 실패 표를 찍는다.

왜 이 자가 있나
---------------
GitHub 판은 걸음(step)을 한 줄로 세운다. 한 걸음이 실패하면 **뒤 걸음은 전부
건너뛴다.** 2026-09-12 무렵부터 석 달 동안 `test` 판은 95번째 «시험끼리 겹치는
문항» 에서 멈췄고, 빠른 판은 8번째 «서비스워커 캐시 이름» 에서, docx 판은
8번째에서 멈췄다. 그 뒤에 선 검사 **여든여덟 개**가 한 번도 안 돌았다 —
«공개 저장소에 학생 실명이 없다» · «크롭에 정답이 인쇄돼 나가지 않는다» ·
«채점하는 정답과 해설이 말하는 정답이 같은가» · «학부모가 걷는 길» 까지.
그 사이 무엇이 새로 깨져도 빨간불 색은 그대로였다.

    돌 수 있는 것과 걸어 둔 것은 다르다      (ci_deps)
    걸지 않은 자는 없는 자와 같다            (ci_deps)
    **앞에서 막히면 걸어 둔 자도 안 돈다**    ← 여기

무엇을 보나 (`--check`)
-----------------------
  ① 검사 판(tests.yml · docs.yml · KMChC 의 engine-sync.yml)의 job 마다, 첫 걸음(checkout) 뒤의 모든
     걸음에 `if: ${{ !cancelled() }}` (또는 `always()`) 가 붙어 있는가.
     새 걸음을 붙이면서 이 줄을 빠뜨리면 여기서 걸린다.
  ② job 마다 맨 끝에 «결과 요약» 걸음(`ci_steps.py --summary`)이 있는가.
  ③ 아래 `summarize()` 가 참·거짓 예시를 맞히는가(창구를 안 두드린다).
  ④ **main 에 스스로 커밋·푸시하는 판**이 push 로 저절로 돌지 않는가.
     `usnco-2026-report-upgrade.yml` 은 한 번 쓰고 남아, 도구 파일 하나만 바뀌어도
     저절로 돌아 USNCO 해설을 8/20 판으로 덮어쓰고 검사 전에 main 에 밀 수
     있었다(9/11 에 실제로 돌았는데 네 번째 걸음에서 실패해 운 좋게 멈췄다).
     «한 번 돌리고 끝» 인 판은 workflow_dispatch(손으로 누름)만 둔다.

판 끝에 찍는 것 (`--summary`)
------------------------------
같은 판의 걸음 결과를 GitHub 에서 읽어 «걸음 N개 가운데 실패 M개» 와 실패한
걸음 이름을 실행 요약(초록이어도 보이는 자리)에 적는다. 선생님이 빨간불 메일을
받고 실행 화면을 열면 맨 위에서 **무엇이 몇 개 깨졌는지**를 바로 본다.
⚠ 이 걸음은 판정을 하지 않는다. 판의 빨간불·초록불은 실패한 걸음 자체가 낸다
  — 요약을 못 만들어도(망·권한) 판정은 그대로다. 그래서 늘 0 으로 끝난다.

    python3 tools/ci_steps.py            # 판마다 가려질 수 있는 걸음
    python3 tools/ci_steps.py --check    # 가려질 걸음이 있으면 빨간불 (CI용)
    python3 tools/ci_steps.py --summary  # (CI 안에서만) 이 판의 실패 표
"""
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WFDIR = os.path.join(ROOT, '.github', 'workflows')

# 걸음이 독립인 판. 배포(deploy-apps-script)·창구 점검(health)은 앞 걸음의
# 결과를 받아 다음 걸음이 움직이므로 «앞이 실패하면 멈춘다» 가 맞다 — 여기 안 넣는다.
CHECK_FLOWS = ['tests.yml', 'docs.yml', 'engine-sync.yml']   # exam · DT · KMChC 의 검사 판

# 앞이 실패해도 도는 조건. failure() 는 «실패했을 때만» 도는 뒷정리(스크린샷 올리기)라 이것도 된다.
UNMASK = re.compile(r'^\s+if:.*(!cancelled\(\)|always\(\)|failure\(\))')
STEP = re.compile(r'^      - (name|uses):\s*(.*)$')
JOB = re.compile(r'^  ([A-Za-z_][\w-]*):\s*$')


def jobs_of(text):
    """판 글 → [(job, [(걸음 첫 줄, 걸음 몸통 줄들)])]. YAML 꾸러미 없이 읽는다
    (CI 의 파이썬에는 PyYAML 이 없다 — ci_deps 가 그것을 막는다)."""
    out, job, steps, cur = [], None, None, None
    in_jobs = False
    for ln in text.split('\n'):
        if ln.startswith('jobs:'):
            in_jobs = True
            continue
        if not in_jobs:
            continue
        m = JOB.match(ln)
        if m:
            if job is not None:
                out.append((job, steps))
            job, steps, cur = m.group(1), [], None
            continue
        if STEP.match(ln):
            cur = [ln, []]
            steps.append(cur)
            continue
        if cur is not None:
            if ln.startswith('        ') or not ln.strip():
                cur[1].append(ln)          # 걸음 몸통(8칸 들여쓰기 이상)
            else:
                cur = None                 # 걸음 사이 주석 · job 의 다른 칸
    if job is not None:
        out.append((job, steps))
    return out


def masked(text):
    """가려질 수 있는 걸음과 요약 걸음이 없는 job."""
    bad = []
    for job, steps in jobs_of(text):
        for i, (head, body) in enumerate(steps):
            if i == 0:
                continue                      # checkout — 이것이 실패하면 볼 것이 없다
            if not any(UNMASK.match(b) for b in body):
                bad.append('%s: «%s» 에 if: ${{ !cancelled() }} 가 없다 — 앞 걸음이 '
                           '실패하면 이 걸음은 안 돈다' % (job, STEP.match(head).group(2).strip()))
        if steps and not any('ci_steps.py --summary' in b for b in steps[-1][1]):
            bad.append('%s: 맨 끝에 «결과 요약» 걸음(python3 tools/ci_steps.py --summary)이 없다' % job)
    return bad


def self_pushing(text):
    """④ push 로 저절로 돌면서 스스로 git push 하는 판인가."""
    m = re.search(r'^on:\s*\n((?:[ \t]+.*\n|\s*\n)+)', text, re.M)
    on = m.group(1) if m else ''
    triggered = re.search(r'^\s{2}push:', on, re.M) or re.search(r'^on:\s*\[?[^\n]*\bpush\b', text, re.M)
    pushes = re.search(r'^\s+(?:git push|git -c [^\n]*push)\b', re.sub(r'#.*$', '', text, flags=re.M), re.M)
    return bool(triggered and pushes)


def summarize(job_json, me=None):
    """GitHub 의 job 하나(걸음 목록) → (센 걸음 수, 실패한 걸음 이름들, 건너뛴 걸음 이름들).

    «Set up job» · «Post …» · «Complete job» 같은 판의 살림 걸음과 요약 걸음
    자신은 세지 않는다. 아직 끝나지 않은 걸음(요약이 도는 그 순간의 자기 자신)도 뺀다."""
    steps = job_json.get('steps') or []
    counted, failed, skipped = 0, [], []
    for s in steps:
        name = s.get('name') or ''
        if name in ('Set up job', 'Complete job') or name.startswith('Post ') \
                or (me and name == me) or s.get('status') != 'completed':
            continue
        counted += 1
        if s.get('conclusion') == 'failure':
            failed.append(name)
        elif s.get('conclusion') == 'skipped':
            skipped.append(name)
    return counted, failed, skipped


def pick_job(jobs, runner, me):
    """목록에서 **지금 이 요약을 돌리는 판**을 고른다.

    러너 이름(RUNNER_NAME)이 API 의 runner_name 과 늘 같지는 않았다(12/10 첫 판에서
    못 찾았다). 그래서 둘째 길로, 돌고 있는 판 가운데 **요약 걸음 말고는 다 끝난
    판**을 고른다 — 요약은 맨 끝 걸음이라 그 순간 그런 판은 이 판뿐이다."""
    running = [j for j in jobs if j.get('status') == 'in_progress']
    by_runner = [j for j in running if runner and j.get('runner_name') == runner]
    if len(by_runner) == 1:
        return by_runner[0]

    def at_end(j):
        rest = [s for s in (j.get('steps') or [])
                if s.get('name') not in ('Set up job', 'Complete job', me)
                and not (s.get('name') or '').startswith('Post ')]
        return rest and all(s.get('status') == 'completed' for s in rest)
    ends = [j for j in running if at_end(j)]
    return ends[0] if len(ends) == 1 else None


def self_test():
    """③ 참·거짓 예시. 틀리면 요약이 거짓말을 한다."""
    errs = []
    job = {'steps': [
        {'name': 'Set up job', 'status': 'completed', 'conclusion': 'success'},
        {'name': '원점수 채점 규칙', 'status': 'completed', 'conclusion': 'success'},
        {'name': '시험끼리 겹치는 문항', 'status': 'completed', 'conclusion': 'failure'},
        {'name': '공개 저장소에 학생 실명이 없다', 'status': 'completed', 'conclusion': 'success'},
        {'name': '오프라인 캐시', 'status': 'completed', 'conclusion': 'skipped'},
        {'name': '결과 요약', 'status': 'in_progress', 'conclusion': None},
        {'name': 'Post Run actions/checkout@v4', 'status': 'pending', 'conclusion': None},
    ]}
    n, f, s = summarize(job, me='결과 요약')
    if (n, f, s) != (4, ['시험끼리 겹치는 문항'], ['오프라인 캐시']):
        errs.append('summarize 가 틀렸다: %r' % ((n, f, s),))
    other = {'name': 'test', 'status': 'in_progress', 'runner_name': 'X', 'steps': [
        {'name': '원점수 채점 규칙', 'status': 'completed'}, {'name': '오프라인 캐시', 'status': 'in_progress'},
        {'name': '결과 요약', 'status': 'pending'}]}
    quick = {'name': '빠른 판', 'status': 'in_progress', 'runner_name': 'Y', 'steps': [
        {'name': 'Set up job', 'status': 'completed'}, {'name': '원점수 채점 규칙', 'status': 'completed'},
        {'name': '결과 요약', 'status': 'queued'}, {'name': 'Post Run actions/checkout@v4', 'status': 'pending'}]}
    if (pick_job([other, quick], 'Z', '결과 요약') or {}).get('name') != '빠른 판':
        errs.append('러너 이름이 안 맞을 때 끝에 다다른 판을 못 골랐다')
    if (pick_job([other, quick], 'X', '결과 요약') or {}).get('name') != 'test':
        errs.append('러너 이름이 맞는 판을 못 골랐다')
    good = ('jobs:\n  a:\n    steps:\n      - uses: actions/checkout@v4\n'
            '      - name: 하나\n        if: ${{ !cancelled() }}\n        run: python3 tools/x.py\n'
            '      - name: 결과 요약\n        if: ${{ always() }}\n        run: python3 tools/ci_steps.py --summary\n')
    if masked(good):
        errs.append('가려지지 않는 판을 가려진다고 했다: %r' % masked(good))
    bad = good.replace('        if: ${{ !cancelled() }}\n', '', 1)
    if len(masked(bad)) != 1:
        errs.append('if 가 빠진 걸음을 못 잡았다: %r' % masked(bad))
    nosum = good.replace('python3 tools/ci_steps.py --summary', 'echo 끝')
    if not any('결과 요약' in b for b in masked(nosum)):
        errs.append('요약 걸음이 빠진 판을 못 잡았다')
    loop = ('on:\n  push:\n    branches: [main]\n  workflow_dispatch:\n\njobs:\n  a:\n    steps:\n'
            '      - name: 밀기\n        run: |\n          git commit -m x\n          git push\n')
    if not self_pushing(loop):
        errs.append('push 로 돌며 스스로 미는 판을 못 잡았다')
    if self_pushing(loop.replace('  push:\n    branches: [main]\n', '')):
        errs.append('손으로만 도는 판을 막았다')
    return errs


def write_summary():
    """CI 안에서만 돈다. 실패해도 0 으로 끝난다(판정은 걸음들이 한다)."""
    repo = os.environ.get('GITHUB_REPOSITORY')
    run = os.environ.get('GITHUB_RUN_ID')
    attempt = os.environ.get('GITHUB_RUN_ATTEMPT', '1')
    runner = os.environ.get('RUNNER_NAME')
    out = os.environ.get('GITHUB_STEP_SUMMARY')
    if not (repo and run and runner):
        print('CI 밖이다 — 요약을 만들지 않는다')
        return 0
    url = 'https://api.github.com/repos/%s/actions/runs/%s/attempts/%s/jobs?per_page=100' % (repo, run, attempt)
    req = urllib.request.Request(url, headers={'Accept': 'application/vnd.github+json'})
    tok = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if tok:
        req.add_header('Authorization', 'Bearer ' + tok)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
    except Exception as e:                      # noqa: BLE001 — 요약은 덤이다
        print('::warning title=결과 요약::걸음 결과를 못 읽었다 (%s) — 판정은 그대로다' % e)
        return 0
    me = os.environ.get('SUMMARY_STEP', '결과 요약')
    job = pick_job(data.get('jobs', []), runner, me)
    if not job:
        seen = ', '.join('%s(%s)' % (j.get('name'), j.get('runner_name')) for j in data.get('jobs', []))
        print('::warning title=결과 요약::이 판을 목록에서 못 찾았다(%s · 나 %s) — 판정은 그대로다' % (seen, runner))
        return 0
    n, failed, skipped = summarize(job, me=me)
    lines = ['### %s — 걸음 %d개 가운데 실패 %d개' % (job.get('name'), n, len(failed)), '']
    if failed:
        lines += ['- ✗ ' + f for f in failed]
        print('::error title=실패한 걸음 %d개::%s' % (len(failed), ' · '.join(failed)))
    else:
        lines.append('모두 통과')
    if skipped:
        lines += ['', '건너뛴 걸음 %d개(앞이 취소됐거나 조건이 안 맞았다):' % len(skipped)]
        lines += ['- ' + s for s in skipped]
    print('\n'.join(lines))
    if out:
        with open(out, 'a', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
    return 0


def main():
    if '--summary' in sys.argv:
        sys.exit(write_summary())
    check = '--check' in sys.argv
    bad = []
    for name in CHECK_FLOWS:
        p = os.path.join(WFDIR, name)
        if not os.path.exists(p):
            continue
        text = open(p, encoding='utf-8').read()
        found = masked(text)
        n = sum(len(s) for _, s in jobs_of(text))
        print('[%s] 걸음 %d개 · 가려질 수 있는 것 %d개' % (name, n, len(found)))
        bad += ['%s: %s' % (name, b) for b in found]
    for p in sorted(os.listdir(WFDIR)) if os.path.isdir(WFDIR) else []:
        if p.endswith(('.yml', '.yaml')):
            if self_pushing(open(os.path.join(WFDIR, p), encoding='utf-8').read()):
                bad.append('%s: push 로 저절로 돌면서 스스로 main 에 민다 — 한 번 쓰는 판은 '
                           'workflow_dispatch 만 둔다' % p)
    errs = self_test()
    for e in errs:
        print('FAIL 자기 예시: ' + e)
    for b in bad:
        print('  ✗ ' + b)
    if not bad and not errs:
        print('PASS 앞 걸음이 실패해도 뒤 걸음이 끝까지 돈다')
    sys.exit(1 if check and (bad or errs) else 0)


if __name__ == '__main__':
    main()
