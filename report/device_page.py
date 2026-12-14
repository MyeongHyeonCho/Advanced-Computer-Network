"""Paired sensitivity study using identical mappings on both sets of requests."""

import numpy as np
import pandas as pd

from moe.design import SCENARIOS


def label(scene):
    policy, batch, fabric = scene
    return " · ".join(
        [
            "혼합" if policy == "mixed" else "분리",
            "균일" if fabric == "uniform" else "공유",
            str(batch),
        ]
    )


def render(root, device_stats, row):
    df = pd.read_csv(root / "results/device_replay.csv")
    if len(df) != 48:
        raise ValueError("Both collections and three placements are required for each scene")
    key = ["policy", "batch", "fabric"]
    method = ["ste_demand", "ste_mean", "ste_tail"]
    p = df.pivot(index=key + ["method"], columns="trace", values="p95_us")
    gpu, cpu = (p[dev].unstack()[method] for dev in ("gpu", "cpu"))
    reference = pd.read_csv(root / "results/summary.csv")
    ref = reference.pivot(index=key, columns="method", values="p95_us")[method]
    pd.testing.assert_frame_equal(gpu, ref, atol=1e-9, rtol=0)
    if gpu.isna().any().any() or cpu.isna().any().any() or len(gpu) != 8:
        raise ValueError("Incomplete comparison")
    rank_match = (gpu.rank(axis=1) == cpu.rank(axis=1)).all(axis=1)
    scores = []
    for sample in (gpu, cpu):
        scores.append(100 * (1 - sample.ste_tail / sample.ste_demand))
        scores.append(100 * (1 - sample.ste_tail / sample.ste_mean))
    gd, gt, cd, ct = scores
    rows = [
        row(
            label(scene),
            *(f"{v.loc[scene]:.2f}" for v in (gpu.ste_tail, cpu.ste_tail)),
            *(f"{v.loc[scene]:+.2f}" for v in (gd, cd, gt, ct)),
        )
        for scene in SCENARIOS
    ]
    changes = (gd - cd).abs()
    biggest = changes.idxmax()
    table = []
    for name, code in (("수학", "math"), ("코드", "code"), ("전체", None)):
        d = device_stats["by_domain"][code] if code else device_stats["overall"]
        a, b = d["all_steps"], d["same_prefix"]
        table.append(
            row(
                name,
                f"{d['exact_requests']} / {d['requests']}",
                f"{100 * d['token_matches'] / d['token_count']:.2f}%",
                f"{100 * a['set_matches'] / a['router_count']:.2f}%",
                f"{100 * b['set_matches'] / b['router_count']:.2f}%",
                f"{b['mean_overlap']:.3f}",
            )
        )
    ranks = (
        "8개 조건 모두에서 세 방법의 순위가 유지됐다."
        if rank_match.all()
        else f"8개 조건 중 {rank_match.sum()}개에서 세 방법의 순위가 유지됐다."
    )
    avg_gap = np.abs(cpu.ste_tail - gpu.ste_tail).mean()
    return f"""#pagebreak()
#sec([09B   /   DEVICE SENSITIVITY],[수집 장치가 달라져도 배치 순위가 유지되는가],[RTX 5090에서 수집한 기록으로 배치와 시드를 확정한 뒤, 최종 평가의 라우팅만 CPU에서 얻은 기록으로 바꿨다. 요청 ID와 묶음, 출발 랭크, 네트워크, expert 소유권은 그대로 뒀다.])
== 같은 프롬프트에서 갈라지는 생성 경로
#tab(("영역","64토큰 일치","토큰 일치","집합 일치","같은 이력에서","공통 개수"),(
{chr(10).join(table)}
),(.65fr,1fr,1fr,1fr,1.25fr,.9fr),sz:9.25pt,pad:6pt)
#cap[*표 8a.* 512개 요청 전체에서 두 장치의 출력을 비교했다. 첫 수치는 생성된 64개 토큰이 모두 같은 요청 수, 다음은 같은 위치의 토큰 ID 일치율이다. 집합 일치율은 순서와 관계없이 8개 expert가 모두 같은 단계·레이어의 비율이다. 마지막 두 열은 현재 입력 토큰까지 생성 이력이 같은 구간의 집합 일치율과 공통 expert 수의 평균이다.]
한 번의 선택 차이가 이후 토큰 선택에도 영향을 줄 수 있다. 동일한 생성 이력을 유지한 구간만 비교하면 각 라우터에서 고른 8개 중 평균 {device_stats["overall"]["same_prefix"]["mean_overlap"]:.2f}개가 겹쳤다. 이 값은 집합이 완전히 같아야 일치로 세는 지표보다 작은 차이의 크기를 잘 보여 준다.
#gap
== 같은 위치표로 최종 평가 요청 256건을 재생한 결과
#tab(("요청 · 망 · B","Tail GPU","Tail CPU","D GPU","D CPU","T GPU","T CPU"),(
{chr(10).join(rows)}
),(1.5fr,1fr,1fr,.85fr,.85fr,.85fr,.85fr),hi:1,sz:9.0pt,pad:5.8pt)
#cap[*표 8b.* GPU와 CPU는 라우팅 수집 장치를 뜻한다. 두 Tail 열은 가상 통신망에서 계산한 레이어별 p95의 평균(μs)이다. D와 T는 각각 Demand와 Trace 대비 Tail의 감소율(%)이며, 양수면 Tail의 지연이 더 짧다. 각 열에는 같은 장치에서 수집한 기록을 적용했다.]
*{ranks}* 두 기록 사이에서 Tail의 통신 p95 평균이 달라진 폭은 조건별 절댓값의 평균으로 {avg_gap:.3f} μs였다. Demand 대비 감소율 차이는 {label(biggest)}에서 {changes.max():.2f}%p로 가장 컸다.
#gap
#note([이 비교로 알 수 있는 범위], [두 기록 모두 같은 요청에서 출발했다. 따라서 라우팅의 수치적 변동에 대한 민감도를 볼 수 있지만 독립 표본 수가 늘어난 것은 아니다. 각 장치에서 추론하는 데 걸린 속도를 비교하거나 CPU 기록으로 배치를 다시 최적화하지 않았다.])

"""
