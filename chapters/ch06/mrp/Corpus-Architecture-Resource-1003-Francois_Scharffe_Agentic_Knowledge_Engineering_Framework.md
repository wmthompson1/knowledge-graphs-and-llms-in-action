# François Scharffe’s Framework for Agentic Knowledge Engineering

*Compiled: December 25, 2026*
*Context: Integration notes for Semantic Layer First / Ontop OBDA / ERP Knowledge Graph workflows...*

---

## 1\. Overview & Primary Sources

François Scharffe (founder of the Knowledge Graph Conference and practicing enterprise knowledge architect) developed **KEy: A Knowledge Engineering Harness** (presented at RPI in July 2026\) and detailed his framework on *Knowledge Graph Insights* Episode 58 (October 12, 2026), *"An Agentic Harness for Knowledge Engineers"* \[cite: 1.1.1, 1.1.2\].

* **Coding Loop Foundation:** Built in **VS Code**
* **Why a Dedicated KE Harness:** General software engineering harnesses optimize for code generation, whereas knowledge engineering combines ontology modeling, data engineering, and enterprise data management in repeatable, self-contained workflows \[cite: 1.1.1\].
* **Human-in-the-Loop Reality:** Even with automated tooling, substantial human oversight remains necessary because enterprise knowledge graphs involve complex dependencies and transformations that agents can mishandle \[cite: 1.1.3\].

### Primary References

* **Invited Talk:** *"KEy: A Knowledge Engineering Harness"* — Rensselaer Polytechnic Institute (July 8, 2026): [https\://tw.rpi.edu/media/invited-talk-key-knowledge-engineering-harness-francois-scharffe](https://tw.rpi.edu/media/invited-talk-key-knowledge-engineering-harness-francois-scharffe) \[cite: 1.1.2\]
* **Podcast & Transcript:** *Knowledge Graph Insights*, Episode 58 (October 12, 2026): [https\://knowledgegraphinsights.com/francois-scharffe/](https://knowledgegraphinsights.com/francois-scharffe/) \[cite: 1.1.1\]
* **Video:** [https\://www\.youtube.com/watch?v=hgdVhQET-rg](https://www.youtube.com/watch?v=hgdVhQET-rg) \[cite: 1.1.4\]

---

## 2\. Core Components of the Framework

1. **Source System Connectors (Tools / MCP):** Agents must communicate directly with both structured and unstructured source systems to inspect real schemas and extract structured knowledge before modeling \[cite: 1.1.1\].
2. **Procedural Skills:** Reusable skill definitions encode procedural knowledge about *how* the knowledge graph is built—covering data profiling, competency question generation, ontology term reuse, mapping authoring, and entity resolution \[cite: 1.1.1, 1.1.3\].
3. **Workflow Stages:**
   * **Data Profiling:** Analyze source systems, inspect fields, and identify structural constraints \[cite: 1.1.1\].
   * **Competency Questions (CQs):** Derive formal CQs from business requirements defining what the knowledge graph must answer \[cite: 1.1.1\].
   * **Ontology Modeling & Reuse:** Map requirements to reusable ontology terms before creating new classes or properties \[cite: 1.1.1, 1.1.3\].
   * **Mapping & Virtualization / Materialization:** Author mappings (e.g., OBDA/R2RML) and perform entity resolution into either a graph database or virtualized query layer \[cite: 1.1.1, 1.1.3\].
4. **Specialized Sub-Agents & Critic Loops:** Reliability is improved by separating execution tasks across specialized tools/sub-agents, plans, scenarios, and **critic agents** that audit outputs independently \[cite: 1.1.1, 1.1.3\].
5. **Traceability, Introspection & Cost Control:**
   * Retain full traces of conversation history, tool calls, intermediate steps, and data for later analysis (including AI-assisted introspection) \[cite: 1.1.1\].
   * Swap one parameter at a time (e.g., model, tool, or skill) to evaluate outcomes, **token spend**, and efficiency—because knowledge engineering workflows consume significant tokens \[cite: 1.1.1\].

---

## 3\. Mapping to Your Local ERP / Ontop Repository

| Scharffe Framework Primitive           | Your Local Repository Equivalent                                                                                                                |
| :------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------- |
| **Minimal Loop **                      | VS Code \+ GitHub Copilot Agent scoped via root `.github/copilot-instructions.md`                                                             |
| **Source System Connectors**     | Local stdio MCP server (`kb/ontology_pipeline/librarian_mcp.py`) backed by `erp_topology.duckdb`                                            |
| **Procedural Skills**            | On-demand skill `.github/skills/ontop-obda/SKILL.md` encoding `https://purl.org/wmthompson/` namespaces and `catalog-v001.xml` resolution |
| **Critic & Deterministic Gates** | `mapping_drift_check.py` (SQLGlot AST checks), ROBOT `validate` / `verify`, and SHACL shapes in `.venv-shacl`                           |
| **Traces & Governance**          | Plan 023C LangGraph 1.0 HITL state machine (`state.py`, `nodes.py`, `graph.py`) with empirical fact hashes and scrutiny decay caps        |
