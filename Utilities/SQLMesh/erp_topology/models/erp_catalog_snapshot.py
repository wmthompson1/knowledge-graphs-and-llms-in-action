"""Read only structural metadata from the disposable ERP fixture."""

import os
import re
from pathlib import Path

import pandas as pd
from sqlmesh import model


DATABASE = "erp_topology_fixture"
FIELDS = [
    "record_type", "catalog_name", "schema_name", "table_name", "column_name",
    "column_ordinal", "data_type", "character_maximum_length", "numeric_precision",
    "numeric_scale", "is_nullable", "constraint_name", "constraint_ordinal",
    "referenced_catalog_name", "referenced_schema_name", "referenced_table_name",
    "referenced_column_name",
]

TABLES_SQL = """
SELECT TABLE_CATALOG, TABLE_SCHEMA, TABLE_NAME
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_SCHEMA, TABLE_NAME
"""
COLUMNS_SQL = """
SELECT TABLE_CATALOG, TABLE_SCHEMA, TABLE_NAME, COLUMN_NAME, ORDINAL_POSITION,
       DATA_TYPE, CHARACTER_MAXIMUM_LENGTH, NUMERIC_PRECISION, NUMERIC_SCALE, IS_NULLABLE
FROM INFORMATION_SCHEMA.COLUMNS
ORDER BY TABLE_SCHEMA, TABLE_NAME, ORDINAL_POSITION
"""
FOREIGN_KEYS_SQL = """
SELECT DB_NAME(), ps.name, pt.name, pc.name, fk.name, fkc.constraint_column_id,
       DB_NAME(), rs.name, rt.name, rc.name, fk.is_disabled, fk.is_not_trusted
FROM sys.foreign_keys AS fk
JOIN sys.foreign_key_columns AS fkc ON fkc.constraint_object_id = fk.object_id
JOIN sys.tables AS pt ON pt.object_id = fkc.parent_object_id
JOIN sys.schemas AS ps ON ps.schema_id = pt.schema_id
JOIN sys.columns AS pc ON pc.object_id = pt.object_id AND pc.column_id = fkc.parent_column_id
JOIN sys.tables AS rt ON rt.object_id = fkc.referenced_object_id
JOIN sys.schemas AS rs ON rs.schema_id = rt.schema_id
JOIN sys.columns AS rc ON rc.object_id = rt.object_id AND rc.column_id = fkc.referenced_column_id
ORDER BY ps.name, pt.name, fk.name, fkc.constraint_column_id
"""
SELECT_PERMISSIONS_SQL = """
SELECT COUNT(*)
FROM sys.tables AS t
JOIN sys.schemas AS s ON s.schema_id = t.schema_id
JOIN sys.columns AS c ON c.object_id = t.object_id
WHERE t.is_ms_shipped = 0 AND
  HAS_PERMS_BY_NAME(QUOTENAME(s.name) + '.' + QUOTENAME(t.name),
                    'OBJECT', 'SELECT', c.name, 'COLUMN') = 1
"""


def connection_string(environ):
    server = environ.get("ERP_TOPOLOGY_SERVER", "")
    match = re.fullmatch(r"(localhost|127\.0\.0\.1),([0-9]{1,5})", server)
    if not match or not 1 <= int(match.group(2)) <= 65535:
        raise ValueError("ERP_TOPOLOGY_SERVER must be localhost or 127.0.0.1 with a port")
    if environ.get("ERP_TOPOLOGY_DATABASE") != DATABASE:
        raise ValueError(f"ERP_TOPOLOGY_DATABASE must be {DATABASE}")
    user = environ.get("ERP_TOPOLOGY_USER", "")
    password = environ.get("ERP_TOPOLOGY_PASSWORD", "")
    cert = environ.get("SSL_CERT_FILE", "")
    if not user or not password or not cert or not Path(cert).is_absolute() or not Path(cert).is_file():
        raise ValueError("ERP topology user, password, and absolute SSL_CERT_FILE trust bundle are required")

    def value(text):
        return "{" + text.replace("}", "}}") + "}"

    return (
        f"Server={value(server)};Database={DATABASE};UID={value(user)};PWD={value(password)};"
        "Encrypt=yes;TrustServerCertificate=no;HostnameInCertificate=localhost;"
    )


def read_snapshot(connection):
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT DB_NAME(), HAS_PERMS_BY_NAME(DB_NAME(), 'DATABASE', 'VIEW DEFINITION')")
        database, can_view = cursor.fetchone()
        if database != DATABASE or can_view != 1:
            raise PermissionError("Expected fixture database and database-level VIEW DEFINITION")
        cursor.execute(SELECT_PERMISSIONS_SQL)
        if cursor.fetchone()[0] != 0:
            raise PermissionError("Metadata principal must not be able to SELECT fixture table columns")
        cursor.execute(TABLES_SQL)
        tables = cursor.fetchall()
        cursor.execute(COLUMNS_SQL)
        columns = cursor.fetchall()
        cursor.execute(FOREIGN_KEYS_SQL)
        foreign_keys = cursor.fetchall()
        if not tables or not columns:
            raise ValueError("Fixture catalog has no visible tables or columns")
        table_keys = {tuple(row[:3]) for row in tables}
        column_keys = {tuple(row[:4]) for row in columns}
        if any(tuple(row[:3]) not in table_keys for row in columns):
            raise ValueError("Column metadata references an unknown table")
        rows = [dict(zip(FIELDS[:4], ("table", *row))) for row in tables]
        for row in columns:
            rows.append(dict(zip(FIELDS[:11], ("column", *row))))
        for row in foreign_keys:
            catalog, schema, table, column, constraint, ordinal, ref_catalog, ref_schema, ref_table, ref_column, disabled, untrusted = row
            if disabled or untrusted:
                raise ValueError(f"Foreign key {schema}.{table}.{constraint} is disabled or untrusted")
            if (catalog, schema, table, column) not in column_keys or (
                ref_catalog, ref_schema, ref_table, ref_column
            ) not in column_keys:
                raise ValueError(f"Foreign key {schema}.{table}.{constraint} has an invisible endpoint")
            rows.append(dict(zip(
                ("record_type", "catalog_name", "schema_name", "table_name", "column_name",
                 "constraint_name", "constraint_ordinal", "referenced_catalog_name",
                 "referenced_schema_name", "referenced_table_name", "referenced_column_name"),
                ("foreign_key", catalog, schema, table, column, constraint, ordinal,
                 ref_catalog, ref_schema, ref_table, ref_column),
            )))
        return pd.DataFrame(rows, columns=FIELDS)
    finally:
        cursor.close()


@model(
    "erp_topology.catalog_snapshot",
    kind="FULL",
    columns={
        "record_type": "text", "catalog_name": "text", "schema_name": "text",
        "table_name": "text", "column_name": "text", "column_ordinal": "int",
        "data_type": "text", "character_maximum_length": "int",
        "numeric_precision": "int", "numeric_scale": "int", "is_nullable": "text",
        "constraint_name": "text", "constraint_ordinal": "int",
        "referenced_catalog_name": "text", "referenced_schema_name": "text",
        "referenced_table_name": "text", "referenced_column_name": "text",
    },
)
def execute(context, **kwargs):
    import mssql_python

    with mssql_python.connect(connection_string(os.environ), timeout=10) as connection:
        yield read_snapshot(connection)
