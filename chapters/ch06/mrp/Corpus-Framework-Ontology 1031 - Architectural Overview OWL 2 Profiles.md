Here is a ~6-page architectural reference tailored directly to your Corpus semantic layer, ontology pipeline, and the 2026-12-26 ROBOT/HermiT evaluation findings. It maps OWL 2 profiles (EL, QL, RL, DL, Full) onto your exact separation of concerns—structural catalog (erp-schema.ttl), Ontology Mosaic (work-order-mosaic.ttl), domain modules (mfg.ttl, quality.ttl, finance.ttl), Ontop OBDA mappings, and CI/CD governance gates—while addressing the specific profile and tooling blockers identified in your repository. [1]

Removed colon from file name.

1. Architectural Baseline: OWL 2 Profiles in the Corpus Semantic Layer

In the Corpus architecture, an ontology is not a single monolithic graph. Instead, it is partitioned across distinct semantic boundaries, each serving a different computational engine and governance posture: [1]
1. The Structural Semantic Layer (erp-schema.ttl, erp-views.ttl): Captures tables, columns, primary keys, and foreign keys from the authoritative Infor VISUAL SQL Server catalog via SQLMesh metadata.
2. The Ontology Mosaic (work-order-mosaic.ttl): Expresses discriminator semantics (TYPE = 'M' vs. TYPE = 'W'), conditional join metadata (WORK_ORDER.BASE_ID vs. PART.ID), and SHACL shapes without mutating catalog foreign keys.
3. The Domain Modules (mfg.ttl, quality.ttl, finance.ttl, mfg-unified.ttl): Define rich manufacturing, quality, finance, and planning semantics (ManufacturingWorkOrder, ProductionEvent, Inspection, NCR).
4. The Execution & Governance Toolchain: Virtualized OBDA (Ontop), rule-based fixture classification (OWL-RL), closed-world data validation (pySHACL), SQL AST analysis (SQLGlot), and candidate logical verification (ROBOT + HermiT / ELK). [1]
Because OWL 2 EL, QL, and RL are distinct, non-hierarchical profiles rather than nested levels of a single ladder, no single profile can serve all four layers simultaneously. [1]

OWL 2 Profile	Underlying Logic	Complexity Guarantee	Primary Corpus Pipeline Role	Target Corpus Artifacts
OWL 2 QL
	\(\text{DL-Lite}_{R}\)	AC⁰ data complexity (LogSpace)	Virtual OBDA Query Rewriting: Translates SPARQL queries into SQL JOIN and UNION operations over Infor VISUAL tables without materializing triples.	erp-schema.ttl, erp-views.ttl, Ontop showcase & pegging vocabularies (mto-pegging.ttl)
OWL 2 EL
	\(\mathcal{EL}^{++}\)	PTime combined complexity	High-Speed Taxonomic Classification: Classifies large partonomies, BOM structures, and planning hierarchies in milliseconds using ELK.	planning-semantics.ttl, mrp-minimal-candidate.owl.ttl (subject to profile verification)
OWL 2 RL
	Description Logic Programs (DLP)	PTime data complexity	Materialized Rule & Action Validation: Forward-chains class-by-attribute-value discriminators (owl:hasValue) and property chains over materialized/transient graphs.	work-order-mosaic.ttl (fixture tests & Librarian action validator)
OWL 2 DL
	\(\mathcal{SROIQ}(\mathcal{D})\)	N2ExpTime-complete	Offline Design-Time Governance: Verifies global logical consistency and named-class satisfiability via HermiT in CI/CD before publication.	mfg.ttl closure (quality.ttl, finance.ttl), mfg-unified.ttl
OWL 2 Full
	RDF-Based Semantics	Undecidable	Prohibited in Automated Gates: Occurs accidentally when annotation properties, datatypes, or cross-module classes lack explicit declarations.	None (treated as a profile gate failure)


2. Profile Mechanics Mapped to Corpus Modules


2.1 OWL 2 QL — Virtualizing the Authoritative ERP Schema

In Corpus, Ontop connects relational structures in SQL Server to ontology terms via explicit R2RML/OBDA source queries. For Ontop to rewrite SPARQL queries into SQL without falling back or dropping axioms, the TBox exposed to Ontop must adhere to OWL 2 QL. [1]
• Why QL Fits erp-schema.ttl: Generated table and column vocabularies primarily consist of class declarations, object/datatype properties, subclass hierarchies (rdfs:subClassOf), and foreign-key-backed object properties. [1]
• Critical QL Boundaries for Infor VISUAL:
	• Permitted: rdfs:subClassOf, rdfs:subPropertyOf, owl:inverseOf (e.g., traversing between WORK_ORDER and PART in either direction), owl:SymmetricObjectProperty, owl:DisjointClasses, and existential quantification only on the right-hand side (:WorkOrder rdfs:subClassOf [ owl:onProperty :hasPart ; owl:someValuesFrom :Part ]).
	• Forbidden in QL:
		• Literal value restrictions (owl:hasValue) such as TYPE = 'M' or TYPE = 'W' class discriminators—these must be pushed down into the SQL WHERE clause of the OBDA mapping query rather than expressed as OWL QL TBox axioms.
		• Universal restrictions (owl:allValuesFrom), unions (owl:unionOf), cardinality restrictions, and transitive properties—if an Ontop-facing closure imports mfg.ttl or quality.ttl, Ontop will reject or ignore these constructs. [1]

2.2 OWL 2 RL — Driving the Ontology Mosaic & Action Validator

Your Ontology Mosaic (work-order-mosaic.ttl) uses equivalent intersections (owl:intersectionOf), literal owl:hasValue restrictions (to distinguish engineering masters TYPE = 'M' from work orders TYPE = 'W'), and disjointness axioms. [1]
• Why RL Fits Mosaic Reasoning: OWL 2 RL is specifically designed for rule engines (like Python owlrl) operating over materialized or transient RDF graphs. It natively supports owl:hasValue on both sides of owl:equivalentClass, owl:intersectionOf, owl:disjointWith, and owl:propertyChainAxiom. [1]
• Architectural Guardrail (Policy Section "Work orders and engineering masters"):
	• In Corpus, OWL-RL fixture reasoning classifies synthetic individuals under mosaic axioms, and the Librarian MCP action validator applies OWL-RL + pySHACL to a transient synthetic graph.
	• However, the graph-backed classify operation looks up validated discriminator annotations rather than executing a live OWL-RL reasoner over ERP rows. Furthermore, passing OWL-RL fixture tests does not certify that work-order-mosaic.ttl conforms to OWL 2 RL or OWL 2 DL globally. [1]

2.3 OWL 2 EL — High-Speed Classification for Planning & Taxonomies

OWL 2 EL excels when an ontology contains deep subclass/partonomy hierarchies and complex existential intersections ((hasComponent some CriticalPart) SubClassOf CriticalAssembly), allowing ELK to classify thousands of classes in milliseconds. [1]
• Where EL Applies—and Where It Fails—in Corpus:
	• Valid Candidates: planning-semantics.ttl and mrp-minimal-candidate.owl.ttl are potential ELK candidates only if their import closures remain free of universal restrictions, unions, and inverse properties.
	• Invalid Targets: The 2026-12-26 evaluation confirmed that mfg.ttl, quality.ttl, finance.ttl, and mfg-unified.ttl contain owl:allValuesFrom (universal restrictions), owl:unionOf, and cardinality restrictions. Because ROBOT defaults to ELK when no --reasoner flag is passed, running robot reason without --reasoner HermiT on these modules will either fail or silently miss inferences. [1]

2.4 OWL 2 DL — The CI/CD Logical Integrity Gate

Your domain modules (mfg.ttl, quality.ttl, finance.ttl) are designed as OWL 2 DL (\(\mathcal{SROIQ}(\mathcal{D})\)) ontologies. They express rich domain constraints—such as quality:Inspection restricting quality:inspects via owl:allValuesFrom mfg:ProductionEvent, and quality:raisedAgainst targeting a union of mfg:Item and mfg:WorkOrder. [1]
• Role in the Semantic Compiler: OWL 2 DL is never executed in the live SPARQL/SQL query path. Instead, HermiT runs offline during CI/CD validation to prove two things:
	1. Consistency: No logical contradictions exist across the import closure.
	2. Named-Class Satisfiability: Every named class can theoretically hold at least one instance (catching accidental intersections of disjoint classes that collapse a class into owl:Nothing). [1]

3. Resolving the 2026-12-26 ROBOT & OWL 2 DL Blockers

During the controlled evaluation of Manufacturing-Domain-Module/mfg.ttl (which cyclically imports finance.ttl and quality.ttl), ROBOT 1.9.11 (OWLAPI 4.5.29) reported 28 OWL 2 DL profile violations and a strict-loading failure (S01). Understanding why these occurred illustrates how OWL 2 profile rules interact with real-world pipeline tooling. [1]

3.1 The Three Categories of OWL 2 DL Violations (28 Occurrences)

In OWL 2 DL, strict typing is mandatory: every class, object property, data property, annotation property, and datatype used in a logical axiom must be explicitly declared within the import closure, or the ontology falls out of OWL 2 DL into OWL 2 Full. [1]
1. Undeclared Annotation Properties (15 occurrences — A01–A15):
	• Root Cause: dcterms:title, dcterms:description, dcterms:creator, dcterms:created, and dcterms:license were used in ontology headers across mfg.ttl, quality.ttl, and finance.ttl without owl:AnnotationProperty declarations. In OWL 2 DL, undeclared annotation properties are illegal.
	• Remediation: Declare all five IRIs as owl:AnnotationProperty in each module (or in a shared metadata header imported by all three). [1]
2. Cross-Module Undeclared Classes (4 occurrences — I01–I04):
	• Root Cause: quality.ttl references mfg:ProductionEvent, mfg:Item, and mfg:WorkOrder in property ranges and universal restrictions, but quality.ttl declares no owl:imports for mfg.ttl. When quality.ttl is evaluated as a standalone unit, OWLAPI sees three untyped IRIs.
	• Remediation: Either add local owl:Class typing declarations for those three IRIs in quality.ttl (preserving module independence without creating a new import cycle) or explicitly import mfg.ttl after architectural approval. [1]
3. Undeclared xsd:date Datatype Ranges (9 occurrences — D01–D09):
	• Root Cause: Nine properties (e.g., mfg:bomEffectiveDate, quality:inspectionDate, finance:valuationDate) declare rdfs:range xsd:date. However, the W3C OWL 2 Datatype Map includes xsd:dateTime and xsd:dateTimeStamp, not xsd:date. Even adding xsd:date a rdfs:Datatype fails OWL 2 DL validation because reserved XSD IRIs outside the OWL 2 datatype map cannot be arbitrarily declared as custom datatypes.
	• Architectural Decision Required: Do not silently rewrite xsd:date to xsd:dateTime (a calendar date in Infor VISUAL has different timezone, padding, and equality semantics than a timestamp). Instead, choose between:
		• Option A (Canonical Non-DL Source + DL Validation Projection): Retain xsd:date in canonical source files for Ontop/SQL Server fidelity, and generate a documented, fingerprinted OWL 2 DL validation projection for HermiT CI/CD checks.
		• Option B (Approved Semantic Remodeling): Obtain SME/architecture approval to model calendar dates using an OWL 2 DL-compliant representation (such as xsd:dateTime with an explicit midnight UTC convention or structured date literals). [1]

3.2 Why Reserialized Outputs Passed—and Why That Is a Trap

In the 2026-12-26 comparison, running robot validate-profile --profile DL on the original quality.ttl failed (exit 1), whereas running it on ROBOT's permissively converted output (robot-quality.owl) passed (exit 0). [1]
• Why: Permissive OWLAPI loading silently injected owl:AnnotationProperty, owl:Class, and xsd:date a rdfs:Datatype triples during serialization.
• Governance Rule: Never run profile validation against a permissively reserialized artifact. Profile gates must always evaluate the fingerprinted source closure. [1]

3.3 The --strict Parsing Defect (S01)

OWLAPI 4.5.29's --strict flag rejected minimal, completely valid OWL 2 DL fixtures containing owl:allValuesFrom, owl:cardinality, and owl:unionOf, whereas both permissive OWLAPI and Owlready2 0.51 parsed those exact structures cleanly. Conversely, Owlready2's pure-Python loader silently accepted malformed N-Triples. [1]
• Pipeline Design Takeaway: No single tool provides both fail-closed RDF syntax checking and bug-free strict OWLAPI loading. Your validation gate must chain RDFLib (for fail-closed Turtle/RDF syntax verification) with ROBOT (using explicit catalog resolution and controlled failure checks). [1]

4. Target Pipeline Architecture: Partitioning Profiles Across Validation Units

To align with Corpus Policy Section "Validation units, profiles, and reasoners," structure your semantic compiler around isolated, fingerprinted validation units rather than merging all .ttl files into a single namespace. [1]
Show Code
Download diagram SVG

Enforcing Fail-Closed Gates on Windows (PowerShell + Python)

Because the production target is Windows, PowerShell, and Python, orchestrate every validation unit through a deterministic Python runner invoked by PowerShell: [1]
1. Preflight & Fingerprint Lock: Compute SHA-256 hashes of every .ttl file and catalog-v001.xml. Parse catalog-v001.xml in Python (xml.etree.ElementTree) and verify every owl:imports target resolves to an existing local file with zero network access. [1]
2. Fail-Closed Syntax Gate (RDFLib): Parse every file in the closure using rdflib.Graph().parse(..., format="turtle") before invoking Java/ROBOT. Exit immediately on any unbound prefix or split token. [1]
3. Profile & Reasoner Gate (ROBOT CLI): Execute java -jar robot.jar via Python subprocess.run(..., shell=False, timeout=120) using explicit list arguments:
	• Run validate-profile --profile <QL|EL|RL|DL> against the fingerprinted source entry point.
	• Run reason --reasoner <ELK|HermiT> to check global consistency and named-class satisfiability. [1]
4. Closed-World & Mapping Gates (pySHACL + SQLGlot + Ontop): Run pyshacl on instance fixtures, sqlglot AST parity checks on SQL/SPARQL templates, and Ontop query-rewriting tests on QL units. [1]
5. Nonzero Exit Propagation: Any missing catalog entry, profile violation, unsatisfiable class, timeout, or non-zero exit code returns exit 1 to PowerShell/CI and leaves the active published snapshot untouched. [1]

5. Summary Decision Matrix for Corpus Contributors & Agents

When adding new axioms or reviewing pull requests in VS Code / GitHub Copilot, apply these placement rules to prevent cross-profile contamination: [1]
• If the axiom maps directly to an Infor VISUAL table, column, or foreign key (FKEY*) and must execute via Ontop SQL rewriting:
	• Place in erp-schema.ttl or an OBDA-facing module.
	• Restrict to OWL 2 QL (rdfs:subClassOf, rdfs:subPropertyOf, owl:inverseOf, right-hand owl:someValuesFrom). [1]
• If the rule discriminates rows by column literal values (TYPE = 'M', TYPE = 'W') or joins conditionally (WORK_ORDER.BASE_ID = PART.ID):
	• Place in work-order-mosaic.ttl (for OWL 2 RL fixture/action validation) and implement the filter explicitly inside the Ontop OBDA SQL mapping. Never treat conditional semantic joins as catalog foreign keys. [1]
• If the axiom expresses domain cardinality (owl:minCardinality), universal restrictions (owl:allValuesFrom), or class unions (owl:unionOf):
	• Place in OWL 2 DL domain modules (mfg.ttl, quality.ttl, finance.ttl).
	• Declare all classes and annotation properties explicitly, and verify via HermiT—never route these modules into Ontop or ELK. [1]
• If the rule must catch missing columns, null values, or invalid formats in data payloads:
	• Implement as a SHACL shape (sh:minCount, sh:datatype, sh:pattern) and validate via pyshacl. Never rely on OWL cardinality axioms for closed-world data quality. [1]
If you would like to take the next step on the Corpus pipeline, I can:
Draft the Python + PowerShell fail-closed validation runner (validate_ontology_unit.py + Invoke-OntologyGate.ps1) implementing catalog preflight, SHA-256 fingerprinting, RDFLib syntax gating, and ROBOT validate-profile / reason executionGenerate the exact remediation diff for mfg.ttl, quality.ttl, and finance.ttl resolving the 15 dcterms annotation declarations (A01–A15) and 4 cross-module class declarations (I01–I04)Design a fingerprinted OWL 2 DL projection specification for handling the 9 xsd:date properties (D01–D09) without altering canonical source semantics
