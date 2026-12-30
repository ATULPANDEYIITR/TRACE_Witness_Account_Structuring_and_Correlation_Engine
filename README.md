# TRACE: Witness Account Structuring and Correlation Engine

TRACE 1.3.0 is a local-first command-line tool for structuring witness accounts and identifying transparent links between records. It reports a correlation only when two accounts share the same operator-supplied entity reference, entity type, and event reference.

TRACE does not extract entities from free text, decide whether statements are true, assess witness credibility, resolve real-world identities, rank people, or produce guilt, risk, or suspicion scores. A link is a review lead, not a finding. An authorized human reviewer must check results against source material.

## Features

- Validate and normalize versioned witness-account JSON.
- Require unique account IDs and bounded references.
- Validate optional timezone-aware ISO 8601 timestamps.
- Reject duplicate JSON keys, unsupported fields, invalid UTF-8, malformed records, and oversized input.
- Correlate exact entity references only within the same event and entity type.
- Produce deterministic JSON reports with the exact matching basis and explicit limitations.
- Generate privacy-minimizing audit manifests with a SHA-256 source digest and aggregate counts.
- Protect existing output files by default; require the --force option for deliberate replacement.
- Bound both the number of account pairs and the total number of shared-reference entries.
- Run locally with no third-party runtime dependencies or network access.

## Requirements

- Python 3.10 or newer.
- CMake 3.20 or newer and a C++17 compiler only for the optional companion smoke target.

## Install

From the repository root:

```bash
python -m venv .venv
```

Activate it on Linux/macOS:

```bash
source .venv/bin/activate
```

Activate it in Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the command:

```bash
python -m pip install --editable .
```

No install is needed to run from the repository root with python main.py or python -m main.

## Quick start

Validate the included fictional example:

```bash
trace validate examples/witness_accounts.json
```

Create a source audit manifest without repeating witness or entity references:

```bash
trace audit examples/witness_accounts.json --output output/audit-manifest.json
```

Write normalized accounts:

```bash
trace structure examples/witness_accounts.json --output output/structured-accounts.json
```

Write a correlation report:

```bash
trace correlate examples/witness_accounts.json --output output/correlations.json
```

Use --output - or omit --output to print JSON to standard output. The destination directory must already exist. Existing output files are never replaced unless --force is supplied. TRACE also refuses to use the input path as the output path, even with --force.

To intentionally replace an existing report, add --force:

```bash
trace correlate examples/witness_accounts.json --output output/correlations.json --force
```

Show commands and version:

```bash
trace --help
trace --version
```

## Input schema (version 1.0)

The input can be an array of accounts or an object containing schema_version and accounts:

```json
{
  "schema_version": "1.0",
  "accounts": [
    {
      "account_id": "ACC-001",
      "witness_ref": "WIT-001",
      "event_ref": "EVENT-001",
      "statement": "A witness-entered statement.",
      "observed_at": "2026-12-01T18:10:00+05:30",
      "entities": [
        {"entity_ref": "VEH-001", "entity_type": "vehicle", "label": "Blue delivery van"}
      ]
    }
  ]
}
```

account_id, witness_ref, event_ref, and statement are required. References must begin with a letter or digit and may contain letters, digits, periods, underscores, colons, and hyphens, up to 128 characters. Account IDs must be unique without regard to case. observed_at is optional but, when supplied, must be a timezone-aware ISO 8601 timestamp. entities is optional and supports up to 50 entries per account. Each entity requires an opaque entity_ref and entity_type; label is optional and is not used for matching. Duplicate entity references of the same type within an account are rejected.

Input is limited to 5 MiB, 2,000 accounts, and 20,000 characters per statement. Unknown fields are rejected. A run that would generate more than 100,000 account pairs or 250,000 pair-to-reference entries is stopped with an actionable validation error. The JSON Schema is published at schema/trace.schema.json. The CLI adds cross-record checks such as case-insensitive account-ID uniqueness that JSON Schema alone cannot express.

## Audit manifests

The `audit` command validates the input and emits a compact manifest for the exact bytes read. It records the source byte length and SHA-256 digest, plus aggregate account, event, timestamp, and entity-reference counts. The manifest intentionally excludes account IDs, witness references, entity references, labels, and statement text. Existing output files are protected unless `--force` is supplied. A digest is a content identifier for the bytes observed by this run; it does not prove who created the source, whether it was altered before ingestion, or whether custody requirements were met.

## Correlation rules

Two accounts are linked only when they have the same event_ref, the same entity_ref (case-insensitive), and the same entity_type (case-insensitive). Labels, statement wording, observation times, and approximate text similarity are not matching keys. Display casing for case-insensitive event and entity references is selected deterministically, independent of record order. Every correlation receives a SHA-256-derived COR- identifier based on its matching rule, event, account pair, and shared references. Statement wording, labels, and timestamps are not part of that identifier. The identifier is a stable reference, not proof of evidence integrity or authenticity. Each output record gives the account IDs, event reference, shared references, and exact basis. Reports include limitations so that matching is not confused with proof.

## Configuration

No environment variables, external service credentials, database, or network connection are required. .env.example is informational. Input and output locations are command-line arguments. .gitignore excludes common private-data and output folders, environment files, caches, and build artifacts.

## Architecture

- main.py: input validation, JSON I/O, CLI commands, and deterministic correlation logic.
- tests/: 37 unit and CLI tests, including formal input/report schema validation.
- schema/trace.schema.json: machine-readable JSON Schema for input validation.
- schema/trace-correlation-report.schema.json: machine-readable correlation-report contract.
- schema/trace-audit-manifest.schema.json: machine-readable source-audit manifest contract.
- examples/: synthetic demonstration data only.
- main.cpp and CMakeLists.txt: optional C++17 companion smoke target; the supported data-processing CLI is Python.
- .github/workflows/ci.yml: Python tests, lint checks, sample validation, and C++ build/test.
- .github/dependabot.yml: weekly dependency and GitHub Actions update checks.

## Tests

Install development lint tooling and run static checks:

```bash
python -m pip install --editable ".[dev]"
ruff check .
```

Run the Python suite:

```bash
python -m unittest discover -v
```

Check the sample and report:

```bash
python main.py validate examples/witness_accounts.json
python main.py audit examples/witness_accounts.json --output -
python main.py correlate examples/witness_accounts.json --output -
```

Build and test the C++ companion target:

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build --output-on-failure
```

GitHub Actions runs linting, the Python suite on Python 3.10, 3.11, 3.12, and 3.13 on Ubuntu and Windows, and builds/tests the C++17 smoke target on Ubuntu.

## Deployment and operations

TRACE has no server, web endpoint, hosted database, or deployment target. Run it locally or in an organization-controlled environment. Store source records and reports in approved, access-controlled storage, apply local retention and audit requirements, and restrict execution to authorized personnel. Do not commit real witness data, credentials, or generated reports.

## Security and privacy

Use pseudonymous witness_ref values and opaque entity references wherever possible. Avoid unnecessary personal data in label and statement. Preserve original source accounts separately. Review access controls, retention, lawful purpose, and provenance before processing real records. TRACE does not authenticate authorship, encrypt files, preserve chain of custody, or replace an approved case-management system. See SECURITY.md for reporting and handling guidance.

## Troubleshooting

- **No module named main:** run from the repository root or install with python -m pip install --editable .
- **Input file not found:** check the path relative to the current working directory.
- **Timestamp rejected:** include a timezone such as 2026-12-01T12:00:00Z or 2026-12-01T17:30:00+05:30.
- **Unsupported fields:** correct the field name or update the documented schema before supplying new fields.
- **Output directory missing:** create it before running structure or correlate.
- **Output already exists:** choose another file name or add --force to explicitly replace it. The input file itself is never a valid output destination.
- **No correlations:** verify that event, entity type, and entity reference values match. Similar labels or statement text do not create a link.
- **Pair or shared-reference safety limit reached:** process smaller input batches, preferably split by event.

## Project records

See PLAN.md, PROGRESS.md, and CHANGELOG.md for project scope, milestones, and change history.
