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
writes ERP data. No live Ontop or SQL Server execution has been verified.

## Source evidence and parity

Configure Ontop with the existing
[`erp-obda.obda`](../../schema/erp-obda.obda) and
[`erp-schema.ttl`](../../schema/erp-schema.ttl), using an authorized read-only
SQL Server JDBC account and a consistent protected snapshot. The source DDL is
[`dbo.REQUIREMENT.sql`](../../ddl/dbo.REQUIREMENT.sql).
Do not use the generated mapping's subordinate-work-order edge as a parent
work-order relationship: the source's `WORKORDER_SUB_ID` and
`SUBORD_WO_SUB_ID` have distinct roles. This parity query uses only literal
source fields and never requires the referenced part or work order to resolve.

1. Replace the five `CHANGE_*` literals in both
   [`requirements.sql`](./requirements.sql) and
   [`requirements.rq`](./requirements.rq) with the **same complete** work
   order key. Safely escape literals in each query language. Apply appropriate
   data access controls.
2. Execute the SQL against the stable snapshot. Save the complete `FOR JSON`
   value, including nulls, as a protected SQL JSON file. Use a client that
   does not truncate or wrap the value. Run the SPARQL at the Ontop endpoint
   and save a SPARQL Results JSON response separately.
3. Run `python compare_requirements.py <sql-json> <sparql-json>`. A populated
   match exits 0; differences exit 1; invalid or two empty results exit 2.
   The comparator uses all seven requirement primary-key components, compares
   decimals exactly, preserves null versus empty, and accepts equivalent
   timezone-free datetime lexical forms at up to six fractional digits.
   Duplicate keys are errors. Investigate SQL Server collation and trailing
   space behavior against RDF string equality; do not silently trim IDs.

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

Replace `/secure` with an existing access-controlled directory. The checked
in [`example.json`](./example.json) is synthetic; it has no ERP data. Use a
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
They do **not** validate Ontop mapping parsing, SQL Server behavior, a live
snapshot, production planning rules, or semantic equivalence to an ERP MRP run.
