window.PREREVIEW = {
 "schema": 1,
 "mode": "demo",
 "workspace": "가상 연구실",
 "fictional": true,
 "criteria": [
  {
   "id": "c1",
   "text": "변수 사이의 관계에 근거가 있는가",
   "scope": "field",
   "people": 3,
   "status": "active"
  },
  {
   "id": "c2",
   "text": "비교 대상을 분명하게 정의했는가",
   "scope": "field",
   "people": 2,
   "status": "active"
  },
  {
   "id": "c3",
   "text": "응답자가 실제로 답할 수 있는 문항인가",
   "scope": "field",
   "people": 2,
   "status": "active"
  },
  {
   "id": "c4",
   "text": "시사점이 누구의 행동을 바꾸는가",
   "scope": "lab",
   "people": 2,
   "status": "active"
  }
 ],
 "drafts": [
  {
   "id": "chatbot",
   "title": "챗봇 사용 빈도가 대학원생의 학습 성과에 미치는 영향",
   "lines": [
    {
     "type": "heading",
     "text": "1. 서론"
    },
    {
     "type": "sentence",
     "no": 1,
     "text": "대학원생은 과제와 논문을 준비할 때 챗봇을 자주 쓴다."
    },
    {
     "type": "sentence",
     "no": 2,
     "text": "본 연구는 챗봇을 자주 쓸수록 학습 성과가 높아질 것으로 예상한다."
    },
    {
     "type": "heading",
     "text": "2. 연구 방법"
    },
    {
     "type": "sentence",
     "no": 3,
     "text": "챗봇을 쓰는 집단과 쓰지 않는 집단을 나누어 비교한다."
    },
    {
     "type": "sentence",
     "no": 4,
     "text": "설문에는 대학원생 128명이 응답했다."
    },
    {
     "type": "sentence",
     "no": 5,
     "text": "학습 성과는 「챗봇의 답변은 정확했다」 등 다섯 문항으로 측정한다."
    },
    {
     "type": "heading",
     "text": "3. 시사점"
    },
    {
     "type": "sentence",
     "no": 6,
     "text": "연구 결과는 대학의 챗봇 활용 교육에 시사점을 준다."
    }
   ],
   "run": {
    "status": "done",
    "approved_at": "2026-12-29T14:02",
    "finished_at": "2026-12-29T14:10",
    "steps": [
     {
      "id": "match",
      "name": "기준집과 초안 문장 대조",
      "by": "Claude",
      "status": "done"
     },
     {
      "id": "refs",
      "name": "근거가 될 선행연구 검색",
      "by": "Claude, OpenAlex",
      "status": "done"
     },
     {
      "id": "check",
      "name": "인용과 숫자 확인",
      "by": "코드",
      "status": "done"
     },
     {
      "id": "critique",
      "name": "예보를 반박하고 약한 예보 제외",
      "by": "Codex",
      "status": "done"
     }
    ]
   },
   "updated": "2026-12-29",
   "items": [
    {
     "id": "f1",
     "line": 2,
     "criterion": "c1",
     "question": "자주 쓰는 것이 왜 성과로 이어지나요?",
     "fix": "본 연구는 챗봇 사용 빈도와 학습 성과의 관계가 스스로 문제를 푼 정도에 따라 달라질 것으로 예상한다.",
     "ref": {
      "text": "고등학교 수학 수업 실험에서는 AI를 제한 없이 쓴 학생이 AI 없이 본 시험에서 더 낮은 점수를 받았습니다.",
      "cite": "Bastani 외 (2025), PNAS",
      "title": "Generative AI without guardrails can harm learning: Evidence from high school mathematics",
      "doi": "10.1073/pnas.2422633122",
      "url": "https://doi.org/10.1073/pnas.2422633122"
     },
     "kind": "comment",
     "decision": null
    },
    {
     "id": "f2",
     "line": 3,
     "criterion": "c2",
     "question": "쓰지 않는 집단은 대신 무엇을 쓰나요?",
     "fix": "챗봇을 쓰는 집단과, 검색 엔진과 교재만 쓰는 집단을 나누어 비교한다.",
     "ref": null,
     "kind": "comment",
     "decision": null
    },
    {
     "id": "n1",
     "kind": "number",
     "line": 4,
     "criterion": null,
     "question": "응답자 수: 초안과 결과 파일이 다릅니다",
     "reason": "초안에는 128, 결과 파일에는 124으로 되어 있습니다.",
     "fix": "설문에는 대학원생 124명이 응답했다.",
     "ref": null,
     "decision": null
    },
    {
     "id": "f3",
     "line": 5,
     "criterion": "c3",
     "question": "답을 모르는 학생이 정확한지 어떻게 아나요?",
     "fix": "학습 성과는 챗봇 없이 치르는 시험 점수로 측정하고, 답변이 정확하다고 느낀 정도는 따로 묻는다.",
     "ref": null,
     "kind": "comment",
     "decision": null
    },
    {
     "id": "f4",
     "line": 6,
     "criterion": "c4",
     "question": "그래서 누가 무엇을 다르게 해야 하나요?",
     "fix": "연구 결과는 교수자가 챗봇 사용을 언제 허용할지 정하는 데 근거가 된다.",
     "ref": null,
     "kind": "comment",
     "decision": null
    }
   ],
   "meeting": null,
   "has_sample": true,
   "sample": {
    "items": [
     {
      "id": "f1",
      "line": 2,
      "criterion": "c1",
      "question": "자주 쓰는 것이 왜 성과로 이어지나요?",
      "fix": "본 연구는 챗봇 사용 빈도와 학습 성과의 관계가 스스로 문제를 푼 정도에 따라 달라질 것으로 예상한다.",
      "ref": {
       "text": "고등학교 수학 수업 실험에서는 AI를 제한 없이 쓴 학생이 AI 없이 본 시험에서 더 낮은 점수를 받았습니다.",
       "cite": "Bastani 외 (2025), PNAS",
       "title": "Generative AI without guardrails can harm learning: Evidence from high school mathematics",
       "doi": "10.1073/pnas.2422633122",
       "url": "https://doi.org/10.1073/pnas.2422633122"
      },
      "kind": "comment",
      "decision": null
     },
     {
      "id": "f2",
      "line": 3,
      "criterion": "c2",
      "question": "쓰지 않는 집단은 대신 무엇을 쓰나요?",
      "fix": "챗봇을 쓰는 집단과, 검색 엔진과 교재만 쓰는 집단을 나누어 비교한다.",
      "ref": null,
      "kind": "comment",
      "decision": null
     },
     {
      "id": "n1",
      "kind": "number",
      "line": 4,
      "criterion": null,
      "question": "응답자 수: 초안과 결과 파일이 다릅니다",
      "reason": "초안에는 128, 결과 파일에는 124으로 되어 있습니다.",
      "fix": "설문에는 대학원생 124명이 응답했다.",
      "ref": null,
      "decision": null
     },
     {
      "id": "f3",
      "line": 5,
      "criterion": "c3",
      "question": "답을 모르는 학생이 정확한지 어떻게 아나요?",
      "fix": "학습 성과는 챗봇 없이 치르는 시험 점수로 측정하고, 답변이 정확하다고 느낀 정도는 따로 묻는다.",
      "ref": null,
      "kind": "comment",
      "decision": null
     },
     {
      "id": "f4",
      "line": 6,
      "criterion": "c4",
      "question": "그래서 누가 무엇을 다르게 해야 하나요?",
      "fix": "연구 결과는 교수자가 챗봇 사용을 언제 허용할지 정하는 데 근거가 된다.",
      "ref": null,
      "kind": "comment",
      "decision": null
     }
    ],
    "meeting": {
     "outcomes": {
      "f1": {
       "hit": true,
       "said": "횟수가 늘면 성과가 는다는 건 근거가 뭐예요?"
      },
      "f2": {
       "hit": true,
       "said": "비교 집단이 정확히 뭘 쓰는지 모르겠어요."
      },
      "f3": {
       "hit": true,
       "said": "이 문항은 학생이 답할 수가 없어요."
      },
      "f4": {
       "hit": false,
       "said": null
      }
     },
     "missed": [
      {
       "id": "m1",
       "text": "응답자가 한 학과에 몰려 있지 않나요?",
       "criterion": "응답자가 특정 집단에 몰려 있지 않은가",
       "added": false
      }
     ]
    }
   }
  },
  {
   "id": "delivery",
   "title": "배달 앱 별점이 재주문에 미치는 영향",
   "lines": [
    {
     "type": "heading",
     "text": "1. 서론"
    },
    {
     "type": "sentence",
     "no": 1,
     "text": "배달 앱 이용자는 별점을 보고 음식점을 고른다."
    },
    {
     "type": "sentence",
     "no": 2,
     "text": "본 연구는 별점이 높을수록 재주문이 늘어날 것으로 예상한다."
    },
    {
     "type": "heading",
     "text": "2. 연구 방법"
    },
    {
     "type": "sentence",
     "no": 3,
     "text": "별점이 높은 음식점과 낮은 음식점의 재주문율을 비교한다."
    },
    {
     "type": "sentence",
     "no": 4,
     "text": "설문에서는 지난 1년 동안 주문한 횟수를 적게 한다."
    },
    {
     "type": "heading",
     "text": "3. 시사점"
    },
    {
     "type": "sentence",
     "no": 5,
     "text": "연구 결과는 음식점 운영에 도움이 된다."
    }
   ],
   "run": {
    "status": "done",
    "approved_at": "2026-12-22T10:21",
    "finished_at": "2026-12-22T10:32",
    "steps": [
     {
      "id": "match",
      "name": "기준집과 초안 문장 대조",
      "by": "Claude",
      "status": "done"
     },
     {
      "id": "refs",
      "name": "근거가 될 선행연구 검색",
      "by": "Claude, OpenAlex",
      "status": "done"
     },
     {
      "id": "check",
      "name": "인용과 숫자 확인",
      "by": "코드",
      "status": "done"
     },
     {
      "id": "critique",
      "name": "예보를 반박하고 약한 예보 제외",
      "by": "Codex",
      "status": "done"
     }
    ]
   },
   "updated": "2026-12-22",
   "items": [
    {
     "id": "f1",
     "line": 2,
     "criterion": "c1",
     "question": "별점과 재주문 중 무엇이 먼저인가요?",
     "fix": "본 연구는 첫 주문 때 본 별점이 이후 3개월의 재주문에 미치는 영향을 확인한다.",
     "ref": null,
     "kind": "comment",
     "decision": {
      "action": "fixed",
      "text": "본 연구는 첫 주문 때 본 별점이 이후 3개월의 재주문에 미치는 영향을 확인한다.",
      "at": "2026-12-22T11:05"
     }
    },
    {
     "id": "f2",
     "line": 3,
     "criterion": "c2",
     "question": "별점이 높다는 기준은 몇 점인가요?",
     "fix": "별점이 4.5점 이상인 음식점과 4.0점 미만인 음식점의 재주문율을 비교한다.",
     "ref": null,
     "kind": "comment",
     "decision": {
      "action": "fixed",
      "text": "별점이 4.5점 이상인 음식점과 4.0점 미만인 음식점의 재주문율을 비교한다.",
      "at": "2026-12-22T11:05"
     }
    },
    {
     "id": "f3",
     "line": 4,
     "criterion": "c3",
     "question": "1년 동안 주문한 횟수를 기억할 수 있나요?",
     "fix": "주문 횟수는 응답자가 앱의 주문 내역을 보고 적게 한다.",
     "ref": null,
     "kind": "comment",
     "decision": {
      "action": "fixed",
      "text": "주문 횟수는 응답자가 앱의 주문 내역을 보고 적게 한다.",
      "at": "2026-12-22T11:05"
     }
    },
    {
     "id": "f4",
     "line": 5,
     "criterion": "c4",
     "question": "음식점 사장은 무엇을 바꾸면 되나요?",
     "fix": "연구 결과는 음식점이 별점 관리와 재방문 할인 중 무엇을 먼저 할지 정하는 데 쓰인다.",
     "ref": null,
     "kind": "comment",
     "decision": {
      "action": "kept",
      "at": "2026-12-22T11:06"
     }
    }
   ],
   "meeting": {
    "outcomes": {
     "f1": {
      "hit": true,
      "said": "단골이 별점을 높게 준 거 아니에요?"
     },
     "f2": {
      "hit": true,
      "said": "높은 별점이 몇 점부터예요?"
     },
     "f3": {
      "hit": true,
      "said": "그걸 어떻게 다 기억해요?"
     },
     "f4": {
      "hit": false,
      "said": null
     }
    },
    "missed": []
   },
   "has_sample": false,
   "sample": {
    "items": [
     {
      "id": "f1",
      "line": 2,
      "criterion": "c1",
      "question": "별점과 재주문 중 무엇이 먼저인가요?",
      "fix": "본 연구는 첫 주문 때 본 별점이 이후 3개월의 재주문에 미치는 영향을 확인한다.",
      "ref": null,
      "kind": "comment",
      "decision": {
       "action": "fixed",
       "text": "본 연구는 첫 주문 때 본 별점이 이후 3개월의 재주문에 미치는 영향을 확인한다.",
       "at": "2026-12-22T11:05"
      }
     },
     {
      "id": "f2",
      "line": 3,
      "criterion": "c2",
      "question": "별점이 높다는 기준은 몇 점인가요?",
      "fix": "별점이 4.5점 이상인 음식점과 4.0점 미만인 음식점의 재주문율을 비교한다.",
      "ref": null,
      "kind": "comment",
      "decision": {
       "action": "fixed",
       "text": "별점이 4.5점 이상인 음식점과 4.0점 미만인 음식점의 재주문율을 비교한다.",
       "at": "2026-12-22T11:05"
      }
     },
     {
      "id": "f3",
      "line": 4,
      "criterion": "c3",
      "question": "1년 동안 주문한 횟수를 기억할 수 있나요?",
      "fix": "주문 횟수는 응답자가 앱의 주문 내역을 보고 적게 한다.",
      "ref": null,
      "kind": "comment",
      "decision": {
       "action": "fixed",
       "text": "주문 횟수는 응답자가 앱의 주문 내역을 보고 적게 한다.",
       "at": "2026-12-22T11:05"
      }
     },
     {
      "id": "f4",
      "line": 5,
      "criterion": "c4",
      "question": "음식점 사장은 무엇을 바꾸면 되나요?",
      "fix": "연구 결과는 음식점이 별점 관리와 재방문 할인 중 무엇을 먼저 할지 정하는 데 쓰인다.",
      "ref": null,
      "kind": "comment",
      "decision": {
       "action": "kept",
       "at": "2026-12-22T11:06"
      }
     }
    ],
    "meeting": null
   }
  },
  {
   "id": "ebook",
   "title": "전자책 하이라이트 기능과 대학원생의 독해력",
   "lines": [
    {
     "type": "heading",
     "text": "1. 서론"
    },
    {
     "type": "sentence",
     "no": 1,
     "text": "전자책으로 공부하는 대학원생이 늘고 있다."
    },
    {
     "type": "sentence",
     "no": 2,
     "text": "본 연구는 하이라이트 기능을 쓰면 독해력이 높아질 것으로 예상한다."
    },
    {
     "type": "heading",
     "text": "2. 연구 방법"
    },
    {
     "type": "sentence",
     "no": 3,
     "text": "하이라이트를 쓰는 집단과 쓰지 않는 집단을 비교한다."
    },
    {
     "type": "sentence",
     "no": 4,
     "text": "참가자에게 글을 얼마나 이해했는지 7점 척도로 묻는다."
    }
   ],
   "run": {
    "status": "waiting",
    "approved_at": null,
    "finished_at": null,
    "steps": [
     {
      "id": "match",
      "name": "기준집과 초안 문장 대조",
      "by": "Claude",
      "status": "waiting"
     },
     {
      "id": "refs",
      "name": "근거가 될 선행연구 검색",
      "by": "Claude, OpenAlex",
      "status": "waiting"
     },
     {
      "id": "check",
      "name": "인용과 숫자 확인",
      "by": "코드",
      "status": "waiting"
     },
     {
      "id": "critique",
      "name": "예보를 반박하고 약한 예보 제외",
      "by": "Codex",
      "status": "waiting"
     }
    ]
   },
   "updated": "2026-12-30",
   "items": [],
   "meeting": null,
   "has_sample": false,
   "sample": {
    "items": [
     {
      "id": "f1",
      "line": 2,
      "criterion": "c1",
      "question": "하이라이트가 어떻게 독해력을 높이나요?",
      "fix": "본 연구는 하이라이트를 쓰면 핵심 문장을 다시 읽는 횟수가 늘고, 그 결과 독해 점수가 높아질 것으로 예상한다.",
      "ref": null,
      "kind": "comment",
      "decision": null
     },
     {
      "id": "f2",
      "line": 3,
      "criterion": "c2",
      "question": "쓰지 않는 집단은 밑줄도 못 긋나요?",
      "fix": "하이라이트를 쓰는 집단과, 표시 기능을 모두 끈 집단을 비교한다.",
      "ref": null,
      "kind": "comment",
      "decision": null
     },
     {
      "id": "f3",
      "line": 4,
      "criterion": "c3",
      "question": "얼마나 이해했는지 스스로 알 수 있나요?",
      "fix": "참가자의 이해도는 글을 읽은 뒤 푸는 독해 문제의 점수로 잰다.",
      "ref": null,
      "kind": "comment",
      "decision": null
     }
    ],
    "meeting": {
     "outcomes": {
      "f1": {
       "hit": true,
       "said": "기능을 쓴다고 왜 독해력이 올라가요?"
      },
      "f2": {
       "hit": false,
       "said": null
      },
      "f3": {
       "hit": true,
       "said": "이해했는지를 본인이 어떻게 알아요?"
      }
     },
     "missed": [
      {
       "id": "m1",
       "text": "글의 난이도는 어떻게 맞췄어요?",
       "criterion": "실험 조건 사이의 차이를 통제했는가",
       "added": false
      }
     ]
    }
   }
  }
 ]
};
