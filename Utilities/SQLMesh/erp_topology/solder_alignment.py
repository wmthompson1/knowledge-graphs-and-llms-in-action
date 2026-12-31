#!/usr/bin/env python3
"""Reconcile synthetic SQLMesh catalog metadata with the shared ERP OBDA."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import duckdb
import sqlglot
from rdflib import OWL, RDF, RDFS, Graph, Namespace
from ruamel.yaml import YAML
from sqlglot import exp
from sqlmesh.core.model import create_external_model

ROOT = Path(__file__).resolve().parents[3]
PROJECT = Path(__file__).resolve().parent
ERP = ROOT / "ontology/erp/schema"
CATALOG = "erp_topology_fixture"
ERP_NS = Namespace("http://example.com/erp#")
XSD_NS = Namespace("http://www.w3.org/2001/XMLSchema#")

TABLE_SQL = """SELECT catalog_name, schema_name, table_name
FROM erp_topology__dev.tables"""
COLUMN_SQL = """SELECT catalog_name, schema_name, table_name, column_name, column_ordinal,
data_type, character_maximum_length, numeric_precision, numeric_scale, is_nullable
FROM erp_topology__dev.columns"""
FOREIGN_KEY_SQL = """SELECT catalog_name, schema_name, table_name, column_name,
constraint_name, constraint_ordinal, referenced_catalog_name, referenced_schema_name,
referenced_table_name, referenced_column_name FROM erp_topology__dev.foreign_keys"""


class AlignmentError(ValueError):
    """Input metadata cannot be reconciled safely."""


@dataclass(frozen=True)
class Table:
    catalog: str
    schema: str
    name: str


@dataclass(frozen=True)
class Column:
    table: Table
    name: str
    ordinal: int
    data_type: str
    length: int | None
    precision: int | None
    scale: int | None
    nullable: str


@dataclass(frozen=True)
class Mapping:
    mapping_id: str
    source: str
    target: str


@dataclass(frozen=True)
class Source:
    schema: str
    table: str
    # Each entry maps a projected name to its underlying physical column.
    projections: tuple[tuple[str, str], ...]


def _key(*parts: str) -> tuple[str, ...]:
    return tuple(part.casefold() for part in parts)


def _unique(items: dict, key: tuple[str, ...], value: Any, description: str) -> None:
    if key in items:
        raise AlignmentError(f"Duplicate or case-ambiguous {description}: {'.'.join(key)}")
    items[key] = value


def read_metadata(database: Path) -> dict[str, list[tuple]]:
    """Read only fixed SQLMesh development views from a trusted local database."""
    database = database.resolve(strict=True)
    if not database.is_file():
        raise AlignmentError("SQLMesh metadata database must be a local file")
    with duckdb.connect(
        str(database),
        read_only=True,
        config={
            "enable_external_access": "false",
            "autoload_known_extensions": "false",
            "autoinstall_known_extensions": "false",
        },
    ) as connection:
        return {
            "tables": connection.execute(TABLE_SQL).fetchall(),
            "columns": connection.execute(COLUMN_SQL).fetchall(),
            "foreign_keys": connection.execute(FOREIGN_KEY_SQL).fetchall(),
        }


def read_mappings(text: str) -> tuple[dict[str, str], list[Mapping]]:
    marker = "[MappingDeclaration] @collection [["
    prefix_text, separator, body = text.partition(marker)
    if not separator or not body.rstrip().endswith("]]"):
        raise AlignmentError("Unsupported or incomplete OBDA mapping document")
    lines = prefix_text.strip().splitlines()
    if not lines or lines[0].strip() != "[PrefixDeclaration]":
        raise AlignmentError("Missing OBDA prefix declaration")
    prefixes: dict[str, str] = {}
    for line in lines[1:]:
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 2 or not parts[0].endswith(":") or parts[0] in prefixes:
            raise AlignmentError(f"Invalid OBDA prefix declaration: {line}")
        prefixes[parts[0]] = parts[1]
    if prefixes.get(":") != str(ERP_NS) or prefixes.get("xsd:") != str(XSD_NS):
        raise AlignmentError("Unexpected ERP or XSD prefix")
    mappings = []
    seen: set[str] = set()
    for block in re.split(r"\n\s*\n", body.rstrip()[:-2].strip()):
        match = re.fullmatch(
            r"mappingId[ \t]+(\S+)[ \t]*\n"
            r"target[ \t]+([^\n]+)\n"
            r"source[ \t]+([^\n]+)[ \t]*",
            block.strip(),
        )
        if not match:
            raise AlignmentError("Unsupported or malformed OBDA mapping block")
        mapping_id, target, source = match.groups()
        if mapping_id.casefold() in seen:
            raise AlignmentError(f"Duplicate or case-ambiguous mapping ID: {mapping_id}")
        seen.add(mapping_id.casefold())
        mappings.append(Mapping(mapping_id, source.strip(), target.strip()))
    if not mappings:
        raise AlignmentError("No OBDA mappings found")
    return prefixes, mappings


def parse_source(sql: str, mapping_id: str) -> Source:
    try:
        statements = sqlglot.parse(sql, read="tsql", error_level=sqlglot.ErrorLevel.RAISE)
    except sqlglot.errors.ParseError as exc:
        raise AlignmentError(f"{mapping_id}: invalid source SQL: {exc}") from exc
    if len(statements) != 1 or not isinstance(statements[0], exp.Select):
        raise AlignmentError(f"{mapping_id}: only a single SELECT is supported")
    query = statements[0]
    unsupported = [name for name, value in query.args.items()
                   if name not in {"expressions", "from_"} and value]
    from_clause = query.args.get("from_")
    if unsupported or not isinstance(from_clause, exp.From) or not isinstance(from_clause.this, exp.Table):
        raise AlignmentError(f"{mapping_id}: unsupported source SQL shape")
    table = from_clause.this
    if table.catalog or not table.db or table.args.get("alias") or table.args.get("joins"):
        raise AlignmentError(f"{mapping_id}: source must be one schema-qualified unaliased table")
    projections: dict[tuple[str, ...], tuple[str, str]] = {}
    source_columns: set[tuple[str, ...]] = set()
    for item in query.expressions:
        if isinstance(item, exp.Alias):
            column, projected = item.this, item.alias
        else:
            column, projected = item, item.name
        if not isinstance(column, exp.Column) or column.table or not projected or column.is_star:
            raise AlignmentError(f"{mapping_id}: source projection must be a simple unqualified column")
        _unique(projections, _key(projected), (projected, column.name), "projection")
        if _key(column.name) in source_columns:
            raise AlignmentError(f"{mapping_id}: repeated physical source column: {column.name}")
        source_columns.add(_key(column.name))
    if not projections:
        raise AlignmentError(f"{mapping_id}: source has no projected columns")
    return Source(table.db, table.name, tuple(projections.values()))


def external_models(path: Path) -> dict[tuple[str, ...], dict[tuple[str, ...], tuple[str, exp.DataType]]]:
    with path.open(encoding="utf-8") as stream:
        declarations = YAML(typ="safe").load(stream)
    if not isinstance(declarations, list) or not declarations:
        raise AlignmentError("External declarations are empty or invalid")
    result: dict[tuple[str, ...], dict[tuple[str, ...], tuple[str, exp.DataType]]] = {}
    for entry in declarations:
        if not isinstance(entry, dict) or set(entry) != {"name", "dialect", "columns"}:
            raise AlignmentError("Unsupported external model declaration")
        name, dialect, columns = entry["name"], entry["dialect"], entry["columns"]
        if not isinstance(name, str) or dialect != "tsql" or not isinstance(columns, dict):
            raise AlignmentError("Invalid external model name, dialect or columns")
        parts = name.split(".")
        if len(parts) != 3 or parts[0] != CATALOG or not all(parts):
            raise AlignmentError(f"Unexpected external model identity: {name}")
        model = create_external_model(name=name, dialect=dialect, columns=columns)
        loaded = model.columns_to_types
        typed: dict[tuple[str, ...], tuple[str, exp.DataType]] = {}
        for column, declared in columns.items():
            if not isinstance(column, str) or not isinstance(declared, str):
                raise AlignmentError(f"Invalid external column in {name}")
            found = loaded.get(column.lower())
            if found is None:
                raise AlignmentError(f"SQLMesh did not load column {name}.{column}")
            _unique(typed, _key(column), (declared, found), "external column")
        _unique(result, _key(parts[1], parts[2]), typed, "external model")
    return result


def _validate_declared_type(column: Column, declared: str) -> None:
    match = re.fullmatch(r"([A-Za-z0-9_]+)\s*(?:\(\s*([^)]*)\s*\))?", declared)
    if not match:
        raise AlignmentError(f"Unsupported external data type: {declared}")
    base, params = match.groups()
    if base.casefold() != column.data_type.casefold():
        raise AlignmentError(f"{column.table.schema}.{column.table.name}.{column.name}: "
                             f"catalog type {column.data_type} differs from declared {declared}")
    if params:
        values = [value.strip() for value in params.split(",")]
        if base.casefold() in {"nvarchar", "nchar", "varchar", "char", "varbinary", "binary"}:
            expected = -1 if len(values) == 1 and values[0].casefold() == "max" else int(values[0])
            if len(values) != 1 or column.length != expected:
                raise AlignmentError(f"{column.table.name}.{column.name}: catalog length differs from {declared}")
        elif base.casefold() in {"decimal", "numeric"}:
            if len(values) != 2 or (column.precision, column.scale) != tuple(map(int, values)):
                raise AlignmentError(f"{column.table.name}.{column.name}: catalog precision/scale differs from {declared}")
        else:
            raise AlignmentError(f"Unsupported type parameters: {declared}")


def _catalog(metadata: dict[str, list[tuple]]) -> tuple[dict, dict, dict]:
    tables: dict[tuple[str, ...], Table] = {}
    columns: dict[tuple[str, ...], Column] = {}
    foreign_keys: dict[tuple[str, ...], list[tuple]] = defaultdict(list)
    ordinals: set[tuple[str, ...]] = set()
    for catalog, schema, name in metadata["tables"]:
        if catalog != CATALOG or not all(isinstance(value, str) and value for value in (schema, name)):
            raise AlignmentError(f"Unexpected catalog: {catalog}")
        _unique(tables, _key(schema, name), Table(catalog, schema, name), "catalog table")
    if not tables:
        raise AlignmentError("SQLMesh catalog contains no tables")
    for catalog, schema, name, column, ordinal, kind, length, precision, scale, nullable in metadata["columns"]:
        table = tables.get(_key(schema, name))
        if table is None or catalog != CATALOG:
            raise AlignmentError(f"Column references an unknown table: {schema}.{name}.{column}")
        if (not isinstance(column, str) or not column or not isinstance(kind, str) or not kind or
                not isinstance(ordinal, int) or ordinal < 1 or nullable not in {"YES", "NO"}):
            raise AlignmentError(f"Invalid column metadata: {schema}.{name}.{column}")
        ordinal_key = (*_key(schema, name), str(ordinal))
        if ordinal_key in ordinals:
            raise AlignmentError(f"Duplicate column ordinal: {schema}.{name}.{ordinal}")
        ordinals.add(ordinal_key)
        _unique(columns, _key(schema, name, column),
                Column(table, column, ordinal, kind, length, precision, scale, nullable), "catalog column")
    if not columns:
        raise AlignmentError("SQLMesh catalog contains no columns")
    for row in metadata["foreign_keys"]:
        catalog, schema, table, column, constraint, ordinal, ref_catalog, ref_schema, ref_table, ref_column = row
        if (catalog != CATALOG or ref_catalog != CATALOG or
                _key(schema, table, column) not in columns or
                _key(ref_schema, ref_table, ref_column) not in columns):
            raise AlignmentError(f"Foreign key {schema}.{table}.{constraint} has an unknown endpoint")
        if not constraint or not isinstance(ordinal, int) or ordinal < 1:
            raise AlignmentError(f"Invalid foreign-key metadata: {schema}.{table}.{constraint}")
        foreign_keys[_key(schema, table, constraint)].append(row)
    for key, rows in foreign_keys.items():
        rows.sort(key=lambda row: row[5])
        if [row[5] for row in rows] != list(range(1, len(rows) + 1)):
            raise AlignmentError(f"Invalid foreign-key column order: {'.'.join(key)}")
        if len({_key(row[7], row[8]) for row in rows}) != 1:
            raise AlignmentError(f"Foreign key has multiple target tables: {'.'.join(key)}")
    return tables, columns, foreign_keys


def validate_foreign_keys(metadata: dict[str, list[tuple]], ddl: Path = ROOT / "ontology/erp/ddl") -> None:
    """Detect drift between the fixture's SQL catalog and checked-in FK definitions."""
    expected: set[tuple[str, ...]] = set()
    files = sorted(ddl.glob("*.sql"))
    if not files:
        raise AlignmentError("No ERP DDL files found for foreign-key validation")
    for path in files:
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if not re.search(r"\bFOREIGN\s+KEY\b", line, re.IGNORECASE):
                continue
            try:
                statement = sqlglot.parse_one(line, read="tsql", error_level=sqlglot.ErrorLevel.RAISE)
            except sqlglot.errors.ParseError as exc:
                raise AlignmentError(f"{path.name}: invalid foreign-key DDL") from exc
            if not isinstance(statement, exp.Alter) or not isinstance(statement.this, exp.Table):
                raise AlignmentError(f"{path.name}: unsupported foreign-key DDL")
            constraints = list(statement.find_all(exp.Constraint))
            keys = list(statement.find_all(exp.ForeignKey))
            if len(constraints) != 1 or len(keys) != 1:
                raise AlignmentError(f"{path.name}: ambiguous foreign-key DDL")
            key = keys[0]
            reference = key.args.get("reference")
            target = reference.this if isinstance(reference, exp.Reference) else None
            if not isinstance(target, exp.Schema) or not isinstance(target.this, exp.Table):
                raise AlignmentError(f"{path.name}: unsupported foreign-key target")
            if len(key.expressions) != len(target.expressions) or not key.expressions:
                raise AlignmentError(f"{path.name}: invalid foreign-key arity")
            for ordinal, (source, dest) in enumerate(zip(key.expressions, target.expressions), 1):
                if not isinstance(source, exp.Identifier) or not isinstance(dest, exp.Identifier):
                    raise AlignmentError(f"{path.name}: unsupported foreign-key columns")
                pair = (*_key(statement.this.db, statement.this.name, constraints[0].name),
                        str(ordinal), *_key(source.name, target.this.db, target.this.name, dest.name))
                if pair in expected:
                    raise AlignmentError(f"{path.name}: duplicate foreign-key pair")
                expected.add(pair)
    if not expected:
        raise AlignmentError("No checked-in foreign keys found")
    actual = {
        (*_key(row[1], row[2], row[4]), str(row[5]), *_key(row[3], row[7], row[8], row[9]))
        for row in metadata["foreign_keys"]
    }
    if expected != actual:
        raise AlignmentError(f"SQL catalog/DDL foreign-key drift: "
                             f"missing={sorted(expected - actual)[:5]}, extra={sorted(actual - expected)[:5]}")


_NAME = r"[A-Za-z_][A-Za-z0-9_]*"
_TEMPLATE = re.compile(rf":({_NAME})/((?:\{{{_NAME}\}})(?:/\{{{_NAME}\}})*)")
_LITERAL = re.compile(rf":({_NAME})\s+\{{({_NAME})\}}\^\^xsd:({_NAME})")
_OBJECT = re.compile(rf":({_NAME})\s+(.+)")


def _template(value: str) -> tuple[str, list[str]]:
    match = _TEMPLATE.fullmatch(value)
    if not match:
        raise AlignmentError(f"Unsupported OBDA IRI template: {value}")
    return match.group(1), re.findall(r"\{([^{}]+)\}", match.group(2))


def _subject(target: str) -> tuple[str, list[str]]:
    head = target.split(";", 1)[0].strip()
    head = head.removesuffix(" .")
    match = re.fullmatch(rf"(.+)\s+a\s+:({_NAME})", head)
    if not match:
        raise AlignmentError("Unsupported OBDA subject template")
    template_class, columns = _template(match.group(1))
    if template_class != match.group(2):
        raise AlignmentError("OBDA subject class does not match its template")
    return template_class, columns


def _column_json(column: Column, declared: str, loaded: exp.DataType) -> dict[str, Any]:
    return {
        "catalog": column.table.catalog, "schema": column.table.schema,
        "table": column.table.name, "column": column.name,
        "ordinal": column.ordinal, "catalog_type": column.data_type,
        "length": column.length, "precision": column.precision, "scale": column.scale,
        "nullable": column.nullable, "declared_type": declared,
        "sqlmesh_type": loaded.sql(dialect="tsql"),
    }


def build_evidence(metadata: dict[str, list[tuple]], declarations: dict,
                   mappings: list[Mapping], ontology: Graph) -> dict[str, Any]:
    """Build deterministic metadata evidence; no SQL or ERP rows are executed here."""
    tables, columns, foreign_keys = _catalog(metadata)
    if set(declarations) != set(tables):
        missing = sorted(set(tables) - set(declarations))
        extra = sorted(set(declarations) - set(tables))
        raise AlignmentError(f"External model/table mismatch: missing={missing[:10]}, extra={extra[:10]}")
    normalizations = []
    actual_by_table: dict[tuple[str, ...], set[tuple[str, ...]]] = defaultdict(set)
    for key in columns:
        actual_by_table[key[:2]].add(key[2:])
    for table_key, declared_columns in declarations.items():
        if set(declared_columns) != actual_by_table[table_key]:
            raise AlignmentError(f"External columns differ from SQL Server catalog: {'.'.join(table_key)}")
        for (column_key,), (declared, loaded) in declared_columns.items():
            column = columns[(*table_key, column_key)]
            _validate_declared_type(column, declared)
            expected = exp.DataType.build(declared, dialect="tsql")
            if expected != loaded:
                normalizations.append({
                    "schema": column.table.schema, "table": column.table.name,
                    "column": column.name, "catalog_type": column.data_type,
                    "declared_type": declared, "sqlmesh_type": loaded.sql(dialect="tsql"),
                    "status": "requires_review",
                })

    sources: dict[str, Source] = {}
    mapping_ids: set[str] = set()
    mapped_tables: set[tuple[str, ...]] = set()
    source_column_count = 0
    for mapping in mappings:
        if mapping.mapping_id.casefold() in mapping_ids:
            raise AlignmentError(f"Duplicate or case-ambiguous mapping ID: {mapping.mapping_id}")
        mapping_ids.add(mapping.mapping_id.casefold())
        source = parse_source(mapping.source, mapping.mapping_id)
        table_key = _key(source.schema, source.table)
        if table_key not in tables:
            raise AlignmentError(f"{mapping.mapping_id}: source table absent from SQL Server catalog")
        if table_key in mapped_tables:
            raise AlignmentError(f"{mapping.mapping_id}: multiple mappings for one source table are unsupported")
        mapped_tables.add(table_key)
        sources[mapping.mapping_id] = source
        for _, name in source.projections:
            if (*table_key, *_key(name)) not in columns:
                raise AlignmentError(f"{mapping.mapping_id}: source column missing: {source.schema}.{source.table}.{name}")
        source_column_count += len(source.projections)

    requirement = next((mapping for mapping in mappings if mapping.mapping_id == "M_Requirement"), None)
    if requirement is None:
        raise AlignmentError("M_Requirement mapping is missing")
    source = sources[requirement.mapping_id]
    if _key(source.schema, source.table) != _key("dbo", "REQUIREMENT"):
        raise AlignmentError("M_Requirement does not select dbo.REQUIREMENT")
    projections = {_key(alias): physical for alias, physical in source.projections}
    external = declarations[_key(source.schema, source.table)]

    def resolve(name: str) -> dict[str, Any]:
        physical = projections.get(_key(name))
        if physical is None:
            raise AlignmentError(f"M_Requirement: target placeholder not projected: {name}")
        column = columns[(*_key(source.schema, source.table), *_key(physical))]
        declared, loaded = external[_key(physical)]
        return _column_json(column, declared, loaded)

    cls, subject_columns = _subject(requirement.target)
    if cls != "Requirement":
        raise AlignmentError("M_Requirement has an unexpected target class")
    subject = [resolve(name) for name in subject_columns]
    required_key = [
        "WORKORDER_TYPE", "WORKORDER_BASE_ID", "WORKORDER_LOT_ID", "WORKORDER_SPLIT_ID",
        "WORKORDER_SUB_ID", "OPERATION_SEQ_NO", "PIECE_NO",
    ]
    if [column["column"].casefold() for column in subject] != [name.casefold() for name in required_key]:
        raise AlignmentError("M_Requirement subject does not use the ordered seven-column requirement key")
    if not requirement.target.endswith(" ."):
        raise AlignmentError("M_Requirement target must end in a triple terminator")
    segments = requirement.target[:-2].split(";")
    literals = []
    objects = []
    predicates: set[str] = set()
    for segment in segments[1:]:
        segment = segment.strip()
        literal = _LITERAL.fullmatch(segment)
        if literal:
            prop, name, datatype = literal.groups()
            if prop in predicates:
                raise AlignmentError(f"M_Requirement: duplicate target predicate {prop}")
            predicates.add(prop)
            predicate, expected_range = ERP_NS[prop], XSD_NS[datatype]
            if (predicate, RDF.type, OWL.DatatypeProperty) not in ontology or set(
                ontology.objects(predicate, RDFS.range)
            ) != {expected_range}:
                raise AlignmentError(f"M_Requirement: ontology datatype mismatch for {prop}")
            literals.append({"predicate": str(predicate), "xsd_datatype": str(expected_range),
                             "source": resolve(name)})
            continue
        object_match = _OBJECT.fullmatch(segment)
        if not object_match:
            raise AlignmentError(f"M_Requirement: unsupported target segment: {segment}")
        prop, template = object_match.groups()
        if prop in predicates:
            raise AlignmentError(f"M_Requirement: duplicate target predicate {prop}")
        predicates.add(prop)
        target_class, placeholders = _template(template)
        predicate = ERP_NS[prop]
        if (predicate, RDF.type, OWL.ObjectProperty) not in ontology or set(
            ontology.objects(predicate, RDFS.range)
        ) != {ERP_NS[target_class]}:
            raise AlignmentError(f"M_Requirement: ontology object range mismatch for {prop}")
        target_mappings = []
        for candidate in mappings:
            candidate_class, target_subject = _subject(candidate.target)
            if candidate_class == target_class:
                target_mappings.append((candidate, target_subject))
        if len(target_mappings) != 1:
            raise AlignmentError(f"M_Requirement: target class {target_class} has ambiguous mapping")
        target_mapping, target_subject = target_mappings[0]
        target_source = sources[target_mapping.mapping_id]
        if len(placeholders) != len(target_subject):
            raise AlignmentError(f"M_Requirement: target template arity mismatch for {prop}")
        target_projections = {_key(alias): physical for alias, physical in target_source.projections}
        if any(_key(name) not in target_projections for name in target_subject):
            raise AlignmentError(f"M_Requirement: target class {target_class} has unprojected subject columns")
        expected_pairs = {
            (_key(resolve(left)["column"])[0], _key(target_projections[_key(right)])[0])
            for left, right in zip(placeholders, target_subject)
        }
        if len(expected_pairs) != len(placeholders):
            raise AlignmentError(f"M_Requirement: duplicate object template column pairs for {prop}")
        candidates = []
        for key, rows in foreign_keys.items():
            if key[:2] != _key(source.schema, source.table):
                continue
            if _key(rows[0][7], rows[0][8]) != _key(target_source.schema, target_source.table):
                continue
            if {(_key(row[3])[0], _key(row[9])[0]) for row in rows} == expected_pairs:
                candidates.append(rows)
        if len(candidates) != 1:
            raise AlignmentError(f"M_Requirement: object property {prop} has no unique catalog foreign key")
        rows = candidates[0]
        objects.append({
            "predicate": str(predicate), "target_class": str(ERP_NS[target_class]),
            "target_mapping_id": target_mapping.mapping_id,
            "template_columns": [resolve(name) for name in placeholders],
            "constraint_name": rows[0][4],
            "foreign_key_pairs": [
                {"ordinal": row[5], "source_column": row[3],
                 "referenced_catalog": row[6], "referenced_schema": row[7],
                 "referenced_table": row[8], "referenced_column": row[9]}
                for row in rows
            ],
        })
    if len(literals) != len(source.projections):
        raise AlignmentError("M_Requirement: target literals do not cover every projected column")
    if len({_key(item["source"]["column"]) for item in literals}) != len(literals):
        raise AlignmentError("M_Requirement: duplicate or ambiguous literal source columns")
    unmapped = [
        {"catalog": table.catalog, "schema": table.schema, "table": table.name}
        for key, table in sorted(tables.items()) if key not in mapped_tables
    ]
    return {
        "summary": {
            "tables": len(tables), "columns": len(columns), "foreign_keys": len(foreign_keys),
            "foreign_key_column_pairs": sum(map(len, foreign_keys.values())),
            "mapped_tables": len(mapped_tables), "mapped_source_columns": source_column_count,
            "unmapped_tables": len(unmapped),
        },
        "requirement_evidence": {
            "mapping_id": requirement.mapping_id, "class": str(ERP_NS[cls]),
            "provenance": {
                "mapping": "ontology/erp/schema/erp-obda.obda",
                "ontology": "ontology/erp/schema/erp-schema.ttl",
                "structure": "SQL Server catalog via SQLMesh synthetic metadata views",
                "scope": "mapping evidence, not native SQLMesh or MRP calculation lineage",
            },
            "subject_template": subject, "literal_properties": literals,
            "object_properties": objects,
        },
        "diagnostics": {
            "unmapped_tables": unmapped,
            "type_normalizations": sorted(normalizations, key=lambda row: (
                row["schema"].casefold(), row["table"].casefold(), row["column"].casefold())),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata-db", type=Path, required=True,
                        help="trusted local SQLMesh synthetic development database")
    args = parser.parse_args(argv)
    try:
        metadata = read_metadata(args.metadata_db)
        validate_foreign_keys(metadata)
        _, mappings = read_mappings((ERP / "erp-obda.obda").read_text(encoding="utf-8-sig"))
        ontology = Graph().parse(ERP / "erp-schema.ttl", format="turtle")
        result = build_evidence(metadata, external_models(PROJECT / "external_models.yaml"), mappings, ontology)
    except (AlignmentError, OSError, duckdb.Error, sqlglot.errors.SqlglotError) as exc:
        print(f"Alignment failed: {exc}", file=sys.stderr)
        return 2
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
