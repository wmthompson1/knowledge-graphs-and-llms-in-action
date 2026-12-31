import re
import sqlite3
import tempfile
import unittest
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from urllib.parse import quote
from unittest.mock import patch

import duckdb
import prepared_queries as prepared
from rdflib import RDF, XSD, Graph, Literal, Namespace, URIRef
from rdflib.plugins.sparql import prepareQuery


class FakeLoop:
    def __init__(self, path):
        self.path = path

    def _connect(self):
        return sqlite3.connect(self.path)

    def _current(self, conn):
        pass

    def register_query(self, module, mapping_id):
        return {"id": f"dataset:{module}", "module": module, "mapping_id": mapping_id, "active": True}

    def get_query(self, identifier):
        return {"module": identifier.removeprefix("dataset:"), "mapping_id": "M_Requirement", "active": True}


class PreparedQueryTests(unittest.TestCase):
    def test_registration_is_stable_and_rejects_changed_templates(self):
        with tempfile.TemporaryDirectory() as directory:
            loop = FakeLoop(Path(directory) / "registry.sqlite3")
            registry = prepared.PreparedQueries(loop)
            first = registry.register_requirement("mrp_time_phased")
            self.assertEqual(registry.register_requirement("mrp_time_phased")["id"], first["id"])
            self.assertNotEqual(registry.register_requirement("another_module")["id"], first["id"])
            self.assertEqual(first["parameters"], list(prepared.PARAMETERS))
            with sqlite3.connect(loop.path) as conn:
                columns = {row[1] for row in conn.execute("PRAGMA table_info(prepared_queries)")}
                self.assertNotIn("sql", columns)
                self.assertNotIn("sparql", columns)
            sql, sparql, fingerprints = prepared._read_pair()
            with patch.object(prepared, "_read_pair", return_value=(
                sql, sparql, {**fingerprints, "sql_sha256": "changed"}
            )), self.assertRaisesRegex(ValueError, "changed"):
                registry.get(first["id"])

    def test_sql_and_sparql_bind_values_without_changing_the_template(self):
        sql, sparql, fingerprints = prepared._read_pair()
        identifier = prepared._identifier("mrp_time_phased", "dataset:mrp_time_phased", fingerprints)
        sql = re.sub(r"\bFOR\s+JSON\s+PATH\s*,\s*INCLUDE_NULL_VALUES\s*;\s*$", "", sql,
                     flags=re.IGNORECASE)
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.execute("ATTACH DATABASE ':memory:' AS dbo")
        columns = ["WORKORDER_TYPE", "WORKORDER_BASE_ID", "WORKORDER_LOT_ID", "WORKORDER_SPLIT_ID",
                   "WORKORDER_SUB_ID", "OPERATION_SEQ_NO", "PIECE_NO", "SITE_ID", "PART_ID",
                   "SUBORD_WO_SUB_ID", "QTY_PER", "QTY_PER_TYPE", "FIXED_QTY", "CALC_QTY",
                   "ISSUED_QTY", "ALLOCATED_QTY", "FULFILLED_QTY", "USAGE_UM", "REQUIRED_DATE", "STATUS"]
        con.execute("CREATE TABLE dbo.REQUIREMENT (" + ", ".join(f"{name} TEXT" for name in columns) + ")")
        base = "A' OR 1=1 --"
        row = ("W", base, "L", "S", "U", "1", "1", "SITE", "ABC", None,
               "1", "V", "0", None, "0", "0", "0", None, None, "OPEN")
        con.execute("INSERT INTO dbo.REQUIREMENT VALUES (" + ",".join("?" for _ in row) + ")", row)
        self.assertEqual(len(con.execute(sql, row[:5]).fetchall()), 1)
        self.assertEqual(con.execute(sql, ("W", "other", "L", "S", "U")).fetchall(), [])

        erp = Namespace("http://example.com/erp#")
        graph = Graph()
        node = URIRef("urn:synthetic:requirement")
        graph.add((node, RDF.type, erp.Requirement))
        properties = {
            "requirement_workorderType": "W", "requirement_workorderBaseId": base,
            "requirement_workorderLotId": "L", "requirement_workorderSplitId": "S",
            "requirement_workorderSubId": "U", "requirement_operationSeqNo": "1",
            "requirement_pieceNo": "1", "requirement_siteId": "SITE", "requirement_qtyPer": "1",
            "requirement_qtyPerType": "V", "requirement_fixedQty": "0", "requirement_issuedQty": "0",
            "requirement_allocatedQty": "0", "requirement_fulfilledQty": "0", "requirement_status": "OPEN",
        }
        for name, value in properties.items():
            graph.add((node, erp[name], Literal(value)))
        bindings = dict(zip(prepared.PARAMETERS, map(Literal, row[:5])))
        self.assertEqual(len(list(graph.query(sparql, initBindings=bindings))), 1)
        bindings["workorder_base"] = Literal("other")
        self.assertEqual(len(list(graph.query(sparql, initBindings=bindings))), 0)
        self.assertEqual(identifier, prepared._identifier("mrp_time_phased", "dataset:mrp_time_phased", fingerprints))

    def test_time_phased_identity_and_binding_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            registry = prepared.PreparedQueries(FakeLoop(Path(directory) / "registry.sqlite3"))
            legacy = registry.register_requirement("mrp_time_phased")
            query = registry.register_time_phased("mrp_time_phased")
            self.assertNotEqual(query["id"], legacy["id"])
            self.assertEqual(query["id"], registry.register_time_phased("mrp_time_phased")["id"])
            first = registry.bind_time_phased(query["id"], "ABC", "2026-01-01")
            second = registry.bind_time_phased(query["id"], "A' OR 1=1 --", "2024-02-01")
            self.assertEqual(first["id"], second["id"])
            self.assertEqual(first["horizon_end_exclusive"], "2026-03-02")
            self.assertEqual(second["horizon_end_exclusive"], "2024-04-01")
            self.assertEqual(first, registry.bind_time_phased(query["id"], "ABC", "2026-01-01", None))
            self.assertEqual(first, registry.bind_time_phased(query["id"], "ABC", "2026-01-01", "2026-03-02"))
            with self.assertRaisesRegex(ValueError, "plus 60 days"):
                registry.bind_time_phased(query["id"], "ABC", "2026-01-01", "2026-03-31")
            self.assertEqual(second["sql_parameters"], ["A' OR 1=1 --", "2024-02-01"])
            self.assertEqual(second["sparql_bindings"]["start_date"]["value"], "2024-02-01T00:00:00")
            self.assertEqual(registry.get(legacy["id"])["id"], legacy["id"])
            with self.assertRaisesRegex(ValueError, "not the 60-day"):
                registry.bind_time_phased(legacy["id"], "ABC", "2026-01-01")
            for part, start in [("", "2026-01-01"), ("X" * 31, "2026-01-01"),
                                ("ABC", None), ("ABC", "20260101"), ("ABC", "1752-12-31"),
                                ("ABC", "9999-12-31")]:
                with self.subTest(part=part, start=start), self.assertRaises(ValueError):
                    registry.bind_time_phased(query["id"], part, start)
            sql, sparql, fingerprints = prepared._read_time_phased_pair()
            for key in ("sql_sha256", "sparql_sha256", "ontology_sha256", "obda_sha256"):
                changed = {**fingerprints, key: "changed"}
                self.assertNotEqual(
                    query["id"], prepared._identifier("mrp_time_phased", query["dataset_query_id"], changed)
                )
            with patch.object(prepared, "_read_time_phased_pair", return_value=(
                sql, sparql, {**fingerprints, "sparql_sha256": "changed"}
            )), self.assertRaisesRegex(ValueError, "changed"):
                registry.get(query["id"])

    def test_time_phased_bound_queries_match_synthetic_boundary_rows(self):
        sql, sparql, fingerprints = prepared._read_time_phased_pair()
        ast = prepared.sqlglot.parse_one(sql, read="tsql")
        self.assertEqual(len(list(ast.find_all(prepared.exp.Placeholder))), 2)
        con = duckdb.connect(":memory:")
        self.addCleanup(con.close)
        con.execute("CREATE SCHEMA dbo")
        con.execute("""CREATE TABLE dbo.REQUIREMENT (
            SITE_ID VARCHAR, PART_ID VARCHAR, WORKORDER_TYPE VARCHAR, WORKORDER_BASE_ID VARCHAR,
            WORKORDER_LOT_ID VARCHAR, WORKORDER_SPLIT_ID VARCHAR, WORKORDER_SUB_ID VARCHAR,
            OPERATION_SEQ_NO INTEGER, PIECE_NO INTEGER, REQUIRED_DATE TIMESTAMP, QTY_PER DECIMAL,
            QTY_PER_TYPE VARCHAR, FIXED_QTY DECIMAL, CALC_QTY DECIMAL, ISSUED_QTY DECIMAL,
            ALLOCATED_QTY DECIMAL, FULFILLED_QTY DECIMAL, USAGE_UM VARCHAR)""")
        con.execute("""CREATE TABLE dbo.OPERATION (
            WORKORDER_TYPE VARCHAR, WORKORDER_BASE_ID VARCHAR, WORKORDER_LOT_ID VARCHAR,
            WORKORDER_SPLIT_ID VARCHAR, WORKORDER_SUB_ID VARCHAR, SEQUENCE_NO INTEGER)""")
        con.execute("""CREATE TABLE dbo.WORK_ORDER (
            TYPE VARCHAR, BASE_ID VARCHAR, LOT_ID VARCHAR, SPLIT_ID VARCHAR, SUB_ID VARCHAR, PART_ID VARCHAR)""")
        con.execute("INSERT INTO dbo.OPERATION VALUES ('W', 'B', 'L', 'S', 'U', 10)")
        con.execute("INSERT INTO dbo.WORK_ORDER VALUES ('W', 'B', 'L', 'S', 'U', 'ASSEMBLY')")
        graph = Graph()
        erp = Namespace("http://example.com/erp#")
        op, wo = URIRef("urn:op"), URIRef("urn:wo")
        for node, kind, prefix in [(op, erp.Operation, "operation"), (wo, erp.WorkOrder, "workOrder")]:
            graph.add((node, RDF.type, kind))
            for field, value in [("Type", "W"), ("BaseId", "B"), ("LotId", "L"),
                                 ("SplitId", "S"), ("SubId", "U")]:
                key = "workorder" + field if node == op else field[0].lower() + field[1:]
                graph.add((node, erp[prefix + "_" + key], Literal(value, datatype=XSD.string)))
        graph.add((op, erp.operation_sequenceNo, Literal(10, datatype=XSD.integer)))
        graph.add((wo, erp.workOrder_partId, Literal("ASSEMBLY", datatype=XSD.string)))
        scenarios = [("ABC", date(2026, 1, 1), [-1, 0, 6, 7, 59, 60, None]),
                     ("OTHER", date(2024, 2, 1), [0, 59, 60, None]),
                     ("A' OR 1=1 --", date(2025, 12, 15), [0, 59, 60, None])]
        for part, start, offsets in scenarios:
            for piece, offset in enumerate(offsets, 1):
                dt = datetime.combine(start + timedelta(days=offset), datetime.min.time()) if offset is not None else None
                if offset == 59:
                    dt += timedelta(hours=23, minutes=59, seconds=59)
                base = "ORPHAN" if offset == 59 else "B"
                row = ("SITE", part, "W", base, "L", "S", "U", 10, piece, dt,
                       Decimal(2), "V", Decimal(0), None, Decimal(0), Decimal(0), Decimal(0), None)
                con.execute("INSERT INTO dbo.REQUIREMENT VALUES (" + ",".join("?" for _ in row) + ")", row)
                node = URIRef(f"urn:requirement:{quote(part, safe='')}:{piece}")
                graph.add((node, RDF.type, erp.Requirement))
                properties = {
                    "siteId": (row[0], XSD.string), "partId": (part, XSD.string),
                    "workorderType": ("W", XSD.string), "workorderBaseId": (base, XSD.string),
                    "workorderLotId": ("L", XSD.string), "workorderSplitId": ("S", XSD.string),
                    "workorderSubId": ("U", XSD.string), "operationSeqNo": (10, XSD.integer),
                    "pieceNo": (piece, XSD.integer), "qtyPer": (Decimal(2), XSD.decimal),
                    "qtyPerType": ("V", XSD.string), "fixedQty": (Decimal(0), XSD.decimal),
                    "issuedQty": (Decimal(0), XSD.decimal), "allocatedQty": (Decimal(0), XSD.decimal),
                    "fulfilledQty": (Decimal(0), XSD.decimal),
                }
                if dt is not None:
                    properties["requiredDate"] = (dt, XSD.dateTime)
                for name, (value, datatype) in properties.items():
                    graph.add((node, erp["requirement_" + name], Literal(value, datatype=datatype)))
        duckdb_sql = ast.sql(dialect="duckdb")
        sparql_algebra = prepareQuery(sparql).algebra
        for part, start, offsets in scenarios:
            with self.subTest(part=part, start=start):
                bindings = prepared.time_phased_bindings(part, start.isoformat())
                compiled = prepareQuery(sparql)
                self.assertEqual(sparql_algebra, compiled.algebra)
                self.assertNotIn(part, sparql)
                self.assertNotIn(start.isoformat(), sparql)
                sql_rows = con.execute(duckdb_sql, bindings["sql_parameters"]).fetchall()
                rdf_bindings = {
                    name: Literal(term["value"], datatype=URIRef(term["datatype"]))
                    for name, term in bindings["sparql_bindings"].items()
                }
                rdf_rows = list(graph.query(compiled, initBindings=rdf_bindings))
                self.assertEqual(len(sql_rows), len(offsets))
                self.assertEqual(len(rdf_rows), len(offsets))
                sql_by_piece = {row[8]: row for row in sql_rows}
                rdf_by_piece = {int(row.piece): row for row in rdf_rows}
                for piece, offset in enumerate(offsets, 1):
                    left, right = sql_by_piece[piece], rdf_by_piece[piece]
                    expected = ("undated" if offset is None else "before_horizon" if offset < 0 else
                                "after_horizon" if offset >= 60 else "within_horizon")
                    bucket = (start + timedelta(days=offset - offset % 7)).isoformat() if expected == "within_horizon" else None
                    self.assertEqual(left[10], expected)
                    self.assertEqual(str(right.dateClassification), expected)
                    self.assertEqual(left[11].date().isoformat() if left[11] else None, bucket)
                    self.assertEqual(str(right.bucketStart) if right.bucketStart else None, bucket)
                    self.assertEqual(left[20], None if offset == 59 else 10)
                    self.assertEqual(int(right.matchedOperation) if right.matchedOperation else None, left[20])
                    self.assertEqual(str(right.workOrderPart) if right.workOrderPart else None, left[21])
                    self.assertIsNone(left[15])
                    self.assertIsNone(right.calculated)
                self.assertEqual(ast, prepared.sqlglot.parse_one(sql, read="tsql"))
                self.assertEqual(fingerprints, prepared._read_time_phased_pair()[2])


if __name__ == "__main__":
    unittest.main()
