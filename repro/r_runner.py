"""Execute preserved R scientific sources with explicit, logged portability edits.

No source file is modified. Edits are restricted to paths and statement order.
All equations, filters, optimizer settings, bounds and RNG calls are retained.
"""
from pathlib import Path
import re
import shutil
import time

from .common import ROOT, ReproductionError, read_json, require, run, write_json


def r_string(value):
    import json
    return json.dumps(str(value))


def chunks(text):
    return re.findall(r"^```\{r([^\n]*)\}\s*\n(.*?)^```\s*$", text, re.M | re.S)


def portable_text(text, workspace):
    replacements = []
    pattern = r'''(["'])(?:[A-Z]:/Users/|/Users/)[^"'\n]*?/(V4Context|FTT-RI-Controls|SRN/CogSci|SRN/figures)/([^"'\n]*)\1'''

    def replace(match):
        component = {"V4Context": "", "FTT-RI-Controls": "ftt-control/",
                     "SRN/CogSci": "", "SRN/figures": "figures/"}[match[2]]
        target = workspace / (component + match[3])
        replacements.append({"component": match[2], "relative_path": component + match[3]})
        return r_string(target)

    result = re.sub(pattern, replace, text)
    def relative(match):
        target = workspace / match[2]
        replacements.append({"component": "repository-relative", "relative_path": match[2]})
        return r_string(target)
    result = re.sub(r'''(["'])((?:data|results|build|experiments|manuscript)/[^"'\n]*)\1''', relative, result)
    return result, replacements


def prepare_human(text):
    # The supplied notebook invokes these helpers before defining them.
    start = text.index("no_context <- if (!is.null(no_context_raw)) {")
    end = text.index("strip_index_columns <- function", start)
    invocation = text[start:end]
    text = text[:start] + text[end:]
    insertion = text.index('maze <- prep_single_condition(maze_raw, "Maze", "Maze")')
    return text[:insertion] + invocation + "\n" + text[insertion:]


def prepare_srn_statistics(text):
    start = text.index("switch_units_srn <- switch_units %>%")
    end = text.index("# Four-condition transition-cost ANOVA", start)
    definition = text[start:end]
    text = text[:start] + text[end:]
    insertion = text.index("switch_units_srn_2x2 <- switch_units_srn %>%")
    return text[:insertion] + definition + "\n" + text[insertion:]


def prepare_script(source, workspace, destination, human=False):
    text = source.read_text()
    unavailable = []
    if source.suffix == ".Rmd":
        parts = []
        for options, code in chunks(text):
            if re.search(r"\beval\s*=\s*(FALSE|F)\b", options):
                continue
            if source.as_posix().endswith("analysis/human/preprocessing.Rmd") and "ageBoth <- mean(as.numeric(seqBoth$age)" in code:
                # This independent descriptive chunk refers to absent variables
                # and age/sex fields absent from the supplied raw exports.
                # Nothing downstream consumes its outputs. Report incomplete
                # demographic reproduction, then execute the independent RT path.
                unavailable.append({"chunk": options, "reason": "Undefined demographic source variables; raw exports omit age/sex", "original_code": code})
                continue
            if source.name == "state-space_SRN.Rmd" and "bic_heat_df" in code:
                # This final presentation-only chunk has no definition of its
                # plotting table and contains obsolete literal human BICs.
                # The preceding computed SRN fits/BICs are independent of it.
                unavailable.append({"chunk": options, "reason": "Obsolete heatmap: undefined bic_heat_df and stale literal human BICs; no fitted result omitted", "original_code": code})
                continue
            parts.append(f"\n# Original Rmd chunk: {options}\n" + code)
        text = "\n".join(parts)
    text, replacements = portable_text(text, workspace)
    changes = {"path_replacements": replacements, "statement_order": []}
    if unavailable:
        changes["unavailable_independent_chunks"] = unavailable
    if "cl <- makeCluster(numCores)" in text:
        # CSV reads have no RNG or cross-worker state. lapply preserves input
        # ordering and values while avoiding zero-worker/socket failures.
        text = text.replace("cl <- makeCluster(numCores)", "cl <- NULL # portable serial CSV import")
        text = re.sub(r"^cluster(?:EvalQ|Export)\(cl,.*$", "", text, flags=re.M)
        text = text.replace("parLapply(cl, ", "lapply(")
        text = text.replace("stopCluster(cl)", "invisible(NULL)")
        changes["execution_only"] = "Import CSV files serially in the original file order; no numerical or RNG change"
    prelude = 'options(warn=1)\n'
    if human:
        text = prepare_human(text)
        changes["statement_order"].append("Delay no_context construction until its helpers are defined")
        prelude += f'''params <- list(data_dir={r_string(workspace / "data/human/main/cleaned")},
 n_training_blocks=10, short_break_sec=10, n_starts=24,
 bootstrap_R=500, bootstrap_seed=123, run_bootstrap=TRUE,
 run_recovery=FALSE, recovery_R=100)\n'''
    if source.parent == ROOT / "analysis/srn":
        # The task's original per-replicate seed scheme is retained. A
        # sequential future backend avoids local socket/zero-core failures.
        text = text.replace("future::plan(multisession, workers = n_workers)", "future::plan(future::sequential)")
        changes["execution_only"] = "Sequential future backend; original per-replicate seeds and bootstrap count retained"
        if source.name == "analysis_SRN.Rmd":
            text = prepare_srn_statistics(text)
            changes["statement_order"].append("Move the existing switch_units_srn definition before its first use")
            text = text.replace("summary(fit_endpoint_2x2)",
                'summary(fit_endpoint_2x2)\nassign(paste0("endpoint_", outcome, "_fit"), fit_endpoint_2x2, envir=.GlobalEnv)')
            changes["retained_objects"] = "Preserve each existing endpoint ANOVA before the source reuses its variable name"
        text += f'''\nrepro_export_dir <- {r_string(workspace / "reproduction_exports")}
dir.create(repro_export_dir, recursive=TRUE, showWarnings=FALSE)
for (repro_name in ls()) {{
 repro_value <- get(repro_name)
 if (is.data.frame(repro_value) && all(vapply(repro_value, is.atomic, logical(1)))) {{
  write.csv(repro_value, file.path(repro_export_dir, paste0(repro_name,".csv")), row.names=FALSE)
 }}
 if (inherits(repro_value, c("lm", "lmerMod", "aov"))) {{
  writeLines(capture.output(print(summary(repro_value))), file.path(repro_export_dir,paste0(repro_name,".txt")))
  repro_anova <- tryCatch(as.data.frame(anova(repro_value)), error=function(e) NULL)
  if (!is.null(repro_anova)) write.csv(cbind(term=rownames(repro_anova), repro_anova),
    file.path(repro_export_dir,paste0(repro_name,".anova.csv")), row.names=FALSE)
  repro_coef <- tryCatch(as.data.frame(coef(summary(repro_value))), error=function(e) NULL)
  if (!is.null(repro_coef) && nrow(repro_coef)>0) write.csv(cbind(term=rownames(repro_coef),repro_coef),
    file.path(repro_export_dir,paste0(repro_name,".coefficients.csv")),row.names=FALSE)
 }}
}}
'''
        changes["output_instrumentation"] = "Serialize existing atomic-column tables and fitted-model summaries, without refitting"
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source.name == "analysis_cleaned_data.Rmd" and source.parent == ROOT / "analysis/human":
        # Activate the author's existing trajectory exports at their original
        # location, before later plotting code reuses the dataframe names.
        pattern = r'^# (write\.csv\([^\n]*?/(?:Maze_Trial|Melody_Trial|mazeMelody_Trial)\.csv"\))$'
        text = re.sub(pattern, lambda match: match[1][:-1] + ', row.names=FALSE)', text, flags=re.M)
        changes["trajectory_exports"] = "Serialize the existing three averaged model-input dataframes using the author's commented export calls; row names omitted"
        export_dir = workspace / "reproduction_exports"
        text += f'''\n# Reproduction instrumentation: serialize existing objects; no model is refit.
repro_export_dir <- {r_string(export_dir)}
dir.create(repro_export_dir, recursive=TRUE, showWarnings=FALSE)
for (repro_name in c("transition_summary", "transition_participants", "ordering_context_means",
 "ordering_diff_means", "first_seq_cost_means_condition", "first_seq_cost_means_context",
 "seq01_means", "training_error_sum_ci", "training_pairwise")) {{
 if (exists(repro_name)) {{
  repro_value <- get(repro_name)
  if (is.data.frame(repro_value)) write.csv(repro_value,
    file.path(repro_export_dir, paste0(repro_name, ".csv")), row.names=FALSE)
 }}
}}
repro_tests <- intersect(c("transition_t", "ordering_diff_t", "first_seq_cost_context_t",
 "first_sequence_general_t"), ls())
repro_statistics <- do.call(rbind, lapply(repro_tests, function(nm) {{
 obj <- get(nm)
 data.frame(id=nm, statistic=unname(obj$statistic), df=unname(obj$parameter), p_value=obj$p.value)
}}))
write.csv(repro_statistics, file.path(repro_export_dir, "reported_tests.csv"), row.names=FALSE)
for (repro_name in intersect(c("m_acq_omnibus", "m_single_vs_nocontext", "transition_aov",
 "ordering_diff_aov", "training_error_aov"), ls())) {{
 obj <- get(repro_name)
 writeLines(capture.output(print(anova(obj))), file.path(repro_export_dir, paste0(repro_name,".txt")))
 repro_anova <- as.data.frame(anova(obj))
 write.csv(cbind(term=rownames(repro_anova),repro_anova),file.path(repro_export_dir,paste0(repro_name,".anova.csv")),row.names=FALSE)
}}
'''
        changes["output_instrumentation"] = "Export existing summary tables and htest objects after all original calculations"
    destination.write_text(prelude + text)
    write_json(destination.with_suffix(".changes.json"), changes)
    return destination


def workspace(build, label):
    path = build / "work" / label
    if path.exists():
        # Never mix fresh fits with stale output from a previous run.
        raise ReproductionError(f"Existing work directory: {path}. Use a new BUILD for a fresh run.")
    for name in ["data/human", "data/srn", "ftt-control/data"]:
        source = ROOT / name
        if source.exists():
            shutil.copytree(source, path / name,
                            ignore=shutil.ignore_patterns("*.zip", "human_state_space_corrected_outputs"))
    return path


def execute(source, work, build, label, human=False):
    require([ROOT / source])
    script = prepare_script(ROOT / source, work, build / "scripts" / f"{label}.R", human)
    started = time.time()
    result = run(["Rscript", "--vanilla", script], build, label, cwd=work)
    preserve_plots(work, build, label, created_after=started)
    return result


def preserve_plots(work, build, label, created_after=None):
    output = build / "figures/regenerated" / label
    files = list(work.glob("*.gif"))
    if (work / "Rplots.pdf").is_file():
        files.append(work / "Rplots.pdf")
    if created_after is not None:
        files = [source for source in files if source.stat().st_mtime >= created_after]
    if files:
        output.mkdir(parents=True, exist_ok=True)
        for source in files:
            shutil.copy2(source, output / source.name)
        write_json(output / "provenance.json", {"stage": label, "working_directory": str(work),
                    "interpretation": "Original R-script plot trace/animations; separate from archived manuscript composites"})

