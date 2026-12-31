**ROBOT for the Corpus Semantic Compiler**

A six-page architectural and implementation primer \| Working reference \| 25 December 2026

Related reference: [Framework 1041 ERP lineage and mapping guide](<Corpus-Framework 1041 - ERP Lineage and Mapping Guide.md>).

1. # **Executive orientation**

ROBOT is a Java-based command-line toolkit for OWL ontology workflows. Its most relevant Corpus roles are OWL profile validation, logical reasoning, ontology quality checks, and import-aware processing. It is not a replacement for Ontop, SQLGlot, pySHACL, RDFLib, SQLMesh, or the existing VS Code/GitHub Copilot harness. \[1\]

The Scharffe-inspired architecture emphasizes a semantic compiler: agents propose artifacts; deterministic tools examine them; review and publication remain separate decisions. Corpus already has portions of that architecture. ROBOT is a candidate addition at the ontology logical integrity boundary, not a new orchestration layer.

## **Evidence baseline from Terra**

* Manufacturing-Domain-Module/mfg.ttl, quality.ttl, and finance.ttl parse on disk with RDFLib after targeted formatting corrections; graph comparisons preserved intended statements and imports.

* ROBOT 1.9.11 was evaluated offline on 26 December 2026; it is not integrated as a general cross-module consistency and named-class satisfiability gate.

* OWL-RL fixture classification, selected SHACL checks, SQLGlot drift checks, and Ontop validation exist in narrower scopes. ROBOT's permissive local import resolution was observed, but strict loading and profile checks failed; the diagnostic HermiT result is not an approval.

Decision posture: This document is a technical primer and evaluation record. It does not authorize production publication, ERP access, or enforcement changes.

## **What success would mean**

An approved ROBOT gate would reproducibly load the intended ontology and its imports, check the declared OWL profile, report inconsistency and unsatisfiable named classes using a suitable reasoner, preserve evidence, and fail the relevant workflow when required. Passing those checks would not prove business-domain truth or SQL Server parity.

2. # **Position in the merged toolchain**

The diagram below is a responsibility map, not a claim that the complete pipeline is already automated.

| Layer / responsibility | Current Corpus tool or candidate | Boundary |
| :---- | :---- | :---- |
| Agent workflow | VS Code \+ GitHub Copilot; skills; Librarian MCP | Propose and review; no autonomous source-schema mutation |
| Structural source evidence | SQLMesh metadata, synthetic catalog, SQL Server verification | Tables, columns, keys; not domain meaning |
| RDF syntax | RDFLib Turtle parsing | Parseability only |
| OWL semantics | OWL-RL fixture tests; ROBOT proposed | Classifications versus general consistency / profile |
| Constraint validation | pySHACL and shapes | Only defined targets and constraints |
| Mapping validation | Ontop OBDA; SQLGlot drift checks | Mapping and SQL structure; not business approval |
| Business question evidence | SPARQL fixture tests and CQ catalog | Expected-answer assertions needed |
| Governance | Corpus policy, SME/security approval (proposed controls) | Authorization independent of tool success |

## **Where ROBOT adds distinctive value**

* validate-profile: reports whether OWL axioms conform to a selected OWL 2 profile (EL, QL, RL, DL or Full).

\[2\]

* reason: performs logical validation and classification; its documented failure behavior includesinconsistency and unsatisfiable classes. \[3\]

* verify: runs SPARQL SELECT queries that identify forbidden ontology patterns and returns nonzero statuswhen violations are found by default. \[4\]

* report: produces curated quality-control findings with ERROR, WARN and INFO severities. \[5\]

ROBOT also offers import-aware merge and query operations, but these should be used as controlled evaluation inputs or reports, not as silent rewrites of authoritative ontology files. \[6, 7\]

3. # **ROBOT commands and what they prove**

| Operation | Question answered | What it does NOT prove |
| :---- | :---- | :---- |
| validate-profile | Are loaded axioms inside the selected OWL profile? | That the chosen profile matches domain intent |
| reason | Is the loaded ontology consistent and are named classes satisfiable under the chosen reasoner? | ERP semantics, source parity or data quality |
| verify | Do designated SPARQL anti-pattern queries return violations? | Completeness of the rule catalog |
| report | What quality issues appear under selected ROBOT rules? | That every reported warning is a business defect |
| merge / catalog | Can selected imports be resolved and processed together? | That import versions are approved |
| query | What RDF query results are returned? | That expected answers are correct without assertions |

## **Reasoner selection: ELK versus HermiT**

ROBOT documents ELK as a fast reasoner for the OWL 2 EL subset, and HermiT as another supported reasoner. ROBOT defaults to ELK when none is specified. \[3\] The manufacturing closure uses constructs outside EL. HermiT was tested diagnostically, but remains unapproved for a publication gate.

The proper sequence is: (1) resolve the intended import closure; (2) check OWL 2 DL/profile compliance; (3) inventory constructs; (4) run a reasoner that supports the actual axioms; (5) compare expected inferences and negative cases. Profile compliance and reasoner completeness are separate questions.

## **Important failure semantics**

ROBOT reason reports a nonzero exit on detected inconsistency or unsatisfiable classes; verify defaults to a nonzero exit for rule violations; report defaults to failure for ERROR-level findings. An orchestration wrapper must also detect missing tools, import errors, timeouts, and incomplete output as failures, not as clean passes. \[3-5\]

4. # **A scoped, non-production evaluation**

These are illustrative commands, distinct from the exact commands and findings recorded in the evaluation below. Use pinned ROBOT and Java versions, a designated local catalog, and an isolated output directory.

## **Preflight: existing syntax gate**

python \-c "from rdflib import Graph; Graph().parse('Manufacturing-Domain-Module/mfg.ttl', format='turtle'); print('parse OK')" Repeat for quality.ttl and finance.ttl. This tests Turtle syntax, not imports or OWL logic.

## **Illustrative ROBOT commands (after installation approval)**

robot validate-profile \--profile DL \\

  \--catalog Manufacturing-Domain-Module/catalog-v001.xml \\

  \--input Manufacturing-Domain-Module/mfg.ttl \\

  \--output results/mfg-profile.txt

robot reason \--reasoner hermit \\

  \--catalog Manufacturing-Domain-Module/catalog-v001.xml \\

  \--input Manufacturing-Domain-Module/mfg.ttl \\

  \--output results/mfg-reasoned.owl

robot verify \\

  \--input results/mfg-reasoned.owl \\

  \--queries checks/ontology-rules.sparql \\

  \--output-dir results/verify

The last example assumes a reviewed SPARQL rule file and an existing output directory. Neither should be inferred to exist today. A single module may not represent the intended import closure; choose entry points based on the actual load-order and catalog. ROBOT supports XML catalogs for mapping ontology IRIs to local files. \[4, 8\]

## **Acceptance criteria for the pilot**

* All expected imports resolve locally, with a recorded catalog and source fingerprints.

* Profile report is retained, with any violations classified before proceeding.

* Reasoner exits successfully on a known-good fixture and fails on a deliberately inconsistent test fixture.

* Named-class satisfiability and selected expected inferences are asserted; timeout and missing-importcases fail closed.

* No ontology source files are silently rewritten, and no live ERP data or secrets enter logs.

5. # **Integration contract for Windows / PowerShell /Python**

The production target remains Windows, PowerShell and Python. ROBOT is Java-based; its official guide documents Java 11+ and Windows launch options. Any production version, runtime distribution, path, and security identity require approval. \[1\]

## **Proposed orchestration boundary**

PowerShell should invoke a pinned executable and propagate its exit code. Python can normalize evidence into a versioned result schema. GitHub Copilot can propose a change, but it must not mark its own work approved. Existing Librarian MCP operations remain within their scoped contracts.

\# Illustrative PowerShell, after approval and path configuration

& \$RobotExe validate-profile \--profile DL \--input \$Ontology \`

  \--catalog \$Catalog \--output \$ProfileReport

if (\$LASTEXITCODE \-ne 0\) { throw "OWL profile gate failed" }

## **Proposed evidence record**

| Field | Minimum content |
| :---- | :---- |
| Identity | Module, input paths, SHA-256 fingerprints, git revision |
| Execution | Tool / Java / reasoner versions, command, timestamp, environment |
| Resolution | Catalog fingerprint, import closure, missing or unexpected imports |
| Outcome | Exit code, pass/fail, violation counts, reports, duration |
| Limitations | Profile assumptions, incomplete checks, fixtures versus live source |
| Review | Technical reviewer, SME/security approvals where required |

## **Enforcement levels**

Available means the executable exists; integrated means the workflow invokes it; enforced means failed or inconclusive outcomes block the relevant transition. Terra found no enforced general ROBOT gate. A proposed wrapper should explicitly distinguish all three states.

A passing ROBOT result should never set a publication-approved flag. Domain interpretation, PII controls, ERP source authority, and production authorization remain separate governance gates.

6. # **Decisions, rollout and source notes**

## **Recommended incremental plan**

Step 1 \- Baseline: preserve the repaired RDFLib parsing tests for mfg.ttl, quality.ttl and finance.ttl; confirm source files and catalog in version control.

Step 2 \- Import closure: inspect catalog-v001.xml and load-order.txt; record exact local resolution and failure behavior. Do not silently fetch uncontrolled remote ontologies.

Step 3 \- Profile study: inspect all intended OWL constructs and run profile checks in an isolated evaluation.

Document whether DL is appropriate and which axioms are outside EL.

Step 4 \- Reasoner pilot: evaluate HermiT on a small approved module and explicit positive/negative fixtures. Record performance, failures, satisfiability, and import behavior.

Step 5 \- Gate contract: define machine-readable outcomes, deterministic failure propagation, review responsibilities and regression coverage before wiring the gate into broader automation.

Step 6 \- Windows migration: test pinned Java/ROBOT versions and PowerShell invocation on the approved target environment; retain rollback and do not assume Linux POC parity.

## **Decision register**

* Proposed: ROBOT as the ontology profile and logical-consistency validator; HermiT as the initial reasonercandidate.

* Not established: a production ROBOT installation, successful strict loading or DL validation, an enforced gate, or production authorization.

* Not changing: Copilot harness, SQLMesh, Ontop, SHACL, existing directory structure, source ERP schema,or PII/security boundaries.

## ROBOT architectural decision package

**Status: D1–D3 approved within the POC scopes recorded below.** Named
technical stewardship roles remain to be assigned. These approvals do not
authorize canonical ontology edits, production integration, or publication.
Detailed experiments remain in the evaluation sections.

### Formal approval — 2026-12-27

William Thompson, Corpus Architecture Owner, explicitly authorized these
decisions for the framework-development POC. Implementation status is
recorded separately; POC approval does not imply a passing validation.

| Decision | Disposition | Condition for advancing |
|---|---|---|
| D1 | **Approved for POC evaluation:** evaluate a separate reasoning representation, preserving canonical authority and separating projected results. Production selection and publication are not approved. | Document scope, date semantics, lineage, losses, and consumer limitations; any production use needs separate approval. |
| D2 | **Approved for technical review:** prepare and test minimal declaration corrections on isolated copies, preserving IRIs and intended semantics. Canonical edits need separate approval. | Identify technical stewards and retain review and regression evidence; preserve `xsd:date` semantics pending domain review. |
| D3 | **Approved for POC implementation:** implement and test the five-gate fail-closed contract, statuses, and reproducible evidence. | Complete positive and negative fixture tests; unresolved canonical violations remain blockers. No production integration or publication is authorized. |

**Review finding:** D1 does not by itself resolve D3. The current proposed
contract requires profile and logical checks on the canonical closure, which
has not passed DL validation. A
projection pass cannot make those canonical gates pass. A projection-scoped
release or a different canonical validation strategy requires a separately
approved contract and scope decision that states precisely what remains
unchecked; it must not claim full canonical consistency. The architecture
owner subsequently approved the narrower projection-scoped POC acceptance
boundary recorded in the later independent-lineage section, not production
or publication.

### POC definition of done — accepted for planning

The 2026-12-27 project-management direction accepted the following completion
boundary for planning. William Thompson subsequently approved D1–D3 within
the POC scopes above; canonical edits, production integration, and release
remain unapproved. Windows migration and production integration are outside
this POC.

| Requirement | POC completion evidence |
|---|---|
| Decisions | Record an authorized approval, rejection, or deferral and its scope for each of D1–D3. Formal D3 approval precedes implementation. Record approval and implementation status separately. |
| D1 | Evaluate a separately governed reasoning representation only where OWL compatibility requires it. Record source authority, transformation, scope, losses, lineage, and distinct canonical and projection results; never substitute the latter for canonical validation. |
| D2 | Complete the technical declaration review and submit specific corrections for approval. Preserve existing IRIs, relationships, and manufacturing meaning; do not modify canonical sources without authorization. |
| D3 and tests | After formal approval, implement the five-gate contract in the POC and exercise executable positive and negative tests for each gate. Report `PASS`, `FAIL`, `BLOCKED`, and `NOT_RUN` accurately and propagate non-success. |
| Evidence and blockers | Retain reproducible input fingerprints, versions, commands, results, diagnostics, and limitations. List every unresolved canonical violation as a blocking exception, not a pass or an implicit waiver. |

**POC implementation complete** means all requirements in the table are met:
the approved POC contract is implemented and tested against controlled
fixtures, decisions are dispositioned, and unresolved canonical problems are
documented. **Framework validation complete** means every required gate passes
on the applicable canonical inputs with required approvals and evidence. The
former does not imply the latter or production readiness.

Planning acceptance is separate from the current decision and implementation
states:

| Decision | Architectural approval | Implementation/review state |
|---|---|---|
| D1 | Approved for POC evaluation | A deliberately incomplete projection was evaluated and reproduced; production scope and adoption are not approved. |
| D2 | Approved for technical review and the eight source declarations | The approved additions are applied; the source graph delta and updated fingerprint are recorded below. |
| D3 | Approved for POC implementation | The explicit source inventory covers the canonical closure; its DL profile still fails on nine date ranges. Projection-scoped checks are reported separately. |

Current canonical blockers include the nine remaining `xsd:date` DL occurrences. The
tested EL, QL, and RL checks also failed; no alternative canonical profile
has been approved. The [full inventory](#2026-12-26-analysis-28-dl-findings-and-strict-loading)
records the individual DL findings. A permissive HermiT result does not clear
these blockers.

William Thompson's authorization permits D3 POC implementation. Individual
technical stewards still need to be identified. The fixture suite must
cover at least a valid and a deliberately failing case for each of source
integrity, local imports, loaded axiom/annotation preservation, canonical
profile, and consistency/named-class satisfiability. Include missing imports,
loss of an axiom or annotation, profile violation, inconsistent ontology, and
local and imported unsatisfiable classes; a simulated preservation test must
not be presented as proof of the real validator's loaded content.

### D1 — Canonical OWL 2 DL or separate reasoning representation

- **Alternatives:** (A) require the full canonical closure to pass OWL 2 DL;
  (B) retain canonical RDF and permit a separately governed DL reasoning
  representation; (C) retain canonical RDF and select a demonstrably
  supported non-DL validation strategy.
- **Evidence:** The original manufacturing and finance closures each reported
  28 DL occurrences, including nine `xsd:date` ranges; quality alone reported
  14. The canonical closure also failed the tested EL, QL, and RL checks.
  The HermiT success was diagnostic, not a canonical consistency approval.
  See the [canonical evaluation](#2026-12-26-canonical-input-validation-contract-evaluation).
- **Implications:** A may require reviewed representation changes and could
  affect date-only semantics. B preserves the source but introduces a
  transformation, lineage, and coverage obligations; its result applies only
  to the representation, not the complete canonical ontology. C requires a
  suitable validated tool and an explicit account of its reasoning limits.
- **Approved POC disposition:** Evaluate B as a **separately governed
  representation**, while retaining C for consideration. Preserve canonical
  IRIs, imports, and date semantics. Whether canonical OWL 2 DL is required
  for production remains undecided. A projection is not an established
  replacement for canonical validation.
- **Remaining approvals:** Manufacturing data owners or SMEs for date and
  semantic boundaries; affected consumer and release owners before production
  use. The architecture owner approved POC evaluation only.
- **Acceptance criteria:** Approve and version the exact representation
  scope, transformation, source fingerprints, lineage, datatype behavior,
  omitted axioms, and consumer limitations; test preservation and expected
  inferences with positive and negative fixtures. Keep canonical profile
  results separate and truthful. Under the currently proposed five-gate
  contract, the canonical DL failure remains a failure and an incomplete
  canonical gate blocks approval: a projection pass cannot clear it. Any
  release scoped to a projection instead requires an explicitly approved
  contract/scope change and must not claim full canonical consistency.

### D2 — Declaration ownership and approval

- **Alternatives:** (A) add the proposed local declarations; (B) use a shared
  imported vocabulary module; (C) add a quality-to-manufacturing import; or
  (D) defer changes while resolving the validation contract.
- **Evidence:** Candidate copies declaring five existing `dcterms` annotation
  properties in each module and three existing manufacturing classes in
  quality reduced the 28 reported occurrences to nine; strict loading still
  failed. A quality-to-manufacturing import removed the class findings but
  changed the import graph and introduced another cycle. See the
  [declaration analysis](#import-related-structural-findings-4-of-28) and
  [candidate results](#isolated-declaration-and-datatype-candidates).
- **Implications:** A is a smaller local typing change but needs signature and
  semantic review. B and C change import and release boundaries; C also
  changes module dependencies. D avoids premature changes but leaves the
  reported findings unresolved.
- **Approved POC disposition:** Defer source edits until approval; use A as the
  candidate for review, not as an automatic fix. The proposed local
  vocabulary steward owns review of the annotation declarations; the
  manufacturing ontology steward owns the class identities, and the quality
  module steward owns their local use. These roles do not claim ownership of
  the external `dcterms` vocabulary.
- **Remaining approvals:** The affected module stewards and ontology
  architecture authority; a domain SME if the declarations' meaning or
  downstream interpretation is uncertain, and the release owner before
  publication. Shared modules or imports additionally require dependency
  owners' approval.
- **Acceptance criteria:** Review the exact triple delta, original annotation
  values, class IRIs, imports, module signatures, and downstream consumers;
  compare canonical and candidate graphs and rerun profile, loading,
  reasoner, and relevant regression checks. Record reviewers and limitations.
  A reduction in finding count alone does not authorize edits or release.

### D3 — Approval criteria for the five-gate contract

- **Alternatives:** (A) require the pinned ROBOT `--strict` switch as the sole
  loader; (B) approve an independently evidenced fail-closed contract with
  suitable approved tooling; (C) defer enforcement.
- **Evidence:** The pinned strict parser rejected minimal restriction
  fixtures; an independent loader accepted them but also silently altered a
  malformed-input control. The existing comparison covered 99 restriction
  signatures, not complete OWLAPI in-memory preservation. See the
  [independent comparison](#independent-loading-comparison-and-proposed-validation-contract)
  and [gate evaluation](#proposed-contract).
- **Implications:** A rejects tested constructs and is not sufficient
  evidence of complete fidelity; B requires approved tooling and retained
  evidence; C permits evaluation but cannot support gated production
  publication. No single tested loader currently proves the full contract.
- **Approved POC disposition:** Implement B as the **target contract**. A zero
  exit, a permissive load, or a projected ontology alone must not establish a
  canonical pass.
- **Remaining approvals:** The architecture owner approved POC implementation;
  release/operations and security owners must approve any later production
  deployment. Domain and consumer owners approve scope or semantic exceptions.
- **Acceptance criteria:** The approved specification must name the release
  entry points, source and catalog manifest, tool versions, owners, and
  evidence retention, and require separately reported gates:
  1. **Integrity:** verify approved original bytes or a byte-identical
     immutable snapshot and prove which bytes the tools consumed.
  2. **Imports:** demonstrate complete, pinned local closure and reject
     missing, unexpected, ambiguous, or remotely substituted imports.
  3. **Preservation:** establish source-to-loaded axiom and annotation coverage,
     with tested handling of unsupported structures and loss controls.
  4. **Profile:** check each original canonical closure against its approved,
     applicable profile; report any projection separately.
  5. **Logic:** check consistency and all named classes other than
     `owl:Nothing` with a compatible reasoner and positive, inconsistent,
     unsatisfiable, and imported-unsatisfiable controls.

  A release additionally requires every applicable gate to pass on its
  approved scope, explicit `PASS`/`FAIL`/`BLOCKED`/`NOT_RUN` outcomes,
  nonzero failure propagation, retained evidence, and verified Windows,
  PowerShell, and Python behavior. Approval of this specification is not
  approval of its implementation or of a release. The current canonical
  profile failure and unproven loading fidelity remain blockers. Those
  production requirements do not expand the POC's Windows-free scope.

## **Primary references**

1. [ROBOT overview and installation](https://robot.obolibrary.org/)

2. [validate-profile](https://robot.obolibrary.org/validate-profile.html)

3. [reason](https://robot.obolibrary.org/reason.html)

4. [verify](https://robot.obolibrary.org/verify.html)

5. [report](https://robot.obolibrary.org/report.html)

6. [merge](https://robot.obolibrary.org/merge.html)

7. [query](https://robot.obolibrary.org/query.html)

8. [global options and catalogs](https://robot.obolibrary.org/global.html)

Corpus-specific findings are attributed to Terra's repository inspection and execution reports supplied in this conversation.

The original primer did not independently test those claims; the controlled
evaluation and analysis below record subsequent experiments.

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

## 2026-12-26 analysis: 28 DL findings and strict loading

**Status: analysis and proposed remediation only.** No source ontology,
catalog, ERP schema, or production configuration was changed. The inventory
below reproduces the 28 *occurrences* in the permissive OWLAPI 4.5.29 /
ROBOT 1.9.11 DL report, not 28 distinct ontology terms. The source and report
fingerprints and original commands are recorded in the evaluation above.
The categories are nine datatype-range occurrences, four cross-module class
occurrences, and fifteen annotation-property occurrences. The strict-loading
failure is a separate structural/tooling issue, not a 29th DL report finding.

The nine date properties exist in the synthetic manufacturing domain model;
their presence does not verify live ERP field meanings or date/time behavior.
An OWL profile failure does not by itself establish an incorrect business
model or an inconsistent ontology.

### Datatype findings: 9 of 28

Each row is one `Use of undeclared datatype: xsd:date` report occurrence
on the indicated `rdfs:range`. `xsd:date` is absent from the
[OWL 2 datatype map](https://www.w3.org/TR/owl2-syntax/#Datatype_Maps).
`xsd:date` is an XML Schema datatype usable in RDF, but the selected OWL 2 DL tool
reports it as an undeclared datatype. The fact that HermiT returned zero on a
small date fixture does not establish full date-datatype support or DL
conformance.

| ID | Affected property | Source |
| --- | --- | --- |
| D01 | `mfg:plannedEndDate` | [mfg.ttl](../../../Manufacturing-Domain-Module/mfg.ttl#L107) |
| D02 | `mfg:bomEffectiveDate` | [mfg.ttl](../../../Manufacturing-Domain-Module/mfg.ttl#L134) |
| D03 | `mfg:plannedStartDate` | [mfg.ttl](../../../Manufacturing-Domain-Module/mfg.ttl#L104) |
| D04 | `finance:valuationDate` | [finance.ttl](../../../Manufacturing-Domain-Module/finance.ttl#L70) |
| D05 | `quality:inspectionDate` | [quality.ttl](../../../Manufacturing-Domain-Module/quality.ttl#L65) |
| D06 | `quality:caTargetDate` | [quality.ttl](../../../Manufacturing-Domain-Module/quality.ttl#L107) |
| D07 | `quality:caCompletedDate` | [quality.ttl](../../../Manufacturing-Domain-Module/quality.ttl#L110) |
| D08 | `quality:ncrRaisedDate` | [quality.ttl](../../../Manufacturing-Domain-Module/quality.ttl#L116) |
| D09 | `quality:ncrClosedDate` | [quality.ttl](../../../Manufacturing-Domain-Module/quality.ttl#L119) |

**Proposed decision, not a technical edit:** preserve the authoritative
date-only properties and their IRIs pending a domain/SME and architecture
decision. A separately governed OWL-DL validation projection could retain the
canonical RDF source and use an explicitly documented representation, but
would validate only that projection, not the original full closure. Any
transformation must specify lexical forms, timezone and missing-value
behavior, source mappings, reversibility, and fixture assertions. A move to
`xsd:dateTime`, `xsd:string`, a new datatype, or removal of the ranges is not
automatically equivalent and requires approval. Alternatively, retain
`xsd:date` and explicitly select and test a supported non-DL validation
strategy; do not label it an OWL 2 DL pass.

A separate synthetic fixture with a date range and a date assertion still
failed the DL checker after adding `xsd:date a rdfs:Datatype`; its remaining
report concerned the assertion literal. This does not establish that a
declaration is a valid or sufficient remedy for the original ranges or all
instances. Do not treat declaring a reserved XML Schema IRI as a shortcut
around datatype-map and reasoner-compatibility review.

### Import-related structural findings: 4 of 28

`quality.ttl` references manufacturing classes but does not itself import
the manufacturing ontology. The DL checker reports the occurrences below
against quality's own ontology/import closure, although the manufacturing
entry point imports quality and declares these classes elsewhere.

| ID | Affected class and occurrence | Source |
| --- | --- | --- |
| I01 | `mfg:ProductionEvent`, filler of `quality:Inspection`'s `quality:inspects` universal restriction | [quality.ttl](../../../Manufacturing-Domain-Module/quality.ttl#L132) |
| I02 | `mfg:Item`, member of the `quality:raisedAgainst` range union | [quality.ttl](../../../Manufacturing-Domain-Module/quality.ttl#L59) |
| I03 | `mfg:WorkOrder`, member of the same range union | [quality.ttl](../../../Manufacturing-Domain-Module/quality.ttl#L59) |
| I04 | `mfg:ProductionEvent`, range of `quality:inspects` | [quality.ttl](../../../Manufacturing-Domain-Module/quality.ttl#L54) |

**Smallest candidate:** declare the three existing IRIs as `owl:Class` in
quality without adding subclass axioms or changing the import graph. On a
temporary copy this removed these four reported occurrences (28 to 24)
while retaining the nine dates and fifteen annotation findings. Class
declarations are intended as technical typing, but their effect on module
ownership, signatures, and downstream consumers needs technical review.
They do not define or duplicate the manufacturing classes' business
semantics. No source change is authorized by this analysis.

**Alternative requiring architectural approval:** import manufacturing from
quality. In a separate temporary copy, this also removed the four reported
class occurrences, but changed the import graph and produced an additional
cycle. It is not equivalent to adding local declarations for independently
loaded modules, and can affect release/version boundaries. Neither candidate
alone fixed strict loading.

### Other OWL compatibility findings: 15 of 28

The five `dcterms` properties below are used as ontology annotations but are
not declared as `owl:AnnotationProperty` in the relevant module/import
closure. Each use in each ontology is a distinct report occurrence. The
three `dcterms:created` values are `xsd:date` **annotation literals**; the
original 28-item report did not separately report those literals as
datatype-range findings.

| ID | Affected ontology | Annotation property | Source |
| --- | --- | --- | --- |
| A01 | finance | `dcterms:created` | [finance.ttl](../../../Manufacturing-Domain-Module/finance.ttl#L22) |
| A02 | finance | `dcterms:creator` | [finance.ttl](../../../Manufacturing-Domain-Module/finance.ttl#L21) |
| A03 | finance | `dcterms:description` | [finance.ttl](../../../Manufacturing-Domain-Module/finance.ttl#L19) |
| A04 | finance | `dcterms:license` | [finance.ttl](../../../Manufacturing-Domain-Module/finance.ttl#L23) |
| A05 | finance | `dcterms:title` | [finance.ttl](../../../Manufacturing-Domain-Module/finance.ttl#L18) |
| A06 | manufacturing | `dcterms:created` | [mfg.ttl](../../../Manufacturing-Domain-Module/mfg.ttl#L24) |
| A07 | manufacturing | `dcterms:creator` | [mfg.ttl](../../../Manufacturing-Domain-Module/mfg.ttl#L23) |
| A08 | manufacturing | `dcterms:description` | [mfg.ttl](../../../Manufacturing-Domain-Module/mfg.ttl#L21) |
| A09 | manufacturing | `dcterms:license` | [mfg.ttl](../../../Manufacturing-Domain-Module/mfg.ttl#L25) |
| A10 | manufacturing | `dcterms:title` | [mfg.ttl](../../../Manufacturing-Domain-Module/mfg.ttl#L20) |
| A11 | quality | `dcterms:created` | [quality.ttl](../../../Manufacturing-Domain-Module/quality.ttl#L21) |
| A12 | quality | `dcterms:creator` | [quality.ttl](../../../Manufacturing-Domain-Module/quality.ttl#L20) |
| A13 | quality | `dcterms:description` | [quality.ttl](../../../Manufacturing-Domain-Module/quality.ttl#L18) |
| A14 | quality | `dcterms:license` | [quality.ttl](../../../Manufacturing-Domain-Module/quality.ttl#L22) |
| A15 | quality | `dcterms:title` | [quality.ttl](../../../Manufacturing-Domain-Module/quality.ttl#L17) |

**Technical candidate:** declare these five existing IRIs as
`owl:AnnotationProperty` within each affected module. A temporary copy with
those declarations removed all fifteen annotation findings (28 to 13);
combined with the three quality class declarations it left nine date
findings. This preserves the annotation values and does not introduce
manufacturing-domain axioms, but still needs technical review and regression
testing. A new shared imported annotation module would alter the import
architecture and needs separate approval.

### Structural/tooling issue S01: strict-loading failure

The original strict log first pairs an unrecognized-class error with
`mfg:ProductionEvent` while parsing quality's `quality:Inspection`
restriction. After all three referenced manufacturing classes were locally
declared in a temporary quality copy, strict loading still failed; the
verbose log next identified the forward-referenced `quality:Defect`.
Predeclaring all named classes in all three temporary modules still produced
unparsed restriction triples. Adding explicit typing for the anonymous range
union, or changing cardinality literals to `xsd:nonNegativeInteger`, did not
make the strict load pass. These are isolated diagnostics, not proposed
blanket source edits or proof that any one expression is invalid.

More importantly, the same pinned parser failed strict loading for small
synthetic, fully declared `owl:allValuesFrom` and
`owl:cardinality "1"^^xsd:nonNegativeInteger` examples. Both examples passed
the permissive DL profile check and their restrictions survived a permissive
merge. A simple declaration/class-assertion control did pass strict loading.
RDFLib-produced RDF/XML copies of all three original RDF graphs were
isomorphic to their Turtle sources, yet their strict catalog load also
failed. These tests implicate strict OWLAPI/ROBOT handling of these inputs;
they do **not** identify the internal defect or prove that every source axiom
was handled correctly in permissive mode.

The minimal predeclared universal-restriction fixture used was:

```turtle
@prefix : <https://example.org/strict-test#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
<https://example.org/strict-test> a owl:Ontology .
:p a owl:ObjectProperty .
:A a owl:Class .
:B a owl:Class .
:A rdfs:subClassOf [ a owl:Restriction ; owl:onProperty :p ; owl:allValuesFrom :B ] .
```

Its SHA-256 was
`0f84063d345598acbbee34e480b3c4b6744f02594e4aba4a8845bbf34a65d8fb`.
The temporary cardinality fixture SHA-256 was
`46c5d65f2721db967d85c36208ae468b8eac4e59a521b0cd00f362519a25e558`.
Both permissive DL checks and permissive merges returned 0; both strict
merges returned 1. The tests used the same pinned Java/ROBOT and offline
namespace as the evaluation above, with these commands for each fixture:

```bash
unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" validate-profile --input "$D/$name.ttl" --profile DL --output "$D/$name.profile.txt"
unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" merge --input "$D/$name.ttl" --output "$D/$name.permissive.owl"
unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" merge --strict --input "$D/$name.ttl" --output "$D/$name.owl" -vv
```

`JAVA` and `EVAL` are defined in the preceding evaluation; `D` was
`$EVAL/strict-analysis/minimal`, and `name` was respectively
`all-values-predeclared` or `cardinality-nonnegative`. Isolated candidate
copies and full diagnostic logs are in `$EVAL/strict-analysis`; they are not
a durable publication record. The original source fingerprints were
unchanged. See ROBOT's [strict parsing documentation](https://robot.obolibrary.org/global#strict-parsing).

**Follow-up:** the independent loader comparison and controls are recorded
below. Full axiom/annotation fidelity and failure propagation still need to
be established for any candidate gate. Do not remove restrictions, silently
drop triples, or disable strict checks and call the result a pass. Changing a
tool version or gate configuration requires technical governance approval.

### Prioritized remediation plan — approval required before implementation

1. **Technical, first:** retain input/report fingerprints and the independent
   reproduction of S01 below. Establish fail-closed loading and import-closure
   acceptance criteria and a suitable implementation before selecting edits.
2. **Technical review:** validate the three local quality class declarations
   and five local annotation-property declarations per module on a candidate
   branch. Compare module signatures, metadata, graphs, and expected
   inferences. Re-run DL and strict checks; do not assume these declarations
   fix S01. An import-based alternative requires architecture approval.
3. **Domain/SME and architecture decision:** select a date-preserving
   strategy for D01-D09, explicitly deciding whether the full canonical
   closure must satisfy OWL 2 DL. Assess all affected mappings, lexical
   forms, timezones, nulls, and round-trip semantics before approving any
   representation change. A DL projection must be labeled partial.
4. **Only after approval:** implement the smallest approved changes; compare
   existing IRIs, imports, relationships, and competency results. Re-run
   parsing, complete offline import resolution, the approved lossless-loading
   contract, the selected profile, HermiT positive/negative fixtures and
   production-representative date tests. Retain reports and block publication
   on unresolved failures.
5. **Separate production decision:** evaluate pinned Windows, PowerShell,
   Python, Java, and ROBOT operation and failure propagation before proposing
   any knowledge-loop integration. Linux diagnostic success is not approval.

### Independent loading comparison and proposed validation contract

This follow-up used the same fingerprinted, unmodified module files and
catalog listed above. It is an offline Linux experiment, not a production
gate or an approval of source changes.

#### Tools, provenance, and reproduction

ROBOT 1.9.11, OWLAPI 4.5.29, and the Java runtime were the pinned versions
identified above. The independent OWL loader was **Owlready2 0.51**,
obtained from the PyPI source distribution without installing it in the
repository environment. Its SHA-256,
`65adebc79ff6abdd2a0bde8d3aac21c6beed8699bf1e7c849d30eba9c513795e`,
matched the published PyPI distribution metadata; this checks the downloaded
artifact against that metadata, not an independent publisher signature.
Python was 3.12.3, RDFLib was 7.6.0, and Owlready2's **unoptimized
pure-Python parser** was used.

Owlready2 did not parse the original Turtle directly. RDFLib parsed each
source file or fixture, serialized N-Triples, and verified the converted graph
was isomorphic to its Turtle graph before Owlready2 loaded it. This provides
an independent OWL-loading comparison **after a shared Turtle parser**, not
an independent direct Turtle-parse or OWL 2 DL certification.

The comparison script and its result were retained only in the evaluation
session under `$EVAL/independent/`, with respective SHA-256 values:

| Artifact | SHA-256 |
|---|---|
| `compare.py` | `9c0e553df058cbd154d4255e948938c2290c02e3dbfd332e5d310d7f071f8695` |
| `comparison-results.json` | `2dee770670ca1fd895aa9ab38426d68bcb7d11455af98dc6b89c42a54497c30e` |
| `robot-quality.owl` | `62ffd299a95962db8ce286f9cebb578f8051ef6d6a0de0dc5c740837610a4f03` |
| `invalid-after-valid.nt` | `03e9a244d3e08e834b59c1434c8454373a5a1381504aa26b6ad8e17e41dcd982` |

These are session evidence, not durable repository fixtures. With `$EVAL`
and `$JAVA` defined as in the original evaluation, the comparison was run
from the repository root in an isolated user/network namespace:

```bash
unshare --user --map-root-user --net .venv-shacl/bin/python "$EVAL/independent/compare.py"
```

Exit code was 0; the script's assertions passed. To repeat the pinned
strict-failure and permissive-profile controls, the following commands were
run for each named fixture; strict loading returned 1 and the profile
command returned 0 for each:

```bash
D="$EVAL/strict-analysis/minimal"
for name in all-values-predeclared cardinality-nonnegative union-typed; do
  unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" merge --strict --input "$D/$name.ttl" --output "$EVAL/independent/$name-strict.owl" -vv
  unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" validate-profile --input "$D/$name.ttl" --profile DL --output "$EVAL/independent/$name-profile.txt"
done
```

#### Minimal fixtures and negative controls

| Fixture/control | Observed result |
|---|---|
| Predeclared universal restriction | ROBOT strict exit 1; permissive DL exit 0. Owlready2 loaded the converted graph and exposed the expected universal restriction. |
| Non-negative exact-cardinality restriction | ROBOT strict exit 1; permissive DL exit 0. Owlready2 exposed the expected exact-cardinality restriction. |
| Typed union | ROBOT strict exit 1; permissive DL exit 0. Owlready2 exposed a union object. |
| Omitted local quality import | Owlready2 raised `FileNotFoundError` in the offline, explicitly mapped import test. |
| Valid N-Triples line followed by an unterminated literal | RDFLib rejected the file with `ParserError`; Owlready2's pure-Python loader returned successfully and stored an empty `xsd:string` literal. |

The strict outcomes are version- and fixture-specific; the independently
observed object structures do not by themselves prove either parser's full
OWL 2 DL conformance. The malformed-input control means this Owlready2
loader is **not** an acceptable standalone fail-closed syntax validator.
This result does not establish how its optimized parser or other versions
behave. Network isolation mattered: Owlready2's nested import loading did
not automatically inherit the `only_local` setting. The comparison used
explicit mappings derived from the catalog; it did not demonstrate that
Owlready2 itself understands the XML catalog.

#### Imports, parsed structures, and serialization

The source RDF, catalog-derived local mappings, and independent load showed
these import declarations: manufacturing imports finance and quality; finance
imports manufacturing; quality imports neither. Per-module ROBOT conversion
preserved these declared edges. This is a comparison of the tested declarations
and controlled local loads, not a guarantee about every missing, malformed,
remote, or future import.

The source union contained 727 RDF triples. After normalizing plain literals
to `xsd:string`, the Owlready2 world contained all 727 plus
`http://anonymous rdf:type owl:Ontology`. Source RDF, Owlready2's object model,
and ROBOT-converted outputs agreed on the **99 class-linked cardinality and
universal-restriction signatures** checked. Owlready2 also exposed the
`Item`/`WorkOrder` union and all nine `xsd:date` ranges as Python
`datetime.date`. These observations do not establish complete axiom,
annotation, inference, or datatype-semantic equivalence.

After explicitly normalizing cardinality literal datatypes, plain-string
representation, commutative union-member order, and union-node class typing,
the source-versus-ROBOT-converted RDF comparisons were:

| Module | Common | Source-only | ROBOT-only |
|---|---:|---:|---:|
| manufacturing | 260 | 0 | 6 |
| quality | 211 | 0 | 9 |
| finance | 256 | 0 | 6 |

ROBOT's extra statements were five `dcterms` annotation-property
declarations and an `xsd:date` datatype declaration in each output; quality
also gained declarations for `mfg:ProductionEvent`, `mfg:Item`, and
`mfg:WorkOrder`. These are normalized graph comparisons, not raw graph
identity or a proof of complete OWL semantic equivalence.

**Important profile-check control:** ROBOT DL validation of the original
`quality.ttl` returned 1, whereas validation of permissively converted
`robot-quality.owl` returned 0. The latter is a different RDF graph with
added declarations. A pass on that rewritten input cannot replace the
profile report on the fingerprinted source closure. In particular, adding
an `xsd:date` declaration is not evidence that the date representation is
within the OWL 2 datatype map or a semantics-preserving remedy. The two
report SHA-256 values are respectively
`39dac3e763c9c23584c6bd810f4609b6ac33ebde81a39de4022a96c667f6a179`
and `82e9af84deb82760549964321b2898a85a26d91b5b40d372c8033d3dca0327da`.
The result was reproduced with these commands, returning 1 and 0,
respectively, and producing reports with the same hashes:

```bash
unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" validate-profile --input Manufacturing-Domain-Module/quality.ttl --profile DL --output "$EVAL/independent/quality-source-recheck.txt"
unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" validate-profile --input "$EVAL/independent/robot-quality.owl" --profile DL --output "$EVAL/independent/quality-roundtrip-recheck.txt"
```

#### Proposed contract and outstanding limits

**Recommendation for architectural approval:** require strict outcomes,
not necessarily the pinned ROBOT `--strict` switch. A validation run must
fail closed for invalid input, unresolved imports, incomplete or altered
loading, profile violations, reasoner failures, and unmet acceptance tests;
it must verify the complete source closure and record fingerprints, reports,
tool versions, and nonzero exit propagation. No canonical source may be
silently rewritten to achieve a passing result.

The pinned `--strict` implementation is not suitable as an **unconditional
acceptance requirement for these inputs** because it rejects the independently
loaded minimal constructs above. Conversely, neither permissive ROBOT nor
Owlready2 alone establishes complete, lossless, fail-closed loading. The
evidence does not authorize bypassing strict failures and declaring success.
Any replacement or supplemented workflow requires approval and evidence
covering independent syntax rejection, all source axioms and annotations,
local import closure, positive and negative controls, original-input profile
validation, and explicit handling of the nine date-range violations. Until
then, publication approval and automated integration remain blocked.

This comparison covered the three static modules and selected synthetic
controls only. It used a shared RDFLib Turtle parse, did not independently
certify OWL profiles or reasoning, and did not verify live ERP data, Ontop,
Windows, or PowerShell. No ontology, import, production configuration, or
ERP schema was changed by this follow-up.

## 2026-12-26 canonical-input validation contract evaluation

**Status: proposed contract and isolated evaluation; not implemented or
approved for production.** The evaluation unit is the three existing
manufacturing-domain modules and their local catalog. It does not cover the
other Corpus ontologies, live ERP data, or Ontop behavior.

### Proposed contract

The central acceptance condition is that a validator must establish what it
actually consumed before its results can authorize publication. The five
checks below have separately attributable results; they may be run for
diagnostics in parallel, but their acceptance results are dependent. A profile
or reasoner pass cannot override an unresolved input, import, or preservation
prerequisite.

| Gate | Required acceptance evidence | Current evaluation |
|---|---|---|
| 1. Canonical source integrity | Identify the reviewed repository revision and entry point. Bind each source and catalog path to an approved manifest with SHA-256, ontology/version IRI, and review status. Read original files or a demonstrably byte-identical immutable snapshot, verify hashes before and after the run, and bind the actual tool inputs and reports to that snapshot. Reject missing, changed, unapproved, or ambiguous inputs. | Experimental fingerprint checks passed for the four listed files; changed bytes were rejected. The pinned values are an evaluation baseline, **not an approved release manifest**. Snapshot immutability and actual tool file reads were not independently attested. |
| 2. Complete local imports | Traverse every `owl:imports` edge from each selected entry point, including cycles, using a reviewed catalog and allowlisted local files. Check ontology identities, duplicate or ambiguous mappings, path confinement, fingerprints, and the complete expected closure. Demonstrate that the validator itself uses those targets and cannot fetch or substitute others. | The RDFLib preflight found the expected local graph; missing and unmapped imports were rejected. An earlier offline ROBOT missing-import control also failed as expected, but complete attestation of ROBOT's actual resolution for all cases remains open. **Acceptance blocked.** |
| 3. Axioms and annotations | Demonstrate preservation of every in-scope source axiom and annotation in the actual validator/reasoner load, including imports, blank-node structures, restrictions, literal datatypes, and annotations. Record and justify any representation normalization without accepting unreviewed additions, omissions, or semantic changes. Unsupported structures or unaccounted differences block acceptance. | Graph-level omission controls were detected, but they do not inspect OWLAPI's complete in-memory axiom/annotation representation. Raw RDF graph equality rejects all three ROBOT reserializations. The previous normalized comparisons and 99 restriction signatures are useful but incomplete. **Acceptance blocked.** |
| 4. OWL profile | Select an approved profile for each entry-point closure and validate the original, fingerprinted source bytes and their approved imports. Capture the profile report, tool and catalog versions, inputs, and exit status; a rewritten or augmented serialization is a different candidate, not canonical compliance evidence. No reported pass is acceptable while gates 1–3 are unresolved. | ROBOT reported DL failures on all three original entry points. No selected production profile or complete loading proof is approved. **DL fails; acceptance blocked.** |
| 5. Consistency and named-class satisfiability | With gates 1–4 satisfied and a compatible approved reasoner, check the full selected closure for ontology consistency and every named class for satisfiability, excluding `owl:Nothing`. Validate the tool with consistent, inconsistent, local-unsatisfiable, and imported-unsatisfiable controls. Record the scope and fail on unsupported input, timeout, error, inconsistency, or an unsatisfiable named class. | HermiT diagnostics and negative controls behaved as listed below, but the canonical run is permissive and the preceding acceptance gates are unresolved. **Acceptance blocked.** |

Use explicit `PASS`, `FAIL`, `BLOCKED`, and `NOT_RUN` stage outcomes. A tool
exit of zero is not by itself a `PASS`; missing evidence, unsupported input,
an unapproved manifest, changed bytes, a timeout, or a skipped prerequisite
must never be represented as success. The overall result is `PASS` only when
all applicable gates pass on the same approved source snapshot. Run profile and
reasoner diagnostics even when a prerequisite fails only if their reports are
clearly labeled diagnostic. Propagate non-success to the caller, retain the
previous active publication, and require explicit approval before a new
candidate can be activated.

The proposed **overall `BLOCKED` outcome** applies when a required prerequisite
or approval is unavailable or fails: for example, an unresolved import,
unproven loaded-axiom preservation, or a required profile violation preventing
authoritative downstream reasoning. Preserve an observed per-gate `FAIL` and
its diagnostics rather than relabeling the failure as a pass; downstream gates
not executed are `NOT_RUN`. Diagnostic results do not override the blocker.
The approved D3 specification must define deterministic precedence for all
overall `FAIL`, `BLOCKED`, and `NOT_RUN` combinations before implementation.

An immutable, byte-identical snapshot is a proposed race-control mechanism,
not permission to convert, normalize, merge, or rewrite the canonical source
before its profile check. Fingerprint checking alone does not close
time-of-check/time-of-use races: the future implementation must show the
bytes and imports actually read by each tool are the approved snapshot.
Catalog and ontology identifiers must be compared as well as file hashes.
An expected-source hash that is regenerated from the current input without an
independently reviewed baseline does not provide authorization.

### Canonical inputs and import observations

The four inputs were tracked files matching repository `HEAD`
`99ded8ea33ba75284628cadd9a73b6836f124e44`; `git diff --quiet HEAD` on those
four paths returned 0 after testing. Their SHA-256 fingerprints were checked
before and after the probe and were unchanged:

| Original input | SHA-256 |
|---|---|
| [mfg.ttl](../../../Manufacturing-Domain-Module/mfg.ttl) | `3f4e31bcf1d1b3db84b566d9047ae625ec5ddfebb27b30dc47a03e692817250c` |
| [quality.ttl](../../../Manufacturing-Domain-Module/quality.ttl) | `8a17dd5b1c925f85c35bf3bbc5b92fe6a2954004b0c6176b21ef735e5c3d08c3` |
| [finance.ttl](../../../Manufacturing-Domain-Module/finance.ttl) | `b053b8ea4fe34c4f84ab6f6f3a744dfa488d85db6db56eebf0892db60227df8f` |
| [catalog-v001.xml](../../../Manufacturing-Domain-Module/catalog-v001.xml) | `b5b8b95da3053dac9e9b56c8b44b9800f666fa68086abfcabecc033352cad4bb` |

For the manufacturing entry point, the local catalog resolves manufacturing
to `mfg.ttl`, finance to `finance.ttl`, and quality to `quality.ttl`.
Manufacturing imports finance and quality; finance imports manufacturing;
quality imports nothing. Thus manufacturing and finance each reach all three
modules, while quality alone reaches only itself. The preflight used the
explicit catalog mappings and RDFLib-parsed import declarations, tracked
visited ontology IRIs to terminate the cycle, and checked that each
document's `owl:Ontology` identity matched its mapping. It was limited to the
catalog's three direct `uri` entries, not a general XML Catalog implementation.

### Control results and limitations

The session-only probe used Python 3.12.3, RDFLib 7.6.0, ROBOT 1.9.11,
OWLAPI 4.5.29, and HermiT 1.4.5.456 in a Linux user/network namespace.
ROBOT and Java fingerprints are recorded in the controlled evaluation above.
All negative cases below were constructed in temporary isolated copies, not
in the canonical source directory.

| Control | Observed outcome |
|---|---|
| Append a harmless comment to the manufacturing copy | The fixed SHA-256 check rejected the changed bytes, even though a comment need not change RDF meaning. |
| Remove the quality catalog target | The independent preflight rejected the missing file with `FileNotFoundError`. |
| Add an import not present in the catalog | The independent preflight rejected the unmapped import with `ValueError`. |
| Append malformed Turtle to the quality copy | RDFLib rejected it with `BadSyntax`. |
| Remove the quality title annotation from an in-memory RDF graph | Per-module RDF graph isomorphism detected the difference. |
| Remove a manufacturing class-to-restriction edge from an in-memory RDF graph | Per-module RDF graph isomorphism detected the difference. |
| Compare each original RDF graph to a fresh parse of the same original | All three were isomorphic; this is a parser self-comparison, not proof of a separate loader's fidelity. |
| Compare each original RDF graph to ROBOT's earlier permissive per-module conversion | All three raw graph-isomorphism checks were false; changes include the serialization and declaration differences described above. |

The omission controls test the comparison technique against simulated graph
loss; they did not inject a dropped axiom or annotation into OWLAPI or prove
that a future gate can inspect everything the reasoner actually loaded.
Conversely, raw RDF graph inequality is not alone proof of a semantic error:
representation changes can yield different RDF while expressing related OWL
structures. The contract still needs a reviewed, independently tested
source-to-loaded-axiom/annotation correspondence, including explicit rules
for supported RDF-to-OWL mappings and normalization. Unmapped or unsupported
constructs must block acceptance rather than be silently ignored.

ROBOT's profile checker was run directly on each original entry point with
the original local catalog, not on the converted files:

| Original entry point | ROBOT DL exit | Reported occurrences | Report SHA-256 |
|---|---:|---:|---|
| manufacturing | 1 | 28 | `42b29d9671b81fdb630f5dba34f5258363a2bdae284378ad9906cf06100a8322` |
| finance | 1 | 28 | `42b29d9671b81fdb630f5dba34f5258363a2bdae284378ad9906cf06100a8322` |
| quality | 1 | 14 | `39dac3e763c9c23584c6bd810f4609b6ac33ebde81a39de4022a96c667f6a179` |

The first two results cover the same cyclic three-module closure; the
occurrences must not be added as independent findings. The quality-only
report covers its smaller closure. These are permissive-loader diagnostic
reports and do not resolve gate 3.

The repeated HermiT tests returned 0 for the original manufacturing entry
point and a consistent synthetic fixture, and 1 for an inconsistent fixture,
a fixture with an unsatisfiable named class, and a fixture with an
unsatisfiable named class in a cataloged import. The logs identified the
respective inconsistency or `Impossible` class. These controls demonstrate
behavior on the tested cases, not completeness for every axiom or datatype.
The original run remains diagnostic, not a consistency or satisfiability
approval for the non-DL, not-yet-fidelity-verified source.

### Isolated declaration and datatype candidates

Three sets of temporary **candidate copies** were created from the original
bytes with the original catalog. The first appends the five existing
`dcterms` annotation-property declarations in each module and the three
existing manufacturing class declarations in quality. The second appends
`xsd:date a rdfs:Datatype` in each module. The third combines both changes.
The original RDF graph of each module was isomorphic to the corresponding
candidate graph after removing exactly those added ground triples; the import
declarations and ontology identities remained unchanged. This establishes
the tested RDF delta, not equivalence of all OWL interpretations.

| Isolated candidate | DL exit | Reported occurrences | Meaning of observation |
|---|---:|---:|---|
| Annotation and class declarations only | 1 | 9 | The nine date-range findings remain. |
| Date declarations only | 1 | 19 | The original 15 annotation and four class occurrences remain. |
| Both sets of declarations | 0 | 0 | ROBOT reports a pass on the **altered candidate**, not the canonical ontology. Strict loading of this candidate still returned 1. |

Declaring `xsd:date` suppressed the nine range diagnostics in this tool;
it did not establish that the XML Schema date datatype is in the
[OWL 2 datatype map](https://www.w3.org/TR/owl2-syntax/#Datatype_Maps), that
the declaration is an appropriate remedy, or that date values are correctly
handled. A separate declared-date fixture containing an asserted date literal
still failed the same DL checker with `Use of defined datatype in datatype
restriction`. Preserve the nine original date ranges and annotation literals
pending datatype, domain/SME, and architecture review. Do not publish a
declaration, change `xsd:date` to another datatype, or introduce a validation
projection based solely on a checker exit code.

The candidate module SHA-256 values, ordered manufacturing / quality /
finance, were:

| Candidate | Manufacturing | Quality | Finance |
|---|---|---|---|
| Declarations | `868a2c9f8ccf21ab1e63b80ad417caa2b6d831c62b49397f768b48bfcf5a3749` | `088fabbcb76772e4bcd64acbc037f70222e4915d26a15dd67365ff40613b9739` | `904a9cba4bc7ff1afc8237c46ba10f661aed3d8b896d5bf88cd8c99604ae2866` |
| Date only | `c33c33678e1778ca0a600774e36081922b62906c35e02966926cf845f98dc49a` | `8a3b057a6cc05c203f1bea565c3ae259d4089809061cf371dfcf668d56ace11c` | `fc842d7fa80cf7678e31b4a7dad8dccacda4c3d8323c5525ad56712322863c70` |
| Combined | `e0d7c18359e8ae8b0bd4026bf041941aa007b20ad0843c038ce2f46a19b663d4` | `3bdbba1ffc6846b1361168d35f482641bfb0ec7fc24290e63c099a07549ded3a` | `74aa7f59d5af4f5f6f221c92c51baba9dc168c287ed497e9a3fbd41c3627e04f` |

All three candidate catalogs retained the original catalog hash. The
declaration-only, date-only, and combined report hashes were respectively
`fe5d53d9d03ebc03336d58c33eb82a07ef9e082e39e086a56c8110d8d55145a3`,
`27bd31be5e3244620a0de2f64ba870e178bf25d2086af19ef96341a4968b26c8`,
and `82e9af84deb82760549964321b2898a85a26d91b5b40d372c8033d3dca0327da`.
The declared-date assertion fixture and report hashes were respectively
`9f44c85d51788739d64b22a3806254b67f40aa347c0ae5428593e072edab3b3f`
and `bc2be0da5ccd9deddff111fc136041ef43ad7877a74fb0499545622e3c33ddd3`.

### Commands, evidence retention, and production boundary

The evaluation probe is session-only, not a production runner or a durable
repository fixture. Its SHA-256 was
`16eaca6318a65d0df38a959543aa801acb3ffa8d98e623d0028a1eae46287396`;
the resulting `canonical-contract-lab/results.json` hash was
`e1ecb6cf85c1a6772aee64ce2015b912706fe116f47aaa3db14b0c28c3cab9d9`.
It creates a new lab directory and was executed once with:

```bash
unshare --user --map-root-user --net .venv-shacl/bin/python /home/clovi/.copilot/session-state/5c2eaf74-a1f9-4e46-b708-031a95fe1325/files/canonical_contract_probe.py
```

The following additional commands were run from the repository root using
the `$EVAL` and `$JAVA` values in the original evaluation. Each profile exit
was captured separately; `D` is the session lab, not a repository path:

```bash
D="$EVAL/canonical-contract-lab"
for name in mfg finance quality; do
  unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" validate-profile --catalog Manufacturing-Domain-Module/catalog-v001.xml --input "Manufacturing-Domain-Module/$name.ttl" --profile DL --output "$D/canonical-$name-profile.txt"
done
C="$D/declarations-and-date"
unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" merge --strict --catalog "$C/catalog-v001.xml" --input "$C/mfg.ttl" --collapse-import-closure true --output "$D/declarations-and-date-strict.owl" -vv
unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" validate-profile --input "$EVAL/strict-analysis/minimal/date-declared.ttl" --profile DL --output "$D/date-declared-fixture-profile.txt"
```

For each candidate, the probe used the following equivalent command inside
its already isolated namespace, with `candidate` set to `declarations`,
`date-only`, and `declarations-and-date`:

```bash
"$JAVA" -jar "$EVAL/robot.jar" validate-profile --catalog "$D/$candidate/catalog-v001.xml" --input "$D/$candidate/mfg.ttl" --profile DL --output "$D/$candidate-profile.txt"
```

The canonical diagnostic reasoner command launched by the probe was
equivalent to the following, also inside that namespace:

```bash
"$JAVA" -jar "$EVAL/robot.jar" reason --catalog Manufacturing-Domain-Module/catalog-v001.xml --input Manufacturing-Domain-Module/mfg.ttl --reasoner HermiT --output "$D/canonical-reasoned.owl" -vv
```

The probe's `results.json` records the individual candidate profile and
HermiT argument lists and exit codes. The script, source distributions,
candidate copies, logs, and reports are session artifacts and may not persist;
their hashes and observations above are the durable documentation, not a
substitute for retaining signed or otherwise approved release evidence.
Retain an approved copy of the input manifest, complete reports, tooling,
and controls in the future governance system before relying on a gate.

No Windows, PowerShell, or Python production runner was implemented or
tested. A future Windows evaluation must verify the same byte identity,
offline catalog resolution, fidelity evidence, control outcomes, timeouts,
and nonzero exit propagation using pinned approved tools and a demonstrably
effective network restriction. Linux `unshare` is not a Windows mechanism.
No production integration is authorized until the contract, tooling,
datatype decisions, evidence retention, and Windows compatibility are
approved.

## Authorized D1-D3 POC: initial implementation and evaluation evidence

This section records the earlier, narrower observer and its historical results.
The later D3 canonical-validation section supersedes its implementation status.

The architecture owner approved D1 evaluation, D2 technical review, and D3
POC implementation within the boundaries recorded above. The implementation
below is a **limited-fragment POC**, not a production gate or a successful
validation of the manufacturing ontology.

### D3: five-gate implementation and outcomes

The standalone [`canonical_validation.py`](../../../kb/ontology_pipeline/canonical_validation.py)
uses a private input snapshot and checks the five gates in order. The
[`CanonicalOwlObserver.java`](../../../kb/ontology_pipeline/CanonicalOwlObserver.java)
compares the loaded OWLAPI model against the source inventory, then checks
the OWL 2 DL profile and invokes HermiT on that same model. It also emits RDF
witnesses for comparison. Results distinguish `PASS`, `FAIL`, `BLOCKED`, and
`NOT_RUN`; a failed prerequisite prevents acceptance of downstream results.
If an observer has already executed downstream checks, their results are
diagnostic and blocked when preservation does not pass.

The fixture-tested preservation implementation recognizes only named
declarations, subclass and disjointness axioms, class assertions, imports, and
IRI or literal annotations. Unsupported statements, restrictions, and
blank-node structures block. The RDF witness treats plain RDF literals as
`xsd:string`. This is not a complete preservation proof for arbitrary OWL.
The experimental manifest is not an authenticated or approved release
baseline; therefore even an otherwise passing input labeled canonical has an
overall `BLOCKED` result. A passing fixture label is not authenticated either.
Network isolation here depends on Linux user and network namespaces; no Windows
or production deployment was evaluated.

| Canonical manufacturing gate | Final POC result | Evidence or limitation |
|---|---|---|
| Source integrity | PASS | Source and catalog bytes match the experimental manifest. |
| Complete local import resolution | PASS | Manufacturing, finance, and quality resolve through the local catalog. |
| Axiom and annotation preservation | BLOCKED | The limited observer rejects an undeclared `dcterms:description` annotation before reaching other unsupported structures. |
| OWL profile | NOT_RUN | Preservation is a prerequisite. Earlier direct canonical diagnostics found 28 DL occurrences. |
| Consistency and named-class satisfiability | NOT_RUN | Profile and preservation prerequisites are not met. |
| **Overall** | **BLOCKED** | Neither fixture success nor a projected result establishes canonical validity. |

For the supported fragment, executable fixtures exercise positive and
negative cases for all five gates, including hash mismatch, unresolved
imports, altered axiom/annotation inventories, an OWL DL profile violation,
inconsistency, and an unsatisfiable named class in both the root and an
import. Other tests cover unsupported constructs, missing tools, timeout,
source mutation, nonzero CLI exits, and missing canonical manifest approval.
With the real backend variables set, the following command exited **0**:

```bash
EVAL=/home/clovi/.copilot/session-state/5c2eaf74-a1f9-4e46-b708-031a95fe1325/files/robot-eval-1.9.11
JAVA=/home/clovi/tools/jdk-17.0.20.1+1-jre/bin/java
CORPUS_POC_JAVA="$JAVA" CORPUS_POC_ROBOT="$EVAL/robot.jar" \
  CORPUS_POC_ECJ="$EVAL/ecj-3.40.0.jar" \
  .venv/bin/python -m pytest -q kb/ontology_pipeline/test_canonical_validation.py \
  kb/ontology_pipeline/test_knowledge_loop.py kb/ontology_pipeline/test_ontology_mosaic.py
```

Result: **35 passed, 22 subtests passed**, with 109 dependency deprecation
warnings. This includes adjacent pipeline tests, not just the new POC tests.
Ruff and Python bytecode compilation also exited 0. Unconfigured backend
fixtures skip, so a run without the three environment variables is not
equivalent evidence.

The final canonical invocation, from the repository root, exited **1**:

```bash
.venv/bin/python kb/ontology_pipeline/canonical_validation.py \
  --manifest kb/ontology_pipeline/manufacturing-validation-manifest.json \
  --root Manufacturing-Domain-Module --java "$JAVA" \
  --robot "$EVAL/robot.jar" --ecj "$EVAL/ecj-3.40.0.jar" \
  > "$EVAL/canonical-poc-final.json"
```

The result JSON SHA-256 was
`842bb5ae8bdf29a8715f78729074b05fd04a1fecfabd2aa546bd0f53ccd86a99`.
The session file is temporary; the outcome and limitations above are the
durable record, not an approved evidence-retention system.

### D1 and D2: isolated candidates

The reproducible candidate generator writes to a new directory outside the
repository and requires the recorded input fingerprints. D1 adds 15
annotation-property declarations and three class declarations, and **omits**
the nine date-range axioms; D2 adds the same declarations but retains every
original graph statement and all nine date ranges. Fixture tests verify those
RDF deltas and unchanged source hashes. Existing IRIs and catalog mappings
are retained. The projection deliberately loses information, so it is
neither a canonical validation nor a demonstrated semantic equivalent.

| Candidate | ROBOT DL profile | HermiT `reason` | Strict merge | Interpretation |
|---|---:|---:|---:|---|
| D1 incomplete projection | 0 | 0 | 1 | Diagnostic result on altered input only; strict-loading failure remains. |
| D2 declarations only | 1, nine date findings | Not evaluated in this run | 1 | Declaration proposal does not resolve datatype or strict-loading issues. |

The D2 proposed additions declare `dcterms:created`, `creator`,
`description`, `license`, and `title` as annotation properties in each
module, and declare the existing manufacturing `ProductionEvent`, `Item`,
and `WorkOrder` classes in quality. These are technically motivated
proposals, not permission to change source. Affected module stewards and
ontology owners must approve canonical edits separately; domain/SME and
architecture review remains necessary for the nine `xsd:date` ranges and
any semantic or datatype decision. No date definition is changed here.

Commands used for the final candidate rerun (the output directories must not
already exist):

```bash
.venv/bin/python kb/ontology_pipeline/evaluate_reasoning_projection.py \
  --root Manufacturing-Domain-Module --output "$EVAL/d1-final"
.venv/bin/python kb/ontology_pipeline/evaluate_reasoning_projection.py \
  --root Manufacturing-Domain-Module --output "$EVAL/d2-final" --declarations-only
for name in d1-final d2-final; do
  D="$EVAL/$name"
  unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" \
    validate-profile --catalog "$D/catalog-v001.xml" --input "$D/mfg.ttl" \
    --profile DL --output "$D/profile.txt"
  unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" \
    merge --strict --catalog "$D/catalog-v001.xml" --input "$D/mfg.ttl" \
    --collapse-import-closure true --output "$D/strict.owl"
done
D="$EVAL/d1-final"
unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" \
  reason --catalog "$D/catalog-v001.xml" --input "$D/mfg.ttl" \
  --reasoner HermiT --output "$D/reasoned.owl"
```

Both generator commands exited 0. Capture each command's exit independently;
the strict and D2 profile nonzero exits are expected observations, not a
successful overall validation.

### Fingerprints, versions, and remaining work

| Artifact | SHA-256 |
|---|---|
| Canonical `mfg.ttl` | `3f4e31bcf1d1b3db84b566d9047ae625ec5ddfebb27b30dc47a03e692817250c` |
| Canonical `quality.ttl` | `8a17dd5b1c925f85c35bf3bbc5b92fe6a2954004b0c6176b21ef735e5c3d08c3` |
| Canonical `finance.ttl` | `b053b8ea4fe34c4f84ab6f6f3a744dfa488d85db6db56eebf0892db60227df8f` |
| Catalog | `b5b8b95da3053dac9e9b56c8b44b9800f666fa68086abfcabecc033352cad4bb` |
| Experimental manifest | `84fbd04247fe3f4238f079bc526b9b8d33cba2dd9dae624547a6e4697aeb0776` |
| D1 manufacturing / quality / finance | `01f4e046c2b37b15a559f2af431c01fb0d4b50721b11ed24e39d0062d2a80dd5` / `e525387d4b4bc4af83e89cb82f82ddaadf1b5b112726c60bf5e90653ef109733` / `7dc133871d9eaf56ac641a759632f0968369c54218a6b631f174a42708047976` |
| D2 manufacturing / quality / finance | `a30aa18a6e95083e0d96b3e6a410ddceb9eca6ac3d389d6014505fbb4a2ab391` / `5760df9106f1cde633d33e5f27198d042826f9f30fb4fc35b668b57dfea36527` / `8672712ed227a9815981799a308d7a356a42b054b47e196b8bd4ed1b672239c7` |
| ROBOT 1.9.11 JAR | `53cd275c8e4c0dad1fc2c1c34174876795cd7d6b6926e1444adcbb0cb3c7ab26` |
| ECJ 3.40.0 JAR | `05cc22a24e7982970f63a405fc6c820bc80b806f27f3c5a6236fc475f8f7152b` |
| OWL observer source | `3f2bc16d46694f0444ebbe581a6b4541c29e5f5b595899ebc413b075d2c36bc5` |
| POC validator source | `f5e4a56c5d7e1987d280ad395dc528f5eef7f8276cdf82cc31bd29223339a536` |
| Candidate generator source | `fa27c00f932986c8246d34613f0a0e9aa9c3c226e9f8fc571c255c2d72daa63b` |

The run used Temurin Java 17.0.20.1+1, Python 3.12.3, RDFLib 7.6.0,
pytest 9.1.1, OWLAPI 4.5.29, and HermiT 1.4.5.456. ECJ's published Maven SHA-1
matched the download; independent signature verification was not established.
The two JAR hashes identify the evaluated bytes, not a supply-chain approval.

The limited POC has fixture evidence, but broader preservation coverage,
approved manifest authority and evidence retention, resolution or approved
blocking exceptions for canonical violations, and independent approval of
canonical changes remain open. The strict-loading failure remains unresolved.
No Windows migration, production integration, or publication is authorized
or implied.

## D3 canonical-validation completion: expanded preservation coverage

This section supersedes the earlier limited-observer results. The POC reads
only the fingerprinted original sources and catalog. It constructs an
independent, explicit inventory from their RDF graphs and compares the
resulting expected OWL axioms, ontology annotations, version IRIs, and
imports against each ontology in the same loaded OWLAPI model used for the
profile check. It requires every source triple to be consumed by a supported
mapping. Unknown, ambiguous, malformed, shared, or otherwise unsupported
structures block instead of being silently dropped. The JSON report includes
the complete source RDF and expected OWL inventories, plus the loaded OWL
axiom and annotation inventories.

Coverage now includes all constructs encountered in the three canonical
modules: named declarations, functional and transitive properties, property
ranges, named subclass axioms, cardinality and object universal restrictions,
the named-class union and its RDF list, and ontology metadata and imports.
For cardinalities, source integer literals are interpreted as nonnegative
integer values for the OWL axiom comparison; each original literal is retained
in the inventory. Plain RDF strings map to `xsd:string`. This is an explicit
mapping with those normalizations, not byte-for-byte identity of an OWL
serialization. No reserialized ontology or projection is used as the
canonical input or as the preservation proof. This implementation is not a
general OWL parser or an independently formal-verified RDF-to-OWL mapping;
other OWL structures still block.

| Module | Original RDF triples | Expected/loaded OWL axioms | Ontology annotations | Imports |
|---|---:|---:|---:|---:|
| Manufacturing | 260 | 152 / 152 | 5 | 2 |
| Quality | 211 | 124 / 124 | 5 | 0 |
| Finance | 256 | 125 / 125 | 5 | 1 |
| **Total** | **727** | **401 / 401** | **15** | **3** |

The inventory includes all 99 subclass-linked restrictions and the quality
union. Two independent executions produced identical complete source
inventories and the same 28 profile findings. The canonical JSON encoding of
the source inventory has SHA-256
`294dbc1515adb962facd1f2b0bc950e08218e20fdd48e8f7c4e1e97c15eb66ac`.
The original source and catalog fingerprints remain those listed above.

| Gate | Result | Meaning |
|---|---|---|
| G1 source integrity | PASS | Original bytes match the experimental manifest; this does not authenticate approval of that manifest. |
| G2 local import closure | PASS | The exact catalog-mapped manufacturing, quality, and finance closure resolves locally. |
| G3 preservation | PASS | All source triples map to the explicitly supported constructs; expected sets and ontology identities match the loaded model, subject to the stated normalizations and mapping limits. |
| G4 OWL 2 DL profile | **FAIL** | The same loaded canonical closure has 28 findings: 15 annotation-property, four class-declaration, and nine datatype occurrences. |
| G5 consistency and named-class satisfiability | NOT_RUN | G4 did not pass; no canonical consistency conclusion is made. |
| **Overall** | **BLOCKED** | The profile failed and manifest release authorization is not established by this POC. |

Reproduce the canonical result using the pinned tools already described in
this document; each command exited **1** because the overall result was
blocked:

```bash
EVAL=/home/clovi/.copilot/session-state/5c2eaf74-a1f9-4e46-b708-031a95fe1325/files/robot-eval-1.9.11
JAVA=/home/clovi/tools/jdk-17.0.20.1+1-jre/bin/java
for run in 1 2; do
  .venv/bin/python kb/ontology_pipeline/canonical_validation.py \
    --manifest kb/ontology_pipeline/manufacturing-validation-manifest.json \
    --root Manufacturing-Domain-Module --java "$JAVA" \
    --robot "$EVAL/robot.jar" --ecj "$EVAL/ecj-3.40.0.jar" \
    > "$EVAL/canonical-g3-final-$run.json"
done
```

The first session report SHA-256 was
`561ef952c66ad8e0502fbceec78143361a944fd2ba6ed0b8d88b57913c3759b0`.
Its temporary paths and execution evidence are not a durable release
repository. The reproducible inventory hash above excludes those paths.
At this run the validator, OWL observer, and test source SHA-256 values were
respectively
`abd852bfcd6fee302f0a12eeae801aa4c5f72fc33bca18a04706a5e9c121ce37`,
`371c6eae8146676ae848349cab5ba8edf7d0c9f65da88d442fd2e43a4d03ad12`, and
`0619c0b239da5daa622964d9030974dc0b7d0c9d844e7beb63484c014b7cb3a5`.
Versions and dependency fingerprints are recorded in the preceding section.

The real-backend regression command from the preceding section exited **0**:
**43 passed, 22 subtests passed**, with 109 dependency deprecation warnings.
Positive coverage includes imported ontology annotations, version and import
identities, object/data restrictions and ranges, and the union. Negative
coverage includes altered or missing source-derived axioms, changed
restriction values, annotations, imports and versions, unsupported
restrictions, source changes, missing tools, and inconsistent/unsatisfiable
fixtures. Repeated source inventory generation is also tested. These fixtures
do not make an arbitrary OWL construct supported. After the lint-only closure
binding adjustment, 11 affected regression cases were rerun and passed.

### D2 proposal for separate approval

The following is a **technical remediation proposal**, not authorization to
edit canonical files. Within the tested strategy of adding declarations to
existing modules without changing imports or semantics, an isolated candidate
needs only eight declarations in `quality.ttl`:

```turtle
dcterms:created a owl:AnnotationProperty .
dcterms:creator a owl:AnnotationProperty .
dcterms:description a owl:AnnotationProperty .
dcterms:license a owl:AnnotationProperty .
dcterms:title a owl:AnnotationProperty .
mfg:ProductionEvent a owl:Class .
mfg:Item a owl:Class .
mfg:WorkOrder a owl:Class .
```

This is smaller than the earlier 18-declaration candidate. The existing
manufacturing and finance entry points import quality through their closures;
quality must also work as its own entry point. On a copied candidate with
exactly these eight added RDF statements and no removed source statements,
the manufacturing and finance DL checks each retained nine datatype findings,
and the quality check retained five; all three exited **1**, with zero
annotation-property and zero class-declaration findings. RDF graph
isomorphism after removing exactly the eight additions confirmed the tested
delta. Eight annotation-declaration module combinations were tested.
Removing any one of the five proposed annotation declarations reintroduced
three annotation findings; removing `ProductionEvent`, `Item`, or `WorkOrder`
reintroduced respectively two, one, or one class finding. This establishes
minimality only for the tested declaration-only strategy and closure, not
for every conceivable ontology redesign or future import graph.

The nine `xsd:date` range findings require a separate datatype and
manufacturing-domain decision. The earlier declared-datatype experiment
suppressed checker output but did not establish OWL datatype-map compliance
or equivalent date semantics; it is **not** submitted as a correction.
Accordingly no complete, semantics-preserving minimum set for OWL 2 DL
compliance has yet been established. Affected module/ontology stewards must
approve any canonical declaration changes; domain/SME and architecture owners
must decide date handling before any datatype or semantic change. Re-run
all five gates after any separately authorized edit. The historical strict
loader failure also remains unresolved and is not waived by this result.

For a reproducible eight-declaration candidate, the following creates a new
directory outside the repository and verifies its graph delta; it does not
change the source. It uses `$EVAL` and `$JAVA` defined above:

```bash
D="$EVAL/d2-eight-declarations-rerun"
.venv/bin/python - "$D" <<'PY'
import shutil, sys
from pathlib import Path
from rdflib import OWL, RDF, URIRef
from rdflib.compare import isomorphic
sys.path.insert(0, "kb/ontology_pipeline")
from canonical_validation import _graph

destination = Path(sys.argv[1])
destination.mkdir(exist_ok=False)
source = Path("Manufacturing-Domain-Module")
shutil.copyfile(source / "catalog-v001.xml", destination / "catalog-v001.xml")
for name in ("mfg", "quality", "finance"):
    graph = _graph(source / f"{name}.ttl", "turtle")
    additions = set()
    if name == "quality":
        additions.update((URIRef("http://purl.org/dc/terms/" + term), RDF.type, OWL.AnnotationProperty)
                         for term in ("created", "creator", "description", "license", "title"))
        additions.update((URIRef("https://purl.org/wmthompson/mfg#" + term), RDF.type, OWL.Class)
                         for term in ("ProductionEvent", "Item", "WorkOrder"))
    assert not any(triple in graph for triple in additions)
    for triple in additions:
        graph.add(triple)
    graph.serialize(destination / f"{name}.ttl", format="nt", encoding="utf-8")
    check = _graph(destination / f"{name}.ttl", "turtle")
    for triple in additions:
        check.remove(triple)
    assert isomorphic(check, _graph(source / f"{name}.ttl", "turtle"))
PY
for name in mfg quality finance; do
  unshare --user --map-root-user --net timeout 120s "$JAVA" -jar "$EVAL/robot.jar" \
    validate-profile --catalog "$D/catalog-v001.xml" --input "$D/$name.ttl" \
    --profile DL --output "$D/$name-profile.txt"
done
```

The candidate was diagnostic only. The canonical files, ERP schema, harness,
production configuration, and publication state were not changed.

## G4–G5 completion review: declaration approval and date architecture

### D2 source-edit submission and approval

**Formal approval recorded, 2026-12-27:** William Thompson, Corpus
Architecture Owner, responded to the outstanding D2 and POC projection-scope
requests: “Please conmsider this formal approval.” This authorizes the eight
specified declaration additions and separate projection-scoped POC
validation. It does not authorize date-range changes, treating projected
results as canonical results, production integration, or publication.
The submission and earlier pending status below are retained as history.

William's request authorizes this work and expressly requires **formal D2
source-edit approval to be recorded before canonical changes**. The
eight-declaration candidate in the preceding section is submitted for that
separate approval; this record does not treat the request to submit it as
the approval itself. No canonical source has been edited for this task.

**Requested authorization:** add exactly the five `dcterms` annotation
property declarations and the three existing manufacturing class declarations
shown in the preceding D2 proposal, to `quality.ttl`, with no other RDF
changes. Preserve all ontology and term IRIs, version IRIs, existing
statements, catalog entries, imports, and all nine `xsd:date` ranges.
The architecture owner and affected ontology/module stewards should record
the source-edit approval and technical review. After approval, compare the
canonical pre/post graphs for exactly those eight additions, update the
experimental fingerprint baseline for the changed source with provenance,
rerun G1–G4 on each applicable closure, and do not claim G5 unless G4 passes.
Manifest release approval remains a separate governance requirement.

The isolated eight-declaration candidate previously reduced the manufacturing
closure's **28** DL findings to **nine**; it did not resolve G4. The three
class declarations preserve the existing manufacturing IRIs and do not add
subclass relationships. The five property declarations type existing
annotation IRIs; the tested scope relies on the current import closure and
must be rechecked if imports change.

### Date architecture comparison

The [OWL 2 datatype map](https://www.w3.org/TR/owl2-syntax/#Datatype_Maps)
contains `xsd:dateTime` and `xsd:dateTimeStamp`, but not `xsd:date`.
XML Schema's [`date` datatype](https://www.w3.org/TR/xmlschema11-2/#date)
is nevertheless a legitimate RDF datatype. These nine range axioms are
present in the canonical model; the repository evidence does not establish
the corresponding live ERP fields' timezone, missing-value, lexical, or
business semantics.

| Criterion | A. Canonical OWL 2 DL with preserved date semantics | B. Canonical RDF plus separate DL reasoning representation |
|---|---|---|
| Canonical authority | Retains a single canonical artifact, but requires a demonstrated semantics-preserving date representation or compatible validation strategy. | Preserves canonical RDF, all nine date range axioms, existing IRIs, and source authority unchanged. |
| Date fidelity | No demonstrated correction preserves the existing `xsd:date` value semantics and consumer behavior while satisfying the selected OWL 2 DL checker. An `xsd:dateTime` or string replacement is not automatically equivalent. | The tested projection **omits** the nine date ranges; it does not preserve their OWL constraints. Date semantics require separately specified and tested validation, and may not be fully captured by that validation. |
| OWL compatibility | Original canonical closure remains outside the selected DL profile until an approved solution is demonstrated. Merely declaring `xsd:date` is not established as standards-compatible; the date-literal control still failed. | The tested projection passes the selected DL profile and HermiT checks in isolation. That does not change the canonical DL failure or prove canonical consistency. |
| Validation coverage | Potentially strongest unified coverage, but currently blocked by datatype compatibility and the missing semantic/consumer decision. | Can check the retained projected axioms and separately validate date data; neither SHACL nor the projection alone proves equivalent OWL semantics. Any complement must define scope, inference, missing/invalid values, timezones, and limitations. |
| Corpus fit | Avoids an additional representation if a genuinely compatible, approved design is found, but risks changing authoritative date semantics and existing mappings. | Preserves canonical authority and aligns with the approved D1 evaluation, at the cost of transformation governance, lineage, separate outcomes, and incomplete logical coverage. |

**Recommendation for decision:** continue evaluating B as a separately
governed **diagnostic** representation, preserving the original RDF and
date-only semantics. It is the less disruptive candidate given current
evidence, but the tested lossy projection is not a proposed replacement for
canonical validation and is not approved for production or publication.
Keep A open for a future date-preserving design backed by datatype,
domain/SME, mapping, and consumer evidence. Neither option currently
establishes that the canonical source is OWL 2 DL compliant.

Changing the G4 acceptance scope from the canonical closure to a projection
requires a **new explicit decision** by the Corpus Architecture Owner and
ontology-validation owners, with affected domain/SME, mapping/consumer, and
release owners reviewing the loss of coverage. It would also require an
approved manifest, deterministic source-to-projection lineage and delta,
complete import and axiom-preservation checks for the declared scope, pinned
compatible tools, independent date-validation criteria, positive and negative
fixtures, and evidence retention. Report canonical G4 as **FAIL** while it
fails; report projection profile and logic separately. A separately
approved composite acceptance policy could specify what partial result is
acceptable, but cannot relabel a projection pass as canonical OWL 2 DL
compliance or full canonical consistency.

### Same-model projected reasoning evaluation — diagnostic only

As an evaluation authorized by D1, the existing fingerprinted D1 candidate
was run twice through the standalone POC against the same candidate closure.
This is **not** approval to change G4 and is **not canonical G5**. The
candidate adds 18 technical declarations and omits exactly the nine canonical
date-range triples enumerated in its transformation evidence. The three
ontology IRIs and their import declarations are unchanged. The POC's
`fixture` manifest label was used to run this isolated test; it does not
authenticate fixture provenance or confer approval.

| Scope | G1 | G2 | G3 | G4 | G5 | Overall interpretation |
|---|---|---|---|---|---|---|
| Unchanged canonical manufacturing closure | PASS | PASS | PASS | **FAIL**, 28 findings | NOT_RUN | **BLOCKED**; no canonical consistency claim. |
| Isolated D1 candidate, both diagnostic runs | PASS | PASS | PASS | PASS | PASS | Only the incomplete candidate is consistent and has no unsatisfiable named classes under the tested HermiT/OWLAPI configuration. |

For both candidate runs, the observer confirmed the three ontology identities
and their exact imports, matched the supported source inventory against its
loaded OWL model, checked OWL 2 DL, and then used HermiT on that same model.
The loaded-model result was `consistent: true` and `unsatisfiable: []`. The
source-inventory SHA-256 was
`f9b2fb9fb3980dbfb219241a0fdcd23a678a3adb81c15441c5033711934c1223`
in both runs. These are TBox-level diagnostics with no real ERP data, not
evidence that the omitted date constraints hold.

The selected real-backend regression command below exited **0**: **9 passed,
19 deselected**. It covers canonical profile failure, a supported positive
fixture with imports/restrictions, a profile-negative fixture, an inconsistent
fixture, unsatisfiable classes in the root and an import, and source/projection
mutation and declaration controls. These negative fixtures exercise the
mechanism, not the unmodified canonical closure's blocked G5.

```bash
EVAL=/home/clovi/.copilot/session-state/5c2eaf74-a1f9-4e46-b708-031a95fe1325/files/robot-eval-1.9.11
JAVA=/home/clovi/tools/jdk-17.0.20.1+1-jre/bin/java
CORPUS_POC_JAVA="$JAVA" CORPUS_POC_ROBOT="$EVAL/robot.jar" \
  CORPUS_POC_ECJ="$EVAL/ecj-3.40.0.jar" \
  .venv/bin/python -m pytest -q kb/ontology_pipeline/test_canonical_validation.py \
  -k 'canonical_manufacturing or restrictions_ranges_union or owl_profile_violation or inconsistent_ontology or unsatisfiable_named_class or projection_is_deterministic or projection_rejects_changed or declaration_candidate'
```

Additional executable controls run the isolated manufacturing projection
itself through all five POC checks. The unchanged projection passes; adding
synthetic disjoint-class assertions produces an inconsistent candidate, and
adding a synthetic subclass of two disjoint classes produces an
unsatisfiable named class. In both negative controls the candidate's G1–G4
pass and G5 fails as expected. The additions are made only to temporary
projection copies and do not change the canonical modules. This command
exited **0** with **3 passed, 28 deselected**:

```bash
CORPUS_POC_JAVA="$JAVA" CORPUS_POC_ROBOT="$EVAL/robot.jar" \
  CORPUS_POC_ECJ="$EVAL/ecj-3.40.0.jar" \
  .venv/bin/python -m pytest -q kb/ontology_pipeline/test_canonical_validation.py \
  -k projected_manufacturing_reasoner_controls
```

The test source SHA-256 for this run was
`8c93733982aa8c959e9f4304cc2f3dfd009282abd6a699da67d9bd48ab655c4b`.
These are projection diagnostics, not canonical G5 acceptance.

Reproduce the two candidate runs below after generating `$EVAL/d1-final` by
the earlier D1 commands. The wrapper labels the candidate explicitly and
retains its source/transform evidence; a fixture-scope `PASS` inside it is
not publication or canonical approval. Each diagnostic run returned all five
candidate statuses as `PASS`; the script exited **0**.

```bash
.venv/bin/python - "$EVAL" "$JAVA" <<'PY'
import hashlib, json, sys
from pathlib import Path
sys.path.insert(0, "kb/ontology_pipeline")
import canonical_validation as validation

base, java = Path(sys.argv[1]), Path(sys.argv[2])
projection = base / "d1-final"
evidence = json.loads((projection / "projection-evidence.json").read_text())
manifest = json.loads(Path("kb/ontology_pipeline/manufacturing-validation-manifest.json").read_text())
manifest["scope"] = "fixture"
for doc in manifest["ontologies"]:
    digest = hashlib.sha256((projection / doc["path"]).read_bytes()).hexdigest()
    if digest != evidence["projection_sha256"][doc["path"]]:
        raise RuntimeError("Projection fingerprint mismatch")
    doc["sha256"] = digest
catalog = hashlib.sha256((projection / manifest["catalog"]["path"]).read_bytes()).hexdigest()
if catalog != evidence["catalog_sha256"]:
    raise RuntimeError("Catalog fingerprint mismatch")
manifest["catalog"]["sha256"] = catalog
for run in (1, 2):
    report = validation.validate(manifest, projection, java=java,
                                 robot=base / "robot.jar", ecj=base / "ecj-3.40.0.jar")
    wrapper = {
        "scope": "isolated D1 projection diagnostic; not canonical validation or semantic equivalence; fixture label is a POC mechanism only",
        "source_and_transformation": evidence,
        "report": report,
    }
    (base / f"projection-five-gate-diagnostic-{run}.json").write_text(
        json.dumps(wrapper, indent=2) + "\n", encoding="utf-8"
    )
    print(run, report["overall"], {gate: report["gates"][gate]["status"] for gate in validation.GATES})
    if any(report["gates"][gate]["status"] != "PASS" for gate in validation.GATES):
        raise SystemExit(1)
PY
```

The two temporary diagnostic report SHA-256 values were
`df0ebf22c8b70e380f662d64fc4522c7fcd3e066d970bbd39ab475f679de616d`
and `8cb9407435128d434016bbf194dc09f27355aac6dfd824eaadc01cc7639a0514`.
Their hashes differ because execution paths and run evidence are not the
stable inventory; the candidate inventory hash above matched. Tool versions,
JAR fingerprints, source hashes, and the nine affected property IRIs are
recorded in the preceding evaluation. Session files are temporary and are not
an approved release evidence store.

**Historical completion status at that evaluation:** G1–G3 passed for the
original baseline; canonical G4/G5 were blocked. The subsequent formal
approval and results are recorded below. No production readiness, canonical
logical consistency, Windows migration, or publication was asserted.

## Results after formal approval

The approved eight declarations have been added to the canonical quality
module. A pre-change RDF graph and the modified graph were compared after
removing exactly those additions: they are isomorphic. Thus no other RDF
statements, ontology IRIs, imports, existing relationships, or date ranges
were changed by this edit. The quality file's SHA-256 changed from
`8a17dd5b1c925f85c35bf3bbc5b92fe6a2954004b0c6176b21ef735e5c3d08c3`
to `694be4b1f769d6301394eb744509bebac64e033af35da8c37ed3070abd446be4`.
The other two modules and catalog retain their earlier fingerprints. The
experimental manifest and projection generator were updated to this
baseline; neither is an authenticated production release manifest.

| Scope | G1 | G2 | G3 | G4 | G5 | Overall |
|---|---|---|---|---|---|---|
| Updated canonical manufacturing closure | PASS | PASS | PASS | **FAIL:** nine `xsd:date` ranges | NOT_RUN | **BLOCKED** |
| Separately approved projection POC | PASS | PASS | PASS | PASS | PASS | **BLOCKED:** the runner cannot independently authenticate projection lineage or authorization |

The canonical report now contains **nine**, not 28, OWL 2 DL occurrences;
all nine concern the unchanged `xsd:date` ranges. Its source inventory
contains 735 RDF triples, 409 expected/loaded axioms, 15 ontology
annotations, and three imports. The stable inventory SHA-256 is
`aade79984d8946f7c8d9e7e07c912c946cd7a078b6facd349cdadeac2cb13102`.
G5 is not run against that canonical closure because G4 fails.

The projection POC was generated twice from the new canonical fingerprints.
It removes the same nine date-range axioms, adds five annotation-property
declarations in manufacturing and five in finance, and leaves the newly
approved quality declarations unchanged. The actual additions and removed
ranges are recorded per module in its transformation evidence. Both
generated outputs had identical module fingerprints. On each, the
same-model OWLAPI profile check and HermiT run passed: consistency was true,
the named unsatisfiable-class list was empty, and all three original ontology
identities and import declarations matched. These results cover the
projection only, not the omitted date constraints or full canonical
consistency.

The validator now accepts an explicitly labeled `projection` scope rather
than labeling this candidate a fixture. Even with the owner's formal POC
approval, a caller-supplied scope and manifest do not independently establish
approved lineage or authorization. The runner therefore reports individual
projection gates and keeps the overall result `BLOCKED`. Establishing
machine-verifiable provenance/authorization and any production acceptance
policy remains separate work; a projection profile pass does not erase the
canonical failure.

The real-backend regression command previously shown exited **0** with
**46 passed, 22 subtests passed**, and 109 dependency deprecation warnings.
After adding an explicit projection-label assertion, six targeted canonical
and projection cases were rerun and passed. Projection-specific positive,
inconsistency, and unsatisfiable-class controls were included. Ruff, Python
compilation, and `git diff --check` passed.

To reproduce the canonical check, use the canonical invocation above with the
updated manifest. It exited **1**; the final report's SHA-256 was
`3e4793aa98288e48424991536125fb93f5cb906f3bfb4ec34a93996fffe00965`.
To regenerate the two projection candidates from the updated source, use
new output directories outside the repository:

```bash
EVAL=/home/clovi/.copilot/session-state/5c2eaf74-a1f9-4e46-b708-031a95fe1325/files/robot-eval-1.9.11
JAVA=/home/clovi/tools/jdk-17.0.20.1+1-jre/bin/java
for run in 1 2; do
  .venv/bin/python kb/ontology_pipeline/evaluate_reasoning_projection.py \
    --root Manufacturing-Domain-Module --output "$EVAL/d1-approved-$run"
done
```

For each candidate, derive a temporary manifest from the checked-in
experimental manifest, set `scope` to `projection`, and replace the
ontology and catalog hashes with the candidate hashes verified against its
`projection-evidence.json`. The following runs the same observer and reasoner
on each candidate, separately from canonical validation:

```bash
.venv/bin/python - "$EVAL" "$JAVA" <<'PY'
import hashlib, json, sys
from pathlib import Path
sys.path.insert(0, "kb/ontology_pipeline")
import canonical_validation as validation

base, java = Path(sys.argv[1]), Path(sys.argv[2])
for run in (1, 2):
    candidate = base / f"d1-approved-{run}"
    evidence = json.loads((candidate / "projection-evidence.json").read_text())
    manifest = json.loads(Path("kb/ontology_pipeline/manufacturing-validation-manifest.json").read_text())
    manifest["scope"] = "projection"
    for doc in manifest["ontologies"]:
        digest = hashlib.sha256((candidate / doc["path"]).read_bytes()).hexdigest()
        if digest != evidence["projection_sha256"][doc["path"]]:
            raise RuntimeError("Projection fingerprint mismatch")
        doc["sha256"] = digest
    catalog = hashlib.sha256((candidate / manifest["catalog"]["path"]).read_bytes()).hexdigest()
    if catalog != evidence["catalog_sha256"]:
        raise RuntimeError("Catalog fingerprint mismatch")
    manifest["catalog"]["sha256"] = catalog
    report = validation.validate(manifest, candidate, java=java,
                                 robot=base / "robot.jar", ecj=base / "ecj-3.40.0.jar")
    wrapper = {
        "scope": "separately approved projection POC; not canonical validation or semantic equivalence",
        "source_and_transformation": evidence,
        "report": report,
    }
    (base / f"projection-approved-{run}.json").write_text(
        json.dumps(wrapper, indent=2) + "\n", encoding="utf-8"
    )
    statuses = {gate: report["gates"][gate]["status"] for gate in validation.GATES}
    print(run, report["overall"], statuses)
    if any(status != "PASS" for status in statuses.values()) or report["overall"] != "BLOCKED":
        raise SystemExit(1)
PY
```

Both projection runs reported all five gates `PASS` and overall `BLOCKED`.
Their stable source-inventory SHA-256 was
`f9b2fb9fb3980dbfb219241a0fdcd23a678a3adb81c15441c5033711934c1223`.
Session report hashes were
`f2019e18c25c7ec623f606a0da08c6f1fc46c507799f5d47a81bc735f5e0ace6`
and `63599c9ed1ce6b4d27ea499df702872d8dd0bf1b83a008aa8d821dfa932fb9f2`.
These session files are temporary, not an approved evidence store.

Date semantics still require domain/SME and architecture decisions; the
canonical `xsd:date` ranges remain intact. No Windows migration, ERP schema
change, production integration, publication, or full canonical consistency
claim is authorized or implied.

## 2026-12-27 — Independent projection-lineage POC

**Decision disposition.** William Thompson approved the proposed
projection-scoped POC work and acceptance boundary: technical lineage,
projection G4 and G5 must pass; all nine omitted date-range axioms must be
identified; canonical G4 failure and G5 `NOT_RUN` must stay separate. This
does not authorize publication, production use, or a canonical compliance
claim. Approval of the POC boundary is not independently authenticated by
the validator as approval of the exact source baseline and recipe.

**Implementation.** `projection_lineage.py` independently reconstructs the
specified RDF transformation rather than calling the generator. It pins the
experimental source manifest, verifies source bytes and both local catalog
closures, enumerates supported source and projected OWL inventories, and
compares each complete RDF graph modulo blank-node identity. Its report lists
preserved, added and omitted axioms, ontology annotations, imports and
versions. It rejects mismatched recipe parameters, evidence, output bytes,
unexpected graph changes, and missing inputs. The validator supplies the
verified private projection snapshot to the same OWLAPI model used for
profile checking and HermiT, and rechecks input and evidence hashes after
observation. These are technical checks, not authentication of the operator,
approval, or the generator's self-reported executable identity.

The recipe removes exactly the nine canonical `xsd:date` ranges listed in
the earlier inventory. It also adds ten existing DCTERMS annotation-property
declarations: five in `mfg.ttl` and five in `finance.ttl`. No other RDF
change was accepted. Canonical files were not edited by this evaluation.

**Observed results.** Both commands below returned exit 1, correctly reflecting
overall `BLOCKED` rather than a passing release:

| Scope | G1 integrity | G2 imports | G3 preservation | G4 OWL 2 DL | G5 HermiT | Overall |
|---|---|---|---|---|---|---|
| Canonical | PASS | PASS | PASS | FAIL: nine date ranges | NOT_RUN | BLOCKED |
| Projection | PASS | PASS | PASS | PASS | PASS | BLOCKED |

Projection lineage checks `source_integrity`, `imports`, `transformation`,
`evidence`, and `reasoner_input` each reported `PASS`; `approval` reported
`BLOCKED`. In particular, a POC acceptance decision exists, but this
implementation has no independently authenticated approval record binding
that decision to the exact baseline and transformation. It must not infer one
from caller-supplied JSON. A successful projection still omits date-range
axioms and cannot prove canonical logical consistency. G5 checks ontology
consistency and named-class satisfiability in the projected closure.

**Reproducibility.** The actual run used Python 3.12.3, RDFLib 7.6.0, ROBOT 1.9.11's
OWLAPI 4.5.29 and HermiT 1.4.5.456, ECJ 3.40.0, and Temurin Java
17.0.20.1+1. The ROBOT distribution supplies the OWLAPI/HermiT classes;
the POC invokes its Java observer rather than the ROBOT CLI. The following
commands are from the repository root; the output directory was new and
outside the repository. The manifest is derived from candidate bytes, not
accepted as independent proof of their lineage:

```bash
RUN=/home/clovi/.copilot/session-state/5c2eaf74-a1f9-4e46-b708-031a95fe1325/files/projection-lineage-20261227
EVAL=/home/clovi/.copilot/session-state/5c2eaf74-a1f9-4e46-b708-031a95fe1325/files/robot-eval-1.9.11
JAVA=/home/clovi/tools/jdk-17.0.20.1+1-jre/bin/java
mkdir "$RUN"
.venv/bin/python kb/ontology_pipeline/evaluate_reasoning_projection.py \
  --root Manufacturing-Domain-Module --output "$RUN/projection" > "$RUN/generator-stdout.json"
.venv/bin/python - "$RUN" <<'PY'
import hashlib, json, sys
from pathlib import Path
base = Path(sys.argv[1])
manifest = json.loads(Path("kb/ontology_pipeline/manufacturing-validation-manifest.json").read_text())
manifest["scope"] = "projection"
for item in [manifest["catalog"], *manifest["ontologies"]]:
    item["sha256"] = hashlib.sha256((base / "projection" / item["path"]).read_bytes()).hexdigest()
(base / "projection-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
PY
.venv/bin/python kb/ontology_pipeline/canonical_validation.py \
  --manifest kb/ontology_pipeline/manufacturing-validation-manifest.json \
  --root Manufacturing-Domain-Module --java "$JAVA" \
  --robot "$EVAL/robot.jar" --ecj "$EVAL/ecj-3.40.0.jar" > "$RUN/canonical-report.json"
.venv/bin/python kb/ontology_pipeline/canonical_validation.py \
  --manifest "$RUN/projection-manifest.json" --root "$RUN/projection" \
  --projection-source Manufacturing-Domain-Module --java "$JAVA" \
  --robot "$EVAL/robot.jar" --ecj "$EVAL/ecj-3.40.0.jar" > "$RUN/projection-report.json"
```

For a rerun choose a new `RUN` directory; do not overwrite existing evidence.
These paths are session-local, not an approved evidence store. The report
hashes include transient observer paths and are run-specific:

| Artifact | SHA-256 |
|---|---|
| Experimental canonical manifest | `9f7c68da5dce9e336dcc51f3d2e1b2389c6123e013477e9c1b1314e6c62e9d86` |
| Source `mfg.ttl` | `3f4e31bcf1d1b3db84b566d9047ae625ec5ddfebb27b30dc47a03e692817250c` |
| Source `quality.ttl` | `694be4b1f769d6301394eb744509bebac64e033af35da8c37ed3070abd446be4` |
| Source `finance.ttl` | `b053b8ea4fe34c4f84ab6f6f3a744dfa488d85db6db56eebf0892db60227df8f` |
| Source and projection catalog | `b5b8b95da3053dac9e9b56c8b44b9800f666fa68086abfcabecc033352cad4bb` |
| Projection `mfg.ttl` | `01f4e046c2b37b15a559f2af431c01fb0d4b50721b11ed24e39d0062d2a80dd5` |
| Projection `quality.ttl` | `e525387d4b4bc4af83e89cb82f82ddaadf1b5b112726c60bf5e90653ef109733` |
| Projection `finance.ttl` | `7dc133871d9eaf56ac641a759632f0968369c54218a6b631f174a42708047976` |
| Generator, self-reported by evidence | `8d395ab6dddaf7e772f79e59249eb228099949ebcc680d2bf044d921574d4327` |
| Independent verifier | `7e931636041aa55f8a25e415ca1eb9801b5661c9b6f130d45196b1d95e2d8e49` |
| Validation runner | `d7b851e396c480f4a4673b1afb35f4f929e2ec3bdbd2d8d07fbfd3438998885c` |
| Java executable | `f5aed21d3a0b0f4b05d3a3f9fe71263916d5bc0d47b53aa52a3340b90f0b4805` |
| ROBOT JAR | `53cd275c8e4c0dad1fc2c1c34174876795cd7d6b6926e1444adcbb0cb3c7ab26` |
| ECJ JAR | `05cc22a24e7982970f63a405fc6c820bc80b806f27f3c5a6236fc475f8f7152b` |
| Canonical report | `0a07b960567129c797b2e7a09904b1a510efcbda33cacb828246def0328a3f6d` |
| Projection report | `01d787ba79f8de4887d0a0f52a619f3ee1d9ee38bce6919527f2b891cecb3413` |

**Regression evidence.** With `EVAL` and `JAVA` as above, the complete
real-backend suite was run before the final reasoner-status refinement:

```bash
CORPUS_POC_JAVA="$JAVA" CORPUS_POC_ROBOT="$EVAL/robot.jar" \
  CORPUS_POC_ECJ="$EVAL/ecj-3.40.0.jar" \
  .venv/bin/python -m pytest -q kb/ontology_pipeline/test_canonical_validation.py
```

Result: 45 passed. After the refinement, the offline lineage and
missing-evidence selectors were rerun:

```bash
.venv/bin/python -m pytest -q kb/ontology_pipeline/test_canonical_validation.py \
  -k 'lineage or projection_validator_requires_evidence'
```

Result: 13 passed, 37 deselected. These cover graph additions, removals,
changed dates and imports; missing, altered and inconsistent evidence;
wrong recipe, parameters or generator claim; and changed canonical input.
The final real-backend binding checks used:

```bash
CORPUS_POC_JAVA="$JAVA" CORPUS_POC_ROBOT="$EVAL/robot.jar" \
  CORPUS_POC_ECJ="$EVAL/ecj-3.40.0.jar" \
  .venv/bin/python -m pytest -q kb/ontology_pipeline/test_canonical_validation.py \
  -k 'verified_projection_is_bound or missing_reasoner_result or projection_input_changes'
```

Result: 6 passed, 44 deselected. These exercise the verified observer
snapshot, a missing reasoner result, and changes to source, projection,
evidence, or snapshot after observation.

**Limitations.** The manifest and recipe pins are an experimental trust
anchor, not an independently approved release manifest. The generator hash
is a claim in evidence, not proof of process execution. The checker shares
the validator's RDFLib parser, closure resolver, and supported-construct
inventory; it is independent of the generator, not an independent RDF/OWL
implementation. The observer separately checks its loaded OWL axioms,
annotations and imports. The trusted local filesystem and process are not
protected against deliberate alter-and-restore races. The optional SQLMesh
external-model drift check remains a separate structural-lineage gap:
available Python environments lacked `ruamel.yaml`; this does not change
the projection or canonical outcomes.
