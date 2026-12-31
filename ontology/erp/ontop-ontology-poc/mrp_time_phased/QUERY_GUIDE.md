# Guide to the MRP time-phased queries

The pilot contains two separate paths:

1. **Source evidence:** an Ontop mapping projects `dbo.REQUIREMENT` into the
   ERP ontology. A separate SQL/SPARQL pair checks selected source fields.
2. **Planning results:** a local calculator accepts reviewed, normalized
   inputs and creates an illustrative MRP graph. A SPARQL query renders its
   item-by-week matrix.

There is no automatic conversion from requirement rows into planning inputs.
SQLMesh supplies structural metadata for the first path; it does not run the
MRP calculation or connect these paths.

## 1. The registered source query

The librarian associates module `mrp_time_phased` with mapping
`M_Requirement` from the shared [ERP OBDA file](../../schema/erp-obda.obda).
Its current identifier is:

```text
urn:kgla:dataset-query:v1:mrp_time_phased:erp_topology_fixture:dbo:REQUIREMENT:sha256:7a76857acd6df514bf463a41838e77fb48c97710ce81dceab200124250cd546d
```

The ID identifies the module, synthetic catalog, schema, table and SHA-256
of the **exact source SQL**. It is not a requirement-row identifier or a
planning-run identifier. A change to the query text changes the digest.

The registered SQL, reformatted for reading, is:

```sql
SELECT WORKORDER_TYPE, WORKORDER_BASE_ID, WORKORDER_LOT_ID,
       WORKORDER_SPLIT_ID, WORKORDER_SUB_ID, OPERATION_SEQ_NO, PIECE_NO,
       ROWID, SUBORD_WO_SUB_ID, PART_ID, REFERENCE, STATUS, QTY_PER,
       QTY_PER_TYPE, FIXED_QTY, SCRAP_PERCENT, DIMENSIONS, DIM_EXPRESSION,
       USAGE_UM, EFFECTIVE_DATE, DISCONTINUE_DATE, CALC_QTY, ISSUED_QTY,
       REQUIRED_DATE, CLOSE_DATE, UNIT_MATERIAL_COST, UNIT_LABOR_COST,
       UNIT_BURDEN_COST, UNIT_SERVICE_COST, BURDEN_PERCENT, BURDEN_PER_UNIT,
       FIXED_COST, DRAWING_ID, DRAWING_REV_NO, VENDOR_ID, VENDOR_PART_ID,
       EST_MATERIAL_COST, EST_LABOR_COST, EST_BURDEN_COST, EST_SERVICE_COST,
       REM_MATERIAL_COST, REM_LABOR_COST, REM_BURDEN_COST, REM_SERVICE_COST,
       ACT_MATERIAL_COST, ACT_LABOR_COST, ACT_BURDEN_COST, ACT_SERVICE_COST,
       MFG_NAME, MFG_PART_ID, PROTECT_COST, LENGTH, WIDTH, HEIGHT,
       DRAWING_FILE, WAREHOUSE_ID, ALLOCATED_QTY, FULFILLED_QTY,
       PLANNING_LEADTIME, REQUIRED_FOR_SETUP, USER_1, USER_2, USER_3, USER_4,
       USER_5, USER_6, USER_7, USER_8, USER_9, USER_10, UDF_LAYOUT_ID,
       calc_fixed_scrap, WBS_CODE, WBS_DESCRIPTION, WBS_CLIN,
       WBS_CUSTOMER_WBS, WBS_CDRL, WBS_TDC, INHERIT_WAREHOUSE, LOCATION_ID,
       DUE_DATE, DISPATCHED, ORIG_STAGE_REVISION_ID, STATUS_EFF_DATE,
       ALT_PART_PARENT_PIECE_NO, BID_RATE_CATEGORY_ID, SITE_ID
FROM dbo.REQUIREMENT
```

This is a projection of source attributes, with no filter, join, time buckets
or MRP netting. Its Ontop target maps the projected fields to
`erp:Requirement` and related properties in the
[ERP ontology](../../schema/erp-schema.ttl). The subject template uses seven
columns: the five `WORKORDER_*` key fields shown first, `OPERATION_SEQ_NO`,
and `PIECE_NO`. `WORKORDER_SUB_ID` identifies part of the owning work-order
key; `SUBORD_WO_SUB_ID` is a distinct subordinate-work-order field. Do not
interpret the subordinate mapping as a parent relationship.

Fields such as `CALC_QTY`, `ISSUED_QTY`, `ALLOCATED_QTY`, `FULFILLED_QTY`
and `REQUIRED_DATE` are source attributes. Their presence does not establish
how to derive demand, shortage or physical fulfillment.

To see the exact registered text and the structural/ontology evidence, run
from the repository root with the
[root requirements](../../../../requirements.txt)
installed in the active Python environment:

```sh
python kb/ontology_pipeline/knowledge_loop.py list --module mrp_time_phased
python kb/ontology_pipeline/knowledge_loop.py get 'urn:kgla:dataset-query:v1:mrp_time_phased:erp_topology_fixture:dbo:REQUIREMENT:sha256:7a76857acd6df514bf463a41838e77fb48c97710ce81dceab200124250cd546d'
python kb/ontology_pipeline/knowledge_loop.py requirement
```

The first command discovers the active ID if the mapping has changed. These
commands read local metadata and the registry; they do not execute the
registered SQL against ERP data. Refresh is explicit; see the
[knowledge-loop instructions](../../../../kb/ontology_pipeline/README.md).

## 2. Source parity queries

The narrower [`requirements.sql`](./requirements.sql) filters on a complete
five-part work-order key, orders by operation and piece, and returns selected
fields as JSON. Its companion [`requirements.rq`](./requirements.rq)
selects corresponding `erp:Requirement` properties through Ontop, using
`OPTIONAL` for selected nullable attributes. This pair is **not** the
unfiltered registered source query above.

The [pilot checklist](./README.md#source-evidence-and-parity) explains how
to supply the same reviewed key and compare the results. The
[synthetic parity procedure](./SYNTHETIC_PARITY.md) tested two synthetic
rows; it is separate from the empty schema-only SQLMesh fixture. This does
not prove parity for every RDF property or for a real ERP source.

The librarian also registers a separate parameterized
[`requirements_parameterized.sql`](./requirements_parameterized.sql) and
[`requirements_parameterized.rq`](./requirements_parameterized.rq) pair.
SQLGlot validates its five positional SQL placeholders; SPARQL variables
must be supplied as safe external bindings. The pair's ID remains the same
for different parameter values. It has not been validated against a live
SQL Server/Ontop deployment.

### Part-specific 60-day source evidence

The separate [`requirements_60day.sql`](./requirements_60day.sql) and
[`requirements_60day.rq`](./requirements_60day.rq) templates retrieve
requirement source rows for one component part. They do **not** calculate
MRP demand, netting, or planned orders. Their assumption is a fixed lead time
and horizon of 60 calendar days, not a lookup of a part's ERP lead time.

- Bind SQL `?` values in order: `part_id` as `NVARCHAR(30)`, then
  `start_date` as `DATE`. Bind SPARQL `?part_id` as `xsd:string` and
  `?start_date` as a timezone-free midnight `xsd:dateTime`. The librarian
  `bind_prepared_time_phased` MCP tool validates these values and returns
  bindings without executing them. It requires a nonempty part ID, no more
  than 30 UTF-16 code units, a `YYYY-MM-DD` start in the SQL Server
  `datetime` range, and room for the derived end date.
- End is **exclusive**: start + 60 days. There are eight full seven-day
  buckets and a final four-day bucket. Day 59 is within the final bucket;
  day 60 is after the horizon. Before-horizon, undated and after-horizon
  requirements remain in the output with no bucket. An omitted or null end
  is derived; a supplied end must equal the derived end. Start is required.
  This is not an open-ended query variant.
- The SQL returns `bucketStart` as a `DATE`; SPARQL returns an ISO date
  string. Normalize the representations when comparing results. SQL `NULL`
  corresponds to an unbound optional SPARQL variable. SQL collation and
  `NCHAR` padding may differ from RDF term equality and need deployment checks.
- Candidate owning operation and work-order joins use the complete five-part
  key, plus operation sequence for the operation. They are key-based joins,
  not a claim that the catalog declares an owning requirement FK. No status
  filter or work-order lifecycle rule is applied.

Register with `prepared_queries.py register-time-phased --module
mrp_time_phased`, or the MCP `register_prepared_time_phased` tool. For a fixed
module, active dataset and unchanged templates/ontology/OBDA, the returned
prepared ID and SQLGlot SQL AST do not depend on part or start date. Changing
the assumption or any template text changes the ID, even when SQLGlot would
produce the same AST; the ID is not a part, date, run, or row identifier.
The librarian does not derive intent from a prompt. SQLGlot parses SQL, not
SPARQL; SPARQL bindings also do not alter its template text. The identifier
hashes the exact SPARQL template bytes, not a canonicalized SPARQL AST.

For the currently registered local fingerprints, the prepared ID is
`urn:kgla:prepared-query:v1:mrp_time_phased:sha256:6b1bdbf38b73972eb0a702f893a07af2d50750a7d020165fb6762178658758f0`.
Both `Part_A` starting `2026-01-01` and `Part_B` starting `2026-06-01`
resolve to that ID, with exclusive ends `2026-03-02` and `2026-07-31`
respectively. An explicit different end is rejected. This prepared ID is
distinct from the registered `M_Requirement` dataset ID above.

Synthetic DuckDB/RDFLib tests cover date boundaries and optional matches.
They do **not** establish production SQL Server/Ontop equivalence or Ontop
support for the duration arithmetic and optional patterns; those require a
deployment-specific test and authorized source access.

## 3. The time-phased planning matrix

[`plan.py`](./plan.py) takes explicit, reviewed input values and generates a
local RDF graph. [`query_plan.py`](./query_plan.py) executes
[`matrix.rq`](./matrix.rq), whose query is:

```sparql
PREFIX mrp: <http://example.org/mrp-time-phased#>

SELECT ?runId ?snapshotId ?policyId ?siteId ?itemId ?unit ?start ?end
       ?opening ?demand ?dependent ?supply ?net ?receipt ?projected
WHERE {
  ?run a mrp:PlanningRun ; mrp:runId ?runId ; mrp:snapshotId ?snapshotId ;
       mrp:policyId ?policyId ; mrp:hasItemPlan ?item .
  ?item mrp:siteId ?siteId ; mrp:itemId ?itemId ; mrp:unit ?unit ; mrp:hasBucket ?bucket .
  ?bucket mrp:bucketStart ?start ; mrp:bucketEndExclusive ?end ;
          mrp:openingBalance ?opening ; mrp:independentDemand ?demand ;
          mrp:dependentDemand ?dependent ; mrp:scheduledReceipts ?supply ;
          mrp:netRequirement ?net ; mrp:plannedReceipt ?receipt ;
          mrp:projectedAvailable ?projected .
}
ORDER BY ?siteId ?itemId ?start
```

Each result row describes one item in one seven-day bucket, with an inclusive
start and exclusive end. The query **reads the already calculated graph**;
the calculations are performed by `plan.py`:

```text
gross demand = independent demand + dependent demand
net requirement = max(0, safety stock - (opening + scheduled receipts - gross demand))
planned receipt = net requirement
projected available = opening + scheduled receipts + planned receipt - gross demand
```

For the checked-in synthetic [`example.json`](./example.json), the
`ASM-100` bucket starting 2026-01-19 has opening 45, independent demand 40,
scheduled receipts 0 and safety stock 10. Its net requirement and planned
receipt are 5, leaving projected available of 10. With a two-week lead time,
that receipt's release is dated 2026-01-05. The example BOM uses two
`CMP-502` per assembly, so the component's 2026-01-05 bucket receives 10
units of dependent demand. These are illustrative outputs, not ERP facts.

Run the graph and matrix using the
[pilot commands](./README.md#run-the-synthetic-planning-graph). The example
assumes weekly lot-for-lot planning; it does not implement calendars, lot
multiples, capacity, ERP extraction or release approval. A proposed release
is a recommendation, not an ERP transaction.

## 4. Where SQLMesh fits

```text
Empty synthetic SQL Server catalog
    -> SQLMesh catalog_snapshot -> tables / columns / foreign_keys views
    -> SQLGlot alignment with OBDA + ontology + external declarations
    -> local knowledge registry -> librarian CLI / MCP

SQLMesh metadata views -> structural graph publisher -> local ArangoDB

Reviewed synthetic planning inputs -> plan.py -> local RDF -> matrix.rq
                                    (no automatic link to the path above)
```

- SQL Server catalog metadata is the structural authority for this synthetic
  fixture. The metadata-only SQLMesh snapshot reads catalog tables, columns
  and ordered foreign-key pairs, not business rows.
- SQLMesh materializes `erp_topology.catalog_snapshot` and exposes
  `erp_topology.tables`, `erp_topology.columns`, and
  `erp_topology.foreign_keys` views in its local DuckDB development
  environment. External declarations record table/column types.
- The [alignment code](../../../../Utilities/SQLMesh/erp_topology/solder_alignment.py)
  uses SQLGlot to parse the shared OBDA source SQL and compares its referenced
  tables and columns with the SQLMesh snapshot. It also checks catalog foreign
  keys against fixture DDL and relates the REQUIREMENT target to ontology
  evidence. The checked snapshot covered 1,109 tables and 863 foreign keys
  (1,098 ordered column pairs).
- The librarian stores the query ID and evidence for later lookup. This is a
  metadata crosswalk, **not native SQLMesh lineage** from Ontop to external
  models, a query engine for ERP data, or validated MRP business logic.

The snapshot is point-in-time synthetic evidence, not proof of a production
ERP schema. The local reader uses fixed read-only metadata views and disables
DuckDB external access, but the local files must still be trusted. SQLMesh
normalizes two catalog `ntext` columns to `VARCHAR(MAX)` in external
declarations; that difference requires review rather than an assumption of
equivalence. See the [SQLMesh topology guide](../../../../Utilities/SQLMesh/erp_topology/README.md)
for fixture setup and refresh.
