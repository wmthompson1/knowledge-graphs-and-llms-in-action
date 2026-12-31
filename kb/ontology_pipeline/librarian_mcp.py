#!/usr/bin/env python3
"""Local MCP librarian for the synthetic ontology-evidence knowledge loop."""

import os
from pathlib import Path

from knowledge_loop import KnowledgeLoop
from mcp.server.fastmcp import FastMCP
from ontology_mosaic import OntologyMosaic
from ontology_mosaic import validate_work_order_action as validate_action
from prepared_queries import PreparedQueries
from pydantic import StrictFloat, StrictInt, StrictStr
from structural_graph import configured_graph

mcp = FastMCP("ontology-knowledge-librarian")
loop = KnowledgeLoop()
prepared_queries = PreparedQueries(loop)


@mcp.tool()
def refresh_ontology_knowledge() -> dict:
    """Refresh metadata evidence from the operator-configured synthetic SQLMesh database."""
    database = os.environ.get("ERP_TOPOLOGY_METADATA_DB", "")
    if not database or not Path(database).is_absolute():
        raise ValueError("ERP_TOPOLOGY_METADATA_DB must name an absolute local metadata database")
    return loop.refresh(Path(database))


@mcp.tool()
def list_dataset_queries(module: str | None = None, limit: int = 50, offset: int = 0) -> dict:
    """List active module-scoped dataset-query identifiers, with pagination."""
    return loop.list_queries(module, limit, offset)


@mcp.tool()
def get_dataset_query(query_id: str) -> dict:
    """Get the checked-in OBDA source query and dataset for an identifier."""
    return loop.get_query(query_id)


@mcp.tool()
def register_dataset_query(module: str, mapping_id: str) -> dict:
    """Register an existing checked-in OBDA mapping for a named module."""
    return loop.register_query(module, mapping_id)


@mcp.tool()
def get_requirement_alignment() -> dict:
    """Return the MRP REQUIREMENT metadata evidence and its dataset-query ID."""
    return loop.requirement()


@mcp.tool()
def get_structural_neighbors(schema: str, table: str, limit: int = 100) -> dict:
    """Traverse immediate incoming and outgoing synthetic table foreign keys."""
    return configured_graph().neighbors(schema, table, limit)


@mcp.tool()
def classify_work_order_type(discriminator: str) -> dict:
    """Find mosaic classes for a WORK_ORDER.TYPE code without accessing ERP rows."""
    return OntologyMosaic(configured_graph()).classify(discriminator)


@mcp.tool()
def validate_work_order_action(action: str, discriminator: str,
                               base_order_quantity: StrictStr | StrictInt | StrictFloat | None = None) -> dict:
    """Validate modeled M/W action rules; quantity is the base order, not a component amount."""
    return validate_action(action, discriminator, base_order_quantity)


@mcp.tool()
def register_prepared_requirement(module: str = "mrp_time_phased") -> dict:
    """Register the prepared REQUIREMENT SQL/SPARQL templates with ontology provenance."""
    return prepared_queries.register_requirement(module)


@mcp.tool()
def register_prepared_time_phased(module: str = "mrp_time_phased") -> dict:
    """Register the 60-day part-specific source SQL/SPARQL pair."""
    return prepared_queries.register_time_phased(module)


@mcp.tool()
def bind_prepared_time_phased(query_id: str, part_id: str, start_date: str,
                              end_date: str | None = None) -> dict:
    """Validate a 60-day query; end is derived when omitted or null, and nothing is executed."""
    return prepared_queries.bind_time_phased(query_id, part_id, start_date, end_date)


@mcp.tool()
def get_prepared_query(query_id: str) -> dict:
    """Get a registered prepared SQL/SPARQL pair after checking its provenance."""
    return prepared_queries.get(query_id)


if __name__ == "__main__":
    mcp.run(transport="stdio")
