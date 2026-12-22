# Phase 16 — Optional Adobe integration

Status: design contract only; no installed Adobe application has been controlled or tested.

## Bridge architecture

Keep the free FFmpeg path independent. Use a local Premiere Pro adapter based on supported UXP APIs and an After Effects adapter based on supported scripting interfaces. Verify installed application versions and supported operations before enabling either adapter. Do not assume every timeline or effect operation is exposed.

## Minimum capability contract

- Detect application and adapter availability; report unsupported operations.
- Import authorized local media without modifying originals.
- Create a new editable project or sequence, never overwrite an existing project.
- Translate validated timeline ranges, track placement and transforms into supported operations.
- Create an editable After Effects composition for supported titles and callouts.
- Return actual project paths and operation results; never fabricate success.
- Render a versioned preview and require explicit approval of its exact bytes before final export.

## Security and privacy

Local-only by default. No arbitrary shell commands or script evaluation from media metadata, user project files or model output. Allowlist adapter operations, validate paths and numeric parameters, and require separate authorization for installations, external uploads and destructive operations. Adobe licenses are separate and optional.

## Acceptance gates

1. Unit tests for validated timeline translation and unsupported capability handling.
2. Integration test on an installed supported Premiere version with authorized sample footage.
3. Integration test on an installed supported After Effects version with editable composition.
4. Verify actual project files, playback, original-media integrity and approval enforcement.
5. Document supported versions and remaining limitations.

Until these gates pass, label Adobe integration experimental or unavailable, not complete.
