#!/usr/bin/env python3
"""Local synthetic ontology-evidence registry and dataset-query identifiers."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
TOPOLOGY = ROOT / "Utilities/SQLMesh/erp_topology"
sys.path.insert(0, str(TOPOLOGY))

import solder_alignment as alignment
from rdflib import Graph

STATE = Path(__file__).resolve().parent / "state"
DATABASE_NAME = "knowledge.sqlite3"
APP_ID = 0x4B474C41
MODULE_RE = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}")


def query_identifier(module: str, catalog: str, schema: str, table: str, source_sql: str) -> str:
    """Content-derived identity for a query in a particular module and dataset."""
    if not MODULE_RE.fullmatch(module):
        raise ValueError("Module must be a short ASCII identifier")
    if not all(isinstance(part, str) and part for part in (catalog, schema, table, source_sql)):
        raise ValueError("Dataset components and source SQL must be nonempty strings")
    digest = hashlib.sha256(source_sql.encode("utf-8")).hexdigest()
    components = (module, catalog, schema, table)
    return "urn:kgla:dataset-query:v1:" + ":".join(quote(part, safe="") for part in components) + ":sha256:" + digest


def _fingerprints() -> dict[str, str]:
    ddl_hash = hashlib.sha256()
    files = sorted((ROOT / "ontology/erp/ddl").glob("*.sql"))
    if not files:
        raise ValueError("No ERP DDL files found")
    for path in files:
        ddl_hash.update(path.name.encode("utf-8") + b"\0")
        ddl_hash.update(hashlib.sha256(path.read_bytes()).digest())
    return {
        "obda_sha256": hashlib.sha256((alignment.ERP / "erp-obda.obda").read_bytes()).hexdigest(),
        "ontology_sha256": hashlib.sha256((alignment.ERP / "erp-schema.ttl").read_bytes()).hexdigest(),
        "external_models_sha256": hashlib.sha256((TOPOLOGY / "external_models.yaml").read_bytes()).hexdigest(),
        "ddl_sha256": ddl_hash.hexdigest(),
        "alignment_sha256": hashlib.sha256((TOPOLOGY / "solder_alignment.py").read_bytes()).hexdigest(),
    }


def _validate_record(row: tuple, current_mappings: dict[str, alignment.Mapping]) -> None:
    identifier, module, catalog, schema, table, mapping_id, source_sql, active = row
    if active not in (0, 1) or catalog != alignment.CATALOG:
        raise ValueError("Invalid stored dataset query metadata")
    if identifier != query_identifier(module, catalog, schema, table, source_sql):
        raise ValueError("Stored dataset query identifier does not match its content")
    source = alignment.parse_source(source_sql, mapping_id)
    if alignment._key(source.schema, source.table) != alignment._key(schema, table):
        raise ValueError("Stored dataset query does not match its dataset")
    if active:
        mapping = current_mappings.get(mapping_id)
        if mapping is None or mapping.source != source_sql:
            raise ValueError("Active dataset query does not match the shared OBDA mapping")


def _shared_mappings() -> dict[str, alignment.Mapping]:
    _, mappings = alignment.read_mappings((alignment.ERP / "erp-obda.obda").read_text(encoding="utf-8-sig"))
    return {mapping.mapping_id: mapping for mapping in mappings}


class KnowledgeLoop:
    def __init__(self, state_dir: Path = STATE):
        self.state_dir = state_dir
        self.path = state_dir / DATABASE_NAME

    def _connect(self, *, create: bool = False) -> sqlite3.Connection:
        if self.state_dir.is_symlink() or self.path.is_symlink():
            raise ValueError("Knowledge-loop state must not be a symbolic link")
        if create:
            self.state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
            if not self.path.exists():
                flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
                fd = os.open(self.path, flags, 0o600)
                os.close(fd)
                conn = sqlite3.connect(self.path)
                conn.execute(f"PRAGMA application_id = {APP_ID}")
                conn.executescript("""
                    CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                    CREATE TABLE dataset_queries (
                        id TEXT PRIMARY KEY, module TEXT NOT NULL, catalog TEXT NOT NULL,
                        schema_name TEXT NOT NULL, table_name TEXT NOT NULL,
                        mapping_id TEXT NOT NULL, source_sql TEXT NOT NULL,
                        active INTEGER NOT NULL CHECK (active IN (0, 1))
                    );
                    CREATE INDEX query_module ON dataset_queries(module, active, mapping_id);
                """)
                conn.commit()
                conn.close()
        if not self.path.is_file():
            raise FileNotFoundError("Knowledge loop has not been built")
        conn = sqlite3.connect(self.path)
        if conn.execute("PRAGMA application_id").fetchone()[0] != APP_ID:
            conn.close()
            raise ValueError("Refusing to use a database not created by this knowledge loop")
        return conn

    @staticmethod
    def _current(conn: sqlite3.Connection) -> None:
        saved = dict(conn.execute(
            "SELECT key, value FROM meta WHERE key IN "
            "('obda_sha256', 'ontology_sha256', 'external_models_sha256', 'ddl_sha256', 'alignment_sha256')"
        ))
        if saved != _fingerprints():
            raise ValueError("Knowledge-loop source artifacts changed; refresh the synthetic metadata")

    def refresh(self, metadata_db: Path) -> dict:
        """Validate the complete mapping and atomically refresh local evidence."""
        before = _fingerprints()
        metadata = alignment.read_metadata(metadata_db)
        alignment.validate_foreign_keys(metadata)
        _, mappings = alignment.read_mappings((alignment.ERP / "erp-obda.obda").read_text(encoding="utf-8-sig"))
        ontology = Graph().parse(alignment.ERP / "erp-schema.ttl", format="turtle")
        declarations = alignment.external_models(TOPOLOGY / "external_models.yaml")
        evidence = alignment.build_evidence(metadata, declarations, mappings, ontology)
        if before != _fingerprints():
            raise ValueError("Source artifacts changed during knowledge-loop refresh")
        sources = {mapping.mapping_id: (mapping, alignment.parse_source(mapping.source, mapping.mapping_id))
                   for mapping in mappings}
        tables = {alignment._key(schema, table): (catalog, schema, table)
                  for catalog, schema, table in metadata["tables"]}
        canonical = {key: sorted(rows, key=lambda row: json.dumps(row, default=str))
                     for key, rows in metadata.items()}
        topology_fingerprint = hashlib.sha256(
            json.dumps(canonical, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
        ).hexdigest()
        with closing(self._connect(create=True)) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            pairs = {(module, mapping_id) for module, mapping_id in conn.execute(
                "SELECT DISTINCT module, mapping_id FROM dataset_queries"
            )}
            pairs.update(("ontology_alignment", mapping_id) for mapping_id in sources)
            pairs.add(("mrp_time_phased", "M_Requirement"))
            conn.execute("UPDATE dataset_queries SET active = 0")
            for module, mapping_id in sorted(pairs):
                if mapping_id not in sources:
                    continue
                mapping, source = sources[mapping_id]
                catalog, schema, table = tables[alignment._key(source.schema, source.table)]
                identifier = query_identifier(module, catalog, schema, table, mapping.source)
                conn.execute(
                    "INSERT INTO dataset_queries VALUES (?, ?, ?, ?, ?, ?, ?, 1) "
                    "ON CONFLICT(id) DO UPDATE SET mapping_id = excluded.mapping_id, active = 1",
                    (identifier, module, catalog, schema, table, mapping_id, mapping.source),
                )
            values = {
                **before,
                "topology_sha256": topology_fingerprint,
                "requirement_evidence": json.dumps(evidence["requirement_evidence"], sort_keys=True),
                "summary": json.dumps(evidence["summary"], sort_keys=True),
                "diagnostics": json.dumps(evidence["diagnostics"], sort_keys=True),
            }
            conn.executemany("INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)", values.items())
            count = conn.execute("SELECT COUNT(*) FROM dataset_queries WHERE active = 1").fetchone()[0]
        return {"summary": evidence["summary"], "active_dataset_queries": count,
                "topology_sha256": topology_fingerprint}

    def list_queries(self, module: str | None = None, limit: int = 50, offset: int = 0) -> dict:
        if module is not None and not MODULE_RE.fullmatch(module):
            raise ValueError("Invalid module")
        if not isinstance(limit, int) or not 1 <= limit <= 100 or not isinstance(offset, int) or offset < 0:
            raise ValueError("limit must be 1..100 and offset must be nonnegative")
        with closing(self._connect()) as conn:
            self._current(conn)
            where = "active = 1" + (" AND module = ?" if module else "")
            params = (module,) if module else ()
            total = conn.execute(f"SELECT COUNT(*) FROM dataset_queries WHERE {where}", params).fetchone()[0]
            rows = conn.execute(
                "SELECT id, module, catalog, schema_name, table_name, mapping_id, source_sql, active "
                f"FROM dataset_queries WHERE {where} ORDER BY module, mapping_id LIMIT ? OFFSET ?",
                (*params, limit, offset),
            ).fetchall()
            mappings = _shared_mappings()
            for row in rows:
                _validate_record(row, mappings)
        return {"total": total, "offset": offset, "queries": [
            {"id": row[0], "module": row[1], "dataset": {"catalog": row[2], "schema": row[3], "table": row[4]},
             "mapping_id": row[5]} for row in rows
        ]}

    def get_query(self, query_id: str) -> dict:
        with closing(self._connect()) as conn:
            self._current(conn)
            row = conn.execute(
                "SELECT id, module, catalog, schema_name, table_name, mapping_id, source_sql, active "
                "FROM dataset_queries WHERE id = ?", (query_id,)
            ).fetchone()
            if row is not None:
                _validate_record(row, _shared_mappings())
        if row is None:
            raise ValueError("Unknown dataset query identifier")
        return {"id": row[0], "module": row[1],
                "dataset": {"catalog": row[2], "schema": row[3], "table": row[4]},
                "mapping_id": row[5], "source_sql": row[6], "active": bool(row[7])}

    def register_query(self, module: str, mapping_id: str) -> dict:
        if not MODULE_RE.fullmatch(module):
            raise ValueError("Invalid module")
        with closing(self._connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            self._current(conn)
            row = conn.execute(
                "SELECT id, module, catalog, schema_name, table_name, mapping_id, source_sql, active "
                "FROM dataset_queries "
                "WHERE module = 'ontology_alignment' AND mapping_id = ? AND active = 1", (mapping_id,)
            ).fetchone()
            if row is None:
                raise ValueError("Unknown or inactive shared OBDA mapping")
            _validate_record(row, _shared_mappings())
            _, _, catalog, schema, table, _, source_sql, _ = row
            identifier = query_identifier(module, catalog, schema, table, source_sql)
            conn.execute(
                "INSERT INTO dataset_queries VALUES (?, ?, ?, ?, ?, ?, ?, 1) "
                "ON CONFLICT(id) DO UPDATE SET active = 1",
                (identifier, module, catalog, schema, table, mapping_id, source_sql),
            )
        return self.get_query(identifier)

    def requirement(self) -> dict:
        with closing(self._connect()) as conn:
            self._current(conn)
            row = conn.execute("SELECT value FROM meta WHERE key = 'requirement_evidence'").fetchone()
            query = conn.execute(
                "SELECT id, module, catalog, schema_name, table_name, mapping_id, source_sql, active "
                "FROM dataset_queries WHERE module = 'mrp_time_phased' "
                "AND mapping_id = 'M_Requirement' AND active = 1"
            ).fetchone()
            if query is not None:
                _validate_record(query, _shared_mappings())
        if row is None or query is None:
            raise ValueError("Requirement evidence is missing; refresh the knowledge loop")
        return {"dataset_query_id": query[0], "evidence": json.loads(row[0])}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    refresh = commands.add_parser("refresh")
    refresh.add_argument("--metadata-db", type=Path, required=True)
    listing = commands.add_parser("list")
    listing.add_argument("--module")
    listing.add_argument("--limit", type=int, default=50)
    listing.add_argument("--offset", type=int, default=0)
    get = commands.add_parser("get")
    get.add_argument("query_id")
    register = commands.add_parser("register")
    register.add_argument("module")
    register.add_argument("mapping_id")
    commands.add_parser("requirement")
    args = parser.parse_args(argv)
    loop = KnowledgeLoop()
    try:
        if args.command == "refresh":
            result = loop.refresh(args.metadata_db)
        elif args.command == "list":
            result = loop.list_queries(args.module, args.limit, args.offset)
        elif args.command == "get":
            result = loop.get_query(args.query_id)
        elif args.command == "register":
            result = loop.register_query(args.module, args.mapping_id)
        else:
            result = loop.requirement()
    except (ValueError, OSError, sqlite3.Error) as exc:
        print(f"Knowledge loop failed: {exc}", file=sys.stderr)
        return 2
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
