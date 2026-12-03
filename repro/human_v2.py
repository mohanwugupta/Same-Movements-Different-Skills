"""Versioned primary human analyses: shared raw first-ten acquisition selection.

Preserved R notebooks provide every RT aggregation, model, test and bootstrap.
Only their analysis window and block-coordinate presentation are adapted here.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
import shutil
import time

import pandas as pd

from .common import ROOT, ReproductionError, read_json, require, run, sha256, write_json
from .human_window import MISSING, PRIMARY_BLOCKS, _event_keys, raw_sessions, window_cleaned
from .r_runner import chunks, execute, portable_text, prepare_script, preserve_plots, r_string, workspace


VERSION = "human-window-v2-2026-11-23"
DATASETS = [
    ("Maze", "behavior_and_models", "data/human/main/maze-break", "data/human/main/cleaned/mazeBreak_clean.csv"),
    ("Melody", "behavior_and_models", "data/human/main/melody-break", "data/human/main/cleaned/melodyBreak_clean.csv"),
    ("Maze-Melody", "behavior_and_models", "data/human/main/maze-melody", "data/human/main/cleaned/mazeMelody_clean.csv"),
    ("NoContext", "behavior", "data/human/controls/prolific/letters", "data/human/controls/prolific/cleaned/letters_clean.csv"),
    ("NoContext-Pilot", "models_only_original_cohort", "data/human/controls/pilot/letters", "data/human/main/cleaned/letters_clean.csv"),
]


def _frame(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def windowed_transition_code(code):
    """Keep the original transition calculation; remove its second selector."""
    begin = code.index("  # Put each participant's training trials in chronological order.")
    end = code.index("  # Extract Seq 1 and Seq 9 from each trial", begin)
    return code[:begin] + '''  # Shared raw-event selection already applied; nine within-window boundaries.
  seq_df <- seq_df %>% mutate(trial_pos = new_trialNumber)

''' + code[end:]


def primary_behavior_script(work, build):
    source = ROOT / "analysis/human/analysis_cleaned_data.Rmd"
    target = build / "scripts/human-primary-v2.R"
    # Reuse all existing serialization/portability adapters, then choose the
    # original primary acquisition/error/first-sequence/ordering/TC chunks.
    prepare_script(source, work, target)
    full = target.read_text()
    instrumentation = full[full.index("# Reproduction instrumentation: serialize existing objects;"):]
    original = chunks(source.read_text())
    selected = [0,1,2,3,4,5,6,9,11,12,13,14,15,16,17]
    code = "\n".join(f"\n# Preserved original chunk {i}: {original[i][0]}\n" + original[i][1] for i in selected)
    code, replacements = portable_text(code, work)
    # The first block is selected from raw events upstream. Source label limits
    # are redundant after selection and must not define a second window.
    code, limits = re.subn(r"new_trialNumber\s*<=\s*(?:10|12|15)\b", "TRUE", code)
    # Preserve the boundary cost expression; use the canonical raw block rank.
    code = windowed_transition_code(code)
    # Source plotted indices sometimes count sequence zero before dropping it.
    # Coordinate only: retain every selected aggregate and display 1..90.
    anchor = "preGraphDotAll <- allFTT %>%"
    code = code.replace(anchor, '''allFTT <- allFTT %>% mutate(grouping=(new_trialNumber-1)*9+sequenceNumber)
''' + anchor, 1)
    # The first-sequence diagnostic includes sequence zero: ten blocks are 100
    # plotted cells, so the old 90-position display cap would hide block ten.
    first_plot="preGraphDotAllFirstSeq <- preGraphAll %>%\n  filter(grouping <= 90) %>%"
    if code.count(first_plot)!=1:
        raise ReproductionError("First-sequence plotting window anchor changed")
    code=code.replace(first_plot,"preGraphDotAllFirstSeq <- preGraphAll %>%",1)
    export_pattern = r'^# (write\.csv\([^\n]*?/(?:Maze_Trial|Melody_Trial|mazeMelody_Trial)\.csv"\))$'
    code, exports = re.subn(export_pattern, lambda m:m[1][:-1]+', row.names=FALSE)', code, flags=re.M)
    output = build / "analyses/human-behavior"
    plotdir = build / "figures/human-behavior"
    extra = f'''
primary_export_dir <- {r_string(output)}
primary_plot_dir <- {r_string(plotdir)}
dir.create(primary_export_dir,recursive=TRUE,showWarnings=FALSE)
dir.create(primary_plot_dir,recursive=TRUE,showWarnings=FALSE)
for(nm in c("acq_df2","allFTT","mazeBreakRTPreID","melodyBreakRTPreID","mazeMelodyRTPreABID",
 "transition_summary","transition_participants","ordering_context_means","ordering_diff_means",
 "seq01_means","first_seq_cost_means_condition","first_seq_cost_means_context","training_error_sum_ci","training_pairwise")) {{
 if(exists(nm) && is.data.frame(get(nm))) write.csv(get(nm),file.path(primary_export_dir,paste0(nm,".csv")),row.names=FALSE)
}}
for(nm in c("m_acq_omnibus","m_single_vs_nocontext","transition_aov","ordering_diff_aov","training_error_aov",
 "first_seq_cost_context_aov","first_seq_cost_condition_aov")) {{
 obj <- get(nm);tab <- as.data.frame(anova(obj))
 write.csv(cbind(term=rownames(tab),tab),file.path(primary_export_dir,paste0(nm,".anova.csv")),row.names=FALSE)
 write.csv(as.data.frame(effectsize::eta_squared(obj,partial=TRUE)),file.path(primary_export_dir,paste0(nm,".effect_size.csv")),row.names=FALSE)
}}
write.csv(as.data.frame(summary(ordering_rm_aov)[[2]][[1]]),file.path(primary_export_dir,"ordering_within.anova.csv"),row.names=TRUE)
write.csv(as.data.frame(summary(first_sequence_general_aov)[[2]][[1]]),file.path(primary_export_dir,"first_sequence_within.anova.csv"),row.names=TRUE)
write.csv(as.data.frame(effectsize::eta_squared(ordering_rm_aov,generalized=TRUE)),file.path(primary_export_dir,"ordering_generalized_eta.csv"),row.names=FALSE)
write.csv(as.data.frame(effectsize::eta_squared(first_sequence_general_aov,generalized=TRUE)),file.path(primary_export_dir,"first_sequence_generalized_eta.csv"),row.names=FALSE)
write.csv(as.data.frame(effectsize::cohens_d(transition_cost~switch,data=single_context_test,pooled_sd=FALSE)),file.path(primary_export_dir,"transition_standardized_effect.csv"),row.names=FALSE)
for(nm in c("transition_t","ordering_diff_t","first_seq_cost_context_t","first_sequence_general_t")) {{
 obj<-get(nm)
 write.csv(data.frame(statistic=unname(obj$statistic),df=unname(obj$parameter),p=obj$p.value),file.path(primary_export_dir,paste0(nm,".test.csv")),row.names=FALSE)
}}
boundaries <- bind_rows(no_context_tc$boundaries,maze_tc$boundaries,melody_tc$boundaries,maze_melody_tc$boundaries)
stopifnot(all(boundaries$trial_pos>=1 & boundaries$trial_pos<10))
write.csv(boundaries,file.path(primary_export_dir,"transition_boundaries.csv"),row.names=FALSE)
stopifnot(all((acq_df2 %>% count(ID,condition))$n==90),
          all((boundaries %>% count(ID,condition))$n==9),
          all((preGraphAll %>% count(group))$n==100))
for(nm in c("preGraphRibbon","preGraphDotAllFirstSeq","human_training_error_plot","ordering_effect_plot","p_transition")) {{
 if(exists(nm)) {{
  ggsave(file.path(primary_plot_dir,paste0(nm,".png")),get(nm),width=12,height=7,dpi=160)
  ggsave(file.path(primary_plot_dir,paste0(nm,".pdf")),get(nm),width=12,height=7)
 }}
}}
writeLines(capture.output(sessionInfo()),file.path(primary_export_dir,"R_session_info.txt"))
'''
    target.write_text("options(warn=1)\n" + code + "\n" + instrumentation + "\n" + extra)
    write_json(target.with_suffix(".changes.json"), {
        "original_source": str(source.relative_to(ROOT)), "source_sha256":sha256(source),
        "scientific_decision":"First ten physical acquisition blocks from the single raw-event selector; inputs already windowed after original participant exclusions",
        "preserved_original_chunks":selected,"inactive_chunks":[7,8,10],
        "inactive_chunk_reason":"Historical block-12 endpoint exploration, commented individual regressions and clustering are not primary manuscript analyses",
        "path_replacements":replacements,"removed_redundant_numeric_label_limits":limits,
        "trajectory_exports_activated":exports,
        "transition_window":"Use selected raw block ordinal; original Seq1/Seq9 cost, means, ANOVA, Student test and effect-size code unchanged",
        "plot_coordinate":"Reindex acquisition display as (block-1)*9+sequenceNumber (90 cells). First-sequence diagnostic retains sequence zero and all 100 cells; remove obsolete display cap of 90.",
        "other_methods_changed":False})
    return target


def primary_model_script(work, build):
    source = ROOT / "analysis/human/human_state_space_corrected.Rmd"
    target = build / "scripts/human-models-primary-v2.R"
    prepare_script(source, work, target, human=True)
    code = target.read_text()
    code = code.replace("new_trialNumber %in% 1:10", "TRUE")
    start = code.index("select_training_blocks <- function")
    end = code.index('maze <- prep_single_condition(maze_raw, "Maze", "Maze")',start)
    # The preserved invocation that constructs no_context was moved immediately
    # before maze. Retain it while replacing the old averaged-data selector.
    invocation = code.index("no_context <- if (!is.null(no_context_raw))",start,end)
    no_context_code = code[invocation:end]
    validator = '''select_training_blocks <- function(df,n_blocks=N_TRAIN_BLOCKS) {
  stopifnot(n_blocks==10,all(df$new_trialNumber %in% seq_len(n_blocks)))
  df <- df %>% group_by(counterBalance) %>% arrange(new_trialNumber,sequenceNumber,.by_group=TRUE) %>%
    mutate(block_index=new_trialNumber,global_index=row_number()) %>% ungroup()
  counts <- df %>% count(counterBalance,block_index)
  totals <- df %>% count(counterBalance)
  stopifnot(all(counts$n==9),all(totals$n==90),all(df$sequenceNumber %in% 1:9))
  df
}

'''
    code = code[:start]+validator+no_context_code+code[end:]
    target.write_text(code)
    changes = read_json(target.with_suffix(".changes.json"))
    changes["primary_window"] = "Inputs produced by the shared raw-event selector. Replaced secondary numeric selection with hard 10x9 input validation; original fatigue, fits, 24 starts, seeds, bootstrap settings, model comparisons and cohort unchanged."
    write_json(target.with_suffix(".changes.json"),changes)
    return target


def _selection_inputs(work, output):
    summary, inclusion = [], []
    for condition, role, raw_relative, clean_relative in DATASETS:
        original = _frame(ROOT / clean_relative)
        cleaned = _frame(work / clean_relative)
        # Original participant filters see full data. Validate they have exactly
        # the same scientific keypress events, before applying the new window.
        same_events = Counter(_event_keys(original)) == Counter(_event_keys(cleaned))
        same_people = set(original.ID) == set(cleaned.ID)
        if not same_events or not same_people:
            raise ReproductionError(f"Unchanged exclusion stage disagrees with archive: {condition}")
        inclusion.append({"condition":condition,"participants_unchanged":same_people,"all_original_scientific_events_unchanged":same_events})
        full = output / "data/full_exclusion_stage" / (condition + ".csv")
        full.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(work / clean_relative,full)
        selected, result = window_cleaned(raw_sessions(ROOT / raw_relative),cleaned)
        # An exclusion is never added to achieve complete windows.
        if set(selected.ID) != set(cleaned.ID)-MISSING:
            raise ReproductionError(f"A retained participant has no selected acquisition data: {condition}")
        counts = selected.groupby("ID").acquisition_block.nunique()
        per_block = selected.groupby(["ID","acquisition_block"]).sequenceNumber.nunique()
        analyzed = selected[selected.sequenceNumber.ne("0")].groupby("ID").apply(lambda f:len(f[["acquisition_block","sequenceNumber"]].drop_duplicates()),include_groups=False)
        if not (counts.eq(10).all() and per_block.eq(10).all() and analyzed.eq(90).all()):
            raise ReproductionError(f"Incomplete 10x10 raw window: {condition}; inspect raw provenance")
        selected.to_csv(work / clean_relative,index=False)
        target = output / "data/primary" / (condition+".csv")
        target.parent.mkdir(parents=True,exist_ok=True)
        selected.to_csv(target,index=False)
        result.annotated.drop(columns=["source_event_key"],errors="ignore").to_csv(output / "data/primary" / (condition+"-raw-ledger.csv"),index=False)
        summary.append({"condition":condition,"role":role,"participants":len(counts),"blocks_per_participant":10,
            "total_participant_blocks":int(counts.sum()),"sequences_per_block_before_seq0_exclusion":10,
            "analyzed_sequences_per_participant":90,"total_analyzed_participant_sequences":int(analyzed.sum()),
            "transition_boundaries_per_participant":9,"total_transition_boundaries":int(len(counts)*9),
            "correct_and_incorrect_keypress_rows_selected":len(selected)})
    pd.DataFrame(summary).to_csv(output / "inclusion_counts.csv",index=False)
    write_json(output / "exclusion_stage_validation.json",inclusion)

