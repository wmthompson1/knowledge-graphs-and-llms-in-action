#!/usr/bin/env python3
"""Create a deliberately incomplete, isolated manufacturing reasoning experiment."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from canonical_validation import ValidationError, _graph
from rdflib import OWL, RDF, RDFS, XSD, URIRef
from rdflib.compare import isomorphic, to_canonical_graph

SOURCE_HASHES = {
    "mfg.ttl": "3f4e31bcf1d1b3db84b566d9047ae625ec5ddfebb27b30dc47a03e692817250c",
    "quality.ttl": "694be4b1f769d6301394eb744509bebac64e033af35da8c37ed3070abd446be4",
    "finance.ttl": "b053b8ea4fe34c4f84ab6f6f3a744dfa488d85db6db56eebf0892db60227df8f",
    "catalog-v001.xml": "b5b8b95da3053dac9e9b56c8b44b9800f666fa68086abfcabecc033352cad4bb",
}
ANNOTATIONS = ("created", "creator", "description", "license", "title")
MFG = "https://purl.org/wmthompson/mfg#"
REPOSITORY = Path(__file__).resolve().parents[2]


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def project(root: Path, destination: Path, *, declarations_only: bool = False) -> dict:
    """Write a diagnostic candidate outside the repository, without changing source."""
    root = root.resolve()
    destination = destination.resolve()
    if destination.exists() or destination.is_relative_to(root) or destination.is_relative_to(REPOSITORY):
        raise ValidationError("Projection output must be a new directory outside the source and repository")
    data: dict[str, bytes] = {}
    for name, expected in SOURCE_HASHES.items():
        path = root / name
        if path.is_symlink() or not path.is_file():
            raise ValidationError(f"Missing, non-file, or symlinked source: {name}")
        data[name] = path.read_bytes()
        if _sha(data[name]) != expected:
            raise ValidationError(f"Source fingerprint does not match the evaluated baseline: {name}")

    graphs = {name: _graph(root / name, "turtle") for name in ("mfg.ttl", "quality.ttl", "finance.ttl")}
    removed: dict[str, list[str]] = {}
    added: dict[str, dict[str, list[str]]] = {}
    date_count = 0
    for name, graph in graphs.items():
        added[name] = {"annotation_properties": [], "classes": []}
        ranges = list(graph.triples((None, RDFS.range, XSD.date)))
        date_count += len(ranges)
        removed[name] = [] if declarations_only else sorted(str(subject) for subject, _, _ in ranges)
        if not declarations_only:
            for triple in ranges:
                graph.remove(triple)
        for term in ANNOTATIONS:
            iri = URIRef(f"http://purl.org/dc/terms/{term}")
            triple = (iri, RDF.type, OWL.AnnotationProperty)
            if triple not in graph:
                graph.add(triple)
                added[name]["annotation_properties"].append(str(iri))
        if name == "quality.ttl":
            for term in ("ProductionEvent", "Item", "WorkOrder"):
                iri = URIRef(MFG + term)
                triple = (iri, RDF.type, OWL.Class)
                if triple not in graph:
                    graph.add(triple)
                    added[name]["classes"].append(str(iri))
    if date_count != 9:
        raise ValidationError("The evaluated baseline must contain exactly nine date ranges")

    destination.mkdir()
    (destination / "catalog-v001.xml").write_bytes(data["catalog-v001.xml"])
    outputs = {}
    for name, graph in graphs.items():
        canonical = to_canonical_graph(graph)
        serialized = canonical.serialize(format="nt", encoding="utf-8")
        serialized = b"\n".join(sorted(line for line in serialized.splitlines() if line.strip())) + b"\n"
        target = destination / name
        target.write_bytes(serialized)
        if not isomorphic(graph, _graph(target, "turtle")):
            raise ValidationError(f"Projection serialization changed the graph: {name}")
        outputs[name] = _sha(serialized)
    if any((root / name).read_bytes() != content for name, content in data.items()):
        raise ValidationError("Canonical inputs changed during projection")
    report = {
        "scope": ("isolated declaration candidate; not canonical validation"
                  if declarations_only else
                  "isolated, incomplete projection; not canonical validation or semantic equivalence"),
        "transformation": {
            "id": "manufacturing-date-range-omission-v1",
            "generator_sha256": _sha(Path(__file__).read_bytes()),
            "declarations_only": declarations_only,
        },
        "source_sha256": SOURCE_HASHES,
        "projection_sha256": outputs,
        "catalog_sha256": _sha(data["catalog-v001.xml"]),
        "removed_date_ranges": removed,
        "added_declarations": added,
        "limitation": ("Original date ranges retained; candidate is not canonical validation."
                       if declarations_only else
                       "Nine date-range axioms are omitted; no full canonical consistency claim is justified."),
    }
    (destination / "projection-evidence.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--declarations-only", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = project(args.root, args.output, declarations_only=args.declarations_only)
    except (OSError, ValueError) as exc:
        print(f"Projection failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
