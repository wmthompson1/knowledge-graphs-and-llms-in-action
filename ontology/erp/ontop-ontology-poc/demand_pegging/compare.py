#!/usr/bin/env python3
"""Compare SQL Server JSON ground truth with SPARQL JSON results."""

import argparse
import json
import sys
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

FIELDS = (
    "id", "demandSite", "demandType", "demandBase", "demandLot",
    "demandSplit", "demandSub", "demandSeq", "demandNo", "supplySite",
    "supplyType", "supplyBase", "supplyLot", "supplySplit", "supplySub",
    "supplySeq", "supplyNo", "allocated", "received", "issued", "supplyMode",
)
OPTIONAL = frozenset((
    "demandLot", "demandSplit", "demandSub", "demandSeq", "demandNo",
    "supplyLot", "supplySplit", "supplySub", "supplySeq", "supplyNo",
))
INTEGERS = frozenset(("id", "demandSeq", "demandNo", "supplySeq", "supplyNo"))
DECIMALS = frozenset(("allocated", "received", "issued"))

@dataclass(frozen=True)
class Profile:
    fields: tuple
    optional: frozenset
    integers: frozenset
    decimals: frozenset
    key: str


SOURCE = Profile(FIELDS, OPTIONAL, INTEGERS, DECIMALS, "id")
LATE = Profile(
    ("linkId", "orderNumber", "customerCode", "lineNumber", "partNumber",
     "promisedDate", "workOrderType", "workOrderBase", "workOrderLot",
     "workOrderSplit", "workOrderSub", "workOrderStatus", "scheduledFinishDate"),
    frozenset(("partNumber",)),
    frozenset(("linkId", "lineNumber")),
    frozenset(),
    "linkId",
)


def normalize(field, value, profile=SOURCE):
    if value is None:
        if field not in profile.optional:
            raise ValueError(f"{field} is required")
        return None
    if field in profile.integers | profile.decimals:
        if isinstance(value, bool):
            raise ValueError(f"{field} must be numeric")
        try:
            number = Decimal(str(value))
        except InvalidOperation as exc:
            raise ValueError(f"{field} must be numeric") from exc
        if not number.is_finite() or (field in profile.integers and number != number.to_integral_value()):
            raise ValueError(f"{field} has an invalid numeric value")
        return number
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string")
    return value


def index_rows(rows, profile=SOURCE):
    indexed = {}
    for row in rows:
        if set(row) != set(profile.fields):
            raise ValueError("Result row does not match the expected columns")
        normalized = {field: normalize(field, row[field], profile) for field in profile.fields}
        key = normalized[profile.key]
        if key in indexed:
            raise ValueError(f"Duplicate demand-supply link ID: {key}")
        indexed[key] = normalized
    return indexed


def sql_rows(document, profile=SOURCE):
    if not isinstance(document, list) or not all(isinstance(row, dict) for row in document):
        raise ValueError("SQL result must be a JSON array of objects")
    return index_rows(document, profile)


def sparql_rows(document, profile=SOURCE):
    if not isinstance(document, dict):
        raise ValueError("SPARQL result must be a JSON object")
    head = document.get("head")
    results = document.get("results")
    if not isinstance(head, dict) or set(head.get("vars", [])) != set(profile.fields):
        raise ValueError("SPARQL result variables do not match the expected columns")
    if not isinstance(results, dict) or not isinstance(results.get("bindings"), list):
        raise ValueError("SPARQL result bindings are missing")
    rows = []
    for binding in results["bindings"]:
        if not isinstance(binding, dict) or set(binding) - set(profile.fields):
            raise ValueError("SPARQL binding has unexpected variables")
        row = {}
        for field in profile.fields:
            term = binding.get(field)
            if term is None:
                row[field] = None
            elif not isinstance(term, dict) or term.get("type") not in ("literal", "typed-literal") or not isinstance(term.get("value"), str):
                raise ValueError(f"{field} must be a literal")
            else:
                row[field] = term["value"]
        rows.append(row)
    return index_rows(rows, profile)


def compare(sql, sparql, profile=SOURCE):
    issues = []
    for key in sorted(sql.keys() - sparql.keys()):
        issues.append(f"Link {key} missing from SPARQL")
    for key in sorted(sparql.keys() - sql.keys()):
        issues.append(f"Link {key} missing from SQL")
    for key in sorted(sql.keys() & sparql.keys()):
        for field in profile.fields:
            if sql[key][field] != sparql[key][field]:
                issues.append(f"Link {key}: {field} differs")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("source", "late"), default="source",
                        help="Result schema to verify (default: source)")
    parser.add_argument("sql_json", type=Path, help="SQL Server FOR JSON result")
    parser.add_argument("sparql_json", type=Path, help="SPARQL Results JSON")
    args = parser.parse_args()
    profile = SOURCE if args.profile == "source" else LATE
    try:
        sql = sql_rows(json.loads(args.sql_json.read_text(encoding="utf-8-sig"), parse_float=Decimal), profile)
        sparql = sparql_rows(json.loads(args.sparql_json.read_text(encoding="utf-8-sig"), parse_float=Decimal), profile)
        issues = compare(sql, sparql, profile)
    except (OSError, ValueError, TypeError) as exc:
        print(f"Verification failed: {exc}", file=sys.stderr)
        return 2
    if issues:
        print("\n".join(issues), file=sys.stderr)
        print(f"Mismatch: SQL {len(sql)} links, SPARQL {len(sparql)} links.", file=sys.stderr)
        return 1
    if not sql:
        print("Inconclusive: both results are empty; no populated link was verified.")
        return 2
    print(f"Parity confirmed for {len(sql)} source links.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
