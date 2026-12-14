"""Build sections 06–09 from the evaluation run in root/results.

render() has no side effects. The caller regenerates data.case, data.aux,
data.swap and both SVG figures from this same results directory.
"""

from pathlib import Path

import numpy as np
import pandas as pd


SCENE = ["policy", "batch", "fabric"]
FOCUS = ("pinned", 64, "shared")


def _scene_name(key):
    policy, batch, fabric = key[:3]
    return "·".join(
        (
            {"mixed": "혼합", "pinned": "분리"}[policy],
            {"uniform": "균일", "shared": "공유"}[fabric],
            str(batch),
        )
    )


def _number(x):
    """Avoid reporting a nonzero effect as 0.00 or a tie as -0.00."""
    if abs(x) < 1e-8:
        return "0.00"
    return f"{x:.2f}" if abs(x) >= 0.005 else f"{x:.2g}"


def _change(new, old, *, relative=True):
    """Korean predicate including its own unit. Zero and sign use raw values."""
    delta = 100 * (new / old - 1) if relative else new - old
    if abs(delta) < 1e-8:
        return "같았다."
    unit = "%" if relative else " μs"
    direction = "낮았다" if delta < 0 else "높았다"
    return f"{_number(abs(delta))}{unit} {direction}."


def _lower(a, b, name_a, name_b):
    if abs(a - b) < 1e-8:
        return "두 배치가 같았다."
    return f"{name_a if a < b else name_b}에서 더 낮았다."


def _guard_note(layers, selected):
    key = SCENE + ["layer"]
    cal = selected[selected.method == "ste_tail"].set_index(key, verify_integrity=True)
    work = layers.pivot(index=key, columns="method", values="max_work_p95")
    # The calibration guard compares p95 of the maximum assignment count.
    # Use integer comparisons rather than rounded ratios at the 1.10 boundary.
    bad_cal = (10 * cal.guard_final > 11 * cal.guard_ref).sum()
    bad_test = (10 * work.ste_tail > 11 * work.load).sum()
    idx = (work.ste_tail / work.load).idxmax()
    test, fit = work.loc[idx], cal.loc[idx]
    return (
        f"Tail의 레이어 배치 {len(cal)}개 중 Load의 1.10배를 넘은 경우는 탐색에서 {bad_cal}개, "
        f"최종 평가에서 {bad_test}개였다. Load 대비 비율이 가장 큰 {_scene_name(idx)}의 L{idx[-1]}에서는 "
        f"Tail과 Load의 최대 선택 수 p95 비율이 평가에서 {test.ste_tail:.0f}/{test.load:.0f} "
        f"= {test.ste_tail / test.load:.3f}배, 탐색에서 {fit.guard_final:.0f}/{fit.guard_ref:.0f} "
        f"= {fit.guard_final / fit.guard_ref:.3f}배였다. 이 제약은 GPU 실행 시간을 보장하지 않는다."
    )


def _tradeoffs(summary, layers, selected):
    focus = summary.set_index(SCENE + ["method"]).sort_index().loc[FOCUS]
    tail, demand, trace, load = (
        focus.loc[m] for m in ("ste_tail", "ste_demand", "ste_mean", "load")
    )
    reversal = (tail.p95_us - trace.p95_us) * (tail.step_p95_us - trace.step_p95_us) < -1e-8
    heading = (
        "지연의 측정 단위에 따라 순위가 바뀌었다" if reversal else "레이어와 단계의 지연을 비교한다"
    )
    return f"""#pagebreak()
#sec([06   /   TRADE-OFFS],[꼬리 지연과 평소의 비용을 함께 본다],[한 디코드 단계의 통신 시간을 구하려면 같은 시점의 레이어별 통신 시간을 먼저 합해야 한다. 레이어별 백분위수의 평균과 이 합의 백분위수는 서로 다른 지표다.])
== 분리·공유·64에서 {heading}
#tab(("방식","p50","평균","p95","단계 p95","원격 GiB","교차 KiB","병목 μs"),data.case,(1.17fr,.77fr,.77fr,.77fr,1.14fr,1fr,1fr,.94fr),hi:3,sz:9.05pt)
#cap[*표 5.* p50·평균·p95는 레이어 기준, 단계 p95는 16개 레이어 통신 시간 합의 p95다(μs). 원격량은 평가 전체의 왕복 합계다. 교차량은 윈도우별 dispatch에서 그룹 간 두 방향의 전송량을 합쳐 평균했다. 병목은 편도 최장 링크 점유 시간의 p95 평균이다.]
Tail은 Demand에 비해 원격 전송량이 {_change(tail.remote_bytes, demand.remote_bytes)} 레이어별 p95 평균은 {_change(tail.p95_us, demand.p95_us)} Load와 비교한 p95는 {_change(tail.p95_us, load.p95_us)} Load와의 차이에는 출발지별 수요를 배치에 반영한 효과도 들어가므로 그 전부를 꼬리 목적함수로 설명하기는 어렵다.

Trace와 비교하면 Tail은 레이어별 p95 평균이 {_change(tail.p95_us, trace.p95_us, relative=False)} 레이어별 중앙값의 평균은 {_change(tail.p50_us, trace.p50_us, relative=False)} 단계 통신 시간의 p95는 Trace가 {trace.step_p95_us:,.2f} μs, Tail이 {tail.step_p95_us:,.2f} μs였다. 레이어마다 느린 윈도우가 같은 시점에 겹치는지가 단계 지연에 영향을 준다.
#gap
== 전체 조건에서의 Tail 배치
#tab(("요청 · 망 · B","시드","평균","p50","CVaR95","원격 GiB","최대 KiB","부하비"),data.aux,(1.52fr,.56fr,.82fr,.8fr,.98fr,1fr,1fr,.8fr),sz:9.1pt,pad:5.85pt)
#cap[*표 6.* 시간 단위는 μs다. 최대 KiB는 윈도우마다 가장 많은 데이터를 실은 단일 편도 링크의 바이트 수에서 구한 p95다. 부하비는 전체 랭크의 평균 선택 수로 최대 선택 수를 나눈 값의 p95다. 시드와 원격량을 제외한 값은 레이어 평균이다.]
#gap
#note([연산 부하 제약이 보장하는 범위], [{_guard_note(layers, selected)}],alert:true)"""


def _ablation(summary, selected, guarded):
    p = summary.pivot(index=SCENE, columns="method", values="p95_us")
    tail = selected[selected.method == "ste_tail"]
    by_time = summary.groupby("method").search_all_cpu_s.median()
    improvements = 100 * (1 - p.ste_tail / p.swap_tail)
    best = improvements.idxmax()
    wins = int((improvements > 1e-8).sum())
    win_text = f"{wins}개 조건 모두" if wins == len(p) else f"{len(p)}개 조건 중 {wins}개"
    swap = 100 * (1 - p.swap_tail / p.swap_demand)
    cut = selected[
        (selected.method == "cut") & (selected.policy == "pinned") & (selected.batch == 64)
    ]
    m, f = p.loc[("mixed", 64, "shared")], p.loc[FOCUS]
    # RR and Load are independent of topology and source assignment.
    by_batch = guarded.groupby("batch").replaced
    if by_batch.nunique().max() != 1:
        raise ValueError(
            "RR guard should be independent of fabric and policy within each batch size"
        )
    rr = by_batch.first()
    steps, swaps = int(tail.ste_steps.iloc[0]), int(tail.swap_steps.iloc[0])
    return f"""#pagebreak()
#sec([07   /   SEARCH ABLATION],[경사 갱신을 추가한 효과는 어디서 컸는가],[영문 제안서의 경사 기반 탐색과 한국어 해설서의 교환 전용 탐색을 각각 구현했다 [P]. 같은 초기 배치와 후보 {steps + swaps}개를 사용하고 평가 기준을 통일했다.])
#tab(("요청 · 망 · B","RR 보정","교환 D","교환 T","교환 C","경사 C","교환 초","경사 초"),data.swap,(1.48fr,.87fr,.85fr,.85fr,.85fr,.85fr,.82fr,.82fr),hi:5,sz:9pt,pad:5.8pt)
#cap[*표 7.* D는 Demand, T는 Trace, C는 CVaR95를 사용한 Tail이다. RR 보정부터 경사 C까지는 통신 p95 평균(μs)이다. 마지막 두 열은 각 Tail 방법에서 3개 시드와 16개 레이어를 모두 탐색한 단일 코어 CPU 시간(초)이다. 검증과 최종 평가는 제외했다.]
#gap
== 같은 후보 수와 같은 실행 시간은 다르다
경사와 교환을 함께 쓴 Tail은 교환 전용 Tail보다 {win_text}에서 통신 p95가 낮았다. 경사 방식과 교환 전용의 p95 비율이 가장 낮은 {_scene_name(best)}에서 경사 방식은 교환 전용 대비 {_change(p.loc[best, "ste_tail"], p.loc[best, "swap_tail"])} 교환 전용끼리 비교하면 Demand 대비 Tail의 감소율은 {_number(swap.min())}%에서 {_number(swap.max())}% 사이였다.

최종 선택한 Tail 실행에서 레이어당 {steps}회 경사 갱신 중 서로 다른 정수 배치가 평균 {tail.ste_unique.mean():.2f}개 나왔다. 부하 제약으로 평균 {tail.ste_rejected.mean():.2f}회 기각됐고, {tail.ste_accepted.mean():.2f}회 최선 기록을 바꿨다. 이후 {swaps}회 교환에서 평균 {tail.swap_accepted.mean():.2f}회 채택했다. 조건별 탐색 시간의 중앙값은 교환 {by_time.swap_tail:.2f}초, 경사와 교환 {by_time.ste_tail:.2f}초였다.
#gap
== 단순 기준도 같은 제약으로 검토했다
*RR 보정.* 순환 배치는 {len(tail)}개 레이어 조건 중 {guarded.replaced.sum()}개에서 부하 한도를 초과했다. 위 표에서는 해당 레이어만 Load로 교체했다. 조건별로 B=16에서는 16개 중 {rr.loc[16]}개, B=64에서는 {rr.loc[64]}개가 교체됐다. 보정 전 결과는 표 4에서 확인할 수 있다.

*그룹 간 총량 기준(Cut).* 각 expert의 그룹별 수요 차이 $d_A-d_B$를 계산해 상위 32개를 A에 배정했다. A에 한 개를 배치할 때 절약되는 교차량이 그 차이이므로 그룹 용량만 고려하면 이 정렬이 총 교차량을 최소화한다. 각 그룹 안에서는 Load로 나눴다. 부하 제약을 넘으면 이득이 작은 교환부터 되돌리고, 끝까지 실패하면 Load를 사용했다.
#note([총량 최적화의 한계], [공유망 B=64에서 Load 대비 Cut의 p95는 분리 조건에서 {_change(f.cut, f.load)} 혼합 조건에서는 {_change(m.cut, m.load)} 분리 조건에서 부하 제한 때문에 레이어당 평균 {cut.cut_back.mean():.2f}쌍을 되돌렸다. 교차량을 최소화하는 초기 정렬이 부하 제약을 적용한 뒤의 p95까지 보장하지는 않는다.])"""


def _sensitivity(sensitivity, alignment):
    focus = sensitivity.query(
        "policy == 'pinned' and fabric == 'shared' and test_policy == 'pinned' and batch == 64"
    )
    rate = focus[focus.startup == 2].pivot(index="uplink", columns="method", values="up_strict_pct")
    times = focus[focus.startup == 2].pivot(index="uplink", columns="method", values="p95_us")
    gap = (times.load - times.ste_tail).abs()
    startup = focus[focus.uplink == 12.5].pivot(index="startup", columns="method", values="p95_us")
    delta = startup.ste_demand - startup.ste_tail
    table = ",\n".join(
        f' ("{s:g} μs","{r.ste_demand:.2f} μs","{r.ste_tail:.2f} μs",'
        f'"{_number(delta.loc[s])} μs","{_number(100 * delta.loc[s] / r.ste_demand)}%")'
        for s, r in startup.iterrows()
    )
    constant = "세 조건에서 절대 차이는 일정했다." if np.ptp(delta.to_numpy()) < 1e-8 else ""
    rotations = alignment.query("policy == 'mixed' and batch == 64 and fabric == 'uniform'").pivot(
        index="rotation", columns="method", values="p95_us"
    )
    initial = rotations.loc[0]
    shifted = rotations.drop(0).mean()
    before = abs(initial.ste_demand - initial.ste_tail)
    after = abs(shifted.ste_demand - shifted.ste_tail)
    return f"""#pagebreak()
#sec([08   /   SENSITIVITY],[업링크가 빨라지면 어디가 막히는가],[분리·공유·64에서 선택한 배치를 고정하고 방향별 업링크만 {rate.index.min():g}–{rate.index.max():g} GB/s로 바꿨다. 각 속도에서 다시 최적화하지 않았으므로 같은 배치가 망 변화에 보이는 반응을 읽을 수 있다.])
#graph("links")
#cap[*그림 5.* 왼쪽은 레이어별 p95 평균, 오른쪽은 업링크 점유 시간이 모든 송수신 포트보다 긴 윈도우 비율이다. 동률은 제외했다. 각 랭크의 포트는 25 GB/s, 메시지 시작 비용은 2 μs로 고정했다.]
== 업링크와 랭크 포트 사이의 병목 이동
업링크가 12.5 GB/s일 때 업링크 단독 병목 비율은 Load {rate.loc[12.5, "load"]:.2f}%, Tail {rate.loc[12.5, "ste_tail"]:.2f}%였다. 25 GB/s에서는 각각 {rate.loc[25, "load"]:.2f}%, {rate.loc[25, "ste_tail"]:.2f}%였다. 그룹 간 전송량과 각 랭크의 송수신량에 따라 같은 속도에서도 먼저 포화되는 링크가 달라질 수 있다.

50 GB/s에서 업링크 단독 병목 비율은 Load {rate.loc[50, "load"]:.2f}%, Tail {rate.loc[50, "ste_tail"]:.2f}%였다. 한 그룹의 송신 포트 두 개가 내보낼 수 있는 최대 합이 50 GB/s이므로 업링크 점유 시간은 더 바쁜 송신 포트의 시간을 초과할 수 없다. Load와 Tail의 p95 격차는 12.5 GB/s에서 {gap.loc[12.5]:.2f} μs, 50 GB/s에서 {gap.loc[50]:.2f} μs였다.
#gap
== 시작 비용에 따른 지연 차이와 감소율
#tab(("메시지 시작 비용","Demand p95","Tail p95","차이","감소율"),(
{table}
), (1.3fr,1.1fr,1fr,1fr,.95fr),hi:4,sz:9.5pt)
#cap[*표 8.* 업링크 12.5 GB/s. 차이는 Demand에서 Tail을 뺀 값이며, 감소율의 기준은 Demand다. 원격 통신이 있으면 같은 단계의 시작 비용은 겹치므로 왕복에 두 번 더해진다. {constant}]
#gap
== 시간 정렬만 바꿔도 차이가 남는가
혼합·균일 조건의 평가 요청마다 0–63단계의 독립적인 원형 이동을 적용했다. 각 요청 안에서 모든 레이어를 같이 옮겨 토큰별 top-8과 요청별 평균 수요를 보존했다. 이때 동시에 실행되는 토큰의 조합은 달라진다.

B=64에서 이동 전 p95는 Demand {initial.ste_demand:.2f} μs, Tail {initial.ste_tail:.2f} μs였다. {len(rotations) - 1}회 이동 후 p95 평균은 각각 {shifted.ste_demand:.2f} μs, {shifted.ste_tail:.2f} μs였다. 두 방법의 격차는 이동 전 {_number(before)} μs, 이동 후 {_number(after)} μs였다. 한 토큰 안의 동시 선택은 이 실험에서도 유지된다."""


def _shift(shift, profiles, placements):
    by_policy = shift.set_index(["method", "batch", "test_policy"], verify_integrity=True)
    base = by_policy.loc[("ste_tail", 64, "pinned")].p95_us
    rev = by_policy.loc[("ste_tail", 64, "reverse")].p95_us
    load = by_policy.loc[("load", 64, "reverse")].p95_us
    a = by_policy.loc[("symmetric", 64, "pinned")]
    b = by_policy.loc[("symmetric", 64, "reverse")]
    c = by_policy.loc[("symmetric", 16, "reverse")]
    orig16 = by_policy.loc[("ste_tail", 16, "pinned")].p95_us
    rev16 = by_policy.loc[("ste_tail", 16, "reverse")].p95_us
    sym16 = by_policy.loc[("symmetric", 16, "pinned")].p95_us
    tv = profiles.loc[profiles.split == "cal", "domain_tv"].mean()
    worst, robust = max(base, rev), max(a.p95_us, b.p95_us)
    first, both = "원래 배정 Tail", "두 배정 Tail"
    return f"""#pagebreak()
#sec([09A   /   DISTRIBUTION SHIFT],[출발 그룹이 뒤바뀔 때의 정적 배치],[분리 조건에서 학습한 위치표를 고정한 채 수학과 코드의 출발 그룹을 서로 맞바꿨다. 두 배정을 함께 고려해 배치를 다시 고르면 원래 배정과 반전 배정의 통신 시간이 어떻게 달라지는지 평가했다.])
#graph("shift",w:96%)
#cap[*그림 6.* 공유망 B=64. 원래 배정 Tail은 분리 조건만, 두 배정 Tail은 분리와 그룹 반전 조건을 함께 사용했다. 모든 실험의 네트워크는 양방향 전송을 허용한다. 그룹 반전에서는 수학이 R2·R3, 코드가 R0·R1에서 출발한다.]
== 출발 그룹과 expert 선택의 관계
분리 조건을 학습한 Tail의 p95는 원래 배정에서 {base:.2f} μs, 반전 배정에서 {rev:.2f} μs였다. 반전 시 Load의 {load:.2f} μs와 비교하면 Tail이 {_change(rev, load)} 탐색 요청에서 수학과 코드의 expert 선택 분포 간 총변동거리는 레이어 평균 {tv:.3f}이었다. 각 영역의 expert별 선택 비율 차이에 절댓값을 취해 더한 뒤 2로 나눈 값이다. 출발 그룹을 바꾸면 그룹을 건너는 선택과 그룹 안에 남는 선택이 서로 바뀐다.
#gap
== 두 배정을 함께 학습한 결과
탐색용 수요 행렬에 출발지 행을 R2·R3·R0·R1 순서로 바꾼 사본을 추가했다. 두 배정에 같은 가중치를 두고 합친 비용의 CVaR95를 최소화했다. 검증에서는 두 배정의 p95 평균 중 더 큰 값이 가장 작은 시드를 택했다. 후보마다 확인하는 윈도우 수가 두 배다.

B=64에서 두 배정 Tail의 p95는 반전 시 {b.p95_us:.2f} μs로 기존 Tail 대비 {_change(b.p95_us, rev)} 원래 배정에서는 {a.p95_us:.2f} μs로 {_change(a.p95_us, base)} B=16에서 반전 시 {_change(c.p95_us, rev16)} 원래 배정에서는 {_change(sym16, orig16)} 기본 평가 후 같은 요청 분할로 진행한 탐색적 분석이다.

반전 시 기존 Tail 대비 감소율의 95% 재표집 구간은 B=16에서 {_number(c.lo_pct)}%부터 {_number(c.hi_pct)}%까지, B=64에서 {_number(b.lo_pct)}%부터 {_number(b.hi_pct)}%까지였다. 이 구간에는 실험 조건을 정한 과정의 불확실성이 포함되지 않는다.
#gap
#note([운영 조건에 따른 선택], [B=64의 원래 배정에서 p95는 {_lower(base, a.p95_us, first, both)} 두 배정 중 큰 p95는 원래 배정 Tail에서 {worst:.2f} μs, 두 배정 Tail에서 {robust:.2f} μs였다. 두 경우 중 더 느린 쪽을 기준으로 보면 p95는 {_lower(worst, robust, first, both)} 두 후보 모두 평가 중에는 expert를 이동하지 않았다.])
#cap[자료 위치  ·  소스 반전과 혼합은 shift.csv, 시드 선택은 robust_search.csv, 추가 배치 {len(placements)}개는 robust_placements.csv에서 확인할 수 있다.]"""


def render(root: Path) -> str:
    """Return Typst source starting at section 06 and ending before section 10."""

    def read(stem):
        return pd.read_csv(root / "results" / f"{stem}.csv")

    summary, search = read("summary"), read("search")
    selected = search.loc[search.selected]
    text = (
        "\n\n".join(
            (
                _tradeoffs(summary, read("layers"), selected),
                _ablation(summary, selected, read("rr_guarded")),
                _sensitivity(read("sensitivity"), read("alignment")),
                _shift(read("shift"), read("profiles"), read("robust_placements")),
            )
        )
        + "\n\n"
    )
    if any(value in text for value in ("nan", "<NA>", "inf")):
        raise ValueError("Missing or invalid results encountered in analysis pages")
    return text
