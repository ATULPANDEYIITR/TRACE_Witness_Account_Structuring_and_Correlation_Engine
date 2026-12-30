"""TRACE: local-first witness-account structuring and explicit-reference correlation."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import datetime
from itertools import combinations
from pathlib import Path

VERSION = "1.3.0"
MAX_INPUT_BYTES = 5 * 1024 * 1024
MAX_ACCOUNTS = 2_000
MAX_ENTITIES_PER_ACCOUNT = 50
MAX_PAIRS = 100_000
MAX_SHARED_REFERENCE_ENTRIES = 250_000
CORRELATION_RULE_ID = "explicit-reference-v1"
REFERENCE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
ISO8601_TIMESTAMP = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$"
)
ACCOUNT_FIELDS = {"account_id", "witness_ref", "event_ref", "statement", "observed_at", "entities"}
ENTITY_FIELDS = {"entity_ref", "entity_type", "label"}


class InputError(ValueError):
    """Raised when input, configuration, or output operations are unsafe."""


def _reference(value: object, field: str) -> str:
    if not isinstance(value, str) or not REFERENCE.fullmatch(value.strip()):
        raise InputError(f"{field} must be a non-empty reference of at most 128 safe characters")
    return value.strip()


def _text(value: object, field: str, limit: int, optional: bool = False) -> str | None:
    if value is None and optional:
        return None
    if not isinstance(value, str) or not value.strip() or len(value) > limit or "\x00" in value:
        raise InputError(f"{field} must be a non-empty string of at most {limit} characters")
    value = value.strip()
    if any(ord(char) < 32 and char not in "\n\r\t" for char in value):
        raise InputError(f"{field} contains unsupported control characters")
    return value


def _no_duplicate_keys(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"JSON object contains duplicate key: {key}")
        result[key] = value
    return result


def _reject_non_finite(value: str) -> None:
    raise InputError(f"JSON contains unsupported non-finite number: {value}")


def _canonical_variant(values: set[str]) -> str:
    """Choose a stable display spelling for a case-insensitive reference."""
    return min(values, key=lambda value: (value.casefold(), value))


def _stable_correlation_id(identity: dict) -> str:
    """Return a deterministic identifier for one correlation identity."""
    encoded = json.dumps(identity, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return "COR-" + hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def structure(raw: object) -> list[dict]:
    if isinstance(raw, dict):
        if set(raw) - {"schema_version", "accounts"}:
            raise InputError("document contains unsupported fields")
        if raw.get("schema_version", "1.0") != "1.0":
            raise InputError("schema_version must be '1.0'")
        raw = raw.get("accounts")
    if not isinstance(raw, list) or len(raw) > MAX_ACCOUNTS:
        raise InputError(f"input must be an account array containing at most {MAX_ACCOUNTS:,} records")

    accounts = []
    seen_accounts = set()
    for index, item in enumerate(raw):
        where = f"accounts[{index}]"
        if not isinstance(item, dict):
            raise InputError(f"{where} must be an object")
        extra = set(item) - ACCOUNT_FIELDS
        if extra:
            raise InputError(f"{where} contains unsupported fields: {', '.join(sorted(extra))}")

        account_id = _reference(item.get("account_id"), f"{where}.account_id")
        if account_id.casefold() in seen_accounts:
            raise InputError("account_id values must be unique, case-insensitively")
        seen_accounts.add(account_id.casefold())

        statement = _text(item.get("statement"), f"{where}.statement", 20_000)
        observed_at = _text(item.get("observed_at"), f"{where}.observed_at", 64, optional=True)
        if observed_at:
            if not ISO8601_TIMESTAMP.fullmatch(observed_at):
                raise InputError(
                    f"{where}.observed_at must be an ISO 8601 date-time with a timezone "
                    "(for example 2026-12-01T18:10:00+05:30)"
                )
            try:
                parsed = datetime.fromisoformat(
                    observed_at[:-1] + "+00:00" if observed_at.endswith("Z") else observed_at
                )
            except ValueError as exc:
                raise InputError(f"{where}.observed_at must be an ISO 8601 timestamp") from exc
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                raise InputError(f"{where}.observed_at must include a timezone")

        entities = item.get("entities", [])
        if not isinstance(entities, list) or len(entities) > MAX_ENTITIES_PER_ACCOUNT:
            raise InputError(
                f"{where}.entities must be an array of at most {MAX_ENTITIES_PER_ACCOUNT} entries"
            )
        clean_entities = []
        seen_entities = set()
        for entity_index, entity in enumerate(entities):
            entity_where = f"{where}.entities[{entity_index}]"
            if not isinstance(entity, dict) or set(entity) - ENTITY_FIELDS:
                raise InputError(
                    f"{entity_where} must contain only entity_ref, entity_type, and optional label"
                )
            entity_ref = _reference(entity.get("entity_ref"), f"{entity_where}.entity_ref")
            entity_type = _reference(entity.get("entity_type"), f"{entity_where}.entity_type").casefold()
            identity = (entity_type, entity_ref.casefold())
            if identity in seen_entities:
                raise InputError(f"{entity_where} duplicates an entity reference")
            seen_entities.add(identity)
            normalized = {"entity_ref": entity_ref, "entity_type": entity_type}
            label = _text(entity.get("label"), f"{entity_where}.label", 250, optional=True)
            if label:
                normalized["label"] = label
            clean_entities.append(normalized)

        record = {
            "account_id": account_id,
            "witness_ref": _reference(item.get("witness_ref"), f"{where}.witness_ref"),
            "event_ref": _reference(item.get("event_ref"), f"{where}.event_ref"),
            "statement": statement,
            "entities": clean_entities,
        }
        if observed_at:
            record["observed_at"] = observed_at
        accounts.append(record)
    return accounts


def _read_input_bytes(path: str) -> bytes:
    source = Path(path)
    try:
        if not source.is_file():
            raise InputError(f"input file does not exist or is not a regular file: {source}")
        with source.open("rb") as stream:
            raw_bytes = stream.read(MAX_INPUT_BYTES + 1)
        if len(raw_bytes) > MAX_INPUT_BYTES:
            raise InputError(f"input file exceeds the {MAX_INPUT_BYTES:,}-byte limit")
        return raw_bytes
    except OSError as exc:
        raise InputError(f"cannot read input file: {exc}") from exc


def _decode_input(raw_bytes: bytes) -> object:
    try:
        return json.loads(
            raw_bytes.decode("utf-8"),
            object_pairs_hook=_no_duplicate_keys,
            parse_constant=_reject_non_finite,
        )
    except UnicodeDecodeError as exc:
        raise InputError("input file must be valid UTF-8") from exc
    except json.JSONDecodeError as exc:
        raise InputError(f"invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc
    except RecursionError as exc:
        raise InputError("JSON input is nested too deeply to process safely") from exc


def load(path: str) -> list[dict]:
    """Load and validate one bounded UTF-8 JSON input file."""
    return structure(_decode_input(_read_input_bytes(path)))


def audit(path: str) -> dict:
    """Create a privacy-minimizing manifest for the exact source bytes inspected."""
    raw_bytes = _read_input_bytes(path)
    accounts = structure(_decode_input(raw_bytes))
    event_keys = {account["event_ref"].casefold() for account in accounts}
    reference_keys = {
        (
            account["event_ref"].casefold(),
            entity["entity_type"].casefold(),
            entity["entity_ref"].casefold(),
        )
        for account in accounts
        for entity in account["entities"]
    }
    entity_occurrences = sum(len(account["entities"]) for account in accounts)

    return {
        "schema_version": "1.0",
        "engine_version": VERSION,
        "matching_rule": CORRELATION_RULE_ID,
        "source": {
            "sha256": hashlib.sha256(raw_bytes).hexdigest(),
            "size_bytes": len(raw_bytes),
        },
        "summary": {
            "account_count": len(accounts),
            "event_count": len(event_keys),
            "entity_reference_occurrences": entity_occurrences,
            "distinct_event_entity_references": len(reference_keys),
            "accounts_without_entities": sum(not account["entities"] for account in accounts),
            "accounts_with_timestamps": sum("observed_at" in account for account in accounts),
        },
        "limitations": [
            "The SHA-256 digest identifies the source bytes read during this run; it does not prove authenticity, authorship, custody, or integrity before ingestion.",
            "The aggregate summary contains counts only and intentionally omits witness references, entity references, labels, and statement text.",
            "An audit manifest is a processing aid, not a certification, investigative finding, or substitute for independent human review.",
        ],
    }


def correlate(accounts: list[dict]) -> dict:
    by_reference: dict[tuple[str, str, str], set[str]] = {}
    event_variants: dict[str, set[str]] = {}
    reference_variants: dict[tuple[str, str, str], set[str]] = {}

    for account in accounts:
        event_key = account["event_ref"].casefold()
        event_variants.setdefault(event_key, set()).add(account["event_ref"])
        for entity in account["entities"]:
            entity_type = entity["entity_type"]
            entity_key = entity["entity_ref"].casefold()
            key = (event_key, entity_type, entity_key)
            by_reference.setdefault(key, set()).add(account["account_id"])
            reference_variants.setdefault(key, set()).add(entity["entity_ref"])

    pairs: dict[tuple[str, str, str], set[tuple[str, str, str]]] = {}
    shared_reference_count = 0
    for (event_key, entity_type, entity_key), account_ids in by_reference.items():
        ordered_ids = sorted(account_ids, key=str.casefold)
        for left, right in combinations(ordered_ids, 2):
            pair_key = (event_key, left, right)
            if pair_key not in pairs:
                if len(pairs) >= MAX_PAIRS:
                    raise InputError(
                        f"correlation report exceeds the {MAX_PAIRS:,}-pair safety limit; "
                        "split by event or process smaller batches"
                    )
                pairs[pair_key] = set()
            reference_key = (event_key, entity_type, entity_key)
            pair_references = pairs[pair_key]
            if reference_key not in pair_references:
                if shared_reference_count >= MAX_SHARED_REFERENCE_ENTRIES:
                    raise InputError(
                        "correlation report exceeds the "
                        f"{MAX_SHARED_REFERENCE_ENTRIES:,}-shared-reference safety limit; "
                        "split the input into smaller batches"
                    )
                pair_references.add(reference_key)
                shared_reference_count += 1

    records = []
    for (event_key, left, right), refs in sorted(pairs.items()):
        shared_references = [
            {
                "entity_type": entity_type,
                "entity_ref": _canonical_variant(reference_variants[(event_key, entity_type, entity_key)]),
            }
            for _, entity_type, entity_key in sorted(refs)
        ]
        identity = {
            "rule_id": CORRELATION_RULE_ID,
            "event_ref": event_key,
            "account_ids": sorted((left.casefold(), right.casefold())),
            "shared_references": [
                {
                    "entity_type": reference["entity_type"].casefold(),
                    "entity_ref": reference["entity_ref"].casefold(),
                }
                for reference in shared_references
            ],
        }
        records.append({
            "correlation_id": _stable_correlation_id(identity),
            "account_ids": [left, right],
            "event_ref": _canonical_variant(event_variants[event_key]),
            "shared_references": shared_references,
            "basis": "exact explicit entity reference and entity type within the same event",
        })

    return {
        "schema_version": "1.0",
        "engine_version": VERSION,
        "matching_rule": CORRELATION_RULE_ID,
        "account_count": len(accounts),
        "correlation_count": len(records),
        "shared_reference_count": shared_reference_count,
        "correlations": records,
        "limitations": [
            "A shared reference is a review lead; it does not establish truth, contact, coordination, or wrongdoing.",
            "Entity references are entered by an operator; TRACE does not extract entities from statements.",
            "No credibility, guilt, risk, or suspicion score is calculated.",
        ],
    }


def _ensure_distinct_paths(input_path: str, output_path: str | None) -> None:
    if output_path in (None, "-"):
        return
    try:
        if Path(input_path).resolve() == Path(output_path).resolve():
            raise InputError("input and output paths must be different; refusing to replace the source file")
    except (OSError, RuntimeError, ValueError) as exc:
        raise InputError(f"cannot resolve input or output path: {exc}") from exc


def emit(value: object, destination: str | None, overwrite: bool = False) -> None:
    payload = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if destination in (None, "-"):
        print(payload, end="")
        return

    target = Path(destination)
    if not target.parent.is_dir():
        raise InputError(f"output directory does not exist: {target.parent}")
    if not overwrite and (target.exists() or target.is_symlink()):
        raise InputError(f"output file already exists: {target}; choose another path or pass --force")

    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=target.parent, delete=False, newline="\n"
        ) as stream:
            temp_name = stream.name
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        if overwrite:
            os.replace(temp_name, target)
        else:
            # A same-directory hard link publishes the complete file without clobbering a race-created target.
            os.link(temp_name, target)
            os.unlink(temp_name)
        temp_name = None
    except FileExistsError as exc:
        raise InputError(f"output file already exists: {target}; choose another path or pass --force") from exc
    except OSError as exc:
        raise InputError(f"cannot write output file: {exc}") from exc
    finally:
        if temp_name:
            try:
                os.unlink(temp_name)
            except OSError:
                pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Structure witness accounts and report explicit-reference correlations."
    )
    parser.add_argument("--version", action="version", version=f"TRACE {VERSION}")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("validate", "structure", "correlate", "audit"):
        sub = commands.add_parser(command)
        sub.add_argument("input", help="UTF-8 JSON input path")
        if command != "validate":
            sub.add_argument("-o", "--output", default="-", help="JSON output path (default: stdout)")
            sub.add_argument("--force", action="store_true", help="replace an existing output file")

    args = parser.parse_args(argv)
    try:
        if args.command != "validate":
            _ensure_distinct_paths(args.input, args.output)
        if args.command == "audit":
            emit(audit(args.input), args.output, overwrite=args.force)
            return 0
        accounts = load(args.input)
        if args.command == "validate":
            print(f"Valid: {len(accounts)} witness account(s).")
        elif args.command == "structure":
            emit(
                {"schema_version": "1.0", "account_count": len(accounts), "accounts": accounts},
                args.output,
                overwrite=args.force,
            )
        else:
            emit(correlate(accounts), args.output, overwrite=args.force)
        return 0
    except InputError as exc:
        print(f"trace: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
