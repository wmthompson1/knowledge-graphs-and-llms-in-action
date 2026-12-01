#!/usr/bin/env python3
"""Compare requirement rows from SQL Server JSON and SPARQL Results JSON."""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path


KEY = ("type", "base", "lot", "split", "sub", "operation", "piece")
FIELDS = KEY + ("site", "part", "subordinate", "qtyPer", "qtyPerType", "fixedQty",
                "calculated", "issued", "allocated", "fulfilled", "unit", "requiredDate", "status")
OPTIONAL = {"part", "subordinate", "calculated", "unit", "requiredDate"}
NUMERIC = {"qtyPer", "fixedQty", "calculated", "issued", "allocated", "fulfilled", "operation", "piece"}


def normalize(field, value):
    if value is None:
        if field in OPTIONAL:
            return None
        raise ValueError(f"{field} is required")
    if field in NUMERIC:
        if isinstance(value, bool):
            raise ValueError(f"{field} must be numeric")
        try:
            result = Decimal(str(value))
        except InvalidOperation as exc:
            raise ValueError(f"{field} must be numeric") from exc
        if not result.is_finite() or (field in {"operation", "piece"} and result != result.to_integral_value()):
            raise ValueError(f"{field} is not valid")
        return result
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string")
    if field == "requiredDate":
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?", value):
            raise ValueError("requiredDate must be a timezone-free ISO datetime with at most six fractional digits")
        try:
            result = datetime.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("requiredDate must be an ISO datetime") from exc
        return result
    return value


def index(rows):
    result = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != set(FIELDS):
            raise ValueError("row does not match expected columns")
        normalized = {field: normalize(field, row[field]) for field in FIELDS}
        key = tuple(normalized[field] for field in KEY)
        if key in result:
            raise ValueError(f"duplicate requirement key: {key}")
        result[key] = normalized
    return result


def sql_rows(document):
    if not isinstance(document, list):
        raise ValueError("SQL result must be an array")
    return index(document)


def sparql_rows(document):
    if not isinstance(document, dict) or not isinstance(document.get("head"), dict):
        raise ValueError("SPARQL result header is missing")
    variables = document["head"].get("vars")
    if not isinstance(variables, list) or len(variables) != len(FIELDS) or set(variables) != set(FIELDS):
        raise ValueError("SPARQL result variables do not match")
    results = document.get("results")
    if not isinstance(results, dict) or not isinstance(results.get("bindings"), list):
        raise ValueError("SPARQL bindings are missing")
    rows = []
    for binding in results["bindings"]:
        if not isinstance(binding, dict) or set(binding) - set(FIELDS):
            raise ValueError("unexpected SPARQL binding")
        row = {}
        for field in FIELDS:
            term = binding.get(field)
            if term is None:
                row[field] = None
            elif not isinstance(term, dict) or term.get("type") not in {"literal", "typed-literal"} or not isinstance(term.get("value"), str):
                raise ValueError(f"{field} must be a literal")
            else:
                row[field] = term["value"]
        rows.append(row)
    return index(rows)


def compare(sql, sparql):
    issues = []
    for key in sorted(sql.keys() - sparql.keys()):
        issues.append(f"{key}: missing from SPARQL")
    for key in sorted(sparql.keys() - sql.keys()):
        issues.append(f"{key}: missing from SQL")
    for key in sorted(sql.keys() & sparql.keys()):
        for field in FIELDS:
            if sql[key][field] != sparql[key][field]:
                issues.append(f"{key}: {field} differs")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sql", type=Path)
    parser.add_argument("sparql", type=Path)
    args = parser.parse_args()
    try:
        sql = sql_rows(json.loads(args.sql.read_text(encoding="utf-8-sig"), parse_float=Decimal))
        sparql = sparql_rows(json.loads(args.sparql.read_text(encoding="utf-8-sig"), parse_float=Decimal))
        issues = compare(sql, sparql)
    except (OSError, ValueError, TypeError) as exc:
        print(f"Verification failed: {exc}", file=sys.stderr)
        return 2
    if issues:
        print("\n".join(issues), file=sys.stderr)
        return 1
    if not sql:
        print("Inconclusive: both results are empty.")
        return 2
    print(f"Parity confirmed for {len(sql)} requirement records.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
