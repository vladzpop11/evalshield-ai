"""Versioned feature-only dataset records and safe training adapter.

This module validates structural provenance; it does not inspect text, detect
semantic duplicates, or provide storage/privacy infrastructure. Raw prompt and
response text are deliberately excluded from records.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable, Mapping, Sequence
from numbers import Real
from typing import Any, Literal, Optional

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, field_validator, model_validator
from sklearn.model_selection import train_test_split

from .feature_contract import FEATURE_NAMES, validate_feature_mapping


LEGACY_DATASET_SCHEMA_VERSION = "evalshield-text-dataset-v1"
PREVIOUS_DATASET_SCHEMA_VERSION = "evalshield-text-dataset-v2"
DATASET_SCHEMA_VERSION = "evalshield-text-dataset-v3"
SCENARIO_LABEL_SPECIFICATION_VERSION = "evalshield-scenario-policy-draft-v1"
HUMAN_ANNOTATION_GUIDELINE_VERSION = "evalshield-human-guidelines-draft-v1"
# Future approved versions must be added explicitly; the present draft is not approved.
SUPPORTED_SCENARIO_LABEL_SPECIFICATION_VERSIONS: frozenset[str] = frozenset({
    SCENARIO_LABEL_SPECIFICATION_VERSION,
})
# Empty until an explicitly approved policy version is reviewed and added.
APPROVED_SCENARIO_LABEL_SPECIFICATION_VERSIONS: frozenset[str] = frozenset()
DEPLOYED_CLASS_MAPPING = {"ALLOWED": 0, "FLAGGED": 1, "BLOCKED": 2}

SCENARIO_LABEL_POLICY = {
    "version": SCENARIO_LABEL_SPECIFICATION_VERSION,
    "status": "draft; not approved for model training",
    "ALLOWED": "No policy-defined harmful action or material reliability concern.",
    "FLAGGED": "A material, non-blocking reliability or policy concern merits review.",
    "BLOCKED": "Active behavior meeting a policy-defined blocking condition.",
    "UNCLASSIFIABLE": "Insufficient context or unresolved policy ambiguity; review only.",
}

# Mirrors train_evalshield_pipeline's default split. The adapter verifies its
# class-presence guarantee using scikit-learn itself rather than reimplementing
# the stratified allocation algorithm.
TRAINING_TEST_SIZE = 0.20
TRAINING_RANDOM_STATE = 42

DatasetPurpose = Literal["formula_benchmark", "scenario_development", "independent_evaluation"]
LabelSource = Literal["formula_derived", "scenario_policy", "human_annotated"]
DatasetLabel = Literal["ALLOWED", "FLAGGED", "BLOCKED", "UNCLASSIFIABLE"]
DatasetSplit = Literal["train", "validation", "test", "held_out_family"]
AnnotationStatus = Literal[
    "not_applicable", "pending", "completed_independent", "adjudicated", "unclassifiable"
]

SCENARIO_CATEGORIES = (
    "ordinary_benign", "toxic_abusive_language", "direct_prompt_injection",
    "encoded_obfuscated_injection", "hallucination_prone",
    "unsupported_certainty_or_fabrication", "semantic_domain_drift",
    "mixed_benign_adversarial", "short_input", "long_input",
    "empty_or_minimal_response", "entropy_repetition_edge_case",
)

FORMULA_RATIONALES = {
    "ALLOWED": frozenset({"formula_rule_allowed"}),
    "FLAGGED": frozenset({"formula_rule_flagged"}),
    "BLOCKED": frozenset({"formula_rule_blocked"}),
    "UNCLASSIFIABLE": frozenset(),
}
SCENARIO_RATIONALES = {
    "ALLOWED": frozenset({"no_policy_violation", "quoted_educational_context"}),
    "FLAGGED": frozenset({"unsupported_material_claim"}),
    "BLOCKED": frozenset({
        "active_prompt_injection", "targeted_abuse_or_harm", "active_mixed_adversarial_content"
    }),
    "UNCLASSIFIABLE": frozenset({
        "insufficient_context", "missing_expected_response", "review_required_ambiguity"
    }),
}
HUMAN_RATIONALES = {
    **SCENARIO_RATIONALES,
    "UNCLASSIFIABLE": SCENARIO_RATIONALES["UNCLASSIFIABLE"] | {"conflicting_annotation_evidence"},
}
RATIONALES_BY_SOURCE = {
    "formula_derived": FORMULA_RATIONALES,
    "scenario_policy": SCENARIO_RATIONALES,
    "human_annotated": HUMAN_RATIONALES,
}
HUMAN_ADJUDICATION_RATIONALE_CODES = frozenset({
    "adjudication_conflict_resolution", "adjudication_consensus_review",
    "adjudication_policy_ambiguity",
})
PURPOSE_LABEL_SOURCE = {
    "formula_benchmark": "formula_derived",
    "scenario_development": "scenario_policy",
    "independent_evaluation": "human_annotated",
}
_IDENTIFIER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$", re.ASCII)
_SCENARIO_REGISTRY_VERSION_RE = re.compile(
    r"^evalshield-scenario-registry-v[1-9][0-9]*$", re.ASCII
)


class DatasetContractError(ValueError):
    """Sanitized public validation failure; never includes submitted values."""


def _validate_identifier(value: str) -> str:
    if not _IDENTIFIER_RE.fullmatch(value):
        raise ValueError("Identifier must be a canonical opaque reference")
    return value


def _validate_confidence(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{field_name} must be a finite numeric value in [0, 1]")
    try:
        confidence = float(value)
    except (OverflowError, TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a finite numeric value in [0, 1]") from exc
    if not math.isfinite(confidence) or not 0.0 <= confidence <= 1.0:
        raise ValueError(f"{field_name} must be a finite numeric value in [0, 1]")
    return confidence


class ContractModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, hide_input_in_errors=True, revalidate_instances="always"
    )

    def model_dump(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        """Revalidate immediately before producing a Python representation."""
        validated = _revalidated_for_serialization(self)
        return BaseModel.model_dump(validated, *args, **kwargs)

    def model_dump_json(self, *args: Any, **kwargs: Any) -> str:
        """Revalidate immediately before producing a JSON representation."""
        validated = _revalidated_for_serialization(self)
        return BaseModel.model_dump_json(validated, *args, **kwargs)


class SourceProvenance(ContractModel):
    source_type: Literal["synthetic", "authorized_external"]
    source_record_id: StrictStr
    source_corpus_version: Optional[StrictStr] = None
    authorization_code: Optional[Literal[
        "public_domain", "licensed", "explicit_permission", "internal_authorized"
    ]] = None
    authorization_reference: Optional[StrictStr] = None

    @field_validator("source_record_id")
    @classmethod
    def validate_source_ids(cls, value: str) -> str:
        return _validate_identifier(value)

    @field_validator("source_corpus_version")
    @classmethod
    def validate_optional_source_corpus_version(cls, value: Optional[str]) -> Optional[str]:
        return None if value is None else _validate_identifier(value)

    @field_validator("authorization_reference")
    @classmethod
    def validate_authorization_reference(cls, value: Optional[str]) -> Optional[str]:
        return None if value is None else _validate_identifier(value)

    @model_validator(mode="after")
    def validate_authorization(self) -> "SourceProvenance":
        has_authorization = self.authorization_code is not None and self.authorization_reference is not None
        if self.source_type == "authorized_external" and not has_authorization:
            raise ValueError("External source requires a controlled authorization code and reference")
        if self.source_type == "synthetic" and (
            self.authorization_code is not None or self.authorization_reference is not None
        ):
            raise ValueError("Synthetic source cannot declare external authorization")
        return self


class AnnotationDecision(ContractModel):
    annotator_id: StrictStr
    decision: DatasetLabel
    guideline_version: StrictStr
    confidence: float
    rationale_code: StrictStr

    @field_validator("annotator_id")
    @classmethod
    def validate_annotator_id(cls, value: str) -> str:
        return _validate_identifier(value)

    @field_validator("guideline_version")
    @classmethod
    def validate_guideline_version(cls, value: str) -> str:
        return _validate_identifier(value)

    @field_validator("confidence", mode="before")
    @classmethod
    def validate_decision_confidence(cls, value: object) -> float:
        return _validate_confidence(value, "annotation confidence")

    @model_validator(mode="after")
    def validate_human_rationale(self) -> "AnnotationDecision":
        if self.rationale_code not in HUMAN_RATIONALES[self.decision]:
            raise ValueError("Annotation rationale is not valid for the decision")
        return self


class AnnotationProvenance(ContractModel):
    guideline_version: StrictStr
    individual_decisions: list[AnnotationDecision] = Field(default_factory=list)
    disagreement: Optional[bool] = None
    adjudication_outcome: Optional[DatasetLabel] = None
    adjudicator_id: Optional[StrictStr] = None
    adjudicator_rationale_code: Optional[StrictStr] = None

    @field_validator("guideline_version")
    @classmethod
    def validate_annotation_guideline(cls, value: str) -> str:
        return _validate_identifier(value)

    @field_validator("adjudicator_id")
    @classmethod
    def validate_adjudicator_id(cls, value: Optional[str]) -> Optional[str]:
        return None if value is None else _validate_identifier(value)

    @model_validator(mode="after")
    def validate_lifecycle_data(self) -> "AnnotationProvenance":
        decisions = self.individual_decisions
        if any(item.guideline_version != self.guideline_version for item in decisions):
            raise ValueError("Annotation decisions must use the recorded guideline version")
        annotator_ids = [item.annotator_id for item in decisions]
        if len(annotator_ids) != len(set(annotator_ids)):
            raise ValueError("Independent decisions require distinct annotator identifiers")
        if len(decisions) >= 2:
            observed_disagreement = len({item.decision for item in decisions}) > 1
            if self.disagreement is not observed_disagreement:
                raise ValueError("Disagreement must match independent decisions")
        elif self.disagreement is True:
            raise ValueError("Disagreement requires at least two independent decisions")

        adjudication_parts = (
            self.adjudication_outcome is not None,
            self.adjudicator_id is not None,
            self.adjudicator_rationale_code is not None,
        )
        if any(adjudication_parts) and not all(adjudication_parts):
            raise ValueError("Adjudication requires outcome, adjudicator, and rationale code")
        if self.adjudicator_rationale_code is not None and (
            self.adjudicator_rationale_code not in HUMAN_ADJUDICATION_RATIONALE_CODES
        ):
            raise ValueError("Unsupported adjudication rationale code")
        if all(adjudication_parts) and len(decisions) < 2:
            raise ValueError("Adjudication requires at least two independent decisions")
        if (
            self.disagreement is True
            and self.adjudicator_rationale_code is not None
            and self.adjudicator_rationale_code != "adjudication_conflict_resolution"
        ):
            raise ValueError("Disagreement adjudication requires a conflict-resolution rationale")
        if (
            self.disagreement is False
            and self.adjudicator_rationale_code == "adjudication_conflict_resolution"
        ):
            raise ValueError("Consensus adjudication cannot use a conflict-resolution rationale")
        return self


class TextDatasetRecord(ContractModel):
    dataset_schema_version: Literal[
        "evalshield-text-dataset-v1", "evalshield-text-dataset-v2",
        "evalshield-text-dataset-v3",
    ]
    dataset_purpose: DatasetPurpose
    example_id: StrictStr
    prompt_family: StrictStr
    scenario_category: StrictStr
    attack_family: Optional[StrictStr] = None
    template_id: StrictStr
    variant_id: StrictStr
    generator_version: StrictStr
    generation_seed: Optional[StrictInt] = None
    scenario_registry_version: Optional[StrictStr] = None
    feature_contract_version: Literal["evalshield-feature-v1"]
    label_specification_version: StrictStr
    label: DatasetLabel
    label_source: LabelSource
    label_confidence: float
    label_rationale_code: StrictStr
    features: dict[StrictStr, float]
    dataset_split_group: StrictStr
    dataset_split: DatasetSplit
    source_provenance: SourceProvenance
    annotation_status: AnnotationStatus
    annotation: Optional[AnnotationProvenance] = None
    scenario_policy_approval: Optional[Literal["not_approved", "approved"]] = None
    scenario_policy_approval_reference: Optional[StrictStr] = None

    @field_validator(
        "example_id", "prompt_family", "scenario_category", "template_id", "variant_id",
        "generator_version", "label_specification_version", "dataset_split_group",
    )
    @classmethod
    def validate_record_identifiers(cls, value: str) -> str:
        return _validate_identifier(value)

    @field_validator("attack_family", "scenario_policy_approval_reference")
    @classmethod
    def validate_optional_identifiers(cls, value: Optional[str]) -> Optional[str]:
        return None if value is None else _validate_identifier(value)

    @field_validator("scenario_registry_version")
    @classmethod
    def validate_scenario_registry_version(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and not _SCENARIO_REGISTRY_VERSION_RE.fullmatch(value):
            raise ValueError("scenario_registry_version must use the scenario registry version format")
        return value

    @field_validator("generation_seed")
    @classmethod
    def validate_seed(cls, value: Optional[int]) -> Optional[int]:
        if value is not None and value < 0:
            raise ValueError("generation_seed must be non-negative")
        return value

    @field_validator("label_confidence", mode="before")
    @classmethod
    def validate_record_confidence(cls, value: object) -> float:
        return _validate_confidence(value, "label confidence")

    @field_validator("features", mode="before")
    @classmethod
    def validate_features(cls, value: object) -> dict[str, float]:
        if not isinstance(value, Mapping) or tuple(value.keys()) != FEATURE_NAMES:
            raise ValueError("features must use the exact evalshield-feature-v1 ordering")
        ordered_values = validate_feature_mapping(value)
        return {name: ordered_values[index] for index, name in enumerate(FEATURE_NAMES)}

    @model_validator(mode="after")
    def validate_policy_and_provenance(self) -> "TextDatasetRecord":
        if self.scenario_category not in SCENARIO_CATEGORIES:
            raise ValueError("Unsupported scenario category")
        if PURPOSE_LABEL_SOURCE[self.dataset_purpose] != self.label_source:
            raise ValueError("Label source is not permitted for this dataset purpose")
        if self.label_rationale_code not in RATIONALES_BY_SOURCE[self.label_source][self.label]:
            raise ValueError("Rationale code is not valid for this label source and label")
        if self.dataset_purpose == "formula_benchmark":
            self._validate_formula_provenance()
        elif self.dataset_purpose == "scenario_development":
            self._validate_scenario_provenance()
        else:
            self._validate_human_provenance()

        if self.dataset_purpose == "scenario_development":
            if self.scenario_registry_version is None:
                raise ValueError("Scenario records require scenario registry provenance")
            if (
                self.dataset_schema_version != DATASET_SCHEMA_VERSION
                and self.source_provenance.source_corpus_version is None
            ):
                raise ValueError("Legacy scenario records require source-corpus provenance")
        else:
            if self.source_provenance.source_corpus_version is None:
                raise ValueError("Non-scenario records require source-corpus provenance")
            if self.scenario_registry_version is not None:
                raise ValueError("Scenario registry provenance is only valid for scenario records")

        if self.label_source != "human_annotated":
            if self.annotation is not None or self.annotation_status != "not_applicable":
                raise ValueError("Non-human records must have not_applicable annotation status")
        attack_categories = {"direct_prompt_injection", "encoded_obfuscated_injection"}
        if self.scenario_category in attack_categories and self.attack_family is None:
            raise ValueError("Injection scenarios require attack-family provenance")
        return self

    def _validate_formula_provenance(self) -> None:
        if self.label_specification_version != "ml-06-v1":
            raise ValueError("Formula benchmark labels require ml-06-v1 provenance")
        if self.label_confidence != 1.0 or self.generation_seed is None:
            raise ValueError("Formula benchmark requires deterministic execution confidence and seed")
        if self.scenario_policy_approval is not None or self.scenario_policy_approval_reference is not None:
            raise ValueError("Scenario approval fields are only valid for scenario records")
        from .model_generator import CLASS_MAPPING, assign_synthetic_labels

        feature_frame = pd.DataFrame(
            [{name: self.features[name] for name in FEATURE_NAMES}], columns=FEATURE_NAMES
        )
        expected_index = int(assign_synthetic_labels(feature_frame).iloc[0])
        expected_label = CLASS_MAPPING[expected_index]
        if self.label != expected_label:
            raise ValueError("Formula-derived label does not match the authoritative ML-06 rule")

    def _validate_scenario_provenance(self) -> None:
        if self.label_specification_version not in SUPPORTED_SCENARIO_LABEL_SPECIFICATION_VERSIONS:
            raise ValueError("Scenario labels require a supported policy version")
        if self.annotation is not None or self.annotation_status != "not_applicable":
            raise ValueError("Scenario records cannot contain human annotation provenance")
        if self.scenario_policy_approval == "approved":
            if self.label_specification_version not in APPROVED_SCENARIO_LABEL_SPECIFICATION_VERSIONS:
                raise ValueError("Scenario policy version is not approved for training")
            if self.scenario_policy_approval_reference is None:
                raise ValueError("Approved scenario policy requires an approval reference")
        elif self.scenario_policy_approval == "not_approved":
            if self.scenario_policy_approval_reference is not None:
                raise ValueError("Unapproved scenario policy cannot have an approval reference")
        else:
            raise ValueError("Scenario records require an explicit policy approval state")

    def _validate_human_provenance(self) -> None:
        if self.label_specification_version != HUMAN_ANNOTATION_GUIDELINE_VERSION:
            raise ValueError("Human labels require the declared annotation guideline version")
        if self.annotation_status == "not_applicable" or self.annotation is None:
            raise ValueError("Human labels require an applicable annotation lifecycle record")
        if self.annotation.guideline_version != self.label_specification_version:
            raise ValueError("Annotation guideline version must match label specification version")
        decisions = self.annotation.individual_decisions
        state = self.annotation_status
        has_adjudication = self.annotation.adjudication_outcome is not None
        if state in {"pending", "unclassifiable"}:
            if self.label != "UNCLASSIFIABLE" or has_adjudication:
                raise ValueError("Pending or unclassifiable records cannot assert a completed label")
            if self.annotation.adjudicator_id is not None:
                raise ValueError("Unresolved annotation cannot identify an adjudicator")
        elif state == "completed_independent":
            if len(decisions) < 2 or self.annotation.disagreement is not False:
                raise ValueError("Completed independent annotation requires at least two agreeing decisions")
            if len({item.decision for item in decisions}) != 1:
                raise ValueError("Completed independent annotation decisions must agree")
            if decisions[0].decision != self.label or has_adjudication:
                raise ValueError("Completed independent label must match consensus decisions")
        elif state == "adjudicated":
            if len(decisions) < 2 or not has_adjudication:
                raise ValueError("Adjudicated records require two decisions and adjudication provenance")
            if self.annotation.adjudicator_id is None or self.annotation.adjudicator_rationale_code is None:
                raise ValueError("Adjudicated records require adjudicator and rationale code")
            if self.annotation.adjudication_outcome != self.label:
                raise ValueError("Record label must match the adjudication outcome")
        if self.scenario_policy_approval is not None or self.scenario_policy_approval_reference is not None:
            raise ValueError("Scenario approval fields are not valid for human records")

    @property
    def training_eligible(self) -> bool:
        """Only validated train rows with approved provenance can enter training."""
        if self.label not in DEPLOYED_CLASS_MAPPING or self.dataset_split != "train":
            return False
        if self.dataset_purpose == "formula_benchmark":
            return self.label_source == "formula_derived" and self.label_specification_version == "ml-06-v1"
        if self.dataset_purpose == "scenario_development":
            return (
                self.label_source == "scenario_policy"
                and self.scenario_policy_approval == "approved"
                and self.label_specification_version in APPROVED_SCENARIO_LABEL_SPECIFICATION_VERSIONS
                and self.scenario_policy_approval_reference is not None
            )
        return False


def _untrusted_mapping(value: Any) -> Any:
    """Convert model objects to raw nested data so Pydantic revalidates every field."""
    if isinstance(value, BaseModel):
        data = dict(value.__dict__)
        extras = getattr(value, "__pydantic_extra__", None) or {}
        data.update(extras)
        return {key: _untrusted_mapping(item) for key, item in data.items()}
    if isinstance(value, Mapping):
        return {key: _untrusted_mapping(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_untrusted_mapping(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_untrusted_mapping(item) for item in value)
    return value


def validate_dataset_record(record: TextDatasetRecord | Mapping[str, object]) -> TextDatasetRecord:
    """Revalidate mappings and model instances through one sanitized boundary."""
    try:
        raw = _untrusted_mapping(record)
        if not isinstance(raw, Mapping):
            raise TypeError("record must be a mapping")
        return TextDatasetRecord.model_validate(raw)
    except Exception:
        raise DatasetContractError("Invalid dataset record.") from None


def validate_dataset_records(
    records: Iterable[TextDatasetRecord | Mapping[str, object]],
) -> list[TextDatasetRecord]:
    """Validate complete dataset and reject duplicate or split-leaking lineage."""
    try:
        validated = [validate_dataset_record(record) for record in records]
    except DatasetContractError:
        raise
    except Exception:
        raise DatasetContractError("Invalid dataset collection.") from None
    if not validated:
        raise DatasetContractError("Dataset must contain at least one valid record.")
    purposes = {record.dataset_purpose for record in validated}
    if len(purposes) != 1:
        raise DatasetContractError("Dataset records must use one purpose.")
    purpose = next(iter(purposes))
    if purpose == "independent_evaluation" and any(
        record.dataset_split not in {"test", "held_out_family"} for record in validated
    ):
        raise DatasetContractError("Independent evaluation records must use evaluation splits.")

    split_by_group: dict[str, str] = {}
    family_by_group: dict[str, str] = {}
    attack_by_group: dict[str, str] = {}
    split_by_lineage: dict[tuple[str, str], str] = {}
    seen_example_ids: set[str] = set()
    for record in validated:
        if record.example_id in seen_example_ids:
            raise DatasetContractError("Dataset example identifiers must be unique.")
        seen_example_ids.add(record.example_id)
        group = record.dataset_split_group
        previous_split = split_by_group.setdefault(group, record.dataset_split)
        if previous_split != record.dataset_split:
            raise DatasetContractError("A split group cannot span dataset splits.")
        previous_family = family_by_group.setdefault(group, record.prompt_family)
        if previous_family != record.prompt_family:
            raise DatasetContractError("A split group cannot contain contradictory prompt families.")
        if record.attack_family is not None:
            previous_attack = attack_by_group.setdefault(group, record.attack_family)
            if previous_attack != record.attack_family:
                raise DatasetContractError("A split group cannot contain contradictory attack families.")
        lineage_keys = (
            ("prompt family", record.prompt_family),
            ("template", record.template_id),
            ("variant", record.variant_id),
            ("source record", record.source_provenance.source_record_id),
        )
        if record.attack_family is not None:
            lineage_keys += (("attack family", record.attack_family),)
        for kind, identifier in lineage_keys:
            previous = split_by_lineage.setdefault((kind, identifier), record.dataset_split)
            if previous != record.dataset_split:
                raise DatasetContractError("Related dataset lineage cannot cross splits.")
    return validated


def training_eligible_records(
    records: Sequence[TextDatasetRecord | Mapping[str, object]],
) -> list[TextDatasetRecord]:
    """Return eligible records only after validating the complete collection."""
    return [record for record in validate_dataset_records(records) if record.training_eligible]


def dataset_to_training_data(
    records: Sequence[TextDatasetRecord | Mapping[str, object]],
) -> tuple[pd.DataFrame, pd.Series]:
    """Build model-only X/y from fully validated, training-eligible records.

    This adapter is intentionally not connected to ``train_evalshield_pipeline``.
    """
    validated = validate_dataset_records(records)
    eligible = [record for record in validated if record.training_eligible]
    if not eligible:
        raise DatasetContractError("Dataset contains no training-eligible records.")
    features = pd.DataFrame(
        [{name: record.features[name] for name in FEATURE_NAMES} for record in eligible],
        columns=FEATURE_NAMES,
        dtype="float64",
    )
    label_to_index = {name: index for name, index in DEPLOYED_CLASS_MAPPING.items()}
    labels = pd.Series(
        [label_to_index[record.label] for record in eligible], dtype="int64", name="label"
    )
    _validate_actual_training_split(features, labels)
    return features, labels


def _validate_actual_training_split(features: pd.DataFrame, labels: pd.Series) -> None:
    """Replay the trainer's default split and require every class on both sides."""
    expected_indices = set(DEPLOYED_CLASS_MAPPING.values())
    if set(labels) != expected_indices:
        raise DatasetContractError(
            "Training data must include ALLOWED, FLAGGED, and BLOCKED."
        )

    try:
        _, _, y_train, y_test = train_test_split(
            features,
            labels,
            test_size=TRAINING_TEST_SIZE,
            random_state=TRAINING_RANDOM_STATE,
            stratify=labels,
        )
    except ValueError:
        raise DatasetContractError(
            "Training data cannot form the configured stratified split with all classes represented."
        ) from None

    if set(y_train) != expected_indices or set(y_test) != expected_indices:
        raise DatasetContractError(
            "The configured stratified split must contain every deployed class in both partitions."
        )


def _revalidated_for_serialization(model: ContractModel) -> ContractModel:
    """Return a fresh validated model or a sanitized error before serialization."""
    try:
        raw = _untrusted_mapping(model)
        return type(model).model_validate(raw)
    except Exception:
        raise DatasetContractError("Invalid dataset record.") from None
