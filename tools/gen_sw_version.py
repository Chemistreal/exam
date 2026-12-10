#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""서비스워커 캐시 이름을 **껍데기 파일의 내용**에서 짓는다.

왜 필요한가
-----------
2026-08-03, 성적표 링크의 인원이 굳는 것을 고쳐 배포했다. 깃허브 페이지에는
새 `final.html` 이 올라갔고, 앱스크립트 창구도 새 숫자를 주고 있었다.
그런데 화면은 그대로였다.

서비스워커가 `VERSION = '2026.07.31'` 로 캐시를 잡고 있어서, 브라우저가
**옛 final.html 을 캐시에서 꺼내 쓰고 있었다.** 고쳐서 배포해도 아무한테도
안 간다 — 선생님에게도, 학부모에게도.

손으로 날짜를 올리는 규칙이었는데, 손으로 하는 규칙은 잊힌다. 잊혀도
아무 표시가 안 나서 **고친 줄 알고 지나간다.** 그게 제일 나쁘다.

그래서 껍데기 파일들의 내용으로 이름을 짓는다. 한 글자라도 바뀌면 이름이
바뀌고, 안 바뀌면 그대로다 — 잊을 자리가 없다.

⚠ **망 먼저(FRESH) 자료는 이름 짓기에서 뺀다** (2026-12-10).
  `cohort/baseline.json` 은 새벽마다 자동 갱신이 날짜 네 칸(`at`)만 바꿔
  다시 올린다. 그 파일이 이름 짓기에 들어 있어서 껍데기는 그대로인데 이름이
  매일 바뀌어야 했고, 아무도 sw.js 를 안 고치니 «서비스워커 캐시 이름» 검사가
  **매일 거짓으로** 빨간불이었다(10/25 · 11/22 에 맞춘 다음 날 다시 어긋났다).
  그런데 FRESH 자료는 sw.js 가 **망을 먼저 보고** 못 닿을 때만 캐시를 준다 —
  캐시 이름이 낡아도 학부모 화면의 숫자는 늘 새것이다. 이름은 «캐시에서 꺼내
  쓰는 껍데기» 가 바뀌었는지만 말하면 된다. ASSETS 에는 그대로 둔다(설치 때
  미리 받아 두어 오프라인 첫 열람에도 빈칸이 안 되게).

    실행:  python3 tools/gen_sw_version.py            # 고쳐 쓴다
           python3 tools/gen_sw_version.py --check    # 어긋나면 빨간불
"""
import hashlib
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SW = ROOT / "sw.js"

# sw.js 의 ASSETS 목록에서 읽어 온다. 손으로 두 곳에 적으면 언젠가 갈린다 —
# 새 화면을 캐시에 넣고 여기 안 적으면, 그 화면만 옛 판으로 남는다.
ASSET_RE = re.compile(r"const ASSETS\s*=\s*\[(.*?)\];", re.S)
VER_RE = re.compile(r"^const VERSION = '([^']*)';$", re.M)
FRESH_RE = re.compile(r"^const FRESH = /(.+)/;$", re.M)


def fresh_rule():
    """sw.js 의 FRESH 규칙(망 먼저). 두 곳에 적지 않도록 sw.js 에서 읽는다."""
    m = FRESH_RE.search(SW.read_text(encoding="utf-8"))
    if not m:
        raise SystemExit("sw.js 에서 FRESH 규칙을 못 찾았습니다")
    # 자바스크립트 정규식의 `\/` 는 파이썬에서 그냥 `/` 다.
    return re.compile(m.group(1).replace("\\/", "/"))


def shell_files():
    m = ASSET_RE.search(SW.read_text(encoding="utf-8"))
    if not m:
        raise SystemExit("sw.js 에서 ASSETS 목록을 못 찾았습니다")
    out = []
    for raw in re.findall(r"'([^']+)'", m.group(1)):
        rel = raw.lstrip("./")
        if not rel or rel.endswith("/"):
            continue          # './' 는 index.html 과 같은 것을 가리킨다
        out.append(rel)
    return sorted(set(out))


def named_files():
    """이름 짓기에 드는 껍데기 — ASSETS 가운데 망 먼저(FRESH)가 아닌 것."""
    fresh = fresh_rule()
    return [rel for rel in shell_files() if not fresh.search("/" + rel)]


def want_version(read=None):
    read = read or (lambda rel: (ROOT / rel).read_bytes())
    h = hashlib.sha256()
    missing = []
    for rel in named_files():
        p = ROOT / rel
        if not p.exists():
            missing.append(rel)
            continue
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update(read(rel))
        h.update(b"\0")
    if missing:
        # 없는 파일은 sw.js 가 c.add() 실패를 삼키므로 설치는 깨지지 않는다.
        # 다만 목록에 적어 두고 안 만든 것이므로 알려는 준다.
        print("알림: ASSETS 에 있는데 없는 파일 — " + ", ".join(missing))
    return h.hexdigest()[:12]


def self_test():
    """규칙의 참·거짓 예시 — 자료 날짜만 바뀌면 이름이 그대로, 껍데기가 바뀌면 이름이 바뀐다."""
    base = want_version()
    orig = lambda rel: (ROOT / rel).read_bytes()
    data_only = want_version(lambda rel: orig(rel) + b" " if rel.startswith("cohort/") or rel == "exams.json" else orig(rel))
    shell = want_version(lambda rel: orig(rel) + b" " if rel == "final.html" else orig(rel))
    errs = []
    if data_only != base:
        errs.append("망 먼저 자료(cohort/·exams.json)만 바뀌었는데 이름이 바뀐다 — 날짜만 바뀌는 자동 커밋이 또 거짓 빨간불을 낸다")
    if shell == base:
        errs.append("final.html 이 바뀌었는데 이름이 그대로다 — 고친 화면이 캐시에 막힌다")
    return errs


def main():
    errs = self_test()
    if errs:
        for e in errs:
            print("FAIL 자기 예시: " + e)
        return 1
    src = SW.read_text(encoding="utf-8")
    m = VER_RE.search(src)
    if not m:
        raise SystemExit("sw.js 에서 VERSION 줄을 못 찾았습니다")
    now, want = m.group(1), want_version()
    if now == want:
        skip = len(shell_files()) - len(named_files())
        print(f"PASS sw.js VERSION = {want} (껍데기 {len(named_files())}개 · 망 먼저 자료 {skip}개는 이름에서 뺌)")
        return 0
    if "--check" in sys.argv[1:]:
        print(
            "FAIL 서비스워커 캐시 이름이 껍데기 내용과 어긋납니다\n"
            f"       지금 {now} · 있어야 할 값 {want}\n"
            "\n"
            "     이대로 배포하면 **브라우저가 옛 화면을 캐시에서 꺼내 씁니다.**\n"
            "     고쳐서 올렸는데 아무한테도 안 갑니다 — 2026-08-03 에 실제로\n"
            "     그랬습니다(성적표 인원 고침이 하루 종일 안 보였다).\n"
            "\n"
            "     고치기:  python3 tools/gen_sw_version.py"
        )
        return 1
    SW.write_text(VER_RE.sub(f"const VERSION = '{want}';", src, count=1), encoding="utf-8")
    print(f"고침 sw.js VERSION {now} → {want}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
