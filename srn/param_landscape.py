"""
srn.param_landscape
====================
Weight/context-scale parameter landscape and learning-rate/hidden-size sweeps.

Establishes where context-dependent "splitting" emerges in the SRN's
hyper-parameter space, **before** the discrete 2×2 (Rich / Poor / Lazy+RichCtx /
Rich+LazyCtx) manipulation used for the main white-box analyses.

Design (see PRD: SRN Weight-Scale × Context-Scale Parameter Sweeps)
--------------------------------------------------------------------
1. Weight-scale sweep   — vary ``init_scale`` while holding the context-input
                           columns at the STRONG context scale.
2. Context-scale sweep  — vary ``context_init_scale`` while holding
                           ``init_scale`` at the HIGH weight scale.
3. Joint sweep          — cross both parameters on a 2-D grid.
4. Learning-rate sweep  — vary Adam learning rate in Rich/Poor networks.
5. Hidden-size sweep    — vary hidden dimension in Rich/Poor networks.

All five sweeps reuse ``srn.sweeps._sweep_run_one`` — the exact training loop
and transition-cost calculation (``metrics.compute_transition_cost``) used by
every other sweep and by the main 2×2 pipeline.  No sweep-specific
reimplementation of transition cost exists anywhere in this module.

Context labels are always **"Context A"** / **"Context B"** — no Maze/Melody
terminology is introduced here, regardless of what terminology a downstream
empirical dataset happens to use.

Public API
----------
audit_report()                 — Markdown summary of what pre-existed vs. was newly run
run_weight_scale_sweep()        — 1-D sweep, context held at STRONG
run_context_scale_sweep()       — 1-D sweep, weight held at HIGH
run_joint_scale_sweep()         — 2-D grid sweep
run_learning_rate_sweep()       — learning rate × Rich/Poor × seeds
run_hidden_size_sweep()         — hidden size × Rich/Poor × seeds
plot_learning_rate_size_sweeps()
run_robustness_parameter_sweeps() — just learning-rate and hidden-size sweeps
plot_weight_scale_sweep()
plot_context_scale_sweep()
plot_joint_heatmap()
plot_transition_vs_separation()
run_all_parameter_sweeps()      — orchestrates everything, idempotent (skips
                                   re-simulation if CSVs already exist)
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import torch

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from scipy import stats as _stats

from .config import (
    ModelConfig, VOCAB_SIZE, FIXED_SEQUENCE,
    RICH_CONFIG, POOR_CONFIG, LAZY_RICH_CTX_CONFIG, RICH_LAZY_CTX_CONFIG,
)
from .sweeps import _sweep_run_one, _BLOCK_SIZE, _MAX_EPOCHS


# =============================================================================
# Reference values — derived directly from the existing 2×2 configs so the
# sweeps always stay in sync with whatever the main analysis actually uses.
# =============================================================================

LOW_WEIGHT     = POOR_CONFIG.init_scale               # 0.02
HIGH_WEIGHT    = RICH_CONFIG.init_scale                # 2.0
WEAK_CONTEXT   = POOR_CONFIG.init_scale                # 0.02  (Poor: context == weight scale)
STRONG_CONTEXT = LAZY_RICH_CTX_CONFIG.context_init_scale  # 2.0

#: The four (weight_scale, context_scale, label) points used in the main 2×2.
TWO_BY_TWO_POINTS: List[Tuple[float, float, str]] = [
    (LOW_WEIGHT,  WEAK_CONTEXT,   "Poor"),
    (HIGH_WEIGHT, STRONG_CONTEXT, "Rich"),
    (LOW_WEIGHT,  STRONG_CONTEXT, "Lazy+RichCtx"),
    (HIGH_WEIGHT, WEAK_CONTEXT,   "Rich+LazyCtx"),
]

#: Generic two-context encoding — "Context A" / "Context B", never Maze/Melody.
CONTEXT_A_B_ENCODINGS: Dict[str, torch.Tensor] = {
    "Context A": torch.tensor([1.0, 0.0]),
    "Context B": torch.tensor([0.0, 1.0]),
}

# Default sweep grids
_DEFAULT_WEIGHT_VALUES  = np.logspace(np.log10(0.01), np.log10(4.0), num=30).tolist()
_DEFAULT_CONTEXT_VALUES = np.logspace(np.log10(0.005), np.log10(8.0), num=30).tolist()
_DEFAULT_N_SEEDS_1D     = 5
_DEFAULT_JOINT_N        = 15
_DEFAULT_N_SEEDS_JOINT  = 2
_DEFAULT_LEARNING_RATES = np.logspace(-4, -1, num=30).tolist()
_DEFAULT_HIDDEN_SIZES = sorted(set(
    int(round(v)) for v in np.logspace(np.log10(2), np.log10(64), num=20)
))
_ROBUSTNESS_SWEEP_VERSION = 1

# Learning-failure flag threshold — final loss above this (near chance, log4≈1.39)
# indicates the network did not learn the sequence at all.
_FAILURE_LOSS_THRESHOLD = 1.2


# =============================================================================
# Phase 0 — audit
# =============================================================================

def audit_report(output_dir: Path) -> str:
    """Inspect ``output_dir`` for pre-existing sweep CSVs and return a Markdown
    audit table.  Does not run any simulations."""
    checks = {
        "Weight-scale sweep":  output_dir / "weight_scale_sweep.csv",
        "Context-scale sweep": output_dir / "context_scale_sweep.csv",
        "Joint sweep":         output_dir / "joint_scale_context_sweep.csv",
        "Learning-rate sweep": output_dir / "learning_rate_sweep.csv",
        "Hidden-size sweep":   output_dir / "hidden_size_sweep.csv",
    }

    lines = [
        "# Parameter-Landscape Sweep Audit",
        "",
        f"Generated by `srn.param_landscape.audit_report()`.",
        "",
        "## Reference values (derived from the existing 2×2 configs)",
        "",
        f"- Low weight scale     (`init_scale`)          : **{LOW_WEIGHT}**   (Poor)",
        f"- High weight scale    (`init_scale`)          : **{HIGH_WEIGHT}**  (Rich)",
        f"- Weak context scale   (`context_init_scale`)  : **{WEAK_CONTEXT}** (Poor / Rich+LazyCtx)",
        f"- Strong context scale (`context_init_scale`)  : **{STRONG_CONTEXT}** (Rich / Lazy+RichCtx)",
        "",
        "## Existing raw data / plotting code",
        "",
        "| Analysis | Existing raw data? | Existing plotting code? | Needs rerun? |",
        "| --- | ---: | ---: | ---: |",
    ]

    prior_notes = {
        "Weight-scale sweep":
            "Partial — `init_scale_sweep.csv` exists (from `srn.sweeps.run_init_scale_sweep`) "
            "but does NOT hold context scale at STRONG; it varies both together "
            "(`context_init_scale=None` → context columns track `init_scale`). "
            "Does not satisfy this PRD's design. Rerun required.",
        "Context-scale sweep":
            "None. No prior sweep varies `context_init_scale` independently of `init_scale`. "
            "Rerun required.",
        "Joint sweep":
            "Partial — `scale_lr_sweep.csv` exists but crosses `init_scale` × `learning_rate`, "
            "NOT `init_scale` × `context_init_scale`. Does not satisfy this PRD. Rerun required.",
    }

    for name, path in checks.items():
        exists = path.exists()
        legacy = (exists and name in {"Learning-rate sweep", "Hidden-size sweep"}
                  and not {"seed", "sweep_version"}.issubset(pd.read_csv(path, nrows=0).columns))
        data_status = "Legacy per-epoch CSV" if legacy else "Yes" if exists else "No"
        if legacy:
            rerun_status = "Yes — archive legacy data first"
        elif exists and name in {"Learning-rate sweep", "Hidden-size sweep"}:
            rerun_status = "Validate cache settings"
        else:
            rerun_status = "No — reusing existing file" if exists else "Yes"
        lines.append(
            f"| {name} | {data_status} | Yes | {rerun_status} |"
        )

    lines += [
        "",
        "## Notes",
        "",
        "- Transition cost is computed via the **same shared function** "
        "(`srn.metrics.compute_transition_cost`) used by the main 2×2 pipeline and every "
        "other parameter sweep — no sweep-specific redefinition exists.",
        "- Training endpoint: sweeps use a **fixed 500-epoch** budget in alternating "
        "10-epoch Context-A/Context-B blocks (`srn.sweeps._BLOCK_SIZE=10`, "
        "`_MAX_EPOCHS=500`). The main 2×2 pipeline trains to a **human-matched** "
        "participant-timeline endpoint before continuing to asymptote — these are "
        "*not* the same endpoint. This sweep module keeps the existing fixed-epoch "
        "sweep convention for consistency across all five sweeps "
        "(all five must share one endpoint definition to be comparable to each "
        "other); flagged here rather than silently reconciled.",
        "- Networks with final loss above "
        f"{_FAILURE_LOSS_THRESHOLD} (≈ chance level, log 4 ≈ 1.39) are flagged as "
        "`learning_failure=True` in all sweep CSVs and excluded from the "
        "\"splitting\" interpretation.",
        "- Context labels are always **Context A** / **Context B** in this module.",
    ]

    report = "\n".join(lines)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "audit.md").write_text(report)
    return report


# =============================================================================
# Shared single-run helper
# =============================================================================

def _run_single_point(
    weight_scale:  float,
    context_scale: float,
    seed:          int,
    context_encodings: Dict[str, torch.Tensor],
    fixed_sequence:    List[int],
    vocab_size:        int,
    hidden_dim:        int,
    learning_rate:     float,
    context_alpha:     float = 1.0,
    sigma:             float = 0.7,
) -> Dict:
    """Train one network at a given (weight_scale, context_scale) point and
    return a flat summary row (final performance + transition cost + geometry).

    Uses ``_sweep_run_one`` — the exact same training loop / transition-cost
    machinery as every other sweep.
    """
    torch.manual_seed(seed)
    cfg = ModelConfig(
        name=f"w{weight_scale:.4f}_c{context_scale:.4f}_s{seed}",
        hidden_dim=hidden_dim,
        init_scale=float(weight_scale),
        context_init_scale=float(context_scale),
        learning_rate=learning_rate,
        context_alpha=context_alpha,
        sigma=sigma,
    )
    rows = _sweep_run_one(cfg, context_encodings, fixed_sequence, vocab_size)
    if not rows:
        return {}

    last = rows[-1]
    # Mean centroid separation across block-end geometry snapshots (secondary outcome)
    centroid_vals = [
        r["centroid_ctx_distance"] for r in rows
        if not np.isnan(r.get("centroid_ctx_distance", np.nan))
    ]
    ctx_weight_ratio_vals = [
        r["weight_ratio_cx_in"] for r in rows
        if not np.isnan(r.get("weight_ratio_cx_in", np.nan))
    ]

    final_loss = last["loss"]
    final_acc  = last["accuracy"]

    return {
        "weight_scale":            weight_scale,
        "context_scale":           context_scale,
        "seed":                    seed,
        "final_loss":              final_loss,
        "final_accuracy":          final_acc,
        "learning_failure":        bool(final_loss > _FAILURE_LOSS_THRESHOLD),
        "tc_loss_mean_switch":     last.get("tc_loss_mean_switch", np.nan),
        "tc_accuracy_mean_switch": last.get("tc_accuracy_mean_switch", np.nan),
        "centroid_ctx_distance":   float(np.mean(centroid_vals)) if centroid_vals else np.nan,
        "weight_ratio_cx_in":      float(np.mean(ctx_weight_ratio_vals)) if ctx_weight_ratio_vals else np.nan,
    }


# =============================================================================
# Analysis 1 — Weight-scale sweep (context held STRONG)
# =============================================================================

def run_weight_scale_sweep(
    output_dir:        Path,
    weight_values:      Optional[List[float]] = None,
    n_seeds:            int = _DEFAULT_N_SEEDS_1D,
    context_encodings:  Optional[Dict[str, torch.Tensor]] = None,
    fixed_sequence:     List[int] = FIXED_SEQUENCE,
    vocab_size:         int = VOCAB_SIZE,
    hidden_dim:         int = RICH_CONFIG.hidden_dim,
    learning_rate:      float = RICH_CONFIG.learning_rate,
    force_rerun:        bool = False,
) -> pd.DataFrame:
    """Vary ``init_scale`` (weight scale) while holding the context-input
    columns at ``STRONG_CONTEXT``.  Isolates whether network flexibility alone
    determines splitting, given a strong context signal.
    """
    out_csv = output_dir / "weight_scale_sweep.csv"
    if out_csv.exists() and not force_rerun:
        return pd.read_csv(out_csv)

    if weight_values is None:
        weight_values = _DEFAULT_WEIGHT_VALUES
    if context_encodings is None:
        context_encodings = CONTEXT_A_B_ENCODINGS

    rows: List[Dict] = []
    total = len(weight_values) * n_seeds
    done = 0
    for w in weight_values:
        for seed in range(n_seeds):
            done += 1
            print(f"      [weight_scale_sweep] {done}/{total}  "
                  f"weight_scale={w:.4f}  context_scale={STRONG_CONTEXT:.4f}  seed={seed}")
            row = _run_single_point(
                w, STRONG_CONTEXT, seed, context_encodings,
                fixed_sequence, vocab_size, hidden_dim, learning_rate,
            )
            if row:
                rows.append(row)

    df = pd.DataFrame(rows)
    output_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv, index=False)
    return df


# =============================================================================
# Analysis 2 — Context-scale sweep (weight held HIGH, and — for comparison —
# also held LOW so Rich- and Poor-weight conditions can be plotted together)
# =============================================================================

def _slug(text: str) -> str:
    return text.lower().replace(" ", "_").replace("(", "").replace(")", "")


def run_context_scale_sweep(
    output_dir:        Path,
    context_values:     Optional[List[float]] = None,
    n_seeds:            int = _DEFAULT_N_SEEDS_1D,
    weight_scale:       float = HIGH_WEIGHT,
    weight_label:       str = "Rich (High Weight)",
    context_encodings:  Optional[Dict[str, torch.Tensor]] = None,
    fixed_sequence:     List[int] = FIXED_SEQUENCE,
    vocab_size:         int = VOCAB_SIZE,
    hidden_dim:         int = RICH_CONFIG.hidden_dim,
    learning_rate:      float = RICH_CONFIG.learning_rate,
    force_rerun:        bool = False,
    filename:           Optional[str] = None,
) -> pd.DataFrame:
    """Vary ``context_init_scale`` while holding ``init_scale`` fixed at
    ``weight_scale`` (default ``HIGH_WEIGHT``).

    Range extends below WEAK_CONTEXT and above STRONG_CONTEXT to reveal
    saturation, spans both 2×2 context values.  Each row is tagged with a
    ``weight_condition`` label so runs at different weight scales can be
    combined and plotted together (see ``run_context_scale_sweep_both``).
    """
    out_csv = output_dir / (filename or f"context_scale_sweep_{_slug(weight_label)}.csv")
    if out_csv.exists() and not force_rerun:
        return pd.read_csv(out_csv)

    if context_values is None:
        context_values = _DEFAULT_CONTEXT_VALUES
    if context_encodings is None:
        context_encodings = CONTEXT_A_B_ENCODINGS

    rows: List[Dict] = []
    total = len(context_values) * n_seeds
    done = 0
    for c in context_values:
        for seed in range(n_seeds):
            done += 1
            print(f"      [context_scale_sweep:{weight_label}] {done}/{total}  "
                  f"weight_scale={weight_scale:.4f}  context_scale={c:.4f}  seed={seed}")
            row = _run_single_point(
                weight_scale, c, seed, context_encodings,
                fixed_sequence, vocab_size, hidden_dim, learning_rate,
            )
            if row:
                row["weight_condition"] = weight_label
                rows.append(row)

    df = pd.DataFrame(rows)
    output_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv, index=False)
    return df


def run_context_scale_sweep_both(
    output_dir:        Path,
    context_values:     Optional[List[float]] = None,
    n_seeds:            int = _DEFAULT_N_SEEDS_1D,
    context_encodings:  Optional[Dict[str, torch.Tensor]] = None,
    fixed_sequence:     List[int] = FIXED_SEQUENCE,
    vocab_size:         int = VOCAB_SIZE,
    hidden_dim:         int = RICH_CONFIG.hidden_dim,
    learning_rate:      float = RICH_CONFIG.learning_rate,
    force_rerun:        bool = False,
) -> pd.DataFrame:
    """Run the context-scale sweep at BOTH weight conditions — High weight
    ("Rich") and Low weight ("Poor") — so the two can be overlaid on the same
    plot.  Combined result is saved to ``context_scale_sweep.csv``.
    """
    df_rich = run_context_scale_sweep(
        output_dir, context_values=context_values, n_seeds=n_seeds,
        weight_scale=HIGH_WEIGHT, weight_label="Rich (High Weight)",
        context_encodings=context_encodings, fixed_sequence=fixed_sequence,
        vocab_size=vocab_size, hidden_dim=hidden_dim, learning_rate=learning_rate,
        force_rerun=force_rerun,
    )
    df_poor = run_context_scale_sweep(
        output_dir, context_values=context_values, n_seeds=n_seeds,
        weight_scale=LOW_WEIGHT, weight_label="Poor (Low Weight)",
        context_encodings=context_encodings, fixed_sequence=fixed_sequence,
        vocab_size=vocab_size, hidden_dim=hidden_dim, learning_rate=learning_rate,
        force_rerun=force_rerun,
    )
    df = pd.concat([df_rich, df_poor], ignore_index=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_dir / "context_scale_sweep.csv", index=False)
    return df


# =============================================================================
# Analysis 3 — Joint weight × context sweep
# =============================================================================

def run_joint_scale_sweep(
    output_dir:        Path,
    weight_values:      Optional[List[float]] = None,
    context_values:     Optional[List[float]] = None,
    n_seeds:            int = _DEFAULT_N_SEEDS_JOINT,
    context_encodings:  Optional[Dict[str, torch.Tensor]] = None,
    fixed_sequence:     List[int] = FIXED_SEQUENCE,
    vocab_size:         int = VOCAB_SIZE,
    hidden_dim:         int = RICH_CONFIG.hidden_dim,
    learning_rate:      float = RICH_CONFIG.learning_rate,
    force_rerun:        bool = False,
) -> pd.DataFrame:
    """Cross weight scale × context scale on a 2-D grid.

    Default grid: 15 weight values × 15 context values × 2 seeds = 450 runs.
    Reduce ``n_seeds`` / grid density via arguments if computational cost is
    prohibitive; do not reduce to only the four 2×2 points (that would defeat
    the purpose of visualizing the continuous landscape).
    """
    out_csv = output_dir / "joint_scale_context_sweep.csv"
    if out_csv.exists() and not force_rerun:
        return pd.read_csv(out_csv)

    if weight_values is None:
        weight_values = np.logspace(
            np.log10(0.01), np.log10(4.0), num=_DEFAULT_JOINT_N
        ).tolist()
    if context_values is None:
        context_values = np.logspace(
            np.log10(0.005), np.log10(8.0), num=_DEFAULT_JOINT_N
        ).tolist()
    if context_encodings is None:
        context_encodings = CONTEXT_A_B_ENCODINGS

    rows: List[Dict] = []
    total = len(weight_values) * len(context_values) * n_seeds
    done = 0
    for w in weight_values:
        for c in context_values:
            for seed in range(n_seeds):
                done += 1
                print(f"      [joint_scale_sweep] {done}/{total}  "
                      f"weight_scale={w:.4f}  context_scale={c:.4f}  seed={seed}")
                row = _run_single_point(
                    w, c, seed, context_encodings,
                    fixed_sequence, vocab_size, hidden_dim, learning_rate,
                )
                if row:
                    rows.append(row)

    df = pd.DataFrame(rows)
    output_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv, index=False)
    return df


# =============================================================================
# Learning-rate / hidden-size robustness sweeps
# =============================================================================

def _archive_artifact(path: Path) -> None:
    """Preserve an existing result before replacing it, including legacy data."""
    if path.exists():
        archive_dir = path.parent / "archive"
        archive_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        path.rename(archive_dir / f"{path.stem}_{stamp}{path.suffix}")


def _run_robustness_sweep(
    output_dir: Path,
    sweep_parameter: str,
    values: List,
    n_seeds: int,
    context_encodings: Optional[Dict[str, torch.Tensor]],
    fixed_sequence: List[int],
    vocab_size: int,
    hidden_dim: int,
    learning_rate: float,
    force_rerun: bool,
) -> pd.DataFrame:
    """Run Rich/Poor conditions with the parameter-landscape summary schema.

    Cache reuse requires the requested grid, seeds, fixed parameters, training
    budget, task, and schema version to match. Old per-epoch CSVs and stale
    summaries are archived before replacement. Partial results are checkpointed
    after every network and resumed only for an identical request.
    """
    if n_seeds < 1 or not values:
        raise ValueError("Provide at least one parameter value and one seed.")
    if any(not np.isfinite(v) or v <= 0 for v in values):
        raise ValueError("Sweep values must be finite and positive.")
    if sweep_parameter == "hidden_dim" and any(int(v) != v for v in values):
        raise ValueError("Hidden sizes must be integers.")
    values = sorted(set(values))
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = "learning_rate_sweep" if sweep_parameter == "learning_rate" else "hidden_size_sweep"
    out_csv = output_dir / f"{stem}.csv"
    partial_csv = output_dir / f"{stem}.partial.csv"
    # Keep parameter-only manifests separate from the result tables.
    request_dir = output_dir / "requests"
    request_dir.mkdir(parents=True, exist_ok=True)
    request_csv = request_dir / f"{stem}.csv"

    # The request doubles as an explicit record of every simulation setting.
    request_rows = []
    for value in values:
        for base_cfg in (POOR_CONFIG, RICH_CONFIG):
            context_scale = (base_cfg.context_init_scale
                             if base_cfg.context_init_scale is not None
                             else base_cfg.init_scale)
            for seed in range(n_seeds):
                request_rows.append({
                    "model_type": base_cfg.name,
                    "weight_condition": "Low scale" if base_cfg.name == "Poor" else "High scale",
                    "weight_scale": float(base_cfg.init_scale),
                    "context_scale": float(context_scale),
                    "seed": seed,
                    "hidden_dim": int(value) if sweep_parameter == "hidden_dim" else hidden_dim,
                    "learning_rate": float(value) if sweep_parameter == "learning_rate" else learning_rate,
                    "context_alpha": base_cfg.context_alpha,
                    "sigma": base_cfg.sigma,
                    "max_epochs": _MAX_EPOCHS,
                    "block_size": _BLOCK_SIZE,
                    "vocab_size": vocab_size,
                    "fixed_sequence": " ".join(map(str, fixed_sequence)),
                    "context_encoding": repr([(k, v.tolist()) for k, v in
                                              (context_encodings or CONTEXT_A_B_ENCODINGS).items()]),
                    "sweep_version": _ROBUSTNESS_SWEEP_VERSION,
                })
    request = pd.DataFrame(request_rows)
    key_cols = ["model_type", sweep_parameter, "seed"]
    outcome_cols = ["final_loss", "final_accuracy", "learning_failure",
                    "tc_loss_mean_switch", "tc_accuracy_mean_switch",
                    "centroid_ctx_distance", "weight_ratio_cx_in"]

    def matches_settings(candidate: pd.DataFrame, expected: pd.DataFrame) -> bool:
        if not set(expected.columns).issubset(candidate.columns):
            return False
        actual = candidate[expected.columns].reset_index(drop=True)
        try:
            pd.testing.assert_frame_equal(actual, expected.reset_index(drop=True),
                                          check_dtype=False, check_exact=False,
                                          rtol=1e-12, atol=1e-15)
        except AssertionError:
            return False
        return True

    if out_csv.exists() and not force_rerun:
        cached = pd.read_csv(out_csv)
        if set(outcome_cols).issubset(cached.columns) and matches_settings(cached, request):
            print(f"   Reusing {out_csv} ({len(cached)} networks)")
            return cached

    rows = []
    if not force_rerun and partial_csv.exists() and request_csv.exists():
        previous_request = pd.read_csv(request_csv)
        partial = pd.read_csv(partial_csv)
        if (matches_settings(previous_request, request)
                and set(outcome_cols).issubset(partial.columns)
                and matches_settings(partial, request.iloc[:len(partial)])):
            rows = partial.to_dict("records")
            print(f"   Resuming {stem}: {len(rows)}/{len(request)} networks")

    # Do not overwrite a legacy or mismatched cache, even if a run is interrupted.
    _archive_artifact(out_csv)
    if not rows:
        _archive_artifact(partial_csv)
    request.to_csv(request_csv, index=False)
    encodings = context_encodings or CONTEXT_A_B_ENCODINGS
    for settings in request.iloc[len(rows):].to_dict("records"):
        print(f"      [{stem}] {len(rows) + 1}/{len(request)}  "
              f"{settings['model_type']}  {sweep_parameter}={settings[sweep_parameter]:g}  "
              f"seed={settings['seed']}", flush=True)
        summary = _run_single_point(
            settings["weight_scale"], settings["context_scale"], settings["seed"],
            encodings, fixed_sequence, vocab_size,
            settings["hidden_dim"], settings["learning_rate"],
            context_alpha=settings["context_alpha"], sigma=settings["sigma"],
        )
        if not summary:
            raise RuntimeError(f"No training rows returned for {settings}")
        rows.append({**summary, **settings})
        # Atomic replacement avoids treating a half-written checkpoint as valid.
        temp_csv = partial_csv.with_suffix(".tmp")
        pd.DataFrame(rows).to_csv(temp_csv, index=False)
        temp_csv.replace(partial_csv)

    df = pd.DataFrame(rows)
    if df.duplicated(key_cols).any() or not matches_settings(df, request):
        raise RuntimeError(f"Unexpected or duplicated simulation settings in {stem}")
    partial_csv.replace(out_csv)
    return df


def run_learning_rate_sweep(
    output_dir: Path,
    learning_rates: Optional[List[float]] = None,
    n_seeds: int = _DEFAULT_N_SEEDS_1D,
    context_encodings: Optional[Dict[str, torch.Tensor]] = None,
    fixed_sequence: List[int] = FIXED_SEQUENCE,
    vocab_size: int = VOCAB_SIZE,
    hidden_dim: int = RICH_CONFIG.hidden_dim,
    force_rerun: bool = False,
) -> pd.DataFrame:
    """30 log-spaced rates (1e-4–0.1) × Rich/Poor × five seeds by default."""
    return _run_robustness_sweep(
        output_dir, "learning_rate",
        _DEFAULT_LEARNING_RATES if learning_rates is None else learning_rates,
        n_seeds, context_encodings, fixed_sequence, vocab_size,
        hidden_dim, RICH_CONFIG.learning_rate, force_rerun,
    )


def run_hidden_size_sweep(
    output_dir: Path,
    hidden_sizes: Optional[List[int]] = None,
    n_seeds: int = _DEFAULT_N_SEEDS_1D,
    context_encodings: Optional[Dict[str, torch.Tensor]] = None,
    fixed_sequence: List[int] = FIXED_SEQUENCE,
    vocab_size: int = VOCAB_SIZE,
    learning_rate: float = RICH_CONFIG.learning_rate,
    force_rerun: bool = False,
) -> pd.DataFrame:
    """18 distinct log-spaced sizes (2–64) × Rich/Poor × five seeds."""
    return _run_robustness_sweep(
        output_dir, "hidden_dim",
        _DEFAULT_HIDDEN_SIZES if hidden_sizes is None else hidden_sizes,
        n_seeds, context_encodings, fixed_sequence, vocab_size,
        RICH_CONFIG.hidden_dim, learning_rate, force_rerun,
    )


def plot_learning_rate_size_sweeps(
    learning_df: pd.DataFrame, hidden_df: pd.DataFrame, figures_dir: Path,
) -> pd.DataFrame:
    """Two panels showing successful-run means ± SEM over independent seeds.

    Missing means leave gaps when all seeds fail; SEM is undefined for n=1.
    The exported plot summary retains every parameter/condition, including
    failure counts and settings with no successful seeds.
    """
    figures_dir.mkdir(parents=True, exist_ok=True)
    panels = [(learning_df, "learning_rate", "Learning Rate"),
              (hidden_df, "hidden_dim", "Hidden Units")]
    summaries = []
    with plt.style.context("default"):
        fig, axes = plt.subplots(1, 2, figsize=(15, 5.8), layout="constrained")
        for ax, (df, parameter, xlabel) in zip(axes, panels):
            for condition, color in [("Low scale", "blue"), ("High scale", "red")]:
                sub = df[df["weight_condition"] == condition]
                counts = sub.groupby(parameter).agg(
                    n_total=("seed", "size"), n_failed=("learning_failure", "sum"))
                successful = sub[~sub["learning_failure"]]
                agg = successful.groupby(parameter)["tc_loss_mean_switch"].agg(
                    mean="mean", sem="sem", n_success="count")
                agg = counts.join(agg).sort_index()
                agg["n_success"] = agg["n_success"].fillna(0).astype(int)
                agg["weight_condition"] = condition
                agg["sweep_parameter"] = parameter
                summaries.append(agg.rename_axis("sweep_value").reset_index())
                x = agg.index.to_numpy()
                mean = agg["mean"].to_numpy()
                sem = agg["sem"].to_numpy()
                ax.fill_between(x, mean - sem, mean + sem, color=color, alpha=0.18)
                ax.plot(x, mean, "o-", color=color, linewidth=3, markersize=5,
                        label=condition)
            if parameter == "learning_rate":
                ax.set_xscale("log")
                ax.set_xlim(df[parameter].min() / 1.1, df[parameter].max() * 1.1)
            else:
                ax.set_xticks([2, 6, 12, 21, 31, 44, 64])
            ax.set_xlabel(xlabel, fontsize=20)
            ax.set_ylabel("Transition Cost", fontsize=20)
            ax.tick_params(labelsize=14, width=1.5)
            ax.spines[["top", "right"]].set_visible(False)
            for spine in ("left", "bottom"):
                ax.spines[spine].set_linewidth(2)
            # Keep the near-zero low-scale curve clear of the bottom spine.
            ax.set_ylim(bottom=-0.025 * ax.get_ylim()[1])
        axes[1].legend(title="Weight Scale", frameon=False, fontsize=13,
                       title_fontsize=14)
        fig.get_layout_engine().set(rect=(0, 0.06, 1, 1))
        fig.text(0.5, 0.012,
                 "Mean ± SEM across seeds; final loss > 1.2 excluded. "
                 "Gaps indicate no successful seeds.",
                 ha="center", fontsize=10)
        stem = figures_dir / "supp_learning_rate_size_sweeps"
        for suffix in (".png", ".pdf"):
            target = stem.with_suffix(suffix)
            _archive_artifact(target)
            fig.savefig(target, dpi=300, bbox_inches="tight")
        plt.close(fig)
    summary = pd.concat(summaries, ignore_index=True)
    summary.to_csv(figures_dir / "learning_rate_size_plot_summary.csv", index=False)
    return summary


# =============================================================================
# Plotting — 1-D sweeps
# =============================================================================

def _plot_1d_sweep(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    x_label: str,
    y_label: str,
    mark_points: List[Tuple[float, str]],
    title: str,
    out_stem: Path,
    group_col: Optional[str] = None,
    group_colors: Optional[Dict[str, str]] = None,
) -> None:
    """Shared plotting routine for the weight- and context-scale 1-D sweeps.

    If ``group_col`` is given, one mean±SEM line is drawn per group value on
    the same axes (e.g. Rich vs. Poor weight condition), each in its own
    colour, so the two can be visually compared directly.
    """
    if df.empty or x_col not in df.columns or y_col not in df.columns:
        return

    plt.style.use("seaborn-v0_8-whitegrid")
    fig, ax = plt.subplots(figsize=(7.5, 5.5))

    has_failure_col = "learning_failure" in df.columns
    groups = [None] if not group_col else list(df[group_col].dropna().unique())
    default_colors = ["black", "firebrick", "steelblue", "darkorange"]

    for gi, g in enumerate(groups):
        sub = df if g is None else df[df[group_col] == g]
        ok     = sub[~sub["learning_failure"]] if has_failure_col else sub
        failed = sub[sub["learning_failure"]]  if has_failure_col else pd.DataFrame()

        agg = (
            ok.groupby(x_col)[y_col]
            .agg(["mean", "sem", "count"])
            .reset_index()
            .sort_values(x_col)
        )
        if agg.empty:
            continue

        color = (group_colors or {}).get(g, default_colors[gi % len(default_colors)])
        line_label = g if g is not None else "Condition mean ± SEM"

        # Faint individual runs
        ax.scatter(ok[x_col], ok[y_col], color=color, alpha=0.15, s=12, zorder=1)
        if not failed.empty:
            ax.scatter(failed[x_col], failed[y_col], color="red", alpha=0.35, s=14,
                       marker="x", zorder=1,
                       label="Learning failure" if gi == 0 else None)

        # Mean ± SEM, thin connecting line (no interpolation implied)
        ax.plot(agg[x_col], agg["mean"], color=color, linewidth=1.4, zorder=2)
        ax.errorbar(agg[x_col], agg["mean"], yerr=agg["sem"], fmt="o",
                    color=color, markersize=5, capsize=3, zorder=3,
                    label=line_label)

    ax.set_xscale("log")
    ax.set_xlabel(x_label, fontsize=12)
    ax.set_ylabel(y_label, fontsize=12)
    ax.set_title(title, fontsize=13)

    for val, label in mark_points:
        ax.axvline(val, color="gray", linestyle="--", alpha=0.7, linewidth=1.2)
        ax.text(val, ax.get_ylim()[1] * 0.97, label, rotation=90,
                va="top", ha="right", fontsize=9, color="gray")

    ax.legend(fontsize=8, loc="upper left")
    plt.tight_layout()
    fig.savefig(out_stem.with_suffix(".png"), dpi=300, bbox_inches="tight")
    fig.savefig(out_stem.with_suffix(".pdf"), bbox_inches="tight")
    plt.close(fig)


def plot_weight_scale_sweep(df: pd.DataFrame, figures_dir: Path) -> None:
    figures_dir.mkdir(parents=True, exist_ok=True)
    _plot_1d_sweep(
        df, "weight_scale", "tc_loss_mean_switch",
        "Weight Scale (log)", "Transition Cost (loss)",
        [(LOW_WEIGHT, "Low"), (HIGH_WEIGHT, "High")],
        f"Weight-Scale Sweep — Context held STRONG ({STRONG_CONTEXT:.2f})",
        figures_dir / "weight_scale_transition_cost",
    )


def plot_context_scale_sweep(df: pd.DataFrame, figures_dir: Path) -> None:
    """Context-scale sweep, with Rich (high weight) and Poor (low weight)
    conditions overlaid on the same axes for direct comparison.

    Falls back to a single unlabeled line if ``weight_condition`` isn't
    present (e.g. older single-condition CSVs).
    """
    figures_dir.mkdir(parents=True, exist_ok=True)
    has_group = "weight_condition" in df.columns and df["weight_condition"].nunique() > 1
    _plot_1d_sweep(
        df, "context_scale", "tc_loss_mean_switch",
        "Context Signal Scale (log)", "Transition Cost (loss)",
        [(WEAK_CONTEXT, "Weak"), (STRONG_CONTEXT, "Strong")],
        "Context-Scale Sweep — Rich (High Weight) vs. Poor (Low Weight)"
        if has_group else
        f"Context-Scale Sweep — Weight held HIGH ({HIGH_WEIGHT:.2f})",
        figures_dir / "context_scale_transition_cost",
        group_col="weight_condition" if has_group else None,
        group_colors={"Rich (High Weight)": "darkgreen", "Poor (Low Weight)": "firebrick"},
    )


# =============================================================================
# Plotting — joint heatmap
# =============================================================================

def _joint_heatmap(
    df: pd.DataFrame,
    value_col: str,
    title: str,
    cbar_label: str,
    out_stem: Path,
) -> None:
    """Heatmap of ``value_col`` over (weight_scale, context_scale).

    The colour-mapped mean is computed over ALL sampled runs at each grid
    cell — no cells are excluded or masked, so every sampled point in the
    grid is shown with its true value.  Cells where every seed failed to
    learn (``learning_failure`` all True) are additionally flagged with an
    overlaid "×" so failure regions are identifiable without altering the
    underlying colour data or introducing an ambiguous unfilled patch.
    """
    if df.empty or value_col not in df.columns:
        return

    plt.style.use("seaborn-v0_8-whitegrid")

    # Mean over ALL sampled runs (failures included) — every grid cell that
    # was actually sampled gets a real colour value.
    pivot = (
        df.groupby(["context_scale", "weight_scale"])[value_col]
        .mean()
        .reset_index()
        .pivot(index="context_scale", columns="weight_scale", values=value_col)
        .sort_index(axis=0)
        .sort_index(axis=1)
    )

    fig, ax = plt.subplots(figsize=(8, 6.5))

    im = ax.pcolormesh(
        pivot.columns.values, pivot.index.values, pivot.values,
        shading="nearest", cmap="viridis",
    )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Weight Scale (log)", fontsize=12)
    ax.set_ylabel("Context Signal Scale (log)", fontsize=12)
    ax.set_title(title, fontsize=13)
    cbar = fig.colorbar(im, ax=ax)
    cbar.set_label(cbar_label, fontsize=11)

    # Overlay the four main 2×2 points
    for w, c, label in TWO_BY_TWO_POINTS:
        ax.scatter(w, c, s=110, facecolors="none", edgecolors="white",
                   linewidths=2.0, zorder=5)
        ax.scatter(w, c, s=40, color="white", zorder=6)
        ax.annotate(label, (w, c), textcoords="offset points", xytext=(6, 6),
                    fontsize=8, color="white",
                    path_effects=None)

    plt.tight_layout()
    fig.savefig(out_stem.with_suffix(".png"), dpi=300, bbox_inches="tight")
    fig.savefig(out_stem.with_suffix(".pdf"), bbox_inches="tight")
    plt.close(fig)


def plot_joint_heatmap(df: pd.DataFrame, figures_dir: Path) -> None:
    figures_dir.mkdir(parents=True, exist_ok=True)
    _joint_heatmap(
        df, "tc_loss_mean_switch",
        "Joint Weight × Context Scale — Mean Transition Cost",
        "Transition Cost (loss)",
        figures_dir / "joint_transition_cost_heatmap",
    )
    if "centroid_ctx_distance" in df.columns and df["centroid_ctx_distance"].notna().any():
        _joint_heatmap(
            df, "centroid_ctx_distance",
            "Joint Weight × Context Scale — Context A–B Centroid Separation",
            "Centroid Separation",
            figures_dir / "joint_context_separation_heatmap",
        )


def plot_transition_vs_separation(df: pd.DataFrame, figures_dir: Path) -> Optional[Dict]:
    """Transition cost vs. hidden-state centroid separation, using the same
    representational metric as the main white-box analysis (no new metric
    introduced).  Returns the correlation stats dict, or None if unavailable.
    """
    needed = {"tc_loss_mean_switch", "centroid_ctx_distance"}
    if df.empty or not needed.issubset(df.columns):
        return None

    ok = df[~df["learning_failure"]] if "learning_failure" in df.columns else df
    sub = ok.dropna(subset=list(needed))
    if len(sub) < 3:
        return None

    r, p = _stats.pearsonr(sub["centroid_ctx_distance"], sub["tc_loss_mean_switch"])
    n = len(sub)

    figures_dir.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid")
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    ax.scatter(sub["centroid_ctx_distance"], sub["tc_loss_mean_switch"],
               alpha=0.4, s=18, color="steelblue")
    ax.set_xlabel("Context A–B Centroid Separation", fontsize=12)
    ax.set_ylabel("Transition Cost (loss)", fontsize=12)
    ax.set_title(
        f"Transition Cost vs. Context Separation\n"
        f"r = {r:.3f}, n = {n}, p = {p:.3g}",
        fontsize=12,
    )
    plt.tight_layout()
    fig.savefig(figures_dir / "transition_vs_separation.png", dpi=300, bbox_inches="tight")
    fig.savefig(figures_dir / "transition_vs_separation.pdf", bbox_inches="tight")
    plt.close(fig)

    return {"r": r, "p": p, "n": n}


# =============================================================================
# Descriptive statistical summary
# =============================================================================

def summarize_sweep(df: pd.DataFrame, x_col: str, group_col: Optional[str] = None) -> Dict:
    """Descriptive summary of where transition cost begins increasing.

    Does not invent a hard threshold — reports the smallest value of x_col at
    which the mean transition cost first exceeds a fraction of its overall
    max, purely descriptively.

    If ``group_col`` is given (e.g. ``"weight_condition"``), returns one
    summary dict per group value, keyed by the group label.
    """
    if df.empty or x_col not in df.columns:
        return {}

    if group_col and group_col in df.columns:
        return {
            g: summarize_sweep(df[df[group_col] == g], x_col)
            for g in df[group_col].dropna().unique()
        }

    ok = df[~df["learning_failure"]] if "learning_failure" in df.columns else df
    agg = ok.groupby(x_col)["tc_loss_mean_switch"].mean().reset_index().sort_values(x_col)
    if agg.empty:
        return {}
    max_cost = agg["tc_loss_mean_switch"].max()
    half_max = agg[agg["tc_loss_mean_switch"] >= 0.5 * max_cost]
    onset = float(half_max[x_col].min()) if not half_max.empty else np.nan
    return {
        "max_transition_cost": float(max_cost),
        "half_max_onset_x":    onset,
        "n_conditions":        int(agg.shape[0]),
    }


def fit_joint_model(df: pd.DataFrame) -> Optional[Dict]:
    """Descriptive OLS: TransitionCost ~ log(WeightScale) + log(ContextScale)
    + log(WeightScale)×log(ContextScale), on run-level joint-sweep data.

    Returns coefficient dict, or None if statsmodels is unavailable.
    """
    try:
        import statsmodels.formula.api as smf
    except ImportError:
        return None

    if df.empty:
        return None
    ok = df[~df["learning_failure"]].copy() if "learning_failure" in df.columns else df.copy()
    if ok.empty:
        return None

    ok["log_weight"]  = np.log10(ok["weight_scale"])
    ok["log_context"] = np.log10(ok["context_scale"])
    model = smf.ols(
        "tc_loss_mean_switch ~ log_weight * log_context", data=ok
    ).fit()
    return {
        "params":    model.params.to_dict(),
        "pvalues":   model.pvalues.to_dict(),
        "r_squared": model.rsquared,
        "n_obs":     int(model.nobs),
    }


# =============================================================================
# Orchestration
# =============================================================================

def run_robustness_parameter_sweeps(
    output_root: Path,
    force_rerun: bool = False,
    n_seeds: int = _DEFAULT_N_SEEDS_1D,
) -> Dict[str, pd.DataFrame]:
    """Run just the learning-rate and hidden-size sweeps and their figure."""
    output_root = Path(output_root)
    df_lr = run_learning_rate_sweep(output_root, n_seeds=n_seeds, force_rerun=force_rerun)
    df_h = run_hidden_size_sweep(output_root, n_seeds=n_seeds, force_rerun=force_rerun)
    plot_learning_rate_size_sweeps(df_lr, df_h, output_root / "figures")
    report = [
        "# Learning-rate and hidden-size sweeps", "",
        "Generated with `python CogSci/run_parameter_landscape.py --robustness_only`.", "",
        "- Training uses the existing `srn.sweeps._sweep_run_one` worker and "
        "`srn.metrics.compute_transition_cost`; no training or transition-cost logic is duplicated.",
        f"- Each network trains for {_MAX_EPOCHS} epochs, alternating Context A/B "
        f"every {_BLOCK_SIZE} epochs on sequence {FIXED_SEQUENCE} (vocabulary size {VOCAB_SIZE}).",
        f"- Low scale (Poor): weight/context scales {LOW_WEIGHT}/{WEAK_CONTEXT}. "
        f"High scale (Rich): {HIGH_WEIGHT}/{STRONG_CONTEXT}.",
        "- Learning rate: 30 log-spaced values from 0.0001 to 0.1; hidden size fixed at 6.",
        f"- Hidden sizes: {_DEFAULT_HIDDEN_SIZES}; learning rate fixed at {RICH_CONFIG.learning_rate}.",
        f"- Seeds: 0–{n_seeds - 1} for each parameter value and condition. "
        "The same seeds are reused across settings.",
        "- Both weight and context scales follow the Rich/Poor preset. "
        "These are the original Rich/Poor conditions, not the hybrid conditions.",
        "- One summary row per independently trained network. CSVs in `requests/` record "
        "the full grid and fixed settings; interrupted runs resume from partial CSVs.",
        "- Transition cost is the mean absolute loss change between the last epoch "
        "of a source block and first epoch of the next block, averaged over switches "
        "throughout training; it is not a final-epoch-only outcome.",
        f"- `learning_failure` follows the other landscape sweeps: final loss > {_FAILURE_LOSS_THRESHOLD}. "
        "Failures remain in the raw CSVs and are excluded from figure means/SEM. "
        "This is a final-loss criterion, not a guarantee of accuracy or convergence.",
        "- Figure ribbons show SEM over successful seeds. No line is drawn at a "
        "setting where all seeds fail; SEM is undefined for one successful seed. "
        "Counts and means are exported to `figures/learning_rate_size_plot_summary.csv`.",
        "- Legacy or mismatched CSVs and previous figures are preserved in adjacent "
        "`archive/` directories before replacement.", "",
        "| Sweep | Condition | Networks | Learning failures |",
        "| --- | --- | ---: | ---: |",
    ]
    for name, df in [("Learning rate", df_lr), ("Hidden size", df_h)]:
        for condition, sub in df.groupby("weight_condition", sort=False):
            report.append(f"| {name} | {condition} | {len(sub)} | "
                          f"{int(sub['learning_failure'].sum())} |")
    (output_root / "robustness_sweeps.md").write_text("\n".join(report) + "\n")
    return {"learning_rate": df_lr, "hidden_size": df_h}


def run_all_parameter_sweeps(
    output_root: Path,
    force_rerun: bool = False,
    n_seeds_1d:    int = _DEFAULT_N_SEEDS_1D,
    n_seeds_joint: int = _DEFAULT_N_SEEDS_JOINT,
    joint_n:       int = _DEFAULT_JOINT_N,
) -> Dict[str, pd.DataFrame]:
    """Run (or reuse) all five sweeps and produce figures + audit reports.

    Reproducible from a single command:
        python -m srn.param_landscape  (or via run_parameter_landscape.py)
    """
    output_root = Path(output_root)
    figures_dir = output_root / "figures"
    output_root.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    print("\n── Phase 0: audit ──")
    audit_report(output_root)

    print("\n── Analysis 1: weight-scale sweep (context held STRONG) ──")
    df_w = run_weight_scale_sweep(output_root, n_seeds=n_seeds_1d, force_rerun=force_rerun)
    plot_weight_scale_sweep(df_w, figures_dir)
    w_summary = summarize_sweep(df_w, "weight_scale")
    print(f"   weight-scale summary: {w_summary}")

    print("\n── Analysis 2: context-scale sweep (Rich=High-weight vs. Poor=Low-weight) ──")
    df_c = run_context_scale_sweep_both(output_root, n_seeds=n_seeds_1d, force_rerun=force_rerun)
    plot_context_scale_sweep(df_c, figures_dir)
    c_summary = summarize_sweep(df_c, "context_scale", group_col="weight_condition")
    print(f"   context-scale summary (per weight condition): {c_summary}")

    print("\n── Analysis 3: joint weight × context sweep ──")
    df_j = run_joint_scale_sweep(
        output_root, n_seeds=n_seeds_joint, force_rerun=force_rerun,
        weight_values=np.logspace(np.log10(0.01), np.log10(4.0), num=joint_n).tolist(),
        context_values=np.logspace(np.log10(0.005), np.log10(8.0), num=joint_n).tolist(),
    )
    plot_joint_heatmap(df_j, figures_dir)
    corr = plot_transition_vs_separation(df_j, figures_dir)
    joint_model = fit_joint_model(df_j)

    n_failed = int(df_j["learning_failure"].sum()) if "learning_failure" in df_j.columns else 0
    print(f"   joint sweep: {len(df_j)} runs, {n_failed} flagged as learning failures")
    if corr:
        print(f"   transition-cost ~ separation: r={corr['r']:.3f}, "
              f"n={corr['n']}, p={corr['p']:.3g}")
    if joint_model:
        print(f"   joint OLS model: R²={joint_model['r_squared']:.3f}, "
              f"n={joint_model['n_obs']}")

    # Append a results section to audit.md
    audit_path = output_root / "audit.md"
    extra = [
        "",
        "## Results summary",
        "",
        f"- Weight-scale sweep: {w_summary}",
        f"- Context-scale sweep: {c_summary}",
        f"- Joint sweep: {len(df_j)} runs, {n_failed} learning failures flagged",
    ]
    if corr:
        extra.append(
            f"- Transition cost ~ centroid separation: r={corr['r']:.3f}, "
            f"n={corr['n']}, p={corr['p']:.3g}"
        )
    if joint_model:
        extra.append(f"- Joint OLS (log-log with interaction): R²={joint_model['r_squared']:.3f}")
    with open(audit_path, "a") as f:
        f.write("\n".join(extra) + "\n")

    robustness = run_robustness_parameter_sweeps(
        output_root, force_rerun=force_rerun, n_seeds=n_seeds_1d,
    )
    return {"weight_scale": df_w, "context_scale": df_c, "joint": df_j, **robustness}
