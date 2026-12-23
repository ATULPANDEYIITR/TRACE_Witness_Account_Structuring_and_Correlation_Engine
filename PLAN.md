# TRACE implementation plan

## Definition of done

- [x] Define a documented, versioned witness-account JSON schema.
- [x] Validate identifiers, required fields, timestamps, duplicates, input size, and unsupported fields.
- [x] Structure records into deterministic normalized JSON.
- [x] Correlate accounts only through explicit shared entity references within the same event and entity type.
- [x] Explain the exact basis and limitations of each reported correlation.
- [x] Bound pairwise output to avoid unexpectedly large reports.
- [x] Provide a local CLI, fictional example data, and automated tests.
- [x] Keep runtime dependencies at zero and provide Python packaging metadata.
- [x] Keep the existing C++ build target as a documented companion smoke target.
- [x] Add CI for supported Python versions and the C++17 build.
- [x] Document setup, schema, commands, security boundaries, deployment assumptions, and troubleshooting.
- [ ] Verify a fresh network clone/install/build/test using only the README.
- [x] Verify hosted CI after push: run #3 passed all five jobs (Python 3.10, 3.11, 3.12, 3.13, and C++17).
- [ ] Create the annotated backup tag and a release with a tag-capable Git operation.

## Prioritized milestones

1. **Core and safety:** strict schema validation, bounded file loading, normalized JSON, and explainable reference matching.
2. **Quality:** unit/CLI tests, C++17 smoke target, and continuous integration.
3. **Operations and documentation:** local-first workflow, fictional data, progress tracking, and release notes.
4. **External verification:** hosted CI, fresh-clone reproducibility, and release tagging.

## Scope decisions

TRACE is a local analysis aid for organizing witness accounts. It does not automatically extract entities, assess credibility, resolve identities, rank suspects, infer guilt, or recommend investigative action. Operators supply opaque entity references and event identifiers. Correlations are descriptive leads and require independent human review.
