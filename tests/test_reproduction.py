from pathlib import Path
import tempfile
import unittest
import contextlib
import io
from unittest.mock import patch

from repro.common import ROOT, ReproductionError, read_json, sha256
from repro.r_runner import chunks, portable_text, prepare_human, prepare_srn_statistics
from repro.stages import compare_csv


class ReproductionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)

    def compare(self, expected, actual):
        a, b = self.path / "a.csv", self.path / "b.csv"
        a.write_text(expected)
        b.write_text(actual)
        return compare_csv(a, b)

    def test_build_directory_cannot_overwrite_scientific_inputs(self):
        from repro.reviewer import main
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as result:
                main(["figure-3", "--build", str(ROOT / "data")])
        self.assertEqual(result.exception.code, 2)

    def test_numeric_comparison_rejects_changed_result(self):
        self.assertFalse(self.compare("N,BIC\n180,2708.214849\n", "N,BIC\n180,2709.214849\n")["pass"])

    def test_numeric_comparison_rejects_missing_rows(self):
        self.assertFalse(self.compare("N\n180\n90\n", "N\n180\n")["pass"])

    def test_numeric_comparison_rejects_new_missing_value(self):
        self.assertFalse(self.compare("BIC\n2708\n", "BIC\nNA\n")["pass"])

    def test_round_trip_allows_only_declared_floating_error(self):
        self.assertTrue(self.compare("x,label\n0.1,A\n", "x,label\n0.10000000000000002,A\n")["pass"])

    def test_missing_text_is_not_equal_to_a_context_label(self):
        self.assertFalse(self.compare("other\nMaze\n", "other\nNA\n")["pass"])

    def test_portable_path_adapter_handles_windows_and_mac(self):
        source = '''x <- read_csv("C:/Users/old/Box/V4Context/data/a.csv")
y <- read_csv("/Users/old/Box/FTT-RI-Controls/data/b.csv")'''
        result, changes = portable_text(source, self.path)
        self.assertIn(str(self.path / "data/a.csv"), result)
        self.assertIn(str(self.path / "ftt-control/data/b.csv"), result)
        self.assertNotIn("/Users/old", result)
        self.assertEqual(len(changes), 2)

    def test_human_forward_reference_fix_retains_all_statements(self):
        original = ROOT / "analysis/human/human_state_space_corrected.Rmd"
        code = "\n".join(c for _, c in chunks(original.read_text()))
        fixed = prepare_human(code)
        # Only reorders the existing invocation. Every nonblank line remains.
        self.assertEqual(sorted(l for l in code.splitlines() if l.strip()),
                         sorted(l for l in fixed.splitlines() if l.strip()))
        self.assertLess(fixed.index("select_training_blocks <- function"),
                        fixed.index("no_context <- if"))


    def test_null_model_name_is_not_an_empty_value(self):
        self.assertFalse(self.compare("variant,BIC\nnull,100\n", "variant,BIC\n,100\n")["pass"])

    def test_srn_forward_reference_fix_retains_scientific_statements(self):
        original = ROOT / "analysis/srn/analysis_SRN.Rmd"
        code = "\n".join(c for _, c in chunks(original.read_text()))
        fixed = prepare_srn_statistics(code)
        self.assertEqual(sorted(l for l in code.splitlines() if l.strip()),
                         sorted(l for l in fixed.splitlines() if l.strip()))
        self.assertLess(fixed.index("switch_units_srn <- switch_units %>%"),
                        fixed.index("switch_units_srn_2x2 <- switch_units_srn %>%"))


    def test_source_version_guard_rejects_changed_scientific_source(self):
        from repro.versions import source_versions
        selection = read_json(ROOT / "config/source_selection.json")
        selection["selected"][0]["sha256"] = "incorrect"
        with patch("repro.versions.read_json", return_value=selection):
            with self.assertRaises(ReproductionError):
                source_versions(self.path)
        failed = [item for item in read_json(self.path / "source-versions.json")["checks"] if not item["pass"]]
        self.assertEqual(len(failed), 1)
        self.assertEqual(failed[0]["role"], "selected")

    def test_source_version_guard_rejects_unreviewed_alternatives(self):
        from repro.versions import source_versions
        selection = {"selected": [], "inactive_alternatives": []}
        with patch("repro.versions.read_json", return_value=selection):
            with self.assertRaises(ReproductionError):
                source_versions(self.path)

    def test_study_config_matches_original_model_constants(self):
        from srn import config
        study = read_json(ROOT / "config/study.json")["srn"]
        self.assertEqual(study["sequence"], config.FIXED_SEQUENCE)
        self.assertEqual(study["vocab_size"], config.VOCAB_SIZE)
        self.assertEqual(study["hidden_dim"], config.RICH_CONFIG.hidden_dim)
        self.assertEqual(study["learning_rate"], config.RICH_CONFIG.learning_rate)
        self.assertEqual(study["sigma"], config.RICH_CONFIG.sigma)
        self.assertEqual(study["weight_scales"], [config.POOR_CONFIG.init_scale, config.RICH_CONFIG.init_scale])


if __name__ == "__main__":
    unittest.main()
