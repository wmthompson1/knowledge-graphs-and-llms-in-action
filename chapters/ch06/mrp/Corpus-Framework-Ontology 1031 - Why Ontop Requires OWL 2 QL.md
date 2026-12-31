The TBox exposed to Ontop must adhere to OWL 2 QL because Ontop relies on query rewriting—translating incoming SPARQL queries directly into SQL against a relational database—rather than materializing inferred triples in memory.
OWL 2 QL (Query Language) is mathematically designed around the \(DL\text{-Lite}_R\) description logic to guarantee that query answering over large volumes of instance data can be reduced to standard relational algebra (First-Order Logic / SQL) in logarithmic space (AC⁰ data complexity).

1. Why Ontop Requires OWL 2 QL

In a Virtual Knowledge Graph (VKG) architecture, data stays inside your relational database (such as SQL Server) and is never duplicated into a triplestore. When a user runs a SPARQL query, Ontop performs three steps:
1. Query Rewriting: Ontop expands the SPARQL query using the TBox (schema axioms) into a larger set of queries (a Union of Conjunctive Queries) that capture all implicit facts.
2. Query Unfolding: Ontop substitutes ontology classes and properties with the SQL definitions from your OBDA/R2RML mappings.
3. SQL Execution: Ontop optimizes and executes the resulting SQL query directly against the relational database.
Why non-QL axioms break this pipeline:
• Infinite Rewritings: Axioms outside OWL 2 QL—such as transitive properties (owl:TransitiveProperty) or property chains (owl:propertyChainAxiom)—require recursive traversal. Standard SQL query rewriting cannot express arbitrary recursion in a finite union of conjunctive queries.
• Disjunctive Reasoning: Axioms with owl:unionOf on the right-hand side of a subclass expression (e.g., WorkOrder \(\sqsubseteq \) ActiveOrder \(\sqcup \) ClosedOrder) require case-by-case reasoning that violates the deterministic mapping required for SQL translation.
• Universal Quantification & Cardinality: Constructs like owl:allValuesFrom or owl:maxCardinality rely on the Open World Assumption to infer missing facts or equality (owl:sameAs), which cannot be cleanly rewritten into SQL joins and filters without breaking first-order rewritability.

2. What is Allowed vs. Forbidden in Your Exposed TBox

When structuring the ontology module loaded into Ontop, your axioms must strictly follow OWL 2 QL syntax boundaries:

Feature	Allowed in OWL 2 QL (Safe for Ontop)	Forbidden in OWL 2 QL (Violates QL)
Class Hierarchies	rdfs:subClassOf (named classes)	owl:unionOf on the superclass (right-hand) side
Existential Restrictions	owl:someValuesFrom on the right-hand side (A rdfs:subClassOf [ owl:onProperty :p ; owl:someValuesFrom :B ])	owl:someValuesFrom on the left-hand side (inferred class membership from property usage)
Universal Restrictions	None	owl:allValuesFrom
Property Axioms	rdfs:subPropertyOf, owl:inverseOf, rdfs:domain, rdfs:range, owl:SymmetricProperty, owl:AsymmetricProperty, owl:ReflexiveProperty, owl:IrreflexiveProperty	owl:TransitiveProperty, owl:FunctionalProperty, owl:InverseFunctionalProperty, owl:propertyChainAxiom
Disjointness	owl:disjointWith, owl:propertyDisjointWith	Complex negative class expressions
Cardinality & Value	None	owl:minCardinality, owl:maxCardinality, owl:exactCardinality, owl:hasValue

(Note: While owl:someValuesFrom on the left-hand side of rdfs:subClassOf is restricted in strict OWL 2 QL, rdfs:domain and rdfs:range are allowed and act as the primary mechanism for inferring class membership from mapped properties).

3. How to Handle Expressive Axioms in Practice

Because real-world domain ontologies (like IOF Core or custom manufacturing schemas) routinely use OWL 2 DL constructs, you should isolate the TBox exposed to Ontop rather than stripping expressivity from your entire semantic layer:
1. Split Your TBox Modules: Maintain your full expressive ontology (OWL 2 DL) for offline reasoning, documentation, and governance, and generate a dedicated, stripped-down QL-compliant TBox view specifically for Ontop's configuration.
2. Push Unsupported Logic into SQL Views or Mappings:
	• If you need transitivity (such as multi-level Bill of Materials explosions), compute it in the database using a SQL Recursive CTE (WITH RECURSIVE) and map the flattened view in your .obda or .r2rml file.
	• If you need property chains or hasValue classification (e.g., inferring a class based on a specific status code), express the join or WHERE filter directly in the SQL source query of your mapping.
3. Enforce Profile Gates in CI: Run robot verify --profile QL (or robot reason with profile checks) against the specific .ttl file loaded by Ontop so non-QL axioms are caught before deployment. (Note: Ontop itself will log warnings and ignore unsupported axioms at startup rather than crashing, which can silently cause incomplete query results if unmonitored).
If you want, we can look at:
How to automatically extract or filter a QL-compliant TBox from an expressive OWL 2 DL ontology using ROBOT or PythonHow to rewrite a specific non-QL axiom (like a property chain or owl:hasValue rule) into an Ontop OBDA SQL mappingHow Ontop handles OWL 2 QL violations in its startup logs and how to fail builds on those warnings
Sponsored
Knowledge Graph Construction Guidance
To explore practical graph construction frameworks, expert sessions offer guidance.
Neo4j hosts a live 45-minute expert session led by Field CTO Jesus Barrasa on building knowledge graphs using ontologies.
Neo4j
https://go.neo4j.com
Ontology Integration Guide - Integrating Ontologies Guide
Ask the Expert: Using Ontologies to Guide Knowledge Graph Creation
AI can make mistakes, so double-check responses. Conversations aren't shared with advertisers, and they don't control AI responses.
