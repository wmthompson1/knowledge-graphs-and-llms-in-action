# Knowledge loop and librarian: a worked example

This guide demonstrates the local **metadata-only** knowledge loop and its
MCP librarian. The example uses the synthetic ERP catalog, not production
data. It discovers a registered MRP dataset query, classifies a work-order
type, and validates proposed actions against the ontology mosaic.

## 1. What participates in the loop?

```text
Synthetic SQL Server catalog -> SQLMesh metadata views -> alignment
  -> local dataset-query registry -> librarian MCP
  -> structural graph + ontology mosaic -> classification
  -> local ontology + OWL-RL + SHACL -> action validation
```

SQLMesh captures tables, columns, and foreign keys from the empty synthetic
catalog; the alignment uses SQLGlot to check the existing OBDA source
projections against that metadata. The registry associates a module and
dataset with a checked-in mapping and a content-derived identifier. The
librarian exposes those entries and related tools to a local MCP client.

The structural graph holds catalog relationships. The separate ontology
mosaic adds domain meaning: `M` identifies an engineering master and `W`
identifies a work order. The action validator builds a **transient** RDF graph,
classifies its supplied discriminator with OWL-RL, then evaluates SHACL
shapes. It reads the checked-in mosaic file directly; it does not fetch the
published graph or an ERP record. The graph-backed classification tool is a
separate lookup.

This is an explicit, operator-driven loop: refreshing the registry and
publishing graphs are separate operations. It does not automatically learn
from, persist, or execute validation decisions.

## 2. Prepare and inspect the registry

From the repository root, use a Python environment with the
[root requirements](../../requirements.txt) installed. In this checkout, the
following uses the existing local snapshot and graph configuration:

```sh
export ERP_TOPOLOGY_METADATA_DB="$PWD/kb/ontology_pipeline/state/erp_topology.duckdb"
export ERP_GRAPH_URL="$(cat kb/ontology_pipeline/state/arangodb-url)"
export ERP_GRAPH_PASSWORD_FILE="$PWD/kb/ontology_pipeline/state/arangodb-writer-password"
python kb/ontology_pipeline/knowledge_loop.py list --module mrp_time_phased --limit 5
```

The observed result contains one active `mrp_time_phased` entry:
`M_Requirement`, selecting `erp_topology_fixture.dbo.REQUIREMENT`. Its
identifier has the form:

```text
urn:kgla:dataset-query:v1:mrp_time_phased:erp_topology_fixture:dbo:REQUIREMENT:sha256:7a76857acd6df514bf463a41838e77fb48c97710ce81dceab200124250cd546d
```

This ID identifies a **module, dataset, and exact OBDA source SQL**, not an
ERP row or an MRP result. Discover it rather than hard-coding it: changing
the source SQL changes the ID. The separate prepared SQL/SPARQL registry
identifies templates; changing their parameter values does not change their
prepared-query ID.

In another checkout, first materialize the fixture using the
[topology instructions](../../Utilities/SQLMesh/erp_topology/README.md), then
use its absolute `Utilities/SQLMesh/db.db` path for
`ERP_TOPOLOGY_METADATA_DB`. The retained snapshot above is checkout-specific;
the shared database needs the topology development views materialized before
it can be used. To refresh existing local registry evidence explicitly:

```sh
python kb/ontology_pipeline/knowledge_loop.py refresh --metadata-db "$ERP_TOPOLOGY_METADATA_DB"
```

See the [setup instructions](./README.md#structural-graph) for provisioning
the authenticated loopback-only ArangoDB graph in a new checkout. Do not put
passwords in the guide or source files.

## 3. Run the librarian demonstration

With the same environment variables set, run this MCP client from the
repository root. It launches the librarian over local stdio and prints real
tool results. The Python interpreter must have the root requirements.

```sh
python - <<'PY'
import asyncio
import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    server = StdioServerParameters(
        command=sys.executable,
        args=["-B", "kb/ontology_pipeline/librarian_mcp.py"],
        env=dict(os.environ),
    )
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            async def call(name, arguments):
                result = await session.call_tool(name, arguments)
                if result.isError:
                    raise RuntimeError(result.content[0].text)
                return json.loads(result.content[0].text)

            listing = await call("list_dataset_queries", {
                "module": "mrp_time_phased", "limit": 5
            })
            entry = listing["queries"][0]
            detail = await call("get_dataset_query", {"query_id": entry["id"]})
            print("Registry:", entry["id"], "active:", detail["active"])
            print("Classification:", await call(
                "classify_work_order_type", {"discriminator": "M"}
            ))
            for arguments in [
                {"action": "LaborTicketAction", "discriminator": "M"},
                {"action": "IssueMaterialAction", "discriminator": "M",
                 "base_order_quantity": 1},
                {"action": "IssueMaterialAction", "discriminator": "M",
                 "base_order_quantity": 2},
                {"action": "LaborTicketAction", "discriminator": "W"},
            ]:
                print("Validation:", await call("validate_work_order_action", arguments))

asyncio.run(main())
PY
```

The graph-backed classification returns `EngineeringMaster` for `M`. The
observed validation outcomes are:

| Action | Type | Base order quantity | `conforms` | Interpretation |
| --- | --- | --- | --- | --- |
| `LaborTicketAction` | `M` | omitted | `false` | Labor cannot target an engineering master. |
| `IssueMaterialAction` | `M` | `1` | `true` | The unitized-master rule passes. |
| `IssueMaterialAction` | `M` | `2` | `false` | The base order quantity must equal 1. |
| `LaborTicketAction` | `W` | omitted | `true` | The modeled master prohibition does not apply. |

For example, the first validation result is:

```json
{
  "conforms": false,
  "action": "LaborTicketAction",
  "discriminator": "M",
  "target_class": "http://example.com/erp/mosaic#EngineeringMaster",
  "violations": ["Labor tickets cannot target an engineering master."]
}
```

For an `M` material action, omitting `base_order_quantity` also fails. The
quantity is the **base order/template quantity**, not a component's BOM
quantity. Unknown actions or discriminator codes and invalid numbers produce
tool errors rather than an approval. A `W` material action has no quantity
rule in this pass.

## 4. Interpret and maintain the result

`conforms: true` means only that the supplied action passed the **modeled**
constraints. It is not permission to post an ERP transaction. The validator
does not check `WORK_ORDER.STATUS`, release, inventory, BOM component
quantities, lot scaling, or all other business rules; scheduling actions are
not modeled. It does not validate real ERP data or calculate a time-phased
MRP dataset.

Registry reads reject changed source fingerprints until refresh. The
graph-backed classifier rejects a stale mosaic after a structural snapshot,
OBDA mapping, or mosaic change; republish with
`python kb/ontology_pipeline/ontology_mosaic.py publish`. The action validator
instead reads and validates the current local ontology file independently of
graph publication. Both operate on trusted local artifacts; neither proves
production schema parity or SME approval. For additional commands and
boundaries, see the [knowledge-loop README](./README.md).
