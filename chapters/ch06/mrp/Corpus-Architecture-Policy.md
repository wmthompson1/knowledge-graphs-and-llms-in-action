# Corpus Architecture Policy

Status: working policy and architectural baseline. The governance controls and
extensions identified as proposed below require approval; this document does
not claim they are implemented or enforced.

## Principles

Repository and source-system evidence comes first, architectural policy second,
and implementation third. Distinguish source evidence, synthetic fixtures,
domain guidance, inferred meaning, and unverified proposals.

- **P-01: Domain authority.** Favor domain-system semantics over generic
  manufacturing conventions. When Visual Manufacturing terminology conflicts
  with generic terminology, use Visual terminology unless an SME explicitly
  overrides it.
- **P-02: Resource semantics.** Resource is the primary execution capability
  concept.
- **P-03: Planning semantics.** Preserve distinctions between recommendations,
  eligibility, planned activity, actual activity, and physical fulfillment.
- **P-04: Demand-Supply-Link.** Treat each source link as a first-class,
  identifiable planning construct. The detailed specification below remains
  proposed, pending source-system and SME review.

## Architectural boundaries and current capabilities

The structural semantic layer describes what exists in the authoritative ERP
schema. The Ontology Mosaic semantic layer describes proposed or reviewed
domain meaning. OBDA mappings connect relational structures to ontology terms
through explicit, traceable source queries; they do not change the source
schema or automatically establish business meaning.

| Component | Current repository evidence and boundary |
| --- | --- |
| Structural catalog | SQLMesh models capture tables, columns, and foreign keys from an empty, synthetic SQL Server catalog. The local structural graph represents this metadata; it is not itself a domain ontology or proof of a live ERP schema. See the [SQLMesh topology project](../../../Utilities/SQLMesh/erp_topology/README.md) and [knowledge loop](../../../kb/ontology_pipeline/README.md#structural-graph). |
| Ontology Mosaic | A separate [work-order mosaic](../../../ontology/erp/schema/work-order-mosaic.ttl) expresses the supplied discriminator semantics and conditional join metadata. Its publication links it to a structural snapshot without turning semantic rules into catalog foreign keys. |
| OBDA mappings | The DDL generator produces a schema ontology and Ontop mappings. Tables without a primary key have no generated mapping, and foreign keys not referencing a target primary key have no generated object mapping. See the [ERP ontology guide](../../../ontology/erp/README.md). |
| Knowledge base and query registry | `kb/` contains existing semantic slices and a local ontology pipeline. The pipeline registers selected checked-in mapping queries and prepared SQL/SPARQL templates using module-scoped, content-derived identifiers and source fingerprints. It is not a general registry of all repository queries or an execution service. See the [knowledge loop](../../../kb/ontology_pipeline/README.md). |
| Librarian MCP | A local MCP server exposes selected registry, structural-neighbor, classification, and action-validation operations. It does not expose general SQL execution or automatically persist or execute validation decisions. See the [librarian guide](../../../kb/ontology_pipeline/LIBRARIAN_GUIDE.md). |

These are partial implementations, not evidence that a complete production
pipeline, automated approval workflow, or live ERP integration is in place.
Refresh and graph publication are explicit operations, not automatic updates.

### Structural identity and source authority

The authoritative ERP schema is the source SQL Server catalog, subject to
verification against the actual installation. The existing topology fixture is
an empty synthetic SQL Server catalog derived from checked-in DDL, not the live
catalog. Use SQL Server catalog metadata when retaining declared cyclic foreign
keys as constraints; the fixture does not establish that DuckDB represents
those constraints equivalently.

For SQLMesh structural graph traversal, use natural table and column identities,
preserve ordered composite foreign-key components, and model declared foreign
keys as edges instead of introducing autonumbered graph identifiers. This does
not authorize removing existing source identity columns or treating a semantic
join as a declared foreign key. Masked twin data remains a possibility; its
masking requirements and implementation require separate approval.

### Work orders and engineering masters

The broad mapped `erp:WorkOrder` represents source `WORK_ORDER` rows. The
mosaic distinguishes engineering masters (`TYPE = 'M'`) from work orders
(`TYPE = 'W'`); it does not classify other codes. For engineering masters
only, supplied domain guidance compares `WORK_ORDER.BASE_ID` with `PART.ID`.
This is conditional semantic join metadata, not an asserted catalog foreign
key, an OWL-inferred relationship, or an executed join. The declared
`FKEY0093` foreign key instead links `WORK_ORDER.PART_ID` to `PART.ID`.
Checked-in DDL defines `BASE_ID` as `NVARCHAR(30)` for the whole table, not
only for type `W`. Source-system and SME review remain necessary.

OWL-RL tests classify synthetic individuals under the mosaic axioms. The
graph-backed `classify` operation instead looks up validated discriminator
annotations; it does not run an OWL reasoner or inspect ERP rows. The action
validator separately applies OWL-RL and SHACL to a transient synthetic graph.
Neither path establishes live ERP parity or authorizes an ERP transaction.
See the [work-order mosaic documentation](../../../kb/ontology_pipeline/README.md#work-order-ontology-mosaic).

## Alignment methodology and OBDA

Use the three abstraction levels described in
[Ontology Alignment Design Patterns](https://patomat.vse.cz/kais13.pdf) as a
method for reviewing correspondences:

1. **Alignment pattern:** a reusable, abstract template for a recurring
   correspondence, with its applicability and assumptions stated.
2. **Concrete correspondence:** the specific source and target entities,
   relation, conditions, and evidence to which the pattern is applied.
3. **Executable mapping or transformation:** the implementation of the
   correspondence, such as a reviewed Ontop OBDA mapping and source query,
   where applicable.

OBDA and ontology alignment are complementary, not interchangeable: an
alignment pattern is not an executable mapping, and not every correspondence
has, or requires, an OBDA implementation. The work-order discriminator is a
candidate for a class-by-attribute-value pattern; the existing OWL definition
and broad row mapping do not by themselves establish a separate executable
OBDA classification mapping. A general pattern registry, correspondence
catalog, and automated transformation generation remain proposed.

Generated ERP ontology and OBDA artifacts must retain source lineage and be
changed through their generator or reviewed source rather than edited as an
isolated output. Mapping review must distinguish structural foreign-key
relationships from conditional domain joins, and retain source keys,
datatypes, nullability, and unresolved references.

## Proposed provenance and publication governance

The following are proposed controls for adoption and approval, not a claim
that existing publication commands enforce them:

1. **Evidence and status.** Record the source artifact and version or
   fingerprint, source tables and columns, ontology terms, correspondence and
   mapping versions, assumptions, and responsible reviewers. Track proposed,
   validated, approved, rejected, and superseded outcomes without treating a
   passing technical check as domain approval.
2. **Validation evidence.** Record the scope, input snapshot, tools and
   versions, results, unresolved discrepancies, and limitations. Separate
   syntax and mapping checks, synthetic SQL/SPARQL comparison, OWL reasoning,
   SHACL validation, source-system parity, and SME review. A passing check
   applies only to its tested artifacts and data.
3. **Publication gate.** Before an approved production publication, require
   traceable source evidence, appropriate technical validation, review of
   unresolved semantic assumptions, and explicit authorization by designated
   owners. Source/SME and security approvals must be obtained where relevant.
   Failed, missing, stale, or inconclusive evidence must not be recorded as
   approval. Existing local snapshot publication is not this approval gate.
4. **ERP schema immutability.** Agents and ontology tooling must not invent
   authoritative fields or modify the source ERP schema. Any independently
   authorized schema change follows source-system governance, not an ontology
   alignment or publication operation.
5. **Secrets and personal data.** Keep credentials, secrets, and unmasked PII
   out of ontology files, mappings, the knowledge base, logs, and Librarian MCP
   outputs. Access to source data, masking, retention, and any approved
   exceptions require separate security and data-owner review. The current
   metadata-only loop does not establish a general PII-safety guarantee.

The current registry records selected source fingerprints and rejects stale
references, while the mosaic publisher checks source consistency and snapshot
counts. These checks are useful but do not implement the proposed approval
workflow or prove live-source parity.

## Competency-Question-Driven Development

Corpus shall develop its SQL metadata semantic layer and Ontology Mosaic through incremental, competency-question-driven knowledge engineering.

Each competency question shall identify the required source metadata, business concepts, mappings, and validation criteria.

Metadata Application Profiles shall govern contextual vocabulary, constraints, provenance, and semantic quality.

Implementation increments shall be considered complete only when the competency question can be answered through a validated query mechanism, with limitations explicitly documented.

The development process shall preserve authoritative ERP schema definitions, distinguish verified relationships from inferred semantics, and prevent unauthorized exposure of sensitive information.

## Proposed Windows production transition

The production target is Windows, PowerShell, and Python. This section sets
the proposed transition criteria; it does not claim Windows compatibility or
authorize production deployment. The existing proof of concept includes
Linux/shell-oriented instructions, such as the [knowledge loop](../../../kb/ontology_pipeline/README.md)
and [SQLMesh topology fixture](../../../Utilities/SQLMesh/erp_topology/README.md).
Some repository workflows already document PowerShell commands, but they do
not establish end-to-end Windows support.

- **Inventory and scope.** Identify the ontology pipeline entry points,
  shell scripts, Make targets, dependencies, services, configuration, and
  runtime state needed for the approved production workflow. Retain the POC
  until the replacement is verified; do not assume every repository example
  must be migrated.
- **Portable execution.** Keep domain and validation logic in Python and use
  PowerShell for Windows orchestration. Replace shell-specific activation,
  environment variables, path handling, process control, and command chaining
  with tested Windows equivalents. Check native-process exit codes and surface
  failures; do not silently continue after a failed step.
- **Dependencies and state.** Approve and pin compatible Python, PowerShell,
  SQLMesh, database drivers, Ontop/Java, RDFLib, OWL-RL, pySHACL, and service
  versions as applicable. Define supported installation and upgrade procedures,
  Windows paths and file permissions, configuration, persistence, backup,
  recovery, and least-privilege service identities. Review Linux-specific
  permission checks and runtime assumptions rather than assuming equivalent
  Windows protection.
- **Preserve contracts.** Keep existing ontology IRIs, mapping semantics,
  composite keys, query identifiers, provenance, and source/semantic
  boundaries. Verify path casing, Unicode, line endings, and byte-based
  fingerprints: a platform conversion must not silently invalidate existing
  identifiers or change their meaning. Any required migration or versioned ID
  change needs an explicit compatibility and rollback plan.
- **Security and operations.** Use approved Windows secret storage and access
  controls; do not put credentials or unmasked PII in scripts, logs, or
  artifacts. Define monitoring, failure reporting, audit, backup, and
  restoration procedures. Production access to ERP remains read-only unless
  separately authorized; ontology tooling must not change its schema.
- **Acceptance and rollout.** On the approved Windows environment, test
  installation, command failures, restart and recovery, representative
  competency questions, mapping and registry behavior, OWL reasoning, and
  SHACL validation. Compare results with the POC on the same synthetic
  fixtures, including identifier and provenance checks. Test live ERP parity
  separately on an authorized stable snapshot, with source and SME review.
  Record results and obtain operational, security, and domain approvals
  before a staged rollout; maintain a tested rollback path.

The Windows and PowerShell versions, native versus container-hosted services,
dependency distribution, deployment location, scheduling, and ownership are
decisions for approval. Selecting them does not by itself authorize a new
directory layout or production access.

## Registry and validation scope

Maintain unique module-level dataset/query identifiers. The current registry
identifies checked-in source SQL by module and source identity; selected
prepared SQL/SPARQL template identifiers include their artifact fingerprints.
Parameter values do not change a prepared-template identifier, but changing
the template or relevant fingerprints does. SQLGlot checks selected templates;
it does not establish semantic equivalence or execute them. Expanding
registration to arbitrary datasets, queries, alignments, or validation results
is proposed and requires an approved design.

Synthetic catalog checks and fixture-based reasoning or parity tests must be
labeled as such. Live ERP schema parity, source-data parity, SQL collation and
padding behavior, and business-rule correctness remain unverified until
separately tested on an authorized, stable source and reviewed by the
appropriate owners. SHACL conformity is not proof of authorization or
complete business-rule coverage.

## Decisions requiring approval

- Confirm policy ownership, versioning, reviewers, and the authority to approve
  publication or exceptions.
- Approve the evidence model, validation-status vocabulary, storage location,
  lifecycle, and enforcement of publication gates.
- Decide whether and how to introduce an alignment-pattern and
  correspondence registry, broader dataset/query registration, and linked
  validation results; preserve existing IDs and artifacts during any change.
- Obtain source-system and SME decisions on Demand-Supply-Link type codes,
  endpoints, quantities, units, lifecycle semantics, and derived relationships.
- Verify the work-order discriminator and conditional base-ID join against
  source behavior, including collation and padding, before production use.
- Define the access-controlled live ERP snapshot, parity tests, and approval
  criteria; fixture results cannot substitute for them.
- Approve PII classification, masking, access, retention, and exception
  procedures before introducing business data or a twin.
- Determine whether any new directory organization is needed; no migration is
  authorized by this policy.
