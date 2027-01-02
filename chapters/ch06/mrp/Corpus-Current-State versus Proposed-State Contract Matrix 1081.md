# Corpus Current-State versus Proposed-State Contract Matrix 1081

**Status:** Evidence-based current-state inventory and proposed architectural
discussion; not an approved specification or authorization to implement.
The [module identity and manifest contract](./Corpus-Module-Identity-and-Manifest-Contract.md)
is a prior draft, not an implemented or approved contract. This matrix is
intended to precede further specification work and to identify decisions
requiring review.

**Review scope:** Static inspection of the checked-in local ontology pipeline,
SQLMesh alignment, selected generated ERP artifacts, pilot SQL/SPARQL, and
tests. Implementation means code exists, not that a graph was published or a
test or live ERP integration was run for this review. The catalog described
here is synthetic; it does not establish live-source parity.

## Contract matrix

| Concern | Current state and evidence | Gap or proposed state requiring review |
| --- | --- | --- |
| Dataset-query identity | A version-specific ID combines module, catalog, schema, table, and a hash of the exact OBDA source SQL. The registry stores the SQL and mapping ID. See [dataset-query identifier](../../../kb/ontology_pipeline/knowledge_loop.py#L30) and [registry schema](../../../kb/ontology_pipeline/knowledge_loop.py#L95). | Preserve its existing generation, meaning, and callers. It identifies a module-scoped dataset query, not a persistent module or ERP row. |
| Prepared-query identity | A separate ID combines a module, dataset-query ID, and hashes of exact SQL/SPARQL templates, generated ERP ontology, and OBDA mapping. See [prepared-query identifier](../../../kb/ontology_pipeline/prepared_queries.py#L107). | Preserve this contract; do not identify a query version with a module identity. Parameter values are not inputs to the ID. |
| Logical module identity | Existing query records carry a validated `module` string; registration uses it as a scope. No separate persistent module-identity registry or continuity rules are established by these code paths. | Define module boundaries, namespace ownership, source identity, continuity, aliases, splits and merges, and authority before adoption. |
| SQLGlot AST | The alignment parses selected OBDA source SQL and derives a table and projections; the prepared-query code parses selected T-SQL templates and checks their shape, bindings, and mapped columns. See [source parser](../../../Utilities/SQLMesh/erp_topology/solder_alignment.py#L147) and [prepared checks](../../../kb/ontology_pipeline/prepared_queries.py#L50). | AST evidence is proposed as an input to module identification and manifest construction. A persisted canonical AST, AST fingerprint and its versioned algorithm are not established in these registry paths. Hashing source text is not hashing the AST. |
| Structural graph | The local ArangoDB publisher creates snapshot-scoped table and column vertices, containment edges, declared foreign-key edges, and ordered FK column-pair edges. It excludes SQL text and ERP rows. See [structural graph](../../../kb/ontology_pipeline/structural_graph.py#L35). | SQL-module vertices and AST-derived module-dependency edges are not produced by this publisher. Their representation and evidence rules require review. |
| Ontology Mosaic | A separate [work-order ontology](../../../ontology/erp/schema/work-order-mosaic.ttl) defines discriminator classes and conditional join metadata. Its publisher stores RDF terms and triples and records its structural snapshot, ontology hash, and OBDA hash. See [mosaic publication](../../../kb/ontology_pipeline/ontology_mosaic.py#L230). | Broader semantic scope, module-to-concept links, review authority, and how semantic context contributes to a module manifest are proposed, not general capabilities of this pilot. |
| Existing cross-layer links | The mosaic publisher checks selected `M_WorkOrder` and `M_Part` OBDA targets and adds `maps_to_structure` edges from ontology terms to specific structural table/column vertices. See [mapping links](../../../kb/ontology_pipeline/ontology_mosaic.py#L131) and [graph edges](../../../kb/ontology_pipeline/ontology_mosaic.py#L194). | These are selected ontology-to-structure links, not module-to-mosaic or query-to-mosaic identity links and not a general claim-level evidence chain. A reviewed cross-layer correspondence model is proposed. |
| Manifest | The selected query registries and mosaic state hold useful hashes, identifiers, and references, but they do not form a general versioned module manifest. Other repository manifests serve distinct purposes and are not evidence of this proposed contract. | A manifest connecting a persistent module, query versions, structural and semantic evidence, provenance, and validation results requires explicit architectural review. |
| Validation and approval | Registry reads check source fingerprints; selected SQL/SPARQL checks and graph publication consistency checks exist. The mosaic also has narrowly scoped ontology/action validation. See [registry freshness](../../../kb/ontology_pipeline/knowledge_loop.py#L115), [prepared checks](../../../kb/ontology_pipeline/prepared_queries.py#L50), and [mosaic validation](../../../kb/ontology_pipeline/ontology_mosaic.py#L29). | Formal manifest-wide cross-layer gates, approval authority, review status, stale-evidence handling, and publication enforcement are proposed. A technical pass is not SME approval or live ERP parity. |
| Ontop | Generated OBDA mappings connect relational structures and ontology targets; selected SQL/SPARQL examples support a pilot query comparison. See [ERP ontology guide](../../../ontology/erp/README.md) and [pilot query pair](../../../ontology/erp/ontop-ontology-poc/mrp_time_phased/requirements.sql). | Ontop is a query/integration mechanism, not the authority generating module identity or defining the Ontology Mosaic. |

## Existing registry fields and identity algorithms

These are implementation details of the current local registry, not a proposed
replacement schema. Both tables use `id` as their primary key in the local
SQLite database.

| Record | Stored fields | Scope and behavior |
| --- | --- | --- |
| `dataset_queries` | `id`, `module`, `catalog`, `schema_name`, `table_name`, `mapping_id`, `source_sql`, `active` | Refresh marks prior rows inactive and reactivates or adds current versions. List returns active records; lookup can return inactive history after freshness and integrity checks. Source SQL is retained. [Code](../../../kb/ontology_pipeline/knowledge_loop.py#L95), [refresh](../../../kb/ontology_pipeline/knowledge_loop.py#L124), [lookup](../../../kb/ontology_pipeline/knowledge_loop.py#L192). |
| `prepared_queries` | `id`, `module`, `dataset_query_id`, `sql_sha256`, `sparql_sha256`, `ontology_sha256`, `obda_sha256` | Created on registration for the selected pilot template pairs. Template text is not stored in this table. Lookup returns paths, text, parameters, mapping and ontology references after checking current files and the active matching dataset; stale or unavailable templates fail rather than resolve to a different version. [Code](../../../kb/ontology_pipeline/prepared_queries.py#L213). |
| `meta` | Key/value records including `obda_sha256`, `ontology_sha256`, `external_models_sha256`, `ddl_sha256`, `alignment_sha256`, `topology_sha256`, `requirement_evidence`, `summary`, `diagnostics` | Refresh-level metadata, not fields repeated on each query. The freshness check compares the first five source fingerprints to current files; it is not an automatic live-catalog refresh. [Code](../../../kb/ontology_pipeline/knowledge_loop.py#L115). |

The existing dataset-query ID is
`urn:kgla:dataset-query:v1:<module>:<catalog>:<schema>:<table>:sha256:<digest>`.
Each component is URL-quoted by the implementation; `<digest>` is SHA-256 of
the UTF-8 encoded source SQL string. Module must match the implementation's
short ASCII identifier rule. The mapping ID and ontology hash are not inputs
to this ID. See [implementation](../../../kb/ontology_pipeline/knowledge_loop.py#L27).

The prepared-query ID is
`urn:kgla:prepared-query:v1:<module>:sha256:<digest>`. The digest is SHA-256
of UTF-8 compact JSON for the ordered list `[module, dataset_query_id,
sql_sha256, sparql_sha256, ontology_sha256, obda_sha256]`, with
`ensure_ascii=False`. The SQL and SPARQL hashes are of the exact template file
bytes. Bind values do not change the identifier. A change to a relevant input
changes the computed ID; whitespace changes in the template bytes can matter
even where parsed SQL is unchanged. See [implementation](../../../kb/ontology_pipeline/prepared_queries.py#L102)
and [identity tests](../../../kb/ontology_pipeline/test_prepared_queries.py#L93).

Neither algorithm hashes a serialized SQLGlot AST or incorporates the
work-order mosaic fingerprint. Existing IDs remain authoritative **within
their present scopes and lookup rules**. In particular, retaining an old
prepared-query database row does not guarantee its lookup after its source
files or required active dataset change.

## SQL predicates, parameters, and identity

SQLGlot can represent expressions, operators, predicates, placeholders,
literal values, table and column references, and joins present in parsed SQL.
That is distinct from what a particular registry hashes or supports:

| Input or operation | Verified behavior and identity impact |
| --- | --- |
| Dataset-query source | The alignment parser accepts a restricted, schema-qualified single-table `SELECT` with simple projections. It rejects `WHERE`, joins, and other unsupported clauses in these OBDA source queries. Its returned `Source` contains schema, table, and projections, not a persisted AST. The identifier hashes the stored source SQL string, not an AST. [Parser](../../../Utilities/SQLMesh/erp_topology/solder_alignment.py#L147). |
| Five-key prepared SQL | SQLGlot parses the [template](../../../ontology/erp/ontop-ontology-poc/mrp_time_phased/requirements_parameterized.sql), after the validator removes the trailing `FOR JSON` clause for parsing only. The AST check requires five ordered equality predicates and five unnamed positional placeholders. The hash uses the **entire original template file bytes**, including that trailing clause, comments and formatting. [Validator](../../../kb/ontology_pipeline/prepared_queries.py#L50). |
| Time-phased prepared SQL | The [template](../../../ontology/erp/ontop-ontology-poc/mrp_time_phased/requirements_60day.sql) includes a `WHERE` predicate, joins, and two cast positional placeholders in a parameters CTE. The validator checks selected AST structure, parameter bindings, source tables and columns; it does not claim a complete semantic validation of every predicate or join. The complete SQL template bytes are hashed. [Validator](../../../kb/ontology_pipeline/prepared_queries.py#L114). |
| Parameter names and types | SQL placeholder markers, comments, casts, and any names or types written into the SQL template are included as file bytes. SPARQL variable names and type-related text in the SPARQL template are likewise included in its file-byte hash. Python parameter lists or runtime binding types are not separately listed in the ID formula. [Identifier](../../../kb/ontology_pipeline/prepared_queries.py#L107), [binding code](../../../kb/ontology_pipeline/prepared_queries.py#L181). |
| Runtime bound values | Binding values are supplied separately and do not alter the prepared-query ID. They are not represented as concrete values in the parsed template AST. The binding operation returns values without incorporating them into the identifier. [Binding code](../../../kb/ontology_pipeline/prepared_queries.py#L281), [fixture test](../../../kb/ontology_pipeline/test_prepared_queries.py#L93). |
| SQL literals | Literal text already present in a prepared template is part of the hashed file bytes. This is different from a value supplied later as a binding; the selected dataset-query parser does not accept arbitrary filtered source SQL. |

Thus predicates, placeholders, comments, and literal text in a prepared
template can affect its ID **through exact file bytes**, not through an
AST-derived canonical fingerprint. A syntactically valid text change may
still be rejected by the current validator. The implementation uses no AST
normalization for query IDs; equivalent SQL with different bytes can receive a
different ID. Do not equate an AST's ability to represent a value with that
value being included in an existing hash.

## Proposed semantic-layer fingerprint contract

This section is a design proposal only. The structural graph and the Ontology
Mosaic are separate metadata layers; a future combined fingerprint would
identify a particular selected version of their combined state, not a
persistent logical module or an existing query identifier. The existing
mosaic snapshot already derives a key from the structural snapshot and
**file-byte** ontology and OBDA hashes. It is not a canonical semantic-layer
fingerprint or an approved general identity contract.

Conceptually, a future design could combine separately fingerprinted
structural and ontology representations with an explicit contract version.
Before adoption, architectural and security review must decide:

| Decision | Scope requiring approval |
| --- | --- |
| Algorithm and version | Hash algorithm, contract version, version transitions, and how the algorithm and version are identified. SHA-256 is verified for the existing registry and snapshots; no algorithm is selected here for the proposed contract. |
| Structural representation | Included graph snapshot, SQL/AST evidence and dependencies; canonicalization, SQL dialect, parser version and options, serialization, and encoding. |
| Ontology representation | Included mosaic artifacts, imports, graph scope, vocabulary and mappings; canonicalization, serialization and encoding. File-byte hashes and canonical RDF fingerprints must not be conflated. |
| Parameters and literals | Whether names, types, placeholders, literal text or runtime values are in scope; whether and how to represent excluded or unavailable evidence. Existing prepared IDs exclude bound values. |
| Combination | Unambiguous encoding and ordering of component fingerprints, scope identifiers, and contract version; treatment of missing or changed components and the resulting version lifecycle. |
| Governance | Provenance, authorized access, privacy review, reproducibility checks, reviewers, and compatibility with existing query identifiers. |

A content fingerprint is not encryption and does not provide
confidentiality. Before publishing manifests or fingerprints involving
literal or parameter values, require explicit privacy and security review;
do not assume hashing makes sensitive values safe to disclose.

## Evidence artifacts and missing relationships

| Evidence | What exists | What is not established by it |
| --- | --- | --- |
| SQLGlot-derived `Source` | In-memory schema, table, and projection pairs from a restricted, single-table OBDA `SELECT`; it is used for alignment. [Parser and type](../../../Utilities/SQLMesh/erp_topology/solder_alignment.py#L68). | A general dependency graph or stored, versioned AST artifact for arbitrary modules. |
| Prepared SQL AST | In-memory SQLGlot expression trees for two selected T-SQL template pairs, inspected for their respective structural checks. [Implementation](../../../kb/ontology_pipeline/prepared_queries.py#L50). | Proof of all SQL/SPARQL semantic equivalence, a normalized-AST hash, or a persistent module identifier. |
| Structural snapshot | Hash of canonicalized captured metadata and snapshot-scoped graph keys; current publication state records snapshot and DDL hash. [Implementation](../../../kb/ontology_pipeline/structural_graph.py#L35). | A query version or module identity; graph absence is not evidence that a SQL dependency does not exist. |
| Mosaic snapshot | Snapshot key derived from structural snapshot, mosaic ontology hash, and OBDA hash; published state retains these references. [Implementation](../../../kb/ontology_pipeline/ontology_mosaic.py#L160). | That a query or module is registered as participating in a business concept. |
| Source and mapping | [WORK_ORDER DDL](../../../ontology/erp/ddl/dbo.WORK_ORDER.sql), [generated ERP schema](../../../ontology/erp/schema/erp-schema.ttl), and [OBDA mapping](../../../ontology/erp/schema/erp-obda.obda) provide structural and mapping evidence. | Live installation parity or independently approved domain semantics. The mosaic's conditional `BASE_ID` comparison is not a declared FK. |
| SQL/SPARQL pair | The checked-in [SQL](../../../ontology/erp/ontop-ontology-poc/mrp_time_phased/requirements.sql) and [SPARQL](../../../ontology/erp/ontop-ontology-poc/mrp_time_phased/requirements.rq) use a work-order key to inspect requirements. | A general module manifest or proof of production SQL Server/Ontop equivalence. |

## Proposed additions and review decisions

All additions below require explicit architectural review before adoption;
none changes or replaces an existing identifier by itself.

1. Define a persistent logical module and its authoritative source identity,
   namespace, uniqueness and continuity rules. Decide how to handle renames,
   splits, merges, and unresolved identities.
2. Define relationships among a module, its existing dataset-query and
   prepared-query versions, structural observations, mosaic concepts, and
   evidence-backed correspondences. Specify how unknown or unsupported
   relationships are recorded.
3. Decide whether and how to persist AST evidence and fingerprint it,
   including SQL dialect, parser version, options and canonicalization.
   Preserve exact-source fingerprints separately.
4. Review the proposed module-manifest fields, storage, immutable revision
   strategy, provenance, validation results, access controls, and lifecycle.
5. Specify structural, semantic, and cross-layer validation scopes, freshness
   rules, reviewers, approval authority, and publication gates. Separate
   technical success from domain approval and synthetic results from
   authorized live-source validation.
6. Preserve current registry generation and lookup semantics. Any extension,
   migration, or compatibility change requires its own approved design and
   tests; a stable logical module must not be conflated with a query version.

SQLGlot AST and Ontology Mosaic evidence are intended to contribute jointly
to module identification and manifest construction, but the mechanism is not
implemented by the current registries. A changed semantic interpretation or
query version should not by itself be assumed to create a different logical
module; continuity rules remain a decision.