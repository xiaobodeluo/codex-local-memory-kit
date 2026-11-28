from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.install_codex_memory import GUIDANCE_END, GUIDANCE_START, install
from scripts.toml_compat import _loads_fallback


class CodexMemoryInstallerTests(unittest.TestCase):
    def write_config(self, root: Path, text: str) -> Path:
        path = root / ".codex" / "config.toml"
        path.parent.mkdir(parents=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_existing_sections_are_updated_without_provider_secret_changes(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            path = self.write_config(
                root,
                """model = "third-party-model"
model_provider = "gateway"

[model_providers.gateway]
name = "Gateway"
base_url = "https://example.invalid/v1"
experimental_bearer_token = "redacted"

[features]
memories = false

[memories]
generate_memories = false
use_memories = false
extract_model = "third-party-model"
consolidation_model = "third-party-model"
""",
            )
            result = install(path, None, None, False)
            text = path.read_text(encoding="utf-8")
            self.assertTrue(result["changed"])
            self.assertIn("experimental_bearer_token = \"redacted\"", text)
            self.assertIn("memories = true", text)
            self.assertIn("generate_memories = true", text)
            self.assertIn("use_memories = true", text)
            self.assertIn("dedicated_tools = true", text)
            self.assertIn("min_rate_limit_remaining_percent = 0", text)

    def test_missing_sections_are_created_and_model_is_explicit(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            path = self.write_config(
                root,
                """model = "deepseek-chat"
model_provider = "deepseek"
""",
            )
            install(path, None, None, False)
            text = path.read_text(encoding="utf-8")
            self.assertIn("[features]\nmemories = true", text)
            self.assertIn("[memories]", text)
            self.assertIn('extract_model = "deepseek-chat"', text)
            self.assertIn('consolidation_model = "deepseek-chat"', text)
            self.assertTrue((path.parent / "memories" / "MEMORY.md").exists())
            self.assertTrue((path.parent / "memories" / "memory_summary.md").exists())
            guidance = (path.parent / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn(GUIDANCE_START, guidance)
            self.assertIn(GUIDANCE_END, guidance)

    def test_dry_run_does_not_write(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            original = """model = "m"
model_provider = "gateway"
"""
            path = self.write_config(root, original)
            result = install(path, None, None, True)
            self.assertTrue(result["changed"])
            self.assertEqual(path.read_text(encoding="utf-8"), original)

    def test_python_310_fallback_reads_relevant_config(self) -> None:
        parsed = _loads_fallback(
            """model = "deepseek-flash"
model_provider = "deepseek"

[features]
memories = true

[memories]
extract_model = "deepseek-flash"
consolidation_model = 'deepseek-flash'
min_rate_limit_remaining_percent = 0
"""
        )
        self.assertEqual(parsed["model"], "deepseek-flash")
        self.assertEqual(parsed["model_provider"], "deepseek")
        self.assertTrue(parsed["features"]["memories"])
        self.assertEqual(parsed["memories"]["consolidation_model"], "deepseek-flash")
        self.assertEqual(parsed["memories"]["min_rate_limit_remaining_percent"], 0)

    def test_guidance_block_is_idempotent_and_preserves_existing_rules(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            path = self.write_config(
                root,
                """model = "m"
model_provider = "gateway"
""",
            )
            agents = path.parent / "AGENTS.md"
            agents.write_text("# Existing\n\nKeep this.\n", encoding="utf-8")
            install(path, None, None, False)
            once = agents.read_text(encoding="utf-8")
            result = install(path, None, None, False)
            twice = agents.read_text(encoding="utf-8")
            self.assertFalse(result["guidance_changed"])
            self.assertEqual(once, twice)
            self.assertIn("Keep this.", twice)
            self.assertEqual(twice.count(GUIDANCE_START), 1)
            self.assertTrue(list(path.parent.glob("AGENTS.md.bak-memory-kit-*")))


if __name__ == "__main__":
    unittest.main()
