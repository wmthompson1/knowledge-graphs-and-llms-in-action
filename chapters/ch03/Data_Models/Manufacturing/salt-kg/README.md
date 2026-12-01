# SALT-KG reference metadata

This directory contains an unmodified copy of the SALT-KG metadata JSON for
non-commercial research and evaluation. It describes SAP sales-domain views,
fields, and business-object types; it is not the manufacturing ontology, an
Infor Visual schema, or evidence about manufacturing records.

Use the metadata as a reference when reviewing source-field descriptions and
candidate semantic mappings. Validate any mapping against the authoritative
source schema and business rules before adding it to the manufacturing graph.
The metadata is not imported into the ontology or Neo4j projection.

## Initial review candidates

These are candidates for human review, not equivalence assertions or verified
cross-system mappings. The billing concepts belong to a separate, proposed
ontology and are not integrated with the manufacturing ontology.

| SALT-KG view and field | Candidate concept | Review needed |
| --- | --- | --- |
| `I_SALESDOCUMENT.SALESDOCUMENT` | Sales or customer order | Check document type, identity and lifecycle. |
| `I_SALESDOCUMENTITEM.SALESDOCUMENTITEM` | Customer order line | Preserve its parent document and line grain. |
| `I_SALESDOCUMENTITEM.PRODUCT` | Product or part reference | Establish whether it identifies a definition, revision or other object before linking to `vmfg:Part`. |
| `I_SALESDOCUMENT.REQUESTEDDELIVERYDATE` | Requested delivery date | Do not treat a requested date as an actual shipment or delivery event. |

## Source and reuse

- Source: [SAP-archive/salt-kg, data/salt-kg/salt-kg.json](https://github.com/SAP-archive/salt-kg/blob/ff9fb30754abdc987e924fe05dd59fc7f56476b9/data/salt-kg/salt-kg.json)
- Upstream revision: `ff9fb30754abdc987e924fe05dd59fc7f56476b9`
- Copyright: 2025 SAP SE or an SAP affiliate company and salt-kg contributors.
- License: [CC BY-NC-SA 4.0](./LICENSE); check the terms before use or redistribution.
- SAP reserves rights against commercial text and data mining; see
  [TDM_RESERVATION.txt](./TDM_RESERVATION.txt).
- Research paper: [SALT-KG: A Benchmark for Semantics-Aware Learning on Enterprise Tables](https://arxiv.org/abs/2601.07638).

Commercial or production use requires review of the applicable rights and
permissions. Do not upload enterprise data to external tools as part of this
evaluation without authorization.
