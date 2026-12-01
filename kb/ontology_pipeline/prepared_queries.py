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
MAPPING_ID = "M_Requirement"
PARAMETERS = ("workorder_type", "workorder_base", "workorder_lot", "workorder_split", "workorder_sub")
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


class PreparedQueries:
    def __init__(self, loop: KnowledgeLoop | None = None):
        self.loop = loop or KnowledgeLoop()

    def register_requirement(self, module: str) -> dict:
        before = _fingerprints()
        _, _, fingerprints = _read_pair()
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
        sql, sparql, fingerprints = _read_pair()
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
            "sql_path": str(SQL_PATH.relative_to(ROOT)), "sparql_path": str(SPARQL_PATH.relative_to(ROOT)),
            "sql_sha256": sql_hash, "sparql_sha256": sparql_hash,
            "ontology_sha256": ontology_hash, "obda_sha256": obda_hash,
            "parameters": list(PARAMETERS), "sql": sql, "sparql": sparql,
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    register = commands.add_parser("register-requirement")
    register.add_argument("--module", default="mrp_time_phased")
    get = commands.add_parser("get")
    get.add_argument("identifier")
    args = parser.parse_args(argv)
    registry = PreparedQueries()
    try:
        result = registry.register_requirement(args.module) if args.command == "register-requirement" \
            else registry.get(args.identifier)
    except (ValueError, OSError, sqlite3.Error, sqlglot.errors.SqlglotError) as exc:
        print(f"Prepared query failed: {exc}", file=sys.stderr)
        return 2
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
