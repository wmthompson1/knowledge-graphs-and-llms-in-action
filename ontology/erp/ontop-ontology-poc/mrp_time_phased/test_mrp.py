import copy
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from rdflib import Graph, Literal, Namespace, RDF, XSD

import compare_requirements as parity
import plan


HERE = Path(__file__).parent
ERP = Namespace("http://example.com/erp#")
PREDICATES = {
    "type": "workorderType", "base": "workorderBaseId", "lot": "workorderLotId",
    "split": "workorderSplitId", "sub": "workorderSubId", "operation": "operationSeqNo",
    "piece": "pieceNo", "site": "siteId", "part": "partId", "subordinate": "subordWoSubId",
    "qtyPer": "qtyPer", "qtyPerType": "qtyPerType", "fixedQty": "fixedQty",
    "calculated": "calcQty", "issued": "issuedQty", "allocated": "allocatedQty",
    "fulfilled": "fulfilledQty", "unit": "usageUm", "requiredDate": "requiredDate", "status": "status",
}


def input_data():
    return json.loads((HERE / "example.json").read_text(encoding="utf-8"))


def row(sub, piece):
    return {"type": "W", "base": "CHANGE_BASE", "lot": "1", "split": "0", "sub": sub,
            "operation": 10, "piece": piece, "site": "S1", "part": None, "subordinate": "",
            "qtyPer": "2.00000000", "qtyPerType": "A", "fixedQty": "0", "calculated": None,
            "issued": "1.00000000", "allocated": "2", "fulfilled": "0", "unit": None,
            "requiredDate": "2026-01-03T08:00:00.123", "status": "R"}


def graph_result(rows):
    graph = Graph()
    for r in rows:
        node = ERP[f"requirement-{r['sub']}-{r['piece']}"]
        graph.add((node, RDF.type, ERP.Requirement))
        for field, value in r.items():
            if value is not None:
                datatype = (XSD.integer if field in {"piece", "operation"} else
                            XSD.decimal if field in parity.NUMERIC else
                            XSD.dateTime if field == "requiredDate" else XSD.string)
                graph.add((node, ERP["requirement_" + PREDICATES[field]], Literal(value, datatype=datatype)))
    query = (HERE / "requirements.rq").read_text(encoding="utf-8")
    query = query.replace("CHANGE_TYPE", "W").replace("CHANGE_LOT", "1")
    query = query.replace("CHANGE_SPLIT", "0").replace("CHANGE_SUB", "0")
    return json.loads(graph.query(query).serialize(format="json"))


class PlanningTests(unittest.TestCase):
    def test_input_and_output_must_be_different_files(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.json"
            alias = Path(directory) / "alias.json"
            source.write_text((HERE / "example.json").read_text(encoding="utf-8"), encoding="utf-8")
            os.link(source, alias)
            original = source.read_bytes()

            with patch.object(sys, "argv", ["plan.py", str(source), str(alias)]):
                with redirect_stderr(StringIO()):
                    self.assertEqual(plan.main(), 2)

            self.assertEqual(source.read_bytes(), original)

    def test_duplicate_json_fields_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "duplicate.json"
            source.write_text('{"opening": "10", "opening": "20"}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"duplicate JSON field: opening"):
                plan.load_input(source)

    def test_six_week_matrix_and_provenance(self):
        graph = plan.generate(input_data())
        query = (HERE / "matrix.rq").read_text(encoding="utf-8")
        rows = list(graph.query(query))
        self.assertEqual(len(rows), 12)
        parent = [r for r in rows if str(r.itemId) == "ASM-100"]
        child = [r for r in rows if str(r.itemId) == "CMP-502"]
        self.assertEqual([int(r.receipt) for r in parent], [0, 0, 5, 10, 30, 25])
        self.assertEqual([int(r.projected) for r in parent], [30, 45, 10, 10, 10, 10])
        self.assertEqual([int(r.dependent) for r in child], [10, 20, 60, 50, 0, 0])
        self.assertEqual([int(r.receipt) for r in child], [5, 5, 60, 50, 0, 0])
        self.assertEqual(len(list(graph.subjects(RDF.type, plan.MRP.DemandContribution))), 4)
        self.assertEqual(len(list(graph.subjects(plan.MRP.beforeHorizon, Literal(True)))), 2)

    def test_invalid_or_incomplete_inputs_fail_closed(self):
        data = input_data()
        data["items"][0]["demand"][0] = None
        with self.assertRaisesRegex(ValueError, "decimal string"):
            plan.generate(data)
        data = input_data()
        data["bom"].append({"parent": "CMP-502", "component": "ASM-100", "qty_per": "1"})
        with self.assertRaisesRegex(ValueError, "cycle"):
            plan.generate(data)
        data = input_data()
        data["items"][0]["lead_weeks"] = 4
        with self.assertRaisesRegex(ValueError, "pre-horizon"):
            plan.generate(data)

    def test_shared_component_accumulates_parent_releases(self):
        data = input_data()
        data["weeks"] = 1
        data["items"] = [
            {"id": key, "unit": "each", "opening": "0", "safety": "0", "lead_weeks": 0,
             "demand": [demand], "receipts": ["0"]}
            for key, demand in (("A", "2"), ("B", "3"), ("C", "0"))
        ]
        data["bom"] = [{"parent": "A", "component": "C", "qty_per": "1"},
                       {"parent": "B", "component": "C", "qty_per": "2"}]
        graph = plan.generate(data)
        rows = graph.query((HERE / "matrix.rq").read_text(encoding="utf-8"))
        component = next(row for row in rows if str(row.itemId) == "C")
        self.assertEqual(int(component.dependent), 8)
        self.assertEqual(int(component.receipt), 8)

    def test_ontology_parses(self):
        graph = Graph().parse(data=(HERE / "mrp.ttl").read_text(encoding="utf-8"), format="turtle")
        self.assertIn((plan.MRP.PlannedRelease, RDF.type, None), graph)


class RequirementParityTests(unittest.TestCase):
    def test_query_and_comparison_preserve_null_and_key(self):
        rows = [row("0", 1), row("0", 2)]
        actual = parity.sparql_rows(graph_result(rows))
        self.assertEqual(parity.compare(parity.sql_rows(rows), actual), [])
        changed = copy.deepcopy(rows)
        changed[0]["subordinate"] = None
        self.assertTrue(any("subordinate differs" in issue
                            for issue in parity.compare(parity.sql_rows(changed), actual)))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            parity.sql_rows([rows[0], rows[0]])
        self.assertNotEqual(parity.sql_rows([row("0", 1)]), parity.sql_rows([row("1", 1)]))

    def test_datetime_does_not_silently_truncate(self):
        with self.assertRaisesRegex(ValueError, "at most six"):
            parity.normalize("requiredDate", "2026-01-03T08:00:00.1234567")
        self.assertEqual(parity.normalize("requiredDate", "2026-01-03 08:00:00.123"),
                         parity.normalize("requiredDate", "2026-01-03T08:00:00.123000"))


if __name__ == "__main__":
    unittest.main()
