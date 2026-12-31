import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

import canonical_validation as validation
import evaluate_reasoning_projection as projection
import projection_lineage as lineage
import pytest
from rdflib import OWL, RDF, RDFS, XSD, URIRef
from rdflib.compare import isomorphic

ENTRY = "urn:fixture:entry"
IMPORTED = "urn:fixture:imported"
PREFIXES = """\
@prefix : <urn:fixture:terms#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
"""


@pytest.fixture(scope="session")
def tools():
    names = ("CORPUS_POC_JAVA", "CORPUS_POC_ROBOT", "CORPUS_POC_ECJ")
    if not all(os.environ.get(name) for name in names):
        pytest.skip("Set CORPUS_POC_JAVA, CORPUS_POC_ROBOT, and CORPUS_POC_ECJ for real OWLAPI tests")
    return {name: Path(os.environ[var]) for name, var in zip(("java", "robot", "ecj"), names)}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def setup_documents(root, entry, imported=None):
    documents = [(ENTRY, "entry.ttl", entry)]
    if imported is not None:
        documents.append((IMPORTED, "imported.ttl", imported))
    for _, name, content in documents:
        (root / name).write_text(PREFIXES + content, encoding="utf-8")
    catalog = ET.Element("{urn:oasis:names:tc:entity:xmlns:xml:catalog}catalog")
    for iri, name, _ in documents:
        ET.SubElement(catalog, "{urn:oasis:names:tc:entity:xmlns:xml:catalog}uri",
                      {"name": iri, "uri": name})
    ET.ElementTree(catalog).write(root / "catalog.xml", encoding="utf-8", xml_declaration=True)
    return {
        "scope": "fixture",
        "entrypoint": ENTRY,
        "catalog": {"path": "catalog.xml", "sha256": digest(root / "catalog.xml")},
        "ontologies": [{"iri": iri, "path": name, "sha256": digest(root / name)}
                       for iri, name, _ in documents],
    }


def run(manifest, root, tools):
    return validation.validate(manifest, root, **tools)


def test_source_integrity_mismatch_is_blocking(tmp_path):
    manifest = setup_documents(tmp_path, f"<{ENTRY}> a owl:Ontology .\n:A a owl:Class .\n")
    (tmp_path / "entry.ttl").write_text("changed", encoding="utf-8")
    report = run(manifest, tmp_path, {"java": Path("/missing"), "robot": Path("/missing"), "ecj": Path("/missing")})
    assert report["overall"] == "BLOCKED"
    assert report["gates"]["integrity"]["status"] == "FAIL"
    assert report["gates"]["imports"]["status"] == "NOT_RUN"


def test_unmapped_import_is_blocking(tmp_path):
    manifest = setup_documents(tmp_path, f"<{ENTRY}> a owl:Ontology ; owl:imports <urn:missing> .\n:A a owl:Class .\n")
    report = run(manifest, tmp_path, {"java": Path("/missing"), "robot": Path("/missing"), "ecj": Path("/missing")})
    assert report["gates"]["integrity"]["status"] == "PASS"
    assert report["gates"]["imports"]["status"] == "FAIL"
    assert report["overall"] == "BLOCKED"


def test_unsupported_restriction_is_blocked_not_passed(tmp_path, tools):
    manifest = setup_documents(tmp_path, f"""\
<{ENTRY}> a owl:Ontology .
:A a owl:Class ; rdfs:subClassOf [ a owl:Restriction ; owl:onProperty :p ; owl:someValuesFrom :B ] .
:B a owl:Class .
:p a owl:ObjectProperty .
""")
    report = run(manifest, tmp_path, tools)
    assert report["gates"]["imports"]["status"] == "PASS"
    assert report["gates"]["preservation"]["status"] == "BLOCKED"
    assert report["gates"]["profile"]["status"] == "NOT_RUN"
    assert report["overall"] == "BLOCKED"


def test_missing_observer_tool_blocks_before_profile(tmp_path):
    manifest = setup_documents(tmp_path, f"<{ENTRY}> a owl:Ontology .\n:A a owl:Class .\n")
    report = run(manifest, tmp_path, {"java": Path("/missing"), "robot": Path("/missing"), "ecj": Path("/missing")})
    assert report["gates"]["preservation"]["status"] == "BLOCKED"
    assert report["gates"]["profile"]["status"] == "NOT_RUN"
    assert report["overall"] == "BLOCKED"


def test_observer_timeout_is_blocked(tmp_path, tools):
    manifest = setup_documents(tmp_path, f"<{ENTRY}> a owl:Ontology .\n:A a owl:Class .\n")
    with patch.object(validation, "_run", side_effect=subprocess.TimeoutExpired("observer", 1)):
        report = run(manifest, tmp_path, tools)
    assert report["gates"]["preservation"]["status"] == "BLOCKED"
    assert report["gates"]["profile"]["status"] == "NOT_RUN"
    assert report["overall"] == "BLOCKED"


def test_canonical_manufacturing_inventory_and_profile(tools):
    root = Path(__file__).resolve().parents[2] / "Manufacturing-Domain-Module"
    manifest = json.loads(Path(validation.__file__).with_name("manufacturing-validation-manifest.json").read_text())
    report = run(manifest, root, tools)
    assert report["gates"]["integrity"]["status"] == "PASS"
    assert report["gates"]["imports"]["status"] == "PASS"
    assert report["gates"]["preservation"]["status"] == "PASS", report
    assert report["gates"]["profile"]["status"] == "FAIL", report
    assert len(report["gates"]["profile"]["violations"]) == 9
    assert all("undeclared datatype: xsd:date" in item for item in report["gates"]["profile"]["violations"])
    assert report["gates"]["logic"]["status"] == "NOT_RUN"
    assert report["overall"] == "BLOCKED"
    documents = report["evidence"]["source_inventory"]
    assert sum(len(doc["source_triples"]) for doc in documents) == 735
    assert sum(len(doc["annotations"]) for doc in documents) == 15
    assert sum(
        1 for doc in documents for axiom in doc["axioms"]
        if axiom["kind"] == "subclass_expression" and axiom["expression"]["kind"] != "class"
    ) == 99


def test_complete_supported_fixture_passes_including_annotations(tmp_path, tools):
    manifest = setup_documents(tmp_path, f"""\
<{ENTRY}> a owl:Ontology ; rdfs:label "ontology"^^xsd:string .
:A a owl:Class ; rdfs:label "class label"^^xsd:string .
:B a owl:Class .
:A rdfs:subClassOf :B .
""")
    report = run(manifest, tmp_path, tools)
    assert report["overall"] == "PASS", report
    assert {item["status"] for item in report["gates"].values()} == {"PASS"}


def test_restrictions_ranges_union_and_imported_annotations_are_preserved(tmp_path, tools):
    manifest = setup_documents(tmp_path, f"""\
<{ENTRY}> a owl:Ontology ; owl:imports <{IMPORTED}> ; owl:versionIRI <urn:fixture:version> .
:A a owl:Class ;
    rdfs:subClassOf [ a owl:Restriction ; owl:onProperty :p ; owl:allValuesFrom :B ],
        [ a owl:Restriction ; owl:onProperty :p ; owl:minCardinality 1 ],
        [ a owl:Restriction ; owl:onProperty :d ; owl:cardinality 1 ],
        [ a owl:Restriction ; owl:onProperty :d ; owl:maxCardinality 2 ] .
:B a owl:Class .
:C a owl:Class .
:p a owl:ObjectProperty, owl:FunctionalProperty ; rdfs:range [ owl:unionOf (:B :C) ] .
:d a owl:DatatypeProperty, owl:FunctionalProperty ; rdfs:range xsd:string .
""", f"<{IMPORTED}> a owl:Ontology ; rdfs:label \"import annotation\" .\n")
    report = run(manifest, tmp_path, tools)
    assert report["overall"] == "PASS", report
    assert {item["status"] for item in report["gates"].values()} == {"PASS"}
    documents = report["evidence"]["source_inventory"]
    assert documents[0]["version"] == "urn:fixture:version"
    assert documents[0]["imports"] == [IMPORTED]
    assert len(documents[1]["annotations"]) == 1
    restrictions = [item["expression"] for item in documents[0]["axioms"]
                    if item["kind"] == "subclass_expression"]
    assert any("source_literal" in item for item in restrictions)


def test_source_inventory_is_reproducible_across_parses(tmp_path):
    manifest = setup_documents(tmp_path, f"""\
<{ENTRY}> a owl:Ontology .
:A a owl:Class ; rdfs:subClassOf [
    a owl:Restriction ; owl:onProperty :p ; owl:allValuesFrom :B
] .
:B a owl:Class .
:p a owl:ObjectProperty .
""")
    first = validation._inventory(validation._resolve(manifest, tmp_path), manifest, tmp_path)
    second = validation._inventory(validation._resolve(manifest, tmp_path), manifest, tmp_path)
    assert first == second


def test_canonical_scope_does_not_infer_manifest_approval(tmp_path, tools):
    manifest = setup_documents(tmp_path, f"<{ENTRY}> a owl:Ontology .\n:A a owl:Class .\n")
    manifest["scope"] = "canonical"
    report = run(manifest, tmp_path, tools)
    assert {item["status"] for item in report["gates"].values()} == {"PASS"}, report
    assert report["overall"] == "BLOCKED"
    assert "approval" in report


def test_cli_exits_zero_for_passing_fixture(tmp_path, tools):
    manifest = setup_documents(tmp_path, f"<{ENTRY}> a owl:Ontology .\n:A a owl:Class .\n")
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    process = subprocess.run(
        [sys.executable, validation.__file__, "--manifest", str(manifest_path), "--root", str(tmp_path),
         "--java", str(tools["java"]), "--robot", str(tools["robot"]), "--ecj", str(tools["ecj"])],
        capture_output=True, text=True, check=False,
    )
    assert process.returncode == 0, process.stderr
    assert json.loads(process.stdout)["overall"] == "PASS"


def test_cli_exits_nonzero_for_unresolved_import(tmp_path):
    manifest = setup_documents(tmp_path, f"<{ENTRY}> a owl:Ontology ; owl:imports <urn:missing> .\n")
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    process = subprocess.run(
        [sys.executable, validation.__file__, "--manifest", str(manifest_path), "--root", str(tmp_path),
         "--java", "/missing", "--robot", "/missing", "--ecj", "/missing"],
        capture_output=True, text=True, check=False,
    )
    assert process.returncode == 1
    assert json.loads(process.stdout)["overall"] == "BLOCKED"


def test_source_changed_during_validation_blocks_result(tmp_path, tools):
    manifest = setup_documents(tmp_path, f"<{ENTRY}> a owl:Ontology .\n:A a owl:Class .\n")
    execute = validation._run

    def mutate_after_observation(command, timeout):
        result = execute(command, timeout)
        if "CanonicalOwlObserver" in command:
            with (tmp_path / "entry.ttl").open("a", encoding="utf-8") as file:
                file.write("\n# changed during validation\n")
        return result

    with patch.object(validation, "_run", side_effect=mutate_after_observation):
        report = run(manifest, tmp_path, tools)
    assert report["gates"]["integrity"]["status"] == "FAIL", report
    assert report["overall"] == "BLOCKED"


@pytest.mark.parametrize("kind", ["class", "annotation", "subclass_expression", "object_range"])
def test_loaded_owl_axiom_or_annotation_mismatch_fails(tmp_path, tools, kind):
    manifest = setup_documents(tmp_path, f"""\
<{ENTRY}> a owl:Ontology .
:A a owl:Class ; rdfs:label "label"^^xsd:string .
:B a owl:Class .
:p a owl:ObjectProperty ; rdfs:range :B .
:A rdfs:subClassOf [ a owl:Restriction ; owl:onProperty :p ; owl:allValuesFrom :B ] .
""")
    original = validation._inventory

    def omit_expected(*args):
        inventory = original(*args)
        axioms = inventory["documents"][0]["axioms"]
        axioms.remove(next(item for item in axioms if item["kind"] == kind))
        return inventory

    with patch.object(validation, "_inventory", side_effect=omit_expected):
        report = run(manifest, tmp_path, tools)
    assert report["gates"]["preservation"]["status"] == "FAIL", report
    assert report["gates"]["profile"]["status"] == "NOT_RUN"
    assert report["overall"] == "BLOCKED"


@pytest.mark.parametrize("field", ["annotations", "imports", "version"])
def test_loaded_ontology_metadata_mismatch_fails(tmp_path, tools, field):
    manifest = setup_documents(tmp_path, f"""\
<{ENTRY}> a owl:Ontology ; owl:imports <{IMPORTED}> ;
    owl:versionIRI <urn:fixture:version> ; rdfs:label "label" .
:A a owl:Class .
""", f"<{IMPORTED}> a owl:Ontology .\n")
    original = validation._inventory

    def alter_expected(*args):
        inventory = original(*args)
        document = inventory["documents"][0]
        document[field] = "urn:incorrect" if field == "version" else []
        return inventory

    with patch.object(validation, "_inventory", side_effect=alter_expected):
        report = run(manifest, tmp_path, tools)
    assert report["gates"]["preservation"]["status"] == "FAIL", report
    assert report["gates"]["profile"]["status"] == "NOT_RUN"
    assert report["overall"] == "BLOCKED"


def test_changed_restriction_value_is_detected(tmp_path, tools):
    manifest = setup_documents(tmp_path, f"""\
<{ENTRY}> a owl:Ontology .
:A a owl:Class ; rdfs:subClassOf [
    a owl:Restriction ; owl:onProperty :p ; owl:minCardinality 1
] .
:p a owl:ObjectProperty .
""")
    original = validation._inventory

    def alter_expected(*args):
        inventory = original(*args)
        restriction = next(item for item in inventory["documents"][0]["axioms"]
                           if item["kind"] == "subclass_expression")
        restriction["expression"]["cardinality"] = 2
        return inventory

    with patch.object(validation, "_inventory", side_effect=alter_expected):
        report = run(manifest, tmp_path, tools)
    assert report["gates"]["preservation"]["status"] == "FAIL", report
    assert report["gates"]["profile"]["status"] == "NOT_RUN"
    assert report["overall"] == "BLOCKED"


def test_owl_profile_violation_blocks_logic(tmp_path, tools):
    manifest = setup_documents(tmp_path, f"""\
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
<{ENTRY}> a owl:Ontology .
rdf:type a owl:Class .
""")
    report = run(manifest, tmp_path, tools)
    assert report["gates"]["preservation"]["status"] == "PASS", report
    assert report["gates"]["profile"]["status"] == "FAIL", report
    assert report["gates"]["logic"]["status"] == "NOT_RUN"
    assert report["overall"] == "BLOCKED"


def test_inconsistent_ontology_fails_logic(tmp_path, tools):
    manifest = setup_documents(tmp_path, f"""\
<{ENTRY}> a owl:Ontology .
:A a owl:Class ; owl:disjointWith :B .
:B a owl:Class .
:i a owl:NamedIndividual, :A, :B .
""")
    report = run(manifest, tmp_path, tools)
    assert report["gates"]["profile"]["status"] == "PASS", report
    assert report["gates"]["logic"]["status"] == "FAIL", report
    assert report["gates"]["logic"]["consistent"] is False
    assert report["overall"] == "FAIL"


@pytest.mark.parametrize("in_import", [False, True])
def test_unsatisfiable_named_class_including_import_fails_logic(tmp_path, tools, in_import):
    axioms = """:Impossible a owl:Class ; rdfs:subClassOf :A, :B .
:A a owl:Class ; owl:disjointWith :B .
:B a owl:Class .
"""
    if in_import:
        entry = f"<{ENTRY}> a owl:Ontology ; owl:imports <{IMPORTED}> .\n"
        imported = f"<{IMPORTED}> a owl:Ontology .\n" + axioms
    else:
        entry, imported = f"<{ENTRY}> a owl:Ontology .\n" + axioms, None
    manifest = setup_documents(tmp_path, entry, imported)
    report = run(manifest, tmp_path, tools)
    assert report["gates"]["profile"]["status"] == "PASS", report
    assert report["gates"]["logic"]["status"] == "FAIL", report
    assert "urn:fixture:terms#Impossible" in report["gates"]["logic"]["unsatisfiable"]
    assert report["overall"] == "FAIL"


def test_projection_is_deterministic_scoped_and_leaves_canonical_unchanged(tmp_path):
    root = Path(__file__).resolve().parents[2] / "Manufacturing-Domain-Module"
    before = {name: digest(root / name) for name in projection.SOURCE_HASHES}
    first = projection.project(root, tmp_path / "first")
    second = projection.project(root, tmp_path / "second")
    assert first["projection_sha256"] == second["projection_sha256"]
    assert sum(map(len, first["removed_date_ranges"].values())) == 9
    for name in ("mfg.ttl", "quality.ttl", "finance.ttl"):
        graph = validation._graph(tmp_path / "first" / name, "turtle")
        for item in first["added_declarations"][name]["annotation_properties"]:
            graph.remove((URIRef(item), RDF.type, OWL.AnnotationProperty))
        for item in first["added_declarations"][name]["classes"]:
            graph.remove((URIRef(item), RDF.type, OWL.Class))
        for item in first["removed_date_ranges"][name]:
            graph.add((URIRef(item), RDFS.range, XSD.date))
        assert isomorphic(graph, validation._graph(root / name, "turtle"))
    assert before == {name: digest(root / name) for name in projection.SOURCE_HASHES}
    assert "not canonical validation" in first["scope"]


@pytest.mark.parametrize("control", ["consistent", "inconsistent", "unsatisfiable"])
def test_projected_manufacturing_reasoner_controls(tmp_path, tools, control):
    root = Path(__file__).resolve().parents[2] / "Manufacturing-Domain-Module"
    candidate = tmp_path / "projection"
    projection.project(root, candidate)
    if control != "consistent":
        statements = """\
<urn:fixture:control#A> a <http://www.w3.org/2002/07/owl#Class> ;
    <http://www.w3.org/2002/07/owl#disjointWith> <urn:fixture:control#B> .
<urn:fixture:control#B> a <http://www.w3.org/2002/07/owl#Class> .
"""
        if control == "inconsistent":
            statements += """\
<urn:fixture:control#i> a <http://www.w3.org/2002/07/owl#NamedIndividual>,
    <urn:fixture:control#A>, <urn:fixture:control#B> .
"""
        else:
            statements += """\
<urn:fixture:control#Impossible> a <http://www.w3.org/2002/07/owl#Class> ;
    <http://www.w3.org/2000/01/rdf-schema#subClassOf>
        <urn:fixture:control#A>, <urn:fixture:control#B> .
"""
        with (candidate / "mfg.ttl").open("a", encoding="utf-8") as file:
            file.write(statements)
    manifest = json.loads(Path(validation.__file__).with_name("manufacturing-validation-manifest.json").read_text())
    manifest["scope"] = "projection"
    manifest["catalog"]["sha256"] = digest(candidate / manifest["catalog"]["path"])
    for doc in manifest["ontologies"]:
        doc["sha256"] = digest(candidate / doc["path"])
    report = run(manifest, candidate, tools)
    assert report["scope"].startswith("non-production projection POC")
    assert all(report["gates"][gate]["status"] == "PASS"
               for gate in ("integrity", "imports", "preservation", "profile")), report
    logic = report["gates"]["logic"]
    assert logic["status"] == ("PASS" if control == "consistent" else "FAIL"), report
    assert report["overall"] == "BLOCKED"
    assert "lineage" in report["approval"]
    if control == "inconsistent":
        assert logic["consistent"] is False
    elif control == "unsatisfiable":
        assert "urn:fixture:control#Impossible" in logic["unsatisfiable"]


def test_projection_rejects_changed_input_without_creating_output(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    original = Path(__file__).resolve().parents[2] / "Manufacturing-Domain-Module"
    for name in projection.SOURCE_HASHES:
        shutil.copyfile(original / name, source / name)
    with (source / "mfg.ttl").open("a", encoding="utf-8") as file:
        file.write("\n# changed\n")
    destination = tmp_path / "projection"
    with pytest.raises(ValueError, match="fingerprint"):
        projection.project(source, destination)
    assert not destination.exists()


def test_declaration_candidate_preserves_all_original_statements_and_dates(tmp_path):
    root = Path(__file__).resolve().parents[2] / "Manufacturing-Domain-Module"
    result = projection.project(root, tmp_path / "declarations", declarations_only=True)
    assert not any(result["removed_date_ranges"].values())
    for name in ("mfg.ttl", "quality.ttl", "finance.ttl"):
        graph = validation._graph(tmp_path / "declarations" / name, "turtle")
        for item in result["added_declarations"][name]["annotation_properties"]:
            graph.remove((URIRef(item), RDF.type, OWL.AnnotationProperty))
        for item in result["added_declarations"][name]["classes"]:
            graph.remove((URIRef(item), RDF.type, OWL.Class))
        assert isomorphic(graph, validation._graph(root / name, "turtle"))


@pytest.fixture
def lineage_case(tmp_path):
    source = Path(__file__).resolve().parents[2] / "Manufacturing-Domain-Module"
    candidate = tmp_path / "projection"
    projection.project(source, candidate)
    manifest = json.loads(lineage.BASELINE.read_text())
    manifest["scope"] = "projection"
    manifest["catalog"]["sha256"] = digest(candidate / manifest["catalog"]["path"])
    for doc in manifest["ontologies"]:
        doc["sha256"] = digest(candidate / doc["path"])
    return source, candidate, manifest


def check_lineage(case):
    source, candidate, manifest = case
    return lineage.verify(source, candidate, manifest, (candidate / "projection-evidence.json").read_bytes())


def test_independent_lineage_reconstructs_complete_projection(lineage_case):
    report = check_lineage(lineage_case)
    checks = report["checks"]
    assert all(checks[name]["status"] == "PASS"
               for name in ("source_integrity", "imports", "transformation", "evidence")), report
    changes = checks["transformation"]["changes"]
    assert sum(len(doc["omitted_axioms"]) for doc in changes.values()) == 9
    assert sum(len(doc["added_axioms"]) for doc in changes.values()) == 10
    assert sum(len(doc["preserved_axioms"]) for doc in changes.values()) > 0
    assert checks["reasoner_input"]["status"] == "NOT_RUN"
    assert checks["approval"]["status"] == "BLOCKED"
    assert report["overall"] == "BLOCKED"


@pytest.mark.parametrize("change", ["extra_axiom", "missing_axiom", "altered_date", "missing_import"])
def test_lineage_rejects_graph_changes_even_with_updated_output_hash(lineage_case, change):
    source, candidate, manifest = lineage_case
    doc = manifest["ontologies"][0]
    path = candidate / doc["path"]
    graph = validation._graph(path, "turtle")
    if change == "extra_axiom":
        graph.add((URIRef("urn:unexpected"), RDF.type, OWL.Class))
    elif change == "missing_axiom":
        graph.remove((URIRef("https://purl.org/wmthompson/mfg#Item"), RDF.type, OWL.Class))
    elif change == "altered_date":
        graph.add((URIRef(lineage.DATES["mfg.ttl"][0]), RDFS.range, XSD.dateTime))
    else:
        graph.remove((URIRef(doc["iri"]), OWL.imports, None))
    graph.serialize(destination=path, format="turtle")
    doc["sha256"] = digest(path)
    report = check_lineage((source, candidate, manifest))
    assert report["overall"] == "BLOCKED"
    assert report["checks"]["imports" if change == "missing_import" else "transformation"]["status"] == "FAIL"
    assert report["checks"]["evidence"]["status"] == "NOT_RUN"


@pytest.mark.parametrize("change", ["recipe", "parameters", "generator", "source_hash", "output_hash", "omission"])
def test_lineage_rejects_untrusted_or_incomplete_evidence(lineage_case, change):
    source, candidate, manifest = lineage_case
    path = candidate / "projection-evidence.json"
    evidence = json.loads(path.read_text())
    if change == "recipe":
        evidence["transformation"]["id"] = "other"
    elif change == "parameters":
        evidence["transformation"]["declarations_only"] = True
    elif change == "generator":
        evidence["transformation"]["generator_sha256"] = "0" * 64
    elif change == "source_hash":
        evidence["source_sha256"]["mfg.ttl"] = "0" * 64
    elif change == "output_hash":
        evidence["projection_sha256"]["mfg.ttl"] = "0" * 64
    else:
        evidence["removed_date_ranges"]["mfg.ttl"].pop()
    path.write_text(json.dumps(evidence))
    report = check_lineage((source, candidate, manifest))
    assert report["checks"]["evidence"]["status"] == "FAIL"
    assert report["checks"]["reasoner_input"]["status"] == "NOT_RUN"
    assert report["overall"] == "BLOCKED"


def test_lineage_rejects_changed_canonical_source(lineage_case, tmp_path):
    source, candidate, manifest = lineage_case
    copied = tmp_path / "source"
    shutil.copytree(source, copied)
    with (copied / "quality.ttl").open("a", encoding="utf-8") as file:
        file.write("\n# altered\n")
    report = check_lineage((copied, candidate, manifest))
    assert report["checks"]["source_integrity"]["status"] == "FAIL"
    assert report["checks"]["imports"]["status"] == "NOT_RUN"


def test_projection_validator_requires_evidence_when_source_is_provided(lineage_case):
    source, candidate, manifest = lineage_case
    (candidate / "projection-evidence.json").unlink()
    report = validation.validate(
        manifest, candidate, java=Path("/missing"), robot=Path("/missing"), ecj=Path("/missing"),
        projection_source=source,
    )
    assert report["lineage"]["status"] == "FAIL"
    assert report["gates"]["imports"]["status"] == "NOT_RUN"
    assert report["overall"] == "BLOCKED"


def test_verified_projection_is_bound_to_reasoner_snapshot(lineage_case, tools):
    source, candidate, manifest = lineage_case
    report = validation.validate(manifest, candidate, projection_source=source, **tools)
    assert all(report["gates"][gate]["status"] == "PASS" for gate in validation.GATES), report
    assert report["lineage"]["checks"]["evidence"]["status"] == "PASS"
    assert report["lineage"]["checks"]["reasoner_input"]["status"] == "PASS"
    assert report["lineage"]["checks"]["approval"]["status"] == "BLOCKED"
    assert report["overall"] == "BLOCKED"


def test_missing_reasoner_result_is_not_reported_as_bound(lineage_case, tools):
    source, candidate, manifest = lineage_case
    execute = validation._run

    def omit_reasoner_result(command, timeout):
        result = execute(command, timeout)
        if "CanonicalOwlObserver" in command:
            path = Path(command[-1])
            output = json.loads(path.read_text())
            output.pop("consistent")
            output.pop("unsatisfiable")
            path.write_text(json.dumps(output))
        return result

    with patch.object(validation, "_run", side_effect=omit_reasoner_result):
        report = validation.validate(manifest, candidate, projection_source=source, **tools)
    assert report["gates"]["profile"]["status"] == "PASS"
    assert report["gates"]["logic"]["status"] == "BLOCKED"
    assert report["lineage"]["checks"]["reasoner_input"]["status"] == "NOT_RUN"
    assert report["overall"] == "BLOCKED"


@pytest.mark.parametrize("target", ["source", "projection", "evidence", "snapshot"])
def test_projection_input_changes_during_observation_are_rejected(lineage_case, tmp_path, tools, target):
    source, candidate, manifest = lineage_case
    copied = tmp_path / "source"
    shutil.copytree(source, copied)
    execute = validation._run

    def mutate_after_observation(command, timeout):
        result = execute(command, timeout)
        if "CanonicalOwlObserver" in command:
            if target == "source":
                path = copied / "mfg.ttl"
            elif target == "projection":
                path = candidate / "mfg.ttl"
            elif target == "evidence":
                path = candidate / "projection-evidence.json"
            else:
                path = Path(json.loads(Path(command[-2]).read_text())["entry_path"])
            with path.open("a", encoding="utf-8") as file:
                file.write("\n# altered after observation\n")
        return result

    with patch.object(validation, "_run", side_effect=mutate_after_observation):
        report = validation.validate(manifest, candidate, projection_source=copied, **tools)
    assert report["gates"]["integrity"]["status"] == "FAIL", report
    assert report["lineage"]["checks"]["reasoner_input"]["status"] == "FAIL"
    assert report["overall"] == "BLOCKED"
