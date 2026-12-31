# Time-phased MRP ontology pilot

This pilot has two separate paths:

1. **Virtual source evidence:** the existing SQL Server Ontop mapping exposes
   `dbo.REQUIREMENT` rows. The paired SQL and SPARQL queries and comparator
   check selected raw fields for a complete work-order key.
2. **Illustrative planning results:** a small local calculator takes
   explicitly reviewed, already-normalized weekly inputs and emits an RDF
   graph of a planning run, item/bucket balances, proposed releases, and
   component demand contributions. The graph is queried with SPARQL.

There is **no automatic bridge** between these paths. Source parity does not
validate the normalization decisions or calculate a production plan. The
calculator does not query ERP, is not part of Ontop, and its RDF output is
materialized locally; Ontop's source graph remains virtual. Neither path
writes ERP data. A synthetic SQL Server/Ontop run has been verified; no
live ERP snapshot or production behavior has been verified.

For a walkthrough of both queries and SQLMesh's role, see the
[query guide](./QUERY_GUIDE.md).

## Source evidence and parity

### Required files

The `.obda` file is shared by the ERP Ontop proof of concept; it is not stored
in this `mrp_time_phased/` directory:

- [ ] Locate [`erp-obda.obda`](../../schema/erp-obda.obda).
- [ ] Locate [`erp-schema.ttl`](../../schema/erp-schema.ttl).
- [ ] Locate [`dbo.REQUIREMENT.sql`](../../ddl/dbo.REQUIREMENT.sql).

From the repository root, these paths are:

- `ontology/erp/schema/erp-obda.obda`
- `ontology/erp/schema/erp-schema.ttl`
- `ontology/erp/ddl/dbo.REQUIREMENT.sql`

Configure Ontop with the mapping and schema, using an authorized read-only SQL
Server JDBC account and a consistent protected snapshot.
Do not use the generated mapping's subordinate-work-order edge as a parent
work-order relationship: the source's `WORKORDER_SUB_ID` and
`SUBORD_WO_SUB_ID` have distinct roles. This parity query uses only literal
source fields and never requires the referenced part or work order to resolve.

### Parity checklist

- [ ] Replace the five `CHANGE_*` literals in both
  [`requirements.sql`](./requirements.sql) and
  [`requirements.rq`](./requirements.rq) with the **same complete** work-order
  key. Safely escape literals in each query language.
- [ ] Apply appropriate source-data access controls and select a consistent
  protected snapshot.
- [ ] Execute the SQL against the snapshot and save the complete `FOR JSON`
  result, including nulls, as a protected SQL JSON file. Use a client that does
  not truncate or wrap the value.
- [ ] Run the SPARQL at the Ontop endpoint and save a separate SPARQL Results
  JSON response.
- [ ] Run `poetry run python
  ontology/erp/ontop-ontology-poc/mrp_time_phased/compare_requirements.py
  <sql-json> <sparql-json>`.
- [ ] Confirm a populated match exits 0. Differences exit 1; invalid or two
  empty results exit 2.
- [ ] Investigate any key, decimal, null/empty, datetime, collation, or trailing
  space discrepancy; do not silently trim identifiers.

The comparator uses all seven requirement primary-key components, compares
decimals exactly, preserves null versus empty, and accepts equivalent
timezone-free datetime lexical forms at up to six fractional digits. Duplicate
keys are errors.

For a reproducible isolated SQL Server and Ontop run, see
[`SYNTHETIC_PARITY.md`](./SYNTHETIC_PARITY.md). It builds all shared DDL
tables, checks every mapped catalog column, loads the full OBDA file, probes
each mapped class, and compares two synthetic requirement rows. Its fixture
relaxes source foreign-key validation and does not establish parity for real
ERP data or every mapped property.

`CALC_QTY`, `ISSUED_QTY`, `ALLOCATED_QTY` and `FULFILLED_QTY` are distinct
source attributes, not derived shortage, actual consumption, or physical
fulfillment. Status, units, site rules, endpoint semantics, and any handling
of these values in an MRP run require source/SME review. Source-link evidence
is available separately in [`../demand_pegging`](../demand_pegging).

## Run the synthetic planning graph

From the repository root, install the Poetry environment once and run:

```bash
poetry install
poetry run python ontology/erp/ontop-ontology-poc/mrp_time_phased/plan.py \
  ontology/erp/ontop-ontology-poc/mrp_time_phased/example.json /secure/mrp-example.ttl
poetry run python ontology/erp/ontop-ontology-poc/mrp_time_phased/query_plan.py \
  /secure/mrp-example.ttl /secure/mrp-matrix.json
poetry run python -B \
  ontology/erp/ontop-ontology-poc/mrp_time_phased/test_mrp.py -v
```

### Local implementation checklist

- [ ] Run `poetry install`.
- [ ] Replace `/secure` with an existing access-controlled output directory.
- [ ] Review [`example.json`](./example.json) and replace it with explicitly
  reviewed, normalized synthetic or planning inputs.
- [ ] Confirm the run, snapshot, policy, and site identifiers are unique and
  meaningful for the intended planning context.
- [ ] Run `plan.py` and confirm it reports the generated triple count.
- [ ] Run `query_plan.py` and inspect the SPARQL Results JSON.
- [ ] Run `test_mrp.py` and confirm all tests pass.
- [ ] Keep generated planning outputs out of version control.

The checked-in [`example.json`](./example.json) is synthetic; it has no ERP data. Use a
unique run ID for each distinct run. Output files can contain sensitive
planning data and must not be committed. [`matrix.rq`](./matrix.rq) returns
the graph's item and bucket results; query `mrp:PlannedRelease` and
`mrp:DemandContribution` to trace the proposed component demand back to a
parent release. `mrp:forBucket` on a release identifies its **receipt**
bucket; `mrp:releaseDate` is the proposed start date.

The input requires a run, snapshot, policy and site identifier; a start date;
the number of weeks; and, for every item, a unit, starting balance, safety
stock, integer lead weeks, and explicit demand and scheduled-receipt amounts
for every bucket. Decimal amounts must be nonnegative strings. BOM edges
require explicit parent, component, and positive quantity per parent unit.
The input author is responsible for approving the scope, units, conversion,
eligibility, allocation treatment, and BOM selection. The input values are
aggregates; they do not carry individual ERP record provenance.

## Calculation contract and limitations

- Each bucket is a seven-calendar-day interval. Demand and receipts in a
  bucket are assumed mutually available; releases and generated component
  demand are placed at the bucket start. Lead time is an integer number of
  calendar weeks, not a working-day or supplier calendar.
- The calculator nets items in topological order, aggregating shared-component
  demand from parent planned releases. It assumes lot-for-lot, constant safety
  stock, and variable quantity-per only. It reports before-horizon releases,
  but does not call them past due without an as-of date. If such a release
  has components, calculation fails rather than omit their out-of-horizon
  demand.
- It rejects missing inputs, duplicate items or BOM edges, unknown items,
  cycles and incomplete bucket vectors. Zero values must be supplied
  explicitly; they are not evidence that a source contains no other demand.
- It does not implement ERP extraction/normalization, dates inside a bucket,
  past-due supply/demand intake, lot multiples, fixed quantities, scrap,
  phantom items, alternate parts, effectivity/revisions, working calendars,
  firm order eligibility, reservation policies, ATP, CTP, capacity,
  multi-site transfers or release approvals. It must not be used to promise
  or release orders. An actual production implementation needs reviewed
  policies, secure source adapters, timestamped provenance, and additional
  parity and domain validation.
- `mrp:PlannedRelease` is a recommendation, not an ERP transaction or proof of
  a physical activity. Run/snapshot/policy identifiers are caller-supplied,
  not independently verified. An IAS can present the outputs with these
  limitations and allow a person to decide what action, if any, to take.

Synthetic RDFLib tests cover the worked example, shared components, missing
data, cycles, pre-horizon propagation, and requirement query/comparator behavior.
The separate synthetic container procedure checks Ontop and SQL Server at
runtime; neither test validates a live ERP snapshot, production planning
rules, or semantic equivalence to an ERP MRP run.

## Structural–ontology evidence

The [local ontology knowledge loop](../../../../kb/ontology_pipeline/README.md)
can associate this pilot's REQUIREMENT mapping with the synthetic SQLMesh
catalog, assign module-scoped query identifiers, and publish structural
metadata to a local graph. The separately registered parameterized
[`requirements_parameterized.sql`](./requirements_parameterized.sql) and
[`requirements_parameterized.rq`](./requirements_parameterized.rq) bind the
same five work-order fields; they do not filter by part. This is metadata
evidence only: it does not extract planning inputs or connect the source graph
to the calculated MRP graph.
