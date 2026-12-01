#!/usr/bin/env python3
"""Query a generated planning graph and write SPARQL Results JSON."""

import argparse
import sys
from pathlib import Path

from rdflib import Graph
from rdflib.exceptions import Error as RDFLibError


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        graph = Graph().parse(data=args.graph.read_text(encoding="utf-8"), format="turtle")
        query = Path(__file__).with_name("matrix.rq").read_text(encoding="utf-8")
        result = graph.query(query).serialize(format="json")
        args.output.write_bytes(result)
    except (OSError, ValueError, RDFLibError) as exc:
        print(f"Query failed: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote SPARQL results to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
