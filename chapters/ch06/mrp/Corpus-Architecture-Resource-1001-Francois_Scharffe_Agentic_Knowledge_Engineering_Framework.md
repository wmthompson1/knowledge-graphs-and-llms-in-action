## Google AI Search

François Scharffe Knowledge https://share.google/aimode/DvGPyYn7sRSWy7OPr

return 2

https://share.google/aimode/DvGPyYn7sRSWy7OPr

| Phase                    | Agent Artifact                  | Deterministic CLI Gate                           | What It Catches                                                 |
| ------------------------ | ------------------------------- | ------------------------------------------------ | --------------------------------------------------------------- |
| Syntax                   | `.ttl`, `.r2rml`, `.obda` | VS Code                                          | Broken prefixes, unclosed brackets, invalid Turtle literals     |
| Ontology Logic           | OWL 2 TBox modules              | `robot reason` (ELK / HermiT)                  | Unsatisfiable classes, disjointness clashes, domain/range leaks |
| Data Quality             | SHACL Shapes                    | `pyshacl` or `shacl` CLI                     | Missing cardinalities, wrong datatypes, broken IRI patterns     |
| Mapping & Virtualization | R2RML / Ontop `.obda`         | `ontop validate` / `ontop materialize`       | Mismatched SQL column names, invalid SQL-to-XSD type casts      |
| Competency               | SPARQL `SELECT` / `ASK`     | `arq` or `ontop query` against test fixtures | Logic gaps where the model fails to answer business questions   |
