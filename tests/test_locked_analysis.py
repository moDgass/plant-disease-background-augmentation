import csv
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from sklearn.metrics import f1_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import analyze_locked_predictions as analysis
from verify_evidence import verify_evidence


class LockedAnalysisTests(unittest.TestCase):
    def test_evidence_verifier_rejects_modified_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "prediction.csv").write_bytes(b"original")
            digest = hashlib.sha256(b"original").hexdigest()
            (root / "SHA256SUMS").write_text(f"{digest}  prediction.csv\n", encoding="utf-8")
            self.assertEqual(verify_evidence(root), 1)
            (root / "prediction.csv").write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                verify_evidence(root)

    def test_published_evidence_reproduces_locked_metrics_without_images(self):
        root = Path(__file__).resolve().parents[1]
        canonical = root / "evidence" / "outputs" / "locked_evaluation_20261127" / "analysis_final"
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "analysis"
            subprocess.run(
                [sys.executable, str(root / "scripts" / "analyze_locked_predictions.py"),
                 "--evidence-root", str(root / "evidence"), "--skip-error-images", "--out", str(output)],
                cwd=root, check=True, capture_output=True, text=True,
            )
            for name in ("model_comparison.csv", "per_class.csv", "confusion_matrices.json",
                         "paired_comparisons.json", "matched_errors.csv", "selected_error_examples.json"):
                with self.subTest(name=name):
                    self.assertEqual((output / name).read_text(encoding="utf-8"),
                                     (canonical / name).read_text(encoding="utf-8"))
            self.assertFalse((output / "matched_error_examples.png").exists())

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
