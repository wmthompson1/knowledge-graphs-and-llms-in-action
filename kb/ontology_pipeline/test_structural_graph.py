import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import structural_graph as graph
from test_solder_alignment import example


class StructuralGraphTests(unittest.TestCase):
    def setUp(self):
        self.metadata = example()[0]
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.password = Path(self.directory.name) / "password"
        self.password.write_text("synthetic-secret", encoding="utf-8")
        self.password.chmod(0o600)
        self.client = graph.StructuralGraph("http://127.0.0.1:8529", self.password)

    def test_graph_is_deterministic_and_preserves_composite_foreign_key(self):
        snapshot, vertices, edges, counts = graph.graph_documents(self.metadata)
        reversed_metadata = {key: list(reversed(rows)) for key, rows in self.metadata.items()}
        reversed_snapshot, _, _, _ = graph.graph_documents(reversed_metadata)
        self.assertEqual(snapshot, reversed_snapshot)
        self.assertEqual(counts["foreign_keys"], 1)
        self.assertEqual(counts["foreign_key_column_pairs"], 5)
        pairs = sorted((edge for edge in edges if edge["kind"] == "foreign_key_column"),
                       key=lambda edge: edge["ordinal"])
        by_id = {f"{graph.VERTICES}/{item['_key']}": item for item in vertices}
        self.assertEqual([(by_id[e["_from"]]["name"], by_id[e["_to"]]["name"], e["ordinal"])
                          for e in pairs][-1], ("SUBORD_WO_SUB_ID", "SUB_ID", 5))
        self.assertTrue(all("sql" not in item and "source_sql" not in item for item in vertices + edges))
        changed = copy.deepcopy(self.metadata)
        row = list(changed["columns"][-1])
        row[5] = "int"
        changed["columns"][-1] = tuple(row)
        self.assertNotEqual(snapshot, graph.graph_documents(changed)[0])

    def test_rejects_remote_addresses_and_insecure_password_files(self):
        for url in ("http://example.com:8529", "http://localhost:8529", "http://127.0.0.1:8529/path",
                    "http://user@127.0.0.1:8529", "https://127.0.0.1:8529"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                graph.StructuralGraph(url, self.password)
        self.password.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "accessible"):
            graph.StructuralGraph("http://127.0.0.1:8529", self.password)

    def test_failed_upload_does_not_activate_snapshot(self):
        with patch.object(graph, "_fingerprints", return_value={"ddl_sha256": "abc"}), \
             patch.object(graph.alignment, "read_metadata", return_value=self.metadata), \
             patch.object(graph.alignment, "validate_foreign_keys"), \
             patch.object(self.client, "_ensure_graph"), \
             patch.object(self.client, "_upload", side_effect=ValueError("batch failed")), \
             patch.object(self.client, "_request") as request:
            with self.assertRaisesRegex(ValueError, "batch failed"):
                self.client.publish(Path("/synthetic"))
            request.assert_not_called()

    def test_neighbors_report_truncation(self):
        with patch.object(self.client, "_request", side_effect=[{"snapshot": "abc"}, {"kind": "table"}]), \
             patch.object(self.client, "_query", return_value=[{"table": "A"}, {"table": "B"}]):
            result = self.client.neighbors("dbo", "REQUIREMENT", limit=1)
        self.assertEqual(result["neighbors"], [{"table": "A"}])
        self.assertTrue(result["truncated"])


if __name__ == "__main__":
    unittest.main()
