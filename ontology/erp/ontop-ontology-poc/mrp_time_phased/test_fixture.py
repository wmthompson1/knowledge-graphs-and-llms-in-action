import importlib.util
import io
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import generate_fixture
import probe_catalog
import probe_mapping


class FixtureTests(unittest.TestCase):
    def test_full_fixture_covers_mapped_sources_and_guards_database(self):
        sources = generate_fixture.mapping_sources(
            generate_fixture.MAPPING.read_text(encoding="utf-8-sig"))
        fixture = generate_fixture.generate()
        self.assertIn("IF DB_NAME() <> N'erp_mrp_fixture' THROW", fixture)
        self.assertEqual(fixture.count("CREATE TABLE "), len(list(generate_fixture.DDL.glob("*.sql"))))
        seeded = {name.upper() for name in re.findall(r"INSERT INTO \[dbo\]\.\[([^]]+)\]", fixture)}
        self.assertEqual(seeded, set(sources))
        self.assertEqual(fixture.count("INSERT INTO [dbo].[REQUIREMENT] "), 2)
        self.assertIn("WITH NOCHECK ADD CONSTRAINT", fixture)

    def test_unsupported_mapping_source_fails(self):
        with self.assertRaisesRegex(ValueError, "unsupported"):
            generate_fixture.mapping_sources("source SELECT * FROM dbo.A JOIN dbo.B ON 1=1\n")

    def test_schema_only_is_empty_and_checks_foreign_keys(self):
        fixture = generate_fixture.generate(schema_only=True)
        self.assertIn("IF DB_NAME() <> N'erp_topology_fixture' THROW", fixture)
        self.assertNotIn("INSERT INTO ", fixture)
        self.assertNotIn("WITH NOCHECK", fixture)
        self.assertIn("FOREIGN KEY", fixture)

    def test_missing_mapped_column_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "dbo.A.sql").write_text(
                "CREATE TABLE [dbo].[A] (\n    [ID] int NOT NULL\n)\n", encoding="utf-8")
            mapping = root / "mapping.obda"
            mapping.write_text("source SELECT ID, MISSING FROM dbo.A\n", encoding="utf-8")
            with patch.object(generate_fixture, "DDL", root), patch.object(generate_fixture, "MAPPING", mapping):
                with self.assertRaisesRegex(ValueError, "mapped columns missing"):
                    generate_fixture.generate()

    def test_shared_mapping_is_regenerated_with_complete_single_line_targets(self):
        path = generate_fixture.ERP / "generator" / "generate_erp_ontology_from_ddl.py"
        spec = importlib.util.spec_from_file_location("erp_generator", path)
        generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(generator)
        generated = generator.build(generator.parse(generate_fixture.DDL))[1]
        self.assertTrue(generated == generate_fixture.MAPPING.read_text(encoding="utf-8"),
                        "shared mapping differs from generated output")
        targets = [line for line in generated.splitlines() if line.startswith("target\t")]
        self.assertEqual(len(targets), len(generate_fixture.mapping_sources(generated)))
        self.assertTrue(all(line.endswith(" .") for line in targets))

    def test_mapping_probe_rejects_empty_and_failed_responses(self):
        response = io.BytesIO(json.dumps({"boolean": False}).encode())
        with patch.object(probe_mapping, "urlopen", return_value=response):
            with self.assertRaisesRegex(RuntimeError, "expected a true ASK result"):
                probe_mapping.probe("http://localhost/sparql", [("M_A", "A")])

    def test_catalog_probe_detects_missing_columns_and_type_mismatches(self):
        expected = {("A", "ID"): "int", ("A", "NAME"): "nvarchar"}
        self.assertEqual(probe_catalog.compare_catalog("a|id|int\na|name|nvarchar\n", expected), [])
        self.assertEqual(len(probe_catalog.compare_catalog("A|ID|smallint\n", expected)), 2)


if __name__ == "__main__":
    unittest.main()
