from datetime import date
from pathlib import Path

from sqlmesh.core.config import Config

config = Config(
    gateways={
        "duckdb": {
            "connection": {"type": "duckdb", "database": str(Path(__file__).resolve().parent / "db.db")}
        }
    },
    default_gateway="duckdb",
    ignore_patterns=[".ipynb_checkpoints/*", "models/raw/masking_helpers.py"],
    model_defaults={"dialect": "duckdb", "start": date(2026, 1, 7), "cron": "@daily"},
    linter={
        "enabled": True,
        "rules": ["ambiguousorinvalidcolumn", "invalidselectstarexpansion", "noambiguousprojections"],
    },
)
