# MoE 추론에서 순간 통신 집중을 고려한 전문가 배치

[최종 보고서 PDF](report/ACN_MoE_Report_KO.pdf) · [실험 요약](results/summary.csv) · [전문가 배치표](results/placements.csv) · [입력 출처와 라이선스](data/PROVENANCE.md)

OLMoE-1B-7B-0924의 라우팅을 고정하고 expert의 위치만 바꿨다. RTX 5090 한 장에서 요청 512건의 디코드 토큰 32,768개를 수집했다. 요청 배정과 활성 요청 수, 망 구조를 바꿔 가상 랭크 4개의 통신을 비교했다. 단계별 비용 중 상위 5%의 평균을 줄인 **Tail**은 평균 수요를 최적화한 **Demand**보다 **8개 조건 모두에서 레이어별 통신 p95의 평균이 낮았다.** 조건별 감소율은 1.07–4.07%였다. 단계별 비용의 평균을 줄인 Trace와 비교하면 Tail의 p95가 더 낮은 조건은 균일망에서 0개, 공유망에서 4개였다. Trace 대비 감소율의 95% 재표집 구간이 모두 양수인 경우는 분리·공유·16뿐이었다(0.91–2.69%).

**NVIDIA GeForce RTX 5090 한 장**에서 [BF16 추론과 메모리, 대표 expert의 시간을 측정](data/collector.json)했다. 본 실험에서 최대 할당량은 18.63 GiB, 최대 예약량은 30.72 GiB다. 레이어 8의 expert 0에 2·8·64행을 입력한 CUDA 이벤트 시간의 중앙값은 각각 22.89 · 23.25 · 24.65 μs였다. [장치별 라우팅 비교](results/devices.json)에 쓴 CPU 기록은 `data/cpu_reference/`에 별도로 보관했다.

## 주요 결과

네 개 가상 랭크의 통신 시간은 흐름 수준의 모의실험으로 구했다. 아래 표는 평가 요청 256건에 대한 **16개 레이어의 통신 p95 평균**으로 단위는 μs다. 레이어마다 같은 시점의 dispatch와 combine 시간을 더하고 p95를 구했다. 굵은 값이 세 목적함수 중 가장 낮은 값이다.

| 요청 배정 | 활성 요청 | 망 | 평균 수요 | 구간 비용 평균 | 상위 5% 평균 | 평균 수요 대비 상위 5% 방식의 감소율 |
|---|---:|---|---:|---:|---:|---:|
| 혼합 | 16 | 균일 | 14.527 | **14.015** | 14.158 | 2.54% |
| 혼합 | 16 | 공유 | 29.027 | 28.371 | **28.330** | 2.40% |
| 혼합 | 64 | 균일 | 40.932 | **40.209** | 40.495 | 1.07% |
| 혼합 | 64 | 공유 | 96.611 | 95.259 | **94.972** | 1.70% |
| 영역별 분리 | 16 | 균일 | 13.960 | **13.400** | 13.554 | 2.91% |
| 영역별 분리 | 16 | 공유 | 23.169 | 22.678 | **22.227** | 4.07% |
| 영역별 분리 | 64 | 균일 | 39.287 | **37.761** | 38.714 | 1.46% |
| 영역별 분리 | 64 | 공유 | 72.936 | 70.601 | **70.150** | 3.82% |

- **요청 배정**은 수학과 코드 요청을 모든 rank에 섞는 `mixed`와 수학은 0·1, 코드는 2·3에 배정하는 `pinned`를 비교한다. 각 요청의 출발 rank는 64단계 동안 유지한다.
- **통신망**은 rank별 송수신 각 25 GB/s인 `uniform`과 두 그룹 사이에 방향별 12.5 GB/s 링크를 추가한 `shared`다. 메시지는 동시에 시작하며 초기 지연은 2 µs다. 원격 전문가 선택 한 건당 편도 4 KiB를 보내고, 전송이 끝날 때마다 남은 흐름에 대역폭을 다시 나눈다.
- **최적화**는 같은 초기 배치에서 평균 수요 비용(`ste_demand`), 구간별 비용 평균(`ste_mean`), 구간별 비용의 CVaR95(`ste_tail`)를 각각 최소화한다. 세 방법 모두 기울기 갱신 64회와 교환 후보 256개를 사용한다. `swap_*`은 교환 후보 320개만 평가한다.

## 저장된 라우팅으로 재현하기

Linux, Bash, Python 3.12, uv, g++(C++17)를 사용한다. 아래 명령은 프로젝트 루트에서 실행한다. 환경 설치 후 평가와 그림 생성은 GPU와 PyTorch 없이도 가능하다. PyTorch가 없는 환경에서는 모델 내부 호출을 모사하는 선택적 테스트가 생략된다.

```bash
source scripts/env.sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
python scripts/verify_gpu.py --require-5090
python scripts/compare_devices.py
bash scripts/reproduce.sh .work/reproduction
python scripts/audit.py --out .work/reproduction
python -m report.build
```

- `verify_gpu.py`는 저장된 GPU 메타데이터, 시간과 메모리 표본, 라우팅 검증 기록과 해시를 확인한다. 실제 장치에 접근하는 검산은 아래 모델 재실행 단계에서 진행한다.
- `reproduce.sh`는 평가 전체를 다시 실행하고 요청 분할, CSV 14개와 원시 배열 68개를 비교한다. 측정 시간은 비교에서 제외한다. `audit.py`는 독립 NumPy 구현으로 각 전송을 다시 계산한다.
- 보고서 생성에는 시스템 글꼴 Noto Sans CJK KR, Noto Sans, DejaVu Sans, NanumGothic이 필요하다. 그림과 본문은 `results/`의 검증된 원본을 읽는다.

## 결과 파일 읽기

입력은 GSM8K 수학 문제와 MBPP Python 코드 각 256건의 첫 24토큰이다. `data/trace.npz`의 `experts[요청, 생성 단계, 층, 선택 순위]`는 `512 × 64 × 16 × 8`이며 총 4,194,304건이다. `tokens`는 생성한 토큰 ID다. 요청 단위로 192건을 탐색, 64건을 검증, 256건을 최종 평가에 사용했다. 검증 단계에서 각 조건의 기울기·교환 탐색 방법별로 16개 층에 공통으로 쓸 시드 하나를 17·29·43 중 선택했다. 검증용 층별 p95 평균이 가장 작은 시드를 택하고, 동점이면 평균 통신 시간과 시드 번호 순으로 결정했다.

| `results/` 아래 파일 | 확인할 내용 |
|---|---|
| `split.json`, `requests.csv` | 각 요청의 분할, 배치 번호, 출발 rank |
| `search.csv`, `seeds.csv` | 후보별 목적함수와 제약, 탐색 시간, 시드별 결과와 선택 여부 |
| `placements.csv`, `layers.csv` | 선택한 전문가 위치와 층별 성능 |
| `summary.csv`, `paired.csv` | 조건별 요약과 같은 요청 배치를 짝지어 재표집한 95% 구간. `step_p95_us`는 같은 단계의 16개 층 시간을 먼저 합친 뒤 계산한 p95 |
| `windows.npz` | 키 예시 `pinned_64_shared_ste_tail`. 축은 관측값·층·구간 순서다. 관측값 7개는 dispatch µs, combine µs, 탐색용 추정치 µs, 원격 선택 수, 가장 바쁜 링크를 지나는 선택 수, 최대/평균 연산 부하, 공유 링크 단독 병목 여부 |
| `sensitivity.csv`, `alignment.csv`, `profiles.csv` | 링크 용량·초기 지연·요청 배정 변화, 요청 간 시간 정렬 효과, 영역별 전문가 수요 |
| `robust_placements.csv`, `robust_search.csv`, `shift.csv`, `rr_guarded.csv` | 출발 그룹 반전에 대비한 배치·시드·결과와 부하 제약을 만족하도록 보정한 순환 배치 |

`placements.csv`에서 `policy`, `batch`, `fabric`, `method`를 고르면 층 0~15에 해당하는 16행이 남는다. 각 행의 `E0`~`E63`은 해당 전문가를 유일하게 소유한 rank 번호다. rank마다 전문가가 16개씩 있다.

```python
import pandas as pd

p = pd.read_csv("results/placements.csv")
m = p.query("policy == 'pinned' and batch == 64 and fabric == 'shared' and method == 'ste_tail'")
assert len(m) == 16 and m.feasible.all()
owners = m.sort_values("layer")[[f"E{i}" for i in range(64)]].to_numpy()
print(owners[0, 7])  # 0층 전문가 7의 소유 rank
```

`feasible`은 탐색 데이터에서 가장 바쁜 rank의 구간별 선택 수 p95가 부하 분산 기준(`load`)의 1.10배 이내인지 표시한다. 원래 순환 배치(`rr`)는 128행 중 76행이 이 기준을 넘었다. 이 배치는 비교용으로 남기고, 위반 레이어를 Load로 대체한 결과도 따로 제공한다.

## 모델부터 다시 실행하기

GPU 실험은 BF16을 지원하는 RTX 5090 한 장에서 수행한다. 고정된 [가중치와 설정 파일](data/model.sha256) 약 13.8 GB를 확보해 SHA-256을 확인한다. 실행 명령은 새 폴더 `.work/cuda-*/`에 저장하므로 기존 데이터와 제출물은 유지된다.

```bash
source scripts/env.sh
uv venv --python 3.12 .work/cuda-env
uv pip install --python .work/cuda-env/bin/python -r requirements.txt
uv pip install --python .work/cuda-env/bin/python 'torch==2.8.0+cu128' --index-url https://download.pytorch.org/whl/cu128
BATCH=512 bash scripts/collect_gpu.sh
```

8개 요청의 파일럿과 512개 요청의 본 수집을 마치면 [검증 코드](scripts/verify_routes.py)가 동일한 배치에서 전 단계를 다시 생성해 모델 내부 top-8을 직접 확인한다. [본 실험 검산](results/route_check.json)에서 생성 토큰 32,768개와 선택 ID 4,194,304개가 순서까지 일치했다. GPU 수집 배치와 가상 네트워크 배치 16·64는 독립이다. 드라이버, 배치 크기와 라이브러리에 따라 선택 기록이 달라질 수 있다.

## 배포와 보고서

`report/gpu.typ.in`과 `report/`의 Python 파일이 표, 그래프와 본문을 생성한다. `python -m report.readme`로 요약을 갱신하고 `python scripts/package.py`로 `submission/ACN_MoE_Project.zip`을 만든다. 압축을 풀고 프로젝트 루트에서 `sha256sum -c SHA256SUMS`로 무결성을 확인한다. 가중치와 가상 환경은 제외했다.

[제안서와 한국어 가이드 원문](https://github.com/MyeongHyeonCho/Advanced-Computer-Network/tree/b76f7188fe1525dd070821954a13483ca2da660c)
