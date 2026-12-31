# Local ontology knowledge loop

For an end-to-end example, see the [librarian demonstration](./LIBRARIAN_GUIDE.md).

This loop connects the synthetic SQLMesh catalog to the checked-in ERP OBDA
mapping and ontology. It stores metadata evidence and module-scoped dataset
query identifiers locally, and can publish synthetic structural metadata to an
isolated local graph. It does not fetch ERP business rows, execute the
registered source queries, or approve MRP semantics.
The SQL Server catalog is the structural ground truth for this fixture. The
fixture is synthetic and is not proof of a production ERP schema.

The existing files in `kb/` are not modified. Runtime state is stored in
`kb/ontology_pipeline/state/knowledge.sqlite3`, excluded from Git, with
owner-only permissions when created. Treat that directory and the SQLMesh
database as trusted local files. The reader opens the DuckDB database read-only,
disables external access and automatic extension installation/loading, and uses
only the three fixed SQLMesh development metadata views. It refuses unexpected
catalogs and catalog/DDL foreign-key drift. The checks cannot authenticate a
deliberately forged local SQLMesh database.

## Standalone canonical-validation POC

`canonical_validation.py` is an isolated Linux POC, not part of publication,
the knowledge loop, or Librarian. It checks input fingerprints, the local import
closure, preservation in the actual OWLAPI model, OWL 2 DL, and HermiT
consistency and named-class satisfiability. Reports distinguish `PASS`, `FAIL`,
`BLOCKED`, and `NOT_RUN`; a zero exit is reserved for a passing input labeled
as fixture scope, not publication approval. The POC does not authenticate that
the label describes a synthetic input.
An explicitly `projection`-scoped manifest reports projection gate outcomes
separately. With `--projection-source`, an independent recipe checker compares
the canonical closure and the exact projected snapshot against the supported
date-omission recipe and verifies the candidate's evidence. It records
preserved, added and omitted axioms, and binds that snapshot to the OWL
observer. Without the option, reasoning is diagnostic and lineage is
`BLOCKED`. The overall projection result remains `BLOCKED`: the POC cannot
independently authenticate approval of the exact source baseline and recipe,
or prove which generator actually ran. A projection pass is not canonical
validation.

The POC requires Python/RDFLib, Linux `unshare` with user and network namespace
support, a local Java runtime, ROBOT 1.9.11, and Eclipse ECJ 3.40.0. It checks
the ROBOT and ECJ JARs against the SHA-256 values pinned in the implementation
and records the Java binary hash and version. JARs are not downloaded or
installed by the runner. Set `JAVA`, `ROBOT_JAR`, and `ECJ_JAR` to the
corresponding local files and run from the repository root:

```sh
python kb/ontology_pipeline/canonical_validation.py \
  --manifest kb/ontology_pipeline/manufacturing-validation-manifest.json \
  --root Manufacturing-Domain-Module \
  --java "$JAVA" --robot "$ROBOT_JAR" --ecj "$ECJ_JAR" \
  > /tmp/corpus-canonical-validation.json
```

The manifest is an experimental fingerprint baseline, not evidence of an
approved release or source revision. The POC cannot independently verify
manifest approval, so `canonical` scope remains overall `BLOCKED` even if all
implemented checks pass. The current manufacturing input blocks earlier:
the OWL 2 DL profile gate fails. The preservation observer maps every source
triple in the manufacturing closure to an explicitly supported ontology
header, annotation, axiom, or expression and compares the resulting OWL
axiom sets, ontology annotations, version IRIs, and imports to the same
loaded OWLAPI model used for profile checking. It includes the source RDF
inventory and the loaded OWL inventory in its JSON report. It supports the
canonical modules' cardinality and universal restrictions, ranges, and named
union members, not arbitrary OWL; unknown or unconsumed structures block.
Cardinality literals are interpreted as nonnegative integer values, with the
original literal retained in the source inventory. A plain RDF literal is
interpreted as an `xsd:string`. Profile and reasoner results cannot pass a
failed preservation check. These comparisons do not establish source
authority, the correctness of the input model, or a general OWL parser proof.

The separate `evaluate_reasoning_projection.py` writes only to a new directory
outside the repository. Its default experiment omits nine date-range axioms;
`--declarations-only` instead retains them for review. The evidence records
only declarations actually added to each module and the generator's
self-reported fingerprint and parameters. Old evidence without those fields
is rejected by the independent checker; regenerate a candidate rather than
altering old evidence. Neither candidate changes or validates the canonical
ontology. See the [Framework 1041
evaluation](../../chapters/ch06/mrp/Corpus-Framework%201041%20-%20ROBOT%20for%20the%20Corpus%20Semantic%20Compiler%20%28md%29.md)
for commands, exact limitations, and evidence.

For a fresh projection, create `PROJECTION` as a **nonexistent** directory
outside the repository and keep `PROJECTION_MANIFEST` outside that directory:

```sh
python kb/ontology_pipeline/evaluate_reasoning_projection.py \
  --root Manufacturing-Domain-Module --output "$PROJECTION"
python - "$PROJECTION" "$PROJECTION_MANIFEST" <<'PY'
import hashlib, json, sys
from pathlib import Path
root, output = map(Path, sys.argv[1:])
manifest = json.loads(Path("kb/ontology_pipeline/manufacturing-validation-manifest.json").read_text())
manifest["scope"] = "projection"
for item in [manifest["catalog"], *manifest["ontologies"]]:
    item["sha256"] = hashlib.sha256((root / item["path"]).read_bytes()).hexdigest()
output.write_text(json.dumps(manifest, indent=2) + "\n")
PY
python kb/ontology_pipeline/canonical_validation.py \
  --manifest "$PROJECTION_MANIFEST" --root "$PROJECTION" \
  --projection-source Manufacturing-Domain-Module \
  --java "$JAVA" --robot "$ROBOT_JAR" --ecj "$ECJ_JAR"
```

Inspect the JSON `lineage.checks` when present, or `lineage.status` if
verification could not start, and all five gate statuses. Exit 1 and
overall `BLOCKED` are expected even when technical checks pass: the
experimental pinned baseline is not an authenticated approval record. The
checker requires the exact pinned recipe and catalog and fails closed on
unexpected graph or evidence changes. It assumes a trusted local host and
filesystem; pre/post hashes are not a defense against a malicious process that
changes and restores files during observation. The observer uses OWLAPI/HermiT
from the pinned ROBOT distribution, not the ROBOT CLI.

To run the POC's real-backend fixtures, set `CORPUS_POC_JAVA`,
`CORPUS_POC_ROBOT`, and `CORPUS_POC_ECJ` to those local files, then run:

```sh
python -m pytest -q kb/ontology_pipeline/test_canonical_validation.py
```

Backend-dependent fixtures are explicitly skipped if those variables are not
set; a skipped test is not evidence that a gate passed.

## Build and inspect

Install the [root requirements](../../requirements.txt) into
an existing Python environment. First materialize the empty SQL Server fixture
and SQLMesh `dev` models using the
[topology instructions](../../Utilities/SQLMesh/erp_topology/README.md). From
the repository root, point to the resulting local DuckDB database:

```sh
python kb/ontology_pipeline/knowledge_loop.py refresh \
  --metadata-db /absolute/path/to/Utilities/SQLMesh/db.db
python kb/ontology_pipeline/knowledge_loop.py list --module mrp_time_phased
python kb/ontology_pipeline/knowledge_loop.py requirement
python kb/ontology_pipeline/knowledge_loop.py register my_module M_Requirement
python kb/ontology_pipeline/knowledge_loop.py get 'QUERY_ID_FROM_LIST'
```

The previously verified synthetic SQLMesh snapshot remains at
`kb/ontology_pipeline/state/erp_topology.duckdb` as an ignored local snapshot.
It can still be read explicitly, but the topology project's configured
database is now `Utilities/SQLMesh/db.db`; materialize the topology `dev`
views there before using that path to refresh. Another checkout must
materialize its own fixture.

`refresh` validates the complete mapping source inventory and records
`ontology_alignment` queries for the shared OBDA mappings plus the
`mrp_time_phased` REQUIREMENT query. `register` adds an existing, validated
mapping to another module; it does not accept or run arbitrary SQL. Queries from
other codebase modules are not discovered automatically.

An identifier is a URI containing the module, catalog, schema, table and SHA-256
of the exact checked-in source SQL. The same module/dataset/query gets the same
identifier; a change to any component gets a different one. These identifiers
are not autonumbered graph IDs. On refresh, previous query versions remain
available by ID with `active: false`. Source SQL is schema metadata, not query
results. Never put credentials or ERP rows in mappings or this local store.

Each refresh records fingerprints of the DDL, OBDA, ontology, external-model
declarations, alignment code and captured topology. Later reads reject changed source
artifacts until another refresh. The stored topology is a point-in-time
snapshot; changes to the DuckDB database itself require an explicit refresh.
No automatic refresh is provided.

## Prepared SQL and SPARQL

The pilot's prepared work-order SQL and corresponding SPARQL templates can
be registered against a module and the active `M_Requirement` dataset:

```sh
python kb/ontology_pipeline/prepared_queries.py register-requirement --module mrp_time_phased
python kb/ontology_pipeline/prepared_queries.py get 'PREPARED_QUERY_ID_FROM_REGISTRATION'
```

The prepared-query ID incorporates the module, dataset-query ID, exact SQL
and SPARQL template hashes, ontology hash, and OBDA hash. Binding different
values does **not** change that ID. A changed template or ontology requires a
new registration; stale references fail rather than returning a different
query under an old ID. The prepared-query registry stores hashes and
references, not copies of these templates. The existing dataset-query registry
still retains OBDA source SQL for version history.

The SQL uses five positional `?` parameters; the returned `parameters` list
defines their order. SQLGlot checks these placeholders without executing the
query; SQLMesh interprets T-SQL `@name` as a macro, so the template uses
DB-API qmark bindings instead. The SPARQL uses the same named variables as external bindings:
bind them safely when executing it (for example RDFLib `initBindings` or
properly serialized SPARQL `VALUES`), never by raw string interpolation.
These templates are checked for syntax and mapping/ontology terms, not proven
equivalent for all data. The previous synthetic SQL Server/Ontop parity check
tested the separate literal-based pair, not this parameterized pair.

The separate, part-specific 60-day source-evidence pair is registered with:

```sh
python kb/ontology_pipeline/prepared_queries.py register-time-phased --module mrp_time_phased
python kb/ontology_pipeline/prepared_queries.py get 'PREPARED_QUERY_ID_FROM_REGISTRATION'
```

MCP clients may call `register_prepared_time_phased` and then
`bind_prepared_time_phased` with that ID, a `part_id`, and a `start_date` in
`YYYY-MM-DD` form. The latter validates inputs and returns ordered SQL
parameters and typed SPARQL bindings, without running either query or storing
the values. It derives the exclusive end as start plus 60 calendar days;
an omitted or null end uses that value, and an explicitly supplied end must
match it. A missing or null start is an error. The assumption is fixed in the
templates, not read from ERP lead-time fields. The SQLGlot AST and prepared
ID remain fixed across bindings, provided the module, active dataset and
template/ontology/OBDA fingerprints are unchanged. The ID hashes exact
template bytes, not a normalized AST, so even formatting changes can change it.

The [source query guide](../../ontology/erp/ontop-ontology-poc/mrp_time_phased/QUERY_GUIDE.md)
describes the horizon, result limitations and portability checks. This pair
is not the calculated time-phased planning dataset. The registry does not
infer intent from language or execute queries.

## Structural graph

An isolated, authenticated local ArangoDB database named `erp_topology`
stores tables and columns as vertices, containment and foreign keys as edges,
and each composite FK's ordered column pairs as separate edges. It captures
structural meaning through catalog names, types, nullability, containment and
declared relationships. It is not itself an ontology and contains no SQL text,
query results, ERP rows or inferred planning semantics. Its deterministic keys derive from the natural
metadata identities and a snapshot fingerprint, not autonumbering. A new
snapshot becomes current only after all documents are written and counts
verified; older snapshots remain in the database.

For the local service provisioned in this checkout, the password and URL files
are owner-only and Git-ignored. Its database-scoped writer cannot access
ArangoDB's system database; Docker administrators can still inspect the
container. The container uses a persistent Docker volume and publishes a
fixed port only to loopback. From the repository root:

```sh
export ERP_GRAPH_URL="$(cat kb/ontology_pipeline/state/arangodb-url)"
export ERP_GRAPH_PASSWORD_FILE="$PWD/kb/ontology_pipeline/state/arangodb-writer-password"
python kb/ontology_pipeline/structural_graph.py publish \
  --metadata-db "$PWD/kb/ontology_pipeline/state/erp_topology.duckdb"
python kb/ontology_pipeline/structural_graph.py neighbors --schema dbo --table REQUIREMENT
```

The command above publishes the retained synthetic snapshot. To use
`Utilities/SQLMesh/db.db` instead, first materialize its topology development
views. Neighbor results show inbound/outbound table constraints and report
when the limit truncates them. Publishing is explicit and idempotent for a
given snapshot.

In another checkout, provision a separate local ArangoDB with a persistent
volume, authentication and a loopback-only HTTP port. Create the
`erp_topology` database and an `erp_topology_writer` user with read/write
access only to that database. Set `ERP_GRAPH_URL` to the loopback URL and
`ERP_GRAPH_PASSWORD_FILE` to an absolute, owner-only password file; the
publisher creates its own named graph and collections. It rejects remote URLs
and refuses to adopt pre-existing collections when the named graph is absent.
The metadata and graph files remain trusted local inputs, not an authenticated
representation of a real ERP source.

## Work-order ontology mosaic

[The work-order ontology](../../ontology/erp/schema/work-order-mosaic.ttl)
adds user-supplied domain semantics separately from the structural layer:

- The existing `erp:WorkOrder` is the broad OBDA class for rows of
  `dbo.WORK_ORDER`; it includes both discriminator values.
- `mosaic:EngineeringMaster` is an `erp:WorkOrder` with
  `erp:workOrder_type = "M"`. `mosaic:WorkOrder` is an `erp:WorkOrder`
  with type `"W"`. The two domain classes are disjoint. Other type values
  have no classification defined here.
- For an engineering master **only**, the documented semantic join compares
  `WORK_ORDER.BASE_ID` to `PART.ID`. It is stored as a conditional join rule,
  not an OWL-inferred object relationship or a catalog foreign key. The catalog
  FK `FKEY0093` instead links `WORK_ORDER.PART_ID` to `PART.ID`; it is a
  distinct relationship. Do not infer the base-ID join for type `W`.
- The synthetic catalog describes `WORK_ORDER.BASE_ID` as `NVARCHAR(30)` for
  the entire table, including both `M` and `W` rows. It does not establish
  domain meaning for a `W` base ID.

With the structural graph environment variables set as above, publish and
inspect the separate mosaic graph:

```sh
python kb/ontology_pipeline/ontology_mosaic.py publish
python kb/ontology_pipeline/ontology_mosaic.py classify M
python kb/ontology_pipeline/ontology_mosaic.py classify W
```

`erp_mosaic` stores canonical RDF terms and triples plus five validated links
from the shared OBDA classes and properties to the current structural table
and column vertices. It neither changes the `erp_schema` graph nor stores SQL
or ERP rows. Publication validates the checked-in mapping and activates a
snapshot only after its documents are written and counted. Re-publish if the
structural snapshot, OBDA mapping, or mosaic changes; stale classification
requests fail explicitly.

The class definitions use OWL `hasValue` restrictions and can be evaluated by
an OWL reasoner, such as the installed `owlrl` package. ArangoDB does not run
OWL inference: `classify` and the librarian tool look up the ontology's
validated discriminator annotations, not actual ERP rows. Neither
classification nor the join-rule metadata proves real ERP parity, executes
the join, materializes part relationships, or resolves an MRP request. SQL
collation and `NCHAR` padding behavior must be checked when comparing these
RDF discriminator values or implementing the join against a real source.

### Action governance

The mosaic also defines action classes and SHACL shapes for the supplied
engineering-master distinction:

| Action | `M`: engineering master | `W`: work order |
| --- | --- | --- |
| `LaborTicketAction` | Prohibited | No release-status rule modeled |
| `IssueMaterialAction` | Requires base order quantity exactly 1 | No quantity rule modeled |

`base_order_quantity` is the order/template quantity, **not** the amount of an
individual BOM component. A unitized master can specify component quantities
other than one. The work-order material check does not verify component
quantities, lot scaling, inventory, prototype eligibility, or whether an
actual issue is authorized. No work-order lifecycle or `STATUS` rules are
modeled. Scheduling actions are outside this pass.
These rules reflect the supplied
domain guidance and remain subject to source-system/SME validation.

The librarian's `validate_work_order_action` tool accepts `action`,
`discriminator`, and optional `base_order_quantity` (decimal number or string).
For example:

```json
{"action": "IssueMaterialAction", "discriminator": "M", "base_order_quantity": "1"}
```

The tool constructs a transient graph, performs OWL-RL inference, and validates
it with SHACL; it returns `conforms`, the inferred `target_class`, and
`violations`. Missing quantities fail the applicable shapes;
unknown actions, discriminator values, and invalid numbers are errors. No
business data is fetched or persisted. A conforming result means only that
the modeled constraints passed; it is **not** authorization to post a
transaction or proof that all business rules were checked. Direct SHACL
consumers must provide the action and order types and run OWL-RL inference
before validation; the general shapes reject contradictory classifications
and missing or ambiguous targets. After changing the mosaic file, re-publish
it using the command above to refresh the separately stored graph.

## Librarian MCP

Run the local stdio server with the same environment and dependencies:

```sh
export ERP_TOPOLOGY_METADATA_DB=/absolute/path/to/Utilities/SQLMesh/db.db
export ERP_GRAPH_URL="$(cat kb/ontology_pipeline/state/arangodb-url)"
export ERP_GRAPH_PASSWORD_FILE="$PWD/kb/ontology_pipeline/state/arangodb-writer-password"
python kb/ontology_pipeline/librarian_mcp.py
```

Configure an MCP client to launch that command as a **local stdio server**;
the environment variable is an operator-selected trusted database path and is
required for refresh. The tools are `refresh_ontology_knowledge`,
`list_dataset_queries`, `get_dataset_query`, `register_dataset_query` and
`get_requirement_alignment`, plus `register_prepared_requirement`,
`get_prepared_query`, `get_structural_neighbors`, and
`classify_work_order_type`, and `validate_work_order_action`. Listing is paginated,
with a maximum of 100 records per request. The server exposes no general SQL
execution tool.

The REQUIREMENT evidence identifies all projected literal mappings, the
seven-column subject template and ordered foreign-key pairs. It does not
equate source fields with calculated MRP demand or fulfillment. The subordinate
work-order FK is not a parent-work-order relationship. The catalog retains
`ntext`, while SQLMesh normalizes two such external columns to `VARCHAR(MAX)`;
the difference is reported for review. Unmapped tables are expected diagnostics,
not inferred ontology mappings.

This metadata crosswalk is not native SQLMesh lineage between Ontop and the
external models, live ERP parity, Ontop validation of every RDF property, a
business-rule approval, or an MRP planning run.
