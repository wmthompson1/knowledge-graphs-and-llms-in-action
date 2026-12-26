# Corpus Architecture Policy Version 3.01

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

## Knowledge Loop and Ontology Pipeline: Architectural References

The Corpus knowledge loop and ontology pipeline shall maintain a curated
collection of architectural and technical references that may inform semantic
modeling, ontology alignment, metadata application profiles, knowledge
representation, validation, and pipeline implementation.

External references are supporting architectural guidance, not authoritative
implementation requirements. Keep references separate from approved
architectural decisions. Adoption of a referenced approach requires evaluation
against this policy, the authoritative ERP schema, established semantic
boundaries, and applicable governance requirements.

The governing progression is:

**External research → Architectural evaluation → Proposed specification →
Validation → Approval → Implementation**

This distinction is particularly important as knowledge-loop POC capabilities
migrate into the Windows production-target repository.

### Reference record

Each reference shall document:

| Attribute | Purpose |
| --- | --- |
| Reference ID | Unique identifier |
| Source | Publication and original URL |
| Architectural relevance | Connection to the Corpus knowledge loop |
| Concepts | Relevant ontology or semantic architecture concepts |
| Implementation implications | Potential design or functional requirements |
| Validation | Evidence needed before adoption |
| Status | Reference, evaluated, proposed, or approved |

### Reference 001

| Attribute | Value |
| --- | --- |
| Reference ID | REF-001 |
| Title | From Meaning to Insights: Decoding |
| Source | NAnalyticsMind, Substack — [View article](https://nanalyticsmind.substack.com/p/from-meaning-to-insights-decoding?r=5uctp&utm_medium=ios&shareImageVariant=template_none) |
| Architectural relevance | Candidate architectural input for the Corpus knowledge loop and ontology pipeline; specific relevance remains to be evaluated. |
| Concepts | Semantic meaning, knowledge representation, and insight derivation are candidate concepts; the publication's detailed recommendations remain unverified. |
| Implementation implications | None adopted. Potential requirements require review of the full article and evaluation against repository evidence. |
| Validation | Retrieve and review the full article; identify concrete claims, technical recommendations, applicability, evidence, limitations, and policy impacts; compare any proposal with authoritative source artifacts and existing pipeline behavior. |
| Status | Reference |

The publication was located, but its full content was not retrieved during the
initial review. It shall not be used to establish technical recommendations,
requirements, or approved architecture until its content has been evaluated.

## Migration

Corpus development frequently begins in proof-of-concept (POC) repositories
before functionality is incorporated into the production-target repository,
which uses Windows, PowerShell, and Python. Migration is a recurring activity,
particularly for ERP metadata applications, semantic layers, and knowledge-loop
components.

### Reasons for POC development

POCs provide controlled environments to isolate specific constraints, use
synthetic datasets or structures without production ERP access, evaluate
alternative architectures, and develop knowledge-loop components incrementally.

### Migration specification and governance

Proposed, pending approval: this policy shall be the authoritative location
for POC-to-production migration functional specifications. Each specification
should identify:

- **Source and destination:** POC repository, affected components, and intended
  production-target integration.
- **Functional scope:** capabilities to migrate and expected behavior.
- **Dependencies:** runtimes, external services, and integration points.
- **Architectural compatibility:** Windows, PowerShell, and Python adaptations.
- **Semantic integrity:** ERP schema authority, ontology mappings,
  identifiers, and provenance to preserve.
- **Validation:** acceptance criteria, regression tests, and evidence needed
  to establish functional equivalence and document remaining limitations.
- **Migration status:** proposed, approved, in progress, validated, or completed.

### Migration boundaries

Migration shall preserve these architectural boundaries:

- Ontology tooling and agents must not modify the authoritative ERP schema.
- Synthetic structures must not be presented as verified production structures.
- Semantic mappings and provenance relationships must remain traceable.
- Credentials, secrets, and unmasked personal information must remain protected.
- Transfer to the production-target repository alone does not establish
  production readiness.

Specifications must distinguish proposed functionality from implemented,
validated, and approved capabilities. The following Windows transition section
sets out proposed technical and rollout criteria.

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

## Proposed ontology consistency validation

Status: **proposed, not implemented or approved**. No repository-integrated
ROBOT profile or general OWL consistency gate has been established. The
existing OWL-RL work-order fixture tests and selected SHACL checks do not
establish ontology-wide consistency or profile conformance.

### Validation units, profiles, and reasoners

The following are proposed validation units. Each selected unit must pass before
its own publication or production use; an unrelated POC that is not part of a
release is not automatically a release blocker. The release manifest must
identify the exact entry points, imported ontologies, approved profile, reasoner,
and artifact versions. Validate each selected unit and its actual import closure,
then validate any explicitly composed release ontology as a separate unit.
Do not merge unrelated namespaces or alternate implementations by default.

| Unit requiring a check when selected | Observed axioms and profile status | Proposed reasoner selection |
| --- | --- | --- |
| Generated [ERP schema](../../../ontology/erp/schema/erp-schema.ttl), and [ERP views](../../../ontology/erp/schema/erp-views.ttl) if included | Generated table/column vocabulary; no profile conformance has been established. QL is a candidate target where used with Ontop, not a verified profile. | Test ELK only if the selected closure passes EL validation and the pinned ELK supports its axioms and datatypes; otherwise assess HermiT after DL validation and performance testing. |
| [Work-order mosaic](../../../ontology/erp/schema/work-order-mosaic.ttl), with the ERP vocabulary it uses | The OWL axioms include equivalent intersections, literal `hasValue` restrictions, and disjoint classes; the file also contains SHACL shapes. OWL-RL fixture reasoning exists, but an OWL profile is unverified. | Evaluate the complete OWL axiom set against EL and the selected ELK version; use HermiT if DL validation succeeds and the required reasoning is unsupported by ELK. Do not equate OWL-RL fixture results with either profile certification or general consistency. |
| [Manufacturing domain entry point](../../../Manufacturing-Domain-Module/mfg.ttl) and its [quality](../../../Manufacturing-Domain-Module/quality.ttl) and [finance](../../../Manufacturing-Domain-Module/finance.ttl) imports | In the 2026-12-26 evaluation, the permissively loaded closure failed DL, EL, QL, and RL profile checks; strict loading also failed. It contains cardinality and universal restrictions and a union. | HermiT returned success in a diagnostic run, but is not an approval gate while strict loading and DL validation fail. ELK alone is unsuitable for the full stated axiom set. |
| [Unified manufacturing](../../../ontology/mfg/mfg-unified.ttl) and imported [planning semantics](../../../ontology/mfg/planning-semantics.ttl); the separate [manufacturing](../../../ontology/mfg/manufacturing.ttl) and [quality](../../../ontology/mfg/quality.ttl) vocabularies when selected | The unified, manufacturing, and quality files contain universal restrictions outside EL. Profiles and combined-module compatibility are unverified. | Prefer HermiT after DL validation for a closure containing those restrictions. The planning vocabulary alone may be an ELK candidate only after profile and tool-capability checks. |
| [Manufacturing graph vocabulary](../../ch03/Data_Models/Manufacturing/ontology/manufacturing.ttl) | Contains inverse properties and union class expressions outside EL; profile unverified. Its separate SHACL file is a data-quality artifact, not a substitute for OWL checking. | HermiT is the initial candidate after DL validation; ELK alone is unsuitable for these axioms. |
| [Minimal MRP candidate](./mrp-minimal-candidate.owl.ttl) | The draft explicitly makes no profile-conformance claim and contains only two provisional subclass axioms beyond declarations. It remains unapproved. | ELK is a candidate after EL profile and capability checks; HermiT is an alternative if the approved closure requires DL expressivity. |
| Selected [Ontop showcase vocabularies](../../../ontology/erp/ontop-ontology-poc/ontology/), [time-phased MRP vocabulary](../../../ontology/erp/ontop-ontology-poc/mrp_time_phased/mrp.ttl), and [pegging pilot vocabulary](../../../ontology/erp/ontop-ontology-poc/demand_pegging/mto-pegging.ttl) | These are separate POCs. The on-time delivery file describes itself as QL, but this review did not verify conformance. The pegging vocabulary declares inverse properties. | Check each selected closure independently. ELK is conditional on EL and supported features; an inverse-property closure needs a different suitable reasoner, such as HermiT after DL validation. |

OWL 2 EL, QL, and RL are distinct profiles, not levels of a single hierarchy.
Profile-check the exact closure and the pinned reasoner's supported features
before choosing a reasoner; an EL profile result alone does not establish that
a particular ELK version implements every needed inference. An Ontop-facing
closure also needs its own QL/profile and Ontop compatibility checks. A
successful HermiT run does not establish that Ontop supports every axiom.
The [W3C profiles specification](https://www.w3.org/TR/owl2-profiles/) and
[Ontop ontology guidance](https://ontop-vkg.org/guide/concepts.html#ontology)
describe these limits.

Shapes, OBDA mappings, generated instance data, and catalog metadata require
their own syntax, mapping, data-quality, and fixture checks. They are not OWL
TBox modules merely because they are RDF files. If a release combines OWL
axioms with instance data, additionally check the selected complete ontology
and data for consistency; do not treat SHACL conformance as OWL consistency.

### Current blockers and evidence

#### Scoped ROBOT evaluation: manufacturing domain

On 2026-12-25, the installed RDFLib 7.6.0 in `.venv-shacl` was used to parse
the then-unchanged files individually as Turtle. All three failed with
`Prefix "owl:" not bound` at line 2:

| File | Syntax result and observed constructs |
| --- | --- |
| [mfg.ttl](../../../Manufacturing-Domain-Module/mfg.ttl) | **Initial failure.** `owl:` was used before its declaration. The source contains exact, minimum, and maximum cardinalities and universal restrictions. |
| [quality.ttl](../../../Manufacturing-Domain-Module/quality.ttl) | **Initial failure.** The same prefix problem occurred, and `owl:Restriction` was split across lines 137-138. The source also contains cardinalities, universal restrictions, and a union. |
| [finance.ttl](../../../Manufacturing-Domain-Module/finance.ttl) | **Initial failure.** The same prefix problem occurred; the source contains cardinalities and universal restrictions. |

For diagnosis only, an in-memory copy with prefix declarations prepended
parsed for manufacturing and finance; quality still failed until the split
token was repaired in memory. This diagnostic did not validate the original
files and initially contradicted the domain README's parse-clean claim.
The files were subsequently corrected and rechecked as described below.
Before a reasoner evaluation, test their import closure.

**Targeted syntax corrections:**

- In each of the three files, moved the existing `owl:` prefix declaration
  before its first use, keeping the namespace IRI unchanged.
- In `quality.ttl`, replaced the split `owl:Re` / `striction`
  token with `owl:Restriction` on one line. The neighboring restrictions
  support this intended spelling.
- Preserved ontology and version IRIs, imports, and all other statements.
  These are serialization repairs, not changes to the intended model. Their
  necessity does not establish that the model is otherwise logically or
  semantically correct.

On 2026-12-25, RDFLib 7.6.0 was rerun on unchanged files and on separate
in-memory diagnostic copies. The original files each failed at line 2 with
an unbound `owl:` prefix. Moving that declaration in memory produced 260
triples for manufacturing and 256 for finance. Quality still failed at the
split restriction; repairing that token as well produced 211 triples. The
manufacturing and finance graphs from the moved-prefix copies were
isomorphic to copies with the prefix additionally declared at the start.
These results are individual Turtle parsing results, not validation of the
source files, imports, OWL profiles, consistency, or domain semantics.

After correction, on 2026-12-25, RDFLib 7.6.0 parsed each on-disk file
individually: manufacturing **passed** with 260 triples, quality **passed**
with 211, and finance **passed** with 256. Each graph was isomorphic to its
original source with only the diagnosed corrections applied in memory; the
ontology declarations, version IRIs, and import statements also matched.
This confirms individual Turtle parsing, not import resolution, OWL profile
conformance, logical consistency, or domain correctness.

The [domain README](../../../Manufacturing-Domain-Module/README.md) specifies
`mfg.ttl` as the entry point; it imports quality and finance, while finance
imports manufacturing. Resolve the cyclic closure using
[catalog-v001.xml](../../../Manufacturing-Domain-Module/catalog-v001.xml).
The catalog lists the expected IRIs. ROBOT's permissive offline resolution
was subsequently tested as recorded below; strict loading failed. ROBOT
documents that a missing catalog can cause loading to continue
without it; the proposed runner must explicitly check the catalog and resolved
closure, and prevent network fallback rather than relying on `--catalog`
alone. See [ROBOT global options](https://robot.obolibrary.org/global#xml-catalogs).

**Static local-closure check, 2026-12-25:** Using Python's XML parser and
RDFLib 7.6.0, a local-only traversal from the manufacturing IRI followed
each `owl:imports` declaration through the catalog, tracked visited IRIs to
terminate the cycle, parsed each target, and checked that its ontology IRI
matched the catalog entry. It reached exactly manufacturing, quality, and
finance: manufacturing imports quality and finance; finance imports
manufacturing; quality declares no imports. The merged RDF graph contained
727 triples. This checks the recorded catalog entries and local files; it is
not an OWLAPI or ROBOT import-resolution test.

The SHA-256 fingerprints of the checked inputs were:

| Input | SHA-256 |
| --- | --- |
| `mfg.ttl` | `3f4e31bcf1d1b3db84b566d9047ae625ec5ddfebb27b30dc47a03e692817250c` |
| `quality.ttl` | `8a17dd5b1c925f85c35bf3bbc5b92fe6a2954004b0c6176b21ef735e5c3d08c3` |
| `finance.ttl` | `b053b8ea4fe34c4f84ab6f6f3a744dfa488d85db6db56eebf0892db60227df8f` |
| `catalog-v001.xml` | `b5b8b95da3053dac9e9b56c8b44b9800f666fa68086abfcabecc033352cad4bb` |

**Profile and reasoner assessment:** The intended source axioms include
cardinality and universal restrictions, and quality includes a union. These
are outside OWL 2 EL and OWL 2 QL, so ELK alone and a QL-only validator are
not sufficient for the full intended closure. The files describe an OWL DL
design, but the permissively loaded closure failed all four profile checks in
the controlled evaluation below. Do not weaken axioms to obtain a pass.
Do not select ELK for this closure unless a separately approved EL-compatible
module is established and checked.

The checked closure also has nine data-property ranges using `xsd:date`
(three manufacturing, five quality, one finance). `xsd:date` is not listed
in the [OWL 2 datatype map](https://www.w3.org/TR/owl2-syntax/#Datatype_Maps);
the pinned validator reported all nine ranges as undeclared datatypes. The
graph also has three `xsd:date`
annotation literals, which must be evaluated separately from logical data
property ranges. Do not silently substitute `xsd:dateTime`: a date and a
date-time are different representations, so any remedy needs a semantic and
mapping review. Detailed profile and diagnostic reasoning results follow.

The [ROBOT documentation](https://robot.obolibrary.org/reason) describes
reasoning as checking consistency and unsatisfiable classes before
classification. Verify this behavior with the pinned reasoner and actual
closure; a successful logical check does not prove source-system correctness,
intended business meaning, data completeness, or Ontop support. OWL's
open-world semantics also mean cardinality axioms do not replace SHACL
missing-value checks.

**Proposed acceptance fixtures:** use separate synthetic inputs to demonstrate
(1) a consistent ontology with satisfiable named classes passes; (2) a named
class constrained below two disjoint classes is reported unsatisfiable even
when the ontology has no instance of it; and (3) an individual asserted in
two disjoint classes makes the ontology inconsistent. Also assert failure for
a profile violation, a missing import, a missing tool, and a timeout. Capture
the offending class or individual where reported. Use expected-inference
tests to identify unintended domain/range classifications; consistency alone
cannot identify them.

**Earlier environment check:** `robot` and `java` were not on this WSL environment's PATH,
and no ROBOT-named file was found within three levels of `~/tools`. An
existing local Temurin JRE 17.0.20.1 was executable by absolute path; it is
Linux evidence, not a Windows installation. No dependencies were installed.
ROBOT documents Java 11 or later and offers a JAR and Windows batch launcher;
production must pin and verify approved Windows Java, ROBOT, reasoner, Python,
and PowerShell versions. See [ROBOT installation](https://robot.obolibrary.org/).
On the earlier follow-up check, no ROBOT or reasoner JAR was found in the repository
locations inspected or within five levels of `~/tools`, `~/.m2/repository`,
`/usr/share/java`, or `/opt` where present. This bounded search does not
prove that no installation existed elsewhere. A separate pinned evaluation
distribution was subsequently downloaded as recorded below; it was not
integrated into the repository or production environment.

#### Controlled ROBOT and HermiT evaluation: 2026-12-26

**Scope and environment.** This was a non-production Linux/WSL evaluation,
not an automated gate. The source ontologies and catalog were not changed.
ROBOT was downloaded from the
[official v1.9.11 release](https://github.com/ontodev/robot/releases/tag/v1.9.11)
into a separate session directory; its published SHA-256 matched the
download. The user's authorization covered the evaluation download, not
organizational approval of this version for production. The bundled
`pom.properties` identify ROBOT 1.9.11, OWLAPI 4.5.29, and HermiT 1.4.5.456.
The existing Java runtime was Eclipse Adoptium Temurin 17.0.20.1+1. These
are Linux results, not Windows compatibility or performance evidence.

Every ontology load and reasoner run below used a separate Linux user and
network namespace with no network route, a 120-second timeout, and outputs
outside the repository. This isolates network access and evaluation artifacts;
it is not a full filesystem or process sandbox. No ERP, production
configuration, or knowledge-loop integration was changed.

| Input or report | SHA-256 |
| --- | --- |
| ROBOT 1.9.11 `robot.jar` | `53cd275c8e4c0dad1fc2c1c34174876795cd7d6b6926e1444adcbb0cb3c7ab26` |
| Java launcher executable only | `f5aed21d3a0b0f4b05d3a3f9fe71263916d5bc0d47b53aa52a3340b90f0b4805` |
| DL report | `42b29d9671b81fdb630f5dba34f5258363a2bdae284378ad9906cf06100a8322` |
| EL report | `c205f98a43c9bf88ff04c4a15c1889e9a1f6f7c280d9559a4f79a898fba0c729` |
| QL report | `ca498c832902bc7fc718a2909c09bb5f3e64c2ef9c752bfddd9a862b92fe5e17` |
| RL report | `ee9310a765f9484abf93f87792eaa33c429e04200e95305b7151dfc5b04abd66` |
| Evaluation reproduction script | `0e24d9bdf74a94b08133afd2d964d50898ff5c65bc1fa539523ef68b290cfe85` |

The ontology and catalog fingerprints remain those in the preceding table.
The Java executable hash is not a fingerprint of its entire runtime.
The reports, logs, synthetic fixtures, and reproduction script were stored
in the session evaluation directory identified in the commands below; that
directory is not a repository or permanent governance registry.

**Load and profile results.**

| Check | Exit | Observation |
| --- | ---: | --- |
| Strict catalog load and merge | 1 | OWLAPI strict parsing failed while loading the imports, with implicit-type warnings and an entity-not-properly-recognized error. Root cause and a semantics-preserving remedy require further investigation. |
| Permissive catalog load and merge | 0 | All three catalog targets loaded without network access. The merged output contained all 17 source-declared classes, 25 object properties, and 52 data properties. All 99 class-linked cardinality and universal-restriction signatures matched after cardinality literals were normalized by numeric value; this is not a complete axiom-equivalence proof. |
| Missing-import negative test | 1 | Removing the quality target from a separate fixture copy caused an explicit missing-import error. |
| DL profile | 1 | 28 reported violations: 15 undeclared annotation-property occurrences, nine undeclared `xsd:date` data ranges, and four undeclared-class occurrences. |
| EL, QL, RL profiles | 1 each | The reports listed 137, 184, and 106 violations respectively, including profile-incompatible expressions and the DL-related issues. |

The strict failure must not be hidden by the permissive success. The
permissive merge retained the inspected signatures but OWLAPI reserialized
cardinality values from `xsd:integer` to `xsd:nonNegativeInteger`; RDF graph
identity was not established. The missing-import check and namespace prevent
silent remote retrieval for this experiment, not necessarily in a future
Windows runner.

The DL report identified `dcterms:created`, `creator`, `description`,
`license`, and `title` as undeclared annotation properties in each ontology.
The four undeclared-class occurrences reference `mfg:ProductionEvent`,
`mfg:Item`, and `mfg:WorkOrder` from quality, which declares no manufacturing
import. This is a report about the modules and their respective import
closures; adding declarations or an import requires architectural review,
not an automatic repair.

The nine flagged `xsd:date` ranges are `mfg:bomEffectiveDate`,
`mfg:plannedStartDate`, `mfg:plannedEndDate`, `quality:inspectionDate`,
`quality:caTargetDate`, `quality:caCompletedDate`, `quality:ncrRaisedDate`,
`quality:ncrClosedDate`, and `finance:valuationDate`. The three
`dcterms:created` date literals are annotations; the DL report listed their
annotation properties, not separate datatype violations for those literals.
Do not treat changing date-only values to date-times as semantics-preserving.

**HermiT results.** The permissively loaded original entry point and the
separately merged closure each returned exit 0. ROBOT logged checks for
inconsistency and unsatisfiable classes and reported neither; the merged
run logged 407 input axioms. This is an exploratory observation on a
non-DL, non-strictly-loaded ontology, **not an OWL 2 DL consistency or
publication approval**. The ontologies contain no production ERP instance
data, and this result establishes neither data quality nor Ontop support.

Independent synthetic fixtures established the following behavior for this
pinned toolchain:

| Fixture | DL exit | HermiT exit | Observation |
| --- | ---: | ---: | --- |
| Consistent class and individual | 0 | 0 | ROBOT also emitted reference warnings; this is not a warning-free gate. |
| Uninstantiated named class below two disjoint classes | 0 | 1 | Reported `https://example.org/robot-eval#Impossible` unsatisfiable. |
| Individual in two disjoint classes | 0 | 1 | Reported an inconsistent ontology. |
| `xsd:date` data range and asserted date literal | 1 | 0 | DL reported both range and assertion datatype violations; HermiT accepted this small fixture. Success does not establish correct handling of all date values or datatype semantics. |
| Unsatisfiable named class in a separately cataloged import | Not run | 1 | HermiT reported `https://example.org/import-fixture#Impossible`, confirming imported-class checking in this fixture. |

**Exact evaluation commands.** Run from the repository root. `$EVAL` is the
session directory and `$JAVA` is the existing runtime shown below. The
individual commands were run through the reproduction script with stdout
and stderr redirected to `$EVAL/<check>.log`; the exit codes are recorded
above. Commands run under `unshare` require Linux user and network namespace
support. The synthetic input files and their fingerprints are listed below.

```bash
EVAL=/home/clovi/.copilot/session-state/5c2eaf74-a1f9-4e46-b708-031a95fe1325/files/robot-eval-1.9.11
JAVA=/home/clovi/tools/jdk-17.0.20.1+1-jre/bin/java
mkdir -p "$EVAL"
curl --fail --location --silent --show-error --output "$EVAL/robot.jar" https://github.com/ontodev/robot/releases/download/v1.9.11/robot.jar
printf '%s  %s\n' '53cd275c8e4c0dad1fc2c1c34174876795cd7d6b6926e1444adcbb0cb3c7ab26' "$EVAL/robot.jar" | sha256sum --check
"$JAVA" -version
unshare --user --map-root-user --net "$JAVA" -jar "$EVAL/robot.jar" --version
sha256sum "$EVAL/robot.jar" "$JAVA" Manufacturing-Domain-Module/{mfg.ttl,quality.ttl,finance.ttl,catalog-v001.xml} "$EVAL"/fixture-{consistent,unsatisfiable,inconsistent,date}.ttl

unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" merge --strict --catalog Manufacturing-Domain-Module/catalog-v001.xml --input Manufacturing-Domain-Module/mfg.ttl --collapse-import-closure true --output "$EVAL/strict-merged.owl" -vv
unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" merge --catalog Manufacturing-Domain-Module/catalog-v001.xml --input Manufacturing-Domain-Module/mfg.ttl --collapse-import-closure true --output "$EVAL/merged.owl" -vv
for profile in DL EL QL RL; do
  unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" validate-profile --catalog Manufacturing-Domain-Module/catalog-v001.xml --input Manufacturing-Domain-Module/mfg.ttl --profile "$profile" --output "$EVAL/profile-$profile.txt"
done
unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" reason --catalog Manufacturing-Domain-Module/catalog-v001.xml --input Manufacturing-Domain-Module/mfg.ttl --reasoner HermiT --output "$EVAL/reasoned.owl" -vv
unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" reason --input "$EVAL/merged.owl" --reasoner HermiT --output "$EVAL/merged-reasoned.owl" -vv
for fixture in consistent unsatisfiable inconsistent date; do
  unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" validate-profile --input "$EVAL/fixture-$fixture.ttl" --profile DL --output "$EVAL/fixture-$fixture-profile.txt"
  unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" reason --input "$EVAL/fixture-$fixture.ttl" --reasoner HermiT --output "$EVAL/fixture-$fixture-reasoned.owl" -vv
done
mkdir -p "$EVAL/missing-import"
cp Manufacturing-Domain-Module/mfg.ttl Manufacturing-Domain-Module/finance.ttl Manufacturing-Domain-Module/catalog-v001.xml "$EVAL/missing-import/"
unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" merge --catalog "$EVAL/missing-import/catalog-v001.xml" --input "$EVAL/missing-import/mfg.ttl" --collapse-import-closure true --output "$EVAL/missing-import-result.owl"
unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" reason --catalog "$EVAL/import-fixture/catalog-v001.xml" --input "$EVAL/import-fixture/entry.ttl" --reasoner HermiT --output "$EVAL/import-fixture-reasoned.owl" -vv
```

For the missing-import test, the original catalog, manufacturing, and
finance files were copied unchanged to `$EVAL/missing-import/`, with quality
deliberately absent. The independent synthetic fixtures have these SHA-256
fingerprints:

| Fixture | SHA-256 |
| --- | --- |
| `fixture-consistent.ttl` | `4f07f6090bd1ae2378b0e86a01b7f5a07b6e6fb867397796973fe45694301227` |
| `fixture-unsatisfiable.ttl` | `73dcee5d337cc0cd0fa542ae258130eddefeaf3cbfa27585acd2b5628f0a2435` |
| `fixture-inconsistent.ttl` | `92b66a5eab5a2da478c2d5e3b93df26130df45a74017209c008f8fab6808dad0` |
| `fixture-date.ttl` | `6cd63e0c4ccaf14f183f0d6888c7e453143b76b9169d62391032e342f568f9c9` |
| `import-fixture/entry.ttl` | `d7913046d5313da746cb3d38a55c49ba9fa61cd43aed5ca4397f916b0f0f6459` |
| `import-fixture/imported.ttl` | `a0ea12aafa95e5d1d93f2d7ebec5124e78f7feb20bbf4198e31662a7277c2907` |
| `import-fixture/catalog-v001.xml` | `b41335c289f289ac9750fe265f6bea46e9f2f887ba9acd379ee0ccf808a9f6af` |

**Architectural review required:** investigate strict parsing; determine how
to handle `xsd:date` without changing source meaning; review the annotation
declarations and quality-to-manufacturing references; then re-run profile
and logical checks on the approved closure. A successful Linux experiment
does not authorize Windows deployment, ontology changes, or gate integration.

The unified manufacturing ontology also declares a planning import; its local
resolution must be verified rather than assumed.

The other selected files sampled in this inspection parsed individually with
RDFLib; that is syntax evidence only, not profile, import-closure, or
consistency evidence. The earlier evaluation did not run ROBOT or a reasoner;
the later controlled evaluation below did. Preserve generated artifacts and fix any discovered issue in its
reviewed source or generator, not by silently changing the ontology to pass.

### Proposed failure propagation

1. Resolve the declared, versioned import closure with approved local
   catalogs; fail on missing inputs, unresolved imports, syntax errors, or
   artifact fingerprint changes. Do not silently fetch substitutes.
2. Check the selected profile and reasoner compatibility. Run a logical
   consistency and named-class satisfiability check using the selected
   reasoner. Missing tools, unsupported axioms, timeouts, profile violations,
   inconsistency, and unexpected unsatisfiable classes are failures, not passes.
   Record unexpected inferred types with separate expected-inference tests.
3. Run applicable SHACL, mapping/parity, and competency tests separately.
   Fixtures must assert expected outcomes, including negative and unknown
   cases; a command that only prints a report is not a gate.
4. The proposed runner must return a nonzero process status and report the
   failing unit, stage, diagnostic, artifact/import fingerprints, tool
   versions, and test scope. The caller must propagate failure through the
   CLI, CI, and Librarian workflow and block approval and activation of that
   candidate. Keep the previously active snapshot unchanged; do not convert
   errors, skipped checks, or an empty result into success.
5. After correction or an explicitly approved scope change, rerun affected
   units and dependents on unchanged, fingerprinted inputs. Store protected
   validation evidence and approval separately; a technical pass is neither
   SME approval nor proof of live ERP parity.

### Windows, PowerShell, and Python operation

The proposed Windows implementation will use a pinned, approved Java runtime
and ROBOT distribution, or a separately approved equivalent, installed from
trusted sources. PowerShell will invoke a Python orchestration entry point;
Python will invoke Java/ROBOT with an argument list, explicit paths, timeouts,
and checked exit status rather than shell interpolation. Configure approved
local import catalogs and tool paths; resolve paths with spaces, pin tool and
ontology versions, and avoid automatic downloads or network import fallback.
The runner must preflight the catalog and explicitly verify that every
expected ontology in the cyclic closure resolves to its approved local file;
a missing catalog or unexpected remote resolution is a failure.

Store reports and temporary output in access-controlled locations, protect
secrets and personal data, and do not write to ERP. PowerShell must propagate
the Python process's nonzero exit code to schedulers and CI. The runner must
stage outputs before activation and never overwrite source ontology files.
Windows tests must exercise import resolution, valid and deliberately
inconsistent/unsatisfiable fixtures, profile violations, missing tools,
timeouts, and unchanged active snapshots after failure. Compare results with
the same POC fixtures before production approval.

For integration, the proposed gate runs before publication or activation of
the selected candidate and passes its result to the invoking CLI, CI, or
Librarian workflow. The existing mosaic publisher is one integration point
when the mosaic is included; the manufacturing-domain closure is a separate
validation unit. Recheck candidate and import fingerprints before activation,
and do not move the active snapshot on failure. SHACL assertions, OBDA checks,
and competency tests remain separate gates; neither ROBOT nor the current
print-only SHACL Make target replaces their expected-result checks.

Approval is still needed for the module inventory and compositions, intended
profile per closure, supported reasoner versions, exceptions, report retention,
and Windows deployment and ownership. No Windows implementation or rollout is
authorized by this proposal.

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
