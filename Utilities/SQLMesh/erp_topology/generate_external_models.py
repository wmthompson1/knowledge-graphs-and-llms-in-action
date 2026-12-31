#!/usr/bin/env python3
"""Generate SQLMesh external declarations from the checked-in ERP DDL."""

import argparse
import importlib.util
import sys
from pathlib import Path

from ruamel.yaml import YAML


ROOT = Path(__file__).resolve().parents[3]
FIXTURE = ROOT / "ontology/erp/ontop-ontology-poc/mrp_time_phased/generate_fixture.py"
OUTPUT = Path(__file__).with_name("external_models.yaml")


def declarations():
    spec = importlib.util.spec_from_file_location("erp_fixture_generator", FIXTURE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load fixture generator: {FIXTURE}")
    fixture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fixture)
    result = []
    for path in sorted(fixture.DDL.glob("*.sql")):
        _, schema, name, _, columns = fixture.parse_table(path)
        result.append({
            "name": f"erp_topology_fixture.{schema}.{name}",
            "dialect": "tsql",
            "columns": {column: data_type for column, _, _, data_type in columns},
        })
    if not result:
        raise ValueError("No ERP DDL files found")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check for stale declarations")
    args = parser.parse_args()
    yaml = YAML()
    yaml.width = 120
    import io
    text = io.StringIO()
    yaml.dump(declarations(), text)
    expected = text.getvalue()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != expected:
            print(f"External declarations are stale: {OUTPUT}", file=sys.stderr)
            return 1
    else:
        OUTPUT.write_text(expected, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
