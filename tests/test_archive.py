"""Regression checks for the evidence used in the release PDF."""

import json
from pathlib import Path

import pandas as pd
import pytest

from report.gpu import key_results, render
from report.primary_pages import select_case
from scripts.verify_gpu import verify

ROOT = Path(__file__).resolve().parents[1]


def test_device_evidence():
    meta = json.loads((ROOT / "data/collector.json").read_text())
    if meta["device"] == "cpu":
        with pytest.raises(ValueError, match="expected 'cuda'"):
            render(ROOT)
    else:
        outcome = verify(ROOT, require_5090=True)
        assert outcome["main_trace_sha256"] == meta["trace_sha256"]
        assert outcome["main_assignments"] == 4194304
        assert outcome["main_router_checks"] == 524288
        assert outcome["replay_steps_per_request"] == 64


def test_headline_and_case_from_tables():
    summary = pd.read_csv(ROOT / "results/summary.csv")
    table = summary.pivot(index=["policy", "batch", "fabric"], columns="method", values="p95_us")
    title = key_results(ROOT)
    best = (table.ste_tail / table.ste_demand).idxmin()
    assert f"{table.ste_demand.loc[best]:.2f} μs" in title["EXAMPLE"]
    assert f"{table.ste_tail.loc[best]:.2f} μs" in title["EXAMPLE"]
    case = select_case(ROOT)
    assert case.layer == case.reductions.idxmax()
    assert case.windows == 256 and case.assignments == 512
    assert case.demand.time == pytest.approx(case.demand.p95)
    for obs in (case.demand, case.tail):
        assert obs.time >= obs.lower - 1e-8
        assert obs.matrix.trace() == 0
