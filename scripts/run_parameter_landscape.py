#!/usr/bin/env python3
"""
run_parameter_landscape.py
===========================
Single-command entry point for the SRN weight-scale × context-scale
parameter-landscape analysis, including learning-rate and hidden-size sweeps.

This is intentionally separate from ``run_srn_analysis.py``: the parameter
sweeps train on the fixed synthetic sequence with generic "Context A" /
"Context B" labels and do not require any participant CSV data.

Usage
-----
# Full run (default grids — see srn/param_landscape.py for sizes):
    python run_parameter_landscape.py

# Smaller / faster smoke test:
    python run_parameter_landscape.py --n_seeds_1d 2 --n_seeds_joint 1 --joint_n 8

# Custom output directory:
    python run_parameter_landscape.py --out_dir data/simulations/parameter_sweeps

# Force re-simulation even if CSVs already exist:
    python run_parameter_landscape.py --force_rerun

# Run only learning-rate and hidden-size sweeps (480 networks by default):
    python run_parameter_landscape.py --robustness_only
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from srn.param_landscape import run_all_parameter_sweeps, run_robustness_parameter_sweeps


def main() -> None:
    parser = argparse.ArgumentParser(
        description="SRN weight-scale × context-scale parameter-landscape sweeps"
    )
    parser.add_argument(
        "--robustness_only", action="store_true",
        help="Run only the learning-rate and hidden-size sweeps and their two-panel figure",
    )
    parser.add_argument(
        "--out_dir", default=None,
        help="Output directory (default: <script_dir>/data/simulations/parameter_sweeps)",
    )
    parser.add_argument(
        "--force_rerun", action="store_true",
        help="Re-run simulations even if CSVs already exist",
    )
    parser.add_argument(
        "--n_seeds_1d", type=int, default=5,
        help="Seeds per parameter value for the 1-D sweeps (default: 5)",
    )
    parser.add_argument(
        "--n_seeds_joint", type=int, default=2,
        help="Seeds per grid cell for the joint sweep (default: 2)",
    )
    parser.add_argument(
        "--joint_n", type=int, default=15,
        help="Grid resolution per axis for the joint sweep (default: 15 → 15×15 grid)",
    )
    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parents[1]
    out_dir = Path(args.out_dir) if args.out_dir else script_dir / "build" / "simulations" / "data" / "simulations" / "parameter_sweeps"

    print("🔬  SRN Parameter-Landscape Analysis")
    print(f"   Output       : {out_dir}")
    print(f"   Force rerun  : {args.force_rerun}")
    print(f"   1-D seeds    : {args.n_seeds_1d}")
    if not args.robustness_only:
        print(f"   Joint seeds  : {args.n_seeds_joint}")
        print(f"   Joint grid   : {args.joint_n} × {args.joint_n}")

    if args.robustness_only:
        run_robustness_parameter_sweeps(
            output_root=out_dir,
            force_rerun=args.force_rerun,
            n_seeds=args.n_seeds_1d,
        )
    else:
        run_all_parameter_sweeps(
            output_root=out_dir,
            force_rerun=args.force_rerun,
            n_seeds_1d=args.n_seeds_1d,
            n_seeds_joint=args.n_seeds_joint,
            joint_n=args.joint_n,
        )

    report = "robustness_sweeps.md" if args.robustness_only else "audit.md and robustness_sweeps.md"
    print(f"\n✅  Done. See {out_dir}/{report} for a summary.")


if __name__ == "__main__":
    main()
