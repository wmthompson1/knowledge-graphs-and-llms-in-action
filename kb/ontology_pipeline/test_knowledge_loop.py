import copy
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import knowledge_loop as kb
from test_solder_alignment import example


class KnowledgeLoopTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.loop = kb.KnowledgeLoop(Path(self.directory.name) / "state")
        self.metadata, self.declarations, self.mappings, self.graph = example()
        self.fingerprints = {"obda_sha256": "a", "ontology_sha256": "b",
                             "external_models_sha256": "c", "ddl_sha256": "d", "alignment_sha256": "e"}
        self.patchers = [
            patch.object(kb, "_fingerprints", return_value=self.fingerprints),
            patch.object(kb.alignment, "read_metadata", return_value=self.metadata),
            patch.object(kb.alignment, "validate_foreign_keys"),
            patch.object(kb.alignment, "read_mappings", return_value=({}, self.mappings)),
            patch.object(kb.alignment, "external_models", return_value=self.declarations),
            patch.object(kb.Graph, "parse", return_value=self.graph),
        ]
        for item in self.patchers:
            item.start()
            self.addCleanup(item.stop)

    def refresh(self):
        return self.loop.refresh(Path("/synthetic-metadata"))

    def test_module_dataset_and_sql_define_stable_unique_id(self):
        sql = "SELECT ID FROM dbo.PART"
        baseline = kb.query_identifier("one", "fixture", "dbo", "PART", sql)
        self.assertEqual(baseline, kb.query_identifier("one", "fixture", "dbo", "PART", sql))
        for args in [("two", "fixture", "dbo", "PART", sql),
                     ("one", "fixture", "dbo", "VENDOR", sql),
                     ("one", "fixture", "dbo", "PART", sql + " ")]:
            self.assertNotEqual(baseline, kb.query_identifier(*args))

    def test_refresh_register_lookup_and_history(self):
        result = self.refresh()
        self.assertEqual(result["active_dataset_queries"], 3)
        default = self.loop.list_queries("mrp_time_phased")["queries"][0]
        registered = self.loop.register_query("planning_ui", "M_Requirement")
        self.assertNotEqual(default["id"], registered["id"])
        self.assertEqual(self.loop.register_query("planning_ui", "M_Requirement")["id"], registered["id"])
        self.assertEqual(self.loop.requirement()["dataset_query_id"], default["id"])
        self.refresh()
        self.assertEqual(self.loop.list_queries("planning_ui")["queries"][0]["id"], registered["id"])
        old_source = self.mappings[0]
        changed = copy.copy(self.mappings)
        changed[0] = kb.alignment.Mapping(old_source.mapping_id, old_source.source + " -- revised", old_source.target)
        with patch.object(kb.alignment, "read_mappings", return_value=({}, changed)):
            self.refresh()
            self.assertFalse(self.loop.get_query(registered["id"])["active"])
            self.assertNotEqual(self.loop.list_queries("planning_ui")["queries"][0]["id"], registered["id"])

    def test_stale_unknown_or_invalid_inputs_fail(self):
        self.refresh()
        with patch.object(kb, "_fingerprints", return_value={**self.fingerprints, "ddl_sha256": "changed"}), \
             self.assertRaisesRegex(ValueError, "changed"):
            self.loop.list_queries()
        for module, mapping in [("bad module", "M_Requirement"), ("app", "M_Unknown")]:
            with self.assertRaises(ValueError):
                self.loop.register_query(module, mapping)
        with self.assertRaises(ValueError):
            self.loop.list_queries(limit=101)
        with self.assertRaises(ValueError):
            self.loop.get_query("unknown")

    def test_rejects_unrelated_or_symlinked_state(self):
        root = Path(self.directory.name)
        unrelated = root / "unrelated"
        unrelated.mkdir()
        sqlite3.connect(unrelated / kb.DATABASE_NAME).close()
        with self.assertRaisesRegex(ValueError, "not created"):
            kb.KnowledgeLoop(unrelated).list_queries()
        link = root / "link"
        link.symlink_to(unrelated, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "symbolic link"):
            kb.KnowledgeLoop(link).list_queries()

    def test_tampered_query_is_not_returned(self):
        self.refresh()
        identifier = self.loop.list_queries("mrp_time_phased")["queries"][0]["id"]
        with sqlite3.connect(self.loop.path) as conn:
            conn.execute("UPDATE dataset_queries SET source_sql = ? WHERE id = ?",
                         ("SELECT ID FROM dbo.REQUIREMENT", identifier))
        with self.assertRaisesRegex(ValueError, "identifier does not match"):
            self.loop.get_query(identifier)


if __name__ == "__main__":
    unittest.main()
