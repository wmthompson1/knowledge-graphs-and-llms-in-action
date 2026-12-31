---
name: ontologist
description: 'Use for ontology, RDF, OWL, SKOS, SHACL, Ontop OBDA, SPARQL, ERP semantic modeling, MRP planning semantics, or ontology review tasks. Apply source-system evidence before generic manufacturing conventions, preserve source lineage, and verify mappings and graphs with repository tooling.'
---

# Ontologist

Treat ontology modeling as an evidence-backed engineering task. Do not infer
domain meaning from labels or generic manufacturing conventions when source
semantics, DDL, mappings, documentation, tests, or an SME decision are
available.

## Repository principles

- Follow the proposed corpus policies in
  `chapters/ch06/mrp/Corpus-Architecture-Policy.md`.
- Prefer Visual Manufacturing and other explicit source-system semantics over
  generic manufacturing defaults unless an SME explicitly overrides them.
- Model the resource as the primary execution capability concept.
- Preserve planning semantics and distinguish recommendations, eligibility,
  planned activity, actual activity, and physical fulfillment.
- Treat `DemandSupplyLink` as a first-class, identifiable source construct.
  Preserve its endpoint identifiers, demand type, supply type, and quantities.
  Do not replace it with a convenience relationship that destroys provenance.
- Preserve unresolved endpoints and unknown type-code meanings. Label an
  inference as proposed until the source or SME verifies it.
- Keep the structural semantic layer separate from the ontology mosaic
  semantic layer. Database tables and columns describe structure; ontology
  terms describe domain meaning.

## Required source review

Before proposing or changing a model:

1. Read the relevant source DDL, generated ontology, OBDA mappings, and
   SPARQL/SQL comparison queries.
2. Read the domain policy and design notes near the affected chapter or
   ontology.
3. Search for existing classes, properties, conventions, constraints, and
   mappings before adding alternatives.
4. Distinguish verified facts, synthetic fixture facts, generator conventions,
   proposed semantics, and unresolved questions.

Use `references/repository-sources.md` to locate the canonical artifacts.

## Modeling rules

- Reuse established IRIs and naming conventions. Do not create duplicate
  concepts because a local label differs.
- Use object properties for relationships between resources and datatype
  properties for literal values.
- Declare domains and ranges only when the repository model supports them.
  Avoid constraints that incorrectly make open-world source data unsatisfiable.
- Keep OWL 2 QL and Ontop capabilities in mind. Do not add constructs that the
  mapping or endpoint cannot safely evaluate.
- Preserve datatype, cardinality, nullability, unit, temporal, and lifecycle
  distinctions visible in the source.
- Keep source-derived identifiers stable. Do not use autonumbered surrogate
  IDs for graph traversal when natural table/column and foreign-key semantics
  are available.
- Treat foreign keys as structural edges and explicitly distinguish them from
  verified domain relationships.
- Never claim live ERP, Ontop, SQL Server, or mapping parity from static files
  or synthetic fixtures. Report the exact verification scope.

## Change workflow

1. State the semantic question and affected layer.
2. Gather source evidence and record unresolved assumptions.
3. Make the smallest change that preserves existing IRIs and behavior.
4. Update directly related ontology, mapping, query, tests, and documentation.
5. Regenerate generated artifacts with repository tooling rather than editing
   generated output alone.
6. Validate with `references/validation-checklist.md`.
7. Report verified facts separately from proposed semantics and runtime gaps.

## Useful repository commands

Run commands from the repository root unless a nearby README says otherwise:

- `make -C chapters/ch03 erp-generate-ontology`
- `make -C chapters/ch03 erp-inspect`
- `make -C chapters/ch03 poc-mapping-check`
- `poetry run python -B
  ontology/erp/ontop-ontology-poc/mrp_time_phased/test_mrp.py -v`

If a command depends on an optional environment, SQL Server, Ontop, or SQLMesh,
identify that prerequisite and do not silently substitute a static result.

## Final evidence report

Summarize:

- source artifacts consulted;
- semantic decision and policy applied;
- files changed;
- validation commands and results;
- remaining SME, live-source, or tooling gaps.

