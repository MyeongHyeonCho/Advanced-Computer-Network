# 입력 자료와 재현 방법

`prompts.jsonl`에는 영어 수학 문장제 256건과 Python 코드 256건의 앞부분이 들어 있다. 실제 입력은 요청당 **24개 토큰**이다. 각 자료의 학습용 분할에서 가져왔으며, 프로젝트의 배치 탐색·검증·최종 평가 분할은 별도로 정의한다. 고정 길이로 이어 쓰는 동안의 라우팅을 관측하는 실험이므로 문제를 푸는 정확도나 코딩 능력을 평가하지 않는다.

| 요청 ID | 영역 | 원본 및 가공한 필드 | 원본 식별자 `source_id` |
|---|---|---|---|
| 0–255 | `math` | [GSM8K 학습 파일](https://github.com/openai/grade-school-math/blob/3101c7d5072418e28b9008a6636bde82a006892c/grade_school_math/data/train.jsonl)의 `question` | `gsm8k:train:N`의 N은 1부터 시작하는 줄 번호 |
| 256–511 | `code` | [MBPP 원본](https://github.com/google-research/google-research/blob/f82046ba5aabbbb427dbfd38a254d26bff08b533/mbpp/mbpp.jsonl)의 Python 예시 풀이 `code` | `mbpp:train:N`의 N은 [학습용](https://github.com/google-research/google-research/tree/master/mbpp) `task_id` 601–974 |

## 선정과 변환

1. 영역별로 `source_id`의 UTF-8 바이트에서 SHA-256을 구하고 해시 오름차순으로 순회한다.
2. 원본의 양끝 공백을 제거하고 CRLF를 LF로 바꾼다. [OLMoE 체크포인트의 토크나이저](https://huggingface.co/allenai/OLMoE-1B-7B-0924/blob/6d84c48581ece794365f2b8e9cfb043c68ade9c5/tokenizer.json)로 특수 토큰을 추가하지 않고 인코딩한다. 길이가 24개 미만이거나 첫 24개에 특수 토큰이 있으면 제외한다.
3. 문제 설명을 대소문자와 공백 차이를 무시하고 비교한다. 이 설명이나 24개 토큰의 열이 앞선 표본과 일치하면 건너뛴다. 영역별 256건이 모이면 멈춘다. 이 방식은 의미가 비슷한 다른 문제까지 제거하지는 않는다.
4. `tokens`에 첫 24개 토큰 ID를 저장한다. 입력은 문장이나 함수 도중에 끝날 수 있다. Python 코드는 텍스트로만 다루며 실행하지 않는다.

프로젝트 루트에서 `python -m moe.prompts`로 재생성한다. [생성 코드](../moe/prompts.py)가 원본 두 개와 토크나이저를 `.work/`에 내려받고 파일별 SHA-256을 검증한다. Python 3.12와 `tokenizers==0.21.4`로 확인한 출력은 다음과 같다.

```text
4a35be7fd2b2aec9d5e29b76c239f06ac370b6746ee939c3e2ec94cc78f9b23e  data/prompts.jsonl
```

## 출처 및 이용 조건

- **GSM8K** © 2021 OpenAI. Karl Cobbe 외, [Training Verifiers to Solve Math Word Problems](https://arxiv.org/abs/2110.14168), 2021. [MIT 라이선스 원문](LICENSE-GSM8K.txt)을 함께 수록했다.
- **Mostly Basic Python Problems (MBPP)**, Google Research. Jacob Austin 외, [Program Synthesis with Large Language Models](https://arxiv.org/abs/2108.07732), 2021. [배포처의 라이선스 표시](https://huggingface.co/datasets/google-research-datasets/mbpp)에 따라 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)으로 제공되는 자료다. 위 절차로 일부 항목을 추출하고 공백 정리, 토큰화, 길이 제한을 적용했다.
