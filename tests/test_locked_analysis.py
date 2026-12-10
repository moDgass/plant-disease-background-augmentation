import csv
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from sklearn.metrics import f1_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import analyze_locked_predictions as analysis


class LockedAnalysisTests(unittest.TestCase):
    def test_stratified_groups_and_paired_identical_predictions(self):
        cohort = [{"id": f"{label}_{i}", "label": label, "group_id": f"{label}_{i // 2}"}
                  for label in analysis.CLASSES for i in range(4)]
        weights, groups = analysis.cluster_weights(cohort, np.random.default_rng(42))
        y = np.array([analysis.CLASSES.index(row["label"]) for row in cohort])
        scores = analysis.bootstrap_scores(y, y, weights, groups)
        np.testing.assert_array_equal(scores, np.ones(analysis.BOOTSTRAPS))
        np.testing.assert_array_equal(scores - scores, np.zeros(analysis.BOOTSTRAPS))
        self.assertTrue(np.all(weights.sum(axis=1) == 8))

    def test_group_spanning_classes_is_rejected(self):
        rows = [{"label": label, "group_id": "same"} for label in analysis.CLASSES]
        with self.assertRaisesRegex(ValueError, "spans classes"):
            analysis.cluster_weights(rows, np.random.default_rng(42))

    def test_weighted_bootstrap_f1_matches_sklearn(self):
        y = np.array([0, 0, 1, 1, 2, 2, 3, 3])
        pred = np.array([0, 1, 1, 2, 2, 0, 3, 1])
        groups = np.array([0, 0, 1, 1, 2, 2, 3, 3])
        weights = np.array([[2, 1, 3, 1], [1, 2, 1, 2]])
        actual = analysis.bootstrap_scores(y, pred, weights, groups)
        expected = [f1_score(y, pred, labels=list(range(4)), average="macro", zero_division=0,
                             sample_weight=weights[i, groups]) for i in range(len(weights))]
        np.testing.assert_allclose(actual, expected)

    def test_duplicate_prediction_ids_rejected(self):
        cohort = [{"id": "a", "label": "early_blight"}, {"id": "b", "label": "late_blight"}]
        fields = ["id", "split", "label", "prediction"] + [f"prob_{c}" for c in analysis.CLASSES]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "predictions.csv"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(fields)
                writer.writerow(["a", "holdout", "early_blight", "early_blight", 1, 0, 0, 0])
                writer.writerow(["a", "holdout", "early_blight", "early_blight", 1, 0, 0, 0])
            with self.assertRaisesRegex(ValueError, "duplicate"):
                analysis.read_predictions(path, "holdout", cohort)


if __name__ == "__main__":
    unittest.main()
