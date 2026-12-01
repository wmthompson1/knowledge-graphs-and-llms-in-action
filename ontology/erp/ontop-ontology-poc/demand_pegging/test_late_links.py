import json
import re
import sqlite3
import unittest
from pathlib import Path

from rdflib import Graph, Literal, Namespace, RDF, XSD

import compare


MTO = Namespace("http://example.org/mto-pegging#")


def fixture():
    graph = Graph()
    order, line = MTO["order/CO1"], MTO["line/CO1/10"]
    graph.add((order, RDF.type, MTO.CustomerOrder))
    graph.add((order, MTO.orderNumber, Literal("CO1", datatype=XSD.string)))
    graph.add((order, MTO.customerCode, Literal("C1", datatype=XSD.string)))
    graph.add((order, MTO.hasLine, line))
    graph.add((line, MTO.lineNumber, Literal(10, datatype=XSD.integer)))
    graph.add((line, MTO.promisedDate, Literal("2026-01-02", datatype=XSD.date)))

    def work_order(sub, status, finish, split="0"):
        wo = MTO[f"work-order/W/BASE/LOT/{split}/{sub}"]
        for predicate, value in (
            (MTO.workOrderType, "W"), (MTO.workOrderBase, "BASE"),
            (MTO.workOrderLot, "LOT"), (MTO.workOrderSplit, split),
            (MTO.workOrderSub, sub), (MTO.workOrderStatus, status),
        ):
            graph.add((wo, predicate, Literal(value, datatype=XSD.string)))
        if finish:
            graph.add((wo, MTO.scheduledFinishDate, Literal(finish, datatype=XSD.date)))
        return wo

    def link(link_id, wo):
        subject = MTO[f"link/{link_id}"]
        graph.add((subject, RDF.type, MTO.DemandSupplyLink))
        graph.add((subject, MTO.linkId, Literal(link_id, datatype=XSD.integer)))
        graph.add((subject, MTO.demandLine, line))
        if wo:
            graph.add((subject, MTO.supplyWorkOrder, wo))

    wo = work_order("0", "R", "2026-01-03")
    link(1, wo)
    link(2, wo)
    link(3, work_order("1", "F", "2026-01-04"))
    link(4, work_order("2", "C", "2026-01-04"))
    link(5, work_order("3", "R", None))
    link(6, work_order("4", "R", "2026-01-02"))
    link(7, None)
    other_order, other_line = MTO["order/CO2"], MTO["line/CO2/10"]
    graph.add((other_order, RDF.type, MTO.CustomerOrder))
    graph.add((other_order, MTO.orderNumber, Literal("CO2", datatype=XSD.string)))
    graph.add((other_order, MTO.customerCode, Literal("C1", datatype=XSD.string)))
    graph.add((other_order, MTO.hasLine, other_line))
    graph.add((other_line, MTO.lineNumber, Literal(10, datatype=XSD.integer)))
    subject = MTO["link/8"]
    graph.add((subject, RDF.type, MTO.DemandSupplyLink))
    graph.add((subject, MTO.linkId, Literal(8, datatype=XSD.integer)))
    graph.add((subject, MTO.demandLine, other_line))
    graph.add((subject, MTO.supplyWorkOrder, wo))
    link(9, work_order("0", "R", "2026-01-05", split="1"))
    return graph


def expected(link_id, sub, status, finish, split="0"):
    return {
        "linkId": link_id, "orderNumber": "CO1", "customerCode": "C1",
        "lineNumber": 10, "partNumber": None, "promisedDate": "2026-01-02",
        "workOrderType": "W", "workOrderBase": "BASE", "workOrderLot": "LOT",
        "workOrderSplit": split, "workOrderSub": sub,
        "workOrderStatus": status, "scheduledFinishDate": finish,
    }


class LateLinkTests(unittest.TestCase):
    def test_query_and_comparator_preserve_links_and_complete_key(self):
        graph = fixture()
        query = Path(__file__).with_name("late_links.rq").read_text(encoding="utf-8")
        result = json.loads(graph.query(query).serialize(format="json"))
        actual = compare.sparql_rows(result, compare.LATE)
        rows = [expected(1, "0", "R", "2026-01-03"),
                expected(2, "0", "R", "2026-01-03"),
                expected(3, "1", "F", "2026-01-04"),
                expected(9, "0", "R", "2026-01-05", split="1")]
        self.assertEqual(compare.compare(compare.sql_rows(rows, compare.LATE), actual, compare.LATE), [])
        self.assertEqual(set(actual), {1, 2, 3, 9})

        rows[2]["workOrderSub"] = "0"
        self.assertIn("Link 3: workOrderSub differs",
                      compare.compare(compare.sql_rows(rows, compare.LATE), actual, compare.LATE))

    def test_sql_sources_on_synthetic_relational_data(self):
        db = sqlite3.connect(":memory:")
        db.execute("ATTACH DATABASE ':memory:' AS dbo")
        db.execute("CREATE TABLE dbo.CUSTOMER_ORDER (ID TEXT, CUSTOMER_ID TEXT)")
        db.execute("CREATE TABLE dbo.CUST_ORDER_LINE (CUST_ORDER_ID TEXT, LINE_NO INTEGER, PART_ID TEXT, ORDER_QTY NUMERIC, PROMISE_DATE TEXT)")
        db.execute("CREATE TABLE dbo.WORK_ORDER (TYPE TEXT, BASE_ID TEXT, LOT_ID TEXT, SPLIT_ID TEXT, SUB_ID TEXT, STATUS TEXT, SCHED_FINISH_DATE TEXT)")
        db.execute("CREATE TABLE dbo.DEMAND_SUPPLY_LINK (ID INTEGER, DEMAND_TYPE TEXT, DEMAND_BASE_ID TEXT, DEMAND_SEQ_NO INTEGER, SUPPLY_TYPE TEXT, SUPPLY_BASE_ID TEXT, SUPPLY_LOT_ID TEXT, SUPPLY_SPLIT_ID TEXT, SUPPLY_SUB_ID TEXT)")
        db.executemany("INSERT INTO dbo.CUSTOMER_ORDER VALUES (?, ?)", [("CO1", "C1"), ("CO2", "C1")])
        db.executemany("INSERT INTO dbo.CUST_ORDER_LINE VALUES (?, ?, ?, ?, ?)",
                       [("CO1", 10, None, 2, "2026-01-02"), ("CO2", 10, None, 2, None)])
        db.executemany("INSERT INTO dbo.WORK_ORDER VALUES ('W', 'BASE', 'LOT', ?, ?, ?, ?)",
                       [("0", "0", "R", "2026-01-03"), ("0", "1", "F", "2026-01-04"),
                        ("0", "2", "C", "2026-01-04"), ("0", "3", "R", None),
                        ("0", "4", "R", "2026-01-02"), ("1", "0", "R", "2026-01-05")])
        db.executemany("INSERT INTO dbo.DEMAND_SUPPLY_LINK VALUES (?, 'CO', ?, 10, 'WO', 'BASE', 'LOT', ?, ?)",
                       [(1, "CO1", "0", "0"), (2, "CO1", "0", "0"), (3, "CO1", "0", "1"),
                        (4, "CO1", "0", "2"), (5, "CO1", "0", "3"), (6, "CO1", "0", "4"),
                        (7, "CO1", "0", "missing"), (8, "CO2", "0", "0"), (9, "CO1", "1", "0")])
        folder = Path(__file__).parent
        sql = (folder / "late_ground_truth.sql").read_text(encoding="utf-8").replace("FOR JSON PATH, INCLUDE_NULL_VALUES;", "")
        mapping = (folder / "mto-pegging.obda").read_text(encoding="utf-8")
        source = next(line[len("source"):].strip() for line in mapping.splitlines() if line.startswith("source"))

        def sqlite_dates(statement):
            return re.sub(r"CAST\((\w+\.\w+) AS date\)", r"date(\1)", statement, flags=re.IGNORECASE)

        db.row_factory = sqlite3.Row
        rows = [dict(row) for row in db.execute(sqlite_dates(sql))]
        expected_rows = [expected(1, "0", "R", "2026-01-03"),
                         expected(2, "0", "R", "2026-01-03"),
                         expected(3, "1", "F", "2026-01-04"),
                         expected(9, "0", "R", "2026-01-05", split="1")]
        self.assertEqual(compare.compare(compare.sql_rows(expected_rows, compare.LATE),
                                         compare.sql_rows(rows, compare.LATE), compare.LATE), [])
        self.assertEqual({row["linkId"] for row in db.execute(sqlite_dates(source))}, {1, 2, 3, 4, 5, 6, 8, 9})
        db.close()

    def test_ontology_parses_and_defines_query_terms(self):
        text = Path(__file__).with_name("mto-pegging.ttl").read_text(encoding="utf-8")
        graph = Graph().parse(data=text, format="turtle")
        self.assertIn((MTO.DemandSupplyLink, RDF.type, None), graph)
        self.assertIn((MTO.supplyWorkOrder, RDF.type, None), graph)


if __name__ == "__main__":
    unittest.main()
