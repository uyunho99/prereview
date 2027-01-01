# 프리뷰(PreReview)

프리뷰는 연구 초안이 랩미팅에서 받을 지적을 미리 예보하고, 미팅이 끝나면 예보가 맞았는지 채점하는 연구용 AI 에이전트입니다. 한양대학교 HY-GRAD Agentic AI Challenge(Track 2, 연구 분야)에 참가하기 위해 개발했습니다.

연구실에서 나온 지적은 그 자리에서 흘러가기 쉽습니다. 프리뷰는 구성원들이 받은 지적을 **기준집**으로 모으고, 누구나 그 기준으로 자기 초안을 점검할 수 있게 합니다.

## 예시

초안에 「본 연구는 챗봇을 자주 쓸수록 학습 성과가 높아질 것으로 예상한다」라는 문장이 있으면 프리뷰는 다음을 함께 보여 줍니다.

- **예상 지적**: 자주 쓰는 것이 왜 성과로 이어지나요?
- **기준**: 변수 사이의 관계에 근거가 있는가
- **선행연구**: 가설과 직접 닿는 논문. DOI로 실재를 확인한 것만 보여 줍니다.
- **고칠 문장**: 초안에 바로 바꿔 넣을 수 있는 문장

고칠지 말지는 연구자가 정합니다.

## 바로 보기

Python 3.9 이상이 있으면 추가 설치 없이 예시 연구실을 열 수 있습니다.

```bash
git clone https://github.com/uyunho99/prereview.git
cd prereview
python3 -m prereview demo
```

터미널에 나온 주소를 브라우저에서 엽니다. 정한 내용은 저장되며, 처음 상태로 되돌리려면 `demo --reset`으로 실행합니다. `web/index.html`을 바로 열어도 되지만, 이때는 정한 내용이 저장되지 않습니다. 예시에 나오는 초안, 연구실, 미팅은 모두 가상입니다.

## 내 초안 점검하기

점검에는 [Claude Code](https://claude.com/claude-code)가 필요합니다. [Codex CLI](https://github.com/openai/codex)가 있으면 반박 단계를 Codex가 맡고, 없으면 새 Claude 에이전트가 맡습니다.

1. 작업 폴더를 만듭니다. `private/`는 Git에 올라가지 않습니다.
   ```bash
   mkdir -p private/lab/drafts/my-paper
   cp examples/lab/criteria.json private/lab/
   ```
2. `private/lab/drafts/my-paper/draft.md`에 초안을 넣습니다. 제목은 `#`, 소제목은 `##`로 쓰고 본문은 한 줄에 한 문장씩 씁니다.
3. `python3 -m prereview serve`로 화면을 열고 초안에서 「계획 승인」을 누릅니다.
4. 저장소 폴더에서 Claude Code를 열고 `/prereview my-paper`를 입력합니다. 폴더를 처음 열면 Claude Code가 이 폴더를 신뢰할지 묻습니다. 진행 상황과 결과가 화면에 나타납니다.
5. 미팅이 끝나면 기록에서 이름과 연구 주제를 가린 뒤 `/score-meeting`으로 채점합니다. 방법은 [미팅 기록 다루기](docs/architecture.md#5-미팅-기록-다루기)에 있습니다.

## 예보 성능 재기

이미 끝난 미팅의 기록이 있으면, 기준집을 쓴 예보와 쓰지 않은 예보 가운데 어느 쪽이 실제 지적에 가까운지 잴 수 있습니다. Claude Code와 Codex CLI가 모두 필요합니다. Claude Code에서 `/measure-forecast`를 입력하거나 직접 실행합니다.

```bash
python3 -m prereview trial make my-paper     # 두 예보와 출처를 가린 판정지를 만듭니다
python3 -m prereview trial judge my-paper    # 실제로 받은 지적과 뜻이 같은지 직접 판정합니다
python3 -m prereview trial score my-paper    # 적중률과 포착률을 계산합니다
```

판정하기 전에 실제로 받은 지적을 `trial/received.json`에 적어야 합니다. 형식은 [파일 형식](docs/data-contract.md)에 있습니다.

## 구조

| 위치 | 하는 일 |
|---|---|
| `.claude/skills/` | 에이전트가 따르는 절차와 역할 |
| `prereview/` | 승인 확인, 인용·숫자 대조, 채점, 로컬 서버 |
| `web/` | 화면 |
| `examples/lab/` | 가상 연구실 예시 |
| `docs/` | [구조](docs/architecture.md), [파일 형식](docs/data-contract.md), [남은 일](docs/roadmap.md) |

## 지금 되는 것과 앞으로 할 것

점검, 반박, 채점, 기준 후보 추출은 가상 자료로 처음부터 끝까지 작동하는 것을 확인했습니다. 실제 연구실 자료로 예보가 얼마나 맞는지는 아직 재지 않았습니다. 재는 방법은 [남은 일](docs/roadmap.md)에 적었습니다.

## AI를 쓴 범위

문제 정의, 방향, 최종 판단은 배윤호가 맡았고, 코드와 문서 초안은 Claude Code로 작성했습니다. 인용 확인, 숫자 대조, 교차 비판 방식은 배윤호가 수업 과제로 만든 Research Agent에서 가져와 고쳤습니다.
