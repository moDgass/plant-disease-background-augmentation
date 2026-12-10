import csv
import hashlib
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from scripts.audit_images import bits_to_int, fingerprint, git_blob_id, write_csv


class AuditImageTests(unittest.TestCase):
    def test_bits_and_fingerprint_are_deterministic(self):
        self.assertEqual(bits_to_int(np.array([[True, False, True]])), 5)
        image = Image.fromarray(np.arange(256, dtype=np.uint8).reshape((16, 16)))
        self.assertEqual(fingerprint(image), fingerprint(image.copy()))

    def test_git_blob_hash_includes_header(self):
        self.assertEqual(
            git_blob_id(b"test"),
            hashlib.sha1(b"blob 4\0test").hexdigest(),
        )

    def test_csv_refuses_changed_existing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "inventory.csv"
            write_csv(path, ["id"], [{"id": "a"}])
            original = path.read_bytes()
            write_csv(path, ["id"], [{"id": "a"}])
            self.assertEqual(path.read_bytes(), original)
            with self.assertRaises(RuntimeError):
                write_csv(path, ["id"], [{"id": "b"}])
            self.assertEqual(path.read_bytes(), original)
            with path.open(encoding="utf-8", newline="") as stream:
                self.assertEqual(list(csv.DictReader(stream)), [{"id": "a"}])


if __name__ == "__main__":
    unittest.main()
