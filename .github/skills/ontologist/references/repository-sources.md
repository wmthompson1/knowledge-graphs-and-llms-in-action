# Ontologist repository sources

Use the nearest task-specific files first. These are the canonical starting
points for this repository.

## Domain policy and design

- `chapters/ch06/mrp/Corpus-Architecture-Policy.md`
- `chapters/ch06/mrp/mrp-owl-design-notebook.md`
- `chapters/ch06/mrp/mrp-competency-question-catalog.md`
- `chapters/ch06/mrp/mrp-minimal-owl-profile.md`
- `docs/architecture/planning-semantics-overview.md`

## ERP structural layer

- `ontology/erp/ddl/`
- `ontology/erp/generator/generate_erp_ontology_from_ddl.py`
- `ontology/erp/schema/erp-schema.ttl`
- `ontology/erp/schema/erp-obda.obda`
- `ontology/erp/README.md`

Treat `erp-schema.ttl`, `erp-obda.obda`, and generated topology artifacts as
generator outputs unless the task explicitly targets generated output. Fix the
generator or reviewed source first when both can express the change.

## Ontop and MRP pilot

- `ontology/erp/ontop-ontology-poc/mrp_time_phased/README.md`
- `ontology/erp/ontop-ontology-poc/mrp_time_phased/requirements.sql`
- `ontology/erp/ontop-ontology-poc/mrp_time_phased/requirements.rq`
- `ontology/erp/ontop-ontology-poc/mrp_time_phased/compare_requirements.py`
- `ontology/erp/ontop-ontology-poc/mrp_time_phased/plan.py`
- `ontology/erp/ontop-ontology-poc/mrp_time_phased/mrp.ttl`
- `ontology/erp/ontop-ontology-poc/mrp_time_phased/test_mrp.py`

## SQLMesh topology

- `Utilities/SQLMesh/erp_topology/README.md`
- `Utilities/SQLMesh/erp_topology/models/`
- `Utilities/SQLMesh/erp_topology/test_topology.py`
- `Utilities/SQLMesh/erp_topology/generate_external_models.py`

Use SQL Server catalog views for the structural snapshot when cyclic foreign
keys must be retained. Do not represent every column through autonumbered IDs
when natural table/column identifiers and foreign keys provide the intended
graph topology.

## Knowledge base and librarian

- `kb/`
- `chapters/ch03/librarian/`
- `chapters/ch03/knowledge_loop.py`

Keep source provenance and unique dataset/query identifiers when transforming
ontology content into librarian artifacts or knowledge slices.

