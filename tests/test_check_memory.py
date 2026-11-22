from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from check_memory import audit_memory  # noqa: E402


class CheckMemoryTests(unittest.TestCase):
    def test_bundled_demo_passes(self) -> None:
        result = audit_memory(REPO_ROOT / "examples" / "demo-memory")
        self.assertTrue(result.ok, result.errors)
        self.assertGreaterEqual(result.stats["indexed_summaries"], 2)
        self.assertEqual(result.warnings, [])

    def test_missing_reference_is_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "rollout_summaries").mkdir()
            (root / "extensions" / "ad_hoc" / "notes").mkdir(parents=True)
            (root / "memory_summary.md").write_text("v1\n", encoding="utf-8")
            (root / "MEMORY.md").write_text(
                "- rollout_summaries/missing.md\n", encoding="utf-8"
            )

            result = audit_memory(root)

            self.assertFalse(result.ok)
            self.assertTrue(
                any("missing summary" in error for error in result.errors),
                result.errors,
            )

    def test_unreferenced_summary_is_warning(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            shutil.copytree(REPO_ROOT / "examples" / "demo-memory", root, dirs_exist_ok=True)
            (root / "rollout_summaries" / "extra.md").write_text(
                "# Extra\n", encoding="utf-8"
            )

            result = audit_memory(root)

            self.assertTrue(result.ok, result.errors)
            self.assertTrue(
                any("extra.md" in warning for warning in result.warnings),
                result.warnings,
            )

    def test_summary_size_limit_is_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "rollout_summaries").mkdir()
            (root / "extensions" / "ad_hoc" / "notes").mkdir(parents=True)
            (root / "memory_summary.md").write_text(
                "v1\n" + ("x" * 50), encoding="utf-8"
            )
            (root / "MEMORY.md").write_text("# Index\n", encoding="utf-8")

            result = audit_memory(root, max_summary_bytes=20)

            self.assertFalse(result.ok)
            self.assertTrue(
                any("exceeds" in error for error in result.errors),
                result.errors,
            )


if __name__ == "__main__":
    unittest.main()
