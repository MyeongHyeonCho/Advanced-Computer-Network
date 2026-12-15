"""Regenerate the typeset report and its vector figures from the saved experiment."""

import argparse
import os
from pathlib import Path
import json
import numpy as np
import pandas as pd
import typst
from moe.design import SCENARIOS
from report.primary_pages import layer_effects, select_case

D = Path(__file__).resolve().parent
R = D.parent / "results"
os.environ.setdefault("MPLCONFIGDIR", str(D.parent / ".work/mpl"))
import matplotlib as mpl  # noqa: E402

mpl.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Circle, FancyArrowPatch  # noqa: E402

navy, teal, red, blue, grey, pale = "#142F48", "#00766D", "#BA4726", "#375AAF", "#52687B", "#DAE4E8"
mpl.rcParams.update(
    {
        "font.family": ["DejaVu Sans", "NanumGothic"],
        "font.size": 9.2,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.edgecolor": pale,
        "axes.linewidth": 0.8,
        "axes.labelcolor": navy,
        "text.color": navy,
        "axes.unicode_minus": False,
        "xtick.color": grey,
        "ytick.color": grey,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "svg.hashsalt": "acn",
        "svg.fonttype": "path",
    }
)


def asset_dir(en):
    return D / "en" if en else D


def save(fig, name, en=False):
    svg = asset_dir(en) / f"fig/{name}.svg"
    fig.savefig(
        svg,
        format="svg",
        metadata={"Date": None},
        bbox_inches="tight",
        pad_inches=0.045,
    )
    plt.close(fig)
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n")


s, p, v, shift, rr = [
    pd.read_csv(R / (q + ".csv"))
    for q in ("summary", "paired", "sensitivity", "shift", "rr_guarded")
]
key = ["policy", "batch", "fabric"]


def scenario_label(c, en):
    policy, batch, fabric = c
    if en:
        return f"{policy.title()} · {fabric.title()} · {batch}"
    policy = "혼합" if policy == "mixed" else "분리"
    fabric = "균일" if fabric == "uniform" else "공유"
    return f"{policy} · {fabric} · {batch}"


def filter_rows(df, **kwargs):
    for k, val in kwargs.items():
        df = df[df[k] == val]
    return df


def show(x):
    return f"{x:.2f}"


def bars(en=False):
    fig, axs = plt.subplots(1, 2, figsize=(7.65, 2.65), sharey=True, gridspec_kw={"wspace": 0.30})
    for ax, ref, title in zip(
        axs,
        ["ste_demand", "ste_mean"],
        ["Tail vs. Demand", "Tail vs. Trace"]
        if en
        else ["평균 수요 배치 대비", "단계별 비용 평균 배치 대비"],
    ):
        rows = filter_rows(p, alternative="ste_tail", reference=ref).set_index(key)
        left = min(0.0, rows.lo_pct.min(), rows.improvement_pct.min())
        right = max(0.0, rows.hi_pct.max(), rows.improvement_pct.max())
        span = max(right - left, 1.0)
        # Leave room for signed point labels to the right of every interval.
        xlim = (left - span * 0.09, right + span * 0.42)
        ticks = mpl.ticker.MaxNLocator(nbins=5).tick_values(left, right if right > left else 1.0)
        ticks = ticks[(ticks >= left - 0.07 * span) & (ticks <= right + 0.08 * span)]
        ax.axvline(0, color=navy, linewidth=0.95)
        ax.axhline(3.5, color=pale, linewidth=0.8)
        for i, c in enumerate(SCENARIOS):
            r = rows.loc[c]
            x = r.improvement_pct
            color = grey if abs(x) < 1e-8 else (teal if x > 0 else red)
            ax.hlines(7 - i, r.lo_pct, r.hi_pct, color=color, linewidth=1.7)
            ax.vlines([r.lo_pct, r.hi_pct], 7 - i - 0.105, 7 - i + 0.105, color=color, linewidth=1)
            ax.plot(x, 7 - i, ("o" if c[-1] == "uniform" else "s"), ms=5.2, color=color)
            ax.text(
                xlim[1],
                7 - i,
                f"{x:+.2f}" if abs(x) >= 0.005 else "0.00",
                ha="right",
                va="center",
                color=color,
                fontsize=9.4,
                weight="bold",
            )
        ax.set_yticks(np.arange(8), [scenario_label(c, en) for c in SCENARIOS[::-1]], color=navy)
        ax.set_xlim(xlim)
        ax.set_xticks(ticks)
        ax.set_title(title + "  (%)", weight="bold", size=10.7, pad=10)
        ax.grid(axis="x", color=pale, linewidth=0.6, zorder=0)
        ax.set_axisbelow(True)
        ax.set_ylim(-0.55, 7.55)
    save(fig, "effects", en)


def topology_fig(en=False):
    fig, ax = plt.subplots(figsize=(7.5, 1.63))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 2.2)
    ax.axis("off")
    for group in [0, 1]:
        x = 0.05 if group == 0 else 6.57
        ax.add_patch(
            FancyBboxPatch(
                (x, 0.08),
                3.38,
                2.03,
                boxstyle="round,pad=0.03,rounding_size=.1",
                ec=pale,
                fc="#F1F6F8",
                lw=1,
            )
        )
        a = 0.73 if group == 0 else 9.25
        b = 2.69 if group == 0 else 7.31
        for i, y in enumerate((1.61, 0.56)):
            ax.add_patch(
                FancyArrowPatch(
                    (a, y),
                    (b, 1.09),
                    arrowstyle="<->",
                    shrinkA=17,
                    shrinkB=17,
                    mutation_scale=9,
                    color=grey,
                    lw=1.2,
                )
            )
            ax.add_patch(
                FancyBboxPatch(
                    (a - 0.46, y - 0.30),
                    0.92,
                    0.60,
                    boxstyle="round,pad=0.03,rounding_size=.08",
                    ec="none",
                    fc=navy,
                )
            )
            ax.text(
                a,
                y,
                f"R{2 * group + i}",
                ha="center",
                va="center",
                color="white",
                weight="bold",
                size=10,
            )
        ax.add_patch(Circle((b, 1.09), 0.39, color=teal))
        ax.text(
            b,
            1.09,
            ["A", "B"][group],
            ha="center",
            va="center",
            weight="bold",
            color="white",
            size=11,
        )
        ax.text((a + b) / 2, 0.24, "25 GB/s", size=8.7, ha="center", color=grey)
    for a, b, y in ((3.27, 6.73, 1.31), (6.73, 3.27, 0.87)):
        ax.add_patch(
            FancyArrowPatch((a, y), (b, y), arrowstyle="-|>", mutation_scale=13, lw=1.95, color=red)
        )
    ax.text(
        5,
        1.84,
        "Shared uplink" if en else "공유 업링크",
        ha="center",
        va="center",
        color=red,
        weight="bold",
        size=10.5,
    )
    ax.text(
        5,
        0.4,
        "12.5 GB/s per direction" if en else "방향당 12.5 GB/s",
        ha="center",
        va="center",
        size=9.5,
    )
    save(fig, "topology", en)


def layer_chart(en=False):
    delta, _ = layer_effects(D.parent)
    bottom, top = min(0.0, delta.min()), max(0.0, delta.max())
    span = max(top - bottom, 2.0)
    fig, ax = plt.subplots(figsize=(7.4, 1.94))
    ax.bar(delta.index, delta, width=0.62, color=[teal if d > 0 else red for d in delta])
    ax.axhline(0, color=navy, lw=0.85)
    for i, d in enumerate(delta):
        ax.text(
            i,
            d + span * (0.035 if d >= 0 else -0.035),
            f"{d:+.1f}" if abs(d) > 1e-7 else "0",
            va="bottom" if d >= 0 else "top",
            ha="center",
            color=navy if d >= 0 else red,
            fontsize=8.3,
            bbox=dict(facecolor="white", edgecolor="none", pad=0.45),
        )
    ax.grid(axis="y", color=pale, lw=0.7)
    ax.set_axisbelow(True)
    ax.set_ylim(bottom - 0.19 * span, top + 0.19 * span)
    ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=6))
    ax.set_xticks(range(16), [f"L{i}" for i in range(16)])
    ax.set_xlim(-0.62, 15.62)
    ax.set_ylabel("p95 reduction (%)" if en else "p95 감소율 (%)")
    save(fig, "layers", en)


def case(en=False):
    example = select_case(D.parent)
    scale = max(10, 10 * np.ceil(max(example.demand.matrix.max(), example.tail.matrix.max()) / 10))
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.25), gridspec_kw={"wspace": 0.6})
    for ax, point, label in zip(
        axes, [example.demand, example.tail], ["Demand" if en else "평균 수요", "Tail"]
    ):
        M = point.matrix
        # Keep both transfer matrices as vector cells, including at print resolution.
        edges = np.arange(5) - 0.5
        ax.pcolormesh(
            edges,
            edges,
            M,
            cmap=mpl.colors.LinearSegmentedColormap.from_list(
                "local", ["#EDF4F6", "#96C8C3", teal]
            ),
            vmin=0,
            vmax=scale,
            shading="flat",
            edgecolors="face",
            linewidth=0.2,
        )
        ax.set_xlim(-0.5, 3.5)
        ax.set_ylim(3.5, -0.5)
        for i in range(4):
            for k in range(4):
                ax.text(
                    k,
                    i,
                    "–" if i == k else str(M[i, k]),
                    color="white" if M[i, k] >= 0.68 * scale else navy,
                    ha="center",
                    va="center",
                    weight="bold",
                    size=10,
                )
        for x, y in ((1.5, -0.46), (-0.46, 1.5)):
            ax.add_patch(
                mpl.patches.Rectangle((x, y), 1.96, 1.96, fill=False, edgecolor=red, lw=1.45)
            )
        ax.set_yticks(range(4), [f"R{i}" for i in range(4)])
        ax.set_xticks(range(4), [f"R{i}" for i in range(4)])
        ax.set_ylabel("Source rank" if en else "출발")
        ax.set_xlabel("Destination rank" if en else "도착")
        ax.set_title(f"{label}    {point.time:.2f} μs", fontsize=10.4, weight="bold", pad=7)
        ax.set_aspect(0.68)
    save(fig, "case", en)


def links(en=False):
    fig, axes = plt.subplots(1, 2, figsize=(7.45, 2.35), gridspec_kw={"wspace": 0.31})
    h = filter_rows(v, policy="pinned", test_policy="pinned", batch=64, startup=2)
    for ax, ylabel, name in zip(
        axes,
        ["Mean layer p95 (μs)", "Uplink-only bottleneck (%)"]
        if en
        else ["통신 p95 평균 (μs)", "업링크 단독 병목 비율 (%)"],
        ["p95_us", "up_strict_pct"],
    ):
        for m, label, c, marker in [
            ("load", "Load", grey, "s"),
            ("ste_demand", "Demand", blue, "^"),
            ("ste_tail", "Tail", teal, "o"),
        ]:
            g = h[h.method == m].sort_values("uplink")
            ax.plot(
                range(4),
                g[name],
                color=c,
                marker=marker,
                label=label,
                lw=1.8,
                ms=5,
                markerfacecolor="white",
                markeredgewidth=1.4,
            )
        ax.set_title(ylabel, pad=8, size=10, weight="bold")
        ax.grid(axis="y", color=pale, lw=0.7)
        ax.set_xticks(range(4), ["6.25", "12.5", "25", "50"])
        ax.set_xlabel("Uplink bandwidth (GB/s)" if en else "업링크 대역폭 (GB/s)")
        ax.set_ylim((-4, 108) if name == "up_strict_pct" else (0, 1.15 * h.p95_us.max()))
    axes[0].legend(ncol=1, loc="upper right", frameon=False, fontsize=8.5)
    save(fig, "links", en)


def reversal(en=False):
    h = shift[shift.batch == 64]
    fig, ax = plt.subplots(figsize=(7.4, 2.57))
    for j, (m, label, color) in enumerate(
        [
            ("load", "Load", grey),
            ("ste_tail", "Pinned-only Tail" if en else "원래 배정 Tail", blue),
            ("symmetric", "Dual-policy Tail" if en else "두 배정 Tail", teal),
        ]
    ):
        y = h[h.method == m].set_index("test_policy").loc[["pinned", "mixed", "reverse"], "p95_us"]
        x = np.arange(3) + (j - 1) * 0.24
        ax.bar(x, y, width=0.21, color=color, label=label)
        for a, b in zip(x, y):
            ax.text(
                a,
                b + 2.2,
                f"{b:.2f}",
                ha="center",
                va="bottom",
                color=color,
                weight="bold",
                size=8.6,
            )
    ax.set_xticks(
        range(3),
        ["Pinned", "Mixed", "Reversed"] if en else ["원래 분리", "혼합으로 전환", "그룹 반전"],
    )
    ax.set_ylim(0, 1.18 * h.p95_us.max())
    ax.grid(axis="y", color=pale, lw=0.65)
    ax.set_axisbelow(True)
    ax.set_ylabel("Mean layer p95 (μs)" if en else "통신 p95 평균 (μs)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.20), frameon=False, ncol=3)
    save(fig, "shift", en)


def tables(en=False):
    d = {}

    def add(name, row):
        d.setdefault(name, []).append(row)

    for c in SCENARIOS:
        a = s.set_index(key + ["method"]).sort_index().loc[c]
        r = p[(p.alternative == "ste_tail") & (p.reference == "ste_demand")].set_index(key).loc[c]
        x = a.loc["ste_tail"]
        add(
            "main",
            [scenario_label(c, en)]
            + [
                show(a.loc[m, "p95_us"])
                for m in ["rr", "load", "ste_demand", "ste_mean", "ste_tail"]
            ]
            + [f"{r.improvement_pct:.2f}%", f"{r.lo_pct:.2f}–{r.hi_pct:.2f}"],
        )
        add(
            "aux",
            [
                scenario_label(c, en),
                str(int(x.seed)),
                show(x.mean_us),
                show(x.p50_us),
                show(x.cvar_us),
                show(x.remote_bytes / 2**30),
                show(x.busiest_KiB),
                f"{x.imbalance_p95:.3f}",
            ],
        )
        q = rr.set_index(key).loc[c]
        add(
            "swap",
            [scenario_label(c, en), show(q.p95_us)]
            + [
                show(a.loc[m, "p95_us"])
                for m in ["swap_demand", "swap_mean", "swap_tail", "ste_tail"]
            ]
            + [show(a.loc["swap_tail", "search_all_cpu_s"]), show(x.search_all_cpu_s)],
        )
    a = filter_rows(s, policy="pinned", batch=64, fabric="shared").set_index("method")
    for m, label in [
        ("load", "Load"),
        ("ste_demand", "Demand"),
        ("ste_mean", "Trace"),
        ("ste_tail", "Tail"),
    ]:
        x = a.loc[m]
        add(
            "case",
            [label]
            + [
                show(y)
                for y in (
                    x.p50_us,
                    x.mean_us,
                    x.p95_us,
                    x.step_p95_us,
                    x.remote_bytes / 2**30,
                    x.cross_KiB,
                    x.bottleneck_us,
                )
            ],
        )
    (asset_dir(en) / "tables.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")


def compile_pdf(en=False):
    if not en and json.loads((D.parent / "data/collector.json").read_text())["device"] == "cuda":
        from report.gpu import render

        (D / "main.typ").write_text(render(D.parent))
    source = asset_dir(en)
    output = D / ("ACN_MoE_Report_EN.pdf" if en else "ACN_MoE_Report_KO.pdf")
    typst.compile(str(source / "main.typ"), output=str(output), root=str(source))


def assets(en=False):
    (asset_dir(en) / "fig").mkdir(parents=True, exist_ok=True)
    for step in (bars, topology_fig, layer_chart, case, links, reversal, tables):
        step(en=en)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--english", action="store_true", help="Build the translated RTX 5090 report in English."
    )
    args = parser.parse_args()
    assets(en=args.english)
    compile_pdf(en=args.english)
