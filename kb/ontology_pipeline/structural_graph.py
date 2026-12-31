#!/usr/bin/env python3
"""Publish synthetic SQLMesh structural metadata to an isolated local ArangoDB."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
from pathlib import Path
from urllib.parse import urlsplit

import requests
from knowledge_loop import _fingerprints, alignment

DATABASE = "erp_topology"
GRAPH = "erp_schema"
VERTICES = "erp_schema_vertices"
EDGES = "erp_schema_edges"
STATE = "erp_schema_state"
BATCH_SIZE = 1000


def _digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str).encode("utf-8")
    ).hexdigest()


def _key(snapshot: str, kind: str, *parts: object) -> str:
    return "k" + _digest([snapshot, kind, *parts])


def graph_documents(metadata: dict[str, list[tuple]]) -> tuple[str, list[dict], list[dict], dict]:
    """Build deterministic, snapshot-scoped vertices and edges, never SQL or row data."""
    tables, columns, foreign_keys = alignment._catalog(metadata)
    canonical = {key: sorted(rows, key=lambda row: json.dumps(row, default=str))
                 for key, rows in metadata.items()}
    snapshot = hashlib.sha256(
        json.dumps(canonical, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    ).hexdigest()

    def vertex_id(kind: str, *parts: object) -> str:
        return f"{VERTICES}/{_key(snapshot, kind, *parts)}"

    vertices = []
    edges = []
    for table in sorted(tables.values(), key=lambda item: (item.catalog, item.schema, item.name)):
        identity = (table.catalog, table.schema, table.name)
        vertices.append({"_key": _key(snapshot, "table", *identity), "snapshot": snapshot,
                         "kind": "table", "catalog": table.catalog, "schema": table.schema, "name": table.name})
    for column in sorted(columns.values(), key=lambda item: (
        item.table.catalog, item.table.schema, item.table.name, item.ordinal
    )):
        table = column.table
        table_identity = (table.catalog, table.schema, table.name)
        identity = (*table_identity, column.name)
        vertices.append({
            "_key": _key(snapshot, "column", *identity), "snapshot": snapshot, "kind": "column",
            "catalog": table.catalog, "schema": table.schema, "table": table.name, "name": column.name,
            "ordinal": column.ordinal, "data_type": column.data_type, "length": column.length,
            "precision": column.precision, "scale": column.scale, "nullable": column.nullable == "YES",
        })
        edges.append({
            "_key": _key(snapshot, "has_column", *identity), "_from": vertex_id("table", *table_identity),
            "_to": vertex_id("column", *identity), "snapshot": snapshot, "kind": "has_column",
        })
    for rows in foreign_keys.values():
        _, schema, table, _, constraint, _, _, ref_schema, ref_table, _ = rows[0]
        source_table = tables[alignment._key(schema, table)]
        target_table = tables[alignment._key(ref_schema, ref_table)]
        source = (source_table.catalog, source_table.schema, source_table.name)
        target = (target_table.catalog, target_table.schema, target_table.name)
        edges.append({
            "_key": _key(snapshot, "foreign_key", *source, constraint),
            "_from": vertex_id("table", *source), "_to": vertex_id("table", *target),
            "snapshot": snapshot, "kind": "foreign_key", "constraint": constraint,
        })
        for row in rows:
            _, _, _, column, _, ordinal, _, _, _, ref_column = row
            source_column = columns[alignment._key(schema, table, column)]
            target_column = columns[alignment._key(ref_schema, ref_table, ref_column)]
            edges.append({
                "_key": _key(snapshot, "foreign_key_column", *source, constraint, ordinal),
                "_from": vertex_id("column", *source, source_column.name),
                "_to": vertex_id("column", *target, target_column.name),
                "snapshot": snapshot, "kind": "foreign_key_column",
                "constraint": constraint, "ordinal": ordinal,
            })
    counts = {"tables": len(tables), "columns": len(columns), "foreign_keys": len(foreign_keys),
              "foreign_key_column_pairs": sum(len(rows) for rows in foreign_keys.values()),
              "vertices": len(vertices), "edges": len(edges)}
    return snapshot, vertices, edges, counts


class StructuralGraph:
    def __init__(self, url: str, password_file: Path):
        parsed = urlsplit(url)
        if (parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or not parsed.port
                or parsed.username or parsed.password or parsed.path not in ("", "/")
                or parsed.query or parsed.fragment):
            raise ValueError("Graph URL must be an HTTP loopback address with an explicit port")
        if not password_file.is_absolute() or password_file.is_symlink() or not password_file.is_file():
            raise ValueError("Graph password must be an absolute, non-symlink file")
        if stat.S_IMODE(password_file.stat().st_mode) & 0o077:
            raise ValueError("Graph password file must not be accessible to group or other users")
        password = password_file.read_text(encoding="utf-8").strip()
        if not password:
            raise ValueError("Graph password file is empty")
        self.url = url.rstrip("/") + f"/_db/{DATABASE}"
        self.session = requests.Session()
        self.session.trust_env = False
        self.session.auth = ("erp_topology_writer", password)

    def _request(self, method: str, path: str, *, payload: object = None, allow_missing: bool = False):
        response = self.session.request(method, self.url + path, json=payload, timeout=60, allow_redirects=False)
        if response.status_code == 404 and allow_missing:
            return None
        response.raise_for_status()
        if not response.ok or 300 <= response.status_code < 400:
            raise ValueError(f"Unexpected graph response: HTTP {response.status_code}")
        return response.json()

    def _ensure_graph(self) -> None:
        graph = self._request("GET", f"/_api/gharial/{GRAPH}", allow_missing=True)
        if graph is None:
            for name in (VERTICES, EDGES, STATE):
                if self._request("GET", f"/_api/collection/{name}", allow_missing=True) is not None:
                    raise ValueError(f"Refusing to reuse an existing graph collection: {name}")
            self._request("POST", "/_api/gharial", payload={
                "name": GRAPH, "edgeDefinitions": [{"collection": EDGES, "from": [VERTICES], "to": [VERTICES]}],
            })
            graph = self._request("GET", f"/_api/gharial/{GRAPH}")
        definitions = graph["graph"]["edgeDefinitions"]
        if (len(definitions) != 1 or definitions[0]["collection"] != EDGES
                or definitions[0]["from"] != [VERTICES] or definitions[0]["to"] != [VERTICES]):
            raise ValueError("Existing graph has an unexpected edge definition")
        if self._request("GET", f"/_api/collection/{STATE}", allow_missing=True) is None:
            self._request("POST", "/_api/collection", payload={"name": STATE})

    def _upload(self, collection: str, documents: list[dict]) -> None:
        for start in range(0, len(documents), BATCH_SIZE):
            batch = documents[start:start + BATCH_SIZE]
            result = self._request(
                "POST", f"/_api/document/{collection}?overwriteMode=replace", payload=batch
            )
            if not isinstance(result, list) or len(result) != len(batch):
                raise ValueError(f"Unexpected {collection} batch result")
            for item, expected in zip(result, batch):
                if item.get("error") or item.get("_key") != expected["_key"]:
                    raise ValueError(f"Failed to write a {collection} document: {item}")

    def _query(self, query: str, bind_vars: dict) -> list:
        result = self._request("POST", "/_api/cursor", payload={
            "query": query, "bindVars": bind_vars, "batchSize": 1000,
        })
        rows = list(result["result"])
        while result.get("hasMore"):
            result = self._request("PUT", f"/_api/cursor/{result['id']}")
            rows.extend(result["result"])
        return rows

    def publish(self, metadata_db: Path) -> dict:
        before = _fingerprints()["ddl_sha256"]
        metadata = alignment.read_metadata(metadata_db)
        alignment.validate_foreign_keys(metadata)
        snapshot, vertices, edges, counts = graph_documents(metadata)
        if before != _fingerprints()["ddl_sha256"]:
            raise ValueError("DDL changed while building the structural graph")
        self._ensure_graph()
        self._upload(VERTICES, vertices)
        self._upload(EDGES, edges)
        result = self._query(
            "RETURN {vertices: LENGTH(FOR v IN erp_schema_vertices FILTER v.snapshot == @snapshot RETURN 1), "
            "edges: LENGTH(FOR e IN erp_schema_edges FILTER e.snapshot == @snapshot RETURN 1)}",
            {"snapshot": snapshot},
        )
        if result != [{"vertices": counts["vertices"], "edges": counts["edges"]}]:
            raise ValueError("Graph snapshot counts do not match the metadata source")
        self._request("POST", f"/_api/document/{STATE}?overwriteMode=replace", payload={
            "_key": "current", "snapshot": snapshot, "ddl_sha256": before, **counts,
        })
        return {"snapshot": snapshot, **counts}

    def neighbors(self, schema: str, table: str, limit: int = 100) -> dict:
        if not isinstance(schema, str) or not schema or not isinstance(table, str) or not table:
            raise ValueError("Schema and table must be nonempty strings")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 1000:
            raise ValueError("limit must be 1..1000")
        current = self._request("GET", f"/_api/document/{STATE}/current")
        snapshot = current["snapshot"]
        start = f"{VERTICES}/{_key(snapshot, 'table', alignment.CATALOG, schema, table)}"
        if self._request("GET", f"/_api/document/{start}", allow_missing=True) is None:
            raise ValueError(f"Unknown table: {schema}.{table}")
        rows = self._query(
            f"FOR v, e IN 1..1 ANY @start GRAPH '{GRAPH}' "
            "PRUNE e != null AND e.kind != 'foreign_key' "
            "FILTER e.kind == 'foreign_key' AND e.snapshot == @snapshot "
            "SORT v.schema, v.name, e.constraint "
            "LIMIT @limit RETURN {schema: v.schema, table: v.name, constraint: e.constraint, "
            "direction: e._from == @start ? 'outbound' : 'inbound'}",
            {"start": start, "snapshot": snapshot, "limit": limit + 1},
        )
        return {"snapshot": snapshot, "schema": schema, "table": table,
                "neighbors": rows[:limit], "truncated": len(rows) > limit}


def configured_graph() -> StructuralGraph:
    url = os.environ.get("ERP_GRAPH_URL", "")
    password_file = os.environ.get("ERP_GRAPH_PASSWORD_FILE", "")
    if not url or not password_file:
        raise ValueError("ERP_GRAPH_URL and ERP_GRAPH_PASSWORD_FILE are required")
    return StructuralGraph(url, Path(password_file))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    publish = commands.add_parser("publish")
    publish.add_argument("--metadata-db", type=Path, required=True)
    neighbors = commands.add_parser("neighbors")
    neighbors.add_argument("--schema", required=True)
    neighbors.add_argument("--table", required=True)
    neighbors.add_argument("--limit", type=int, default=100)
    args = parser.parse_args(argv)
    try:
        graph = configured_graph()
        result = (graph.publish(args.metadata_db) if args.command == "publish"
                  else graph.neighbors(args.schema, args.table, args.limit))
    except (ValueError, OSError, requests.RequestException, alignment.duckdb.Error) as exc:
        print(f"Structural graph failed: {exc}", file=sys.stderr)
        return 2
    json.dump(result, sys.stdout, indent=2)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
