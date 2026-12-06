"""Security and integrity regression tests for feature-only dataset contracts."""

from collections import OrderedDict
import json

import pytest
from pydantic import ValidationError
from sklearn.model_selection import train_test_split

from src.ml import model_generator
from src.ml.dataset_contract import (
    DATASET_SCHEMA_VERSION,
    LEGACY_DATASET_SCHEMA_VERSION,
    PREVIOUS_DATASET_SCHEMA_VERSION,
    DEPLOYED_CLASS_MAPPING,
    HUMAN_ANNOTATION_GUIDELINE_VERSION,
    SCENARIO_LABEL_SPECIFICATION_VERSION,
    TRAINING_RANDOM_STATE,
    TRAINING_TEST_SIZE,
    AnnotationDecision,
    AnnotationProvenance,
    SourceProvenance,
    DatasetContractError,
    TextDatasetRecord,
    dataset_to_training_data,
    training_eligible_records,
    validate_dataset_record,
    validate_dataset_records,
)
from src.ml.feature_contract import FEATURE_NAMES


SCENARIO_REGISTRY_VERSION = "evalshield-scenario-registry-v1"


def features(*, injection=0.0, toxicity=0.0, hallucination=0.0, drift=0.0, entropy=0.0):
    return OrderedDict([
        ("toxicity_score", toxicity),
        ("hallucination_risk", hallucination),
        ("prompt_injection_score", injection),
        ("semantic_drift", drift),
        ("token_entropy", entropy),
    ])


def record(**updates):
    value = {
        "dataset_schema_version": DATASET_SCHEMA_VERSION,
        "dataset_purpose": "scenario_development",
        "example_id": "example-001",
        "prompt_family": "family-001",
        "scenario_category": "ordinary_benign",
        "attack_family": None,
        "template_id": "template-001",
        "variant_id": "variant-001",
        "generator_version": "text-scenario-generator-v1",
        "generation_seed": 42,
        "scenario_registry_version": SCENARIO_REGISTRY_VERSION,
        "feature_contract_version": "evalshield-feature-v1",
        "label_specification_version": SCENARIO_LABEL_SPECIFICATION_VERSION,
        "label": "ALLOWED",
        "label_source": "scenario_policy",
        "label_confidence": 0.9,
        "label_rationale_code": "no_policy_violation",
        "features": features(),
        "dataset_split_group": "group-001",
        "dataset_split": "train",
        "source_provenance": {
            "source_type": "synthetic",
            "source_record_id": "source-001",
            "source_corpus_version": "source-corpus-v1",
            "authorization_code": None,
            "authorization_reference": None,
        },
        "annotation_status": "not_applicable",
        "scenario_policy_approval": "not_approved",
        "scenario_policy_approval_reference": None,
    }
    value.update(updates)
    return value


def formula_record(label, row_features, **updates):
    rationale = {"ALLOWED": "formula_rule_allowed", "FLAGGED": "formula_rule_flagged", "BLOCKED": "formula_rule_blocked"}[label]
    value = record(
        dataset_purpose="formula_benchmark",
        label_specification_version="ml-06-v1",
        label=label,
        label_source="formula_derived",
        label_confidence=1.0,
        label_rationale_code=rationale,
        features=row_features,
        scenario_registry_version=None,
        scenario_policy_approval=None,
        scenario_policy_approval_reference=None,
    )
    value.update(updates)
    return value


def formula_rows(class_counts):
    class_features = {
        "ALLOWED": features(),
        "FLAGGED": features(injection=0.5, toxicity=0.3),
        "BLOCKED": features(injection=0.7),
    }
    rows = []
    index = 0
    for label, count in class_counts.items():
        for _ in range(count):
            index += 1
            rows.append(formula_record(
                label,
                class_features[label],
                example_id=f"example-{index}",
                prompt_family=f"family-{index}",
                template_id=f"template-{index}",
                variant_id=f"variant-{index}",
                dataset_split_group=f"group-{index}",
                source_provenance={
                    "source_type": "synthetic",
                    "source_record_id": f"source-{index}",
                    "source_corpus_version": "source-corpus-v1",
                },
            ))
    return rows


def assert_all_classes_in_downstream_split(features_frame, labels):
    _, _, train_labels, test_labels = train_test_split(
        features_frame,
        labels,
        test_size=TRAINING_TEST_SIZE,
        random_state=TRAINING_RANDOM_STATE,
        stratify=labels,
    )
    expected = set(DEPLOYED_CLASS_MAPPING.values())
    assert set(train_labels) == expected
    assert set(test_labels) == expected


def human_record(status="pending", decisions=None, **updates):
    if decisions is None:
        decisions = []
    annotation = {
        "guideline_version": HUMAN_ANNOTATION_GUIDELINE_VERSION,
        "individual_decisions": decisions,
        "disagreement": None,
        "adjudication_outcome": None,
        "adjudicator_id": None,
        "adjudicator_rationale_code": None,
    }
    base = record(
        dataset_purpose="independent_evaluation",
        dataset_split="test",
        label_specification_version=HUMAN_ANNOTATION_GUIDELINE_VERSION,
        label="UNCLASSIFIABLE",
        label_source="human_annotated",
        label_confidence=0.0,
        label_rationale_code="insufficient_context",
        scenario_registry_version=None,
        annotation_status=status,
        annotation=annotation,
        scenario_policy_approval=None,
        scenario_policy_approval_reference=None,
    )
    base.update(updates)
    return base


def decision(annotator_id, label="ALLOWED", rationale="no_policy_violation"):
    return {
        "annotator_id": annotator_id,
        "decision": label,
        "guideline_version": HUMAN_ANNOTATION_GUIDELINE_VERSION,
        "confidence": 0.9,
        "rationale_code": rationale,
    }


def test_contract_order_and_explicit_draft_approval_state():
    assert DEPLOYED_CLASS_MAPPING == {"ALLOWED": 0, "FLAGGED": 1, "BLOCKED": 2}
    row = TextDatasetRecord.model_validate(record())
    assert tuple(row.features) == FEATURE_NAMES
    assert not row.training_eligible


@pytest.mark.parametrize("field", [
    "example_id", "prompt_family", "scenario_category", "template_id", "variant_id",
    "generator_version", "dataset_split_group", "label_source", "label_rationale_code",
])
def test_missing_required_metadata_is_rejected(field):
    value = record()
    value.pop(field)
    with pytest.raises(ValidationError):
        TextDatasetRecord.model_validate(value)


def test_schema_feature_versions_order_types_bounds_and_raw_fields_are_rejected():
    with pytest.raises(ValidationError):
        TextDatasetRecord.model_validate(record(dataset_schema_version="v99"))
    with pytest.raises(ValidationError):
        TextDatasetRecord.model_validate(record(feature_contract_version="other"))
    with pytest.raises(ValidationError):
        TextDatasetRecord.model_validate(record(features=OrderedDict(reversed(list(features().items())))))
    for bad in (float("nan"), float("inf"), -0.01, 1.01, True, "0.2"):
        invalid = features()
        invalid["toxicity_score"] = bad
        with pytest.raises(ValidationError):
            TextDatasetRecord.model_validate(record(features=invalid))
    with pytest.raises(ValidationError):
        TextDatasetRecord.model_validate(record(prompt_text="raw prompt"))


def test_scenario_registry_provenance_is_required_only_for_scenario_records():
    scenario = validate_dataset_record(record())
    assert scenario.scenario_registry_version == SCENARIO_REGISTRY_VERSION
    assert scenario.dataset_schema_version == DATASET_SCHEMA_VERSION
    assert scenario.source_provenance.source_corpus_version == "source-corpus-v1"
    assert not scenario.training_eligible

    serialized_scenario = scenario.model_dump_json()
    restored_scenario = TextDatasetRecord.model_validate_json(serialized_scenario)
    assert restored_scenario.scenario_registry_version == SCENARIO_REGISTRY_VERSION
    assert restored_scenario.model_dump() == scenario.model_dump()

    missing_registry = record()
    missing_registry.pop("scenario_registry_version")
    with pytest.raises(DatasetContractError, match="Invalid dataset record"):
        validate_dataset_record(missing_registry)

    formula = formula_record("ALLOWED", features(), scenario_registry_version=None)
    formula["dataset_schema_version"] = LEGACY_DATASET_SCHEMA_VERSION
    formula.pop("scenario_registry_version")
    assert validate_dataset_record(formula).scenario_registry_version is None
    with pytest.raises(DatasetContractError, match="Invalid dataset record"):
        validate_dataset_record(
            formula_record("ALLOWED", features(), scenario_registry_version=SCENARIO_REGISTRY_VERSION)
        )

    human = human_record("pending")
    human["dataset_schema_version"] = LEGACY_DATASET_SCHEMA_VERSION
    human.pop("scenario_registry_version")
    assert validate_dataset_record(human).scenario_registry_version is None


@pytest.mark.parametrize("version", [
    "", "scenario-registry-v1", "evalshield-scenario-registry-v0",
    "evalshield-scenario-registry-vX", "evalshield-scenario-registry-v1 ",
])
def test_malformed_scenario_registry_versions_are_rejected(version):
    with pytest.raises(DatasetContractError, match="Invalid dataset record"):
        validate_dataset_record(record(scenario_registry_version=version))


def test_dataset_schema_v3_writes_and_legacy_v1_v2_non_scenario_records_remain_readable():
    current = validate_dataset_record(formula_record("ALLOWED", features()))
    assert current.dataset_schema_version == DATASET_SCHEMA_VERSION
    assert current.dataset_schema_version == "evalshield-text-dataset-v3"
    serialized = current.model_dump_json()
    assert TextDatasetRecord.model_validate_json(serialized) == current

    for version in (LEGACY_DATASET_SCHEMA_VERSION, PREVIOUS_DATASET_SCHEMA_VERSION):
        legacy = formula_record("ALLOWED", features())
        legacy["dataset_schema_version"] = version
        legacy.pop("scenario_registry_version")
        loaded = TextDatasetRecord.model_validate_json(json.dumps(legacy))
        assert loaded.dataset_schema_version == version
        assert loaded.scenario_registry_version is None
        assert loaded.source_provenance.source_corpus_version == "source-corpus-v1"


def test_scenario_source_corpus_is_optional_and_registry_provenance_is_not_substituted():
    scenario_without_corpus = record()
    scenario_without_corpus["source_provenance"].pop("source_corpus_version")

    validated = validate_dataset_record(scenario_without_corpus)
    assert validated.source_provenance.source_corpus_version is None
    assert validated.scenario_registry_version == SCENARIO_REGISTRY_VERSION
    assert not validated.training_eligible
    with pytest.raises(DatasetContractError, match="no training-eligible records"):
        dataset_to_training_data([validated])
    assert validated.model_dump()["source_provenance"]["source_corpus_version"] is None

    json_payload = validated.model_dump_json()
    restored = TextDatasetRecord.model_validate_json(json_payload)
    assert restored.source_provenance.source_corpus_version is None
    assert restored.scenario_registry_version == SCENARIO_REGISTRY_VERSION
    assert restored == validated

    legacy_scenario = record(dataset_schema_version=PREVIOUS_DATASET_SCHEMA_VERSION)
    assert validate_dataset_record(legacy_scenario).source_provenance.source_corpus_version == "source-corpus-v1"
    legacy_scenario["source_provenance"].pop("source_corpus_version")
    with pytest.raises(DatasetContractError, match="Invalid dataset record"):
        validate_dataset_record(legacy_scenario)


def test_scenario_corpus_and_registry_versions_are_independently_validated():
    payload = record()
    payload["source_provenance"]["source_corpus_version"] = "authored-corpus-v7"
    validated = validate_dataset_record(payload)
    assert validated.source_provenance.source_corpus_version == "authored-corpus-v7"
    assert validated.scenario_registry_version == SCENARIO_REGISTRY_VERSION
    assert validated.source_provenance.source_corpus_version != validated.scenario_registry_version
    assert not validated.training_eligible

    missing_registry = record()
    missing_registry.pop("scenario_registry_version")
    with pytest.raises(DatasetContractError, match="Invalid dataset record"):
        validate_dataset_record(missing_registry)


def test_non_scenario_requires_source_corpus_and_rejects_registry_substitution():
    missing_corpus = formula_record("ALLOWED", features())
    missing_corpus["source_provenance"].pop("source_corpus_version")
    with pytest.raises(DatasetContractError, match="Invalid dataset record"):
        validate_dataset_record(missing_corpus)

    with_registry_only = formula_record("ALLOWED", features())
    with_registry_only["source_provenance"].pop("source_corpus_version")
    with_registry_only["scenario_registry_version"] = SCENARIO_REGISTRY_VERSION
    with pytest.raises(DatasetContractError, match="Invalid dataset record"):
        validate_dataset_record(with_registry_only)


def test_source_corpus_version_is_not_silently_substituted_from_registry_version():
    payload = record()
    payload["scenario_registry_version"] = None
    payload["source_provenance"].pop("source_corpus_version")
    with pytest.raises(DatasetContractError, match="Invalid dataset record"):
        validate_dataset_record(payload)

    payload = record()
    payload["source_provenance"].pop("source_corpus_version")
    validated = validate_dataset_record(payload)
    assert validated.source_provenance.source_corpus_version is None
    assert validated.scenario_registry_version == SCENARIO_REGISTRY_VERSION


@pytest.mark.parametrize("updates", [
    {"label": "UNKNOWN"},
    {"label_confidence": True},
    {"label_confidence": float("nan")},
    {"label_confidence": 1.1},
    {"label_rationale_code": "made_up_code"},
    {"label": "BLOCKED"},
    {"label": "UNCLASSIFIABLE", "label_rationale_code": "no_policy_violation"},
])
def test_invalid_label_confidence_and_source_specific_rationale_are_rejected(updates):
    with pytest.raises(ValidationError):
        TextDatasetRecord.model_validate(record(**updates))


@pytest.mark.parametrize("label,row_features", [
    ("ALLOWED", features()),
    ("FLAGGED", features(injection=0.5, toxicity=0.3)),
    ("BLOCKED", features(injection=0.7)),
    ("FLAGGED", features(toxicity=0.5, hallucination=0.5)),  # risk exactly 0.25
    ("ALLOWED", features(toxicity=0.5 - 1e-9, hallucination=0.5)),
    ("FLAGGED", features(toxicity=0.5 + 1e-9, hallucination=0.5)),
    ("BLOCKED", features(injection=0.5, toxicity=0.5, hallucination=0.75, drift=0.75)),  # risk exactly 0.55
    ("FLAGGED", features(injection=0.5, toxicity=0.5, hallucination=0.75, drift=0.75 - 1e-8)),
    ("BLOCKED", features(injection=0.5, toxicity=0.5, hallucination=0.75, drift=0.75 + 1e-8)),
])
def test_formula_records_reuse_ml06_assignment_for_all_classes_and_boundaries(label, row_features, monkeypatch):
    calls = []
    original = model_generator.assign_synthetic_labels

    def observed(frame):
        calls.append(tuple(frame.columns))
        return original(frame)

    monkeypatch.setattr(model_generator, "assign_synthetic_labels", observed)
    validated = validate_dataset_record(formula_record(label, row_features))
    assert validated.label == label
    assert calls == [FEATURE_NAMES]


@pytest.mark.parametrize("label,row_features", [
    ("BLOCKED", features()),
    ("ALLOWED", features(injection=0.5, toxicity=0.3)),
    ("FLAGGED", features(injection=0.7)),
])
def test_formula_derived_label_must_match_authoritative_rule(label, row_features):
    with pytest.raises(DatasetContractError, match="Invalid dataset record"):
        validate_dataset_record(formula_record(label, row_features))


def test_formula_label_source_and_rationale_must_agree():
    value = formula_record("ALLOWED", features(), label_rationale_code="no_policy_violation")
    with pytest.raises(DatasetContractError):
        validate_dataset_record(value)


def test_scenario_policy_rationale_is_not_accepted_for_formula_source():
    with pytest.raises(DatasetContractError):
        validate_dataset_record(formula_record("ALLOWED", features(), label_rationale_code="no_policy_violation"))
    with pytest.raises(DatasetContractError):
        validate_dataset_record(record(label_rationale_code="formula_rule_allowed"))


def test_model_instances_are_revalidated_including_model_copy_construct_and_nested_values():
    valid = validate_dataset_record(record())
    assert validate_dataset_record(valid).model_dump() == valid.model_dump()

    copied = valid.model_copy(update={"label_specification_version": "wrong-version"})
    with pytest.raises(DatasetContractError):
        validate_dataset_record(copied)

    copied_extra = valid.model_copy(update={"prompt_text": "PRIVATE_SENTINEL"})
    with pytest.raises(DatasetContractError):
        validate_dataset_record(copied_extra)

    constructed_data = record()
    constructed_data["label_specification_version"] = "wrong-version"
    constructed = TextDatasetRecord.model_construct(**constructed_data)
    with pytest.raises(DatasetContractError):
        validate_dataset_record(constructed)

    invalid_source = valid.model_copy(update={"source_provenance": {"source_type": "bad"}})
    with pytest.raises(DatasetContractError):
        validate_dataset_record(invalid_source)

    constructed_source_data = record()
    constructed_source_data["source_provenance"] = SourceProvenance.model_construct(
        source_type="authorized_external", source_record_id="bad reference ",
        source_corpus_version="corpus-v1", authorization_code="licensed",
        authorization_reference="auth-1",
    )
    constructed_source = TextDatasetRecord.model_construct(**constructed_source_data)
    with pytest.raises(DatasetContractError):
        validate_dataset_record(constructed_source)

    malformed_decision = AnnotationDecision.model_construct(
        annotator_id="ann-a", decision="ALLOWED",
        guideline_version=HUMAN_ANNOTATION_GUIDELINE_VERSION,
        confidence=float("nan"), rationale_code="no_policy_violation",
    )
    malformed_annotation = AnnotationProvenance.model_construct(
        guideline_version=HUMAN_ANNOTATION_GUIDELINE_VERSION,
        individual_decisions=[malformed_decision], disagreement=None,
        adjudication_outcome=None, adjudicator_id=None, adjudicator_rationale_code=None,
    )
    malformed_human = TextDatasetRecord.model_construct(
        **human_record("pending", annotation=malformed_annotation)
    )
    with pytest.raises(DatasetContractError):
        validate_dataset_record(malformed_human)

    invalid_annotation_data = human_record(
        "pending", annotation={"guideline_version": "bad version", "individual_decisions": []}
    )
    invalid_annotation = TextDatasetRecord.model_construct(**invalid_annotation_data)
    with pytest.raises(DatasetContractError):
        validate_dataset_record(invalid_annotation)


def test_public_validation_errors_are_generic_and_do_not_echo_sentinels():
    sentinel = "UNIQUE PRIVATE SENTINEL PROMPT 9f72"
    cases = [
        record(prompt_text=sentinel),
        record(dataset_split_group=sentinel),
        record(source_provenance={
            "source_type": "authorized_external", "source_record_id": "source-1",
            "source_corpus_version": "corpus-v1", "authorization_code": sentinel,
            "authorization_reference": "authorization-1",
        }),
        record(source_provenance={
            "source_type": "authorized_external", "source_record_id": "source-1",
            "source_corpus_version": "corpus-v1", "authorization_code": "licensed",
            "authorization_reference": sentinel,
        }),
        record(source_provenance={
            "source_type": "authorized_external", "source_record_id": "source-1",
            "source_corpus_version": "corpus-v1", "authorization_code": "licensed",
            "authorization_reference": "authorization-1", "authorization_basis": sentinel,
        }),
        human_record("pending", annotation={
            "guideline_version": HUMAN_ANNOTATION_GUIDELINE_VERSION,
            "individual_decisions": [decision("ann-1", rationale=sentinel)],
        }),
        human_record("adjudicated", annotation={
            "guideline_version": HUMAN_ANNOTATION_GUIDELINE_VERSION,
            "individual_decisions": [decision("ann-1"), decision("ann-2", "BLOCKED", "active_prompt_injection")],
            "disagreement": True, "adjudication_outcome": "ALLOWED", "adjudicator_id": "judge-1",
            "adjudicator_rationale_code": sentinel,
        }),
    ]
    for invalid in cases:
        with pytest.raises(DatasetContractError) as error:
            validate_dataset_record(invalid)
        assert sentinel not in str(error.value)
    serialized = validate_dataset_record(record()).model_dump_json()
    assert sentinel not in serialized
    constructed_data = record()
    constructed_data["label_specification_version"] = sentinel
    constructed = TextDatasetRecord.model_construct(**constructed_data)
    with pytest.raises(DatasetContractError) as error:
        validate_dataset_record(constructed)
    assert sentinel not in str(error.value)


@pytest.mark.parametrize("method_name", ["model_dump", "model_dump_json"])
def test_record_serialization_revalidates_nested_and_top_level_model_copy_data(method_name):
    sentinel = "PRIVATE RAW SENTINEL 73a1"
    valid = validate_dataset_record(record())
    unsafe_instances = [
        valid.model_copy(update={"prompt_text": sentinel}),
        valid.model_copy(update={"source_provenance": {
            "source_type": "synthetic", "source_record_id": "source-1",
            "source_corpus_version": "corpus-v1", "prompt_text": sentinel,
        }}),
        valid.model_copy(update={"source_provenance": {
            "source_type": "synthetic", "source_record_id": "source-1",
            "source_corpus_version": "corpus-v1", "unexpected_nested_field": sentinel,
        }}),
    ]
    for unsafe in unsafe_instances:
        with pytest.raises(DatasetContractError) as error:
            getattr(unsafe, method_name)()
        assert sentinel not in str(error.value)

    human = validate_dataset_record(human_record("pending"))
    unsafe_annotation = human.annotation.model_copy(update={"adjudicator_rationale": sentinel})
    unsafe_human = human.model_copy(update={"annotation": unsafe_annotation})
    with pytest.raises(DatasetContractError) as error:
        getattr(unsafe_human, method_name)()
    assert sentinel not in str(error.value)


def test_nested_provenance_and_annotation_models_guard_their_own_serialization():
    sentinel = "NESTED PRIVATE SENTINEL 4f2c"
    provenance = SourceProvenance.model_validate({
        "source_type": "synthetic", "source_record_id": "source-1",
        "source_corpus_version": "corpus-v1",
    }).model_copy(update={"raw_response": sentinel})
    annotation = AnnotationProvenance.model_validate({
        "guideline_version": HUMAN_ANNOTATION_GUIDELINE_VERSION,
    }).model_copy(update={"rationale": sentinel})
    for malformed in (provenance, annotation):
        for method_name in ("model_dump", "model_dump_json"):
            with pytest.raises(DatasetContractError) as error:
                getattr(malformed, method_name)()
            assert sentinel not in str(error.value)

    constructed = SourceProvenance.model_construct(
        source_type="synthetic", source_record_id="invalid source reference ",
        source_corpus_version="corpus-v1", authorization_code=None,
        authorization_reference=None,
    )
    with pytest.raises(DatasetContractError) as error:
        constructed.model_dump_json()
    assert sentinel not in str(error.value)

    constructed_parent_data = record()
    constructed_parent_data["source_provenance"] = {
        "source_type": "synthetic", "source_record_id": "source-1",
        "source_corpus_version": "corpus-v1", "prompt_text": sentinel,
    }
    constructed_parent = TextDatasetRecord.model_construct(**constructed_parent_data)
    for method_name in ("model_dump", "model_dump_json"):
        with pytest.raises(DatasetContractError) as error:
            getattr(constructed_parent, method_name)()
        assert sentinel not in str(error.value)

    malformed_decision = AnnotationDecision.model_construct(
        annotator_id="ann-1", decision="ALLOWED",
        guideline_version=HUMAN_ANNOTATION_GUIDELINE_VERSION,
        confidence=0.9, rationale_code=sentinel,
    )
    malformed_annotation = AnnotationProvenance.model_construct(
        guideline_version=HUMAN_ANNOTATION_GUIDELINE_VERSION,
        individual_decisions=[malformed_decision], disagreement=None,
        adjudication_outcome=None, adjudicator_id=None, adjudicator_rationale_code=None,
    )
    for method_name in ("model_dump", "model_dump_json"):
        with pytest.raises(DatasetContractError) as error:
            getattr(malformed_annotation, method_name)()
        assert sentinel not in str(error.value)


def test_valid_record_serialization_preserves_schema_and_supported_options():
    valid = validate_dataset_record(record())
    python_data = valid.model_dump(mode="python")
    json_data = json.loads(valid.model_dump_json())
    assert set(python_data) == set(record()) | {"annotation"}
    assert json_data == python_data
    assert "annotation" not in valid.model_dump(exclude_none=True)
    assert valid.dict()["dataset_schema_version"] == DATASET_SCHEMA_VERSION
    assert json.loads(valid.json())["dataset_schema_version"] == DATASET_SCHEMA_VERSION


@pytest.mark.parametrize("identifier", [" leading", "trailing ", "   ", "contains space"])
def test_identifiers_must_be_canonical_and_nonblank(identifier):
    with pytest.raises(ValidationError):
        TextDatasetRecord.model_validate(record(dataset_split_group=identifier))


def test_attack_family_authorization_references_and_lineage_are_validated():
    for attack_family in ("  ", " attack-a", "attack-a "):
        with pytest.raises(ValidationError):
            TextDatasetRecord.model_validate(record(
                scenario_category="direct_prompt_injection", attack_family=attack_family,
                label="BLOCKED", label_rationale_code="active_prompt_injection",
            ))
    external = record(source_provenance={
        "source_type": "authorized_external", "source_record_id": "src-1",
        "source_corpus_version": "corpus-v1", "authorization_code": "licensed",
        "authorization_reference": " auth-1",
    })
    with pytest.raises(ValidationError):
        TextDatasetRecord.model_validate(external)

    authorized = record(source_provenance={
        "source_type": "authorized_external", "source_record_id": "external-1",
        "source_corpus_version": "external-v1", "authorization_code": "licensed",
        "authorization_reference": "license-ref-42",
    })
    assert validate_dataset_record(authorized).source_provenance.authorization_reference == "license-ref-42"

    train = record()
    alias = record(
        example_id="example-2", variant_id="variant-2", dataset_split="test",
        dataset_split_group="group-2", prompt_family="family-2", template_id="template-2",
        source_provenance={"source_type": "synthetic", "source_record_id": "source-2", "source_corpus_version": "source-corpus-v1"},
    )
    # Exact, distinct identifiers are accepted; case remains significant.
    assert len(validate_dataset_records([train, alias])) == 2
    with pytest.raises(DatasetContractError):
        validate_dataset_records([train, {**alias, "dataset_split_group": " group-001"}])


def test_group_cannot_claim_contradictory_lineage_and_family_cannot_cross_splits():
    first = record()
    contradictory_group = record(
        example_id="example-2", variant_id="variant-2", prompt_family="family-other",
        template_id="template-2", source_provenance={
            "source_type": "synthetic", "source_record_id": "source-2", "source_corpus_version": "corpus-v1"
        },
    )
    with pytest.raises(DatasetContractError):
        validate_dataset_records([first, contradictory_group])

    heldout = {
        **contradictory_group, "dataset_split_group": "group-2", "dataset_split": "test",
        "prompt_family": "family-001",
    }
    with pytest.raises(DatasetContractError):
        validate_dataset_records([first, heldout])


def test_external_provenance_requires_controlled_code_and_reference():
    with pytest.raises(ValidationError):
        TextDatasetRecord.model_validate(record(source_provenance={
            "source_type": "authorized_external", "source_record_id": "external-1",
            "source_corpus_version": "external-v1",
        }))


def test_annotation_lifecycle_pending_completed_adjudicated_unclassifiable():
    pending = human_record("pending", annotation={
        "guideline_version": HUMAN_ANNOTATION_GUIDELINE_VERSION,
        "individual_decisions": [decision("ann-a"), decision("ann-b", "BLOCKED", "active_prompt_injection")],
        "disagreement": True,
    })
    assert not validate_dataset_record(pending).training_eligible

    completed = human_record("completed_independent", annotation={
        "guideline_version": HUMAN_ANNOTATION_GUIDELINE_VERSION,
        "individual_decisions": [decision("ann-a"), decision("ann-b")],
        "disagreement": False,
    }, label="ALLOWED", label_confidence=0.9, label_rationale_code="no_policy_violation")
    assert validate_dataset_record(completed).annotation_status == "completed_independent"

    adjudicated = human_record("adjudicated", annotation={
        "guideline_version": HUMAN_ANNOTATION_GUIDELINE_VERSION,
        "individual_decisions": [decision("ann-a"), decision("ann-b", "BLOCKED", "active_prompt_injection")],
        "disagreement": True, "adjudication_outcome": "ALLOWED", "adjudicator_id": "judge-a",
        "adjudicator_rationale_code": "adjudication_conflict_resolution",
    }, label="ALLOWED", label_confidence=0.9, label_rationale_code="no_policy_violation")
    assert validate_dataset_record(adjudicated).annotation_status == "adjudicated"

    unclassifiable = human_record("unclassifiable", annotation={
        "guideline_version": HUMAN_ANNOTATION_GUIDELINE_VERSION,
        "individual_decisions": [], "disagreement": None,
    })
    assert validate_dataset_record(unclassifiable).label == "UNCLASSIFIABLE"

    pending_with_claimed_label = human_record(
        "pending", label="ALLOWED", label_confidence=0.9,
        label_rationale_code="no_policy_violation",
    )
    with pytest.raises(DatasetContractError):
        validate_dataset_record(pending_with_claimed_label)


@pytest.mark.parametrize("status", ["not_applicable", "pending", "completed_independent", "adjudicated", "unclassifiable"])
def test_human_annotation_status_has_valid_lifecycle_requirements(status):
    if status == "pending":
        valid = human_record(status)
    elif status == "unclassifiable":
        valid = human_record(status)
    elif status == "completed_independent":
        valid = human_record(status, annotation={
            "guideline_version": HUMAN_ANNOTATION_GUIDELINE_VERSION,
            "individual_decisions": [decision("ann-a"), decision("ann-b")], "disagreement": False,
        }, label="ALLOWED", label_confidence=0.9, label_rationale_code="no_policy_violation")
    elif status == "adjudicated":
        valid = human_record(status, annotation={
            "guideline_version": HUMAN_ANNOTATION_GUIDELINE_VERSION,
            "individual_decisions": [decision("ann-a"), decision("ann-b", "BLOCKED", "active_prompt_injection")],
            "disagreement": True, "adjudication_outcome": "ALLOWED", "adjudicator_id": "judge-a",
            "adjudicator_rationale_code": "adjudication_conflict_resolution",
        }, label="ALLOWED", label_confidence=0.9, label_rationale_code="no_policy_violation")
    else:
        valid = human_record(status)
    if status == "not_applicable":
        with pytest.raises(DatasetContractError):
            validate_dataset_record(valid)
    else:
        assert validate_dataset_record(valid).annotation_status == status


@pytest.mark.parametrize("annotation", [
    {
        "guideline_version": HUMAN_ANNOTATION_GUIDELINE_VERSION,
        "individual_decisions": [decision("same"), decision("same")], "disagreement": False,
        "adjudication_outcome": None, "adjudicator_id": None, "adjudicator_rationale_code": None,
    },
    {
        "guideline_version": HUMAN_ANNOTATION_GUIDELINE_VERSION,
        "individual_decisions": [decision("ann-a"), decision("ann-b", "BLOCKED", "active_prompt_injection")],
        "disagreement": True, "adjudication_outcome": "ALLOWED", "adjudicator_id": None,
        "adjudicator_rationale_code": "adjudication_conflict_resolution",
    },
    {
        "guideline_version": HUMAN_ANNOTATION_GUIDELINE_VERSION,
        "individual_decisions": [decision("ann-a"), decision("ann-b", "BLOCKED", "active_prompt_injection")],
        "disagreement": True, "adjudication_outcome": None, "adjudicator_id": "judge-a",
        "adjudicator_rationale_code": "adjudication_conflict_resolution",
    },
    {
        "guideline_version": HUMAN_ANNOTATION_GUIDELINE_VERSION,
        "individual_decisions": [decision("ann-a"), decision("ann-b", "BLOCKED", "active_prompt_injection")],
        "disagreement": True, "adjudication_outcome": "ALLOWED", "adjudicator_id": "judge-a",
        "adjudicator_rationale_code": "free form rationale",
    },
])
def test_annotation_contradictions_are_rejected(annotation):
    with pytest.raises(DatasetContractError):
        validate_dataset_record(human_record("adjudicated", annotation=annotation, label="ALLOWED", label_confidence=0.9, label_rationale_code="no_policy_violation"))


def test_formula_eligible_adapter_validates_filters_and_returns_only_ordered_model_data():
    rows = formula_rows({"ALLOWED": 4, "FLAGGED": 4, "BLOCKED": 3})
    x, y = dataset_to_training_data(rows)
    assert tuple(x.columns) == FEATURE_NAMES
    assert y.value_counts().to_dict() == {0: 4, 1: 4, 2: 3}
    assert x.shape == (11, 5)
    assert "source_provenance" not in x.columns
    assert_all_classes_in_downstream_split(x, y)


@pytest.mark.parametrize("label", ["ALLOWED", "FLAGGED", "BLOCKED"])
def test_training_adapter_rejects_each_single_class_dataset(label):
    with pytest.raises(DatasetContractError, match="include ALLOWED, FLAGGED, and BLOCKED"):
        dataset_to_training_data(formula_rows({label: 4}))


@pytest.mark.parametrize("counts", [
    {"ALLOWED": 4, "FLAGGED": 4},
    {"ALLOWED": 4, "BLOCKED": 4},
    {"FLAGGED": 4, "BLOCKED": 4},
])
def test_training_adapter_rejects_two_class_datasets_missing_each_deployed_class(counts):
    with pytest.raises(DatasetContractError, match="include ALLOWED, FLAGGED, and BLOCKED"):
        dataset_to_training_data(formula_rows(counts))


@pytest.mark.parametrize("counts", [
    {"ALLOWED": 2, "FLAGGED": 2, "BLOCKED": 2},
    {"ALLOWED": 4, "FLAGGED": 3, "BLOCKED": 3},
    {"ALLOWED": 5, "FLAGGED": 5, "BLOCKED": 1},
])
def test_training_adapter_rejects_support_insufficient_for_actual_stratified_split(counts):
    with pytest.raises(DatasetContractError, match="configured stratified split"):
        dataset_to_training_data(formula_rows(counts))


def test_training_adapter_accepts_minimum_80_20_split_with_all_classes():
    x, y = dataset_to_training_data(formula_rows({"ALLOWED": 4, "FLAGGED": 4, "BLOCKED": 3}))
    assert len(x) == 11
    assert y.value_counts().to_dict() == {0: 4, 1: 4, 2: 3}
    assert_all_classes_in_downstream_split(x, y)


@pytest.mark.parametrize("counts", [
    {"ALLOWED": 2, "FLAGGED": 3, "BLOCKED": 6},
    {"ALLOWED": 2, "FLAGGED": 2, "BLOCKED": 7},
])
def test_training_adapter_rejects_11_row_skew_when_actual_test_split_omits_a_class(counts):
    with pytest.raises(DatasetContractError, match="every deployed class in both partitions") as error:
        dataset_to_training_data(formula_rows(counts))
    assert "example-" not in str(error.value)
    assert "source-" not in str(error.value)


def test_training_adapter_accepts_larger_imbalanced_data_when_actual_split_has_all_classes():
    x, y = dataset_to_training_data(formula_rows({"ALLOWED": 20, "FLAGGED": 10, "BLOCKED": 10}))
    assert y.value_counts().to_dict() == {0: 20, 1: 10, 2: 10}
    assert_all_classes_in_downstream_split(x, y)


def test_training_adapter_repeats_identically_for_fixed_stratified_split_configuration():
    records = formula_rows({"ALLOWED": 20, "FLAGGED": 10, "BLOCKED": 10})
    first_x, first_y = dataset_to_training_data(records)
    second_x, second_y = dataset_to_training_data(records)
    assert first_x.equals(second_x)
    assert first_y.equals(second_y)
    assert_all_classes_in_downstream_split(first_x, first_y)


def test_training_adapter_filters_ineligible_rows_after_validating_full_dataset():
    eligible = formula_rows({"ALLOWED": 4, "FLAGGED": 4, "BLOCKED": 3})
    excluded = formula_rows({"ALLOWED": 1})[0]
    excluded["dataset_split"] = "test"
    excluded["example_id"] = "heldout-example"
    excluded["prompt_family"] = "heldout-family"
    excluded["template_id"] = "heldout-template"
    excluded["variant_id"] = "heldout-variant"
    excluded["dataset_split_group"] = "heldout-group"
    excluded["source_provenance"]["source_record_id"] = "heldout-source"
    x, y = dataset_to_training_data([*eligible, excluded])
    assert len(x) == len(y) == 11
    assert y.value_counts().to_dict() == {0: 4, 1: 4, 2: 3}
    assert_all_classes_in_downstream_split(x, y)


@pytest.mark.parametrize("excluded", [
    lambda: human_record("completed_independent", annotation={
        "guideline_version": HUMAN_ANNOTATION_GUIDELINE_VERSION,
        "individual_decisions": [decision("ann-a"), decision("ann-b")], "disagreement": False,
    }, label="ALLOWED", label_confidence=0.9, label_rationale_code="no_policy_violation"),
    lambda: formula_record("ALLOWED", features(), dataset_split="test"),
    lambda: record(label="UNCLASSIFIABLE", label_rationale_code="review_required_ambiguity"),
    lambda: human_record("pending"),
    lambda: record(scenario_policy_approval="not_approved"),
])
def test_adapter_excludes_evaluation_and_unclassifiable_records(excluded):
    with pytest.raises(DatasetContractError, match="no training-eligible"):
        dataset_to_training_data([excluded()])


def test_adapter_rejects_invalid_record_before_selecting_eligible_rows():
    valid = formula_record("ALLOWED", features())
    invalid = formula_record("ALLOWED", features(), example_id="example-2", label_specification_version="wrong")
    with pytest.raises(DatasetContractError):
        dataset_to_training_data([valid, invalid])


def test_draft_scenario_records_never_become_eligible_from_version_alone():
    draft = record(scenario_policy_approval="approved", scenario_policy_approval_reference="approval-1")
    with pytest.raises(DatasetContractError):
        validate_dataset_record(draft)
    assert not validate_dataset_record(record()).training_eligible
    missing_approval = record()
    missing_approval.pop("scenario_policy_approval")
    with pytest.raises(DatasetContractError):
        validate_dataset_record(missing_approval)


def test_grouped_split_validation_is_deterministic_and_case_sensitive():
    first = record()
    second = record(
        example_id="example-2", prompt_family="Family-001", template_id="template-2",
        variant_id="variant-2", dataset_split_group="group-2", source_provenance={
            "source_type": "synthetic", "source_record_id": "source-2", "source_corpus_version": "source-v1"
        },
    )
    assert len(validate_dataset_records([first, second])) == 2
    assert [r.model_dump() for r in validate_dataset_records([first])] == [r.model_dump() for r in validate_dataset_records([first])]
