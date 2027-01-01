# 파일 형식

에이전트, 도구, 화면이 함께 지키는 형식입니다. `python3 -m prereview validate`로 확인합니다.

```
작업 폴더/
├─ workspace.json          연구실 이름, 가상 자료 여부
├─ criteria.json           기준집
├─ drafts/<초안>/
│  ├─ draft.md             초안 (한 줄에 한 문장)
│  ├─ meta.json            수정일
│  ├─ results.json         대조할 결과값
│  ├─ run.json             승인과 단계 상태
│  ├─ forecast.draft.json  반박 전 예보
│  ├─ checks.json          숫자·인용 확인 결과
│  ├─ critique.json        반박 결과
│  ├─ forecast.json        최종 예보
│  ├─ decisions.json       사람이 정한 수정
│  ├─ meeting.json         실제로 받은 지적과 판정
│  └─ trial/               성능 측정 (아래 「성능 측정」)
└─ meetings/
   ├─ raw/ · pending/ · names.json   가리기 전 자료 (에이전트가 읽지 못함)
   └─ masked/                        사람이 확인한 기록
```

| 파일 | 쓰는 곳 | 읽는 곳 |
|---|---|---|
| `draft.md`, `results.json` | 사람 | 도구, 에이전트(`draft.md`만) |
| `run.json` | 화면(승인), 도구(단계) | 화면, 에이전트 |
| `forecast.draft.json` | 에이전트 | 도구 |
| `checks.json`, `critique.json`, `forecast.json` | 도구 | 화면, 에이전트 |
| `decisions.json` | 화면 | 화면 |
| `meeting.json` | 에이전트(초안), 화면(확정) | 화면, 도구 |
| `criteria.json` | 에이전트(후보), 화면(확정) | 모두 |

## 주요 형식

**`criteria.json`**: `scope`는 `field`(학계 공통)나 `lab`(우리 연구실), `status`는 `pending`(확정 전)이나 `active`(사용 중)입니다. 예보에는 `active`만 씁니다.
```json
{"criteria": [{"id": "c1", "text": "변수 사이의 관계에 근거가 있는가", "scope": "field", "people": 3, "status": "active"}]}
```

**`forecast.json`**: `line`은 제목과 소제목을 뺀 문장 번호입니다. 선행연구가 없으면 `ref`는 `null`입니다.
```json
{"items": [{"id": "f1", "line": 2, "criterion": "c1", "question": "자주 쓰는 것이 왜 성과로 이어지나요?",
  "fix": "바꿔 넣을 문장", "ref": {"text": "연구 결과", "cite": "저자 (연도), 학술지", "title": "원제", "doi": "10.…", "url": "https://doi.org/10.…"}}]}
```

**`results.json`**: `pattern`의 첫 번째 괄호가 초안의 숫자를 가리킵니다. 초안에 적힌 소수 자릿수에 맞춰 견줍니다.
```json
{"values": [{"name": "응답자 수", "pattern": "대학원생 ([\\d,]+)명이 응답", "value": 124}]}
```

**`run.json`**: `status`는 `waiting` → `approved` → `running` → `done` 순서로 바뀝니다.

**`meeting.json`**: `outcomes`는 예보마다 실제로 나왔는지, `missed`는 예보하지 못한 지적입니다.
```json
{"outcomes": {"f1": {"hit": true, "said": "받은 지적을 줄인 말"}},
 "missed": [{"id": "m1", "text": "받은 지적", "criterion": "일반화한 기준", "added": false}]}
```

## 채점 계산

- **적중률** = 실제로 나온 예보 수 ÷ 전체 예보 수
- **포착률** = 실제로 나온 예보 수 ÷ (실제로 나온 예보 수 + 놓친 지적 수)

숫자 불일치는 코드가 확인한 사실이므로 예보로 세지 않습니다.

## 성능 측정 (`trial/`)

| 파일 | 내용 |
|---|---|
| `forecasts.json` | 기준집을 쓴 예보와 쓰지 않은 예보, 반박 결과, 쓴 모델과 기준 |
| `sheet.json` | 두 예보를 섞고 출처를 가린 판정지 |
| `key.json` | 판정지의 예보가 어느 쪽 것인지 적은 답 (판정이 끝날 때까지 열지 않음) |
| `received.json` | 미팅에서 실제로 받은 지적. 없었으면 빈 목록 |
| `judge-1.json`, `judge-2.json` | 사람이 한 첫 번째와 두 번째 판정. 판정할 때 본 지적 목록도 함께 남김 |

- **적중률** = 실제 지적과 뜻이 같은 예보 수 ÷ 전체 예보 수
- **포착률** = 예보가 하나라도 맞힌 실제 지적 수 ÷ 실제로 받은 지적 수

예보 둘이 같은 지적을 맞히면 적중은 둘, 포착은 하나로 셉니다.
