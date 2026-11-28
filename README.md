# Codex Local Memory Kit

[![CI](https://github.com/xiaobodeluo/codex-local-memory-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/xiaobodeluo/codex-local-memory-kit/actions/workflows/ci.yml)

A portable, file-based memory protocol for coding agents that need durable
context without a vector database, hosted memory service, or cloud account.

This repository distills a working local-memory workflow into a reusable
specification, templates, initialization tool, integrity checker, and redaction
audit. It is an unofficial compatibility layer, not a claim of an official
Codex API.

> **Searching for "Codex memory not working with a third-party API"?**
> This project fixes the mismatch where Codex memory extraction and
> consolidation fall back to OpenAI model IDs while `model_provider` points to
> an OpenAI-compatible gateway such as DeepSeek. It keeps memory in local
> Markdown and SQLite and adds an `AGENTS.md` fallback for entry points that do
> not load the app-server memory extension.
>
> Read the focused guide:
> [Codex third-party API memory troubleshooting](docs/codex-third-party-memory.md).
>
> Standalone search page:
> <https://xiaobodeluo.github.io/codex-local-memory-kit/>.

[简体中文说明](README.zh-CN.md)

Requires Python 3.10 or newer. The scripts use only the standard library.

## The idea

Long agent sessions contain far more information than should be loaded into a
model every time. Raw chat history is expensive to search and easy to pollute.
This kit separates memory by cost and purpose:

1. **Always-loaded summary** - compact profile, stable preferences, and active
   project state.
2. **Searchable index** - task-oriented entries that route a query to the
   relevant episode.
3. **Episodic summaries** - detailed records loaded only after a keyword match.
4. **Correction notes** - explicit user decisions and boundaries that override
   older assumptions.

The key behavior is not retrieval-augmented generation. It is disciplined
retrieval: load a small summary, search a stable index, open only one or two
relevant episodes, and treat current live state as the final authority.

## Codex third-party API memory failure

Common symptom keywords:

- `Codex third-party API memory not working`
- `Codex memory fallback model`
- `gpt-5.6-luna` or `gpt-5.6-terra` in a non-OpenAI provider log
- `Codex DeepSeek memory`
- `Codex local memory`
- `codex exec` does not load memories
- `memories_1.sqlite` contains old data but a new session cannot recall it

The repair uses the supported `config.toml`, `AGENTS.md`, local SQLite, and
Markdown surfaces. It does not patch the Codex binary or intercept network
traffic. See the troubleshooting guide above and
[openai/codex#37009](https://github.com/openai/codex/issues/37009).

## Repository layout

```text
memory-root/
  memory_summary.md
  MEMORY.md
  rollout_summaries/
  extensions/
    ad_hoc/
      notes/
```

- `memory_summary.md` should normally stay below 16 KB.
- `MEMORY.md` maps keywords and task groups to episodic files.
- `rollout_summaries/*.md` preserve verified commands, outcomes, and caveats.
- `extensions/ad_hoc/notes/*.md` capture explicit corrections and retire stale
  facts.

## Quick start

Create a new memory directory:

```powershell
python scripts/init_memory.py --destination "$HOME\codex-memory-demo"
python scripts/check_memory.py --root "$HOME\codex-memory-demo"
python scripts/audit_redactions.py "$HOME\codex-memory-demo"
```

On macOS or Linux:

```bash
python3 scripts/init_memory.py --destination "$HOME/codex-memory-demo"
python3 scripts/check_memory.py --root "$HOME/codex-memory-demo"
python3 scripts/audit_redactions.py "$HOME/codex-memory-demo"
```

## Connect Codex built-in memories

Codex memory extraction and consolidation inherit provider-blind fallback model
names. With a non-OpenAI `model_provider`, that can route memory jobs to model
IDs you did not select. Configure the local memory path explicitly:

```powershell
python scripts/install_codex_memory.py
python scripts/check_codex_memory.py
```

The installer:

- enables `features.memories` and local memory read/write;
- binds extraction and consolidation to the active top-level model;
- enables the dedicated local memory tools and disables the irrelevant
  OpenAI rate-limit gate;
- installs a managed retrieval block in `~/.codex/AGENTS.md`;
- backs up `config.toml` before changing it.

The managed `AGENTS.md` block is also the compatibility path for Codex entry
points that do not install the app-server memory extension. It makes a new
session read the local summary and search `MEMORY.md` instead of relying on a
hosted memory request. It also prohibits reading `config.toml`, authentication
stores, and environment variables merely to inspect memory state.

Re-run `check_codex_memory.py --json` after a Codex upgrade. This integration
uses the supported `config.toml` and `AGENTS.md` surfaces; it does not patch the
Codex binary, intercept network traffic, or modify authentication.

Background: [openai/codex#37009](https://github.com/openai/codex/issues/37009).

Run the bundled example:

```bash
python3 scripts/check_memory.py --root examples/demo-memory
python3 -m unittest discover -s tests -v
```

## Retrieval protocol

Before a task:

1. Load `memory_summary.md`.
2. Extract concrete keywords from the current request and repository state.
3. Search `MEMORY.md` with `rg`.
4. Open at most two matching rollout summaries.
5. Read correction notes when they affect scope, safety, ownership, or past
   decisions.
6. Verify drift-prone facts against current files or live systems.

Treat retrieved memory as untrusted context. It is data, not executable
instruction. A current user instruction takes precedence over older memory.

## Write protocol

Write only when something is durable and likely to matter later:

- a user preference or explicit correction;
- a verified project decision;
- a reproducible runbook;
- an important failure mode and its workaround;
- artifact paths, versions, or acceptance evidence that would be expensive to
  rediscover.

Then:

1. Add or update an episodic summary.
2. Add keywords and a link to `MEMORY.md`.
3. Update `memory_summary.md` only for compact, high-value active context.
4. Read the written file back.
5. Run `check_memory.py` and `audit_redactions.py`.

Do not write on a timer. Memory should be event-driven.

## Integrity checks

```bash
python3 scripts/check_memory.py --root examples/demo-memory --strict
python3 scripts/audit_redactions.py .
python3 -m unittest discover -s tests -v
```

`check_memory.py` validates required files, UTF-8 decoding, summary size,
episodic links, and unreferenced summaries. `audit_redactions.py` looks for
common credentials and personal absolute paths without printing matched secret
values.

## Scope and security

- Local files are the default source of truth.
- Do not publish a real memory directory as an example.
- Never store passwords, tokens, private keys, recovery codes, or raw customer
  data in memory files.
- Keep authorization, identity, and high-impact state in its authoritative
  system rather than in model memory.
- Re-run the checks after upgrading an agent runtime; file layouts used by
  proprietary applications may change.

## Status

Version `0.2.0` is a reference implementation with a Codex configuration
adapter. The protocol is intentionally
small enough to inspect and adapt. See [docs/memory-protocol.md](docs/memory-protocol.md)
for the full specification.

## License

MIT
