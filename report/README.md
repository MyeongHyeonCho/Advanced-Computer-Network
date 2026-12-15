# 최종 보고서 · Final reports

| 언어 | 보고서 | 조판 원고 | 표 데이터 |
| --- | --- | --- | --- |
| 한국어 | [PDF · 13쪽](ACN_MoE_Report_KO.pdf) | [Typst](main.typ) | [JSON](tables.json) |
| English | [PDF · 13 pages](ACN_MoE_Report_EN.pdf) | [Typst](en/main.typ) | [JSON](en/tables.json) |

## 그림 목록

| 번호 | 주제 | 한국어 | English | 관련 자료 |
| --- | --- | --- | --- | --- |
| 1 | 조건별 통신 p95 감소율 | [그림](fig/effects.svg) | [Effects](en/fig/effects.svg) | [감소율과 95% 구간](../results/paired.csv) |
| 2 | 공유망의 업링크 구조 | [그림](fig/topology.svg) | [Topology](en/fig/topology.svg) | [네트워크 모델](../moe/network.py) |
| 3 | 레이어별 지연 변화 | [그림](fig/layers.svg) | [Layers](en/fig/layers.svg) | [레이어별 결과](../results/layers.csv) |
| 4 | 랭크 간 편도 전송 건수 | [그림](fig/case.svg) | [Traffic matrix](en/fig/case.svg) | [사례 선정 코드](primary_pages.py) |
| 5 | 업링크 용량과 병목 | [그림](fig/links.svg) | [Link capacity](en/fig/links.svg) | [민감도](../results/sensitivity.csv) |
| 6 | 요청 출발 그룹 반전 | [그림](fig/shift.svg) | [Distribution shift](en/fig/shift.svg) | [배정 변화 실험](../results/shift.csv) |

## PDF 다시 만들기

[실행 환경과 글꼴](../README.md)을 준비하고 프로젝트 루트에서 원하는 언어의 명령을 실행한다. [생성 코드](build.py)는 [저장된 실험 결과](../results/README.md)를 읽는다.

| 출력 | 명령 |
| --- | --- |
| 한국어 | `python -m report.build` |
| English | `python -m report.build --english` |
