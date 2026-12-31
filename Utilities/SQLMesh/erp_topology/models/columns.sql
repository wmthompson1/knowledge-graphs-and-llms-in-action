MODEL (
  name erp_topology.columns,
  kind VIEW
);

SELECT catalog_name, schema_name, table_name, column_name, column_ordinal,
       data_type, character_maximum_length, numeric_precision, numeric_scale, is_nullable
FROM erp_topology.catalog_snapshot
WHERE record_type = 'column'
