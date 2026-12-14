"""Typeset measurements and conclusions only from a checked CUDA run."""

import json
from pathlib import Path
import re

import numpy as np
import pandas as pd

from moe.design import pct
from report import analysis_pages, device_page, primary_pages
from scripts import compare_devices, verify_gpu


def read(root, filename):
    return json.loads((root / filename).read_text())


def row(*args):
    return "  (" + ", ".join(json.dumps(str(a), ensure_ascii=False) for a in args) + "),"


def signed(x):
    return f"{x:+.2f}".replace("-", "−")


def key_results(root):
    raw = pd.read_csv(root / "results/paired.csv")
    s = pd.read_csv(root / "results/summary.csv")
    tail = raw[raw.alternative == "ste_tail"]
    d = tail[tail.reference == "ste_demand"]
    t = tail[tail.reference == "ste_mean"]
    if len(t) != 8 or len(d) != 8:
        raise ValueError("Missing headline comparisons")
    winners = [
        int(((t.fabric == net) & (t.improvement_pct > 1e-8)).sum()) for net in ("uniform", "shared")
    ]
    best = d.loc[d.improvement_pct.idxmax()]
    scene = ("혼합" if best.policy == "mixed" else "분리") + " 배정, "
    scene += ("균일망" if best.fabric == "uniform" else "공유망") + f", B={best.batch}"
    case = (
        s[(s.policy == best.policy) & (s.fabric == best.fabric) & (s.batch == best.batch)]
        .set_index("method")
        .p95_us
    )
    mind, maxd = d.improvement_pct.min(), d.improvement_pct.max()
    count = int((d.improvement_pct > 1e-8).sum())
    range_text = (
        f"{mind:.2f}–{maxd:.2f}%" if mind > 0 else f"{signed(mind)}%에서 {signed(maxd)}% 사이"
    )
    count_text = "8개 조건 모두" if count == 8 else f"8개 조건 중 {count}개"
    abstract = (
        "RTX 5090 한 장에서 요청 512건의 디코드 토큰 32,768개를 수집했다. 요청 배정과 활성 요청 수, 망 구조를 바꿔 "
        "가상 랭크 4개의 통신을 비교했다. 단계별 비용 중 상위 5%의 평균을 줄인 *Tail*은 "
        f"평균 수요를 최적화한 *Demand*보다 *{count_text}에서 레이어별 통신 p95의 평균이 낮았다.* "
        f"조건별 감소율은 {range_text}였다."
    )
    example = (
        f"감소율이 가장 큰 조건은 {scene}이었다. 이때 Demand는 {case.ste_demand:.2f} μs, "
        f"Tail은 {case.ste_tail:.2f} μs였다. 레이어 16개를 따로 보면 Tail의 지연이 더 낮은 곳은 "
        f"{int(best.wins)}개, 같은 곳은 {int(best.ties)}개, 더 높은 곳은 {int(best.losses)}개였다."
    )
    positive = t[t.lo_pct > 1e-8]
    choice = (
        f"단계별 비용의 평균을 줄인 Trace와 비교하면 Tail의 p95가 더 낮은 조건은 "
        f"균일망에서 {winners[0]}개, 공유망에서 {winners[1]}개였다. "
    )
    if len(positive) == 1:
        only = positive.iloc[0]
        name = ("혼합" if only.policy == "mixed" else "분리") + "·"
        name += ("균일" if only.fabric == "uniform" else "공유") + f"·{only.batch}"
        choice += (
            f"Trace 대비 감소율의 95% 재표집 구간이 모두 양수인 경우는 {name}뿐이었다"
            f"({only.lo_pct:.2f}–{only.hi_pct:.2f}%)."
        )
    else:
        choice += f"Trace 대비 감소율의 95% 재표집 구간이 모두 양수인 경우는 {len(positive)}개였다."
    ending = f"단계별 비용의 평균을 줄인 Trace와 비교하면 Tail이 앞선 조건은 {sum(winners)}개였다."
    if winners == [0, 4] and (t[t.fabric == "uniform"].improvement_pct < -1e-8).all():
        ending = "Trace와 Tail 중에서는 균일망 네 조건 모두 Trace가, 공유망 네 조건 모두 Tail이 더 빨랐다."
    return dict(
        ABSTRACT=abstract,
        EXAMPLE=example,
        CHOICE=choice,
        CONCLUSION=f"Tail은 Demand와 비교한 {count_text}에서 더 낮은 통신 p95를 보였다. " + ending,
    )


def measurements(meta, pilot, check, devices):
    batch = meta["batch"]
    gpu = meta["gpu"]
    board = gpu["name"]
    cross = check["batch8_vs_main_first8"]
    mismatch = cross["router_count"] - cross["unordered_top8_matches"]
    probe = (
        f"파일럿과 본 실험에서 첫 8건의 두 단계와 16개 레이어를 비교하면 "
        f"256번 중 {mismatch}번은 선택된 expert 집합이 달랐다."
    )
    intro = (
        f"{board} 한 장에서 OLMoE의 전체 가중치 약 69.2억 개를 BF16으로 적재했다. "
        f"8건 파일럿의 최대 할당량은 {pilot['peak_allocated_MiB'] / 1024:.2f} GiB였다. "
        f"본 실험에서는 수집 배치 크기를 {batch}로 설정했다."
    )
    ds = np.array([sec for b in meta["batches"] for sec in b["decode_s"]])
    ps = sum(b["prefill_s"] for b in meta["batches"])
    phases = []
    for label, field, desc, elapsed in (
        ("모델 적재", "load_", "읽기와 GPU 전송", meta["load_s"]),
        ("프리필", "prefill_", "요청별 24토큰", ps),
        ("디코드", "decode_", "요청별 64단계", ds.sum()),
        ("수집 전체", "", "기록 저장 포함", meta["elapsed_s"]),
    ):
        phases.append(
            row(
                label,
                desc,
                f"{elapsed:.2f} s",
                *(
                    f"{meta[field + 'peak_' + k + '_MiB'] / 1024:.2f} GiB"
                    for k in ("allocated", "reserved")
                ),
            )
        )
    decode = (
        f"디코드 {ds.size:,}회의 배치당 시간 중앙값은 {1000 * np.median(ds):.2f} ms, "
        f"p95는 {1000 * pct(ds):.2f} ms였다. 디코드 구간의 수집 속도는 "
        f"초당 {32768 / ds.sum():,.1f}토큰이다. 이 시간에는 경로 추출과 단계별 동기화가 포함된다. "
        "수집 전체에는 아래의 expert 측정과 결과 압축도 포함된다."
    )
    samples = meta["expert_L8_E0_cuda_event_us"]
    experts = []
    for size in ("2", "8", "64"):
        event = np.array(samples[size])
        host = np.array(meta["expert_L8_E0_us"][size])
        experts.append(
            row(
                size,
                *(
                    f"{x:.2f}"
                    for x in (
                        np.median(event),
                        pct(event),
                        np.median(event) / int(size),
                        np.median(host),
                        pct(host),
                    )
                ),
            )
        )
    factor = np.median(samples["64"]) / np.median(samples["2"])
    note = (
        f"입력 행 수가 2에서 64로 32배가 될 때 이벤트 중앙값은 {factor:.2f}배였다. "
        "연속 호출 사이의 대기까지 포함하므로 커널 한 개의 실행 시간으로 해석할 수 없다. "
        "이 측정치는 통신 지연에 더하지 않았다."
    )
    o = devices["overall"]

    def match(which):
        z = o[which]
        return (
            f"{100 * z['set_matches'] / z['router_count']:.2f}%"
            if z["router_count"]
            else "대상 없음"
        )

    cpu_batch = devices["reference"]["batch"]
    comparison = (
        f"같은 입력을 사용한 Ryzen 9 9900X의 BF16 기록(배치 {cpu_batch})과 비교했다. "
        f"첫 생성 토큰은 512건 중 {o['first_token_matches']}건, 64개 토큰 전체는 {o['exact_requests']}건에서 일치했다. "
        f"두 장치가 같은 expert 8개를 고른 비율은 전체 524,288곳에서 {match('all_steps')}, "
        f"생성 이력이 같은 {o['same_prefix']['router_count']:,}곳에서 {match('same_prefix')}였다."
    )
    return dict(
        EOS=str(meta["requests_with_eos"]),
        BATCH=str(batch),
        PILOT=probe,
        GPUINTRO=intro,
        PHASES="\n".join(phases),
        DECODE=decode,
        EXPERTS="\n".join(experts),
        EXPERT_NOTE=note,
        COMPARE=comparison,
    )


def conclusion(root, meta, audit):
    summary = pd.read_csv(root / "results/summary.csv")
    point = summary.query(
        "method=='ste_tail' and policy=='pinned' and batch==64 and fabric=='uniform'"
    ).iloc[0]
    shift = pd.read_csv(root / "results/shift.csv").query("batch==64 and method=='ste_tail'")
    shift = shift.set_index("test_policy").p95_us
    placement = audit["layer_placements"]
    bad = audit["rr_guard_failures"]
    joint = pd.read_csv(root / "results/shift.csv").query("batch==64 and method=='symmetric'")
    joint = joint.set_index("test_policy").p95_us
    decision = (
        f"공유망에서 64개 요청의 출발 그룹을 뒤집으면 분리 배정에 맞춰 둔 Tail의 p95는 "
        f"{shift.pinned:.2f} μs에서 {shift.reverse:.2f} μs로 바뀌었다. "
        f"두 배정을 함께 고려하면 각각 {joint.pinned:.2f} μs와 {joint.reverse:.2f} μs였다. "
        "배치를 결정할 때는 어떤 요청이 어느 그룹에서 출발할지, 자주 쓰는 조건과 최악의 조건 중 "
        "어느 쪽의 지연을 줄일지 먼저 정해야 한다."
    )
    guards = (
        f"{placement:,}개 레이어 배치에서 소유권과 슬롯 수를 확인했다. "
        f"탐색 부하 한도를 넘은 {bad}개는 모두 원형 RR이었다."
    )
    err = audit["max_abs_dispatch_error_us"]
    error_text = "0"
    if err > 0:
        base, power = f"{err:.2e}".split("e")
        power = str(int(power)).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))
        error_text = base + " × 10" + power
    check = (
        f"별도 NumPy 모델로 {audit['test_layer_windows']:,}개 평가 윈도우를 재계산했다. "
        f"C++ 재생기와 편도 시간의 최대 절대 오차는 약 {error_text} μs였다."
    )
    limits = (
        "무손실·고정 경로를 가정하고 패킷 큐, 전송 프로토콜, ECN·PFC, 계산과 통신의 중첩을 생략했다. "
        f"균일망의 분리·64 Tail에서는 {point.gap_pct:.2f}%의 윈도우가 시작 비용을 제외해도 링크 하한을 초과했다. "
        f"전체 평균 초과분은 {point.gap_us:.3f} μs였다. 물리망으로 일반화하려면 실제 링크 속도와 "
        "시작 비용을 측정하고 더 많은 독립 요청 묶음으로 재검증해야 한다."
    )
    env = (
        f"Python {meta['python']}, PyTorch {meta['torch']}, Transformers {meta['transformers']}, "
        f"NumPy {meta['numpy']}, SciPy 1.15.3을 사용했다. 저장한 경로로 모의실험을 재현할 때는 "
        "모델 가중치와 GPU가 필요 없다. 환경 설치 후 bash scripts/reproduce.sh로 평가를 다시 실행한다."
    )
    return dict(DECISION=decision, GUARDS=guards, AUDIT=check, LIMITS=limits, ENV=env)


def typeset(root, fields):
    template = (root / "report/gpu.typ.in").read_text()
    fields.update(PRIMARY=primary_pages.render(root), ANALYSIS=analysis_pages.render(root))
    return re.sub(r"@@([A-Z_]+)@@", lambda m: fields[m.group(1)], template)


def render(root: Path):
    verify_gpu.verify(root, require_5090=True)
    meta = read(root, "data/collector.json")
    pilot = read(root, "data/pilot/collector.json")
    check = read(root, "results/route_check.json")
    devices = read(root, "results/devices.json")
    audit = read(root, "results/audit.json")
    if devices != compare_devices.compare(root):
        raise ValueError("Device comparisons do not match archived traces")
    if (
        audit["status"] != "pass"
        or audit["guard_failures_except_rr"] != 0
        or audit["trace_assignments"] != meta["assignments"]
        or audit["selected_mappings"] != 68
        or audit["test_layer_windows"] != 696320
    ):
        raise ValueError("Incomplete audit")
    log = (root / "results/reproduction.log").read_text()
    if (
        "PASS: request split, 14 tables and 68 replay arrays." not in log
        or "PASS: fixed-placement device replay, 48 measurements" not in log
    ):
        raise ValueError("Reproduction must pass before releasing results")
    with np.load(root / "data/trace.npz") as archive:
        if not all(
            len(np.unique(layer)) == 64 for layer in archive["experts"].transpose(2, 0, 1, 3)
        ):
            raise ValueError("Not all experts have observations")
    fields = (
        key_results(root)
        | measurements(meta, pilot, check, devices)
        | conclusion(root, meta, audit)
    )
    fields["DEVICE"] = device_page.render(root, devices, row)
    return typeset(root, fields)
