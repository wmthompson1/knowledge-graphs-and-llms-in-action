import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.io.File;
import java.nio.file.Paths;
import java.util.HashSet;
import java.util.Set;
import org.semanticweb.HermiT.ReasonerFactory;
import org.semanticweb.owlapi.apibinding.OWLManager;
import org.semanticweb.owlapi.io.FileDocumentSource;
import org.semanticweb.owlapi.model.IRI;
import org.semanticweb.owlapi.model.MissingImportHandlingStrategy;
import org.semanticweb.owlapi.model.OWLAnnotation;
import org.semanticweb.owlapi.model.OWLAnnotationValue;
import org.semanticweb.owlapi.model.OWLAxiom;
import org.semanticweb.owlapi.model.OWLClassExpression;
import org.semanticweb.owlapi.model.OWLDataFactory;
import org.semanticweb.owlapi.model.OWLOntology;
import org.semanticweb.owlapi.model.OWLOntologyLoaderConfiguration;
import org.semanticweb.owlapi.model.OWLOntologyManager;
import org.semanticweb.owlapi.profiles.OWL2DLProfile;
import org.semanticweb.owlapi.profiles.OWLProfileReport;
import org.semanticweb.owlapi.profiles.OWLProfileViolation;
import org.semanticweb.owlapi.reasoner.OWLReasoner;
import org.semanticweb.owlapi.util.SimpleIRIMapper;

/** POC observer: compare source-derived OWL axioms with the exact reasoner input. */
public final class CanonicalOwlObserver {
    private static IRI iri(JsonNode node, String field) {
        return IRI.create(node.path(field).asText());
    }

    private static OWLAxiom axiom(OWLDataFactory df, JsonNode item) {
        IRI subject = iri(item, "subject");
        switch (item.path("kind").asText()) {
            case "class":
                return df.getOWLDeclarationAxiom(df.getOWLClass(subject));
            case "individual":
                return df.getOWLDeclarationAxiom(df.getOWLNamedIndividual(subject));
            case "object_property":
                return df.getOWLDeclarationAxiom(df.getOWLObjectProperty(subject));
            case "data_property":
                return df.getOWLDeclarationAxiom(df.getOWLDataProperty(subject));
            case "annotation_property":
                return df.getOWLDeclarationAxiom(df.getOWLAnnotationProperty(subject));
            case "subclass_expression":
                return df.getOWLSubClassOfAxiom(df.getOWLClass(subject), expression(df, item.path("expression")));
            case "disjoint":
                return df.getOWLDisjointClassesAxiom(df.getOWLClass(subject), df.getOWLClass(iri(item, "object")));
            case "class_assertion":
                return df.getOWLClassAssertionAxiom(df.getOWLClass(iri(item, "object")),
                        df.getOWLNamedIndividual(subject));
            case "functional":
                return item.path("property_kind").asText().equals("object")
                        ? df.getOWLFunctionalObjectPropertyAxiom(df.getOWLObjectProperty(subject))
                        : df.getOWLFunctionalDataPropertyAxiom(df.getOWLDataProperty(subject));
            case "transitive":
                return df.getOWLTransitiveObjectPropertyAxiom(df.getOWLObjectProperty(subject));
            case "object_range":
                return df.getOWLObjectPropertyRangeAxiom(df.getOWLObjectProperty(subject),
                        expression(df, item.path("expression")));
            case "data_range":
                return df.getOWLDataPropertyRangeAxiom(df.getOWLDataProperty(subject),
                        df.getOWLDatatype(iri(item, "object")));
            case "annotation":
                return df.getOWLAnnotationAssertionAxiom(subject, annotation(df, item));
            default:
                throw new IllegalArgumentException("Unsupported expected axiom: " + item.path("kind").asText());
        }
    }

    private static OWLClassExpression expression(OWLDataFactory df, JsonNode item) {
        String kind = item.path("kind").asText();
        if (kind.equals("class")) {
            return df.getOWLClass(iri(item, "iri"));
        }
        if (kind.equals("union")) {
            Set<OWLClassExpression> members = new HashSet<>();
            item.path("members").forEach(member -> members.add(df.getOWLClass(IRI.create(member.asText()))));
            return df.getOWLObjectUnionOf(members);
        }
        IRI property = iri(item, "property");
        boolean object = item.path("property_kind").asText().equals("object");
        int cardinality = item.path("cardinality").asInt();
        switch (kind) {
            case "http://www.w3.org/2002/07/owl#cardinality":
                return object ? df.getOWLObjectExactCardinality(cardinality, df.getOWLObjectProperty(property))
                        : df.getOWLDataExactCardinality(cardinality, df.getOWLDataProperty(property));
            case "http://www.w3.org/2002/07/owl#minCardinality":
                return object ? df.getOWLObjectMinCardinality(cardinality, df.getOWLObjectProperty(property))
                        : df.getOWLDataMinCardinality(cardinality, df.getOWLDataProperty(property));
            case "http://www.w3.org/2002/07/owl#maxCardinality":
                return object ? df.getOWLObjectMaxCardinality(cardinality, df.getOWLObjectProperty(property))
                        : df.getOWLDataMaxCardinality(cardinality, df.getOWLDataProperty(property));
            case "http://www.w3.org/2002/07/owl#allValuesFrom":
                return df.getOWLObjectAllValuesFrom(df.getOWLObjectProperty(property),
                        df.getOWLClass(iri(item, "filler")));
            default:
                throw new IllegalArgumentException("Unsupported class expression: " + kind);
        }
    }

    private static OWLAnnotation annotation(OWLDataFactory df, JsonNode item) {
        OWLAnnotationValue value;
        if (item.path("value_kind").asText().equals("iri")) {
            value = iri(item, "value");
        } else if (!item.path("language").asText().isEmpty()) {
            value = df.getOWLLiteral(item.path("value").asText(), item.path("language").asText());
        } else {
            value = df.getOWLLiteral(item.path("value").asText(),
                    df.getOWLDatatype(iri(item, "datatype")));
        }
        return df.getOWLAnnotation(df.getOWLAnnotationProperty(iri(item, "property")), value);
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 2) {
            throw new IllegalArgumentException("Expected manifest and report paths");
        }
        ObjectMapper json = new ObjectMapper();
        JsonNode input = json.readTree(new File(args[0]));
        OWLOntologyManager manager = OWLManager.createOWLOntologyManager();
        for (JsonNode doc : input.path("documents")) {
            manager.getIRIMappers().add(new SimpleIRIMapper(iri(doc, "iri"),
                    IRI.create(Paths.get(doc.path("path").asText()).toUri())));
        }
        OWLOntologyLoaderConfiguration config = new OWLOntologyLoaderConfiguration()
                .setMissingImportHandlingStrategy(MissingImportHandlingStrategy.THROW_EXCEPTION);
        OWLOntology root = manager.loadOntologyFromOntologyDocument(
                new FileDocumentSource(new File(input.path("entry_path").asText())), config);
        OWLDataFactory df = manager.getOWLDataFactory();
        ObjectNode result = json.createObjectNode();
        ArrayNode differences = result.putArray("differences");
        ArrayNode loaded = result.putArray("loaded_ontologies");
        if (manager.getOntologies().size() != input.path("documents").size()) {
            differences.add("Unexpected number of loaded ontologies");
        }
        for (JsonNode doc : input.path("documents")) {
            OWLOntology ontology = manager.getOntology(iri(doc, "iri"));
            if (ontology == null) {
                differences.add("Missing ontology: " + doc.path("iri").asText());
                continue;
            }
            ObjectNode inventory = loaded.addObject();
            inventory.put("iri", doc.path("iri").asText());
            ArrayNode loadedAxioms = inventory.putArray("axioms");
            ontology.getAxioms().stream().map(Object::toString).sorted().forEach(loadedAxioms::add);
            ArrayNode loadedAnnotations = inventory.putArray("annotations");
            ontology.getAnnotations().stream().map(Object::toString).sorted().forEach(loadedAnnotations::add);
            ArrayNode loadedImports = inventory.putArray("imports");
            ontology.getImportsDeclarations().stream().map(item -> item.getIRI().toString())
                    .sorted().forEach(loadedImports::add);
            String expectedVersion = doc.path("version").isNull() ? null : doc.path("version").asText();
            String actualVersion = ontology.getOntologyID().getVersionIRI().isPresent()
                    ? ontology.getOntologyID().getVersionIRI().get().toString() : null;
            if (actualVersion == null) {
                inventory.putNull("version");
            } else {
                inventory.put("version", actualVersion);
            }
            if (!java.util.Objects.equals(expectedVersion, actualVersion)) {
                differences.add("Ontology version IRI differs: " + doc.path("iri").asText());
            }
            Set<OWLAxiom> expected = new HashSet<>();
            for (JsonNode item : doc.path("axioms")) {
                expected.add(axiom(df, item));
            }
            if (!expected.equals(ontology.getAxioms())) {
                differences.add("Axiom inventory differs: " + doc.path("iri").asText());
                Set<OWLAxiom> missing = new HashSet<>(expected);
                missing.removeAll(ontology.getAxioms());
                Set<OWLAxiom> unexpected = new HashSet<>(ontology.getAxioms());
                unexpected.removeAll(expected);
                ArrayNode missingAxioms = inventory.putArray("missing_axioms");
                missing.stream().map(Object::toString).sorted().forEach(missingAxioms::add);
                ArrayNode unexpectedAxioms = inventory.putArray("unexpected_axioms");
                unexpected.stream().map(Object::toString).sorted().forEach(unexpectedAxioms::add);
            }
            Set<String> imports = new HashSet<>();
            ontology.getImportsDeclarations().forEach(item -> imports.add(item.getIRI().toString()));
            Set<String> expectedImports = new HashSet<>();
            doc.path("imports").forEach(item -> expectedImports.add(item.asText()));
            if (!imports.equals(expectedImports)) {
                differences.add("Import inventory differs: " + doc.path("iri").asText());
            }
            Set<OWLAnnotation> expectedAnnotations = new HashSet<>();
            doc.path("annotations").forEach(item -> expectedAnnotations.add(annotation(df, item)));
            if (!expectedAnnotations.equals(ontology.getAnnotations())) {
                differences.add("Ontology annotations differ: " + doc.path("iri").asText());
            }
        }
        boolean preserved = differences.size() == 0;
        result.put("preserved", preserved);
        if (preserved) {
            OWLProfileReport profile = new OWL2DLProfile().checkOntology(root);
            result.put("profile_pass", profile.isInProfile());
            ArrayNode violations = result.putArray("profile_violations");
            for (OWLProfileViolation violation : profile.getViolations()) {
                violations.add(violation.toString());
            }
            if (profile.isInProfile()) {
                OWLReasoner reasoner = new ReasonerFactory().createReasoner(root);
                try {
                    boolean consistent = reasoner.isConsistent();
                    result.put("consistent", consistent);
                    ArrayNode unsatisfiable = result.putArray("unsatisfiable");
                    if (consistent) {
                        reasoner.getUnsatisfiableClasses().getEntitiesMinusBottom().stream()
                                .map(item -> item.getIRI().toString())
                                .sorted().forEach(unsatisfiable::add);
                    }
                } finally {
                    reasoner.dispose();
                }
            }
        }
        json.writeValue(new File(args[1]), result);
    }
}
