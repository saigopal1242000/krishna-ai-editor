# Security policy

KRISHNA AI EDITOR is a development prototype, not a security-certified product. No production version is currently supported.

## Reporting vulnerabilities

Use GitHub private vulnerability reporting if enabled on this repository. If unavailable, request a private reporting channel from the maintainer without posting exploit details, credentials, or private media in public issues. Include the affected version, impact, and safe reproduction details. Do not test against other users or their data.

## Release gates

- Validate untrusted media and paths; avoid shell interpolation and arbitrary AI-generated commands.
- Preserve original footage; bind export approval to the exact reviewed artifact.
- Restrict process privileges and isolate media processing where supported.
- Review dependency vulnerabilities, secrets, and CI permissions.
- Verify update signatures before installation; support rollback.
- Keep media and diagnostics local by default; redact sensitive logs.
- Test security regressions and document residual risks before release.
- Block stable releases with known critical vulnerabilities.

These are requirements, not claims of implemented controls. Branch protection, private vulnerability reporting, signed updates, sandboxing and independent security review must be verified separately.
