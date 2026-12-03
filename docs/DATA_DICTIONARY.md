# Data dictionary

Field definitions below describe the input and output columns used by the analyses. Units and aggregation depend on the producing script.

| Field | Unit / meaning | Caveats |
| --- | --- | --- |
| `ID`, `participant_id` | Participant/network-run identifier | Some values are recruitment-platform IDs; private. Do not publish originals. |
| `rt` | Keypress RT in milliseconds in human files; human sequence RT in some SRN output rows | Consult the producing script before pooling. |
| `correct` | Correct-response indicator | Input files encode booleans/numbers differently. Retain source coercion. |
| `keypressNumber` | Zero-based within-sequence key index | Errors can restart at zero; repeated attempts matter. |
| `sequenceNumber` | Zero-based sequence number within a human trial | Sequence 0 is the warm-up sequence removed by the principal analyses. |
| `trialNumber`, `new_trialNumber` | Original and recoded trial/block label | Original numeric labels can skip values and include post-rest/test records; they do not determine the primary window. In selected working inputs, `new_trialNumber` is the raw chronological ordinal. |
| `acquisition_block`, `original_new_trialNumber` | Raw chronological block ordinal; preserved original recoded label | The shared selector retains ordinals 1–10; Maze’s tenth block has original recoded label 11. |
| `source_session`, `source_row` | Raw export filename and zero-based event-row position | Private raw provenance, including repeated-session chronology. |
| `trialType` | Task phase and/or Maze/Melody context | The SRN runner prefers this over the group label. |
| `counterBalance`, `counterbalance` | Context starting order code | Model code derives labels from the first observed context. |
| `meanRT` | Sequence RT in ms | Behavioral scripts use eight times the trimmed mean keypress RT; model no-context preprocessing sums complete final attempts. These methods are preserved and differ. |
| `sd`, `se` | Dispersion / standard error of the producing aggregation | Some plots aggregate keypresses, others participants. Do not infer sample size from these fields alone. |
| `group`, `groups`, `grouping` | Condition label / plotting and sequence indices | Not independent subject counts. |
| `block_id`, `sequence_in_block`, `global_step` | SRN block, within-block sequence and cumulative sequence indices | Used to identify first/last observations at boundaries. |
| `loss`, `transfer_loss` | Cross-entropy prediction loss in active/other context | SRNs predict the seven next-item transitions of the fixed eight-token sequence. |
| `accuracy`, `transfer_accuracy` | Fraction of correct next-item predictions | Dimensionless; can change in sevenths. |
| `training_active` | Whether that observation updated network weights | Transition-cost computation excludes inactive rows. |
| `weight_scale`, `init_scale` | Standard deviation of Gaussian initialization | Sequence, recurrent and output matrices, except explicit context-column override. |
| `context_scale`, `context_init_scale` | Context-input weight standard deviation | Distinct from `context_alpha`, which scales the input vector itself. |
| `seed` | PyTorch seed for a sweep network | Participant runs use global seed plus sorted participant index. |
| `learning_failure` | Final loss greater than 1.2 | Original plotting excludes these runs. The release computes failure-excluded primary inference and all-run robustness separately. |
| `trans_cost`, `tc_loss_mean_switch` | Absolute first-new-block minus last-previous-block loss, aggregated as documented | Human transition cost substitutes RT and excludes sequence 0. |
| `centroid_ctx_distance` | Euclidean context-centroid distance | A sweep row averages available block-end snapshots. Distinguish from the manuscript human-matched endpoint. |
| `weight_ratio_cx_in` | Context/input Frobenius-norm ratio | Use the original metric implementation for the exact denominator. |
| `A`, `A_Maze`, `A_Melody` | State retention/update parameter | Smaller retention corresponds to faster state decay in this formulation. |
| `A_cross` | Other-context contribution to active state update | Zero nests Split within Cross; inactive state is held. |
| `C`, `C_ms` | Human fatigue-buildup scale in ms | Not necessarily the exact total increase within the observed block. |
| `tau_rec`, `tau_rec_sec` | Fatigue recovery time constant in seconds | Fits can reach parameter bounds; inspect fitted values and model outputs. |
| `N`, `k`, `RSS`, `logLik`, `BIC`, `delta_BIC` | Fit observations, parameter count, squared residuals, Gaussian log likelihood and model-selection summaries | `N` counts trajectory observations, not people. Combined BIC sums log likelihoods/parameter counts across counterbalances and uses total N. |
| `rep`, `n_boot`, `lower_95`, `upper_95` | Bootstrap replicate, count and confidence limits | Join parameter tables by parameter names rather than column positions. |

Raw exports additionally contain survey, plugin, browser, stimulus, timestamp, recruitment and filename fields. They are retained privately for provenance. Their presence is not permission to redistribute identifiable data. The SONA pilot and Prolific control cohorts are separate and must not be interchanged.

Survey responses are stored as JSON in `response` rather than separate age/sex columns. They are not needed for the behavioral/state-space reproduction commands. Use the source preprocessing scripts for response parsing and participant-exclusion definitions.
