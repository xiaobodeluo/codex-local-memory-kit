# Codex Third-Party API Memory Fix

## Codex 第三方 API 记忆失效

This guide is for Codex users who connect `model_provider` to a non-OpenAI or
OpenAI-compatible API and find that Codex built-in memories no longer work
across sessions.

Relevant searches and symptoms:

- Codex third-party API memory not working
- Codex memory fallback model
- Codex non-OpenAI provider memory
- Codex DeepSeek memory
- Codex OpenRouter memory
- Codex local memory
- `gpt-5.6-luna`
- `gpt-5.6-terra`
- `memories_1.sqlite` has data but a new session cannot recall it
- `codex exec` does not load built-in memories

## Why it fails

Codex memory has two write stages:

1. rollout extraction;
2. global consolidation.

When `memories.extract_model` and `memories.consolidation_model` are not set,
older Codex builds can select provider-blind OpenAI fallback model names. A
third-party gateway may not expose those model IDs, so the memory jobs fail even
though the active coding model works normally.

The upstream report is
[openai/codex#37009](https://github.com/openai/codex/issues/37009).

## Apply the fix

```powershell
python scripts/install_codex_memory.py
python scripts/check_codex_memory.py
```

The installer binds memory extraction and consolidation to the active top-level
model and enables the local memory tools. It also installs a managed
`~/.codex/AGENTS.md` block so entry points without the app-server extension can
retrieve the local summary and search `MEMORY.md`.

Restart Codex after changing the configuration. A new app-server process is
required even though the managed `AGENTS.md` block can take effect in the next
session immediately.

## Verify

```powershell
python scripts/check_codex_memory.py --json
```

Expected checks:

- `feature_enabled` is true;
- extraction and consolidation models match the active provider;
- dedicated local memory tools are enabled;
- `memory_summary.md` and `MEMORY.md` exist;
- `memories_1.sqlite` reports `integrity: ok`;
- completed `memory_stage1` and `memory_consolidate_global` jobs are visible.

Then start a persistent, non-ephemeral Codex session and ask a question that
cannot be answered from the current files. Confirm that it reads
`~/.codex/memories/MEMORY.md` and only the relevant rollout summaries.

## What this does not do

- It does not patch the Codex binary.
- It does not intercept network traffic.
- It does not change authentication or provider credentials.
- It does not make private memory data available to the public repository.

The project is an unofficial compatibility layer. Re-run the checker after
upgrading Codex because configuration and internal memory layouts can change.
