import csv
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cnn
from prepare_masks import METHOD


class InventoryTests(unittest.TestCase):
    def test_inventory_integrity_and_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "manifest.csv"
            manifest.write_bytes(b"manifest")
            masks = root / "masks"
            masks.mkdir()
            (masks / "one.png").write_bytes(b"mask")
            inventory = root / "inventory.csv"
            rows = [{"id": "one", "label": "early_blight", "status": "eligible",
                     "mask_sha256": hashlib.sha256(b"mask").hexdigest()},
                    {"id": "two", "label": "late_blight", "status": "mask_too_large", "mask_sha256": ""}]

            def save(items):
                with inventory.open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
                    writer.writeheader()
                    writer.writerows(items)
                summary = {"method": METHOD, "manifest_sha256": hashlib.sha256(b"manifest").hexdigest(),
                           "inventory_sha256": hashlib.sha256(inventory.read_bytes()).hexdigest()}
                (root / "summary.json").write_text(json.dumps(summary), encoding="utf-8")

            train = [{"id": "one", "label": "early_blight"}, {"id": "two", "label": "late_blight"}]
            with patch.object(cnn, "MANIFEST", manifest):
                save(rows)
                self.assertEqual(list(cnn.read_eligibility(root, train)), ["one"])
                (masks / "one.png").write_bytes(b"stale")
                with self.assertRaisesRegex(ValueError, "Mask hash mismatch"):
                    cnn.read_eligibility(root, train)
                (masks / "one.png").write_bytes(b"mask")
                save(rows + [rows[0]])
                with self.assertRaisesRegex(ValueError, "duplicate"):
                    cnn.read_eligibility(root, train)
                save(rows[:1])
                with self.assertRaisesRegex(ValueError, "missing 1"):
                    cnn.read_eligibility(root, train)


if __name__ == "__main__":
    unittest.main()
