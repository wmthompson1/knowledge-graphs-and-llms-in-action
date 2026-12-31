#!/usr/bin/env python3
"""Independently check the narrowly specified manufacturing projection experiment."""

from __future__ import annotations

import json
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import rdflib
from rdflib import OWL, RDF, RDFS, XSD, Graph, URIRef
from rdflib.compare import isomorphic
from rdflib.exceptions import ParserError
from rdflib.plugins.parsers.notation3 import BadSyntax

import canonical_validation as validation

BASELINE = Path(__file__).with_name("manufacturing-validation-manifest.json")
BASELINE_SHA256 = "9f7c68da5dce9e336dcc51f3d2e1b2389c6123e013477e9c1b1314e6c62e9d86"
GENERATOR_SHA256 = "8d395ab6dddaf7e772f79e59249eb228099949ebcc680d2bf044d921574d4327"
RECIPE = "manufacturing-date-range-omission-v1"
CHECKS = ("source_integrity", "imports", "transformation", "evidence", "reasoner_input", "approval")
DATES = {
    "mfg.ttl": (
        "https://purl.org/wmthompson/mfg#bomEffectiveDate",
        "https://purl.org/wmthompson/mfg#plannedEndDate",
        "https://purl.org/wmthompson/mfg#plannedStartDate",
    ),
    "quality.ttl": (
        "https://purl.org/wmthompson/quality#caCompletedDate",
        "https://purl.org/wmthompson/quality#caTargetDate",
        "https://purl.org/wmthompson/quality#inspectionDate",
        "https://purl.org/wmthompson/quality#ncrClosedDate",
        "https://purl.org/wmthompson/quality#ncrRaisedDate",
    ),
    "finance.ttl": ("https://purl.org/wmthompson/finance#valuationDate",),
}
ANNOTATIONS = tuple(
    "http://purl.org/dc/terms/" + name
    for name in ("created", "creator", "description", "license", "title")
)


def _result(status: str, message: str, **details: Any) -> dict[str, Any]:
    return {"status": status, "message": message, **details}


def _set(items: list[dict[str, Any]]) -> set[str]:
    return {json.dumps(item, sort_keys=True, separators=(",", ":")) for item in items}


def _unpack(items: set[str]) -> list[dict[str, Any]]:
    return [json.loads(item) for item in sorted(items)]


def verify(source: Path, projection: Path, manifest: dict[str, Any],
           evidence_bytes: bytes) -> dict[str, Any]:
    """Compare complete RDF graphs against the independent recipe, not generator output claims.

    The caller must pass the same private snapshot that will be supplied to the
    OWL observer. This check is not an approval or a hostile-host attestation.
    """
    report: dict[str, Any] = {
        "overall": "BLOCKED",
        "recipe": RECIPE,
        "verifier_sha256": validation._sha(Path(__file__).read_bytes()),
        "checks": {name: _result("NOT_RUN", "Prerequisite not satisfied") for name in CHECKS},
        "limitations": [
            "The projection-scoped POC boundary is approved, but the pinned baseline and recipe are not independently authenticated approvals.",
            "Generator identity is self-reported and cannot prove which executable produced the files.",
            "Graph comparison and OWL inventory support only the POC observer's RDF/OWL fragment.",
        ],
    }
    checks = report["checks"]
    stage = "source_integrity"
    try:
        baseline_bytes = BASELINE.read_bytes()
        if validation._sha(baseline_bytes) != BASELINE_SHA256:
            raise validation.ValidationError("Experimental baseline manifest fingerprint differs")
        baseline = json.loads(baseline_bytes)
        source_bytes = validation._read_manifest(baseline, source)
        source_hashes = {name: validation._sha(data) for name, data in source_bytes.items()}
        checks[stage] = _result("PASS", "Source bytes match the pinned experimental baseline",
                                manifest_sha256=BASELINE_SHA256, inputs=source_hashes)

        stage = "imports"
        if manifest.get("scope") != "projection":
            raise validation.ValidationError("Lineage verification requires projection scope")
        expected_identity = [(item["iri"], item["path"]) for item in baseline["ontologies"]]
        actual_identity = [(item["iri"], item["path"]) for item in manifest["ontologies"]]
        if (manifest["entrypoint"] != baseline["entrypoint"]
                or manifest["catalog"]["path"] != baseline["catalog"]["path"]
                or actual_identity != expected_identity):
            raise validation.ValidationError("Projection closure differs from the baseline manifest")
        projection_bytes = validation._read_manifest(manifest, projection)
        if projection_bytes[baseline["catalog"]["path"]] != source_bytes[baseline["catalog"]["path"]]:
            raise validation.ValidationError("Projection catalog differs from the canonical catalog")
        with tempfile.TemporaryDirectory(prefix="projection-source-") as directory:
            snapshot = Path(directory)
            for name, data in source_bytes.items():
                (snapshot / name).write_bytes(data)
            source_graphs = validation._resolve(baseline, snapshot)
            projected_graphs = validation._resolve(manifest, projection)
            source_inventory = validation._inventory(source_graphs, baseline, snapshot)
            projected_inventory = validation._inventory(projected_graphs, manifest, projection)
            checks[stage] = _result("PASS", "Both local catalog closures and supported OWL inventories resolve",
                                    ontologies=sorted(source_graphs))

            stage = "transformation"
            changes = {}
            added = {}
            for doc in baseline["ontologies"]:
                name, iri = doc["path"], doc["iri"]
                original = source_graphs[iri]
                projected = projected_graphs[iri]
                actual_dates = sorted(str(s) for s in original.subjects(RDFS.range, XSD.date))
                if actual_dates != list(DATES[name]):
                    raise validation.ValidationError(f"Unexpected canonical date ranges in {name}")
                expected = Graph()
                for triple in original:
                    expected.add(triple)
                for term in DATES[name]:
                    expected.remove((URIRef(term), RDFS.range, XSD.date))
                added[name] = {"annotation_properties": [], "classes": []}
                for term in ANNOTATIONS:
                    declaration = (URIRef(term), RDF.type, OWL.AnnotationProperty)
                    if declaration not in expected:
                        expected.add(declaration)
                        added[name]["annotation_properties"].append(term)
                if not isomorphic(expected, projected):
                    raise validation.ValidationError(f"Unexpected added, omitted, or changed RDF in {name}")
                src = next(item for item in source_inventory["documents"] if item["iri"] == iri)
                dst = next(item for item in projected_inventory["documents"] if item["iri"] == iri)
                before, after = _set(src["axioms"]), _set(dst["axioms"])
                if src["annotations"] != dst["annotations"] or src["imports"] != dst["imports"] or src["version"] != dst["version"]:
                    raise validation.ValidationError(f"Ontology annotations, imports, or version changed in {name}")
                changes[name] = {
                    "preserved_axioms": _unpack(before & after),
                    "omitted_axioms": _unpack(before - after),
                    "added_axioms": _unpack(after - before),
                    "preserved_ontology_annotations": src["annotations"],
                    "preserved_imports": src["imports"],
                    "version": src["version"],
                }
            checks[stage] = _result(
                "PASS", "Projection graphs match the exact independent recipe",
                parameters={"declarations_only": False}, rdflib_version=rdflib.__version__,
                changes=changes,
            )

        stage = "evidence"
        evidence = json.loads(evidence_bytes)
        expected_transformation = {
            "id": RECIPE, "generator_sha256": GENERATOR_SHA256, "declarations_only": False,
        }
        projection_hashes = {
            doc["path"]: validation._sha(projection_bytes[doc["path"]])
            for doc in baseline["ontologies"]
        }
        if (not isinstance(evidence, dict)
                or set(evidence) != {"scope", "transformation", "source_sha256", "projection_sha256",
                                     "catalog_sha256", "removed_date_ranges", "added_declarations", "limitation"}
                or evidence.get("scope") != "isolated, incomplete projection; not canonical validation or semantic equivalence"
                or evidence.get("limitation") != "Nine date-range axioms are omitted; no full canonical consistency claim is justified."
                or evidence.get("transformation") != expected_transformation
                or evidence.get("source_sha256") != source_hashes
                or evidence.get("projection_sha256") != projection_hashes
                or evidence.get("catalog_sha256") != source_hashes[baseline["catalog"]["path"]]
                or evidence.get("removed_date_ranges") != {name: list(items) for name, items in DATES.items()}
                or evidence.get("added_declarations") != added):
            raise validation.ValidationError("Projection evidence is missing, inconsistent, or outside the recipe")
        if validation._read_manifest(baseline, source) != source_bytes:
            raise validation.ValidationError("Canonical inputs changed during lineage verification")
        checks[stage] = _result("PASS", "Evidence matches independently reconstructed transformation and input hashes",
                                evidence_sha256=validation._sha(evidence_bytes), outputs=projection_hashes,
                                claimed_generator_sha256=GENERATOR_SHA256)
        checks["approval"] = _result(
            "BLOCKED", "POC acceptance boundary approved; exact recipe and baseline approval not independently authenticated"
        )
    except (OSError, ValueError, TypeError, KeyError, ET.ParseError, ParserError, BadSyntax) as exc:
        checks[stage] = _result("FAIL", str(exc))
    return report
