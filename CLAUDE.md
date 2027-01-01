# 프리뷰 하네스 지침

연구 초안이 받을 지적을 예보하고, 미팅 뒤 실제 지적과 견주어 채점하는 하네스다. 구조는 `docs/architecture.md`, 파일 형식은 `docs/data-contract.md`에 있다.

## 지킬 것
- 사용자에게 하는 말과 파일에 남기는 글은 한국어로 쓴다.
- 결과는 대화가 아니라 작업 폴더의 파일에 남긴다. 화면은 그 파일만 읽는다.
- `run.json`, `forecast.json`, `checks.json`, `decisions.json`은 직접 고치지 않는다. `python3 -m prereview` 명령이나 화면이 쓴다.
- 사람이 승인하지 않은 계획은 실행하지 않는다. `approve`를 대신 실행하지 않는다.
- 미팅 기록은 `meetings/masked/`만 읽는다. `raw/`, `pending/`, `names.json`은 열지 않는다.
- 숫자와 인용은 눈으로 판정하지 않고 `check` 결과를 따른다.
- 기준집, 고칠 문장, 채점은 사람이 확정한다.
- 성능을 잴 때 `trial/key.json`과 `trial/forecasts.json`은 열지 않고, `trial judge`를 대신 실행하지 않는다.

## 스킬
- `/prereview <초안>`: 승인된 초안을 점검한다
- `/build-criteria <기록>`: 가린 미팅 기록에서 기준 후보를 뽑는다
- `/score-meeting <초안> <기록> <가린 이름>`: 미팅 기록과 예보를 견준다
- `/measure-forecast <초안> <기록> <가린 이름>`: 끝난 미팅으로 예보 성능을 잰다
