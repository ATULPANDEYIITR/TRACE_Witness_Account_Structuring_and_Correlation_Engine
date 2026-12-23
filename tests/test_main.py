import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from main import InputError, correlate, load, main, structure


def account(account_id, event="EV-1", refs=None):
    return {
        "account_id": account_id, "witness_ref": "W-" + account_id,
        "event_ref": event, "statement": "Fictional test statement.",
        "entities": refs or [],
    }


class TraceTests(unittest.TestCase):
    def test_structures_valid_record(self):
        record = account("A1", refs=[{"entity_ref": "R1", "entity_type": "vehicle"}])
        self.assertEqual(structure([record])[0]["account_id"], "A1")

    def test_rejects_duplicate_account_ids(self):
        with self.assertRaisesRegex(InputError, "unique"):
            structure([account("A1"), account("a1")])

    def test_rejects_unknown_fields(self):
        with self.assertRaisesRegex(InputError, "unsupported fields"):
            structure([dict(account("A1"), score=99)])

    def test_rejects_timezone_naive_timestamp(self):
        with self.assertRaisesRegex(InputError, "include a timezone"):
            structure([dict(account("A1"), observed_at="2026-12-01T10:00:00")])

    def test_rejects_duplicate_entity_refs(self):
        refs = [{"entity_ref": "R1", "entity_type": "vehicle"}] * 2
        with self.assertRaisesRegex(InputError, "duplicates"):
            structure([account("A1", refs=refs)])

    def test_correlates_exact_ref_in_same_event(self):
        ref = [{"entity_ref": "R1", "entity_type": "vehicle"}]
        report = correlate(structure([account("A1", refs=ref), account("A2", refs=ref)]))
        self.assertEqual(report["correlation_count"], 1)
        self.assertEqual(report["correlations"][0]["account_ids"], ["A1", "A2"])

    def test_does_not_correlate_across_events_or_types(self):
        one = [{"entity_ref": "R1", "entity_type": "vehicle"}]
        two = [{"entity_ref": "R1", "entity_type": "location"}]
        records = [account("A1", "EV-1", one), account("A2", "EV-2", one), account("A3", "EV-1", two)]
        self.assertEqual(correlate(structure(records))["correlation_count"], 0)

    def test_rejects_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.json"
            path.write_text('[{"account_id":"A","account_id":"B"}]', encoding="utf-8")
            with self.assertRaisesRegex(InputError, "duplicate key"):
                load(str(path))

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

    def test_pairwise_output_limit(self):
        ref = [{"entity_ref": "R1", "entity_type": "object"}]
        records = [account(f"A{i:03}", refs=ref) for i in range(448)]
        with self.assertRaisesRegex(InputError, "safety limit"):
            correlate(structure(records))


if __name__ == "__main__":
    unittest.main()
