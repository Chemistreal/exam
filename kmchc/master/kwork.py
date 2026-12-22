# -*- coding: utf-8 -*-
"""kwork — 임시 작업 폴더(검증 입력·판정 일감·워크플로 결과)의 자리를 한곳에서 정한다.

  세션이 바뀌면 스크래치패드 경로도 바뀐다. 도구마다 옛 경로를 박아 두면 새 세션에서 모두 죽으므로
  환경 변수 KMCHC_WORK 를 읽고, 없으면 ~/.kmchc_work 를 쓴다.
  ★사라지면 안 되는 것(초안·지시서·워크플로 스크립트)은 여기 두지 않고 저장소에 둔다★
    drafts/ · workflows/
"""
import os

WORK = os.environ.get('KMCHC_WORK') or os.path.expanduser('~/.kmchc_work')
os.makedirs(WORK, exist_ok=True)


def path(*p):
    q = os.path.join(WORK, *p)
    os.makedirs(os.path.dirname(q), exist_ok=True)
    return q
