# TRACE progress

## 1.3.0 development (2026-12-30)

- Added the `audit` command. It validates one bounded source-byte read, hashes those exact bytes, and emits aggregate counts without repeating account IDs, witness references, entity references, labels, or statement text.
- Added a strict audit-manifest JSON Schema and tests for byte digest correctness, summary counts, privacy exclusions, CLI output, and schema conformance.
- Aligned the Python package, CLI, C++ companion, and CMake project versions at 1.3.0.
- Local fresh-clone verification is unavailable in this environment because `github.com` DNS resolution failed. Hosted PR CI is required before this milestone can be considered validated.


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
- Expanded the suite from 32 to 34 tests; development dependencies include Ruff and jsonschema with RFC 3339 date-time format support, without adding runtime dependencies.
- Hosted CI run #9 passed all 10 lint, Ubuntu/Windows Python matrix, and C++17 jobs.
- Hosted CI run #10 for the preceding progress update also passed all 10 jobs.
- Implementation commit `94a856901553f0a7e03eb284819b200d53565086` (1.2.0) is pushed to main.
- Hosted CI run #11 (`51233615752`) completed successfully: all 10 jobs passed (Ruff, Python 3.10/3.11/3.12/3.13 on Ubuntu and Windows, and C++17 build/CTest).
- The 34-test suite completed successfully on all eight Python/OS combinations; logs confirm 34 tests and `OK`, including input/report JSON Schema validation.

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

- Perform a network-enabled fresh clone and repeat install/build/test using only the README.
- Create the annotated backup tag and release if tag creation becomes available.
- Review the two Dependabot major-version pull requests independently before merging.
