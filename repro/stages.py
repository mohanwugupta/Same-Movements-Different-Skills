"""Current training orchestration and strict CSV regression comparison."""
import sys
from pathlib import Path
from .common import ROOT, ReproductionError, read_json, run

def simulations(build):
    # Always use an empty destination: no archived CSV is accepted as a trained network.
    destination = build / "simulations"
    if destination.exists():
        raise ReproductionError(f"{destination} already exists; select a fresh BUILD to retrain from scratch.")
    destination.mkdir(parents=True)
    run([sys.executable, ROOT / "scripts/run_parameter_landscape.py", "--force_rerun",
         "--out_dir", destination / "data/simulations/parameter_sweeps"], build, "parameter-simulations")
    for dataset in read_json(ROOT / "config/study.json")["srn_datasets"]:
        run([sys.executable, "-m", "repro.train", "--input", ROOT / dataset["input"],
             "--output", destination / dataset["archive"]], build, "train-" + Path(dataset["input"]).stem)


def compare_csv(expected, actual, atol=1e-12, rtol=1e-10):
    """Compare structure and every cell; numeric tolerance never hides missing rows/NaNs."""
    import numpy as np
    import pandas as pd
    options = {"keep_default_na": False, "na_values": ["", "NA", "NaN", "nan"]}
    left, right = pd.read_csv(expected, **options), pd.read_csv(actual, **options)
    if list(left.columns) != list(right.columns) or left.shape != right.shape:
        return {"pass": False, "reason": f"schema/shape mismatch: {left.shape} vs {right.shape}"}
    mismatches = []
    for column in left:
        a, b = left[column], right[column]
        if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
            good = np.isclose(a.to_numpy(dtype=float), b.to_numpy(dtype=float),
                              atol=atol, rtol=rtol, equal_nan=True)
        else:
            good = (a.eq(b) | (a.isna() & b.isna())).to_numpy()
        if not good.all():
            mismatches.append({"column": column, "count": int((~good).sum())})
    return {"pass": not mismatches, "mismatches": mismatches, "atol": atol, "rtol": rtol}

