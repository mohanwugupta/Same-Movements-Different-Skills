"""
srn — Shared RNN utilities for context-switching & mechanistic analyses.

Modules
-------
config   : ModelConfig dataclass and dataset constants (VOCAB_SIZE, FIXED_SEQUENCE, …)
model    : gaussian_vector, sequence_to_gaussian, ContextSequenceRNN
metrics  : all analysis / measurement functions (geometry, collapse, perturbation, …)
training : experiment runners (participant timeline, asymptote, mechanistic)
sweeps   : robustness parameter sweeps (hidden-size, learning-rate, summary metrics)
plotting : all figure-generation functions
"""

from .config import (
    ModelConfig,
    VOCAB_SIZE,
    FIXED_SEQUENCE,
    RICH_CONFIG,
    POOR_CONFIG,
    PERF_THRESHOLDS,
    ACC_THRESHOLDS,
    GLOBAL_SEED,
)

from .model import (
    gaussian_vector,
    sequence_to_gaussian,
    ContextSequenceRNN,
)

from .metrics import (
    # Output diagnostics
    compute_sequence_accuracy,
    compute_prediction_entropy,
    compute_prediction_confidence,
    compute_correct_trial_surprisal,
    # Geometry / representational analysis
    compute_effective_dimensionality,
    compute_jacobian_stats,
    compute_pca_overlap,
    compute_per_context_dimensionality,
    # Transfer / context-sensitivity
    compute_directional_transfer,
    compute_ce_bounds,
    # Gradient alignment (two-level API)
    compute_gradient_alignment_tensors,
    compute_gradient_alignment,
    # Weight & collapse analysis
    compute_weight_norms,
    compute_collapse_metrics,
    run_context_perturbation_analysis,
    build_shared_pca,
    collect_checkpoint_hidden_states,
    compute_output_divergence,
    run_context_ablation_test,
    run_mechanistic_analysis,
)

from .training import (
    run_participant_experiment,
    run_to_asymptote,
    run_participant_to_asymptote,
    run_matched_performance_analysis,
    run_participant_experiment_with_mechanistics,
)

from .sweeps import (
    _compute_trajectory_summary,
    _sweep_run_one,
    run_hidden_size_sweep,
    run_learning_rate_sweep,
    compute_model_summary_metrics,
)

from .pipeline import process_dataset

from .plotting import (
    plot_mechanistic_summary,
    plot_pca_geometry,
    plot_collapse_dynamics,
    plot_normalized_collapse,
    plot_phase_portrait,
    plot_perturbation_dynamics,
    plot_weight_gradient_dynamics,
    plot_shared_pca_panels,
    plot_dual_decoding_dynamics,
    plot_hidden_size_sweep,
    plot_learning_rate_sweep,
    plot_collapse_driver_dynamics,
    plot_normalized_model_vs_human,
    plot_rich_poor_comparison,
    plot_accuracy_entropy_curves,
    _plot_matched_geometry_generic,
    plot_matched_geometry,
    plot_asymptote_geometry,
)

__all__ = [
    # config
    "ModelConfig", "VOCAB_SIZE", "FIXED_SEQUENCE",
    "RICH_CONFIG", "POOR_CONFIG", "PERF_THRESHOLDS", "ACC_THRESHOLDS",
    "GLOBAL_SEED",
    # model
    "gaussian_vector", "sequence_to_gaussian", "ContextSequenceRNN",
    # metrics
    "compute_sequence_accuracy", "compute_prediction_entropy",
    "compute_prediction_confidence", "compute_correct_trial_surprisal",
    "compute_effective_dimensionality", "compute_jacobian_stats",
    "compute_pca_overlap", "compute_per_context_dimensionality",
    "compute_directional_transfer", "compute_ce_bounds",
    "compute_gradient_alignment_tensors", "compute_gradient_alignment",
    "compute_weight_norms", "compute_collapse_metrics",
    "run_context_perturbation_analysis", "build_shared_pca",
    "collect_checkpoint_hidden_states", "compute_output_divergence",
    "run_context_ablation_test", "run_mechanistic_analysis",
    # training
    "run_participant_experiment", "run_to_asymptote",
    "run_participant_to_asymptote",
    "run_matched_performance_analysis",
    "run_participant_experiment_with_mechanistics",
    # sweeps
    "_compute_trajectory_summary", "_sweep_run_one",
    "run_hidden_size_sweep", "run_learning_rate_sweep",
    "compute_model_summary_metrics",
    # plotting
    "plot_mechanistic_summary", "plot_pca_geometry",
    "plot_collapse_dynamics", "plot_normalized_collapse", "plot_phase_portrait",
    "plot_perturbation_dynamics", "plot_weight_gradient_dynamics",
    "plot_shared_pca_panels", "plot_dual_decoding_dynamics",
    "plot_hidden_size_sweep", "plot_learning_rate_sweep",
    "plot_collapse_driver_dynamics",
    "plot_normalized_model_vs_human", "plot_rich_poor_comparison",
    "plot_accuracy_entropy_curves",
    "_plot_matched_geometry_generic", "plot_matched_geometry",
    "plot_asymptote_geometry",
    # pipeline
    "process_dataset",
]
