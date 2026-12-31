#!/usr/bin/env python3
"""Generate a disposable, synthetic SQL Server fixture from the shared ERP DDL."""

import argparse
import re
import sys
from pathlib import Path


ERP = Path(__file__).resolve().parents[2]
DDL = ERP / "ddl"
MAPPING = ERP / "schema" / "erp-obda.obda"
DATABASE = "erp_mrp_fixture"
CREATE = re.compile(
    r"CREATE\s+TABLE\s+\[([^]]+)\]\.\[([^]]+)\]\s*\((.*?)\n\)",
    re.IGNORECASE | re.DOTALL,
)
COLUMN = re.compile(
    r"^\s*\[([^]]+)\]\s+(?:\[([^]]+)\]|([A-Za-z0-9_]+))\s*(\([^)]*\))?",
    re.IGNORECASE,
)
SOURCE = re.compile(r"^source\s+SELECT (.+?) FROM dbo\.([A-Za-z0-9_]+)\s*$", re.MULTILINE)


def identifier(value):
    return "[" + value.replace("]", "]]") + "]"


def seed_value(kind):
    kind = kind.lower()
    if kind in {"nvarchar", "nchar", "varchar", "char", "ntext"}:
        return "N'X'"
    if kind in {"int", "smallint", "bigint", "decimal", "float", "bit"}:
        return "1"
    if kind in {"datetime", "date"}:
        return "'2026-01-03T08:00:00'"
    if kind in {"image", "binary", "varbinary"}:
        return "0x01"
    raise ValueError(f"unsupported fixture column type: {kind}")


def mapping_sources(text):
    sources = {}
    source_lines = sum(1 for line in text.splitlines() if re.match(r"^source\s+", line))
    for fields, table in SOURCE.findall(text):
        key = table.upper()
        if key in sources:
            raise ValueError(f"multiple source queries for {table}")
        sources[key] = [field.strip().strip('"') for field in fields.split(",")]
    if len(sources) != source_lines:
        raise ValueError("unsupported or duplicate OBDA source query")
    return sources


def parse_table(path):
    text = path.read_text(encoding="utf-8-sig")
    matches = list(CREATE.finditer(text))
    if len(matches) != 1:
        raise ValueError(f"{path.name}: expected exactly one CREATE TABLE")
    schema, name, body = matches[0].groups()
    columns = []
    for line in body.splitlines():
        if not line.strip():
            continue
        match = COLUMN.match(line)
        if not match:
            raise ValueError(f"{path.name}: unsupported column definition: {line.strip()}")
        column, bracketed_type, bare_type, parameters = match.groups()
        kind = bracketed_type or bare_type
        columns.append((column, kind, "IDENTITY" in line.upper(), kind + (parameters or "")))
    return text, schema, name, body, columns


def generate(*, schema_only=False):
    sources = mapping_sources(MAPPING.read_text(encoding="utf-8-sig"))
    tables = {}
    primary_keys = []
    foreign_keys = []
    for path in sorted(DDL.glob("*.sql")):
        text, schema, name, body, columns = parse_table(path)
        key = (schema.upper(), name.upper())
        if key in tables:
            raise ValueError(f"{path.name}: duplicate table {schema}.{name}")
        fixed_body = re.sub(r"\bDEFAULT\s+(?=(?:NOT\s+)?NULL\b)", "", body, flags=re.IGNORECASE)
        tables[key] = (schema, name, columns, fixed_body)
        for line in text.splitlines():
            if not re.match(r"^ALTER\s+TABLE\b", line, re.IGNORECASE):
                continue
            if re.search(r"\bPRIMARY\s+KEY\b", line, re.IGNORECASE):
                primary_keys.append(line)
            elif re.search(r"\bFOREIGN\s+KEY\b", line, re.IGNORECASE):
                foreign_keys.append(
                    line if schema_only else re.sub(
                        r"\bADD\s+CONSTRAINT\b", "WITH NOCHECK ADD CONSTRAINT",
                        line, count=1, flags=re.IGNORECASE))
            else:
                raise ValueError(f"{path.name}: unsupported constraint: {line}")

    for table, fields in sources.items():
        entry = tables.get(("DBO", table))
        if entry is None:
            raise ValueError(f"mapped table has no DDL: dbo.{table}")
        actual = {column.upper() for column, _, _, _ in entry[2]}
        missing = [field for field in fields if field.upper() not in actual]
        if missing:
            raise ValueError(f"mapped columns missing in dbo.{table}: {', '.join(missing)}")

    database = "erp_topology_fixture" if schema_only else DATABASE
    output = [
        "SET XACT_ABORT ON;",
        f"IF DB_NAME() <> N'{database}' THROW 50000, 'Wrong database for fixture', 1;",
        "BEGIN TRANSACTION;",
        "IF SCHEMA_ID(N'Staging') IS NULL EXEC(N'CREATE SCHEMA [Staging]');",
    ]
    for schema, name, _, body in tables.values():
        output.append(f"CREATE TABLE {identifier(schema)}.{identifier(name)} ({body}\n);")
    output.extend(primary_keys)
    for table in sorted(sources) if not schema_only else ():
        schema, name, columns, _ = tables[("DBO", table)]
        insert_columns = [(column, kind) for column, kind, identity, _ in columns if not identity]
        for row in range(2 if table == "REQUIREMENT" else 1):
            values = []
            overrides = {
                "WORKORDER_TYPE": "N'W'", "WORKORDER_BASE_ID": "N'FIXTURE'",
                "WORKORDER_LOT_ID": "N'1'", "WORKORDER_SPLIT_ID": "N'0'",
                "WORKORDER_SUB_ID": "N'0'", "OPERATION_SEQ_NO": "10",
                "PIECE_NO": str(row + 1), "SITE_ID": "N'S1'", "STATUS": "N'R'",
                "QTY_PER": "2.12345678", "QTY_PER_TYPE": "N'A'", "FIXED_QTY": "0",
                "CALC_QTY": "NULL" if row == 0 else "3.12500000",
                "ISSUED_QTY": "1.00000000", "ALLOCATED_QTY": "2.00000000",
                "FULFILLED_QTY": "0", "PART_ID": "NULL" if row == 0 else "N'X'",
                "SUBORD_WO_SUB_ID": "N''" if row == 0 else "NULL",
                "USAGE_UM": "NULL" if row == 0 else "N'X'",
                "REQUIRED_DATE": "NULL" if row == 0 else "'2026-01-03T08:00:00.123'",
            } if table == "REQUIREMENT" else {}
            for column, kind in insert_columns:
                values.append(overrides.get(column.upper(), seed_value(kind)))
            names = ", ".join(identifier(column) for column, _ in insert_columns)
            output.append(f"INSERT INTO {identifier(schema)}.{identifier(name)} ({names}) "
                          f"VALUES ({', '.join(values)});")
    output.extend(foreign_keys)
    output.append("COMMIT TRANSACTION;")
    return "\n".join(output) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schema-only", action="store_true",
                        help="generate empty, constraint-checked topology fixture tables")
    args = parser.parse_args()
    try:
        sys.stdout.write(generate(schema_only=args.schema_only))
    except (OSError, ValueError) as exc:
        print(f"Fixture generation failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
