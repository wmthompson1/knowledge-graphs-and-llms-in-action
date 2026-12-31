# Framework 1041: ERP lineage and mapping guide

## Purpose and scope

This guide is a reference for tracing checked-in ERP schema definitions through
the generated structural ontology, Ontop mappings, and SQLMesh metadata. It
also identifies where that evidence stops. It is not a new approval, an ERP
data-access procedure, or proof of production parity.

The ERP artifacts provide machine-checkable **structural** evidence. The
manufacturing-domain ontology and its experimental reasoning projection have
their own validation and provenance requirements. Similar names in those
layers do not by themselves establish mappings.

## Reference map

Paths below refer to the current checkout; versions and hashes must be recorded
for any particular evaluation.

| Artifact | Role and authority boundary |
| --- | --- |
| [ERP DDL](../../../ontology/erp/ddl/) and [ERP README](../../../ontology/erp/README.md) | Checked-in source schema definitions used by the generator and synthetic fixture; not proof of a current live ERP schema. |
| [ERP ontology generator](../../../ontology/erp/generator/generate_erp_ontology_from_ddl.py) | Derives structural artifacts from the checked-in DDL. |
| [ERP schema](../../../ontology/erp/schema/erp-schema.ttl), [Ontop mappings](../../../ontology/erp/schema/erp-obda.obda), [topology JSON](../../../ontology/erp/schema/erp-topology.json) | Generated table/column vocabulary, table mappings, and foreign-key topology respectively. Generated names are not automatically domain-approved semantics. |
| [Work-order mosaic](../../../ontology/erp/schema/work-order-mosaic.ttl) | Separately expressed domain interpretations and conditional-join metadata; not a catalog foreign-key declaration. |
| [SQLMesh topology project](../../../Utilities/SQLMesh/erp_topology/README.md), [external declarations](../../../Utilities/SQLMesh/erp_topology/external_models.yaml), [catalog snapshot model](../../../Utilities/SQLMesh/erp_topology/models/erp_catalog_snapshot.py) | Synthetic, metadata-only catalog snapshot and SQLMesh views. |
| [Alignment crosswalk](../../../Utilities/SQLMesh/erp_topology/solder_alignment.py) and [local knowledge loop](../../../kb/ontology_pipeline/README.md) | Selected checks joining catalog, external declarations, OBDA source inventory, and ontology evidence; local fingerprints and query identifiers. |
| [MRP query guide](../../../ontology/erp/ontop-ontology-poc/mrp_time_phased/QUERY_GUIDE.md) | Separate SQL/SPARQL comparison and synthetic-fixture instructions. |
| [Framework 1041 ROBOT evaluation](<Corpus-Framework 1041 - ROBOT for the Corpus Semantic Compiler (md).md>) and [Architecture Policy](Corpus-Architecture-Policy.md) | Validation experiments and governing architectural decisions respectively. |

`erp:` in this guide denotes `http://example.com/erp#`; `mosaic:` denotes
`http://example.com/erp/mosaic#`. The manufacturing modules use different
namespaces.

## Actual lineage paths

```text
checked-in ERP DDL
  -> ERP generator -> structural ERP ontology + Ontop OBDA + topology JSON
  -> external-model generator -> SQLMesh external declarations
  -> disposable empty SQL Server fixture -> catalog snapshot
     -> SQLMesh tables / columns / foreign_keys views
        -> alignment crosswalk <- OBDA sources, external declarations, ERP ontology, DDL
           -> local knowledge-loop evidence and content-derived query identifiers

MRP SQL and SPARQL + synthetic result sets -> separate comparison
```

The arrows describe repository tooling and data dependencies, not an
automatically authenticated end-to-end lineage graph. SQLMesh lineage covers
the snapshot and its three derived metadata views; the external models and
Ontop mappings are related by the crosswalk, not automatically joined into
SQLMesh lineage. The catalog fixture contains no business rows. Snapshot
foreign-key rows retain the ordered pairs of composite constraints.

The generator creates classes and properties even for tables without primary
keys, but does not generate their table OBDA mappings. Foreign keys not
referencing the target primary key do not receive object mappings. Therefore
topology coverage and executable mapping coverage must be assessed
separately. External models include tables without Ontop mappings.

## Worked mapping: work order and part

The following is a trace of definitions, not an assertion that any live row
has been queried:

| Layer | Evidence and interpretation |
| --- | --- |
| Source | [`dbo.WORK_ORDER`](../../../ontology/erp/ddl/dbo.WORK_ORDER.sql) declares `TYPE NCHAR(1) NOT NULL`, `BASE_ID NVARCHAR(30) NOT NULL`, and `PART_ID NVARCHAR(30) NULL`. Its primary key is `(TYPE, BASE_ID, LOT_ID, SPLIT_ID, SUB_ID)`, in that order. |
| Catalog declaration | The SQLMesh [external declaration](../../../Utilities/SQLMesh/erp_topology/external_models.yaml) names `erp_topology_fixture.dbo.WORK_ORDER` and the same column types. The synthetic snapshot separately records column ordinal, type, length, precision, scale, and nullability. |
| Structural RDF | The [generated ontology](../../../ontology/erp/schema/erp-schema.ttl) declares `erp:WorkOrder`, `erp:workOrder_type`, `erp:workOrder_baseId`, and `erp:workOrder_partId`; the latter three have `xsd:string` ranges. Structural properties do not replace the DDL's length or nullability evidence. |
| Ontop mapping | `M_WorkOrder` in the [OBDA file](../../../ontology/erp/schema/erp-obda.obda) selects from `dbo.WORK_ORDER`; its subject template is `:WorkOrder/{TYPE}/{BASE_ID}/{LOT_ID}/{SPLIT_ID}/{SUB_ID}`. Its target maps the three columns to the corresponding literal properties and includes `:workOrder_part :Part/{PART_ID}`. The template preserves the complete key; do not identify a row by `BASE_ID` alone. |
| Declared relationship | DDL constraint `FKEY0093` links nullable `WORK_ORDER.PART_ID` to `PART.ID`. It is a structural foreign key, distinct from an interpretation of the order's business role. |
| Domain mosaic | The [mosaic](../../../ontology/erp/schema/work-order-mosaic.ttl) interprets `TYPE = "M"` as an engineering master and `TYPE = "W"` as a work order. Its engineering-master-only rule compares `BASE_ID` with `PART.ID`; it is conditional join metadata, **not** a declared foreign key or an automatically inferred relationship. Confirm interpretations against source-system evidence and SME review before relying on them. |

Preserve the distinction between an absent nullable value and an empty string;
the static mapping alone is not a test of every runtime null or IRI-encoding
case.

## Worked mapping: requirement comparison

[`dbo.REQUIREMENT`](../../../ontology/erp/ddl/dbo.REQUIREMENT.sql) has a
seven-column primary key: the five work-order components plus
`OPERATION_SEQ_NO` and `PIECE_NO`. Its `PART_ID`, `CALC_QTY`, `USAGE_UM`, and
`REQUIRED_DATE` are nullable; quantities and their units, status, and lifecycle
fields must retain their distinctions.

The literal-based [SQL](../../../ontology/erp/ontop-ontology-poc/mrp_time_phased/requirements.sql)
and [SPARQL](../../../ontology/erp/ontop-ontology-poc/mrp_time_phased/requirements.rq)
select the same five-part work-order key and requirement fields. The
[comparator](../../../ontology/erp/ontop-ontology-poc/mrp_time_phased/compare_requirements.py)
indexes by the full seven-part requirement key, rejects duplicate keys, and
compares normalized values, including optional values. Two empty result sets
are inconclusive, not a parity pass. See the query guide for exact fixture,
tool, and result requirements. A successful comparison applies only to the
specific inputs and query pair tested; it does not prove all mappings or live
ERP parity. The separate prepared-query pair is not covered merely by a
successful literal-pair comparison.

## Dates, types, and meaning

The work-order DDL declares nullable `SCHED_START_DATE` as SQL Server
`datetime`; `M_WorkOrder` maps it to `erp:workOrder_schedStartDate` as
`xsd:dateTime`. A date-time value must not be silently reduced to a date, nor
should precision, nullability, timezone assumptions, units, or lifecycle
state be inferred away.

The manufacturing closure's nine `xsd:date` range findings are a separate
OWL 2 DL compatibility issue. No ERP column is associated with any of those
properties merely because its name appears similar. Establish an explicit
mapping, transformation, source evidence, and domain approval before making
such a claim or changing date-only semantics.

## What is machine-checkable, and what remains open

| Evidence | What it checks | What it does not establish |
| --- | --- | --- |
| DDL, generated artifacts, external declarations | Deterministic generation/checks can detect drift in the artifact they check; source names, keys, types, and FK pairs can be inspected. | The checked-in DDL matches a particular live ERP release; generated structural terms are semantically approved. |
| Fixture catalog and crosswalk | A metadata-only snapshot and crosswalk compare OBDA source inventories to catalog columns and external types, check catalog FKs against fixture DDL, and connect selected `REQUIREMENT` properties to the shared ontology. Unsupported or ambiguous input fails within that scope. | Business rows, complete validation of every OBDA target, all semantic relationships, or authenticity of a deliberately forged local SQLMesh database. |
| Knowledge-loop records | Selected DDL, ERP ontology, OBDA, external-model, alignment-code and captured-topology fingerprints; query IDs include module, catalog, schema, table and exact source SQL hash. Source changes are rejected as stale until refresh. | An automatically refreshed source snapshot, authenticated source authority, a release approval, or a full lineage link to manufacturing reasoning. Topology changes require explicit refresh. |
| SQL/SPARQL comparison | Field-level parity for the supplied nonempty results and comparison contract. | Production parity or equivalence of untested inputs and query variants. |
| Canonical validator | Separately checks the identified manufacturing input and its local closure using five gates, within the observer's supported OWL constructs. | That ERP structural lineage authenticates manufacturing projection lineage, or that a diagnostic projection validates canonical sources. |

## Reproduce or inspect

Run from the repository root in an environment with the dependencies described
by the linked project documentation. Read the instructions before running
anything that provisions services or changes state.

1. Inspect the DDL, ontology, OBDA mapping block, and mosaic listed above. To
   check external-declaration drift without writing them, run:

   ```sh
   python Utilities/SQLMesh/erp_topology/generate_external_models.py --check
   ```

   This needs the SQLMesh project dependencies; it does not check live ERP
   parity. Running the same command **without** `--check` writes the generated
   declarations.
2. To reproduce the metadata crosswalk, first follow the
   [fixture and topology instructions](../../../Utilities/SQLMesh/erp_topology/README.md)
   using a disposable SQL Server and a metadata-only principal. Materializing a
   SQLMesh plan **writes to the shared, tracked SQLMesh database**; do not
   apply it casually in a shared environment. After materialization, the
   documented `solder_alignment.py --metadata-db ...` command opens the
   specified trusted local database read-only. Retain its JSON evidence and
   identify the snapshot used.
3. Use the [knowledge-loop instructions](../../../kb/ontology_pipeline/README.md)
   to refresh and inspect query IDs and selected fingerprints. `refresh` and
   registration write local state; list/get operations do not refresh the
   underlying snapshot. Never store credentials or ERP rows in that state.
4. For result-level evidence, follow the
   [MRP query guide](../../../ontology/erp/ontop-ontology-poc/mrp_time_phased/QUERY_GUIDE.md).
   Record fixture identity, exact query versions, parameters, tools, exit
   status and whether the results were nonempty. Use properly bound values,
   not raw interpolation.
5. For manufacturing validation, use the canonical manifest and the command
   and pinned prerequisites documented in the
   [validation POC README](../../../kb/ontology_pipeline/README.md). Preserve
   the original source files and complete local import closure; retain each
   gate's outcome, tool versions, hashes, commands, and report. Do not use a
   reserialized or projected ontology as canonical evidence.

## Manufacturing projection provenance boundary

The separately scoped [projection generator](../../../kb/ontology_pipeline/evaluate_reasoning_projection.py)
records source and output hashes and the declarations added and date ranges
removed. In the documented experiment, nine canonical `xsd:date` range axioms
were omitted. Its reasoning results concern only that projection and cannot
clear a canonical profile failure. Consult Framework 1041 for exact recorded
gate results and their limitations.

The POC now independently reconstructs the specified projection from the
pinned source closure and compares its graph delta and evidence with the
snapshot supplied to the OWL observer. This establishes technical
correspondence within its supported fragment and trusted-host assumptions; it
does not authenticate the generator's self-reported identity or approval of
the exact pinned baseline and recipe. The projection-scoped report remains
overall `BLOCKED`. Production selection and publication are not approved.
See Framework 1041 for the recorded acceptance boundary and execution
evidence.

Canonical G1-G3 were reported passing for the evaluated baseline, G4 failed
on the nine retained date ranges, and canonical G5 was `NOT_RUN`. That is not
a canonical consistency claim. Capture fresh results for any changed inputs.
