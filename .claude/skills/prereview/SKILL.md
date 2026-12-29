---
name: prereview
description: 연구 초안을 연구실 기준집으로 점검해 랩미팅에서 받을 지적을 예보한다. "초안 점검", "예보해 줘", "/prereview <초안 이름>"이라고 할 때 쓴다.
---

# 초안 점검

인자는 `drafts/` 아래 폴더 이름이다. 아래에서 `P`는 `python3 -m prereview`다. 명령은 한 번에 하나씩 실행한다.

## 시작
`P status`로 상태를 본다. `waiting`이면 멈추고, 화면에서 「계획 승인하고 실행」을 누르거나 터미널에서 `P approve <초안>`을 실행해 달라고 말한다. 대신 승인하지 않는다.

각 단계는 `P step <초안> <단계> running`으로 시작하고 `done`으로 끝낸다. 화면이 이 상태를 보여 준다.

## 1. match: 기준집과 초안 문장 대조
1. `P context <초안>`으로 문장, 문장 번호, 기준, 저장할 폴더를 받는다. **예보에는 이 출력만 쓴다.** 폴더를 둘러보거나 미팅 기록, 예전 예보를 열지 않는다. 정답을 보고 예보하면 채점이 무의미해진다.
2. `.claude/skills/prereview/roles/forecaster.md`를 따라 예보를 만든다.
3. 받은 폴더의 `forecast.draft.json`에 저장하고 `P validate`로 형식을 확인한다.

## 2. refs: 선행연구 검색
1. 변수 관계처럼 문헌이 필요한 예보만 `P search "영어 검색어"`로 찾는다.
2. 초록을 읽고 예보와 직접 닿는 논문이 있을 때만 `ref`를 채운다. 초록에 없는 내용은 쓰지 않는다. 맞는 논문이 없으면 `null`로 둔다.
3. `title`, `doi`, 저자, 학술지는 검색 결과를 그대로 옮긴다. 기억으로 적지 않는다.

## 3. check: 인용과 숫자 확인
`P check <초안>`을 실행한다. 판정은 코드가 한다.

## 4. critique: 반박
1. `P critique <초안>`으로 Codex에 반박을 맡긴다.
2. Codex를 쓸 수 없으면 새 서브에이전트에 `.claude/skills/prereview/roles/critic.md`, 초안, 기준집, `forecast.draft.json`만 주고 맡긴 뒤 `critique.json`에 `{"by": "Claude 서브에이전트", "at": null, "items": [...]}`로 저장한다. 예보를 만든 과정은 넘기지 않는다.
3. `revise`가 나온 예보는 이유를 보고 `fix`만 고친 뒤 `P check <초안>`과 `P critique <초안> --only f1`처럼 고친 예보만 한 번 더 판정한다. 다시 실행하는 것은 한 번뿐이다. 그래도 `revise`면 지적만 남고 고칠 문장은 비워진다. `drop`은 다시 돌리지 않는다.
4. `P merge <초안>`으로 살아남은 예보만 `forecast.json`에 남긴다.
5. `P step <초안> critique done`으로 끝낸다.

## 끝
예보 수, 빠진 예보와 이유, 확인하지 못한 인용을 짧게 말한다. 고칠지 말지는 사람이 화면에서 정한다.
