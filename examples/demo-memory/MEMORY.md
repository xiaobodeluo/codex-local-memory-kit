# Task Group: Demo software maintenance

scope: Synthetic examples for the local-memory protocol.
applies_to: The demo CLI workspace and its automated tests.
reuse_rule: Re-read current source and tests before applying an old command.

## Task: Fix transient CLI test failure

### rollout_summary_files

- rollout_summaries/2026-01-15T09-30-00-demo-reversible-cli-fix.md

### keywords

- demo-cli
- flaky-test
- temporary-directory
- reversible-change

### learnings

- The failure came from a shared temporary path; isolated per-test directories
  made the result deterministic.

## Task: Retire cloud sync experiment

### rollout_summary_files

- rollout_summaries/2026-01-16T14-10-00-demo-retire-cloud-sync.md

### keywords

- local-only
- cloud-sync
- retirement

### learnings

- The protocol remains local-only unless the user explicitly changes scope.
