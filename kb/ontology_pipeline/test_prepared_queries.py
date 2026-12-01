import re
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import prepared_queries as prepared
from rdflib import RDF, Graph, Literal, Namespace, URIRef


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


if __name__ == "__main__":
    unittest.main()
