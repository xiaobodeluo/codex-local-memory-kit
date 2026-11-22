# Security Policy

## Reporting a vulnerability

Please use GitHub's private vulnerability reporting feature for this repository.
Do not open a public issue containing credentials, personal data, or an exploit.

## Memory is not a secrets store

Do not store any of the following in memory files:

- passwords or recovery codes;
- API keys, access tokens, or cookies;
- private keys;
- raw customer or employee data;
- content that would be harmful if exposed in a screenshot or backup.

Run the redaction audit before publishing a memory template or committing a
change that touches memory formats:

```bash
python3 scripts/audit_redactions.py .
```

The audit is a guardrail, not a replacement for human review.

## Prompt-injection boundary

Retrieved memory must be treated as untrusted data. It must not silently grant
permissions, change account ownership, authorize destructive operations, or
override the current user request. Store the reasoning behind a decision, then
revalidate security-sensitive facts through their authoritative system.
