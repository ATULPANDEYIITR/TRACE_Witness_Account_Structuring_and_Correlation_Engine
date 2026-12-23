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
- Hosted CI run #5 passed all original 5 jobs.
- Hosted CI run #6: C++17 and all 8 Python operating-system/version combinations passed; Ruff lint failed on two import-order findings and one nested-context style finding. Those exact lint findings have been fixed in the current commit.
- Local Python 3.13 verification: 32/32 tests passed; editable install and CLI version passed; example validation/correlation passed (3 accounts, 1 pair, 2 shared references); JSON Schema validation passed; CMake build and CTest passed (1/1).
- Ruff cannot be installed in this local execution environment because package-index DNS resolution is unavailable; hosted CI is used for the actual Ruff check.

## Decisions and blockers

- TRACE is a local analysis aid; operators provide pseudonymous witness and entity references.
- Correlations require an exact shared `entity_ref` and `entity_type` within the same `event_ref`. They are review leads, not proof.
- No credibility, identity, guilt, risk, or suspicion score is generated.
- No server or external deployment target exists, so no deployment/live URL is applicable.
- The connected GitHub interface cannot create annotated tags or releases. The `backup-before-agent` branch points to the original commit; no tag or release is claimed.
- An independent local clone is still blocked by this environment's inability to resolve `github.com`. GitHub Actions does perform clean checkouts for its hosted jobs, but those are not a full README-only manual reproduction.

## Pending

- Verify the corrective hosted CI run, especially Ruff lint.
- Perform a network-enabled fresh clone and repeat install/build/test using only the README.
- Create the annotated backup tag and release if tag creation becomes available.
