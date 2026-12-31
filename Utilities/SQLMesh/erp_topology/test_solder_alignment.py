import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import duckdb
import solder_alignment as alignment
from rdflib import OWL, RDF, RDFS, Graph
from sqlglot import exp


def example():
    catalog = alignment.CATALOG
    requirement_key = [
        "WORKORDER_TYPE", "WORKORDER_BASE_ID", "WORKORDER_LOT_ID", "WORKORDER_SPLIT_ID",
        "WORKORDER_SUB_ID", "OPERATION_SEQ_NO", "PIECE_NO",
    ]
    work_order_key = ["TYPE", "BASE_ID", "LOT_ID", "SPLIT_ID", "SUB_ID"]
    requirement_columns = requirement_key + ["SUBORD_WO_SUB_ID"]
    tables = [(catalog, "dbo", name) for name in ("REQUIREMENT", "WORK_ORDER", "SPARE")]
    columns = []
    declarations = {}
    for table, names in [("REQUIREMENT", requirement_columns), ("WORK_ORDER", work_order_key),
                         ("SPARE", ["ID"])]:
        declared = {}
        for ordinal, name in enumerate(names, 1):
            columns.append((catalog, "dbo", table, name, ordinal, "nvarchar", 30, None, None, "NO"))
            declared[alignment._key(name)] = ("NVARCHAR(30)", exp.DataType.build("NVARCHAR(30)", dialect="tsql"))
        declarations[alignment._key("dbo", table)] = declared
    source_columns = requirement_key[:4] + ["SUBORD_WO_SUB_ID"]
    foreign_keys = [
        (catalog, "dbo", "REQUIREMENT", left, "FK_SUBORD", ordinal,
         catalog, "dbo", "WORK_ORDER", right)
        for ordinal, (left, right) in enumerate(zip(source_columns, work_order_key), 1)
    ]
    requirement_subject = "/".join("{" + name + "}" for name in requirement_key)
    work_order_subject = "/".join("{" + name + "}" for name in work_order_key)
    object_template = "/".join("{" + name + "}" for name in source_columns)
    literals = " ; ".join(f":requirement_{name} {{{name}}}^^xsd:string" for name in requirement_columns)
    mappings = [
        alignment.Mapping(
            "M_Requirement", "SELECT " + ", ".join(requirement_columns) + " FROM dbo.REQUIREMENT",
            f":Requirement/{requirement_subject} a :Requirement ; {literals} ; "
            f":requirement_subordinate :WorkOrder/{object_template} .",
        ),
        alignment.Mapping(
            "M_WorkOrder", "SELECT " + ", ".join(work_order_key) + " FROM dbo.WORK_ORDER",
            f":WorkOrder/{work_order_subject} a :WorkOrder .",
        ),
    ]
    graph = Graph()
    for name in requirement_columns:
        prop = alignment.ERP_NS[f"requirement_{name}"]
        graph.add((prop, RDF.type, OWL.DatatypeProperty))
        graph.add((prop, RDFS.range, alignment.XSD_NS.string))
    prop = alignment.ERP_NS.requirement_subordinate
    graph.add((prop, RDF.type, OWL.ObjectProperty))
    graph.add((prop, RDFS.range, alignment.ERP_NS.WorkOrder))
    return {"tables": tables, "columns": columns, "foreign_keys": foreign_keys}, declarations, mappings, graph


class AlignmentTests(unittest.TestCase):
    def test_composite_relationship_is_ordered_and_subordinate_is_distinct(self):
        evidence = alignment.build_evidence(*example())
        subject = evidence["requirement_evidence"]["subject_template"]
        self.assertIn("WORKORDER_SUB_ID", [item["column"] for item in subject])
        obj = evidence["requirement_evidence"]["object_properties"][0]
        pairs = [(p["source_column"], p["referenced_column"], p["ordinal"])
                 for p in obj["foreign_key_pairs"]]
        self.assertEqual(pairs[-1], ("SUBORD_WO_SUB_ID", "SUB_ID", 5))
        self.assertEqual(len(evidence["requirement_evidence"]["literal_properties"]), 8)
        self.assertEqual(evidence["diagnostics"]["unmapped_tables"][0]["table"], "SPARE")

    def test_cycle_is_preserved_in_structural_summary(self):
        metadata, declarations, mappings, graph = example()
        metadata["foreign_keys"].append(
            (alignment.CATALOG, "dbo", "WORK_ORDER", "TYPE", "FK_BACK", 1,
             alignment.CATALOG, "dbo", "REQUIREMENT", "WORKORDER_TYPE"))
        self.assertEqual(alignment.build_evidence(metadata, declarations, mappings, graph)
                         ["summary"]["foreign_keys"], 2)

    def test_missing_and_ambiguous_evidence_fail(self):
        metadata, declarations, mappings, graph = example()
        missing = copy.deepcopy(metadata)
        missing["columns"].pop()
        with self.assertRaisesRegex(alignment.AlignmentError, "columns differ"):
            alignment.build_evidence(missing, declarations, mappings, graph)
        duplicate = copy.deepcopy(metadata)
        duplicate["tables"].append((alignment.CATALOG, "dbo", "requirement"))
        with self.assertRaisesRegex(alignment.AlignmentError, "case-ambiguous"):
            alignment.build_evidence(duplicate, declarations, mappings, graph)
        bad_fk = copy.deepcopy(metadata)
        bad_fk["foreign_keys"][-1] = (*bad_fk["foreign_keys"][-1][:3], "WORKORDER_SUB_ID",
                                      *bad_fk["foreign_keys"][-1][4:])
        with self.assertRaisesRegex(alignment.AlignmentError, "no unique catalog foreign key"):
            alignment.build_evidence(bad_fk, declarations, mappings, graph)

    def test_type_mismatch_fails_and_normalization_is_reported(self):
        metadata, declarations, mappings, graph = example()
        mismatch = copy.deepcopy(metadata)
        row = list(mismatch["columns"][0])
        row[6] = 15
        mismatch["columns"][0] = tuple(row)
        with self.assertRaisesRegex(alignment.AlignmentError, "catalog length differs"):
            alignment.build_evidence(mismatch, declarations, mappings, graph)
        row = list(metadata["columns"][-1])
        row[5:9] = ["ntext", 1073741823, None, None]
        metadata["columns"][-1] = tuple(row)
        declarations[alignment._key("dbo", "SPARE")][alignment._key("ID")] = (
            "ntext", exp.DataType.build("VARCHAR(MAX)", dialect="tsql"))
        diagnostics = alignment.build_evidence(metadata, declarations, mappings, graph)["diagnostics"]
        self.assertEqual(diagnostics["type_normalizations"][0]["status"], "requires_review")

    def test_invalid_queries_and_mapping_blocks_fail(self):
        for query in ["SELECT ID FROM dbo.T WHERE ID = 1", "SELECT * FROM dbo.T",
                      "SELECT ID FROM dbo.T; DROP TABLE dbo.T",
                      "SELECT ID AS x, ID AS X FROM dbo.T"]:
            with self.subTest(query=query), self.assertRaises(alignment.AlignmentError):
                alignment.parse_source(query, "M_Test")
        with self.assertRaises(alignment.AlignmentError):
            alignment.read_mappings("[PrefixDeclaration]\n")

    def test_wrong_requirement_key_and_ontology_type_fail(self):
        metadata, declarations, mappings, graph = example()
        changed = list(mappings)
        original = changed[0]
        changed[0] = alignment.Mapping(original.mapping_id, original.source,
                                       original.target.replace("{WORKORDER_SUB_ID}", "{SUBORD_WO_SUB_ID}", 1))
        with self.assertRaisesRegex(alignment.AlignmentError, "seven-column requirement key"):
            alignment.build_evidence(metadata, declarations, changed, graph)
        graph.remove((alignment.ERP_NS.requirement_WORKORDER_TYPE, RDFS.range, None))
        with self.assertRaisesRegex(alignment.AlignmentError, "ontology datatype mismatch"):
            alignment.build_evidence(metadata, declarations, mappings, graph)

    def test_local_metadata_reader_blocks_external_file_access(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "outside.txt"
            source.write_text("synthetic", encoding="utf-8")
            database = root / "metadata.duckdb"
            with duckdb.connect(str(database)) as conn:
                conn.execute("CREATE SCHEMA erp_topology__dev")
                conn.execute(
                    "CREATE VIEW erp_topology__dev.tables AS SELECT content AS catalog_name, "
                    "'dbo' AS schema_name, 'T' AS table_name FROM read_text('" +
                    str(source).replace("'", "''") + "')"
                )
            with self.assertRaises(duckdb.Error):
                alignment.read_metadata(database)

    def test_cli_and_api_produce_the_same_evidence(self):
        metadata, declarations, mappings, graph = example()
        expected = alignment.build_evidence(metadata, declarations, mappings, graph)
        output = io.StringIO()
        with patch.object(alignment, "read_metadata", return_value=metadata), \
             patch.object(alignment, "validate_foreign_keys"), \
             patch.object(alignment, "external_models", return_value=declarations), \
             patch.object(alignment, "read_mappings", return_value=({}, mappings)), \
             patch.object(alignment.Graph, "parse", return_value=graph), \
             contextlib.redirect_stdout(output):
            self.assertEqual(alignment.main(["--metadata-db", "/synthetic"]), 0)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_foreign_key_drift_is_detected(self):
        metadata, _, _, _ = example()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "requirement.sql"
            path.write_text(
                "ALTER TABLE [dbo].[REQUIREMENT] ADD CONSTRAINT [FK_SUBORD] "
                "FOREIGN KEY ([WORKORDER_TYPE], [WORKORDER_BASE_ID], [WORKORDER_LOT_ID], "
                "[WORKORDER_SPLIT_ID], [SUBORD_WO_SUB_ID]) REFERENCES [dbo].[WORK_ORDER]"
                "([TYPE], [BASE_ID], [LOT_ID], [SPLIT_ID], [SUB_ID]);\n", encoding="utf-8")
            alignment.validate_foreign_keys(metadata, path.parent)
            metadata["foreign_keys"].pop()
            with self.assertRaisesRegex(alignment.AlignmentError, "foreign-key drift"):
                alignment.validate_foreign_keys(metadata, path.parent)


if __name__ == "__main__":
    unittest.main()
