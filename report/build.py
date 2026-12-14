"""Regenerate the typeset report and its vector figures from the saved experiment."""

import os
from pathlib import Path
import json
import numpy as np
import pandas as pd
import typst
from moe.design import SCENARIOS, partition, pct, trace, windows
from moe.network import traffic, topology, replay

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


def save(fig, name):
    fig.savefig(
        D / f"fig/{name}.svg",
        format="svg",
        metadata={"Date": None},
        bbox_inches="tight",
        pad_inches=0.045,
    )
    plt.close(fig)
    svg = D / f"fig/{name}.svg"
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n")


s, p, layer_data, v, shift, rr = [
    pd.read_csv(R / (q + ".csv"))
    for q in ("summary", "paired", "layers", "sensitivity", "shift", "rr_guarded")
]
key = ["policy", "batch", "fabric"]
labels = {
    c: ("혼합" if c[0] == "mixed" else "분리")
    + " · "
    + ("균일" if c[2] == "uniform" else "공유")
    + f" · {c[1]}"
    for c in SCENARIOS
}


def filter_rows(df, **kwargs):
    for k, val in kwargs.items():
        df = df[df[k] == val]
    return df


def show(x):
    return f"{x:.2f}"


def bars():
    fig, axs = plt.subplots(1, 2, figsize=(7.65, 2.65), sharey=True, gridspec_kw={"wspace": 0.30})
    for ax, ref, title, xlim, ticks in zip(
        axs,
        ["ste_demand", "ste_mean"],
        ["평균 수요 배치 대비", "단계별 비용 평균 배치 대비"],
        [(-0.4, 5.7), (-3.12, 3.7)],
        [[0, 1, 2, 3, 4], [-3, -2, -1, 0, 1, 2]],
    ):
        rows = filter_rows(p, alternative="ste_tail", reference=ref).set_index(key)
        ax.axvline(0, color=navy, linewidth=0.95)
        ax.axhline(3.5, color=pale, linewidth=0.8)
        for i, c in enumerate(SCENARIOS):
            r = rows.loc[c]
            x = r.improvement_pct
            color = teal if x > 0 else red
            ax.hlines(7 - i, r.lo_pct, r.hi_pct, color=color, linewidth=1.7)
            ax.vlines([r.lo_pct, r.hi_pct], 7 - i - 0.105, 7 - i + 0.105, color=color, linewidth=1)
            ax.plot(x, 7 - i, ("o" if c[-1] == "uniform" else "s"), ms=5.2, color=color)
            ax.text(
                xlim[1],
                7 - i,
                f"{x:+.2f}",
                ha="right",
                va="center",
                color=color,
                fontsize=9.4,
                weight="bold",
            )
        ax.set_yticks(np.arange(8), [labels[c] for c in SCENARIOS[::-1]], color=navy)
        ax.set_xlim(xlim)
        ax.set_xticks(ticks)
        ax.set_title(title + "  (%)", weight="bold", size=10.7, pad=10)
        ax.grid(axis="x", color=pale, linewidth=0.6, zorder=0)
        ax.set_axisbelow(True)
        ax.set_ylim(-0.55, 7.55)
    save(fig, "effects")


def topology_fig():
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
    ax.text(5, 1.84, "공유 업링크", ha="center", va="center", color=red, weight="bold", size=10.5)
    ax.text(5, 0.4, "방향당 12.5 GB/s", ha="center", va="center", size=9.5)
    save(fig, "topology")


def layer_chart():
    df = filter_rows(layer_data, policy="pinned", batch=64, fabric="shared").pivot(
        index="layer", columns="method", values="p95_us"
    )
    delta = 100 * (1 - df.ste_tail / df.ste_demand)
    fig, ax = plt.subplots(figsize=(7.4, 1.94))
    ax.bar(delta.index, delta, width=0.62, color=[teal if d > 0 else red for d in delta])
    ax.axhline(0, color=navy, lw=0.85)
    for i, d in enumerate(delta):
        ax.text(
            i,
            d + (0.64 if d >= 0 else -0.75),
            f"{d:+.1f}" if abs(d) > 1e-7 else "0",
            va="bottom" if d >= 0 else "top",
            ha="center",
            color=navy if d >= 0 else red,
            fontsize=8.3,
        )
    ax.grid(axis="y", color=pale, lw=0.7)
    ax.set_axisbelow(True)
    ax.set_ylim(-10.7, 16.3)
    ax.set_yticks([-10, -5, 0, 5, 10, 15])
    ax.set_xticks(range(16), [f"L{i}" for i in range(16)])
    ax.set_xlim(-0.62, 15.62)
    ax.set_ylabel("p95 감소율 (%)")
    save(fig, "layers")


def case():
    n = windows(trace(), partition()["test"], "pinned", 64)[7]
    f = pd.read_csv(R / "search.csv", dtype={"owner": str})
    f = filter_rows(f, policy="pinned", batch=64, fabric="shared", layer=7, selected=True)
    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.25), gridspec_kw={"wspace": 0.6})
    topo = topology("shared")
    for ax, meth, label in zip(axes, ["ste_demand", "ste_tail"], ["평균 수요", "Tail"]):
        owner = np.array(list(map(int, f[f.method == meth].owner.iloc[0])))
        pairs = traffic(n, owner)
        t = sum(replay(pairs, topo))
        if meth == "ste_demand":
            j = np.flatnonzero(np.isclose(t, pct(t)))[0]
            assert j == 22
        M = pairs[j]
        ax.imshow(
            M,
            cmap=mpl.colors.LinearSegmentedColormap.from_list(
                "local", ["#EDF4F6", "#96C8C3", teal]
            ),
            vmin=0,
            vmax=60,
        )
        for i in range(4):
            for k in range(4):
                ax.text(
                    k,
                    i,
                    "–" if i == k else str(M[i, k]),
                    color="white" if M[i, k] >= 41 else navy,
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
        ax.set_ylabel("출발")
        ax.set_xlabel("도착")
        ax.set_title(f"{label}    {t[j]:.2f} μs", fontsize=10.4, weight="bold", pad=7)
        ax.set_aspect(0.68)
    save(fig, "case")


def links():
    fig, axes = plt.subplots(1, 2, figsize=(7.45, 2.35), gridspec_kw={"wspace": 0.31})
    h = filter_rows(v, policy="pinned", test_policy="pinned", batch=64, startup=2)
    for ax, ylabel, name in zip(
        axes, ["통신 p95 평균 (μs)", "업링크 단독 병목 비율 (%)"], ["p95_us", "up_strict_pct"]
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
        ax.set_xlabel("업링크 대역폭 (GB/s)")
        ax.set_ylim((-4, 108) if name == "up_strict_pct" else (0, 205))
    axes[0].legend(ncol=1, loc="upper right", frameon=False, fontsize=8.5)
    save(fig, "links")


def reversal():
    h = shift[shift.batch == 64]
    fig, ax = plt.subplots(figsize=(7.4, 2.57))
    for j, (m, label, color) in enumerate(
        [
            ("load", "Load", grey),
            ("ste_tail", "원래 배정 Tail", blue),
            ("symmetric", "두 배정 Tail", teal),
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
    ax.set_xticks(range(3), ["원래 분리", "혼합으로 전환", "그룹 반전"])
    ax.set_ylim(0, 145)
    ax.grid(axis="y", color=pale, lw=0.65)
    ax.set_axisbelow(True)
    ax.set_ylabel("통신 p95 평균 (μs)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.20), frameon=False, ncol=3)
    save(fig, "shift")


def tables():
    d = {}

    def add(name, row):
        d.setdefault(name, []).append(row)

    for c in SCENARIOS:
        a = s.set_index(key + ["method"]).sort_index().loc[c]
        r = p[(p.alternative == "ste_tail") & (p.reference == "ste_demand")].set_index(key).loc[c]
        x = a.loc["ste_tail"]
        add(
            "main",
            [labels[c]]
            + [
                show(a.loc[m, "p95_us"])
                for m in ["rr", "load", "ste_demand", "ste_mean", "ste_tail"]
            ]
            + [f"{r.improvement_pct:.2f}%", f"{r.lo_pct:.2f}–{r.hi_pct:.2f}"],
        )
        add(
            "aux",
            [
                labels[c],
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
            [labels[c], show(q.p95_us)]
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
    (D / "tables.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")


def compile_pdf():
    typst.compile(str(D / "main.typ"), output=str(D / "ACN_MoE_Report_KO.pdf"), root=str(D))


if __name__ == "__main__":
    (D / "fig").mkdir(exist_ok=True)
    for step in (bars, topology_fig, layer_chart, case, links, reversal, tables, compile_pdf):
        step()
