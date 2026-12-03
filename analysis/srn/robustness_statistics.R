# Reconstructed from the supplied supplement's stated statistical procedure.
# The original inference script for S1 was not supplied. All network runs are
# included, as the supplement specifies; no learning-failure exclusions apply.
# Linear and quadratic models use ML and random intercepts for seed.
# Fits use log10 predictors. Hidden-size coefficients are also reported per
# doubling (multiply by log10(2)); this changes units, not fitted values/tests.
# Both raw and converted coefficients are retained for review.

suppressPackageStartupMessages({
  library(tidyverse)
  library(lmerTest)
  library(broom.mixed)
})

robustness_fixed_effects <- list()
robustness_likelihood_comparisons <- list()
robustness_sample_sizes <- list()

for (sweep_parameter in c("learning_rate", "hidden_dim")) {
  filename <- if (sweep_parameter == "learning_rate") "learning_rate_sweep.csv" else "hidden_size_sweep.csv"
  source_path <- file.path("data/simulations/parameter_sweeps", filename)
  runs <- read_csv(source_path, show_col_types=FALSE) %>%
    mutate(
      condition=factor(weight_condition, levels=c("Low scale", "High scale")),
      seed=factor(seed),
      log_parameter=log10(.data[[sweep_parameter]]),
      log_parameter_c=log_parameter-mean(log_parameter)
    )
  stopifnot(all(!is.na(runs$condition)), all(is.finite(runs$tc_loss_mean_switch)))
  linear <- lmer(tc_loss_mean_switch ~ condition*log_parameter_c+(1|seed),
                 data=runs, REML=FALSE)
  quadratic <- lmer(tc_loss_mean_switch ~ condition*(log_parameter_c+I(log_parameter_c^2))+(1|seed),
                    data=runs, REML=FALSE)
  stopifnot(nobs(linear) == nrow(runs), nobs(quadratic) == nrow(runs))
  fixed <- broom.mixed::tidy(linear, effects="fixed") %>%
    mutate(
      sweep=sweep_parameter,
      unit_multiplier=if_else(sweep_parameter=="hidden_dim" & str_detect(term,"log_parameter_c"), log10(2), 1),
      reported_estimate=estimate*unit_multiplier,
      reported_std_error=std.error*unit_multiplier,
      reporting_units=case_when(
        !str_detect(term,"log_parameter_c") ~ "at the centered log predictor",
        sweep_parameter=="hidden_dim" ~ "per doubling of hidden units",
        TRUE ~ "per tenfold learning-rate increase")
    )
  comparison <- as.data.frame(anova(linear,quadratic))
  robustness_fixed_effects[[sweep_parameter]] <- fixed
  robustness_likelihood_comparisons[[sweep_parameter]] <- tibble(
    sweep=sweep_parameter, N=nrow(runs), chisq=comparison$Chisq[2],
    df=comparison$Df[2], p_value=comparison$`Pr(>Chisq)`[2]
  )
  robustness_sample_sizes[[sweep_parameter]] <- tibble(
    sweep=sweep_parameter, N=nrow(runs), seeds=n_distinct(runs$seed),
    learning_failures_included=sum(runs$learning_failure)
  )
}
robustness_fixed_effects <- bind_rows(robustness_fixed_effects)
robustness_likelihood_comparisons <- bind_rows(robustness_likelihood_comparisons)
robustness_sample_sizes <- bind_rows(robustness_sample_sizes)
print(robustness_fixed_effects)
print(robustness_likelihood_comparisons)
print(robustness_sample_sizes)
