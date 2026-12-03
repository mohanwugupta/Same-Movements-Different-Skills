# Reproduction guide

## Software and data

Run commands from the repository root with Python 3.11.8 and R 4.4.1. Install the dependencies using the root README, then run `make setup`. This checks package versions and writes `BUILD/setup.json` and `BUILD/R-session.txt`. CPU execution is supported; budget several GB of RAM and disk space. R package compilation may require C/C++/Fortran build tools and package-specific system libraries.

`make data` verifies installed inputs against [data_archives.json](../config/data_archives.json). Missing inputs are downloaded from the versioned release specified in the manifest. To install a local copy instead, use:

```sh
make data ARCHIVE=/absolute/path/to/pseudonymized-inputs-v1.tar.gz
```

The command verifies the archive SHA-256 and refuses to overwrite differing input files. See [data availability](DATA_AVAILABILITY.md) and the [dictionary](DATA_DICTIONARY.md).

## Commands

All targets accept `BUILD=build/name` and `DRY_RUN=--dry-run`. Inspection prints the source scripts, input paths, configuration, environment, and output coverage. Use a fresh BUILD after changing inputs; cached computations are reused only when their dependency and output checksums agree.

| Command | Computes | Outputs under BUILD |
| --- | --- | --- |
| `make reproduce` | Human behavior and point fits; SRN statistics, sweep inference, and state-space results from saved training outputs | `analyses/`, `figures/`, `canonical-verification.json` |
| `make verify` | Implementation/reference hashes, computation receipts, and numerical table comparisons | `canonical-verification.json` |
| `make figure-1` | Reports that computational authoring source is unavailable | `status/figure-1-blocked.json` |
| `make figure-2` | Sweep inference and plots | `analyses/srn-inference/`, `figures/inference/` |
| `make figure-3` | SRN statistics and R-generated panels | `analyses/srn-statistics/`, `figures/srn-statistics/` |
| `make figure-4` | Human behavior/point-fit panels and SRN model results | `analyses/human-*`, `analyses/srn-state-space/`, `figures/` |
| `make supplementary` | Available supplementary analyses and panels | `figures/`, `tables/` |
| `make tables` | Available human/SRN state-space table components | `tables/` |
| `make train-srn` | Network sweep and participant simulations | `simulations/data/simulations/` |
| `make reproduce-all` | Network training, followed by analysis of the newly generated outputs | `simulations/`, `analyses/`, numerical verification |
| `make export-archived` | Embedded manuscript images, without recomputation | `figures/archived/` |
| `make public-candidate` | Code, small task stimuli, documentation, and aggregate reference tables; excludes private data | `public-candidate/` |
| `make test` | Window, comparison, interface, and training smoke tests | Console |

No notebook interaction is needed. Generated R scripts are under `scripts/`, execution logs under `logs/`, and checksummed computation receipts under `receipts/`. Human input summaries are under `human-input-audit/`. Those summaries document actual input counts and selection checks.

## Coverage and resources

The R-only workflow took approximately 14 minutes on the validation workstation, including about 10–11 minutes for SRN bootstrap fitting. Complete network training is more expensive; allow roughly an hour on comparable hardware. Hardware and BLAS affect runtime. Peak memory was not measured.

Human analyses use ten chronological acquisition blocks per participant. Sweep inference reports failure-excluded primary tests and all-run robustness. One-dimensional/S1 plots exclude failed runs from mean/SEM; joint heatmaps show all sampled runs and mark cells where every run failed.

Human prediction bands, parameter intervals, and recovery outputs are not generated. Figure 4, supplementary, and table commands produce available components and return exit status 2 for missing components, with a JSON description. Exact manuscript composite layouts are not assembled. Embedded-image export requires the supplied manuscript PDFs and is separate from regeneration.

See [verification](VERIFICATION.md) for tolerances, test coverage, and environment limitations, and [the figure guide](FIGURE_GUIDE.md) for panel-level outputs.
