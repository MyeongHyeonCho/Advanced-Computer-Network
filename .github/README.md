# Burst-Aware Expert Placement for MoE Inference

**고급컴퓨터네트워크 · Advanced Computer Network**<br>
Hyeonseo Kim · Myeonghyeon Cho · Taejoon Han

[**한국어 보고서**](../report/ACN_MoE_Report_KO.pdf)　·　[**English report**](../report/ACN_MoE_Report_EN.pdf)　·　[**최종 제출본 다운로드**](../submission/ACN_MoE_Final.zip?raw=true)　·　[실험 재현 방법](../README.md)

## 전문가의 위치를 바꾸면 통신 지연이 얼마나 줄어들까?

RTX 5090 한 장에서 OLMoE의 전문가 선택을 기록하고, 가상 랭크 4개 사이의 통신을 시뮬레이션했다. 아래 그림은 8개 조건에서 **Tail** 배치의 레이어별 통신 p95 평균을 **Demand**(왼쪽), **Trace**(오른쪽)와 비교한 결과다.

[![Tail 배치의 조건별 p95 감소율과 95% 구간. 왼쪽은 Demand, 오른쪽은 Trace와 비교한 결과다.](../report/fig/effects.svg)](../results/paired.csv)

양수일수록 Tail의 지연이 짧다. 점은 평가 결과, 가로선은 95% 재표집 구간이다. [그림의 수치](../results/paired.csv)와 [p50 비교](../results/p50_comparison.csv)를 함께 볼 수 있다.

## 자료 찾기

| 목적 | 바로가기 |
| --- | --- |
| 연구 배경 읽기 | [한국어 해설서](../proposal/ACN_MoE_Guide_KO.pdf) · [영문 제안서](../proposal/ACN_MoE_Proposal_EN.pdf) |
| 보고서와 그림 보기 | [한영 보고서와 그림 목록](../report/README.md) · [제출본과 이전 버전](../submission/README.md) |
| 지연 시간 비교하기 | [조건별 요약](../results/summary.csv) · [p50](../results/p50_comparison.csv) · [p95](../results/paired.csv) · [전체 결과 목록](../results/README.md) |
| 전문가 배치 확인하기 | [전문가별 소유 랭크](../results/placements.csv) · [레이어별 성능](../results/layers.csv) |
| 측정 근거 확인하기 | [입력 출처](../data/PROVENANCE.md) · [GPU 실측 기록](../data/collector.json) · [라우팅 검산](../results/route_check.json) · [CPU 비교](../results/device_replay.csv) |
| 실험 다시 실행하기 | [설치와 실행 순서](../README.md) · [실험 코드](../moe/) · [실행 스크립트](../scripts/) · [테스트](../tests/) |
