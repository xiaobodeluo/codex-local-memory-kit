from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from audit_redactions import scan  # noqa: E402


class AuditRedactionsTests(unittest.TestCase):
    def test_demo_has_no_findings(self) -> None:
        findings, scanned = scan(REPO_ROOT / "examples" / "demo-memory")
        self.assertEqual(findings, [])
        self.assertGreater(scanned, 0)

    def test_placeholder_paths_are_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "example.md").write_text(
                "C:\\Users\\<user>\\project\n/home/<user>/project\n",
                encoding="utf-8",
            )

            findings, _ = scan(root)

            self.assertEqual(findings, [])

    def test_windows_user_path_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "unsafe.md").write_text(
                "C:\\Users\\real-person\\secret-project\n", encoding="utf-8"
            )

            findings, _ = scan(root)

            self.assertEqual(
                [finding.kind for finding in findings], ["windows-user-path"]
            )


if __name__ == "__main__":
    unittest.main()
