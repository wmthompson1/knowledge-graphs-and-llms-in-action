import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("erp_catalog_snapshot", ROOT / "models/erp_catalog_snapshot.py")
snapshot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snapshot)
spec = importlib.util.spec_from_file_location("generate_external_models", ROOT / "generate_external_models.py")
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)


class Cursor:
    def __init__(self):
        self.definition = ("erp_topology_fixture", 1)
        self.select_count = 0
        self.tables = [("erp_topology_fixture", "dbo", "A"), ("erp_topology_fixture", "dbo", "B")]
        self.columns = [
            ("erp_topology_fixture", "dbo", table, column, ordinal, "int", None, 10, 0, "NO")
            for table, column, ordinal in [("A", "X", 1), ("A", "Y", 2), ("B", "P", 1), ("B", "Q", 2)]
        ]
        self.foreign_keys = [
            ("erp_topology_fixture", "dbo", "A", source, "FK_A_B", ordinal,
             "erp_topology_fixture", "dbo", "B", target, 0, 0)
            for source, target, ordinal in [("X", "Q", 1), ("Y", "P", 2)]
        ]
        self.query = ""
        self.closed = False

    def execute(self, query):
        self.query = query

    def fetchone(self):
        return (self.select_count,) if self.query == snapshot.SELECT_PERMISSIONS_SQL else self.definition

    def fetchall(self):
        return {
            snapshot.TABLES_SQL: self.tables,
            snapshot.COLUMNS_SQL: self.columns,
            snapshot.FOREIGN_KEYS_SQL: self.foreign_keys,
        }[self.query]

    def close(self):
        self.closed = True


class Connection:
    def __init__(self, cursor):
        self.value = cursor

    def cursor(self):
        return self.value


class TopologyTests(unittest.TestCase):
    def test_project_uses_shared_database_and_separate_sqlmesh_state(self):
        for project, state_schema in [(ROOT, "sqlmesh_erp_topology"), (ROOT.parent, "sqlmesh")]:
            with self.subTest(project=project):
                config_spec = importlib.util.spec_from_file_location("sqlmesh_config", project / "config.py")
                config_module = importlib.util.module_from_spec(config_spec)
                config_spec.loader.exec_module(config_module)
                gateway = config_module.config.get_gateway("duckdb")
                self.assertEqual(Path(gateway.connection.database), ROOT.parent / "db.db")
                self.assertEqual(gateway.state_schema, state_schema)

    def test_composite_foreign_key_preserves_order_and_exact_pairs(self):
        cursor = Cursor()
        frame = snapshot.read_snapshot(Connection(cursor))
        edges = frame[frame.record_type == "foreign_key"]
        self.assertEqual(list(zip(edges.column_name, edges.referenced_column_name, edges.constraint_ordinal)),
                         [("X", "Q", 1), ("Y", "P", 2)])
        self.assertEqual(set(frame.record_type), {"table", "column", "foreign_key"})
        self.assertTrue(cursor.closed)

    def test_cycle_is_preserved(self):
        cursor = Cursor()
        cursor.foreign_keys.append(("erp_topology_fixture", "dbo", "B", "P", "FK_B_A", 1,
                                    "erp_topology_fixture", "dbo", "A", "X", 0, 0))
        frame = snapshot.read_snapshot(Connection(cursor))
        self.assertEqual(len(frame[frame.record_type == "foreign_key"]), 3)

    def test_requires_metadata_permission_and_rejects_data_access(self):
        for definition, select_count in [(("erp_topology_fixture", 0), 0),
                                         (("other", 1), 0), (("erp_topology_fixture", 1), 1)]:
            cursor = Cursor()
            cursor.definition, cursor.select_count = definition, select_count
            with self.assertRaises(PermissionError):
                snapshot.read_snapshot(Connection(cursor))
            self.assertTrue(cursor.closed)

    def test_rejects_invisible_and_untrusted_foreign_keys(self):
        for position, value in [(9, "MISSING"), (10, 1), (11, 1)]:
            cursor = Cursor()
            edge = list(cursor.foreign_keys[0])
            edge[position] = value
            cursor.foreign_keys[0] = tuple(edge)
            with self.assertRaises(ValueError):
                snapshot.read_snapshot(Connection(cursor))

    def test_connection_requires_loopback_fixture_and_certificate_verification(self):
        with tempfile.NamedTemporaryFile() as certificate:
            env = {"ERP_TOPOLOGY_SERVER": "localhost,1433", "ERP_TOPOLOGY_DATABASE": snapshot.DATABASE,
                   "ERP_TOPOLOGY_USER": "reader", "ERP_TOPOLOGY_PASSWORD": "pass}word",
                   "SSL_CERT_FILE": certificate.name}
            dsn = snapshot.connection_string(env)
            self.assertIn("Encrypt=yes;TrustServerCertificate=no;HostnameInCertificate=localhost", dsn)
            self.assertIn("PWD={pass}}word}", dsn)
            for key, invalid in [("ERP_TOPOLOGY_SERVER", "remote,1433"),
                                 ("ERP_TOPOLOGY_DATABASE", "erp"),
                                 ("SSL_CERT_FILE", "relative")]:
                with self.assertRaises(ValueError):
                    snapshot.connection_string({**env, key: invalid})

    def test_external_models_cover_checked_in_ddl(self):
        models = generator.declarations()
        ddl = generator.ROOT / "ontology/erp/ddl"
        self.assertEqual(len(models), len(list(ddl.glob("*.sql"))))
        requirement = next(m for m in models if m["name"] == "erp_topology_fixture.dbo.REQUIREMENT")
        self.assertIn("WORKORDER_BASE_ID", requirement["columns"])

    def test_external_models_cover_obda_source_columns(self):
        fixture_spec = importlib.util.spec_from_file_location("erp_fixture_generator", generator.FIXTURE)
        fixture = importlib.util.module_from_spec(fixture_spec)
        fixture_spec.loader.exec_module(fixture)
        sources = fixture.mapping_sources(fixture.MAPPING.read_text(encoding="utf-8-sig"))
        models = {
            entry["name"].upper(): {column.upper() for column in entry["columns"]}
            for entry in generator.declarations()
        }
        for table, columns in sources.items():
            name = f"ERP_TOPOLOGY_FIXTURE.DBO.{table}"
            self.assertIn(name, models)
            self.assertFalse(set(map(str.upper, columns)) - models[name], name)


if __name__ == "__main__":
    unittest.main()
