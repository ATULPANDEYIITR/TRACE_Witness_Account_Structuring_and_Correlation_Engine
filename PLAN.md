# TRACE implementation plan

## Definition of done

- [x] Define a documented, versioned witness-account JSON schema and correlation-report schema.
- [x] Validate identifiers, required fields, timezone-qualified ISO 8601 timestamps, duplicates, input size, and unsupported fields.
- [x] Structure records into deterministic normalized JSON.
- [x] Correlate accounts only through explicit shared entity references within the same event and entity type.
- [x] Explain the exact basis and limitations of each reported correlation.
- [x] Assign deterministic SHA-256-derived identifiers and declare the matching-rule and engine versions.
- [x] Bound pairwise output and total shared-reference entries.
- [x] Prevent accidental output overwrite and input/output path collisions.
- [x] Provide a local CLI, fictional example data, and automated tests.
- [x] Keep runtime dependencies at zero and provide Python packaging metadata.
- [x] Keep the existing C++ build target as a documented companion smoke target.
- [x] Add CI for linting, schema validation, Python tests on Ubuntu/Windows, and the C++17 build.
- [x] Verify final hosted CI run #9: all 10 lint, Python matrix, and C++ jobs passed.
- [x] Verify documentation CI run #10: all 10 lint, Python matrix, and C++ jobs passed.
- [x] Verify 1.2.0 CI run #11: all 10 jobs passed; 34 tests passed on all eight Python/OS combinations.
- [x] Document setup, schema, commands, security boundaries, deployment assumptions, and troubleshooting.
- [x] Add privacy-minimizing audit manifests with source-byte SHA-256, byte length, aggregate counts, and a formal output schema.
- [ ] Verify a fresh network clone/install/build/test using only the README.
- [ ] Create the annotated backup tag and a release with a tag-capable Git operation.

## Prioritized milestones

1. **Core and safety:** strict schema validation, bounded file loading, protected output, deterministic normalized JSON, and explainable reference matching.
2. **Quality:** 34 unit/CLI tests, static linting, cross-platform Python CI, and C++17 smoke checks.
3. **Operations and documentation:** local-first workflow, fictional data, security guidance, dependency update automation, and progress tracking.
4. **External verification:** fresh-clone reproducibility and release tagging.

## Scope decisions

TRACE is a local analysis aid for organizing witness accounts. It does not automatically extract entities, assess credibility, resolve identities, rank suspects, infer guilt, or recommend investigative action. Operators supply opaque entity references and event identifiers. Correlations are descriptive leads and require independent human review.
