# Human analysis window

All primary human analyses use the first **10 chronological acquisition blocks per participant**. Arithmetic, post-arithmetic, retention, and later acquisition observations are excluded.

## Selection

[`select_acquisition_window`](../repro/human_window.py) reads ordered raw keypress events. A block begins at the first acquisition keypress, a training-context change, or a sequence-number rollover from 9 to 0. Numeric `trialNumber` and `new_trialNumber` labels do not determine selection; errors and retries do not create new blocks. The first arithmetic or explicit retention/post-test marker closes acquisition for that session.

Raw row order establishes chronology within a session. Session-filename timestamps order repeated sessions, and selection continues across sessions without resetting the block count. Ambiguous identity or chronology causes a failure.

`window_cleaned` matches selected raw events to the cleaned keypress table by identifier, task, trial/sequence/keypress labels, RT, accuracy, and occurrence index. It adds `acquisition_block`, preserves `original_new_trialNumber`, and uses chronological ordinals 1–10 for downstream block coordinates.

Full-task preprocessing/exclusions run first. The behavioral aggregation uses correct-key filtering, within-group ±2.5 SD trimming, and eight times the mean keypress RT. The No Context state-space helper sums the final complete attempt. These are separate aggregation procedures specified in the R sources.

Sequence zero remains available to first-sequence diagnostics and is removed where the relevant primary analysis excludes it. State-space trajectories contain 90 observations per condition/counterbalance. Transition costs use the nine boundaries from block 1→2 through 9→10, comparing next-block sequence 1 with preceding-block sequence 9.

## Included observations

| Condition | Participants | Blocks/person | Analyzed sequences/person | Participant-sequence cells |
| --- | ---: | ---: | ---: | ---: |
| Maze | 19 | 10 | 90 | 1,710 |
| Melody | 19 | 10 | 90 | 1,710 |
| Alternating | 32 | 10 | 90 | 2,880 |
| Prolific No Context | 38 | 10 | 90 | 3,420 |

The total is 108 participants and 9,720 analyzed participant-sequence cells. Including sequence zero gives 100 sequence cells per participant before analysis-specific exclusion. Averaged state-space inputs have 90 observations per counterbalance, with 180 combined across the two alternating counterbalances.

Run `make figure-4 BUILD=build/human-run` or `make reproduce BUILD=build/complete-run`. Selected-input counts and checks are written to `BUILD/human-input-audit/`; fitted outputs and plots are under `BUILD/analyses/` and `BUILD/figures/`. See [the reproduction guide](REVIEWER_GUIDE.md) for coverage.
