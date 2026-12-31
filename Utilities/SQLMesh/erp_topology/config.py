from datetime import date
from pathlib import Path

from sqlmesh.core.config import (
    Config,
    DuckDBConnectionConfig,
    GatewayConfig,
    ModelDefaultsConfig,
)

config = Config(
    gateways={
        "duckdb": GatewayConfig(
            connection=DuckDBConnectionConfig(database=str(Path(__file__).resolve().parent.parent / "db.db")),
            state_schema="sqlmesh_erp_topology",
        )
    },
    default_gateway="duckdb",
    model_defaults=ModelDefaultsConfig(dialect="duckdb", start=date(2026, 1, 1)),
)
