# Corpus Semantic Compiler 2051

The Corpus semantic compiler is a set of tools for checking ontology and
mapping artifacts against explicit inputs. Agents can propose changes; the
tools check those changes and record evidence. A reviewer still decides
whether the change reflects source-system semantics and is ready to publish.
There is no single end-to-end compiler command or production release gate.

The implementation has two separate paths: a **local ERP knowledge loop** for
structural metadata, mapping evidence, and a work-order domain model; and a
**standalone OWL validation proof of concept (POC)** that uses the pinned
ROBOT distribution. Neither path invokes the other.

## Local ERP knowledge loop

| Stage | Inputs and checks | Result and boundary |
| --- | --- | --- |
| Refresh source evidence | Read the synthetic SQLMesh catalog from DuckDB and cross-check it against checked-in ERP DDL, the generated ontology, and Ontop OBDA mappings. | Store a fingerprinted topology snapshot and register module-scoped source query IDs in local SQLite. The IDs identify exact source SQL, not ERP rows or query results. Refresh is explicit; stale source references require another refresh. |
| Register prepared queries | Check the selected MRP SQL/SPARQL templates against the active dataset and mapping/ontology references. SQLGlot checks the SQL without running it. | Return stable IDs tied to exact template bytes and source fingerprints. The time-phased binder returns ordered SQL parameters and typed SPARQL bindings; it does not execute either query or establish their parity. |
| Publish structural metadata | Read the validated synthetic catalog metadata, including declared foreign keys and ordered composite-key components. | Publish an explicit snapshot to local ArangoDB. The graph describes tables and columns, not business data or domain relationships. |
| Publish and inspect the Ontology Mosaic | Check the work-order ontology and its links to the OBDA mapping and current structural snapshot. | Publish a separate RDF-backed mosaic snapshot. `classify` looks up validated discriminator annotations (`M` for engineering master, `W` for work order); it does not reason over ERP rows. The engineering-master `BASE_ID` join is conditional domain guidance, not the declared `PART_ID` foreign key. |
| Check a modeled action | Build a transient RDF graph, infer types with OWL-RL, and check the supplied action against SHACL shapes with pySHACL. | Return conformance and violations for the modeled rule only. A passing result does not authorize an ERP transaction. |

[Librarian MCP](../../../kb/ontology_pipeline/LIBRARIAN_GUIDE.md) exposes scoped
operations for refresh, query registration and lookup, structural neighbors,
classification, and action validation. It does not expose general SQL
execution or automatically publish snapshots. The catalog is synthetic; it
does not establish the topology or behavior of a live ERP installation.
See the [Corpus Architecture Policy](Corpus-Architecture-Policy.md) for the
separation between structural evidence and domain meaning.

## ROBOT-backed OWL validation POC

[`canonical_validation.py`](../../../kb/ontology_pipeline/canonical_validation.py)
reads a manifest and reports five gates on the selected input. The Java
observer uses **OWLAPI and HermiT from the pinned ROBOT 1.9.11 JAR**, not the
ROBOT CLI. RDFLib reads the source RDF; the observer examines the actual
loaded OWL model. Parsing Turtle alone does not establish that the loader
retained its axioms or that the ontology is consistent.

| Gate | What it checks |
| --- | --- |
| Input integrity | The ontology and catalog bytes match the supplied manifest fingerprints. A byte match does not authenticate approval. |
| Local imports | The expected import closure resolves through the local catalog. Missing or unexpected imports fail the check. |
| Preservation | Compare the supported source inventory against the loaded OWL axioms, annotations, version IRIs, and imports. Unsupported source constructs block the check rather than being silently dropped. This is not a general OWL parser proof. |
| Profile | Check the same loaded closure for OWL 2 DL conformance. |
| Logic | Use HermiT to check consistency and named-class satisfiability. A diagnostic result cannot override a failed prerequisite. |

Inspect both the individual gate statuses (`PASS`, `FAIL`, `BLOCKED`,
`NOT_RUN`) and `overall` in the JSON report. Exit `0` is reserved for a
passing run labeled `fixture`; that label is not independently authenticated.
Exit `1` is a non-passing validation result; exit `2` indicates a command-line
or input error before a validation report could be produced.

- **Canonical manufacturing input:** The checked-in manifest identifies the
  manufacturing entry point and local quality and finance modules. The recorded
  run passed integrity, imports, and preservation, but OWL 2 DL failed on nine
  `xsd:date` ranges. Logic was `NOT_RUN` and the overall result was `BLOCKED`.
  The manifest is an experimental fingerprint baseline, not a release record.
- **Reasoning projection:** The experiment writes a separate candidate outside
  the repository. By default it adds declarations where needed and omits the
  nine date-range axioms; `--declarations-only` retains the ranges. With
  `--projection-source`, a separate checker verifies the supported
  date-omission recipe against the canonical source and binds the checked
  snapshot to the observer. Without it, projection reasoning is diagnostic
  and lineage is blocked. Even when all five technical gates pass, the
  projection remains overall `BLOCKED`: the runner cannot authenticate
  approval of the exact source and recipe or prove which generator ran.
  The projection does not replace the canonical ontology or validate its date
  constraints.

See the [Framework 1041 ROBOT evaluation](<Corpus-Framework 1041 - ROBOT for the Corpus Semantic Compiler (md).md>)
for the decision record and detailed evidence. Approval to implement and
evaluate the POC is not approval to deploy it as a production gate or publish
an ontology.

## Source map and entry points

| Responsibility | Files under [`kb/ontology_pipeline`](../../../kb/ontology_pipeline) |
| --- | --- |
| Setup and operator walkthrough | [README.md](../../../kb/ontology_pipeline/README.md), [LIBRARIAN_GUIDE.md](../../../kb/ontology_pipeline/LIBRARIAN_GUIDE.md) |
| Catalog and query evidence | [knowledge_loop.py](../../../kb/ontology_pipeline/knowledge_loop.py), [prepared_queries.py](../../../kb/ontology_pipeline/prepared_queries.py) |
| Graph snapshots and work-order action checks | [structural_graph.py](../../../kb/ontology_pipeline/structural_graph.py), [ontology_mosaic.py](../../../kb/ontology_pipeline/ontology_mosaic.py) |
| Local MCP adapter | [librarian_mcp.py](../../../kb/ontology_pipeline/librarian_mcp.py) |
| OWL validation runner, observer, and fingerprint baseline | [canonical_validation.py](../../../kb/ontology_pipeline/canonical_validation.py), [CanonicalOwlObserver.java](../../../kb/ontology_pipeline/CanonicalOwlObserver.java), [manufacturing-validation-manifest.json](../../../kb/ontology_pipeline/manufacturing-validation-manifest.json) |
| Projection experiment and independent recipe check | [evaluate_reasoning_projection.py](../../../kb/ontology_pipeline/evaluate_reasoning_projection.py), [projection_lineage.py](../../../kb/ontology_pipeline/projection_lineage.py) |
| Regression tests | [test_canonical_validation.py](../../../kb/ontology_pipeline/test_canonical_validation.py), [test_knowledge_loop.py](../../../kb/ontology_pipeline/test_knowledge_loop.py), [test_ontology_mosaic.py](../../../kb/ontology_pipeline/test_ontology_mosaic.py), [test_prepared_queries.py](../../../kb/ontology_pipeline/test_prepared_queries.py), [test_structural_graph.py](../../../kb/ontology_pipeline/test_structural_graph.py) |

Run commands from the repository root. Start the knowledge loop with
[`refresh`](../../../kb/ontology_pipeline/README.md#build-and-inspect) after
materializing the synthetic SQLMesh metadata. Configure an authenticated
[local graph store](../../../kb/ontology_pipeline/README.md#structural-graph)
only if you need graph publication or lookup. For the standalone POC, follow
the [validation setup](../../../kb/ontology_pipeline/README.md#standalone-canonical-validation-poc):
Python/RDFLib, Java, Linux `unshare` with user and network namespaces, and
local copies of the pinned ROBOT 1.9.11 and ECJ 3.40.0 JARs are required.
The runner checks the JAR fingerprints and does not install them.
Backend-dependent fixtures are skipped without configured tool paths; a skip
is not a passing OWL gate.

