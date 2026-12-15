# 실험 결과

[조건별 요약](summary.csv)에서 요청 배정 방식(`policy`), 활성 요청 수(`batch`), 망 구조(`fabric`)를 고르면 같은 조건의 배치 방법을 비교할 수 있다. 시간 열의 `_us`는 마이크로초(µs)를 뜻한다.

## p50과 p95 비교

| 확인할 내용 | 파일 | 읽는 법 |
| --- | --- | --- |
| 평소의 지연 | [p50 비교표](p50_comparison.csv) | 각 레이어의 p50을 평균한 값과 한 단계 전체의 p50을 구분한다. |
| 느린 구간의 지연 | [p95 비교표](paired.csv) | 레이어별 p95 평균의 감소율과 95% 재표집 구간을 확인한다. |
| 배치 방법별 절대 시간 | [조건별 요약](summary.csv) · [레이어별 성능](layers.csv) | `p95_us`는 레이어 기준이고 `step_p95_us`는 같은 단계의 레이어 시간을 먼저 합쳐 구한다. |

- 두 표에서 `improvement_pct`가 양수이면 비교 대상(`alternative`)의 **레이어별 백분위수 평균**이 기준(`reference`)보다 낮다. `lo_pct`와 `hi_pct`는 감소율의 95% 구간이다.
- p50은 오름차순으로 정렬한 표본에서 누적 비율이 처음 50%에 도달하는 값이다. 단계 전체의 p50은 `reference_step_p50_us`와 `tail_step_p50_us`를 비교한다.
- `ste_demand`, `ste_mean`, `ste_tail`은 보고서의 Demand, Trace, Tail에 해당한다.

## 요청부터 전문가 배치까지

| 단계 | 자료 |
| --- | --- |
| 입력과 요청 분할 | [입력 출처](../data/PROVENANCE.md) · [프롬프트](../data/prompts.jsonl) · [탐색·검증·평가 분할](split.json) · [요청별 출발 랭크](requests.csv) |
| 탐색과 선택 | [후보별 점수와 제약](search.csv) · [시드 선택](seeds.csv) · [최종 전문가 배치](placements.csv) |
| 통신 재생 | [원시 배열](windows.npz) · [배열 구조와 배치표 사용법](../README.md#결과-파일-읽기) |
| 민감도 분석 | [링크와 시작 지연](sensitivity.csv) · [요청 간 시간 정렬](alignment.csv) · [영역별 수요](profiles.csv) |
| 출발 그룹 반전 | [탐색](robust_search.csv) · [배치](robust_placements.csv) · [비교 결과](shift.csv) |
| 부하 제약 | [순환 배치 보정 결과](rr_guarded.csv) |

## 실측과 검산

| 구분 | 자료 |
| --- | --- |
| RTX 5090 | [파일럿](../data/pilot/) · [추론 시간과 메모리](../data/collector.json) · [라우팅 기록](../data/trace.npz) · [선택 ID 검산](route_check.json) |
| CPU와 GPU 비교 | [CPU 기준 기록](../data/cpu_reference/) · [라우팅 차이](devices.json) · [통신 재생 결과](device_replay.csv) |
| 재현성 | [재현 로그](reproduction.log) · [독립 검산](audit.json) · [실행 방법](../README.md#저장된-라우팅으로-재현하기) |
