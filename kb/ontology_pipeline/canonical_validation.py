#!/usr/bin/env python3
"""Non-production, fail-closed validation of an explicitly supported OWL fragment."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import rdflib
from rdflib import OWL, RDF, RDFS, XSD, BNode, Graph, Literal, URIRef
from rdflib.compare import to_canonical_graph
from rdflib.exceptions import ParserError
from rdflib.plugins.parsers.notation3 import BadSyntax

GATES = ("integrity", "imports", "preservation", "profile", "logic")
OBSERVER = Path(__file__).with_name("CanonicalOwlObserver.java")
ROBOT_SHA256 = "53cd275c8e4c0dad1fc2c1c34174876795cd7d6b6926e1444adcbb0cb3c7ab26"
ECJ_SHA256 = "05cc22a24e7982970f63a405fc6c820bc80b806f27f3c5a6236fc475f8f7152b"
CATALOG_NS = "{urn:oasis:names:tc:entity:xmlns:xml:catalog}"


class ValidationError(ValueError):
    """Input or evidence does not meet the POC validation contract."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _file(root: Path, name: str) -> Path:
    if not isinstance(name, str) or Path(name).name != name or name in ("", ".", ".."):
        raise ValidationError(f"Only local, flat file names are supported: {name!r}")
    path = root / name
    if path.is_symlink() or not path.is_file():
        raise ValidationError(f"Missing, non-file, or symlinked input: {name}")
    return path


def _graph(path: Path, rdf_format: str) -> Graph:
    normal = rdflib.NORMALIZE_LITERALS
    rdflib.NORMALIZE_LITERALS = False
    try:
        return Graph().parse(path, format=rdf_format)
    finally:
        rdflib.NORMALIZE_LITERALS = normal


def _read_manifest(manifest: dict[str, Any], root: Path) -> dict[str, bytes]:
    if set(manifest) != {"scope", "entrypoint", "catalog", "ontologies"}:
        raise ValidationError("Manifest must contain scope, entrypoint, catalog, and ontologies")
    if manifest["scope"] not in ("fixture", "canonical", "projection"):
        raise ValidationError("Manifest scope must be fixture, canonical, or projection")
    docs = manifest["ontologies"]
    catalog = manifest["catalog"]
    if not isinstance(docs, list) or not docs or not isinstance(catalog, dict):
        raise ValidationError("Manifest requires a catalog and a nonempty ontology list")
    if set(catalog) != {"path", "sha256"}:
        raise ValidationError("Catalog requires path and sha256")
    seen_iris: set[str] = set()
    seen_files: set[str] = set()
    entries = [catalog]
    for doc in docs:
        if not isinstance(doc, dict) or set(doc) != {"iri", "path", "sha256"}:
            raise ValidationError("Each ontology requires iri, path, and sha256")
        if not isinstance(doc["iri"], str) or not doc["iri"] or doc["iri"] in seen_iris:
            raise ValidationError("Ontology IRIs must be nonempty and unique")
        seen_iris.add(doc["iri"])
        entries.append(doc)
    if manifest["entrypoint"] not in seen_iris:
        raise ValidationError("Entrypoint is not in the manifest")
    contents: dict[str, bytes] = {}
    for item in entries:
        name, expected = item["path"], item["sha256"]
        if not isinstance(name, str) or name in seen_files:
            raise ValidationError("Manifest paths must be unique strings")
        if not isinstance(expected, str) or len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected):
            raise ValidationError(f"Invalid SHA-256 for {name}")
        data = _file(root, name).read_bytes()
        if _sha(data) != expected:
            raise ValidationError(f"Fingerprint mismatch: {name}")
        seen_files.add(name)
        contents[name] = data
    return contents


def _resolve(manifest: dict[str, Any], root: Path) -> dict[str, Graph]:
    catalog = ET.parse(_file(root, manifest["catalog"]["path"])).getroot()
    if catalog.tag != CATALOG_NS + "catalog":
        raise ValidationError("Unexpected XML catalog root")
    mapping: dict[str, str] = {}
    for item in catalog:
        if item.tag != CATALOG_NS + "uri" or "name" not in item.attrib or "uri" not in item.attrib:
            raise ValidationError("Only exact local catalog URI mappings are supported")
        iri, name = item.attrib["name"], item.attrib["uri"]
        if iri in mapping:
            raise ValidationError(f"Duplicate catalog mapping: {iri}")
        _file(root, name)
        mapping[iri] = name
    expected = {doc["iri"]: doc["path"] for doc in manifest["ontologies"]}
    if mapping != expected:
        raise ValidationError("Catalog does not match the manifest")
    graphs: dict[str, Graph] = {}
    pending = [manifest["entrypoint"]]
    while pending:
        iri = pending.pop()
        if iri in graphs:
            continue
        if iri not in mapping:
            raise ValidationError(f"Unmapped import: {iri}")
        graph = _graph(_file(root, mapping[iri]), "turtle")
        if set(graph.subjects(RDF.type, OWL.Ontology)) != {URIRef(iri)}:
            raise ValidationError(f"Ontology identity mismatch: {iri}")
        imports = set(graph.objects(URIRef(iri), OWL.imports))
        if any(not isinstance(item, URIRef) for item in imports):
            raise ValidationError(f"Non-IRI import in {iri}")
        graphs[iri] = graph
        pending.extend(str(item) for item in imports)
    if set(graphs) != set(mapping):
        raise ValidationError("Manifest includes an unreachable or missing ontology")
    return graphs


def _inventory(graphs: dict[str, Graph], manifest: dict[str, Any], snapshot: Path) -> dict[str, Any]:
    declarations = {
        OWL.Class: "class", OWL.NamedIndividual: "individual", OWL.ObjectProperty: "object_property",
        OWL.DatatypeProperty: "data_property", OWL.AnnotationProperty: "annotation_property",
    }
    known_classes = {s for graph in graphs.values() for s in graph.subjects(RDF.type, OWL.Class)}
    known_classes.update((OWL.Thing, OWL.Nothing))
    annotation_properties = {RDFS.label, RDFS.comment}
    annotation_properties.update(s for graph in graphs.values() for s in graph.subjects(RDF.type, OWL.AnnotationProperty))
    annotation_properties.update(URIRef(f"http://purl.org/dc/terms/{name}")
                                 for name in ("created", "creator", "description", "license", "title"))
    object_properties = {s for graph in graphs.values() for s in graph.subjects(RDF.type, OWL.ObjectProperty)}
    data_properties = {s for graph in graphs.values() for s in graph.subjects(RDF.type, OWL.DatatypeProperty)}
    if object_properties & data_properties:
        raise ValidationError("Object and data property declarations overlap")
    docs = []
    for doc in manifest["ontologies"]:
        graph = graphs[doc["iri"]]
        ontology = URIRef(doc["iri"])
        axioms: list[dict[str, Any]] = []
        annotations: list[dict[str, Any]] = []
        consumed = set()

        def take(subject, predicate, obj, graph=graph, consumed=consumed):
            triple = (subject, predicate, obj)
            if triple not in graph or triple in consumed:
                raise ValidationError(f"Missing or shared OWL structure: {triple}")
            consumed.add(triple)

        def one(subject, predicate, graph=graph):
            values = list(graph.objects(subject, predicate))
            if len(values) != 1:
                raise ValidationError(f"Expected one {predicate} for {subject}")
            take(subject, predicate, values[0])
            return values[0]

        def property_kind(prop):
            if prop in object_properties:
                return "object"
            if prop in data_properties:
                return "data"
            raise ValidationError(f"Unsupported undeclared property: {prop}")

        def expression(node, graph=graph):
            if isinstance(node, URIRef):
                return {"kind": "class", "iri": str(node)}
            if not isinstance(node, BNode):
                raise ValidationError(f"Unsupported class expression: {node}")
            if (node, OWL.unionOf, None) in graph:
                cursor = one(node, OWL.unionOf)
                operands = []
                visited = set()
                while cursor != RDF.nil:
                    if not isinstance(cursor, BNode) or cursor in visited:
                        raise ValidationError("Invalid or cyclic OWL union list")
                    visited.add(cursor)
                    member = one(cursor, RDF.first)
                    if not isinstance(member, URIRef):
                        raise ValidationError("Only named OWL union members are supported")
                    operands.append(str(member))
                    cursor = one(cursor, RDF.rest)
                if len(operands) < 2 or len(set(operands)) != len(operands):
                    raise ValidationError("OWL union must have at least two distinct members")
                return {"kind": "union", "members": sorted(operands)}
            take(node, RDF.type, OWL.Restriction)
            prop = one(node, OWL.onProperty)
            kind = property_kind(prop)
            predicates = (OWL.cardinality, OWL.minCardinality, OWL.maxCardinality, OWL.allValuesFrom)
            matches = [(predicate, obj) for predicate in predicates for obj in graph.objects(node, predicate)]
            if len(matches) != 1:
                raise ValidationError(f"Unsupported restriction: {node}")
            predicate, value = matches[0]
            take(node, predicate, value)
            result = {"kind": str(predicate), "property": str(prop), "property_kind": kind}
            if predicate == OWL.allValuesFrom:
                if kind != "object" or not isinstance(value, URIRef):
                    raise ValidationError("Only named object allValuesFrom fillers are supported")
                result["filler"] = str(value)
            else:
                if not isinstance(value, Literal) or value.datatype not in (XSD.integer, XSD.nonNegativeInteger):
                    raise ValidationError("Unsupported cardinality literal")
                lexical = str(value)
                if not lexical.isascii() or not lexical.isdecimal() or int(lexical) > 2147483647:
                    raise ValidationError("Invalid cardinality value")
                result["cardinality"] = int(lexical)
                result["source_literal"] = value.n3()
            return result

        imports = sorted(str(obj) for obj in graph.objects(ontology, OWL.imports))
        take(ontology, RDF.type, OWL.Ontology)
        for obj in graph.objects(ontology, OWL.imports):
            take(ontology, OWL.imports, obj)
        versions = list(graph.objects(ontology, OWL.versionIRI))
        if len(versions) > 1 or any(not isinstance(value, URIRef) for value in versions):
            raise ValidationError("Ontology version IRI must be a single IRI")
        if versions:
            take(ontology, OWL.versionIRI, versions[0])
        for subject, predicate, obj in graph:
            if (subject, predicate, obj) in consumed or isinstance(subject, BNode):
                continue
            if not isinstance(subject, URIRef):
                raise ValidationError("Non-IRI subject is unsupported")
            item: dict[str, Any] = {"subject": str(subject)}
            if predicate == RDF.type and obj in declarations:
                item["kind"] = declarations[obj]
            elif predicate == RDF.type and obj in (OWL.FunctionalProperty, OWL.TransitiveProperty):
                kind = property_kind(subject)
                if obj == OWL.TransitiveProperty and kind != "object":
                    raise ValidationError("Transitive data properties are unsupported")
                item.update(kind="functional" if obj == OWL.FunctionalProperty else "transitive",
                            property_kind=kind)
            elif predicate == RDFS.subClassOf:
                item.update(kind="subclass_expression", expression=expression(obj))
            elif predicate == OWL.disjointWith and isinstance(obj, URIRef):
                item.update(kind="disjoint", object=str(obj))
            elif predicate == RDFS.range:
                kind = property_kind(subject)
                if kind == "data":
                    if not isinstance(obj, URIRef):
                        raise ValidationError("Only named data ranges are supported")
                    item.update(kind="data_range", object=str(obj))
                else:
                    item.update(kind="object_range", expression=expression(obj))
            elif predicate == RDF.type and obj in known_classes:
                item.update(kind="class_assertion", object=str(obj))
            elif predicate in annotation_properties and isinstance(obj, (URIRef, Literal)):
                item.update(kind="annotation", property=str(predicate), value=str(obj))
                if isinstance(obj, URIRef):
                    item["value_kind"] = "iri"
                else:
                    item.update(value_kind="literal", language=obj.language or "",
                                datatype=str(obj.datatype or XSD.string))
                if subject == ontology:
                    annotations.append(item)
                    take(subject, predicate, obj)
                    continue
            else:
                raise ValidationError(f"Unsupported RDF/OWL statement: {subject.n3()} {predicate.n3()} {obj.n3()}")
            take(subject, predicate, obj)
            axioms.append(item)
        remaining = set(graph) - consumed
        if remaining:
            raise ValidationError(f"Unsupported or unconsumed RDF/OWL statements: {len(remaining)}")
        triples = sorted(f"{s.n3()} {p.n3()} {o.n3()} ." for s, p, o in to_canonical_graph(graph))
        axioms.sort(key=lambda item: json.dumps(item, sort_keys=True))
        annotations.sort(key=lambda item: json.dumps(item, sort_keys=True))
        docs.append({
            "iri": doc["iri"], "path": str(snapshot / doc["path"]),
            "axioms": axioms, "annotations": annotations, "imports": imports,
            "version": str(versions[0]) if versions else None,
            "source_triples": triples,
        })
    entry = next(doc for doc in docs if doc["iri"] == manifest["entrypoint"])
    return {"entry_path": entry["path"], "documents": docs}


def _run(command: list[str], timeout: int) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)


def _result(status: str, message: str, **evidence: Any) -> dict[str, Any]:
    return {"status": status, "message": message, **evidence}


def validate(manifest: dict[str, Any], root: Path, *, java: Path, robot: Path, ecj: Path,
             timeout: int = 120, projection_source: Path | None = None) -> dict[str, Any]:
    """Run POC gates. A passing fixture is not publication approval."""
    report: dict[str, Any] = {
        "scope": "non-production POC; manifest authorization and production readiness not established",
        "overall": "NOT_RUN",
        "gates": {gate: _result("NOT_RUN", "Prerequisite not satisfied") for gate in GATES},
        "manifest_canonical_json_sha256": _sha(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()),
        "invocation": {"manifest": manifest, "root": str(root.resolve()), "java": str(java.resolve()),
                       "robot": str(robot.resolve()), "ecj": str(ecj.resolve()), "timeout": timeout,
                       "projection_source": str(projection_source.resolve()) if projection_source else None},
    }
    gates = report["gates"]
    try:
        contents = _read_manifest(manifest, root)
    except (ValidationError, OSError, TypeError) as exc:
        gates["integrity"] = _result("FAIL", str(exc))
        report["overall"] = "BLOCKED"
        return report
    report["scope"] = (
        f"non-production {manifest['scope']} POC; manifest authorization and production readiness not established"
    )
    gates["integrity"] = _result("PASS", "Input bytes match the supplied manifest",
                                  inputs={name: _sha(data) for name, data in contents.items()})

    with tempfile.TemporaryDirectory(prefix="canonical-validation-") as directory:
        snapshot = Path(directory) / "inputs"
        work = Path(directory) / "work"
        snapshot.mkdir()
        work.mkdir()
        for name, data in contents.items():
            (snapshot / name).write_bytes(data)
        lineage_evidence: bytes | None = None
        if manifest["scope"] == "projection":
            if projection_source is None:
                report["lineage"] = _result(
                    "BLOCKED", "No canonical source provided for independent projection verification"
                )
            else:
                import projection_lineage

                try:
                    lineage_evidence = _file(root, "projection-evidence.json").read_bytes()
                except (ValidationError, OSError) as exc:
                    report["lineage"] = _result("FAIL", f"Projection evidence unavailable: {exc}")
                    report["overall"] = "BLOCKED"
                    return report
                report["lineage"] = projection_lineage.verify(
                    projection_source, snapshot, manifest, lineage_evidence
                )
                if report["lineage"]["checks"]["evidence"]["status"] != "PASS":
                    report["overall"] = "BLOCKED"
                    return report
        elif projection_source is not None:
            report["lineage"] = _result("FAIL", "Projection source is only valid for projection scope")
            report["overall"] = "BLOCKED"
            return report
        try:
            graphs = _resolve(manifest, snapshot)
        except (ValidationError, OSError, ET.ParseError, ParserError, BadSyntax, ValueError) as exc:
            gates["imports"] = _result("FAIL", str(exc))
            report["overall"] = "BLOCKED"
            return report
        gates["imports"] = _result("PASS", "Local manifest closure resolved",
                                   ontologies=sorted(graphs))
        try:
            inventory = _inventory(graphs, manifest, snapshot)
        except ValidationError as exc:
            gates["preservation"] = _result("BLOCKED", str(exc))
            report["overall"] = "BLOCKED"
            return report

        source_inventory = [
            {key: value for key, value in doc.items() if key != "path"}
            for doc in inventory["documents"]
        ]
        report["evidence"] = {
            "source_inventory": source_inventory,
            "source_inventory_sha256": _sha(json.dumps(
                source_inventory, sort_keys=True, separators=(",", ":")
            ).encode()),
        }
        observer_started = False
        try:
            if not java.is_file() or not robot.is_file() or not ecj.is_file():
                raise ValidationError("Java, ROBOT, and ECJ must be existing local files")
            if _sha(robot.read_bytes()) != ROBOT_SHA256 or _sha(ecj.read_bytes()) != ECJ_SHA256:
                raise ValidationError("ROBOT or ECJ fingerprint does not match the pinned POC version")
            unshare = shutil.which("unshare")
            if not unshare:
                raise ValidationError("Linux unshare is required to block network access")
            isolation = [unshare, "--user", "--map-root-user", "--net"]
            version = _run(isolation + [str(java), "-version"], timeout)
            if version.returncode:
                raise ValidationError(f"Java version check failed ({version.returncode}): {version.stderr.strip()}")
            compile_command = isolation + [str(java), "-jar", str(ecj), "-17", "-cp", str(robot),
                                           "-d", str(work), str(OBSERVER)]
            compiled = _run(compile_command, timeout)
            if compiled.returncode:
                raise ValidationError(
                    f"Observer compilation failed ({compiled.returncode}): {(compiled.stderr or compiled.stdout).strip()}"
                )
            observer_input = work / "observer-input.json"
            observer_output = work / "observer-output.json"
            observer_input.write_text(json.dumps(inventory), encoding="utf-8")
            command = isolation + [str(java), "-cp", f"{work}:{robot}", "CanonicalOwlObserver",
                                   str(observer_input), str(observer_output)]
            observer_started = True
            observed = _run(command, timeout)
            if observed.returncode:
                raise ValidationError(f"OWL observer failed ({observed.returncode}): {observed.stderr.strip()}")
            observer_bytes = observer_output.read_bytes()
            output = json.loads(observer_bytes)
            report["tools"] = {
                "java_sha256": _sha(java.read_bytes()), "robot_sha256": ROBOT_SHA256,
                "ecj_sha256": ECJ_SHA256, "observer_sha256": _sha(OBSERVER.read_bytes()),
                "java_version": (version.stderr or version.stdout).strip(),
                "robot_version": "1.9.11", "owlapi_version": "4.5.29",
                "reasoner_version": "HermiT 1.4.5.456",
                "rdflib_version": rdflib.__version__, "observer_command": command,
            }
            report["evidence"].update({
                "inventory_sha256": _sha(observer_input.read_bytes()),
                "observer_result_sha256": _sha(observer_bytes),
                "observer_result": output,
            })
        except (OSError, ValueError, TypeError, subprocess.TimeoutExpired) as exc:
            gates["preservation"] = _result("BLOCKED", str(exc))
            if observer_started:
                gates["profile"] = _result("BLOCKED", "Observer did not provide complete execution evidence")
                gates["logic"] = _result("BLOCKED", "Observer did not provide complete execution evidence")
            report["overall"] = "BLOCKED"
            return report

        try:
            if any(_file(root, name).read_bytes() != data or (snapshot / name).read_bytes() != data
                   for name, data in contents.items()):
                raise ValidationError("Original input or snapshot changed during validation")
            if lineage_evidence is not None and projection_source is not None:
                if _file(root, "projection-evidence.json").read_bytes() != lineage_evidence:
                    raise ValidationError("Projection evidence changed during validation")
                source_hashes = report["lineage"]["checks"]["source_integrity"]["inputs"]
                if any(_sha(_file(projection_source, name).read_bytes()) != expected
                       for name, expected in source_hashes.items()):
                    raise ValidationError("Canonical inputs changed during projection validation")
                reasoner_executed = (
                    isinstance(output, dict) and output.get("preserved") is True
                    and output.get("profile_pass") is True and isinstance(output.get("consistent"), bool)
                    and isinstance(output.get("unsatisfiable"), list)
                )
                report["lineage"]["checks"]["reasoner_input"] = _result(
                    "PASS" if reasoner_executed else "NOT_RUN",
                    "Verified snapshot supplied to the observer's reasoner"
                    if reasoner_executed else "Observer received the verified snapshot; no reasoner result",
                    snapshot_sha256={name: _sha(data) for name, data in contents.items()},
                    limitation="The reasoner uses the observer's loaded model; the local host and filesystem are trusted.",
                )
        except (OSError, ValidationError) as exc:
            gates["integrity"] = _result("FAIL", str(exc))
            gates["preservation"] = _result("BLOCKED", "Input integrity changed during observation")
            if lineage_evidence is not None:
                report["lineage"]["checks"]["reasoner_input"] = _result("FAIL", str(exc))
            report["overall"] = "BLOCKED"
            return report

        if (not isinstance(output, dict) or not isinstance(output.get("preserved"), bool)
                or not isinstance(output.get("differences"), list)
                or (output.get("preserved") and output["differences"])):
            gates["preservation"] = _result("BLOCKED", "OWL observer returned invalid evidence")
        elif not output["preserved"]:
            gates["preservation"] = _result("FAIL", "Loaded axiom, annotation, or import inventory differs",
                                             differences=output.get("differences"))
        else:
            gates["preservation"] = _result(
                "PASS",
                "All source triples mapped to supported constructs and match the loaded OWLAPI model",
                normalization="Cardinality literals mapped to nonnegative integers; source literals retained in inventory",
            )
        if gates["preservation"]["status"] != "PASS":
            if isinstance(output, dict) and "profile_pass" in output:
                gates["profile"] = _result("BLOCKED", "Executed diagnostically; preservation did not pass")
            if isinstance(output, dict) and "consistent" in output:
                gates["logic"] = _result("BLOCKED", "Executed diagnostically; preservation did not pass")
            report["overall"] = "BLOCKED"
            return report
        if not isinstance(output.get("profile_pass"), bool):
            gates["profile"] = _result("BLOCKED", "OWLAPI profile result is missing")
        elif not output["profile_pass"]:
            gates["profile"] = _result("FAIL", "Original closure is outside OWL 2 DL",
                                       violations=output.get("profile_violations", []))
        else:
            gates["profile"] = _result("PASS", "Original closure is in OWL 2 DL")
        if gates["profile"]["status"] != "PASS":
            report["overall"] = "BLOCKED"
            return report
        if not isinstance(output.get("consistent"), bool) or not isinstance(output.get("unsatisfiable"), list):
            gates["logic"] = _result("BLOCKED", "Reasoner result is missing")
        elif not output["consistent"] or output["unsatisfiable"]:
            gates["logic"] = _result("FAIL", "Inconsistent ontology or unsatisfiable named classes",
                                     consistent=output["consistent"], unsatisfiable=output["unsatisfiable"])
        else:
            gates["logic"] = _result("PASS", "Consistent; no unsatisfiable named classes")
        report["overall"] = gates["logic"]["status"]
        if manifest["scope"] == "canonical":
            report["overall"] = "BLOCKED"
            report["approval"] = "Canonical manifest approval is not independently established by this POC"
        elif manifest["scope"] == "projection":
            report["overall"] = "BLOCKED"
            report["approval"] = (
                "Projection lineage and authorization are not independently established by this POC"
                if projection_source is None else
                "Projection authorization is not independently established by this POC"
            )
        try:
            if any(_file(root, name).read_bytes() != data or (snapshot / name).read_bytes() != data
                   for name, data in contents.items()):
                raise ValidationError("Original input or snapshot changed during validation")
            if lineage_evidence is not None and projection_source is not None:
                source_hashes = report["lineage"]["checks"]["source_integrity"]["inputs"]
                if (_file(root, "projection-evidence.json").read_bytes() != lineage_evidence
                        or any(_sha(_file(projection_source, name).read_bytes()) != expected
                               for name, expected in source_hashes.items())):
                    raise ValidationError("Canonical inputs or projection evidence changed during validation")
        except (OSError, ValidationError) as exc:
            gates["integrity"] = _result("FAIL", str(exc))
            if lineage_evidence is not None:
                report["lineage"]["checks"]["reasoner_input"] = _result("FAIL", str(exc))
            report["overall"] = "BLOCKED"
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--java", type=Path, required=True)
    parser.add_argument("--robot", type=Path, required=True)
    parser.add_argument("--ecj", type=Path, required=True)
    parser.add_argument("--projection-source", type=Path,
                        help="Canonical source directory for independent projection lineage checks")
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    try:
        manifest_bytes = args.manifest.read_bytes()
        manifest = json.loads(manifest_bytes)
        result = validate(manifest, args.root, java=args.java, robot=args.robot, ecj=args.ecj,
                          timeout=args.timeout, projection_source=args.projection_source)
        result["manifest_file_sha256"] = _sha(manifest_bytes)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, TypeError) as exc:
        print(f"Invalid manifest: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["overall"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
