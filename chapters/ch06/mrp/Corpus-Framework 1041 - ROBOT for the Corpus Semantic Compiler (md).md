**ROBOT for the Corpus Semantic Compiler**

A six-page architectural and implementation primer \| Working reference \| 25 December 2026

1. # **Executive orientation**

ROBOT is a Java-based command-line toolkit for OWL ontology workflows. Its most relevant Corpus roles are OWL profile validation, logical reasoning, ontology quality checks, and import-aware processing. It is not a replacement for Ontop, SQLGlot, pySHACL, RDFLib, SQLMesh, or the existing VS Code/GitHub Copilot harness. \[1\]

The Scharffe-inspired architecture emphasizes a semantic compiler: agents propose artifacts; deterministic tools examine them; review and publication remain separate decisions. Corpus already has portions of that architecture. ROBOT is a candidate addition at the ontology logical integrity boundary, not a new orchestration layer.

## **Evidence baseline from Terra**

* Manufacturing-Domain-Module/mfg.ttl, quality.ttl, and finance.ttl now reportedly parse on disk withRDFLib after targeted formatting corrections; graph comparisons reportedly preserved intended statements and imports.

* ROBOT was not on the inspected environment PATH and was not executed. A general cross-moduleconsistency and named-class satisfiability gate was not found.

* OWL-RL fixture classification, selected SHACL checks, SQLGlot drift checks, and Ontop validation exist innarrower scopes. Import resolution and OWL consistency remain unverified.

Decision posture: This document is a technical primer and proposed evaluation plan. It does not authorize installation, production publication, ERP access, or enforcement changes.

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

ROBOT documents ELK as a fast reasoner for the OWL 2 EL subset, and HermiT as another supported reasoner. ROBOT defaults to ELK when none is specified. \[3\] Terra observed intended constructs in the manufacturing files that make ELK alone an insufficient assumption. HermiT is a candidate, not yet a verified choice.

The proper sequence is: (1) resolve the intended import closure; (2) check OWL 2 DL/profile compliance; (3) inventory constructs; (4) run a reasoner that supports the actual axioms; (5) compare expected inferences and negative cases. Profile compliance and reasoner completeness are separate questions.

## **Important failure semantics**

ROBOT reason reports a nonzero exit on detected inconsistency or unsatisfiable classes; verify defaults to a nonzero exit for rule violations; report defaults to failure for ERROR-level findings. An orchestration wrapper must also detect missing tools, import errors, timeouts, and incomplete output as failures, not as clean passes. \[3-5\]

4. # **A scoped, non-production evaluation**

These are illustrative commands for a future approved evaluation, not commands already run in Corpus. Use pinned ROBOT and Java versions, a designated local catalog, and an isolated output directory. The exact ontology entry point and catalog behavior must be confirmed.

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

* Not established: ROBOT installation, successful reasoning, complete import resolution, OWL profile,enforcement, or production authorization.

* Not changing: Copilot harness, SQLMesh, Ontop, SHACL, existing directory structure, source ERP schema,or PII/security boundaries.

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

They are not independent tests performed for this primer.