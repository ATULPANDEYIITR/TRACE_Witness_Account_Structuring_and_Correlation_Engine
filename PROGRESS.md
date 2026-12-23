# TRACE progress

## Completed

- Preserved the original main commit on branch `backup-before-agent`: `b51637ca8a5051d9c8a7840d5031eb6b4dd33a23`.
- Built the local-first CLI, schema, synthetic example, packaging, C++17 companion, documentation, CI, security guidance, and Dependabot update checks.
- Added output safety: refuse to overwrite existing files unless `--force` is supplied and reject input/output path collisions.
- Made case-insensitive event/entity display deterministic across input order.
- Reject non-finite JSON and safely handle deeply nested JSON.
- Bound correlation output to 100,000 account pairs and 250,000 pair-to-reference entries.
- Added strict timezone-qualified ISO 8601 date-time validation and aligned the JSON Schema with supported optional null values.
- Expanded the suite to 32 unit/CLI tests.
- Local Python 3.13 verification: 32/32 tests passed; editable install and CLI version passed; example validation/correlation passed (3 accounts, 1 pair, 2 shared references); JSON Schema validation passed; CMake build and CTest passed (1/1).
- Hosted CI run #5 passed the previous five-job workflow.
- Hosted CI run #6 exposed 2 import-order findings and 1 nested-context lint finding; the code was corrected without weakening or disabling lint.
- Hosted CI run #9 for commit `9f97180712fce8f92c8921a9e14095f5aa854df9` passed all 10 jobs: Ruff lint, Python 3.10/3.11/3.12/3.13 on Ubuntu and Windows, and C++17 build/CTest.
- Compared `main` with `backup-before-agent`: main is ahead by 10 commits with no divergence. The backup branch remains at the original commit.

## Decisions and blockers

- TRACE is a local analysis aid; operators provide pseudonymous witness and entity references.
- Correlations require an exact shared `entity_ref` and `entity_type` within the same `event_ref`. They are review leads, not proof.
- No credibility, identity, guilt, risk, or suspicion score is generated.
- No server or external deployment target exists, so no deployment/live URL is applicable.
- The connected GitHub interface cannot create annotated tags or releases. The `backup-before-agent` branch points to the original commit; no tag or release is claimed.
- An independent local clone is still blocked by this environment's inability to resolve `github.com`. GitHub Actions performs clean checkouts and verified installation/tests, but that does not complete the separate README-only manual reproduction.
- Dependabot opened PR #1 (`actions/checkout` v4 to v7) and PR #2 (`actions/setup-python` v5 to v7). These major action upgrades remain unmerged pending separate review.

## Pending

- Perform a network-enabled fresh clone and repeat install/build/test using only the README.
- Create the annotated backup tag and release if tag creation becomes available.
- Review the two Dependabot major-version pull requests independently before merging.
