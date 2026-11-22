# Fix transient CLI test failure

## Context

- Synthetic demo task for a Python 3.11 command-line project.
- Two tests shared a temporary output directory and failed intermittently.

## Verified facts

- Running tests serially passed.
- Running tests together reproduced the conflict.
- Each test used the same literal directory name.

## Commands or source references

```text
python -m unittest discover -s tests -v
test_cli.py: uses "tmp-output"
test_export.py: also uses "tmp-output"
```

## Outcome

- Replaced the shared path with a per-test `TemporaryDirectory`.
- Re-ran the suite three times; all runs passed.

## Failures and caveats

- Retrying the original test was not a fix because the path race remained.
- This result applies only to the synthetic demo; verify the real project before
  reusing the exact patch.

## Reuse notes

- Check for shared test fixtures before blaming nondeterministic library code.
