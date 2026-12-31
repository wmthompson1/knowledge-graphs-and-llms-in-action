# Corpus Semantic Compiler Integration Boundary Assessment 2051

**Status: repository assessment and proposed design.** The Knowledge Loop
and standalone OWL validator are implemented separately. The proposed
handoff is a versioned bundle of unchanged ontology files and a local import
catalog, accompanied by provenance and approval references. It is not a
database export, an MCP call, or a signal to publish. This assessment does not
implement the handoff, change ontology sources, or authorize Windows deployment.

## 1. Existing interfaces and input candidates

| Interface today | What crosses the boundary | Suitability for standalone OWL validation |
| --- | --- | --- |
| [Knowledge Loop refresh](../../../kb/ontology_pipeline/knowledge_loop.py) | Reads the generated [ERP schema ontology](../../../ontology/erp/schema/erp-schema.ttl) and [Ontop mapping](../../../ontology/erp/schema/erp-obda.obda) alongside synthetic SQLMesh catalog metadata and checked-in DDL. Writes mapping evidence, dataset-query IDs, source hashes and a topology fingerprint to SQLite; returns counts, summary and topology fingerprint. Does not write ontology files. | The original generated Turtle is a candidate for a **separate ERP schema validation unit**, not an output of refresh. It needs a manifest, local catalog and preservation coverage for its constructs (for example `rdfs:domain`, which the current inventory does not handle). OBDA, DDL and refresh evidence are provenance or inputs to separate mapping checks, not OWL payloads. |
| [Prepared-query registry](../../../kb/ontology_pipeline/prepared_queries.py) | Checks selected SQL/SPARQL templates against the generated ontology and mapping. Records query IDs, artifact paths and fingerprints; returns templates or bindings without executing them. | Keep these identifiers and hashes as evidence of the mapping/query contract. Neither query text nor bindings are an ontology document or proof of mapping parity. |
| [Structural graph publication](../../../kb/ontology_pipeline/structural_graph.py) | Publishes table/column metadata and ordered declared foreign-key edges to ArangoDB; records a snapshot ID and DDL hash. | A structural snapshot identifies the synthetic catalog context. It is not a domain OWL import or a source for reconstructing ontology axioms. |
| [Mosaic publication and inspection](../../../kb/ontology_pipeline/ontology_mosaic.py) | Reads the authored [work-order mosaic](../../../ontology/erp/schema/work-order-mosaic.ttl), validates links through OBDA to an existing structural snapshot, and writes RDF terms, triples and structural links to a separate graph. The current snapshot record binds the structural snapshot to mosaic and OBDA hashes. Classification reads annotations; action checks use transient RDF, OWL-RL and SHACL. | The authored Turtle is a candidate for a **separate mosaic validation unit**. It is not ready for the current preservation inventory: its OWL expressions include `owl:hasValue`, and it also contains SHACL statements. Decide explicitly whether to support the mixed document or validate a separately specified OWL representation with its own lineage and coverage. Do not silently drop shapes, add imports, or reconstruct the source from graph documents. Classification and SHACL results remain separate evidence. |
| [Librarian MCP](../../../kb/ontology_pipeline/LIBRARIAN_GUIDE.md) | Exposes scoped refresh, registry, structural lookup, classification, and action validation. | It does not create an ontology bundle, invoke the standalone validator, or approve its report. |
| [Manufacturing baseline](../../../kb/ontology_pipeline/manufacturing-validation-manifest.json) and [projection generator](../../../kb/ontology_pipeline/evaluate_reasoning_projection.py) | The checked-in manifest describes the manufacturing, quality and finance closure. The separate generator writes projected Turtle, a local catalog and transformation evidence; the operator supplies a separate projection manifest and the canonical source for independent lineage checks. | These are the existing validator inputs. Neither is produced by the Knowledge Loop. The current [lineage checker](../../../kb/ontology_pipeline/projection_lineage.py) implements the pinned manufacturing date-omission recipe, not a generic projection mechanism for ERP schema or mosaic artifacts. |

[`canonical_validation.py`](../../../kb/ontology_pipeline/canonical_validation.py)
currently accepts a strict manifest containing `scope`, an entrypoint ontology
IRI, a catalog filename and hash, and an ontology IRI, filename and hash for
each document. It reads a flat directory of local Turtle files and requires
exact catalog mappings for the complete reachable closure. It inventories the
source and verifies preservation in the loaded OWLAPI model before accepting
profile or logic results. Packaging a candidate is therefore not evidence
that it can pass the current supported-construct inventory or the DL profile.
The [Corpus Architecture Policy](Corpus-Architecture-Policy.md) keeps ERP
structure, domain semantics, and mapping evidence separate; the handoff must
preserve that separation.

## 2. What the handoff still needs

| Concern | What exists | Missing mechanism |
| --- | --- | --- |
| Artifact identity | Query IDs identify particular SQL or template versions; snapshot IDs identify graph or topology state; manifest hashes identify exact files. | A common, versioned **validation unit ID and revision** that bind scope, entrypoint, optional ontology version IRIs, catalog and exact closure bytes. The ontology IRI alone does not identify a revision, and a query or graph snapshot ID cannot stand in for one. Define deterministic identity serialization and keep host paths and run IDs out of the bundle identity. |
| Provenance | Local fingerprints detect drift. The manufacturing projection checker independently compares source, recipe, candidate evidence and the observer snapshot. The validation report records tools and inventories. | A durable record linking an exact bundle to repository revision and source paths, artifact role (authored/generated/projected), generator or recipe version and parameters where applicable, and relevant DDL, OBDA and topology references. Bind each report to the same bundle and toolchain. A self-reported generator hash is not proof of execution; if that claim is required, use a record from an approved build runner. Keep canonical and projection identities distinct and disclose omitted axioms. |
| Approval | Framework 1041 records scoped POC decisions; the standalone runner cannot authenticate release or projection authorization. A local `current` graph pointer means snapshot activation, not approval. | A protected approval record, independently verified against an authorized reviewer identity, binding the exact bundle revision, validation report, permitted scope and decision. For projections it must also bind the exact canonical baseline, recipe and allowed losses. Keep technical, domain/SME, security and release decisions separate where applicable. Missing, stale or mismatched approval must not become authorization; caller-supplied scope labels and hashes are not approvals. |

## 3. Current execution constraints

- The Python runner requires Linux `unshare` on `PATH` and host support for
  `--user --map-root-user --net`. It wraps Java version detection, observer
  compilation and observer execution in those namespaces to deny network
  access. If that isolation cannot run, the POC does not retry online.
- The runtime classpath is built as `work:robot`, which assumes the Unix
  `:` separator. Java, ROBOT 1.9.11 and ECJ 3.40.0 are supplied as local
  files; the JAR hashes are pinned. ECJ compiles the observer with `-17`;
  the recorded backend used Java 17. Python uses RDFLib, and the observer
  uses OWLAPI/HermiT from the ROBOT distribution, not the ROBOT CLI.
- The runner stages a local temporary snapshot, checks exact inputs and
  catalog resolution, rechecks hashes after observation, and captures
  subprocess timeouts, exit status and diagnostics. These requirements
  carry over to Windows; they are not substitutes for network isolation.
  The current POC assumes a trusted local host and filesystem.
- If Knowledge Loop services are later moved too, SQLite state creation
  uses POSIX-style owner-only modes and optional `O_NOFOLLOW`; the graph
  client checks owner-only password-file mode bits. These are separate
  portability concerns. Windows needs explicit ACL and link/reparse-point
  handling, not a claim that the Unix mode checks are equivalent.

## 4. Proposed Windows-compatible boundary

**A file-based, read-only validation handoff.** Keep the Knowledge Loop,
SQLite, ArangoDB, Ontop and ERP connections outside the validator process.
Use the existing repository components as the source; the intended Windows
production integration and its operating owner are not approved or selected
here.

1. **Stage a named validation unit.** Select exact Turtle source bytes for one
   closure and create the local XML catalog and strict validator manifest.
   Keep a separate versioned provenance envelope with the bundle identity,
   source revision and supporting evidence references; do not extend the
   existing strict manifest by adding fields. Protect the staged files, forbid
   uncontrolled paths and imports, and reject link/reparse-point escapes and
   case-insensitive name collisions. Use file hashes to detect line-ending
   conversion rather than accepting changed bytes under an old identity.
   In this checkout, all four manufacturing manifest inputs have LF in the
   Git index and CRLF in the working tree; the working copies do not match
   the pinned hashes. Stage exact bytes from the selected source revision
   rather than silently normalizing files or rewriting the baseline manifest.
2. **Invoke an isolated backend.** PowerShell calls Python with explicit
   arguments, paths and a checked exit code; Python launches pinned Java
   tooling without shell interpolation. A native Windows backend must use
   the platform classpath separator, correct local file URIs and a separately
   approved isolation mechanism that denies network egress for the entire
   Java process tree. Verify isolation before execution and fail closed if
   unavailable. An approved isolated Linux worker is an alternative during
   evaluation, not evidence that the runner works natively on Windows.
3. **Return evidence, not activation.** Retain the validator's scoped JSON
   report and process exit status without rewriting them. Store a separate
   invocation record for failures that prevented the validator from producing
   a report. Key evidence to the exact bundle and run; use restricted storage,
   keep credentials and ERP rows out of staging and logs, and retain reports
   according to the agreed evidence policy. A later, separately approved
   publisher would verify report and approval references and recheck candidate
   bytes before any activation. A failed, missing or inconclusive result must
   leave the previous active snapshot unchanged. Until approval, run only in
   evaluation mode; stopping the pilot requires no change to publication.

### Acceptance evidence before adopting the boundary

| Proposed step | Observable acceptance evidence | Review needed |
| --- | --- | --- |
| Define bundle contract before connecting producers | Unchanged bytes produce the same identity across hosts; changed file, catalog, closure or role cannot reuse an old identity. Traces reach the exact source revision and keep query/snapshot references distinct. | Corpus architecture and affected ontology owners. |
| Compare isolated Windows runs against the Linux baseline | Same pinned fixtures and normalized gate outcomes, including the canonical and projection rows below. Exercise paths with spaces, missing or remote imports, demonstrated egress denial, unavailable isolation/tools, changed inputs, profile violations, inconsistency, unsatisfiable named classes and timeout. Compare statuses and input evidence, not byte-identical reports containing host paths. | Validation steward and Windows/security operations; assignments and isolation choice remain open. |
| Consider publication only after both steps | Missing, stale or wrong-scope evidence cannot activate a candidate. Technical results, SME approval and release authorization are independently traceable; negative cases leave the previously active snapshot intact. | Architecture, affected SMEs, security/operations and release authority. Production deployment, live ERP access and parity are outside this assessment. |

## 5. Preserved validation baseline

The [recorded Framework 1041 runs](<Corpus-Framework 1041 - ROBOT for the Corpus Semantic Compiler (md).md#2026-12-27--independent-projection-lineage-poc>)
are the evidence for these statuses, not new executions:

| Scope | G1 Integrity | G2 Imports | G3 Preservation | G4 OWL 2 DL | G5 HermiT | Overall |
| --- | --- | --- | --- | --- | --- | --- |
| Canonical manufacturing closure | `PASS` | `PASS` | `PASS` | `FAIL` (nine `xsd:date` ranges) | `NOT_RUN` | `BLOCKED` (exit 1) |
| Independently checked manufacturing projection | `PASS` | `PASS` | `PASS` | `PASS` | `PASS` | `BLOCKED` (exit 1) |

For the recorded projection, the technical lineage checks passed but lineage
approval was `BLOCKED`: the runner did not authenticate approval of the
exact baseline and recipe. The projection omits nine canonical range axioms;
its logical result applies only to that projection. It does not clear
canonical G4, imply that canonical G5 ran, or authorize publication. Nothing
in the proposed boundary changes those outcomes.