# Maintenance and reliability policy

Status: design requirements, not implemented.

- Run cross-platform CI for every change; include unit, integration, render and regression tests.
- Monitor dependency security advisories and propose bounded updates; pin dependencies and verify licenses.
- Use local crash recovery, atomic project saves, checkpoints, bounded retries and resource-aware render queues.
- Preserve source media; never silently delete user files or bypass preview approval.
- Collect diagnostics locally by default; remote telemetry requires opt-in and redaction.
- Stage updates, verify signatures/checksums, test compatibility, and retain a rollback path. Never silently install unverified code.
- Automated fixes should use isolated branches and tests; require human review for security-sensitive, destructive or breaking changes.
- Track performance against representative hardware and footage; no zero-crash or zero-lag guarantee.
- Publish truthful release notes, known issues and updated manuals. Maintenance depends on available infrastructure, permissions and maintainers; lifetime service is not guaranteed.
