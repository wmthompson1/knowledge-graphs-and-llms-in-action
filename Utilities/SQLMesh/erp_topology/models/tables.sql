MODEL (
  name erp_topology.tables,
  kind VIEW
);

SELECT catalog_name, schema_name, table_name
FROM erp_topology.catalog_snapshot
WHERE record_type = 'table'
