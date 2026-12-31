# Ontology validation checklist

Run the checks that apply to the task. Record skipped checks and why.

## Static ontology checks

- [ ] Turtle, RDF/XML, JSON-LD, or other authored syntax parses.
- [ ] Existing IRIs remain stable unless the change explicitly migrates them.
- [ ] Every added class and property is reachable from the intended module.
- [ ] Object-property domains/ranges match resource semantics.
- [ ] Datatype-property ranges agree with mapping and source types.
- [ ] OWL 2 QL/SHACL/validator diagnostics are reviewed, not hidden.
- [ ] Labels, comments, units, temporality, nullability, and lifecycle meaning
  are documented where they affect interpretation.

## Mapping and source checks

- [ ] OBDA source queries reference existing schema/table/column names.
- [ ] Template columns match the selected source columns.
- [ ] Mapping datatypes match DDL, generated ontology ranges, and lexical forms.
- [ ] Duplicate source keys and malformed rows fail explicitly.
- [ ] Optional values and unresolved endpoints remain distinguishable from
  empty or missing evidence.
- [ ] SQL and SPARQL filters use the same complete key and escaping rules.
- [ ] Convenience relationships remain traceable to source link records.

## Graph and planning checks

- [ ] RDF output has the expected entity types and relationships.
- [ ] Decimal calculations do not introduce floating-point behavior.
- [ ] Date and bucket boundaries are explicit and tested.
- [ ] Topological dependencies, cycles, shared components, and horizon edges
  have focused tests.
- [ ] Planned, recommended, actual, received, issued, and fulfilled values are
  not conflated.
- [ ] Input/output path aliases cannot destroy reviewed source data.

## Generator and topology checks

- [ ] Generated files were produced by the repository generator.
- [ ] A check mode reports no drift from generated artifacts.
- [ ] SQLMesh external models agree with DDL table and column declarations.
- [ ] Foreign-key edges preserve ordered column pairs and cycles.
- [ ] Metadata readers do not grant business-table data access.
- [ ] TLS, credential, and access-control assumptions are tested separately
  from semantic correctness.

## Runtime evidence

- [ ] Synthetic Ontop/SQL Server parity, if claimed, identifies fixture scope.
- [ ] Live ERP parity, if claimed, identifies protected snapshot, endpoint,
  account scope, and query key without exposing credentials.
- [ ] Test count and exact command output are recorded.
- [ ] Remaining runtime, source, ontology-profile, and SME gaps are explicit.

