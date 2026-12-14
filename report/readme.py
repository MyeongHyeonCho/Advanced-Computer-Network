"""Write the submission's README from the same evidence as the CUDA report."""

from pathlib import Path
import numpy as np
import pandas as pd

from report.gpu import key_results, read, render


def make(root):
    meta = read(root, "data/collector.json")
    audit = read(root, "results/audit.json")
    res = pd.read_csv(root / "results/summary.csv")
    base = (root / "README.md").read_text()
    headline = key_results(root)
    event = meta["expert_L8_E0_cuda_event_us"]
    medians = " · ".join(f"{np.median(event[str(size)]):.2f}" for size in (2, 8, 64))
    table = []
    for (policy, batch, fabric), group in res.groupby(["policy", "batch", "fabric"], sort=False):
        p = group.set_index("method").p95_us
        scores = [p.ste_demand, p.ste_mean, p.ste_tail]
        cells = [f"**{x:.3f}**" if x == min(scores) else f"{x:.3f}" for x in scores]
        entry = [
            "혼합" if policy == "mixed" else "영역별 분리",
            str(batch),
            "균일" if fabric == "uniform" else "공유",
            *cells,
            f"{100 * (1 - p.ste_tail / p.ste_demand):.2f}%",
        ]
        table.append("| " + " | ".join(entry) + " |")
    result = base.split("OLMoE-1B-7B-0924")[0]
    result += (
        f"""OLMoE-1B-7B-0924의 라우팅을 고정하고 expert의 위치만 바꿨다. {headline["ABSTRACT"].replace("*", "**")} {headline["CHOICE"]}

**{meta["backend"]} 한 장**에서 [BF16 추론과 메모리, 대표 expert의 시간을 측정](data/collector.json)했다. 본 실험에서 최대 할당량은 {meta["peak_allocated_MiB"] / 1024:.2f} GiB, 최대 예약량은 {meta["peak_reserved_MiB"] / 1024:.2f} GiB다. 레이어 8의 expert 0에 2·8·64행을 입력한 CUDA 이벤트 시간의 중앙값은 각각 {medians} μs였다. [장치별 라우팅 비교](results/devices.json)에 쓴 CPU 기록은 `data/cpu_reference/`에 별도로 보관했다.

## 주요 결과

네 개 가상 랭크의 통신 시간은 흐름 수준의 모의실험으로 구했다. 아래 표는 평가 요청 256건에 대한 **16개 레이어의 통신 p95 평균**으로 단위는 μs다. 레이어마다 같은 시점의 dispatch와 combine 시간을 더하고 p95를 구했다. 굵은 값이 세 목적함수 중 가장 낮은 값이다.

| 요청 배정 | 활성 요청 | 망 | 평균 수요 | 구간 비용 평균 | 상위 5% 평균 | 평균 수요 대비 상위 5% 방식의 감소율 |
|---|---:|---|---:|---:|---:|---:|
"""
        + "\n".join(table)
        + "\n\n"
    )
    design = "- **요청 배정**"
    methods = base[base.index(design) :].split("\n\n")[0]
    result += "\n".join(methods.splitlines()[:3])
    result += """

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

"""
    result += base[base.index("## 결과 파일 읽기") : base.index("원래 순환 배치(")]
    result += f"""원래 순환 배치(`rr`)는 128행 중 {audit["rr_guard_failures"]}행이 이 기준을 넘었다. 이 배치는 비교용으로 남기고, 위반 레이어를 Load로 대체한 결과도 따로 제공한다.

## 모델부터 다시 실행하기

GPU 실험은 BF16을 지원하는 RTX 5090 한 장에서 수행한다. 고정된 [가중치와 설정 파일](data/model.sha256) 약 13.8 GB를 확보해 SHA-256을 확인한다. 실행 명령은 새 폴더 `.work/cuda-*/`에 저장하므로 기존 데이터와 제출물은 유지된다.

```bash
source scripts/env.sh
uv venv --python 3.12 .work/cuda-env
uv pip install --python .work/cuda-env/bin/python -r requirements.txt
uv pip install --python .work/cuda-env/bin/python 'torch==2.8.0+cu128' --index-url https://download.pytorch.org/whl/cu128
BATCH={meta["batch"]} bash scripts/collect_gpu.sh
```

8개 요청의 파일럿과 512개 요청의 본 수집을 마치면 [검증 코드](scripts/verify_routes.py)가 동일한 배치에서 전 단계를 다시 생성해 모델 내부 top-8을 직접 확인한다. [본 실험 검산](results/route_check.json)에서 생성 토큰 32,768개와 선택 ID 4,194,304개가 순서까지 일치했다. GPU 수집 배치와 가상 네트워크 배치 16·64는 독립이다. 드라이버, 배치 크기와 라이브러리에 따라 선택 기록이 달라질 수 있다.

## 배포와 보고서

`report/gpu.typ.in`과 `report/`의 Python 파일이 표, 그래프와 본문을 생성한다. `python -m report.readme`로 요약을 갱신하고 `python scripts/package.py`로 `submission/ACN_MoE_Project.zip`을 만든다. 압축을 풀고 프로젝트 루트에서 `sha256sum -c SHA256SUMS`로 무결성을 확인한다. 가중치와 가상 환경은 제외했다.

[제안서와 한국어 가이드 원문](https://github.com/MyeongHyeonCho/Advanced-Computer-Network/tree/b76f7188fe1525dd070821954a13483ca2da660c)
"""
    return result


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    if (root / "report/main.typ").read_text() != render(root):
        raise SystemExit("Run python -m report.build before generating the README.")
    (root / "README.md").write_text(make(root))
