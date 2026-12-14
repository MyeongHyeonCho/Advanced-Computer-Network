"""Sections 04–05 and a shared, deterministic case selector for the figures."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from report.analysis_pages import SCENE, _change, _number


EPS = 1e-8


@dataclass(frozen=True)
class Observation:
    matrix: np.ndarray  # remote dispatch assignments
    time: float  # full dispatch + combine replay, µs
    p95: float  # same layer over all held-out windows, µs

    @property
    def up(self):
        return int(self.matrix[:2, 2:].sum()), int(self.matrix[2:, :2].sum())

    @property
    def port(self):
        return int(max(self.matrix.sum(0).max(), self.matrix.sum(1).max()))

    @property
    def link(self):
        """Busy-link load and capacity in assignments and B/µs."""
        if 2 * max(self.up) >= self.port:
            return max(self.up), 12500
        return self.port, 25000

    @property
    def lower(self):
        count, capacity = self.link
        return 2 * (2 * (count > 0) + count * 4096 / capacity)

    def formula(self, label):
        count, capacity = self.link
        op = "=" if abs(self.time - self.lower) < EPS else ">="
        expr = f"2 (2 + ({count} times 4096)/{capacity}) = " if count else ""
        return f'#align(center)[$ T_"{label}" {op} {expr}{self.lower:.5f} "μs" $]'


@dataclass(frozen=True)
class Example:
    reductions: pd.Series
    layer: int
    window: int
    windows: int
    steps: int
    assignments: int
    demand: Observation
    tail: Observation


def layer_effects(root):
    layers = pd.read_csv(root / "results/layers.csv")
    grouped = layers.query("policy == 'pinned' and batch == 64 and fabric == 'shared'")
    values = grouped.pivot(index="layer", columns="method", values="p95_us").sort_index()
    if list(values.index) != list(range(16)):
        raise ValueError("Expected 16 layers for the shared B=64 case")
    delta = 100 * (1 - values.ste_tail / values.ste_demand)
    return delta.mask(delta.abs() < EPS, 0.0), values


def select_case(root: Path) -> Example:
    """Largest signed relative p95 reduction, then earliest Demand p95 window.

    No Tail observation from an individual window enters the window selection.
    Rebuild message matrices from requests, top-8 IDs and exported owners; both
    Figure 4 and its text use this exact selection procedure and these counts.
    """
    out = root / "results"
    effects, p95 = layer_effects(root)
    layer = int(effects.index[effects >= effects.max() - EPS][0])
    placements = pd.read_csv(out / "placements.csv")
    placements = placements.query(
        "policy == 'pinned' and batch == 64 and fabric == 'shared' and layer == @layer"
    ).set_index("method", verify_integrity=True)
    requests = pd.read_csv(out / "requests.csv").query("split == 'test'")
    with np.load(root / "data/trace.npz") as trace:
        choices = trace["experts"][:, :, layer, :]
    steps = choices.shape[1]
    with np.load(out / "windows.npz") as raw:
        data = {
            method: raw[f"pinned_64_shared_{method}"][:, layer]
            for method in ("ste_demand", "ste_tail")
        }
    times = data["ste_demand"][:2].sum(0)
    matches = np.flatnonzero(abs(times - p95.loc[layer, "ste_demand"]) < EPS)
    if not len(matches):
        raise ValueError("No archived window matches the selected Demand p95")
    window = int(matches[0])
    batch, step = divmod(window, steps)
    block = requests.loc[requests.batch64 == batch]
    selected = choices[block.request.to_numpy(), step, :]
    if selected.shape != (64, 8):
        raise ValueError("Invalid test request batch or top-k size")
    source = np.repeat(block.pinned.to_numpy(), selected.shape[1])

    def observation(method):
        owner = placements.loc[method, [f"E{i}" for i in range(64)]].to_numpy(dtype=int)
        dest = owner[selected.ravel()]
        matrix = np.bincount(4 * source + dest, minlength=16).reshape(4, 4)
        np.fill_diagonal(matrix, 0)
        dispatch, combine, z, sends, peak, _, _ = data[method][:, window]
        point = Observation(matrix, dispatch + combine, p95.loc[layer, method])
        if (
            int(matrix.sum()) != sends
            or max(point.port, *point.up) != peak
            or abs(point.lower - z - 4 * (sends > 0)) > EPS
            or point.time < point.lower - EPS
        ):
            raise ValueError(f"{method} placement and replay disagree in the case study")
        return point

    return Example(
        effects,
        layer,
        window,
        len(times),
        steps,
        selected.size,
        observation("ste_demand"),
        observation("ste_tail"),
    )


def _range(values):
    return f"{_number(values.min())}%부터 {_number(values.max())}%까지"


def _trace_comparison(trace):
    """Use signed effects and count intervals in each direction separately."""
    parts = []
    for fabric, name in (("uniform", "균일망"), ("shared", "공유망")):
        group = trace[trace.fabric == fabric]
        lo, hi = group.improvement_pct.min(), group.improvement_pct.max()
        if hi < -EPS:
            phrase = f"{_number(-hi)}–{_number(-lo)}% 높았다"
        elif lo > EPS:
            phrase = f"{_number(lo)}–{_number(hi)}% 낮았다"
        else:
            phrase = f"감소율이 {_range(group.improvement_pct)}였다"
        parts.append(f"{name}에서는 {phrase}.")
    nbetter = (trace.lo_pct > EPS).sum()
    nworse = (trace.hi_pct < -EPS).sum()
    unsure = len(trace) - nbetter - nworse
    return (
        "Trace와 비교하면 Tail의 p95는 "
        + " ".join(parts)
        + f" 95% 재표집 구간 전체가 Tail에 유리한 조건은 {nbetter}개, "
        f"Trace에 유리한 조건은 {nworse}개였다. 나머지 {unsure}개는 구간에 0이 포함됐다."
    )


def _traffic_comparison(summary):
    # Keep the workload and topology fixed across reruns, independently of sign.
    series = summary.query("policy == 'mixed' and fabric == 'shared' and batch == 16")
    demand, tail = (series.set_index("method").loc[m] for m in ("ste_demand", "ste_tail"))
    opposite = (tail.remote_bytes - demand.remote_bytes) * (tail.p95_us - demand.p95_us) < -EPS
    heading = (
        "원격 전송량과 p95가 반대 방향으로 움직였다"
        if opposite
        else "원격 전송량과 단일 링크의 부하를 비교한다"
    )
    return f"""== {heading}
혼합·공유·16에서 원격 선택 비율은 Demand {demand.remote_pct:.2f}%, Tail {tail.remote_pct:.2f}%였다. 가장 바쁜 링크의 편도 부하 p95 평균은 각각 {demand.busiest_KiB:.2f} KiB와 {tail.busiest_KiB:.2f} KiB였다. Tail의 통신 p95는 Demand 대비 {_change(tail.p95_us, demand.p95_us)} 전체 전송량이 비슷해도 한 방향으로 몰리는 양에 따라 마지막 메시지의 도착 시각은 달라질 수 있다."""


def _results(root):
    csv = root / "results"
    pairs = pd.read_csv(csv / "paired.csv")
    demand = pairs.query("reference == 'ste_demand' and alternative == 'ste_tail'")
    trace = pairs.query("reference == 'ste_mean' and alternative == 'ste_tail'")
    seeds = pd.read_csv(csv / "seeds.csv").query("method in ['ste_demand', 'ste_tail']")
    table = seeds.pivot(index=SCENE + ["seed"], columns="method", values="p95_us")
    matched = 100 * (1 - table.ste_tail / table.ste_demand)
    if len(demand) != 8 or len(trace) != 8 or len(matched) != 24 or matched.isna().any():
        raise ValueError("Incomplete matched comparisons")
    wins = int((demand.improvement_pct > EPS).sum())
    if wins == len(demand):
        title = f"{wins}개 조건 모두에서 평균 수요 배치를 앞섰다"
    elif wins == 0:
        title = "평균 수요 대비 Tail의 p95 감소는 관측되지 않았다"
    else:
        title = f"{len(demand)}개 조건 중 {wins}개에서 Tail의 p95가 더 낮았다"
    w, t, losses = demand[["wins", "ties", "losses"]].sum().astype(int)
    nbetter = (matched > EPS).sum()
    wins_text = (
        f"{len(matched)}개 비교 모두"
        if nbetter == len(matched)
        else f"{len(matched)}개 비교 중 {nbetter}개"
    )
    seed_list = "·".join(map(str, sorted(seeds.seed.unique())))
    draws = demand.groupby("batch").draws.first()
    return f"""#pagebreak()
#sec([04   /   HELD-OUT RESULTS],[{title}],[평가의 기본 단위는 레이어별 dispatch와 combine의 합이다. 각 레이어에서 먼저 p95를 구한 뒤 16개 값에 같은 가중치를 줬다. 표의 감소율은 이 평균의 비율로 계산했다.])
#tab(("요청 · 망 · B","RR","Load","Demand","Trace","Tail","감소율","95% 구간"),data.main,(1.42fr,.7fr,.78fr,.94fr,.77fr,.77fr,.82fr,1.15fr),hi:5,sz:9.05pt,pad:5.7pt)
#cap[*표 4.* 통신 p95 평균(μs). 감소율과 구간(%)은 Demand 대비 Tail 기준이다. RR은 부하 제약 적용 전의 원형이다. 제약을 위반한 레이어만 Load로 바꾼 비교값은 표 7에 제시했다.]
#gap
== 비교 기준을 바꾸면 결론도 달라지는가
{w + t + losses}개 레이어 비교에서 Tail의 p95가 Demand보다 낮은 경우는 {w}개, 같은 경우는 {t}개, 높은 경우는 {losses}개였다. 동일한 탐색 시드로 짝지은 {wins_text}에서 Tail의 평균 p95가 더 낮았다. 감소율은 {_range(matched)}였다. 평가 요청은 같으므로 시드별 결과를 독립 표본으로 세지는 않았다.

{_trace_comparison(trace)}
#gap
{_traffic_comparison(pd.read_csv(csv / "summary.csv"))}
#gap
== 탐색과 평가 사이의 경계
세 목적함수의 경사 및 교환 탐색에 시드 {seed_list}을 썼다. 시드별 후보 예산은 같다. 시드가 같으면 교환할 랭크와 슬롯의 난수열도 같다. 검증 요청에서 레이어별 재생 p95의 평균이 가장 작은 시드를 모델 전체에 하나 선택했다. 동률은 전체 평균 지연과 시드 오름차순으로 해소했다. 시간은 소수점 열 자리까지 비교했다.
#note([재표집 단위와 불확실성], [각 묶음의 모든 단계와 레이어를 함께 뽑고, 방법 간에도 같은 묶음을 사용했다. B=16에서는 16개 묶음을 복원추출해 {draws.loc[16]:,}회 반복했다. B=64에서는 4개 묶음으로 가능한 $4^4={draws.loc[64]}$개 순서 조합을 전부 계산했다. 각 반복에서 p95와 감소율을 다시 구해 2.5·97.5 백분위수를 제시했다.])
#cap[고정한 배치에 대한 조건부 구간이다. B=64의 독립 묶음은 여전히 4개이고 검증 묶음은 1개다. 재학습·새 모델·다중 비교의 불확실성을 포함하지 않으므로 모집단 전체에 대한 우월성으로 해석하기 어렵다.]"""


def _case_study(example):
    d, t = example.demand, example.tail
    batch, step = divmod(example.window, example.steps)
    block = ("첫", "두 번째", "세 번째", "네 번째")[batch]
    effects = example.reductions
    worst = int(effects.idxmin())
    equal = (effects.abs() < EPS).sum()
    calc = "+".join(map(str, d.matrix[:2, 2:].ravel()))
    formula = (
        "두 배치 모두 시작 비용을 더한 링크 하한과 재생 시간이 일치했다."
        if max(o.time - o.lower for o in (d, t)) < EPS
        else "아래 식은 시작 비용과 최장 링크 점유 시간으로 구한 하한이다. 재생에서는 흐름 간 대역폭 재분배로 추가 지연이 생겼다."
    )
    return f"""#pagebreak()
#sec([05   /   LINK CONTENTION],[분리·공유·64에서 병목을 추적하다],[공유 업링크에 많은 요청이 동시에 접근하는 조건을 골랐다. Demand 대비 Tail의 p95 감소율이 가장 큰 레이어를 자세히 보되, 사례 선택의 영향을 드러내기 위해 전체 레이어를 함께 표시했다.])
#graph("layers")
#cap[*그림 3.* 레이어별 Demand 대비 Tail의 p95 감소율. 최댓값은 L{example.layer}의 {_number(effects.max())}%, 최솟값은 L{worst}의 {_number(effects.min())}%다. 음수는 Tail이 느린 경우다. 두 배치의 p95가 같은 레이어는 {equal}개였다.]
== 같은 시각, 같은 토큰을 다른 랭크로 보낸다면
L{example.layer}의 {example.windows}개 윈도우 중 Demand의 p95가 처음 나온 {block} 묶음의 {step + 1}번째 단계를 골랐다. 동일한 선택 {example.assignments}건을 두 배치에 적용했다. 행은 출발지, 열은 목적지, 값은 편도 전송 건수다.
#graph("case",w:84%)
#cap[*그림 4.* 상단 오른쪽과 하단 왼쪽의 주황색 테두리 영역이 각각 A→B와 B→A다. 대각선의 로컬 계산은 통신에서 제외한다. 위 시간은 이 윈도우 한 개의 전송과 반환 합계다.]
#gap
Demand에서는 A→B가 ${calc}={d.up[0]}$건, B→A가 {d.up[1]}건이다. Tail에서는 각각 {t.up[0]}건과 {t.up[1]}건이다. 더 바쁜 쪽 업링크의 편도 전송량은 Demand {4 * max(d.up)} KiB, Tail {4 * max(t.up)} KiB였다. {formula}
{d.formula("Demand")}
{t.formula("Tail")}
#gap
#note([단일 사례와 분포의 차이], [이 윈도우의 통신 시간은 두 배치에서 {_number(abs(d.time - t.time))} μs 차이 났다. L{example.layer} 전체의 p95는 Demand {d.p95:.2f} μs, Tail {t.p95:.2f} μs였다. 배치가 바뀌면 95백분위에 놓이는 윈도우도 달라질 수 있다.])"""


def render(root: Path) -> str:
    """Return Typst source starting at section 04 and ending before section 06."""
    text = _results(root) + "\n\n" + _case_study(select_case(root)) + "\n\n"
    if any(value in text for value in ("nan", "<NA>", "inf")):
        raise ValueError("Missing or invalid results encountered in primary pages")
    return text
