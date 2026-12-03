# Methods implementation

[study.json](../config/study.json) records configurations and seeds. [release_manifest.json](../config/release_manifest.json) lists implementation hashes and numerical reference tables. [source_selection.json](../config/source_selection.json) identifies the active scientific source files.

## Human data and behavior

[select_acquisition_window](../repro/human_window.py) identifies physical acquisition blocks from raw event order and selects the first ten per participant. Arithmetic, retention, and later acquisition are excluded. Numeric block labels do not determine selection. Full-task preprocessing and participant exclusions run before window selection.

The [human adapter](../repro/human_v2.py) passes the selected data to the [behavior notebook](../analysis/human/analysis_cleaned_data.Rmd). Its RT filtering, aggregation, transformations, contrasts, mixed-model formulas and extraction commands are executed in R. `m_acq_omnibus` supplies the acquisition ANOVA; `m_single_vs_nocontext` supplies the single-context/control comparison. The transition comparison uses Student's equal-variance t test and an unpooled standardized effect.

The behavioral sample contains 108 participants: Maze 19, Melody 19, alternating 32, and Prolific No Context 38. Study-level No Context state-space fitting also uses the Prolific cohort. Sequence zero is removed only in analyses that exclude it; model trajectories have 90 observations per condition/counterbalance. Transition estimates average nine boundaries inside the selected window. See [the window specification](HUMAN_ANALYSIS_WINDOW.md).

## Human state-space models

The [state-space notebook](../analysis/human/human_state_space_corrected.Rmd) defines state equations, RSS objectives, parameter bounds, BIC and bounded optimization. Point fitting uses seed 20260918, 24 starts, and a Split-derived nested start for Cross. The wrapper exports fitted parameters, parameter-necessity results and architecture comparisons. Human uncertainty and recovery are not computed by the current command interface.

## Network experiments

The [configuration](../srn/config.py), [training](../srn/training.py), [metrics](../srn/metrics.py), and [pipeline](../srn/pipeline.py) define the network experiments. Participant seeds are 42 plus sorted participant index, reused across conditions. [study.json](../config/study.json) records the four presets, datasets, sweep grids and training budgets. `make reproduce` analyzes saved network outputs; `make reproduce-all` analyzes newly trained outputs.

The [sweep notebook](../analysis/srn/analysis_parameter_sweeps_revised.Rmd) supplies primary failure-excluded inference and all-run robustness. Exclusions are 6/150 weight, 0/300 context, 15/450 joint, 78/300 learning-rate and 0/180 hidden-size runs. [S1 statistics](../analysis/srn/robustness_statistics.R) implement the learning-rate/size models, with centering before exclusion. Coefficients, ANOVAs and linear/quadratic likelihood-ratio tests are exported for both inference sets.

The [main SRN notebook](../analysis/srn/analysis_SRN.Rmd) computes endpoint, transition, geometry, independent-network, matched-loss and extended-training statistics. The matched-loss weight model uses a random intercept; other metric models retain the formulas specified in that source. The [SRN state-space notebook](../analysis/srn/state-space_SRN.Rmd) computes BIC, parameter intervals using 200 bootstrap replicates with seed 123, and noiseless parameter recovery.

## Execution and verification

The [R runner](../repro/r_runner.py) resolves paths, orders required definitions, and serializes R outputs. It executes copied scripts in BUILD rather than editing the scientific sources. Source/input/output hashes and computation receipts support numerical verification. [Verification documentation](VERIFICATION.md) describes the fixed comparison tolerances.
