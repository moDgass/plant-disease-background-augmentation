import unittest

import numpy as np

from scripts.audit_masks import composite, derive_mask
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from prepare_masks import conservative_mask
from audit_masks import ROOT, read_training_rows, segmented_path
from PIL import Image


class MaskTests(unittest.TestCase):
    def test_composite_preserves_foreground(self):
        original = np.arange(60, dtype=np.uint8).reshape((4, 5, 3))
        background = np.full_like(original, 100)
        mask = np.zeros((4, 5), dtype=bool)
        mask[1:3, 1:4] = True
        result = composite(original, mask, background)
        np.testing.assert_array_equal(result[mask], original[mask])
        np.testing.assert_array_equal(result[~mask], background[~mask])

    def test_dimension_mismatch_fails(self):
        with self.assertRaises(ValueError):
            derive_mask(np.zeros((4, 4, 3)), np.zeros((5, 5, 3)))

    def test_empty_segmentation_is_not_approved(self):
        rgb = np.zeros((32, 32, 3), dtype=np.uint8)
        _, status = derive_mask(rgb, rgb)
        self.assertTrue(status.startswith("implausible_foreground_fraction"))

    def test_convex_hull_recovers_missing_interior(self):
        rgb = np.full((100, 100, 3), 140, dtype=np.uint8)
        seg = np.zeros_like(rgb)
        seg[25:75, 25:75] = 100
        rgb[25:75, 25:75] = 100
        seg[35:55, 35:55] = 0
        mask, status, _ = conservative_mask(rgb, seg)
        self.assertEqual(status, "eligible")
        self.assertTrue(mask[45, 45])

    def test_known_source_failures(self):
        ids = {"68e8df20bebec3dade74", "7be8f21d16a41b14b3e2"}
        try:
            rows = {r["id"]: r for r in read_training_rows() if r["id"] in ids}
        except FileNotFoundError:
            self.skipTest("Frozen local source data not available")
        if set(rows) != ids or any(not segmented_path(r).is_file() for r in rows.values()):
            self.skipTest("Local segmented source examples not available")
        for image_id, row in rows.items():
            with Image.open(ROOT / row["local_path"]) as image:
                rgb = np.asarray(image.convert("RGB"))
            with Image.open(segmented_path(row)) as image:
                segmented = np.asarray(image.convert("RGB"))
            mask, status, _ = conservative_mask(rgb, segmented)
            if image_id == "68e8df20bebec3dade74":
                old, _ = derive_mask(rgb, segmented)
                self.assertFalse(old[95, 85])
                self.assertTrue(mask[95, 85])
                self.assertEqual(status, "eligible")
            else:
                self.assertEqual(status, "dark_region_outside_mask")


if __name__ == "__main__":
    unittest.main()
