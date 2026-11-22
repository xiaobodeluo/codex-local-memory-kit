# Contributing

Contributions are welcome.

Before opening a pull request:

```bash
python3 -m unittest discover -s tests -v
python3 scripts/check_memory.py --root examples/demo-memory --strict
python3 scripts/audit_redactions.py .
```

Guidelines:

- Keep the protocol file-based and usable without a database.
- Do not add mandatory cloud services or proprietary dependencies.
- Use synthetic data in tests and examples.
- Do not include real user profiles, machine paths, credentials, or private
  project data.
- Keep `memory_summary.md` templates compact.
- Document behavioral changes and compatibility implications.

Small, focused changes are preferred. If a change alters the file layout, update
the specification, templates, examples, and tests together.
