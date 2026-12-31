import copy
import unittest
from dataclasses import replace
from unittest.mock import Mock, patch

import ontology_mosaic as mosaic
from owlrl import DeductiveClosure, OWLRL_Semantics
from pyshacl import validate
from rdflib import OWL, RDF, XSD, Graph, Literal, Namespace, URIRef


class OntologyMosaicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ontology = Graph().parse(mosaic.ONTOLOGY, format="turtle")
        _, cls.mappings = mosaic.alignment.read_mappings(
            (mosaic.alignment.ERP / "erp-obda.obda").read_text(encoding="utf-8-sig")
        )
        cls.links = mosaic.mapping_links(cls.mappings)
        cls.domain = Namespace(mosaic.MOSAIC)
        cls.erp = mosaic.alignment.ERP_NS

    def test_reasoner_classifies_m_and_w_but_not_other_codes(self):
        ontology = copy.deepcopy(self.ontology)
        examples = Namespace("urn:synthetic:")
        for subject, value in ((examples.master, "M"), (examples.order, "W"), (examples.other, "X")):
            ontology.add((subject, RDF.type, self.erp.WorkOrder))
            ontology.add((subject, self.erp.workOrder_type, Literal(value, datatype=XSD.string)))
            ontology.add((subject, self.erp.workOrder_baseId, Literal("ABC", datatype=XSD.string)))
        DeductiveClosure(OWLRL_Semantics).expand(ontology)
        self.assertIn((examples.master, RDF.type, self.domain.EngineeringMaster), ontology)
        self.assertNotIn((examples.master, RDF.type, self.domain.WorkOrder), ontology)
        self.assertIn((examples.order, RDF.type, self.domain.WorkOrder), ontology)
        self.assertNotIn((examples.order, RDF.type, self.domain.EngineeringMaster), ontology)
        self.assertNotIn((examples.other, RDF.type, self.domain.WorkOrder), ontology)
        self.assertNotIn((examples.other, RDF.type, self.domain.EngineeringMaster), ontology)

    def test_join_rule_and_annotations_are_consistent_with_class_definitions(self):
        mosaic.validate_ontology(self.ontology)
        invalid = copy.deepcopy(self.ontology)
        invalid.set((self.domain.EngineeringMaster, self.domain.discriminatorValue, Literal("W", datatype=XSD.string)))
        with self.assertRaisesRegex(ValueError, "discriminator"):
            mosaic.validate_ontology(invalid)
        invalid = copy.deepcopy(self.ontology)
        invalid.set((self.domain.EngineeringMasterPartIdentifier, self.domain.appliesToClass, self.domain.WorkOrder))
        with self.assertRaisesRegex(ValueError, "part identifier"):
            mosaic.validate_ontology(invalid)
        self.assertIn((self.domain.EngineeringMaster, OWL.disjointWith, self.domain.WorkOrder), self.ontology)

    def test_mapping_drift_fails_instead_of_linking_wrong_column(self):
        mappings = list(self.mappings)
        index = next(i for i, mapping in enumerate(mappings) if mapping.mapping_id == "M_WorkOrder")
        mappings[index] = replace(
            mappings[index], target=mappings[index].target.replace(":workOrder_baseId {BASE_ID}",
                                                                    ":workOrder_baseId {PART_ID}")
        )
        with self.assertRaisesRegex(ValueError, "Unexpected source column"):
            mosaic.mapping_links(mappings)

    def test_graph_is_deterministic_and_preserves_every_rdf_triple(self):
        first = mosaic.graph_documents(self.ontology, "schema", "ontology", "obda", self.links)
        second = mosaic.graph_documents(
            Graph().parse(mosaic.ONTOLOGY, format="turtle"), "schema", "ontology", "obda", self.links
        )
        self.assertEqual(first[0], second[0])
        self.assertEqual(sorted(first[1], key=lambda v: v["_key"]), sorted(second[1], key=lambda v: v["_key"]))
        self.assertEqual(sorted(first[2], key=lambda e: e["_key"]), sorted(second[2], key=lambda e: e["_key"]))
        by_id = {f"{mosaic.VERTICES}/{item['_key']}": item for item in first[1]}

        def term(document):
            if document["kind"] == "iri":
                return URIRef(document["value"])
            if document["kind"] == "blank":
                from rdflib import BNode
                return BNode(document["value"])
            return Literal(document["value"], lang=document["language"], datatype=document["datatype"])

        recovered = Graph()
        for edge in first[2]:
            if edge["kind"] == "rdf_triple":
                recovered.add((term(by_id[edge["_from"]]), URIRef(edge["predicate"]), term(by_id[edge["_to"]])))
        from rdflib.compare import isomorphic
        self.assertTrue(isomorphic(recovered, self.ontology))
        structural = [edge for edge in first[2] if edge["kind"] == "maps_to_structure"]
        self.assertEqual(len(structural), 5)
        self.assertTrue(all(edge["_to"].startswith(mosaic.STRUCTURAL_VERTICES + "/") for edge in structural))
        self.assertTrue(all("sql" not in item and "source_sql" not in item for item in first[1] + first[2]))
        self.assertNotEqual(first[0], mosaic.graph_documents(self.ontology, "new schema", "ontology", "obda", self.links)[0])

    def test_failed_publication_never_activates_mosaic(self):
        graph = Mock()
        current = {"snapshot": "schema", "ddl_sha256": "ddl"}
        nodes = {}
        for _, _, kind, identity in self.links:
            fields = ("catalog", "schema", "name") if kind == "table" else ("catalog", "schema", "table", "name")
            nodes[mosaic._key("schema", kind, *identity)] = {
                **dict(zip(fields, identity)), "kind": kind, "snapshot": "schema",
            }

        def request(method, path, **kwargs):
            if path.endswith(f"/{mosaic.STRUCTURAL_STATE}/current"):
                return current
            return nodes.get(path.rsplit("/", 1)[-1])

        graph._request.side_effect = request
        graph._upload.side_effect = ValueError("upload failed")
        with patch.object(mosaic, "_fingerprints", return_value={"ddl_sha256": "ddl", "obda_sha256": "obda"}), \
             patch.object(mosaic.OntologyMosaic, "_ensure_graph"), \
             self.assertRaisesRegex(ValueError, "upload failed"):
            mosaic.OntologyMosaic(graph).publish()
        self.assertFalse(any(call.args[0] == "POST" for call in graph._request.call_args_list))

    def test_classification_rejects_stale_structural_snapshot(self):
        graph = Mock()
        graph._request.side_effect = [
            {"structural_snapshot": "old"}, {"snapshot": "new"},
        ]
        with self.assertRaisesRegex(ValueError, "stale"):
            mosaic.OntologyMosaic(graph).classify("M")
        graph._query.assert_not_called()
        with self.assertRaisesRegex(ValueError, "one character"):
            mosaic.OntologyMosaic(graph).classify("MW")

    def test_action_governance_matrix_and_missing_information(self):
        cases = [
            ("LaborTicketAction", "M", None, False),
            ("LaborTicketAction", "W", None, True),
            ("IssueMaterialAction", "M", 1, True),
            ("IssueMaterialAction", "M", "1.00", True),
            ("IssueMaterialAction", "M", 2, False),
            ("IssueMaterialAction", "M", None, False),
            ("IssueMaterialAction", "W", 5, True),
            ("IssueMaterialAction", "W", 0, True),
            ("IssueMaterialAction", "W", None, True),
        ]
        for action, code, quantity, expected in cases:
            with self.subTest(action=action, code=code, quantity=quantity):
                result = mosaic.validate_work_order_action(action, code, quantity)
                self.assertEqual(result["conforms"], expected)
                self.assertEqual(result["target_class"], str(
                    self.domain.EngineeringMaster if code == "M" else self.domain.WorkOrder
                ))
                self.assertEqual(bool(result["violations"]), not expected)

    def test_invalid_inputs_and_missing_governance_fail_closed(self):
        for action, code, quantity in (
            ("UnknownAction", "W", 1), ("ScheduleProductionAction", "W", None),
            ("IssueMaterialAction", "X", 1),
            ("IssueMaterialAction", "M", True), ("IssueMaterialAction", "M", "NaN"),
            ("IssueMaterialAction", "M", "not a number"),
        ):
            with self.subTest(action=action, code=code, quantity=quantity), self.assertRaises(ValueError):
                mosaic.validate_work_order_action(action, code, quantity)
        incomplete = copy.deepcopy(self.ontology)
        incomplete.remove((mosaic.GOV.NoLaborOnEngineeringMasterShape, RDF.type, None))
        with self.assertRaisesRegex(ValueError, "governance shapes"):
            mosaic.validate_ontology(incomplete)

    def test_shacl_rejects_missing_or_ambiguous_action_inputs(self):
        examples = Namespace("urn:synthetic:")
        for target_count, code, quantity in ((0, "M", 1), (2, "M", 1), (1, "X", 1), (1, "M", None)):
            data = Graph()
            data.add((examples.action, RDF.type, self.domain.IssueMaterialAction))
            for index in range(target_count):
                order = examples[f"order{index}"]
                data.add((examples.action, self.domain.targetsOrder, order))
                data.add((order, RDF.type, self.erp.WorkOrder))
                data.add((order, self.erp.workOrder_type, Literal(code, datatype=XSD.string)))
            if quantity is not None:
                data.add((examples.action, self.domain.baseOrderQuantity, Literal(quantity, datatype=XSD.decimal)))
            conforms, _, _ = validate(data, shacl_graph=self.ontology, ont_graph=self.ontology, inference="owlrl")
            with self.subTest(target_count=target_count, code=code, quantity=quantity):
                self.assertFalse(conforms)

    def test_shacl_rejects_unknown_actions_and_conflicting_classifications(self):
        examples = Namespace("urn:synthetic:")
        for action_types, conflicting_target in (
            ((self.domain.Action,), False),
            ((self.domain.IssueMaterialAction, self.domain.LaborTicketAction), False),
            ((self.domain.LaborTicketAction,), True),
        ):
            data = Graph()
            for action_type in action_types:
                data.add((examples.action, RDF.type, action_type))
            data.add((examples.action, self.domain.targetsOrder, examples.order))
            data.add((examples.order, RDF.type, self.erp.WorkOrder))
            data.add((examples.order, self.erp.workOrder_type, Literal("W", datatype=XSD.string)))
            if conflicting_target:
                data.add((examples.order, RDF.type, self.domain.EngineeringMaster))
            conforms, _, _ = validate(data, shacl_graph=self.ontology, ont_graph=self.ontology, inference="owlrl")
            with self.subTest(action_types=action_types, conflicting_target=conflicting_target):
                self.assertFalse(conforms)


if __name__ == "__main__":
    unittest.main()
