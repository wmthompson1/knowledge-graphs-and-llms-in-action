MODEL (
  name erp_topology.foreign_keys,
  kind VIEW
);

SELECT catalog_name, schema_name, table_name, column_name, constraint_name,
       constraint_ordinal, referenced_catalog_name, referenced_schema_name,
       referenced_table_name, referenced_column_name
FROM erp_topology.catalog_snapshot
WHERE record_type = 'foreign_key'
