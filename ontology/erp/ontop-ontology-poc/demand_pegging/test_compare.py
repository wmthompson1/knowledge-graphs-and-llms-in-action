import copy
import json
import unittest
from pathlib import Path

from rdflib import Graph, Literal, Namespace, RDF, XSD

import compare


ERP = Namespace("http://example.com/erp#")
PREDICATES = {
    "id": "id",
    "demandSite": "demandSiteId",
    "demandType": "demandType",
    "demandBase": "demandBaseId",
    "demandLot": "demandLotId",
    "demandSplit": "demandSplitId",
    "demandSub": "demandSubId",
    "demandSeq": "demandSeqNo",
    "demandNo": "demandNo",
    "supplySite": "supplySiteId",
    "supplyType": "supplyType",
    "supplyBase": "supplyBaseId",
    "supplyLot": "supplyLotId",
    "supplySplit": "supplySplitId",
    "supplySub": "supplySubId",
    "supplySeq": "supplySeqNo",
    "supplyNo": "supplyNo",
    "allocated": "allocatedQty",
    "received": "receivedQty",
    "issued": "issuedQty",
    "supplyMode": "supplyMode",
}


def example(link_id, supply_sub):
    return {
        "id": link_id,
        "demandSite": "S1",
        "demandType": "CO",
        "demandBase": "CHANGE_ME",
        "demandLot": None,
        "demandSplit": None,
        "demandSub": None,
        "demandSeq": 10,
        "demandNo": None,
        "supplySite": "S1",
        "supplyType": "WO",
        "supplyBase": "WORK-1",
        "supplyLot": "1",
        "supplySplit": "0",
        "supplySub": supply_sub,
        "supplySeq": None,
        "supplyNo": None,
        "allocated": "2.00000000",
        "received": "1.00000000",
        "issued": "0.00000000",
        "supplyMode": "A",
    }


def query_fixture(rows):
    graph = Graph()
    for row in rows:
        link = ERP[f"DemandSupplyLink/{row['id']}"]
        graph.add((link, RDF.type, ERP.DemandSupplyLink))
        for field, value in row.items():
            if value is not None:
                datatype = XSD.integer if field in compare.INTEGERS else (
                    XSD.decimal if field in compare.DECIMALS else XSD.string
                )
                graph.add((link, ERP[f"demandSupplyLink_{PREDICATES[field]}"], Literal(value, datatype=datatype)))
    query = Path(__file__).with_name("demand_pegging.rq").read_text(encoding="utf-8")
    return json.loads(graph.query(query).serialize(format="json"))


class DemandPeggingParityTests(unittest.TestCase):
    def test_query_preserves_distinct_links_and_nulls(self):
        rows = [example(1, "0"), example(2, "1")]
        results = compare.sparql_rows(query_fixture(rows))
        self.assertEqual(compare.compare(compare.sql_rows(rows), results), [])
        self.assertEqual(len(results), 2)

    def test_detects_quantity_null_and_missing_link_mismatches(self):
        rows = [example(1, "0"), example(2, "1")]
        changed = copy.deepcopy(rows)
        changed[0]["allocated"] = "2.5"
        changed[0]["demandLot"] = ""
        issues = compare.compare(compare.sql_rows(rows), compare.sparql_rows(query_fixture(changed[:1])))
        self.assertIn("Link 2 missing from SPARQL", issues)
        self.assertIn("Link 1: allocated differs", issues)
        self.assertIn("Link 1: demandLot differs", issues)

    def test_rejects_duplicate_and_missing_required_values(self):
        row = example(1, "0")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            compare.sql_rows([row, row])
        row["supplyBase"] = None
        with self.assertRaisesRegex(ValueError, "required"):
            compare.sql_rows([row])


if __name__ == "__main__":
    unittest.main()
