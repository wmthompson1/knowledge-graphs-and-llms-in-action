#!/usr/bin/env python3
"""Publish the work-order ontology and its structural crosswalk to local ArangoDB."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

import requests
from knowledge_loop import ROOT, _fingerprints, alignment
from owlrl import DeductiveClosure, OWLRL_Semantics
from pyshacl import validate
from rdflib import OWL, RDF, RDFS, SH, XSD, BNode, Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection
from rdflib.compare import to_canonical_graph
from structural_graph import STATE as STRUCTURAL_STATE
from structural_graph import VERTICES as STRUCTURAL_VERTICES
from structural_graph import StructuralGraph, _key, configured_graph

ONTOLOGY = ROOT / "ontology/erp/schema/work-order-mosaic.ttl"
GRAPH = "erp_mosaic"
VERTICES = "erp_mosaic_vertices"
EDGES = "erp_mosaic_edges"
STATE = "erp_mosaic_state"
MOSAIC = "http://example.com/erp/mosaic#"
GOV = Namespace("http://example.com/erp/governance#")
ERP = str(alignment.ERP_NS)
ACTION_NAMES = ("LaborTicketAction", "IssueMaterialAction")


def validate_ontology(ontology: Graph) -> None:
    mosaic = Namespace(MOSAIC)
    erp = alignment.ERP_NS
    for domain_class, value in ((mosaic.EngineeringMaster, "M"), (mosaic.WorkOrder, "W")):
        if (set(ontology.objects(domain_class, mosaic.discriminatorProperty)) != {erp.workOrder_type}
                or set(ontology.objects(domain_class, mosaic.discriminatorValue))
                != {Literal(value, datatype=XSD.string)}):
            raise ValueError(f"Unexpected discriminator metadata for {domain_class}")
        equivalent = set(ontology.objects(domain_class, OWL.equivalentClass))
        if len(equivalent) != 1:
            raise ValueError(f"Expected one discriminator class definition for {domain_class}")
        heads = set(ontology.objects(next(iter(equivalent)), OWL.intersectionOf))
        if len(heads) != 1:
            raise ValueError(f"Expected one class intersection for {domain_class}")
        members = list(Collection(ontology, next(iter(heads))))
        if len(members) != 2 or erp.WorkOrder not in members:
            raise ValueError(f"Expected the ERP work-order class in {domain_class}")
        restriction = next(member for member in members if member != erp.WorkOrder)
        if ((restriction, RDF.type, OWL.Restriction) not in ontology
                or set(ontology.objects(restriction, OWL.onProperty)) != {erp.workOrder_type}
                or set(ontology.objects(restriction, OWL.hasValue)) != {Literal(value, datatype=XSD.string)}):
            raise ValueError(f"Discriminator metadata and OWL restriction disagree for {domain_class}")
    rule = mosaic.EngineeringMasterPartIdentifier
    expected = {
        mosaic.appliesToClass: mosaic.EngineeringMaster,
        mosaic.leftProperty: erp.workOrder_baseId,
        mosaic.rightClass: erp.Part,
        mosaic.rightProperty: erp.part_id,
        mosaic.comparison: mosaic.EqualValues,
    }
    if ((rule, RDF.type, mosaic.ConditionalJoinRule) not in ontology
            or any(set(ontology.objects(rule, predicate)) != {value} for predicate, value in expected.items())):
        raise ValueError("Unexpected engineering-master part identifier rule")
    shapes = {
        GOV.ActionTargetShape: mosaic.Action,
        GOV.NoLaborOnEngineeringMasterShape: mosaic.LaborTicketAction,
        GOV.EngineeringMasterUnitMaterialIssueShape: mosaic.IssueMaterialAction,
    }
    if any((shape, RDF.type, SH.NodeShape) not in ontology
           or set(ontology.objects(shape, SH.targetClass)) != {target} for shape, target in shapes.items()):
        raise ValueError("Required action governance shapes are missing or have unexpected targets")
    if any((mosaic[name], RDFS.subClassOf, mosaic.Action) not in ontology for name in ACTION_NAMES):
        raise ValueError("Action classes do not inherit from the governed action class")


def validate_work_order_action(action: str, discriminator: str,
                               base_order_quantity: str | float | None = None) -> dict:
    """Evaluate the specified governance rules on a transient, synthetic action."""
    if action not in ACTION_NAMES:
        raise ValueError(f"Unknown action; expected one of {', '.join(ACTION_NAMES)}")
    if discriminator not in ("M", "W"):
        raise ValueError("Discriminator must be M or W")
    quantity = None
    if base_order_quantity is not None:
        if isinstance(base_order_quantity, bool) or not isinstance(base_order_quantity, (str, int, float)):
            raise ValueError("base_order_quantity must be a decimal number")
        try:
            quantity = Decimal(str(base_order_quantity))
        except InvalidOperation as exc:
            raise ValueError("base_order_quantity must be a decimal number") from exc
        if not quantity.is_finite() or len(quantity.as_tuple().digits) > 100 or abs(quantity.adjusted()) > 100:
            raise ValueError("base_order_quantity must be finite and within 100 decimal digits")

    ontology = Graph().parse(ONTOLOGY, format="turtle")
    validate_ontology(ontology)
    data = Graph()
    data += ontology
    mosaic = Namespace(MOSAIC)
    proposed_action = URIRef("urn:kgla:action-check:action")
    order = URIRef("urn:kgla:action-check:order")
    data.add((proposed_action, RDF.type, mosaic[action]))
    data.add((proposed_action, mosaic.targetsOrder, order))
    data.add((order, RDF.type, alignment.ERP_NS.WorkOrder))
    data.add((order, alignment.ERP_NS.workOrder_type, Literal(discriminator, datatype=XSD.string)))
    if quantity is not None:
        data.add((proposed_action, mosaic.baseOrderQuantity, Literal(quantity, datatype=XSD.decimal)))
    DeductiveClosure(OWLRL_Semantics).expand(data)
    classes = [str(candidate) for candidate in (mosaic.EngineeringMaster, mosaic.WorkOrder)
               if (order, RDF.type, candidate) in data]
    if len(classes) != 1:
        raise ValueError("OWL reasoning did not determine exactly one work-order class")
    conforms, report, _ = validate(data, shacl_graph=ontology, meta_shacl=True)
    if not isinstance(report, Graph):
        raise TypeError(f"SHACL validation failed: {report}")
    messages = sorted({str(message) for result in report.subjects(RDF.type, SH.ValidationResult)
                       for message in report.objects(result, SH.resultMessage)})
    if not conforms and not messages:
        raise ValueError("SHACL reported a violation without a diagnostic")
    return {"conforms": bool(conforms), "action": action, "discriminator": discriminator,
            "target_class": classes[0], "violations": messages}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mapping_links(mappings: list[alignment.Mapping]) -> list[tuple[str, str, str, tuple[str, ...]]]:
    """Resolve the relevant checked-in OBDA targets to physical catalog identities."""
    expected = {
        "M_WorkOrder": ("WorkOrder", "WORK_ORDER", {"workOrder_type": "TYPE", "workOrder_baseId": "BASE_ID"}),
        "M_Part": ("Part", "PART", {"part_id": "ID"}),
    }
    indexed = {mapping.mapping_id: mapping for mapping in mappings}
    links = []
    for mapping_id, (class_name, table, properties) in expected.items():
        if mapping_id not in indexed:
            raise ValueError(f"Required OBDA mapping missing: {mapping_id}")
        mapping = indexed[mapping_id]
        source = alignment.parse_source(mapping.source, mapping_id)
        if (source.schema, source.table) != ("dbo", table) or alignment._subject(mapping.target)[0] != class_name:
            raise ValueError(f"Unexpected table or class in {mapping_id}")
        projections = {alias.casefold(): column for alias, column in source.projections}
        links.append((ERP + class_name, mapping_id, "table", (alignment.CATALOG, source.schema, source.table)))
        for name, physical in properties.items():
            matches = []
            for segment in mapping.target.split(";")[1:]:
                match = alignment._LITERAL.fullmatch(segment.strip().removesuffix(" ."))
                if match and match.group(1) == name:
                    matches.append(match)
            if len(matches) != 1 or matches[0].group(3) != "string":
                raise ValueError(f"Expected one xsd:string target for {mapping_id}:{name}")
            column = projections.get(matches[0].group(2).casefold())
            if column != physical:
                raise ValueError(f"Unexpected source column for {mapping_id}:{name}")
            links.append((ERP + name, mapping_id, "column", (alignment.CATALOG, source.schema, source.table, column)))
    return links


def graph_documents(ontology: Graph, structural_snapshot: str, ontology_sha: str, obda_sha: str,
                    links: list[tuple[str, str, str, tuple[str, ...]]]) -> tuple[str, list[dict], list[dict]]:
    """Convert canonical RDF terms and triples to snapshot-scoped graph documents."""
    snapshot = _key(structural_snapshot, "mosaic", ontology_sha, obda_sha)
    triples = list(to_canonical_graph(ontology))
    terms = {term for subject, _, obj in triples for term in (subject, obj)}
    for uri, _, _, _ in links:
        if URIRef(uri) not in terms:
            raise ValueError(f"Mapped ontology term is absent: {uri}")

    def vertex_id(term: object) -> str:
        return f"{VERTICES}/{_key(snapshot, 'rdf_term', term.n3())}"

    vertices = []
    for term in sorted(terms, key=lambda item: item.n3()):
        record = {"_key": _key(snapshot, "rdf_term", term.n3()), "snapshot": snapshot}
        if isinstance(term, URIRef):
            record.update(kind="iri", value=str(term))
        elif isinstance(term, BNode):
            record.update(kind="blank", value=str(term))
        elif isinstance(term, Literal):
            record.update(kind="literal", value=str(term),
                          datatype=str(term.datatype) if term.datatype else None, language=term.language)
        else:
            raise TypeError(f"Unsupported RDF term: {term!r}")
        vertices.append(record)
    edges = [{
        "_key": _key(snapshot, "triple", subject.n3(), predicate.n3(), obj.n3()),
        "_from": vertex_id(subject), "_to": vertex_id(obj), "snapshot": snapshot,
        "kind": "rdf_triple", "predicate": str(predicate),
    } for subject, predicate, obj in triples]
    for uri, mapping_id, kind, identity in links:
        edges.append({
            "_key": _key(snapshot, "maps_to_structure", uri, mapping_id, kind, *identity),
            "_from": vertex_id(URIRef(uri)),
            "_to": f"{STRUCTURAL_VERTICES}/{_key(structural_snapshot, kind, *identity)}",
            "snapshot": snapshot, "kind": "maps_to_structure", "mapping_id": mapping_id,
        })
    return snapshot, vertices, edges


class OntologyMosaic:
    def __init__(self, graph: StructuralGraph):
        self.graph = graph

    def _ensure_graph(self) -> None:
        request = self.graph._request
        existing = request("GET", f"/_api/gharial/{GRAPH}", allow_missing=True)
        if existing is None:
            for name in (VERTICES, EDGES, STATE):
                if request("GET", f"/_api/collection/{name}", allow_missing=True) is not None:
                    raise ValueError(f"Refusing to reuse an existing graph collection: {name}")
            request("POST", "/_api/gharial", payload={
                "name": GRAPH, "edgeDefinitions": [{
                    "collection": EDGES, "from": [VERTICES], "to": [VERTICES, STRUCTURAL_VERTICES],
                }],
            })
            existing = request("GET", f"/_api/gharial/{GRAPH}")
        definitions = existing["graph"]["edgeDefinitions"]
        if (len(definitions) != 1 or definitions[0]["collection"] != EDGES
                or set(definitions[0]["from"]) != {VERTICES}
                or set(definitions[0]["to"]) != {VERTICES, STRUCTURAL_VERTICES}):
            raise ValueError("Existing mosaic graph has an unexpected edge definition")
        if request("GET", f"/_api/collection/{STATE}", allow_missing=True) is None:
            request("POST", "/_api/collection", payload={"name": STATE})

    def publish(self) -> dict:
        graph = self.graph
        before = _fingerprints()
        ontology_sha = _sha(ONTOLOGY)
        current = graph._request("GET", f"/_api/document/{STRUCTURAL_STATE}/current")
        if current["ddl_sha256"] != before["ddl_sha256"]:
            raise ValueError("Structural graph DDL is stale; republish it first")
        structural_snapshot = current["snapshot"]
        _, mappings = alignment.read_mappings((alignment.ERP / "erp-obda.obda").read_text(encoding="utf-8-sig"))
        links = mapping_links(mappings)
        ontology = Graph().parse(ONTOLOGY, format="turtle")
        validate_ontology(ontology)
        snapshot, vertices, edges = graph_documents(
            ontology, structural_snapshot, ontology_sha, before["obda_sha256"], links
        )
        for _, _, kind, identity in links:
            key = _key(structural_snapshot, kind, *identity)
            node = graph._request("GET", f"/_api/document/{STRUCTURAL_VERTICES}/{key}", allow_missing=True)
            if node is None or node.get("snapshot") != structural_snapshot or node.get("kind") != kind:
                raise ValueError(f"Missing structural {kind}: {'.'.join(identity)}")
            fields = ("catalog", "schema", "name") if kind == "table" else ("catalog", "schema", "table", "name")
            if tuple(node.get(field) for field in fields) != identity:
                raise ValueError(f"Structural vertex identity mismatch: {'.'.join(identity)}")
        if before != _fingerprints() or ontology_sha != _sha(ONTOLOGY):
            raise ValueError("Ontology or source artifacts changed during mosaic publication")
        self._ensure_graph()
        graph._upload(VERTICES, vertices)
        graph._upload(EDGES, edges)
        counts = {"vertices": len(vertices), "edges": len(edges), "rdf_triples": len(ontology),
                  "structural_links": len(links)}
        actual = graph._query(
            "RETURN {vertices: LENGTH(FOR v IN erp_mosaic_vertices FILTER v.snapshot == @snapshot RETURN 1), "
            "edges: LENGTH(FOR e IN erp_mosaic_edges FILTER e.snapshot == @snapshot RETURN 1)}",
            {"snapshot": snapshot},
        )
        if actual != [{"vertices": counts["vertices"], "edges": counts["edges"]}]:
            raise ValueError("Mosaic snapshot counts do not match its source")
        if (graph._request("GET", f"/_api/document/{STRUCTURAL_STATE}/current")["snapshot"] != structural_snapshot
                or before != _fingerprints() or ontology_sha != _sha(ONTOLOGY)):
            raise ValueError("Structural snapshot or source artifacts changed during mosaic publication")
        graph._request("POST", f"/_api/document/{STATE}?overwriteMode=replace", payload={
            "_key": "current", "snapshot": snapshot, "structural_snapshot": structural_snapshot,
            "ontology_sha256": ontology_sha, "obda_sha256": before["obda_sha256"], **counts,
        })
        return {"snapshot": snapshot, "structural_snapshot": structural_snapshot, **counts}

    def classify(self, discriminator: str) -> dict:
        """Look up domain classes for a discriminator, without reading ERP records."""
        if not isinstance(discriminator, str) or len(discriminator) != 1:
            raise ValueError("Discriminator must be exactly one character")
        graph = self.graph
        current = graph._request("GET", f"/_api/document/{STATE}/current")
        structural = graph._request("GET", f"/_api/document/{STRUCTURAL_STATE}/current")
        if (current["structural_snapshot"] != structural["snapshot"]
                or current["ontology_sha256"] != _sha(ONTOLOGY)
                or current["obda_sha256"] != _sha(alignment.ERP / "erp-obda.obda")):
            raise ValueError("Mosaic is stale; republish against the current ontology and structural graph")
        classes = graph._query(
            "FOR e IN erp_mosaic_edges FILTER e.snapshot == @snapshot AND e.kind == 'rdf_triple' "
            "AND e.predicate == @predicate "
            "LET value = DOCUMENT(e._to) LET class = DOCUMENT(e._from) "
            "FILTER value.kind == 'literal' AND value.value == @value AND class.kind == 'iri' "
            "SORT class.value RETURN class.value",
            {"snapshot": current["snapshot"], "predicate": MOSAIC + "discriminatorValue",
             "value": discriminator},
        )
        return {"discriminator": discriminator, "classes": classes, "snapshot": current["snapshot"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("publish")
    classify = commands.add_parser("classify")
    classify.add_argument("discriminator")
    args = parser.parse_args(argv)
    try:
        mosaic = OntologyMosaic(configured_graph())
        result = mosaic.publish() if args.command == "publish" else mosaic.classify(args.discriminator)
    except (ValueError, OSError, requests.RequestException) as exc:
        print(f"Ontology mosaic failed: {exc}", file=sys.stderr)
        return 2
    json.dump(result, sys.stdout, indent=2)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
