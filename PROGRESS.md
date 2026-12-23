# TRACE progress

## Completed

- Preserved the original main commit on branch `backup-before-agent`: `b51637ca8a5051d9c8a7840d5031eb6b4dd33a23`.
- Built the local-first CLI, input schema, synthetic example, packaging, C++17 companion, documentation, CI, security guidance, and Dependabot update checks.
- Added output safety: refuse to overwrite existing files unless `--force` is supplied and reject input/output path collisions.
- Made case-insensitive event/entity display deterministic across input order.
- Reject non-finite JSON and safely handle deeply nested JSON.
- Bound correlation output to 100,000 account pairs and 250,000 pair-to-reference entries.
- Added strict timezone-qualified ISO 8601 date-time validation and aligned the input JSON Schema with optional null values.
- Added stable SHA-256-derived correlation identifiers, an explicit matching-rule identifier, and an engine version in reports.
- Added a separate JSON Schema for correlation reports and tests that validate both schemas and the synthetic input/report.
- Expanded the suite from 32 to 34 tests; development dependencies now include Ruff and jsonschema with RFC 3339 date-time format support.
- Hosted CI run #9 passed all 10 lint, Ubuntu/Windows Python matrix, and C++17 jobs.
- Hosted CI run #10 for the preceding progress update also passed all 10 jobs.
- The current change set is prepared for commit review; a new CI run will verify this 1.2.0 update.

## Decisions and blockers

- TRACE is a local analysis aid; operators provide pseudonymous witness and entity references.
- Correlations require an exact shared `entity_ref` and `entity_type` within the same `event_ref`. They are review leads, not proof.
- Correlation IDs are stable references derived from the matching rule, event, account pair, and shared references. They do not prove evidence integrity or authenticity.
- No credibility, identity, guilt, risk, or suspicion score is generated.
- No server or external deployment target exists, so no deployment/live URL is applicable.
- The connected GitHub interface cannot create annotated tags or releases. The `backup-before-agent` branch points to the original commit; no tag or release is claimed.
- An independent local clone is still blocked by this environment's inability to resolve `github.com`. GitHub Actions performs clean checkouts and verified installation/tests, but that does not complete the separate README-only manual reproduction.
- Dependabot opened PR #1 (`actions/checkout` v4 to v7) and PR #2 (`actions/setup-python` v5 to v7). These major action upgrades remain unmerged pending separate review.

## Pending

- Verify the hosted CI run for this 1.2.0 change set.
- Perform a network-enabled fresh clone and repeat install/build/test using only the README.
- Create the annotated backup tag and release if tag creation becomes available.
- Review the two Dependabot major-version pull requests independently before merging.
