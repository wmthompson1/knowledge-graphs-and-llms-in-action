# Corpus-Architecture-Policy

# Policy
Policy P-01: Favor domain-system semantics over manufacturing-industry defaults.

When Visual Manufacturing terminology conflicts with generic manufacturing terminology, use Visual terminology as authoritative unless an SME explicitly overrides it.

Policy P-02: Resource is the primary execution capability concept.

Policy P-03: Preserve planning semantics.

Policy P-04: Treat Demand–Supply–Link as a first-class planning construct.

## Specifications
Status: proposed, pending source-system and SME review.

Preserve each source link as an identifiable record, including its original
demand and supply types and endpoint identifiers. Do not replace it with a direct customer-order→work-order, operation→purchase-order, or
forecast→planned-order relationship that loses those details. Any derived convenience relationship must remain traceable to the original link.

Preserve unresolved endpoints and the distinct allocated, received, and issued
quantities. Verify type-code meanings, allowed combinations, endpoint joins,
units, and lifecycle semantics before resolving links or inferring fulfillment.
The examples above are candidate patterns, not verified type combinations.

See the [design notebook](./mrp-owl-design-notebook.md#proposed-corpus-architecture-policy-demandsupply-links)
for source evidence, open questions, and the impact on the current OWL draft.

## sqlMesh
Don't use autonumbering in sqlMesh. we only care about foreign keys. This will make graph traversal easy with tables and columns as nodes and relationships as edges.

I’ll use natural table/column identifiers, not autonumbered IDs, and model foreign keys as edges. To retain every cyclic foreign key as a database constraint, the catalog must come from SQL Server rather than DuckDB. Use an empty SQL Server catalog as the source for SQLMesh’s information-schema models.

This will be part of the structural semantic layer.

## Semanntic layers
1. Structural semantic layer
3. Ontology Mosaic semantic layer.

## Avoid autonumbered fields in sqlMesh
Reviewed the addition to Corpus-Architecture-Policy.md: it records the sqlMesh convention to ignore autonumbering and prioritize foreign-key relationships, enabling table/column graph traversal.

This preserves the possible use of masked data for the twin but masking (if used) will be simplified.

## Ontology Pipeline
Build local knowledge loop at kb/.  Build librarian MCP to facilitate ontology pipeline and unique indentifier for each dataset query for each module.

# skills
The repository has no existing skills directory, so I’ll use Copilot’s standard .github/skills/<name>/SKILL.md layout and add two focused reference files: canonical evidence sources and an ontology validation checklist.

# dataset/query registry
Dataset/Query registry will be at module level and a unique id will be maintained.
parameters in sql glot will allow the query to remain unique in the registry

## work orders and engineering masters
The work_order.type field is a discriminator. Engineering Masters have type "M". Work_Orders have type "W". Engineering masters have a base_id = part.id. Work Orders have a base_id of type NVARCHAR. Create an ontology for this that will be loaded to the graph as the Ontology Mosaic semantic layer. Determine what the structural semantic layer is that is currently loaded into the graph.

**agent:** The ontology now distinguishes the two domain classes without narrowing the existing broad ERP row class. I’m connecting the semantic triples to the current catalog snapshot and will verify actual classification with an OWL reasoner.