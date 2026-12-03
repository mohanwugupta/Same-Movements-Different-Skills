"""Regression checks for legacy-data migration and resumable sweep caches.

Run from the repository root with:
    python -m unittest discover -s tests -v
"""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from srn import param_landscape as landscape


def summary(*args, **kwargs):
    return {
        "final_loss": 0.2, "final_accuracy": 1.0, "learning_failure": False,
        "tc_loss_mean_switch": 0.3, "tc_accuracy_mean_switch": 0.0,
        "centroid_ctx_distance": 0.4, "weight_ratio_cx_in": 0.5,
    }


class RobustnessSweepTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name)

    def run_small(self, **kwargs):
        return landscape.run_learning_rate_sweep(
            self.output, learning_rates=[0.005], **kwargs)

    def test_legacy_csv_is_preserved_and_not_used_as_a_cache(self):
        path = self.output / "learning_rate_sweep.csv"
        legacy = "participant_id,model_type,global_step\nold,Rich,1\n"
        path.write_text(legacy)
        with patch.object(landscape, "_run_single_point", side_effect=summary) as worker:
            result = self.run_small(n_seeds=2)
        self.assertEqual(worker.call_count, 4)
        self.assertEqual(len(result), 4)
        saved = pd.read_csv(path)
        settings = pd.read_csv(self.output / "requests" / "learning_rate_sweep.csv")
        self.assertIn("tc_loss_mean_switch", saved.columns)
        self.assertEqual(len(saved), 4)
        self.assertNotIn("tc_loss_mean_switch", settings.columns)
        archived = list((self.output / "archive").glob("learning_rate_sweep_*.csv"))
        self.assertEqual(len(archived), 1)
        self.assertEqual(archived[0].read_text(), legacy)
        self.assertEqual(set(result.seed), {0, 1})
        self.assertFalse(result.duplicated(["model_type", "learning_rate", "seed"]).any())

    def test_matching_cache_is_reused_and_changed_requests_rerun(self):
        with patch.object(landscape, "_run_single_point", side_effect=summary) as worker:
            self.run_small(n_seeds=1)
            self.run_small(n_seeds=1)
            self.assertEqual(worker.call_count, 2)
            self.run_small(n_seeds=2)
            self.assertEqual(worker.call_count, 6)
            self.run_small(n_seeds=2, fixed_sequence=[0, 1, 0, 2])
            self.assertEqual(worker.call_count, 10)
            self.run_small(n_seeds=2, force_rerun=True, fixed_sequence=[0, 1, 0, 2])
            self.assertEqual(worker.call_count, 14)

    def test_interrupted_run_resumes_without_repeating_completed_networks(self):
        with patch.object(landscape, "_run_single_point",
                          side_effect=[summary(), RuntimeError("interrupted")]):
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                self.run_small(n_seeds=2)
        partial = pd.read_csv(self.output / "learning_rate_sweep.partial.csv")
        self.assertEqual(len(partial), 1)
        with patch.object(landscape, "_run_single_point", side_effect=summary) as worker:
            result = self.run_small(n_seeds=2)
        self.assertEqual(worker.call_count, 3)
        self.assertEqual(len(result), 4)
        self.assertFalse((self.output / "learning_rate_sweep.partial.csv").exists())

    def test_failed_seeds_are_excluded_and_empty_settings_retained_in_plot_summary(self):
        df = pd.DataFrame({
            "learning_rate": [0.001] * 4 + [0.01] * 2,
            "hidden_dim": [6] * 4 + [12] * 2,
            "seed": [0, 1, 0, 1, 0, 0],
            "weight_condition": ["Low scale"] * 2 + ["High scale"] * 2
                                + ["Low scale", "High scale"],
            "tc_loss_mean_switch": [1.0, 3.0, 100.0, 5.0, 100.0, 100.0],
            "learning_failure": [False, False, True, False, True, True],
        })
        result = landscape.plot_learning_rate_size_sweeps(df, df, self.output)
        lr = result[result.sweep_parameter == "learning_rate"]
        low = lr[(lr.weight_condition == "Low scale") & (lr.sweep_value == 0.001)].iloc[0]
        self.assertAlmostEqual(low["mean"], 2.0)
        self.assertAlmostEqual(low["sem"], 1.0)
        high = lr[(lr.weight_condition == "High scale") & (lr.sweep_value == 0.001)].iloc[0]
        self.assertEqual(high["mean"], 5.0)
        self.assertTrue(np.isnan(high["sem"]))
        empty = lr[lr.sweep_value == 0.01]
        self.assertTrue(empty["mean"].isna().all())
        self.assertTrue((empty.n_success == 0).all())
        self.assertTrue((self.output / "supp_learning_rate_size_sweeps.png").exists())


if __name__ == "__main__":
    unittest.main()
