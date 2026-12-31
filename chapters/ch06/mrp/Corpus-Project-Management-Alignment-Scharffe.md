  
 Corpus-Project-Management-Alignment-Scharffe

---

 Mapping Scharff framework to the Local ERP / Ontop Repository

| Scharffe Framework Primitive | Your Local Repository Equivalent |
| :---- | :---- |
| **Minimal Loop (Pi)** | VS Code \+ GitHub Copilot Agent scoped via root .github/copilot-instructions.md |
| **Source System Connectors** | Local stdio MCP server (kb/ontology\_pipeline/librarian\_mcp.py) backed by erp\_topology.duckdb |
| **Procedural Skills** | On-demand skill .github/skills/ontop-obda/SKILL.md encoding https\://purl.org/wmthompson/ namespaces and catalog-v001.xml resolution |
| **Critic & Deterministic Gates** | mapping\_drift\_check.py (SQLGlot AST checks), ROBOT validate / verify, and SHACL shapes in .venv-shacl |
| **Traces & Governance** | Plan 023C LangGraph 1.0 HITL state machine (state.py, nodes.py, graph.py) with empirical fact hashes and scrutiny decay caps |

 

