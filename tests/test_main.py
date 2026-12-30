import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from main import (
    MAX_INPUT_BYTES,
    InputError,
    audit,
    correlate,
    emit,
    load,
    main,
    structure,
)


def account(account_id, event="EV-1", refs=None, **overrides):
    result = {
        "account_id": account_id,
        "witness_ref": "W-" + account_id,
        "event_ref": event,
        "statement": "Fictional test statement.",
        "entities": refs or [],
    }
    result.update(overrides)
    return result


class TraceStructureTests(unittest.TestCase):
    def test_input_and_report_schemas_validate_examples(self):
        from jsonschema import Draft202012Validator, FormatChecker

        root = Path(__file__).resolve().parents[1]
        input_schema = json.loads((root / "schema" / "trace.schema.json").read_text(encoding="utf-8"))
        report_schema = json.loads(
            (root / "schema" / "trace-correlation-report.schema.json").read_text(encoding="utf-8")
        )
        Draft202012Validator.check_schema(input_schema)
        Draft202012Validator.check_schema(report_schema)

        sample = json.loads((root / "examples" / "witness_accounts.json").read_text(encoding="utf-8"))
        Draft202012Validator(input_schema, format_checker=FormatChecker()).validate(sample)
        report = correlate(structure(sample))
        Draft202012Validator(report_schema, format_checker=FormatChecker()).validate(report)

    def test_structures_valid_record(self):
        record = account("A1", refs=[{"entity_ref": "R1", "entity_type": "vehicle"}])
        self.assertEqual(structure([record])[0]["account_id"], "A1")

    def test_accepts_versioned_document(self):
        self.assertEqual(structure({"schema_version": "1.0", "accounts": [account("A1")]})[0]["account_id"], "A1")

    def test_rejects_unsupported_schema_version(self):
        with self.assertRaisesRegex(InputError, "schema_version"):
            structure({"schema_version": "2.0", "accounts": []})

    def test_rejects_duplicate_account_ids_case_insensitively(self):
        with self.assertRaisesRegex(InputError, "unique"):
            structure([account("A1"), account("a1")])

    def test_rejects_unknown_fields(self):
        with self.assertRaisesRegex(InputError, "unsupported fields"):
            structure([dict(account("A1"), score=99)])

    def test_rejects_non_object_account(self):
        with self.assertRaisesRegex(InputError, "must be an object"):
            structure(["not an account"])

    def test_rejects_invalid_reference(self):
        with self.assertRaisesRegex(InputError, "safe characters"):
            structure([account("A/1")])

    def test_rejects_timezone_naive_timestamp(self):
        with self.assertRaisesRegex(InputError, "timezone"):
            structure([account("A1", observed_at="2026-12-01T10:00:00")])

    def test_accepts_null_optional_fields(self):
        record = account(
            "A1",
            observed_at=None,
            refs=[{"entity_ref": "R1", "entity_type": "vehicle", "label": None}],
        )
        normalized = structure([record])[0]
        self.assertNotIn("observed_at", normalized)
        self.assertNotIn("label", normalized["entities"][0])

    def test_rejects_non_rfc3339_timestamp_separator(self):
        with self.assertRaisesRegex(InputError, "ISO 8601 date-time"):
            structure([account("A1", observed_at="2026-12-01 10:00:00+00:00")])

    def test_rejects_invalid_timestamp(self):
        with self.assertRaisesRegex(InputError, "ISO 8601"):
            structure([account("A1", observed_at="not-a-date+00:00")])

    def test_rejects_duplicate_entity_refs_case_insensitively(self):
        refs = [
            {"entity_ref": "R1", "entity_type": "vehicle"},
            {"entity_ref": "r1", "entity_type": "VEHICLE"},
        ]
        with self.assertRaisesRegex(InputError, "duplicates"):
            structure([account("A1", refs=refs)])

    def test_rejects_more_than_50_entities(self):
        refs = [{"entity_ref": f"R{i}", "entity_type": "object"} for i in range(51)]
        with self.assertRaisesRegex(InputError, "at most 50"):
            structure([account("A1", refs=refs)])

    def test_rejects_oversized_statement(self):
        with self.assertRaisesRegex(InputError, "20,000|20000"):
            structure([account("A1", statement="x" * 20_001)])


class TraceLoadTests(unittest.TestCase):
    def test_rejects_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.json"
            path.write_text('[{"account_id":"A","account_id":"B"}]', encoding="utf-8")
            with self.assertRaisesRegex(InputError, "duplicate key"):
                load(str(path))

    def test_rejects_non_finite_json_numbers(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.json"
            path.write_text('[{"account_id":"A1","witness_ref":"W1","event_ref":"E1","statement":NaN}]', encoding="utf-8")
            with self.assertRaisesRegex(InputError, "non-finite"):
                load(str(path))

    def test_rejects_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.json"
            path.write_bytes(b"[\xff]")
            with self.assertRaisesRegex(InputError, "UTF-8"):
                load(str(path))

    def test_rejects_oversized_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "large.json"
            path.write_bytes(b" " * (MAX_INPUT_BYTES + 1))
            with self.assertRaisesRegex(InputError, "5,242,880-byte limit"):
                load(str(path))

    def test_rejects_deeply_nested_json_without_traceback(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "deep.json"
            path.write_text("[{\"nested\":" + "[" * 10_000 + "0" + "]" * 10_000 + "}]", encoding="utf-8")
            with self.assertRaisesRegex(InputError, "nested too deeply"):
                load(str(path))

    def test_missing_path_is_actionable(self):
        with self.assertRaisesRegex(InputError, "does not exist"):
            load("/missing/trace-input.json")


class TraceCorrelationTests(unittest.TestCase):
    def test_correlates_exact_ref_in_same_event(self):
        ref = [{"entity_ref": "R1", "entity_type": "vehicle"}]
        report = correlate(structure([account("A1", refs=ref), account("A2", refs=ref)]))
        self.assertEqual(report["correlation_count"], 1)
        self.assertEqual(report["correlations"][0]["account_ids"], ["A1", "A2"])
        self.assertEqual(report["shared_reference_count"], 1)

    def test_does_not_correlate_across_events_or_types(self):
        one = [{"entity_ref": "R1", "entity_type": "vehicle"}]
        two = [{"entity_ref": "R1", "entity_type": "location"}]
        records = [account("A1", "EV-1", one), account("A2", "EV-2", one), account("A3", "EV-1", two)]
        self.assertEqual(correlate(structure(records))["correlation_count"], 0)

    def test_canonical_reference_display_is_stable_across_input_order(self):
        records = [
            account("A1", "Ev-A", [{"entity_ref": "Ref-Z", "entity_type": "Vehicle"}]),
            account("A2", "EV-A", [{"entity_ref": "REF-Z", "entity_type": "vehicle"}]),
        ]
        forward = correlate(structure(records))
        reverse = correlate(structure(list(reversed(records))))
        self.assertEqual(forward, reverse)
        self.assertEqual(forward["correlations"][0]["event_ref"], "EV-A")
        self.assertEqual(forward["correlations"][0]["shared_references"][0]["entity_ref"], "REF-Z")
        self.assertRegex(forward["correlations"][0]["correlation_id"], r"^COR-[a-f0-9]{64}$")
        self.assertEqual(forward["matching_rule"], "explicit-reference-v1")
        self.assertEqual(forward["engine_version"], "1.2.0")

    def test_correlation_id_changes_when_shared_reference_changes(self):
        first = [{"entity_ref": "R1", "entity_type": "vehicle"}]
        second = [{"entity_ref": "R2", "entity_type": "vehicle"}]
        report_one = correlate(structure([account("A1", refs=first), account("A2", refs=first)]))
        report_two = correlate(structure([account("A1", refs=second), account("A2", refs=second)]))
        self.assertNotEqual(
            report_one["correlations"][0]["correlation_id"],
            report_two["correlations"][0]["correlation_id"],
        )

    def test_correlation_id_does_not_depend_on_statement_text(self):
        refs = [{"entity_ref": "R1", "entity_type": "vehicle"}]
        one = [account("A1", refs=refs), account("A2", refs=refs)]
        two = [
            account("A1", refs=refs, statement="Different wording."),
            account("A2", refs=refs, statement="Different wording again."),
        ]
        one_id = correlate(structure(one))["correlations"][0]["correlation_id"]
        two_id = correlate(structure(two))["correlations"][0]["correlation_id"]
        self.assertEqual(one_id, two_id)

    def test_multiple_shared_refs_are_counted_and_sorted(self):
        refs1 = [
            {"entity_ref": "R2", "entity_type": "vehicle"},
            {"entity_ref": "R1", "entity_type": "vehicle"},
        ]
        refs2 = list(reversed(refs1))
        report = correlate(structure([account("A1", refs=refs1), account("A2", refs=refs2)]))
        self.assertEqual(report["correlation_count"], 1)
        self.assertEqual(report["shared_reference_count"], 2)
        self.assertEqual([r["entity_ref"] for r in report["correlations"][0]["shared_references"]], ["R1", "R2"])

    def test_pairwise_output_limit(self):
        ref = [{"entity_ref": "R1", "entity_type": "object"}]
        records = [account(f"A{i:03}", refs=ref) for i in range(448)]
        with self.assertRaisesRegex(InputError, "100,000-pair safety limit"):
            correlate(structure(records))

    def test_shared_reference_output_limit(self):
        accounts = [account(f"A{i:02}", refs=[{"entity_ref": f"R{j}", "entity_type": "object"} for j in range(50)]) for i in range(5)]
        with (
            patch("main.MAX_SHARED_REFERENCE_ENTRIES", 10),
            self.assertRaisesRegex(InputError, "shared-reference safety limit"),
        ):
            correlate(structure(accounts))


class TraceOutputTests(unittest.TestCase):
    def test_output_does_not_overwrite_existing_file_by_default(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "report.json"
            target.write_text("keep this", encoding="utf-8")
            with self.assertRaisesRegex(InputError, "already exists"):
                emit({"ok": True}, str(target))
            self.assertEqual(target.read_text(encoding="utf-8"), "keep this")

    def test_force_replaces_existing_file(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "report.json"
            target.write_text("old", encoding="utf-8")
            emit({"ok": True}, str(target), overwrite=True)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8")), {"ok": True})

    def test_rejects_same_input_and_output_even_with_force(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "input.json"
            path.write_text(json.dumps([account("A1")]), encoding="utf-8")
            with patch("sys.stderr"):
                result = main(["structure", str(path), "--output", str(path), "--force"])
            self.assertEqual(result, 2)
            self.assertIn('"account_id": "A1"', path.read_text(encoding="utf-8"))

    def test_cli_validate(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "input.json"
            path.write_text("[]", encoding="utf-8")
            with patch("builtins.print") as printed:
                self.assertEqual(main(["validate", str(path)]), 0)
                printed.assert_called_once_with("Valid: 0 witness account(s).")

    def test_cli_invalid_path_returns_two(self):
        with patch("sys.stderr"):
            self.assertEqual(main(["validate", "/missing/trace-input.json"]), 2)




class TraceAuditTests(unittest.TestCase):
    def test_audit_digest_and_aggregate_summary_omit_account_content(self):
        records = [
            account("A1", refs=[{"entity_ref": "R-1", "entity_type": "vehicle"}]),
            account(
                "A2",
                refs=[{"entity_ref": "r-1", "entity_type": "VEHICLE"}],
                observed_at="2026-12-01T18:10:00+05:30",
            ),
            account("A3", event="EV-2"),
        ]
        raw_bytes = json.dumps(records, ensure_ascii=False).encode("utf-8")
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "accounts.json"
            source.write_bytes(raw_bytes)
            manifest = audit(str(source))

        self.assertEqual(manifest["source"]["sha256"], hashlib.sha256(raw_bytes).hexdigest())
        self.assertEqual(manifest["source"]["size_bytes"], len(raw_bytes))
        self.assertEqual(
            manifest["summary"],
            {
                "account_count": 3,
                "event_count": 2,
                "entity_reference_occurrences": 2,
                "distinct_event_entity_references": 1,
                "accounts_without_entities": 1,
                "accounts_with_timestamps": 1,
            },
        )
        serialized = json.dumps(manifest)
        self.assertNotIn("A1", serialized)
        self.assertNotIn("Fictional test statement", serialized)
        self.assertNotIn("R-1", serialized)

    def test_audit_cli_emits_valid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "accounts.json"
            source.write_text(json.dumps([account("A1")]), encoding="utf-8")
            with patch("sys.stdout", new_callable=io.StringIO) as output:
                result = main(["audit", str(source)])
        self.assertEqual(result, 0)
        self.assertEqual(json.loads(output.getvalue())["summary"]["account_count"], 1)

    def test_audit_manifest_matches_published_schema(self):
        from jsonschema import Draft202012Validator

        root = Path(__file__).resolve().parents[1]
        schema = json.loads(
            (root / "schema" / "trace-audit-manifest.schema.json").read_text(encoding="utf-8")
        )
        Draft202012Validator.check_schema(schema)
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "accounts.json"
            source.write_text(json.dumps([account("A1")]), encoding="utf-8")
            Draft202012Validator(schema).validate(audit(str(source)))


if __name__ == "__main__":
    unittest.main()
