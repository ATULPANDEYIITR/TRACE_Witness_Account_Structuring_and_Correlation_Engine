# Changelog

## 1.3.0 - 2026-12-30

- Add an `audit` CLI command that validates the source bytes once and emits their SHA-256 digest, byte length, and aggregate processing counts.
- Keep audit manifests privacy-minimizing by excluding witness references, entity references, labels, account IDs, and statement text.
- Publish a strict JSON Schema for the audit manifest and add digest, aggregation, privacy, CLI, and schema-validation tests.
- Align package, Python CLI, C++ companion, and CMake project versions at 1.3.0.


## 1.2.0 - 2026-12-23

- Add stable SHA-256-derived correlation IDs and identify the explicit-reference matching rule and engine version in reports.
- Add a formal JSON Schema for correlation report output.
- Validate both input and report schemas, including date-time formats, in the development test suite.
- Extend CI's Python matrix to install development dependencies and run schema validation across Ubuntu and Windows.
- Increase the test suite to 34 cases.

## 1.1.0 - 2026-12-23

- Refuse to overwrite existing output files unless the --force option is supplied; always prevent input/output path collisions.
- Make case-insensitive event and entity reference display deterministic across input order.
- Reject non-finite JSON values and convert excessively nested JSON into a safe validation error.
- Add a bound on total pair-to-reference output entries to constrain report size.
- Add a formal JSON Schema, align optional null fields, and expand the Python suite to 32 tests.
- Require timezone-qualified ISO 8601 timestamps; add Ruff linting and Ubuntu/Windows test coverage to CI.

## 1.0.0 - 2026-12-23

- Replaced initialization stubs with a local-first witness-account structuring CLI.
- Added strict JSON validation, bounded input, duplicate-key rejection, and atomic report writes.
- Added deterministic correlations based only on explicit entity references within the same event and entity type.
- Added report limitations, pair-count protection, synthetic example data, and 11 unit/CLI tests.
- Added Python packaging, C++17 build smoke checks, GitHub Actions CI, and operating/security documentation.
