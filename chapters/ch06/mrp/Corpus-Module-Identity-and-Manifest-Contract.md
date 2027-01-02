# Corpus Module Identity and Manifest Contract

**Status:** Proposed specification for review. No new registry, identifier
algorithm, manifest format, validation gate, or approval workflow is claimed
to exist. This contract supplements the
[Corpus architecture policy](./Corpus-Architecture-Policy.md); it does not
authorize a migration or change existing identifiers.

## Purpose and boundaries

Connect an ERP SQL module's structural evidence to its semantic interpretation
without conflating them. SQLGlot's SQL AST and the Ontology Mosaic jointly
support identifying and describing a module: the AST supplies structural
evidence, while the mosaic supplies semantic context and correspondences.
Neither alone establishes authoritative business meaning.

- The **structural graph** describes source structures and dependencies.
- The **Ontology Mosaic** describes proposed or reviewed domain meaning.
- A **module identity** refers to a continuing logical module.
- A **module manifest** describes a specific version of that module and
  records the evidence connecting the two layers.
- **Ontop** is an integration and query mechanism. It does not create module
  identity or define the mosaic.

This specification concerns metadata, not ERP rows or transaction authority.
The source system remains authoritative for its own schema and data. A
structural join, a semantic correspondence, and a declared foreign key must
remain distinguishable.

## Existing evidence and limitations

The [local knowledge loop](../../../kb/ontology_pipeline/README.md#structural-graph)
publishes a structural graph of tables, columns, containment, and declared
foreign keys from a synthetic catalog. It does not currently store SQL text or
module dependency edges. The separate
[work-order mosaic](../../../ontology/erp/schema/work-order-mosaic.ttl)
expresses discriminator semantics and conditional join metadata, and its
publisher links selected terms to a structural snapshot via checked OBDA
mapping evidence. The conditional `BASE_ID` comparison is not a declared
foreign key or an automatically inferred relationship.

The existing dataset-query registry associates a module and source dataset
with content-derived query identifiers. Prepared-query identifiers incorporate
exact SQL and SPARQL template and selected artifact fingerprints; they do not
hash a normalized AST, and parameter values do not change them. SQLGlot checks
selected SQL; it does not establish semantic equivalence or execute it. See
the [knowledge-loop guide](../../../kb/ontology_pipeline/README.md#prepared-sql-and-sparql)
and [registry policy](./Corpus-Architecture-Policy.md#registry-and-validation-scope).
These query identifiers and the mosaic snapshot identifier are not an
implemented persistent module-identity scheme or the manifest proposed here.
The [current-state matrix](./Corpus-Current-State%20versus%20Proposed-State%20Contract%20Matrix%201081.md#sql-predicates-parameters-and-identity)
details how predicates and parameters relate to the existing byte-based IDs.

## Proposed identity model

An approved authority should assign each logical module a stable,
namespace-qualified identity based on an explicitly governed source identity.
Within that namespace, the same approved source identity must deterministically
resolve to the same module identity. Resolution must reject ambiguity rather
than silently merge modules. The namespace owner, source identity fields,
encoding, collision handling, and registry authority require approval; no
particular algorithm is prescribed here.

The AST and mosaic are evidence for establishing and reviewing the identity
and its interpretation, not mutable components of the persistent identity.
Changes in SQL, parser behavior, mappings, or semantic interpretation must
produce a new evidence-bound manifest version, not automatically a new
logical module identity. Different modules may have identical ASTs or share
ontology concepts, so neither matching ASTs nor matching concepts alone
proves identity. Executions, parameter bindings, datasets, query templates,
and individual ERP rows are not module identities.

Renames and source moves require an explicit continuity decision and
traceable aliases. Splits, merges, and retirements require reviewed lineage;
do not infer them from fingerprints. Until approved rules and evidence resolve
continuity, mark it unresolved rather than silently assigning an old identity
to a new module.

## Proposed manifest contract

The following is a logical contract, not an existing schema or a mandated
serialization. A manifest is immutable once published; a revision produces a
new version linked to its predecessor. Required fields below apply to a
candidate version; missing evidence is explicitly recorded, not filled with
invented values. Approval and production publication additionally require
the controls in the architecture policy.

| Field | Proposed requirement |
| --- | --- |
| Contract version | Identify the manifest contract version. |
| Module identity | Stable module ID, governed namespace, source identity, and any approved aliases or continuity lineage. |
| Manifest version | Version identifier, creation time, predecessor if applicable, and lifecycle state. A revision must identify its exact inputs. |
| SQL source | Resolvable authoritative source reference and revision or content fingerprint; identify source type and whether it is a fixture or live-source evidence. |
| Structural evidence | SQL dialect, SQLGlot version and parse outcome; reference to the AST-derived evidence and its fingerprint when available; structural graph reference and snapshot; dependencies and unresolved references with their evidence. |
| Semantic evidence | Mosaic reference and version or fingerprint; relevant ontology terms and versions, correspondence references and evidence, and their review status. Record an unavailable or unapproved reference as such. |
| Cross-layer lineage | Explicit links from semantic claims or correspondences to supporting structural observations, source artifacts, mapping IDs and versions where applicable, plus assumptions and evidence gaps. A mapping is not automatically business approval. |
| Validation | Separate structural and semantic outcomes, cross-layer checks, inputs, scope, tool versions, result references, discrepancies, and limitations; distinguish not run, pass, fail, and inconclusive. Record approvals separately from technical results. |
| Provenance and governance | Evidence references, responsible reviewers, review decisions and dates when available; lifecycle and access restrictions. Do not include secrets, unmasked personal data, or ERP rows. |

References must identify the specific artifact revision or snapshot, not
merely a mutable location. If a cited input changes or cannot be resolved,
the affected validation is stale or unavailable and cannot support approval.
One manifest may cite several structural or semantic artifacts; it must not
imply that every module has a single ontology term or executable mapping.

An AST fingerprint is proposed, not currently established by the registry.
Before comparing or reproducing it, approve a versioned fingerprint procedure
covering dialect, parser and version, parse options, AST serialization and
canonicalization, byte encoding, and digest algorithm. A fingerprint identifies
the chosen representation under that procedure; it does not prove SQL
equivalence. Retain the exact source fingerprint separately. A parser upgrade
may change AST evidence even if the source text is unchanged. Semantic and
structural fingerprints likewise identify specified artifacts and versions,
not the truth or approval of their contents.

## Proposed cross-layer validation

For each candidate manifest:

1. Resolve the module and its source under the approved identity rules; report
   conflicting identities and unresolved continuity.
2. Verify source revision, declared SQL dialect and parser outcome; compare
   referenced AST evidence and structural observations against the specified
   graph snapshot. Report missing graph coverage rather than assuming an edge
   exists.
3. Resolve the cited mosaic and ontology artifacts and review the specific
   correspondences against their stated source and domain evidence. Preserve
   unknown and proposed interpretations.
4. Trace each asserted cross-layer correspondence through its evidence.
   Record whether a relation is a declared foreign key, SQL join, conditional
   semantic rule, or other observation; do not convert one category into
   another. Review discrepancies and unsupported claims explicitly.
5. Record validation results independently from domain and publication
   approvals. Failed, stale, missing, or inconclusive evidence is not a pass
   or an approval. A fixture check does not establish live ERP parity.

Validation does not modify the ERP schema, infer missing business facts, or
authorize execution. The specific checks, required evidence, approval
authorities, and publication enforcement remain to be approved.

## Competency questions and acceptance examples

These are proposed questions, not claims that current graph queries can
answer them. Answers must cite the manifest version and relevant evidence,
identify the snapshot and validation scope, and return unresolved or
unsupported where evidence is missing.

| Question | Required evidence | Expected limitation |
| --- | --- | --- |
| Which SQL modules depend on an ERP table? | Module identities, SQL-derived dependency observations, source versions, and structural snapshot. | The current structural graph has no module dependency edges; a missing edge is not proof of no dependency. |
| Which modules participate in a business concept? | Reviewed module-to-concept correspondences and mosaic versions. | An AST or shared label alone does not establish business participation. |
| Which modules provide structural evidence for an ontology relationship? | Versioned correspondence, SQL/source observations, graph snapshot, and mapping evidence where applicable. | A join alone does not prove the semantic relationship; report unsupported claims. |

Acceptance should exercise repeated resolution, same SQL in different modules,
SQL and semantic changes under one continuing identity, parser-version
changes, missing/stale evidence, and unresolved rename, split, and merge
cases. Existing dataset and prepared-query IDs must remain resolvable under
their current rules. Synthetic fixtures and any authorized live-source checks
must be reported separately.

## Decisions required before implementation

- Define module boundaries, namespace ownership, source identity, deterministic
  encoding, uniqueness, collision handling, and continuity authority.
- Approve manifest serialization, storage, immutable versioning, reference
  resolution, aliases, split/merge lineage, and migration or coexistence with
  existing query IDs.
- Approve AST fingerprint procedure and semantic artifact fingerprint scope;
  define how parser changes and unparseable SQL are handled.
- Define correspondence evidence, review statuses, required validators,
  staleness rules, exception handling, and publication authority.
- Determine how SQL module dependencies enter the structural graph and how
  competency questions are evaluated; do not imply present graph coverage.
- Obtain source-system and SME review, and separately authorize any live-source
  access, security controls, retention, and production parity testing.
