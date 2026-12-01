Policy P-01: Favor domain-system semantics over manufacturing-industry defaults.

When Visual Manufacturing terminology conflicts with generic manufacturing terminology, use Visual terminology as authoritative unless an SME explicitly overrides it.

Policy P-02: Resource is the primary execution capability concept.

Policy P-03: Preserve planning semantics.

Policy P-04: Treat Demand–Supply–Link as a first-class planning construct.

Status: proposed, pending source-system and SME review.

Preserve each source link as an identifiable record, including its original
demand and supply types and endpoint identifiers. Do not replace it with a
direct customer-order→work-order, operation→purchase-order, or
forecast→planned-order relationship that loses those details. Any derived
convenience relationship must remain traceable to the original link.

Preserve unresolved endpoints and the distinct allocated, received, and issued
quantities. Verify type-code meanings, allowed combinations, endpoint joins,
units, and lifecycle semantics before resolving links or inferring fulfillment.
The examples above are candidate patterns, not verified type combinations.

See the [design notebook](./mrp-owl-design-notebook.md#proposed-corpus-architecture-policy-demandsupply-links)
for source evidence, open questions, and the impact on the current OWL draft.
