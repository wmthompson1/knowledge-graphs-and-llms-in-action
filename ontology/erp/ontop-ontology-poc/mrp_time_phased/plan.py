#!/usr/bin/env python3
"""Generate an illustrative weekly, lot-for-lot MRP graph from reviewed inputs."""

import argparse
import json
import sys
from datetime import date, timedelta
from decimal import Decimal, DecimalException, Inexact, InvalidOperation, localcontext
from pathlib import Path
from urllib.parse import quote

from rdflib import Graph, Literal, Namespace, RDF, URIRef, XSD


MRP = Namespace("http://example.org/mrp-time-phased#")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field: {key}")
        result[key] = value
    return result


def load_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)


def paths_refer_to_same_file(left, right):
    try:
        return left.samefile(right)
    except FileNotFoundError:
        return left.resolve() == right.resolve()


def text(value, field):
    if not isinstance(value, str) or not value:
        raise ValueError(f"{field} must be a nonempty string")
    return value


def number(value, field):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a decimal string")
    try:
        result = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError(f"{field} must be a decimal string") from exc
    if not result.is_finite() or result < 0 or result.adjusted() > 19 or result.as_tuple().exponent < -8:
        raise ValueError(f"{field} must be nonnegative and fit decimal(28,8)")
    return result


def integer(value, field, minimum):
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{field} must be an integer >= {minimum}")
    return value


def fields(obj, expected, context):
    if not isinstance(obj, dict) or set(obj) != set(expected):
        raise ValueError(f"{context} must contain exactly: {', '.join(expected)}")


def segment(value):
    encoded = quote(value, safe="")
    return encoded.replace(".", "%2E") if encoded in {".", ".."} else encoded


def generate(data):
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.traps[Inexact] = True
        return generate_graph(data)


def generate_graph(data):
    fields(data, ("run_id", "snapshot_id", "policy_id", "site_id", "start_date",
                  "weeks", "items", "bom"), "input")
    run_id = text(data["run_id"], "run_id")
    snapshot = text(data["snapshot_id"], "snapshot_id")
    policy = text(data["policy_id"], "policy_id")
    site = text(data["site_id"], "site_id")
    start = date.fromisoformat(text(data["start_date"], "start_date"))
    weeks = integer(data["weeks"], "weeks", 1)
    if weeks > 520:
        raise ValueError("weeks must not exceed 520")
    if not isinstance(data["items"], list) or not data["items"]:
        raise ValueError("items must be a nonempty list")
    if not isinstance(data["bom"], list):
        raise ValueError("bom must be a list")
    items = {}
    for item in data["items"]:
        fields(item, ("id", "unit", "opening", "safety", "lead_weeks", "demand", "receipts"), "item")
        key = text(item["id"], "item id")
        if key in items:
            raise ValueError(f"duplicate item: {key}")
        text(item["unit"], "unit")
        integer(item["lead_weeks"], "lead_weeks", 0)
        opening = number(item["opening"], "opening")
        safety = number(item["safety"], "safety")
        vectors = []
        for field in ("demand", "receipts"):
            values = item[field]
            if not isinstance(values, list) or len(values) != weeks:
                raise ValueError(f"{key} {field} must contain exactly {weeks} values")
            vectors.append([number(v, f"{key} {field}") for v in values])
        items[key] = (item, opening, safety, *vectors)

    edges = {key: [] for key in items}
    indegree = {key: 0 for key in items}
    pairs = set()
    for edge in data["bom"]:
        fields(edge, ("parent", "component", "qty_per"), "bom entry")
        parent = text(edge["parent"], "parent")
        component = text(edge["component"], "component")
        if parent not in items or component not in items:
            raise ValueError("BOM references an unknown item")
        if (parent, component) in pairs:
            raise ValueError(f"duplicate BOM edge: {parent} -> {component}")
        pairs.add((parent, component))
        qty = number(edge["qty_per"], "qty_per")
        if qty == 0:
            raise ValueError("qty_per must be positive")
        edges[parent].append((component, qty))
        indegree[component] += 1
    ready = sorted(k for k, n in indegree.items() if n == 0)
    order = []
    while ready:
        key = ready.pop(0)
        order.append(key)
        for component, _ in edges[key]:
            indegree[component] -= 1
            if indegree[component] == 0:
                ready.append(component)
                ready.sort()
    if len(order) != len(items):
        raise ValueError("BOM contains a cycle")

    graph = Graph()
    graph.bind("mrp", MRP)
    root = "http://example.org/mrp-time-phased/run/" + segment(run_id) + "/"
    run = URIRef(root)
    graph.add((run, RDF.type, MRP.PlanningRun))

    def literal(subject, predicate, value, datatype):
        graph.add((subject, predicate, Literal(value, datatype=datatype)))

    for predicate, value in ((MRP.runId, run_id), (MRP.snapshotId, snapshot), (MRP.policyId, policy)):
        literal(run, predicate, value, XSD.string)
    nodes = {key: URIRef(root + "item/" + segment(key)) for key in items}
    dependent = {key: [Decimal(0) for _ in range(weeks)] for key in items}
    for key in order:
        item, balance, safety, demand, receipts = items[key]
        node = nodes[key]
        graph.add((run, MRP.hasItemPlan, node))
        graph.add((node, RDF.type, MRP.ItemPlan))
        literal(node, MRP.itemId, key, XSD.string)
        literal(node, MRP.siteId, site, XSD.string)
        literal(node, MRP.unit, item["unit"], XSD.string)
        literal(node, MRP.safetyStock, safety, XSD.decimal)
        literal(node, MRP.leadWeeks, item["lead_weeks"], XSD.integer)
        for i in range(weeks):
            bucket = URIRef(str(node) + "/bucket/" + str(i))
            graph.add((node, MRP.hasBucket, bucket))
            graph.add((bucket, RDF.type, MRP.BucketPlan))
            literal(bucket, MRP.bucketStart, start + timedelta(weeks=i), XSD.date)
            literal(bucket, MRP.bucketEndExclusive, start + timedelta(weeks=i + 1), XSD.date)
            gross = demand[i] + dependent[key][i]
            net = max(Decimal(0), safety - (balance + receipts[i] - gross))
            end_balance = balance + receipts[i] + net - gross
            for predicate, value in ((MRP.openingBalance, balance), (MRP.independentDemand, demand[i]),
                                     (MRP.dependentDemand, dependent[key][i]),
                                     (MRP.scheduledReceipts, receipts[i]), (MRP.netRequirement, net),
                                     (MRP.plannedReceipt, net), (MRP.projectedAvailable, end_balance)):
                literal(bucket, predicate, value, XSD.decimal)
            if net:
                release_week = i - item["lead_weeks"]
                release = URIRef(str(node) + "/release/" + str(i))
                graph.add((node, MRP.hasRelease, release))
                graph.add((release, RDF.type, MRP.PlannedRelease))
                graph.add((release, MRP.forBucket, bucket))
                literal(release, MRP.releaseDate, start + timedelta(weeks=release_week), XSD.date)
                literal(release, MRP.quantity, net, XSD.decimal)
                literal(release, MRP.beforeHorizon, release_week < 0, XSD.boolean)
                if release_week < 0 and edges[key]:
                    raise ValueError(f"{key} has a pre-horizon release with component demand outside the modeled horizon")
                for component, qty in edges[key]:
                    amount = net * qty
                    dependent[component][release_week] += amount
                    contribution = URIRef(str(release) + "/component/" + segment(component))
                    graph.add((nodes[component], MRP.hasContribution, contribution))
                    graph.add((contribution, RDF.type, MRP.DemandContribution))
                    graph.add((contribution, MRP.fromRelease, release))
                    literal(contribution, MRP.quantity, amount, XSD.decimal)
                    literal(contribution, MRP.usagePer, qty, XSD.decimal)
                    graph.add((contribution, MRP.forBucket,
                               URIRef(str(nodes[component]) + "/bucket/" + str(release_week))))
            balance = end_balance
    return graph


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if paths_refer_to_same_file(args.input, args.output):
            raise ValueError("input and output must be different files")
        data = load_input(args.input)
        graph = generate(data)
        graph.serialize(destination=str(args.output), format="turtle")
    except (OSError, ValueError, OverflowError, DecimalException) as exc:
        print(f"Planning failed: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote {len(graph)} triples to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
