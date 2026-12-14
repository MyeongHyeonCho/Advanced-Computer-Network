# MoE 추론에서 순간 통신 집중을 고려한 전문가 배치

[최종 보고서 PDF](report/ACN_MoE_Report_KO.pdf) · [실험 요약](results/summary.csv) · [전문가 배치표](results/placements.csv) · [입력 출처와 라이선스](data/PROVENANCE.md)

OLMoE-1B-7B-0924가 실제로 선택한 전문가를 고정하고, 전문가의 위치만 바꾸면 느린 통신 구간이 얼마나 줄어드는지 검증했다. **평균 수요를 최적화한 배치보다 상위 5% 비용을 최적화한 배치의 통신 p95가 8개 조건에서 0.89~3.27% 낮았다.** 균일망에서는 각 구간의 비용을 평균해 최적화한 방법이 네 조건 모두에서 가장 빨랐다.

RTX 5090의 [장치 오류 기록](data/device_check.txt)에 Xid 79와 CUDA 초기화 실패가 남아 있어, Ryzen 9 9900X에서 BF16 모델을 실행했다. 통신 시간은 가상 rank 4개의 흐름 단위 시뮬레이션 결과다. 물리 GPU 4대의 처리 속도나 모델 전체 응답 시간은 측정하지 않았다.

## 주요 결과

아래 값은 테스트 요청 256건에서 계산한 **16개 층의 통신 p95 평균**이다. 단위는 µs이며 낮을수록 좋다. 각 층에서 같은 시점의 dispatch와 combine을 더한 후 p95를 구했다.

| 요청 배정 | 활성 요청 | 망 | 평균 수요 | 구간 비용 평균 | 상위 5% 평균 | 평균 수요 대비 상위 5% 방식의 감소율 |
|---|---:|---|---:|---:|---:|---:|
| 혼합 | 16 | 균일 | 14.465 | **13.994** | 14.117 | 2.41% |
| 혼합 | 16 | 공유 | 29.231 | 28.371 | **28.289** | 3.22% |
| 혼합 | 64 | 균일 | 41.171 | **40.086** | 40.332 | 2.04% |
| 혼합 | 64 | 공유 | 96.611 | 95.259 | **94.767** | 1.91% |
| 영역별 분리 | 16 | 균일 | 13.851 | **13.431** | 13.615 | 1.70% |
| 영역별 분리 | 16 | 공유 | 23.005 | 22.555 | **22.309** | 3.03% |
| 영역별 분리 | 64 | 균일 | 39.000 | **37.812** | 38.652 | 0.89% |
| 영역별 분리 | 64 | 공유 | 72.690 | 70.601 | **70.314** | 3.27% |

- **요청 배정**은 수학과 코드 요청을 모든 rank에 섞는 `mixed`와 수학은 0·1, 코드는 2·3에 배정하는 `pinned`를 비교한다. 각 요청의 출발 rank는 64단계 동안 유지한다.
- **통신망**은 rank별 송수신 각 25 GB/s인 `uniform`과 두 그룹 사이에 방향별 12.5 GB/s 링크를 추가한 `shared`다. 메시지는 동시에 시작하며 초기 지연은 2 µs다. 원격 전문가 선택 한 건당 편도 4 KiB를 보내고, 전송이 끝날 때마다 남은 흐름에 대역폭을 다시 나눈다.
- **최적화**는 같은 초기 배치에서 평균 수요 비용(`ste_demand`), 구간별 비용 평균(`ste_mean`), 구간별 비용의 CVaR95(`ste_tail`)를 각각 최소화한다. 세 방법 모두 기울기 갱신 64회와 교환 후보 256개를 사용한다. `swap_*`은 교환 후보 320개만 평가한다.
- **요청 배정이 바뀌면 효과도 달라진다.** 공유망·64개 요청에서 `pinned`에 맞춘 `ste_tail` 배치를 유지하고 수학과 코드의 출발 그룹을 뒤집으면 70.314 µs가 123.644 µs로 늘었다. 양쪽 배정을 함께 고려한 [추가 실험](results/shift.csv)에서는 각각 95.791 µs와 95.587 µs였다. 이 조건의 테스트 배치는 4개뿐이므로 [신뢰구간](results/paired.csv)도 제한된 표본을 반영한다.

## 저장된 라우팅으로 재현하기

Linux, Bash, Python 3.12, uv, C++17을 지원하는 g++를 사용한다. 아래 명령은 프로젝트 최상위 폴더에서 실행한다. 아래 첫 세 줄로 환경을 한 번 설치하면 모델 가중치와 PyTorch 없이 오프라인으로 배치 탐색과 평가를 다시 실행할 수 있다.

```bash
source scripts/env.sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
bash scripts/reproduce.sh .work/reproduction
python scripts/audit.py --out .work/reproduction
```

새 셸에서는 `source scripts/env.sh`만 다시 실행한다. 이 파일은 프로젝트의 가상환경을 경로에 추가하고 캐시를 `.work/` 아래에 두며 BLAS 스레드 수를 1로 고정한다.

1. `reproduce.sh`는 단위 검사 후 `moe.fit`, `moe.evaluate`, `moe.controls`, `moe.robust`를 순서대로 실행한다. [비교 스크립트](scripts/compare.py)가 기준 `results/`와 요청 분할, CSV 14개, 원시 배열 68개를 대조한다. 실행 시간은 비교에서 제외한다.
2. `audit.py`는 최적화 코드와 C++ 시뮬레이터를 불러오지 않고 NumPy로 배치 제약과 각 전송을 다시 계산한다. [기준 검사 결과](results/audit.json)에서 테스트 구간 696,320개의 최대 dispatch 시간 오차는 약 3.6 × 10⁻¹⁴ µs였다.
3. 보고서는 `python -m report.build`로 [PDF](report/ACN_MoE_Report_KO.pdf)를 다시 생성한다. Python 패키지 `typst==0.13.7`과 시스템 글꼴 Noto Sans CJK KR, Noto Sans, DejaVu Sans, NanumGothic이 필요하다.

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

`feasible`은 탐색 데이터에서 가장 바쁜 rank의 구간별 선택 수 p95가 부하 분산 기준(`load`)의 1.10배 이내인지 표시한다. 원래 순환 배치(`rr`)는 128행 중 84행이 이 기준을 넘었고 비교용으로 남겼다. 다른 방법은 모두 통과했다. `cut`은 그룹 사이의 총 전송량을 줄이는 공유망 전용 비교 방법이다.

## 모델부터 다시 실행하기

이 단계에만 체크포인트와 PyTorch가 필요하다. CPU 수집에는 `torch==2.8.0+cpu`를 썼고 [최대 프로세스 메모리](data/collector.json)는 약 19.4 GiB였다. `model.sh`가 고정 버전의 가중치와 설정 약 13.8 GB를 `.work/model/`에 내려받고 [SHA-256](data/model.sha256)을 검사한다. 아래 명령은 새 폴더(`$run`)에 파일을 만들어 기존 `data/`와 `results/`를 보존한다.

```bash
source scripts/env.sh
uv pip install --python .venv/bin/python --no-deps 'torch==2.8.0+cpu' --index-url https://download.pytorch.org/whl/cpu
bash scripts/model.sh
run=$(mktemp -d "$PWD/.work/collect-XXXXXX")
mkdir -p "$run/data" "$run/.work"
cp -R moe scripts "$run/"
cp data/prompts.jsonl "$run/data/"
ln -s "$PWD/.work/model" "$run/.work/model"
(
  set -e
  cd "$run"
  python -m moe.collect --count 8 --steps 2 --batch 8 --out data/pilot
  python -m moe.collect --count 512 --steps 64 --batch 512 --threads 12 --out data
  python scripts/verify_routes.py
  for stage in fit evaluate controls robust; do python -m "moe.$stage"; done
  python scripts/audit.py
)
```

`verify_routes.py`는 CPU에서 모델 내부의 실제 top-8 반환값을 처음 두 단계에 한해 대조한다. [검증 기록](results/route_check.json)에서 본 수집과 같은 512건 배치의 16,384회 선택은 순서까지 모두 일치했다. 배치 크기나 장치를 바꾸면 BF16 연산 차이로 선택이 달라질 수 있다.

### RTX 5090에서 다시 수집하기

현재 저장한 결과와 PDF는 CPU 기준선이다. 다음 명령은 별도 CUDA 환경과 새 실행 폴더를 사용한다. GPU에 접근할 수 없으면 기존 자료를 그대로 두고 중단한다.

```bash
source scripts/env.sh
uv venv --python 3.12 .work/cuda-env
uv pip install --python .work/cuda-env/bin/python -r requirements.txt
uv pip install --python .work/cuda-env/bin/python 'torch==2.8.0+cu128' --index-url https://download.pytorch.org/whl/cu128
BATCH=512 bash scripts/collect_gpu.sh
```

스크립트는 BF16 행렬곱을 실행한 후 모델 파일의 해시를 검사한다. 8건 파일럿, 본 수집, 모델 내부의 top-8 대조, 장치별 경로 비교, 배치 탐색과 평가, 독립 검산, 전체 재현을 거친다. `BATCH`는 수집을 위한 최대 요청 수로, 가상 통신 배치 16·64와 독립이다. 측정값과 검증 기록을 확인한 후에만 `.work/cuda-*/` 아래에 새 보고서와 제출용 압축 파일을 생성한다.

## 배포와 보고서

- 제출용 보고서는 `report/ACN_MoE_Report_KO.pdf`이다. 서술은 `report/main.typ`, 계산 표와 벡터 그림 생성은 `report/build.py`에서 관리한다. 표와 그림은 저장한 자료로 생성한다. 다른 실험 결과를 사용한다면 본문의 숫자와 해석도 해당 실행에 맞게 검토해야 한다.
- `python scripts/package.py`로 `submission/ACN_MoE_Project.zip`을 만든다. 압축을 풀고 프로젝트 루트에서 `sha256sum -c SHA256SUMS`로 무결성을 확인한다. 로컬 환경과 모델 가중치는 압축 파일에서 제외한다.
- 원본은 [제안서와 한국어 가이드가 담긴 저장소](https://github.com/MyeongHyeonCho/Advanced-Computer-Network/tree/b76f7188fe1525dd070821954a13483ca2da660c)에서 확인할 수 있다. 보고서의 탐색 시간은 라우팅 수집 검증과 겹치지 않은 단일 코어 재실행의 CPU 시간이다.
