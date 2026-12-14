"""Compare all deterministic output fields, excluding measured runtime only."""

import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd


def compare(a, b):
    assert json.loads((a / "split.json").read_text()) == json.loads((b / "split.json").read_text())
    for name in (
        "requests",
        "placements",
        "search",
        "layers",
        "summary",
        "seeds",
        "paired",
        "sensitivity",
        "alignment",
        "profiles",
        "robust_placements",
        "robust_search",
        "shift",
        "rr_guarded",
    ):
        frames = [pd.read_csv(folder / (name + ".csv"), dtype={"owner": str}) for folder in (a, b)]
        skip = [name for name in frames[0] if name.startswith("search_") and name.endswith("_s")]
        pd.testing.assert_frame_equal(
            *(x.drop(columns=skip) for x in frames), atol=1e-9, rtol=1e-10
        )
    with np.load(a / "windows.npz") as x, np.load(b / "windows.npz") as y:
        assert set(x.files) == set(y.files)
        for name in x.files:
            np.testing.assert_allclose(x[name], y[name], rtol=1e-10, atol=1e-9)
        print(
            "PASS: request split, 14 tables and",
            len(x.files),
            "replay arrays. Measured runtimes excluded.",
        )


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
