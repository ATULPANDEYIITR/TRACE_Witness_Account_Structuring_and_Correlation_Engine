"""TRACE: local-first witness-account structuring and explicit-reference correlation."""
from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from itertools import combinations

VERSION = "1.0.0"
MAX_INPUT_BYTES = 5 * 1024 * 1024
MAX_ACCOUNTS = 2_000
MAX_PAIRS = 100_000
REFERENCE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
ACCOUNT_FIELDS = {"account_id", "witness_ref", "event_ref", "statement", "observed_at", "entities"}
ENTITY_FIELDS = {"entity_ref", "entity_type", "label"}


class InputError(ValueError):
    """Raised for malformed or unsafe input and output paths."""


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
    if any(ord(c) < 32 and c not in "\n\r\t" for c in value):
        raise InputError(f"{field} contains unsupported control characters")
    return value


def _no_duplicate_keys(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"JSON object contains duplicate key: {key}")
        result[key] = value
    return result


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
    for i, item in enumerate(raw):
        where = f"accounts[{i}]"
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
            try:
                parsed = datetime.fromisoformat(observed_at[:-1] + "+00:00" if observed_at.endswith("Z") else observed_at)
            except ValueError as exc:
                raise InputError(f"{where}.observed_at must be an ISO 8601 timestamp") from exc
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                raise InputError(f"{where}.observed_at must include a timezone")
        entities = item.get("entities", [])
        if not isinstance(entities, list) or len(entities) > 50:
            raise InputError(f"{where}.entities must be an array of at most 50 entries")
        clean_entities = []
        seen_entities = set()
        for j, entity in enumerate(entities):
            entity_where = f"{where}.entities[{j}]"
            if not isinstance(entity, dict) or set(entity) - ENTITY_FIELDS:
                raise InputError(f"{entity_where} must contain only entity_ref, entity_type, and optional label")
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


def load(path: str) -> list[dict]:
    source = Path(path)
    try:
        if not source.is_file():
            raise InputError(f"input file does not exist or is not a regular file: {source}")
        with source.open("rb") as stream:
            raw_bytes = stream.read(MAX_INPUT_BYTES + 1)
        if len(raw_bytes) > MAX_INPUT_BYTES:
            raise InputError(f"input file exceeds the {MAX_INPUT_BYTES:,}-byte limit")
        raw = json.loads(raw_bytes.decode("utf-8"), object_pairs_hook=_no_duplicate_keys)
    except UnicodeDecodeError as exc:
        raise InputError("input file must be valid UTF-8") from exc
    except json.JSONDecodeError as exc:
        raise InputError(f"invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc
    except OSError as exc:
        raise InputError(f"cannot read input file: {exc}") from exc
    return structure(raw)


def correlate(accounts: list[dict]) -> dict:
    by_reference: dict[tuple[str, str, str], set[str]] = {}
    for account in accounts:
        for entity in account["entities"]:
            key = (account["event_ref"].casefold(), entity["entity_type"], entity["entity_ref"].casefold())
            by_reference.setdefault(key, set()).add(account["account_id"])
    pairs: dict[tuple[str, str, str], set[tuple[str, str]]] = {}
    for (event, kind, ref), ids in by_reference.items():
        for left, right in combinations(sorted(ids, key=str.casefold), 2):
            key = (event, left, right)
            if key not in pairs and len(pairs) >= MAX_PAIRS:
                raise InputError(f"correlation report exceeds the {MAX_PAIRS:,}-pair safety limit; split by event or process smaller batches")
            pairs.setdefault(key, set()).add((kind, ref))
    records = []
    event_names = {a["event_ref"].casefold(): a["event_ref"] for a in accounts}
    for (event, left, right), refs in sorted(pairs.items()):
        records.append({
            "account_ids": [left, right],
            "event_ref": event_names[event],
            "shared_references": [
                {"entity_type": kind, "entity_ref": ref}
                for kind, ref in sorted(refs)
            ],
            "basis": "exact explicit entity reference and entity type within the same event",
        })
    return {
        "schema_version": "1.0",
        "account_count": len(accounts),
        "correlation_count": len(records),
        "correlations": records,
        "limitations": [
            "A shared reference is a review lead; it does not establish truth, contact, coordination, or wrongdoing.",
            "Entity references are entered by an operator; TRACE does not extract entities from statements.",
            "No credibility, guilt, risk, or suspicion score is calculated.",
        ],
    }


def emit(value: object, destination: str | None) -> None:
    payload = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if destination in (None, "-"):
        print(payload, end="")
        return
    target = Path(destination)
    if not target.parent.is_dir():
        raise InputError(f"output directory does not exist: {target.parent}")
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=target.parent, delete=False, newline="\n") as stream:
            temp_name = stream.name
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, target)
    except OSError as exc:
        if temp_name:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
        raise InputError(f"cannot write output file: {exc}") from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Structure witness accounts and report explicit-reference correlations.")
    parser.add_argument("--version", action="version", version=f"TRACE {VERSION}")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("validate", "structure", "correlate"):
        sub = commands.add_parser(command)
        sub.add_argument("input", help="UTF-8 JSON input path")
        if command != "validate":
            sub.add_argument("-o", "--output", default="-", help="JSON output path (default: stdout)")
    args = parser.parse_args(argv)
    try:
        accounts = load(args.input)
        if args.command == "validate":
            print(f"Valid: {len(accounts)} witness account(s).")
        elif args.command == "structure":
            emit({"schema_version": "1.0", "account_count": len(accounts), "accounts": accounts}, args.output)
        else:
            emit(correlate(accounts), args.output)
        return 0
    except InputError as exc:
        print(f"trace: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
