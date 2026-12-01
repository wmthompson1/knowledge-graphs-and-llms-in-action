# Demand-supply link parity pilot

This read-only pilot asks: **Which source demand-supply links have a particular
demand type and base identifier, and what endpoints and quantities do they
record?** It preserves source link IDs, endpoint fields, types and the separate
allocated, received and issued quantities. It does not assert hard pegging,
fulfillment, physical consumption, endpoint resolution or quantity units.

The pilot reuses the generated `M_DemandSupplyLink` mapping in
[`../../schema/erp-obda.obda`](../../schema/erp-obda.obda) and vocabulary in
[`../../schema/erp-schema.ttl`](../../schema/erp-schema.ttl). These represent
the source row, not a reviewed business interpretation of its type codes.
The source schema is
[`../../ddl/dbo.DEMAND_SUPPLY_LINK.sql`](../../ddl/dbo.DEMAND_SUPPLY_LINK.sql).
No new direct order-to-work-order relationship is inferred.

## Execute against SQL Server and Ontop

1. Use a consistent, access-controlled SQL Server snapshot or other stable
   read-only dataset. Configure Ontop separately with the generated mapping,
   ontology and a read-only SQL Server JDBC account pointed at that same
   dataset. The existing POC's SQLite setup is not a SQL Server connection.
2. Select a reviewed, bounded demand. Replace `CO` and `CHANGE_ME` in both
   [`ground_truth.sql`](./ground_truth.sql) and
   [`demand_pegging.rq`](./demand_pegging.rq) with the same type and base ID.
   The SQL filter uses the database's collation; investigate any differing
   SPARQL filter behavior rather than treating an empty result as success.
3. Execute the SQL with a read-only account. Save the **complete single JSON
   result value** returned by `FOR JSON PATH, INCLUDE_NULL_VALUES` as `sql.json`.
   Use a client that does not truncate or wrap the returned value. Do not rely
   on `NOLOCK`; changes between queries make parity inconclusive.
4. Execute the SPARQL query on the configured Ontop endpoint and save a
   SPARQL Results JSON response as `sparql.json`. For example:

   ```sh
   curl --fail --silent --show-error \
     -H "Accept: application/sparql-results+json" \
     --data-urlencode "query@demand_pegging.rq" \
     -o /secure/location/sparql.json \
     http://localhost:8080/sparql
   ```

   Confirm the actual endpoint URL and protect it with appropriate access
   controls; do not expose enterprise data to external services.
5. From this directory run:

   ```sh
   python compare.py /secure/location/sql.json /secure/location/sparql.json
   ```

The comparator checks IDs, original endpoint fields and quantities exactly,
including null versus empty string. Decimal comparison is numeric and does not
round. Exit status is `0` for populated parity, `1` for differences, and `2`
for invalid input or two empty results. Empty results cannot demonstrate parity
for an existing link. Keep result files outside the repository and handle them
under the source data's access and retention rules.

## Candidate late-finish benchmark

The separate [`mto-pegging.ttl`](./mto-pegging.ttl) and
[`mto-pegging.obda`](./mto-pegging.obda) expose a **candidate source link** from
a customer order line to a work order via a link record. They use the join
pattern in [`Shipment_Core_Feed_A.sql`](../../../../chapters/ch03/Data_Models/Customer_Order/Shipping/Shipment_Core_Feed_A.sql):
`DEMAND_TYPE = 'CO'`, `SUPPLY_TYPE = 'WO'`, and work order `TYPE = 'W'`,
matching demand base and sequence and all four supply key components. The
work-order identity includes type, base, lot, split and sub as separate IRI
segments; the benchmark also returns each component and the link ID separately.
It does not rely on the nonexistent customer-order columns on `WORK_ORDER`.

This is not evidence that every link is a hard peg, actual fulfillment, or
consumption. The source report does not include site in this join; site and
type semantics must be checked with a Visual SME before production use.
`PROMISE_DATE` is exposed as a source date, not asserted to be a verified
shipping commitment. The F/R status filter is a **provisional benchmark
assumption**, not a verified definition of active work orders.

The mapped graph only covers links for which the header, line, and work-order
joins resolve. An unresolved link or a link outside the type filters is not
proof that no link exists; use the source-link pilot above to inspect all
source records and endpoint fields. The benchmark excludes rows with missing
promise or scheduled finish dates; it compares calendar dates, not times.
Part number is optional and its absence is retained. The ontology declares
inverse link properties, but inverse traversal depends on the configured
Ontop version and reasoning and has not been tested against Ontop.

To run the benchmark on an authorized, stable SQL Server snapshot:

1. Install a supported Ontop CLI and the SQL Server JDBC driver according to
   the [Ontop CLI documentation](https://ontop-vkg.org/guide/cli.html). Store
   JDBC connection settings and read-only credentials in a protected properties
   file outside the repository. Do not put credentials in the command line.
   Start a locally protected endpoint from this directory, for example:

   ```sh
   ontop endpoint -m mto-pegging.obda -t mto-pegging.ttl -p /secure/location/ontop.properties
   ```

   Verify that the endpoint is reachable and access-controlled. Loading the
   ontology supports Ontop's applicable OWL reasoning; it does not validate
   source business rules or run SHACL validation.
2. Execute [`late_ground_truth.sql`](./late_ground_truth.sql) against the same
   snapshot using a read-only account. Save the complete `FOR JSON` value,
   including nulls, to a protected `late-sql.json` outside the repository.
3. Execute [`late_links.rq`](./late_links.rq) against the endpoint and save
   SPARQL Results JSON to a protected `late-sparql.json`. Using the endpoint
   above, substitute `late_links.rq` and that output path in the curl command
   in the preceding section. Then run:

   ```sh
   python compare.py --profile late /secure/location/late-sql.json /secure/location/late-sparql.json
   ```

   Results are keyed by link ID, preserving multiple links to the same work
   order. They are compared without assuming result order; empty results are
   inconclusive. The benchmark is unbounded, so assess workload and access
   controls before running it. Apply equivalent reviewed restrictions to both
   queries if a smaller sample is needed.

The SQL is independent ground truth for this proposed query, **not** a claim
about Ontop's generated SQL or its execution plan. If authorized, capture
Ontop's reformulated SQL using its development-mode `/ontop/reformulate`
endpoint or debugging facilities and inspect the SQL Server plan separately.
Treat logs and captured SQL as sensitive. SQL Server collation and trailing
space rules can differ from RDF string and IRI identity: identifiers are not
blindly trimmed, and discrepancies must be investigated rather than normalized
away. Validate key encoding and case-sensitive distinctions on real data.

## Limitations and local tests

Both mapping variants still need a real SQL Server/Ontop execution test and
SME review. Distinct type codes, site identifiers, null endpoint fields, split
and subordinate identifiers, and multiple links must remain distinct.
Matching results prove only parity for the queried dataset and fields, not that
the source data or its business interpretation is correct.

Run `python -m unittest test_compare.py test_late_links.py` with RDFLib
installed. Synthetic tests exercise the SPARQL queries and comparator, parse
the ontology, and run adapted SQL against in-memory SQLite fixtures. SQLite
uses different SQL and collation semantics; this is **not** SQL Server, Ontop,
OBDA parser, inverse-reasoning, or live parity validation.
