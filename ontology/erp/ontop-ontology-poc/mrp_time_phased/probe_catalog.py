#!/usr/bin/env python3
"""Compare all mapped columns and DDL types with an exported SQL Server catalog."""

import argparse
import sys
from pathlib import Path

import generate_fixture as fixture


def expected_columns():
    result = {}
    sources = fixture.mapping_sources(fixture.MAPPING.read_text(encoding="utf-8-sig"))
    for table, columns in sources.items():
        path = fixture.DDL / f"dbo.{table}.sql"
        # A few DDL filenames preserve mixed case.
        if not path.exists():
            matches = [p for p in fixture.DDL.glob("*.sql") if p.name.upper() == path.name.upper()]
            if len(matches) != 1:
                raise ValueError(f"no unique DDL for dbo.{table}")
            path = matches[0]
        match = fixture.CREATE.search(path.read_text(encoding="utf-8-sig"))
        if not match:
            raise ValueError(f"{path.name}: CREATE TABLE not found")
        types = {}
        for line in match.group(3).splitlines():
            column = fixture.COLUMN.match(line)
            if column:
                types[column.group(1).upper()] = (column.group(2) or column.group(3)).lower()
        for column in columns:
            name = column.upper()
            if name not in types:
                raise ValueError(f"mapped column absent from DDL: dbo.{table}.{column}")
            result[(table.upper(), name)] = types[name]
    return result


def compare_catalog(text, expected):
    actual = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        fields = line.strip().split("|")
        if len(fields) != 3 or not all(fields):
            raise ValueError("invalid catalog row; expected table|column|type")
        table, column, kind = fields
        key = (table.upper(), column.upper())
        if key in actual:
            raise ValueError(f"duplicate catalog column: {table}.{column}")
        actual[key] = kind.lower()
    errors = []
    for (table, column), kind in sorted(expected.items()):
        found = actual.get((table, column))
        if found is None:
            errors.append(f"missing dbo.{table}.{column}")
        elif found != kind:
            errors.append(f"dbo.{table}.{column}: expected {kind}, found {found}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path, help="SQL Server catalog export, one table|column|type per line")
    args = parser.parse_args()
    try:
        expected = expected_columns()
        errors = compare_catalog(args.catalog.read_text(encoding="utf-8-sig"), expected)
    except (OSError, ValueError) as exc:
        print(f"Catalog verification failed: {exc}", file=sys.stderr)
        return 2
    if errors:
        for error in errors[:20]:
            print(error, file=sys.stderr)
        print(f"{len(errors)} catalog discrepancies", file=sys.stderr)
        return 1
    print(f"Catalog verified: {len(expected)} mapped columns across "
          f"{len({table for table, _ in expected})} tables.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
