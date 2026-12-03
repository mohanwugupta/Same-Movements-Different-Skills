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

## Step-by-step algorithms

These algorithms describe the executable workflow. Parameters, bounds, thresholds and statistical formulas are taken from the linked producing code. They can be used as a starting point for a manuscript or Supplementary Methods description.

### Algorithm 1: human preprocessing and behavioral analysis

Sources: [preprocessing](../analysis/human/preprocessing.Rmd), [control preprocessing](../analysis/controls/prolific/preprocessing.Rmd), [window selector](../repro/human_window.py), and [behavioral analysis](../analysis/human/analysis_cleaned_data.Rmd).

```text
INPUT: raw keypress exports, matching cleaned inputs, and condition labels
FOR each condition:
    Read exports in file order, retaining within-file event order.
    Run the condition's R preprocessing and full-task participant exclusions.
    Check the resulting participant/event sets against the matching inputs.
    FOR each participant:
        Order repeated sessions by their filename timestamps.
        Traverse raw events in order.
        Start an acquisition block at the first training event, a training-context
        change, or a sequence rollover from 9 to 0; retries do not start blocks.
        Close acquisition at arithmetic or an explicit retention/post-test event.
        Select acquisition-block ordinals 1 through 10 across sessions.
        Match selected events to the cleaned table, preserving event values.
    Retain sequence 0 for first-sequence diagnostics; exclude it where specified
    by the acquisition, transition, ordering, and state-space producers.
    Apply the R correct-response/RT filters and sequence aggregations.
    Construct participant learning curves and condition/counterbalance summaries.
Fit m_acq_omnibus and m_single_vs_nocontext using the source formulas/contrasts.
Extract the source ANOVA tables, coefficients, and requested effect sizes.
FOR each participant:
    FOR each boundary 1→2, ..., 9→10 inside the selected window:
        Compute the original absolute RT difference between next-block sequence 1
        and previous-block sequence 9.
    Average the nine boundary costs.
Run the source transition ANOVA, Student t test and unpooled standardized effect.
Run the source ordering, first-sequence, and error analyses.
OUTPUT: selected-input counts, summary CSVs, fitted tests, and behavioral plots
```

The sequence indices in this algorithm are the zero-based indices in the data. The sequence-1/sequence-9 comparison corresponds to the second and tenth presented sequences. The behavioral sample is 19 Maze, 19 Melody, 32 alternating and 38 Prolific No Context participants.

### Algorithm 2: human state-space fitting

Source: [human_state_space_corrected.Rmd](../analysis/human/human_state_space_corrected.Rmd), especially `simulate_one_state`, `simulate_two_state_gated`, `simulate_fatigue`, and `fit_ols_skill_plus_fixed_fatigue`.

```text
INPUT: selected 90-observation mean trajectories per condition/counterbalance
Set RNG seed 20260918; use the source bounds and 24 optimization starts.
FOR each candidate architecture and condition/counterbalance:
    FOR each parameter candidate evaluated by the optimizer:
        Initialize learning state(s) to the first observed response.
        Initialize shared fatigue F = 0.
        FOR each observed sequence t:
            Read the learning state before its update.
            One-state/Lump: x_next = A * x.
            Two-state: read the state for the active context; update only that state
                as A_context * active_state + A_cross * inactive_state.
                Hold the inactive state unchanged.
            Split: use the same two-state update with A_cross = 0.
            Record fatigue before its update.
            Within a block: F_next = F + C / number_of_analyzed_sequences_in_block.
            At a break: apply the source exponential recovery using tau_rec.
        Fit intercept and learning-state slope by OLS to (observed_response - F).
        Predict response = intercept + slope * learning_readout + F.
        Return residual sum of squares, using the source finite-value safeguards.
    Keep the best source-bounded solution across starts.
For Cross, also evaluate/optimize from the fitted Split solution with A_cross = 0.
Fit the source No Context learning/fatigue parameter-necessity variants;
    the null variant uses an intercept-only prediction.
Compute Gaussian log likelihood and BIC with the source observation/parameter counts.
Combine alternating-counterbalance likelihoods and parameter counts as in the source.
OUTPUT: parameters, necessity comparisons, architecture comparisons, and point-fit plots
```

The No Context study fits use the 38-person Prolific trajectories. Human prediction bands, parameter confidence intervals and recovery are outside the current command's generated outputs. The fatigue simulator's boundary and zero-time-constant handling is defined by the R implementation; no additional stability constraint is imposed by this pseudocode.

### Algorithm 3: SRN training and measurements

Sources: [model](../srn/model.py), [participant pipeline](../srn/pipeline.py), [training](../srn/training.py), [sweeps](../srn/sweeps.py), and [metrics](../srn/metrics.py).

```text
INPUT: participant timelines or a parameter-sweep grid, and the fixed 8-item sequence
Encode each token as a normalized Gaussian vector (sigma = 0.7).
Encode contexts with one-hot vectors in sorted context order.
Construct a tanh recurrent layer and a linear vocabulary-output layer:
    h_t = tanh(W_input * [token_t, alpha * context] + W_recurrent * h_previous + bias)
    logits_t = W_output * h_t + output_bias
Initialize matrices from the configured zero-mean Gaussian scales; zero all biases.
Apply the separate context-column initialization scale where configured.

PARTICIPANT-TIMELINE EXPERIMENTS:
    Sort participants. For participant index i, set NumPy/PyTorch seed = 42 + i.
    Reuse that seed for each of the four network presets.
    Preserve the participant's timeline row order.
    FOR each sequence row:
        Evaluate the full seven next-token transitions in the active/other contexts.
        Record loss, accuracy, confidence, entropy, RT alignment and snapshots.
        If training is active, FOR each of the seven token transitions:
            Reset optimizer gradients.
            Call the model on that single input token and context.
            Backpropagate next-token cross-entropy and take one Adam step.
    Preserve the model at the participant-timeline endpoint.
    Continue from that model for the pipeline's fixed 500-epoch budget:
        Use full-sequence cross-entropy/backpropagation in the source context loop.
        Record gradient/weight metrics and matched-performance snapshots.
    Extract hidden-state trajectories, shared PCA geometry, weight norms,
    transition costs, matched-loss measurements, perturbations and control outputs.

PARAMETER SWEEPS:
    FOR each configured grid point and seed:
        Initialize a new network with that configuration.
        Train for 500 full-sequence repetitions in alternating 10-sequence blocks.
        Each repetition takes one full-sequence cross-entropy/Adam update.
        Record learning, transition, geometry and final-loss summaries.
        Mark learning failure when final loss > 1.2.
OUTPUT: participant and sweep CSVs, snapshots/metrics, and diagnostic plots
```

`ContextSequenceRNN.forward` starts each call with the RNN's default zero hidden state. A full-sequence call propagates hidden state across its seven positions; separate one-token calls in the participant-timeline update do not carry hidden state between calls. The participant-timeline and continuation/sweep update loops are therefore distinct. This description follows the actual calls, rather than assuming a shared training loop for all phases. Adam's default learning rate is 0.005; alternative values come from the configured sweep.

### Algorithm 4: SRN inference, model comparison, and verification

Sources: [sweep inference](../analysis/srn/analysis_parameter_sweeps_revised.Rmd), [S1 inference](../analysis/srn/robustness_statistics.R), [main SRN analysis](../analysis/srn/analysis_SRN.Rmd), [SRN state-space fitting](../analysis/srn/state-space_SRN.Rmd), and [runner](../repro/reviewer.py).

```text
INPUT: saved or newly generated simulation CSVs and selected human inputs
Verify input-file checksums and scientific source hashes.
FOR sweep inference set in {failure-excluded primary, all-run robustness}:
    Apply the producing R script's filtering, transformations, centering,
    contrasts and linear/quadratic model formulas in their specified order.
    Fit the R models and extract coefficients, ANOVAs and likelihood-ratio tests.
Fit endpoint, transition, geometry, independent-network, matched-loss and extended
training models using their source-specific data subsets and random effects.
Average SRN loss trajectories as specified in the SRN state-space source.
Fit Lump, Cross and Split to those trajectories and export BIC/parameter tables.
For SRN parameter intervals, resample run IDs with replacement:
    Use 200 replicates per source group with seed 123.
    Rebuild the weighted mean trajectory, refit, and summarize parameter quantiles.
Run the source noiseless SRN parameter-recovery procedure.
Write generated panels, tables, model summaries and execution receipts.
FOR each of the 64 reference tables:
    Require an actual computation receipt and matching source/input/output hashes.
    Require equal schema, row count, text cells and missing-value pattern.
    Compare numeric cells with that table's declared absolute/relative tolerances.
Return a failure for a mismatch or unavailable requested component.
OUTPUT: model/statistical tables, component figures, and numerical verification JSON
```

The optional ID-replacement utility is described in [data availability](DATA_AVAILABILITY.md). It is separate from model fitting: it labels copied data consistently, keeps the key private, verifies ordering/numeric values, and optionally creates a CSV-only archive.
