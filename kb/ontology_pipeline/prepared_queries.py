#!/usr/bin/env python3
"""Register the reviewed MRP SQL/SPARQL templates and their ontology provenance."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
from contextlib import closing
from datetime import date, timedelta
from functools import lru_cache

import sqlglot
from knowledge_loop import (
    ROOT,
    KnowledgeLoop,
    _fingerprints,
    _shared_mappings,
    alignment,
)
from pyparsing import ParseBaseException
from rdflib import RDF, Graph
from rdflib.plugins.sparql.parser import parseQuery
from sqlglot import exp

PILOT = ROOT / "ontology/erp/ontop-ontology-poc/mrp_time_phased"
SQL_PATH = PILOT / "requirements_parameterized.sql"
SPARQL_PATH = PILOT / "requirements_parameterized.rq"
TIME_SQL_PATH = PILOT / "requirements_60day.sql"
TIME_SPARQL_PATH = PILOT / "requirements_60day.rq"
MAPPING_ID = "M_Requirement"
PARAMETERS = ("workorder_type", "workorder_base", "workorder_lot", "workorder_split", "workorder_sub")
TIME_PARAMETERS = ("part_id", "start_date")
PARAMETER_COLUMNS = ("WORKORDER_TYPE", "WORKORDER_BASE_ID", "WORKORDER_LOT_ID",
                     "WORKORDER_SPLIT_ID", "WORKORDER_SUB_ID")


def _and_terms(node: exp.Expression) -> list[exp.Expression]:
    if isinstance(node, exp.And):
        return _and_terms(node.this) + _and_terms(node.expression)
    return [node]


@lru_cache(maxsize=1)
def _ontology(sha256: str) -> Graph:
    return Graph().parse(alignment.ERP / "erp-schema.ttl", format="turtle")


def _read_pair() -> tuple[str, str, dict[str, str]]:
    fingerprints = _fingerprints()
    sql_bytes = SQL_PATH.read_bytes()
    sparql_bytes = SPARQL_PATH.read_bytes()
    sql = sql_bytes.decode("utf-8")
    sparql = sparql_bytes.decode("utf-8")
    body, replacements = re.subn(
        r"\bFOR\s+JSON\s+PATH\s*,\s*INCLUDE_NULL_VALUES\s*;\s*$", "", sql, flags=re.IGNORECASE
    )
    if replacements != 1:
        raise ValueError("Prepared SQL must end with FOR JSON PATH, INCLUDE_NULL_VALUES")
    statements = sqlglot.parse(body, read="tsql", error_level=sqlglot.ErrorLevel.RAISE)
    if len(statements) != 1 or not isinstance(statements[0], exp.Select):
        raise ValueError("Prepared SQL must contain one SELECT")
    query = statements[0]
    tables = list(query.find_all(exp.Table))
    if (len(tables) != 1 or alignment._key(tables[0].db, tables[0].name) != ("dbo", "requirement")
            or query.args.get("joins") or query.args.get("with_")):
        raise ValueError("Prepared SQL must select only dbo.REQUIREMENT")
    mapping = _shared_mappings().get(MAPPING_ID)
    if mapping is None:
        raise ValueError("The REQUIREMENT OBDA mapping is missing")
    source = alignment.parse_source(mapping.source, mapping.mapping_id)
    mapped_columns = {alignment._key(physical) for _, physical in source.projections}
    if any(alignment._key(column.name) not in mapped_columns for column in query.find_all(exp.Column)):
        raise ValueError("Prepared SQL references a column not projected by the OBDA mapping")
    where = query.args.get("where")
    terms = _and_terms(where.this) if isinstance(where, exp.Where) else []
    if len(terms) != len(PARAMETERS) or len(list(query.find_all(exp.Placeholder))) != len(PARAMETERS) or any(
        not isinstance(term, exp.EQ) or not isinstance(term.this, exp.Column)
        or term.this.name.upper() != column or not isinstance(term.expression, exp.Placeholder)
        or term.expression.this is not None
        for term, column in zip(terms, PARAMETER_COLUMNS)
    ):
        raise ValueError("Prepared SQL must bind the five ordered work-order parameters")
    try:
        parseQuery(sparql)
    except ParseBaseException as exc:
        raise ValueError(f"Invalid prepared SPARQL: {exc}") from exc
    if any(not re.search(rf"\?{parameter}\b", sparql) for parameter in PARAMETERS):
        raise ValueError("Prepared SPARQL is missing a work-order binding")
    ontology = _ontology(fingerprints["ontology_sha256"])
    names = set(re.findall(r"\berp:([A-Za-z_][A-Za-z0-9_]*)", sparql))
    if "Requirement" not in names:
        raise ValueError("Prepared SPARQL must query the Requirement class")
    for name in names:
        if not re.search(rf":{re.escape(name)}\b", mapping.target) or not any(
            ontology.objects(alignment.ERP_NS[name], RDF.type)
        ):
            raise ValueError(f"Prepared SPARQL term is absent from the mapping or ontology: {name}")
    fingerprints["sql_sha256"] = hashlib.sha256(sql_bytes).hexdigest()
    fingerprints["sparql_sha256"] = hashlib.sha256(sparql_bytes).hexdigest()
    return sql, sparql, fingerprints


def _identifier(module: str, dataset_id: str, fingerprints: dict[str, str]) -> str:
    parts = [module, dataset_id, fingerprints["sql_sha256"], fingerprints["sparql_sha256"],
             fingerprints["ontology_sha256"], fingerprints["obda_sha256"]]
    digest = hashlib.sha256(json.dumps(parts, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    return f"urn:kgla:prepared-query:v1:{module}:sha256:{digest}"


def _read_time_phased_pair() -> tuple[str, str, dict[str, str]]:
    fingerprints = _fingerprints()
    sql_bytes = TIME_SQL_PATH.read_bytes()
    sparql_bytes = TIME_SPARQL_PATH.read_bytes()
    sql, sparql = sql_bytes.decode("utf-8"), sparql_bytes.decode("utf-8")
    statements = sqlglot.parse(sql, read="tsql", error_level=sqlglot.ErrorLevel.RAISE)
    if len(statements) != 1 or not isinstance(statements[0], exp.Select):
        raise ValueError("Time-phased SQL must contain one SELECT")
    query = statements[0]
    ctes = {cte.alias_or_name: cte.this for cte in query.find_all(exp.CTE)}
    params = ctes.get("parameters")
    if (set(ctes) != {"parameters", "horizon"} or not isinstance(params, exp.Select)
            or len(params.expressions) != len(TIME_PARAMETERS)
            or len(list(query.find_all(exp.Placeholder))) != len(TIME_PARAMETERS)):
        raise ValueError("Time-phased SQL must contain two ordered parameter bindings")
    for expression, name in zip(params.expressions, TIME_PARAMETERS):
        if (not isinstance(expression, exp.Alias) or expression.alias != name
                or not isinstance(expression.this, exp.Cast)
                or not isinstance(expression.this.this, exp.Placeholder)
                or expression.this.this.this is not None):
            raise ValueError("Time-phased SQL parameter bindings have changed")
    mappings = _shared_mappings()
    sources = {"r": ("M_Requirement", "REQUIREMENT"), "op": ("M_Operation", "OPERATION"),
               "wo": ("M_WorkOrder", "WORK_ORDER")}
    all_tables = list(query.find_all(exp.Table))
    tables = [table for table in all_tables if table.db]
    if len(tables) != len(sources) or {
        (table.alias_or_name, table.db, table.name) for table in tables
    } != {(alias, "dbo", name) for alias, (_, name) in sources.items()} or {
        table.name for table in all_tables if not table.db
    } != set(ctes):
        raise ValueError("Time-phased SQL has unexpected source tables")
    for alias, (mapping_id, table) in sources.items():
        mapping = mappings.get(mapping_id)
        if mapping is None:
            raise ValueError(f"Missing OBDA mapping: {mapping_id}")
        source = alignment.parse_source(mapping.source, mapping_id)
        if (source.schema, source.table) != ("dbo", table):
            raise ValueError(f"Unexpected OBDA source: {mapping_id}")
        columns = {alignment._key(physical) for _, physical in source.projections}
        if any(alignment._key(column.name) not in columns for column in query.find_all(exp.Column)
               if column.table == alias):
            raise ValueError(f"Time-phased SQL references an unmapped column in {table}")
    if any(column.table not in {"", "h", *sources} for column in query.find_all(exp.Column)):
        raise ValueError("Time-phased SQL contains an unexpected column qualifier")
    try:
        parseQuery(sparql)
    except ParseBaseException as exc:
        raise ValueError(f"Invalid time-phased SPARQL: {exc}") from exc
    for name in TIME_PARAMETERS:
        if not re.search(rf"\?{name}\b", sparql) or re.search(
            rf"\b(?:AS|VALUES)\s+\?{name}\b", sparql, flags=re.IGNORECASE
        ):
            raise ValueError(f"Time-phased SPARQL must externally bind {name}")
    ontology = _ontology(fingerprints["ontology_sha256"])
    targets = " ".join(mappings[mapping_id].target for mapping_id, _ in sources.values())
    names = set(re.findall(r"\berp:([A-Za-z_][A-Za-z0-9_]*)", sparql))
    for name in names:
        if not re.search(rf":{re.escape(name)}\b", targets) or not any(
            ontology.objects(alignment.ERP_NS[name], RDF.type)
        ):
            raise ValueError(f"Time-phased SPARQL term is absent from the mapping or ontology: {name}")
    fingerprints["sql_sha256"] = hashlib.sha256(sql_bytes).hexdigest()
    fingerprints["sparql_sha256"] = hashlib.sha256(sparql_bytes).hexdigest()
    return sql, sparql, fingerprints


def time_phased_bindings(part_id: str, start_date: str) -> dict:
    if not isinstance(part_id, str) or not part_id or part_id.isspace():
        raise ValueError("part_id must be nonempty and fit NVARCHAR(30)")
    try:
        part_length = len(part_id.encode("utf-16-le")) // 2
    except UnicodeEncodeError as exc:
        raise ValueError("part_id must contain valid Unicode") from exc
    if part_length > 30:
        raise ValueError("part_id must be nonempty and fit NVARCHAR(30)")
    if not isinstance(start_date, str):
        raise ValueError("start_date must be an ISO date")
    try:
        start = date.fromisoformat(start_date)
        end = start + timedelta(days=60)
    except (ValueError, OverflowError) as exc:
        raise ValueError("start_date must be a valid ISO date with room for a 60-day horizon") from exc
    if start.isoformat() != start_date or start < date(1753, 1, 1):
        raise ValueError("start_date must use YYYY-MM-DD and fit the SQL Server datetime range")
    return {
        "sql_parameters": [part_id, start_date],
        "sparql_bindings": {
            "part_id": {"type": "literal", "value": part_id, "datatype": str(alignment.XSD_NS.string)},
            "start_date": {"type": "literal", "value": start_date + "T00:00:00",
                           "datatype": str(alignment.XSD_NS.dateTime)},
        },
        "horizon_end_exclusive": end.isoformat(), "horizon_days": 60,
    }


class PreparedQueries:
    def __init__(self, loop: KnowledgeLoop | None = None):
        self.loop = loop or KnowledgeLoop()

    def register_requirement(self, module: str) -> dict:
        return self._register(module, _read_pair)

    def register_time_phased(self, module: str) -> dict:
        return self._register(module, _read_time_phased_pair)

    def _register(self, module: str, reader) -> dict:
        before = _fingerprints()
        _, _, fingerprints = reader()
        if before != _fingerprints():
            raise ValueError("Source artifacts changed during prepared-query validation")
        dataset = self.loop.register_query(module, MAPPING_ID)
        identifier = _identifier(module, dataset["id"], fingerprints)
        with closing(self.loop._connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            self.loop._current(conn)
            conn.execute(
                "CREATE TABLE IF NOT EXISTS prepared_queries ("
                "id TEXT PRIMARY KEY, module TEXT NOT NULL, dataset_query_id TEXT NOT NULL, "
                "sql_sha256 TEXT NOT NULL, sparql_sha256 TEXT NOT NULL, ontology_sha256 TEXT NOT NULL, "
                "obda_sha256 TEXT NOT NULL)"
            )
            conn.execute(
                "INSERT OR IGNORE INTO prepared_queries VALUES (?, ?, ?, ?, ?, ?, ?)",
                (identifier, module, dataset["id"], fingerprints["sql_sha256"],
                 fingerprints["sparql_sha256"], fingerprints["ontology_sha256"], fingerprints["obda_sha256"]),
            )
        return self.get(identifier)

    def get(self, identifier: str) -> dict:
        with closing(self.loop._connect()) as conn:
            self.loop._current(conn)
            exists = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'prepared_queries'"
            ).fetchone()
            row = conn.execute(
                "SELECT module, dataset_query_id, sql_sha256, sparql_sha256, ontology_sha256, obda_sha256 "
                "FROM prepared_queries WHERE id = ?", (identifier,)
            ).fetchone() if exists else None
        if row is None:
            raise ValueError("Unknown prepared-query identifier")
        module, dataset_id, sql_hash, sparql_hash, ontology_hash, obda_hash = row
        if SQL_PATH.is_file() and hashlib.sha256(SQL_PATH.read_bytes()).hexdigest() == sql_hash:
            sql_path, sparql_path, parameters, reader = SQL_PATH, SPARQL_PATH, PARAMETERS, _read_pair
        elif TIME_SQL_PATH.is_file() and hashlib.sha256(TIME_SQL_PATH.read_bytes()).hexdigest() == sql_hash:
            sql_path, sparql_path, parameters, reader = (
                TIME_SQL_PATH, TIME_SPARQL_PATH, TIME_PARAMETERS, _read_time_phased_pair
            )
        else:
            raise ValueError("Prepared query or its ontology/mapping changed; register the current version")
        sql, sparql, fingerprints = reader()
        if ((sql_hash, sparql_hash, ontology_hash, obda_hash) !=
                tuple(fingerprints[key] for key in ("sql_sha256", "sparql_sha256", "ontology_sha256", "obda_sha256"))
                or identifier != _identifier(module, dataset_id, fingerprints)):
            raise ValueError("Prepared query or its ontology/mapping changed; register the current version")
        dataset = self.loop.get_query(dataset_id)
        if not dataset["active"] or dataset["module"] != module or dataset["mapping_id"] != MAPPING_ID:
            raise ValueError("Prepared query does not reference an active matching dataset")
        return {
            "id": identifier, "module": module, "dataset_query_id": dataset_id, "mapping_id": MAPPING_ID,
            "ontology": str((alignment.ERP / "erp-schema.ttl").relative_to(ROOT)),
            "sql_path": str(sql_path.relative_to(ROOT)), "sparql_path": str(sparql_path.relative_to(ROOT)),
            "sql_sha256": sql_hash, "sparql_sha256": sparql_hash,
            "ontology_sha256": ontology_hash, "obda_sha256": obda_hash,
            "parameters": list(parameters), "sql": sql, "sparql": sparql,
        }

    def bind_time_phased(self, identifier: str, part_id: str, start_date: str,
                         end_date: str | None = None) -> dict:
        bindings = time_phased_bindings(part_id, start_date)
        if end_date is not None and end_date != bindings["horizon_end_exclusive"]:
            raise ValueError("end_date must equal start_date plus 60 days, exclusive")
        query = self.get(identifier)
        if query["sql_path"] != str(TIME_SQL_PATH.relative_to(ROOT)):
            raise ValueError("Identifier is not the 60-day time-phased source query")
        return {"id": identifier, **bindings}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    register = commands.add_parser("register-requirement")
    register.add_argument("--module", default="mrp_time_phased")
    time_register = commands.add_parser("register-time-phased")
    time_register.add_argument("--module", default="mrp_time_phased")
    get = commands.add_parser("get")
    get.add_argument("identifier")
    args = parser.parse_args(argv)
    registry = PreparedQueries()
    try:
        if args.command == "register-requirement":
            result = registry.register_requirement(args.module)
        elif args.command == "register-time-phased":
            result = registry.register_time_phased(args.module)
        else:
            result = registry.get(args.identifier)
    except (ValueError, OSError, sqlite3.Error, sqlglot.errors.SqlglotError) as exc:
        print(f"Prepared query failed: {exc}", file=sys.stderr)
        return 2
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
