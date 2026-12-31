Adapting a agentic loop for ontology modeling and declarative mappings (such as R2RML, RML, or OTTR) works best when you strip away general software-engineering assumptions and replace them with deterministic semantic validation gates.
Rather than relying on massive system prompts to teach an LLM OWL 2 or mapping syntax, you treat the workspace as a semantic compiler environment where the agent proposes artifacts and CLI tools enforce logical truth.

1. Workspace & Context Architecture

A harness gives the agent direct file-system and shell access. To prevent context bloat and hallucinated URIs, structure the repository around strict separation of concerns:
• Modular Directory Layout: Isolate ontologies/ (TBox modules), mappings/ (R2RML/OBDA/OTTR files), shapes/ (SHACL validation), and tests/ (competency queries).
• Concise AGENTS.md / Skill Routing: Keep the root instructions minimal. Define URI naming conventions, preferred prefixes, and strict rules (e.g., "Never invent source column names; always inspect schema metadata first"). Load domain-specific syntax guides (like R2RML or OTTR rules) dynamically as on-demand Skills only when the agent enters that phase.
• Read-Only Ground Truth: Expose source database schemas, sample rows, or metadata catalogs via read-only tools or MCP servers (such as Data API builder) so the agent cannot alter source definitions while drafting mappings.

2. Deterministic Validation Loops (The "Semantic Compiler")

LLMs frequently make subtle syntax or logical errors in Turtle, OWL axioms, and mapping rules. In a minimalist harness, every file edit must trigger a fast, deterministic CLI verification loop before the agent moves on:

Phase	Agent Artifact	Deterministic CLI Gate	What It Catches
Syntax	.ttl, .r2rml, .obda	riot (Apache Jena) or rdflib parser	Broken prefixes, unclosed brackets, invalid Turtle literals
Ontology Logic	OWL 2 TBox modules	robot reason (ELK / HermiT)	Unsatisfiable classes, disjointness clashes, domain/range leaks
Data Quality	SHACL Shapes	pyshacl or shacl CLI	Missing cardinalities, wrong datatypes, broken IRI patterns
Mapping & Virtualization	R2RML / Ontop .obda	ontop validate / ontop materialize	Mismatched SQL column names, invalid SQL-to-XSD type casts
Competency	SPARQL SELECT/ASK	arq or ontop query against test fixtures	Logic gaps where the model fails to answer business questions


3. Step-by-Step Execution Workflow

When adapting the harness for an end-to-end modeling and mapping task, constrain the agent to iterate through four distinct stages:
1. Schema & Competency Grounding: Have the agent query the source metadata and translate business requirements into executable SPARQL competency queries before writing any ontology classes.
2. Modular TBox Drafting: Instruct the agent to draft or extend small, modular .ttl files (or instantiate OTTR templates) rather than editing a monolithic ontology. Run robot reason immediately after each module edit to verify logical consistency.
3. Declarative Mapping Generation: Pair the validated TBox with the source schema. Have the agent write declarative mappings (R2RML or Ontop OBDA) linking SQL queries/tables to target classes and properties. Validate immediately with ontop validate to verify SQL compilation against the underlying database dialect.
4. Fixture Verification & Distillation: Execute the Phase 1 SPARQL competency queries against a materialized or virtualized test slice and run SHACL validation. Once the pipeline passes cleanly, prompt the agent to distill the successful command sequence and mapping patterns into a reusable CLI script or skill inside the repo.

4. Practical Guardrails for Minimalist Harnesses

• Enforce Diff-Based Edits: Configure file-editing tools to use targeted search-and-replace blocks rather than full-file rewrites, preventing the model from accidentally dropping existing owl:imports or prefix declarations.
• Cap Retry Loops: If a reasoner or SQL validator throws the same error three times, force the harness to pause and surface the exact stack trace to a human-in-the-loop rather than letting the agent contort the ontology just to silence a validator.
• Separate Critic Context: Run validation reviews in a fresh sub-agent session that only sees the diff, the source schema, and the competency query results—stripping out the conversational history that led to the draft so the critic catches blind spots.
If you want to tailor this architecture to your setup, let me know:
• Your mapping stack (e.g., Ontop OBDA, R2RML, RML, or OTTR templates)
• Your harness orchestration (e.g., Pi CLI, LangGraph, or VS Code / Copilot Agent)
I can sketch out the concrete directory layout, AGENTS.md rules, and CLI validation scripts for your workflow.

## Project Management Assessment: Corpus Alignment

Status: candidate architectural assessment. This comparison does not establish
that proposed Scharffe-inspired controls are implemented, approved, or
production-ready.

The framework is close to the architectural direction already established for
Corpus. Its central distinction is that knowledge engineering is treated as a
controlled compilation process rather than an open-ended AI generation task.
That distinction is consistent with the intended role of Corpus's SQLMesh,
Ontop, Ontology Mosaic, and Librarian MCP architecture.

### Strongest alignment areas

| Framework principle | Corpus architecture |
| --- | --- |
| Semantic compiler environment | Knowledge loop and ontology pipeline |
| Schema grounding | SQLMesh structural metadata |
| Competency questions | Competency-question-driven development |
| Modular ontology modeling | Ontology Mosaic |
| Declarative mappings | Ontop OBDA |
| Deterministic validation | SQLGlot, OWL reasoning, and SHACL |
| Read-only source access | ERP schema authority and MCP boundaries |
| Reusable procedural skills | Repository-scoped GitHub Copilot skills |
| Independent critic review | Proposed validation and governance controls |
| Human-in-the-loop | Proposed approval and publication governance |

This table identifies architectural correspondence, not functional parity.
Some Corpus components exist, some are partial, and others remain proposed.
The classification of each capability must be confirmed against repository
implementation and validation evidence.

## Recommendation: Explicit Semantic Compiler Principle

The semantic compiler concept should be evaluated as an explicit Corpus
architectural principle. Proposed policy language:

### P-05: Deterministic Semantic Engineering

> Corpus shall treat ontology development and declarative mapping generation as
> a controlled semantic engineering process.
>
> AI agents may propose ontology definitions, mappings, competency queries, and
> validation artifacts.
>
> Deterministic tools shall evaluate applicable syntax, structural
> constraints, logical consistency, mapping validity, and competency-query
> behavior.
>
> Technical validation shall not independently establish domain correctness,
> source-system equivalence, or authorization for production publication.
>
> All generated artifacts shall preserve authoritative ERP schema definitions,
> provenance, semantic boundaries, and applicable security requirements.
>
> Human review and approval shall remain necessary wherever business semantics,
> source authority, or production governance require them.

This principle is proposed and requires review and approval before it is
treated as authoritative policy.

## Five Validation Dimensions

The framework's validation gates should be evaluated across five distinct
dimensions:

1. **Syntactic validity:** Can the artifact be parsed?
2. **Logical consistency:** Are the ontology axioms consistent?
3. **Structural correspondence:** Do mappings reference valid source structures?
4. **Functional correctness:** Can competency questions be answered against
   approved test fixtures?
5. **Domain validity:** Do the results accurately represent the ERP's intended
   business meaning?

The dimensions are not interchangeable. A syntactically valid, logically
consistent ontology that maps to valid columns can still encode an incorrect
manufacturing interpretation. Domain validity requires source-system evidence
and appropriate SME review.

## Controls to Preserve

Three control ideas are suitable for further evaluation:

- **Diff-based editing:** Agents should make targeted changes rather than
  unnecessarily rewriting ontology modules.
- **Bounded retry loops:** Repeated validation failures should trigger human
  review instead of uncontrolled agent revisions.
- **Independent critic context:** Validation agents should evaluate the
  artifact, source schema, and competency evidence independently of the
  generation agent's conversational history.

These controls align with explicit agent contracts and enforceable trust
boundaries, but each requires a documented implementation and validation
strategy before it can be claimed as an operating Corpus capability.

## Assessment and Roadmap

The Scharffe-inspired material converges usefully with the existing Corpus
architecture and should be treated as a candidate architectural specification
rather than only as background research.

The next project-management step is to inventory the proposed validation gates
against the actual repository and classify each one as:

- implemented;
- partially implemented;
- proposed but unimplemented; or
- missing.

For each classification, record the repository artifact, verification command,
test scope, evidence, limitations, owner, and approval requirement. This
produces an evidence-based roadmap without prematurely changing the
architecture or claiming capabilities that have not been verified.
