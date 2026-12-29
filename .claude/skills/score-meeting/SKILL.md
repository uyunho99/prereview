---
name: score-meeting
description: 미팅에서 실제로 받은 지적과 예보를 견주어 채점 초안을 만든다. "미팅 끝났어, 채점해 줘", "/score-meeting <초안> <기록> <연구원 A>"라고 할 때 쓴다.
---

# 미팅 채점

입력은 초안 이름, `meetings/masked/`의 기록 파일, 기록에서 초안을 쓴 사람의 가린 이름(예: 연구원 A)이다. 이름이 없고 기록만으로 분명하지 않으면 묻는다. 예보(`forecast.json`)는 미팅 전에 만든 그대로 쓰고 고치지 않는다.

작업 폴더 위치는 `python3 -m prereview where`로 확인한다.

1. 기록에서 이 초안을 향한 지적을 모두 뽑는다.
2. 지적마다 뜻이 같은 예보를 찾는다. 같은 문장을 가리켜도 묻는 내용이 다르면 맞힌 것으로 치지 않는다. 애매하면 안 맞은 것으로 둔다.
3. `meeting.json`에 저장한다. `said`는 원문 대신 뜻을 줄여 쓴다.
```json
{"outcomes": {"f1": {"hit": true, "said": "사용 횟수와 성과를 잇는 근거를 물음"}, "f2": {"hit": false, "said": null}},
 "missed": [{"id": "m1", "text": "응답자가 한 학과에 몰렸는지 물음", "criterion": "응답자가 특정 집단에 몰려 있지 않은가", "added": false}]}
```
4. `python3 -m prereview validate`와 `python3 -m prereview score <초안>`을 실행한다.
5. 판정이 애매했던 지적을 먼저 말한다. 최종 판정은 사람이 화면에서 고친다.
