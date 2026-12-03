from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import pandas as pd

from repro.common import ROOT
from repro.human_window import raw_sessions, select_acquisition_window, window_cleaned
from repro.human_v2 import primary_model_script, windowed_transition_code
from repro.r_runner import prepare_script


def task(identifier="participant", offset=0, blocks=12, alternating=False):
    rows=[]
    for b in range(1,blocks+1):
        label="Maze Training" if not alternating or b%2 else "Melody Training"
        for sequence in range(10):
            for key in range(8):
                rows.append(dict(ID=identifier, trialType=label, trialNumber=str(b+offset),
                    new_trialNumber=str(b+offset), sequenceNumber=str(sequence),
                    keypressNumber=str(key), rt=str(b*10+key if b<=10 else 1000000+key), correct="1"))
    return pd.DataFrame(rows)


class HumanWindowTests(unittest.TestCase):
    def test_every_condition_has_at_most_ten_chronological_blocks(self):
        for name,offset,alternating in [("Maze",1,False),("Melody",0,False),
                                        ("Alternating",0,True),("NoContext",4,False)]:
            with self.subTest(condition=name):
                raw=task(offset=offset,alternating=alternating)
                result=select_acquisition_window(raw).selected
                self.assertEqual(result.acquisition_block.nunique(),10)
                self.assertEqual(len(result),800)
                self.assertEqual(result.sequenceNumber.nunique(),10)
                self.assertEqual(len(result[result.sequenceNumber.ne("0")][["acquisition_block","sequenceNumber"]].drop_duplicates()),90)

    def test_late_acquisition_sentinel_never_enters_selected_data(self):
        raw=task(blocks=13)
        selected,_=window_cleaned(raw,raw)
        self.assertLess(pd.to_numeric(selected.rt).max(),1000000)
        self.assertEqual(selected.original_new_trialNumber.astype(int).max(),10)
        self.assertEqual(set(select_acquisition_window(raw).annotated.acquisition_block.dropna()),set(range(1,14)))

    def test_arithmetic_and_reused_training_retention_are_excluded(self):
        early=task(blocks=3)
        arithmetic=early.iloc[[0]].assign(trialType="addition",sequenceNumber="",keypressNumber="")
        retention=task(blocks=2)
        raw=pd.concat([early,arithmetic,retention],ignore_index=True)
        selected=select_acquisition_window(raw).selected
        self.assertEqual(len(selected),len(early))
        self.assertEqual(selected.index.max(),len(early)-1)

    def test_explicit_retention_closes_acquisition_without_arithmetic(self):
        early=task(blocks=3)
        marker=early.iloc[[0]].assign(trialType="retention",phase="retention")
        raw=pd.concat([early,marker,task(blocks=2)],ignore_index=True)
        self.assertEqual(len(select_acquisition_window(raw).selected),len(early))

    def test_maze_tenth_block_numeric_label_eleven_is_retained(self):
        raw=task(offset=1)
        selected,_=window_cleaned(raw,raw)
        tenth=selected[selected.acquisition_block.eq(10)]
        self.assertEqual(set(tenth.original_new_trialNumber),{"11"})
        self.assertEqual(set(tenth.sequenceNumber),set(map(str,range(10))))
        self.assertTrue(selected.rt.equals(raw.iloc[:800].rt))

    def test_numeric_counter_jumps_and_retry_fragments_do_not_create_blocks(self):
        raw=task()
        raw["trialNumber"]=[str(10000-i) for i in range(len(raw))]
        raw["new_trialNumber"]="999"
        retry=raw.iloc[[10,11,8,9]].copy()
        raw=pd.concat([raw.iloc[:12],retry,raw.iloc[12:]],ignore_index=True)
        selected=select_acquisition_window(raw).selected
        self.assertEqual(selected.acquisition_block.nunique(),10)
        self.assertEqual(len(selected),804)

    def test_participants_are_selected_independently(self):
        raw=pd.concat([task("a",blocks=12),task("b",blocks=7)],ignore_index=True)
        counts=select_acquisition_window(raw).selected.groupby("ID").acquisition_block.nunique()
        self.assertEqual(counts.to_dict(),{"a":10,"b":7})

    def test_repeat_sessions_use_timestamp_and_do_not_reset_window(self):
        with tempfile.TemporaryDirectory() as directory:
            directory=Path(directory)
            early=task(blocks=7)
            late=task(blocks=8).assign(rt="9000000")
            # Filename lexical import order deliberately opposes timestamp.
            late.to_csv(directory/"A_SESSION_2025-02-02_12h00.00.000.csv",index=False)
            early.to_csv(directory/"Z_SESSION_2025-02-01_12h00.00.000.csv",index=False)
            raw=raw_sessions(directory)
            result=select_acquisition_window(raw).selected
            self.assertEqual(result.acquisition_block.nunique(),10)
            self.assertEqual(result[result.source_session.str.startswith("Z")].acquisition_block.nunique(),7)
            self.assertEqual(result[result.source_session.str.startswith("A")].acquisition_block.nunique(),3)

    def test_current_cli_uses_the_primary_human_stage(self):
        from repro.reviewer import main
        with tempfile.TemporaryDirectory() as directory, \
                patch("repro.versions.source_versions"), \
                patch("repro.reviewer.data"), \
                patch("repro.reviewer.stage") as stages, \
                patch("repro.reviewer.verify"):
            self.assertEqual(main(["figure-4","--build",directory]),2)
            self.assertEqual([c.args[1] for c in stages.call_args_list],["human","srn-models"])

    def test_state_space_equations_fits_and_bootstraps_are_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            directory=Path(directory)
            baseline=directory/"baseline.R"
            prepare_script(ROOT/"analysis/human/human_state_space_corrected.Rmd",directory,baseline,human=True)
            corrected=primary_model_script(directory,directory)
            before,after=baseline.read_text(),corrected.read_text()
            # Everything after data preparation, including all equations,
            # objectives, bounds, starts/seeds, inference and bootstrap code,
            # must remain byte-for-byte identical to the preserved producer.
            anchor="# Original Rmd chunk:  helpers"
            self.assertEqual(before[before.index(anchor):],after[after.index(anchor):])
            setup="# Original Rmd chunk:  data-loading"
            self.assertEqual(before[:before.index(setup)],after[:after.index(setup)])

    @unittest.skipUnless(shutil.which("Rscript"),"Rscript required for preserved transition function")
    def test_actual_transition_calculation_uses_only_nine_within_window_boundaries(self):
        # Execute the original R cost/aggregation code on selector output. Huge
        # late-block values would change the result if block 10->11 leaked in.
        text=(ROOT/"analysis/human/analysis_cleaned_data.Rmd").read_text()
        start=text.index("prep_transition_data <- function")
        end=text.index('no_context_tc <- prep_transition_data',start)
        function=windowed_transition_code(text[start:end])
        raw=task(offset=1)
        selected,_=window_cleaned(raw,raw)
        with tempfile.TemporaryDirectory() as directory:
            directory=Path(directory)
            selected.to_csv(directory/"input.csv",index=False)
            (directory/"test.R").write_text('suppressPackageStartupMessages(library(tidyverse))\n'+function+'''
df<-read.csv("input.csv")
result<-prep_transition_data(df,"Maze")
stopifnot(nrow(result$sequences)==90, nrow(result$boundaries)==9,
 identical(result$boundaries$trial_pos,1:9),
 all(abs(result$boundaries$transition_cost-80)<1e-8),
 result$participants$n_boundaries==9)
''')
            run=subprocess.run(["Rscript","--vanilla","test.R"],cwd=directory,capture_output=True,text=True)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)


if __name__=="__main__":
    unittest.main()
