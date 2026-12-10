#!/usr/bin/env python3
"""CI 가 부르는 자가 **거기서 실제로 돌 수 있는지** 본다.

왜 이 자가 있나
---------------
2026-08-10 에 GitHub 판 검사를 열어 보니 **여섯 번 가운데 여섯 번이 빨간불**
이었다. 그런데 아무도 안 보고 있었다 — 나도 손에서만 돌려 보고 초록이라고
말하고 있었다.

까닭은 하나였다. **자는 있는데 그 자가 CI 에서 돌 수 없었다.**

    tools/crop_align.py        import fitz      → ModuleNotFoundError
    tools/pdf_answer_leak.py   import pymupdf   → ModuleNotFoundError

PyMuPDF 를 설치하는 줄이 없었다. 즉 크롭이 한 칸 밀리는 것도, 문제지에 답이
실리는 것도 **CI 는 한 번도 막은 적이 없다.** 사람이 손으로 돌릴 때만 걸렸다.

같은 날 브라우저 검사에서도 같은 일을 했다.

    DT        tests/narrow.js 를 playwright **설치보다 앞**에 걸었다
    KMChC     브라우저가 없는 CI 에 REQUIRE_BROWSER=1 로 세 개를 걸었다
    study64   같음 — 그 뒤 선생님 커밋 일곱 개가 그것 때문에 빨간불이었다

이 저장소들의 원칙이 "재는 것과 막는 것은 다르다" 인데, 그 한 칸 앞에 더
있는 것이 이것이다 — **돌 수 있는 것과 걸어 둔 것은 다르다.**

무엇을 보나
-----------
  ① CI 가 부르는 `tools/*.py` 가 바깥 꾸러미를 쓰면, 그것을 설치하는 줄이
     같은 판에 있는가
  ② CI 가 부르는 `node tests/*.js` 가 playwright 를 쓰면
     ㄱ. 설치하는 줄이 있는가
     ㄴ. 그 줄이 **이 단계보다 앞에** 있는가 (뒤면 못 찾는다)
  ③ `--check` 를 가진 자를 판이 **부르기는 하는가**
  ④ `tests/*.js` 를 판이 **부르기는 하는가** (2026-12-10 — 두 줄이 넉 달 빠져 있었다)

⚠ 빨간불이 아니라 **못 도는 것**을 잡는 자다. 검사가 통째로 안 돌면 그 아래
  자들도 다 안 돈다 — 한 줄 때문에 판 전체가 죽는다.

③ 은 같은 날 손으로 찾다 나온 것이다. KMChC 에 `audit_pages`·`input_labels`·
`js_syntax`·`theme` 넷이 들어와 있고 README 자물쇠 표에도 적혀 있는데,
**판이 한 번도 안 불렀다.** 앞서 `print_ink` 도 같은 상태였다. 지어서 넣어
두고 거는 것을 잊으면 표만 늘고 막는 것은 없다.

    돌 수 있는 것과 걸어 둔 것은 다르다  ← ①②
    걸지 않은 자는 없는 자와 같다        ← ③

짓기만 하는 자(`--check` 가 없는 것 — exam 의 dh_* 처럼 자료를 만드는 것)는
안 센다. 판에 있을 것이 아니기 때문이다.

    python3 tools/ci_deps.py           # 판마다 무엇이 필요한가
    python3 tools/ci_deps.py --check   # 못 도는 자·안 걸린 자가 있으면 빨간불
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 꾸러미 이름과 import 이름이 다른 것. 사람이 알아야 하는 것이라 적어 둔다.
ALIAS = {
    'fitz': 'PyMuPDF', 'pymupdf': 'PyMuPDF',
    'PIL': 'Pillow', 'yaml': 'PyYAML', 'bs4': 'beautifulsoup4',
}

STEP_PY = re.compile(r'run:\s*python3?\s+(tools/[a-z_0-9]+\.py|tests/[a-z_0-9]+\.py)')
STEP_JS = re.compile(r'run:\s*(?:[A-Z_]+=\S+\s+)*node\s+(tests/[a-z\-0-9]+\.js)')
PIP = re.compile(r'pip install[^\n]*?((?:--\S+\s+)*)([A-Za-z0-9_.\- ]+)$', re.M)
PW_INSTALL = re.compile(r'playwright install|npm install --prefix tests|npm ci --prefix tests')
# ⚠ **자를 한 번 좁혔다.** 처음에는 `node tests/*.js` 를 모두 브라우저 검사로
#   보고 playwright 를 요구했다. 그랬더니 KMChC 의 engine-sync.js·read-api.js
#   처럼 브라우저를 아예 안 쓰는 검사까지 걸었다. 그리고 NODE_PATH 를 **단계
#   마다** 찾아서, exam 처럼 판 전체 `env:` 로 주는 저장소를 통째로 걸었다.
#   넓게 잡는 자는 사람이 경고를 무시하게 만든다 — 파일을 열어 확인한다.
NEEDS_PW = re.compile(r'require\([\'"]?[^\'")]*playwright|PLAYWRIGHT_MODULE')
# 건너뛰기를 막는 스위치. 이것이 없으면 playwright 가 없을 때 **조용히 0** 으로
# 끝난다 — 건너뛴 것은 초록으로 세지 않는다.
REQUIRE = re.compile(r'REQUIRE_BROWSER')


# tests/ 에 있지만 판에 **일부러** 안 거는 것과 그 까닭. 비워 두면 다 건다.
TESTS_NOT_IN_CI = {
}


def third_party(path, seen=None):
    """이 파일이 **끝까지 따라가** 쓰는 바깥 꾸러미 이름들.

    ⚠ **한 번 얕게 봤다.** 처음에는 CI 가 이름을 적어 둔 파일 하나만 열었다.
      그런데 exam 의 `crop_align.py` 는 제 안에서 `build_wrongbook_assets` 를
      부르고, 그쪽이 `numpy` 를 쓴다. 그래서 이 자가 초록불을 주고도 CI 는
      `ModuleNotFoundError: numpy` 로 죽었다 — **자가 거짓말을 했다.**
      같은 저장소의 자를 만나면 넘어가지 말고 **그 안으로 들어간다.**
    """
    std = set(sys.stdlib_module_names)
    seen = seen if seen is not None else set()
    if path in seen:
        return set()                       # 서로 부르는 자들이 있어도 안 돈다
    seen.add(path)
    out = set()
    try:
        s = open(os.path.join(ROOT, path), encoding='utf-8').read()
    except OSError:
        return out
    for a, b in re.findall(r'^\s*import (\w+)|^\s*from (\w+) import', s, re.M):
        mod = a or b
        if not mod or mod in std:
            continue
        here = None
        for d in ('tools', 'tests'):
            p = os.path.join(d, mod + '.py')
            if os.path.exists(os.path.join(ROOT, p)):
                here = p
                break
        if here:
            out |= third_party(here, seen)  # 같은 저장소의 자 — 그 안까지 본다
            continue
        out.add(mod)
    return out


def workflows():
    return sorted(glob.glob(os.path.join(ROOT, '.github', 'workflows', '*.yml')))


def main():
    check = '--check' in sys.argv
    bad, seen = [], 0

    for wf in workflows():
        text = open(wf, encoding='utf-8').read()
        name = os.path.relpath(wf, ROOT)

        installed = set()
        for _, pkgs in PIP.findall(text):
            installed |= {p for p in pkgs.split() if not p.startswith('-')}

        py = sorted(set(STEP_PY.findall(text)))
        js = sorted(set(STEP_JS.findall(text)))
        if not py and not js:
            continue
        seen += 1
        print('[%s] python 자 %d개 · 브라우저 검사 %d개 · 설치 %s'
              % (name, len(py), len(js), ' '.join(sorted(installed)) or '(없음)'))

        # ① python 꾸러미
        for f in py:
            for mod in sorted(third_party(f)):
                pkg = ALIAS.get(mod, mod)
                if pkg not in installed and mod not in installed:
                    bad.append('%s: `%s` 가 %s 를 쓰는데 설치하는 줄이 없다 '
                               '(pip install %s)' % (name, f, mod, pkg))

        # ② playwright — 브라우저를 **실제로 쓰는** 검사만 본다
        browser = []
        for f in js:
            try:
                src = open(os.path.join(ROOT, f), encoding='utf-8').read()
            except OSError:
                continue
            if NEEDS_PW.search(src):
                browser.append((f, bool(REQUIRE.search(src))))
        # NODE_PATH 는 판 전체 env 로 줄 수도 있다(exam 이 그렇게 한다)
        job_env = 'NODE_PATH' in re.sub(r'run:[^\n]*', '', text)
        if browser:
            m = PW_INSTALL.search(text)
            if not m:
                bad.append('%s: 브라우저 검사 %s 가 걸려 있는데 playwright 를 '
                           '설치하는 줄이 없다'
                           % (name, ', '.join(f for f, _ in browser)))
            else:
                for f, guarded in browser:
                    at = text.find('node ' + f)
                    if at < 0:
                        at = text.find(f)
                    if 0 <= at < m.start():
                        how = ('빨간불이 난다' if guarded
                               else '**조용히 건너뛴다** — 건너뛴 것은 초록이 아니다')
                        bad.append('%s: `%s` 가 playwright 설치보다 **앞**에 있다 '
                                   '— %s' % (name, f, how))
                    if not job_env and 'NODE_PATH' not in text[max(0, at - 200):at]:
                        bad.append('%s: `%s` 에 NODE_PATH=tests/node_modules 가 '
                                   '없다 — 설치해도 못 찾는다' % (name, f))

    # ③ `--check` 가 있는데 **어느 판도 안 부르는** 자. 지어서 넣어 두고 거는
    #    것을 잊으면 자물쇠 표만 늘고 막는 것은 없다.
    all_ci = '\n'.join(open(w, encoding='utf-8').read() for w in workflows())
    idle = []
    for t in sorted(glob.glob(os.path.join(ROOT, 'tools', '*.py'))):
        base = os.path.basename(t)
        if base == os.path.basename(__file__):
            continue
        try:
            src = open(t, encoding='utf-8').read()
        except OSError:
            continue
        if '--check' not in src:
            continue                   # 짓기만 하는 자 — 판에 있을 것이 아니다
        # 스스로 도는 자가 아니라 **불러 쓰는 표**는 여기 걸 것이 아니다.
        # `tools/lecture_map.py` 는 강의↔개념 표라 실행 자리가 없는데, 제
        # 머리말에 «`lecture_quiz.py --check` 가 센다» 고 적었다는 이유로
        # 걸렸다. 글자가 아니라 **스스로 돌 수 있는가**로 가른다.
        if "__main__" not in src:
            continue
        if base not in all_ci:
            idle.append('tools/' + base)
    # ④ `tests/*.js` 도 같다. ⚠ 2026-08-10 에 판을 합치다가 `node tests/engine-sync.js`
    #    · `node tests/read-api.js` 두 줄이 **소리 없이 빠졌다.** 그 뒤 넉 달 동안
    #    README 는 "갈라지면 빨간불" 이라고 적고 있었지만 판은 그 검사를 한 번도
    #    안 불렀다(2026-12-10 점검에서 찾음). ③ 은 tools/ 만 봐서 이것을 못 잡았다.
    #    tests/ 에 있는 검사는 **모두** 어느 판이든 불러야 한다. 일부러 안 거는 것은
    #    TESTS_NOT_IN_CI 에 까닭과 함께 적는다.
    for t in sorted(glob.glob(os.path.join(ROOT, 'tests', '*.js'))):
        base = os.path.basename(t)
        # `_` 로 시작하는 것은 다른 검사가 불러 쓰는 살림살이(흉내·마개)이고
        # `run.js` 는 검사를 돌리는 판이다 — 혼자서는 검사가 아니다.
        if base in TESTS_NOT_IN_CI or base.startswith('_') or base == 'run.js':
            continue
        if ('tests/' + base) not in all_ci:
            idle.append('tests/' + base)
    if idle:
        bad.append('판이 **한 번도 안 부르는** 자 %d개 — 걸지 않은 자는 없는 자와 '
                   '같다:\n    %s' % (len(idle), '\n    '.join(idle)))

    if not seen:
        print('이 저장소의 판에는 부르는 자가 없다.')
        if check:
            print('PASS')
        return 0

    if bad:
        print('\n⚠ CI 에서 **돌 수 없는** 자리 %d곳' % len(bad))
        for b in bad:
            print('  ' + b)
        print('\n한 줄이 못 돌면 그 아래 자들도 다 안 돈다 — 판 전체가 죽는다.')
        if check:
            print('\nFAIL')
            return 1
        return 0

    print('\nCI 가 부르는 자들이 거기서 돌 수 있다.')
    if check:
        print('PASS')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except BrokenPipeError:
        os._exit(0)
