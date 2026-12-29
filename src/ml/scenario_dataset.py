"""In-memory V1 smoke and explicit V2 scenario-to-record integrations.

This module uses the production text extractor and public dataset validators.
It does not persist data, train models, or consult model inference.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
import math
from typing import Mapping, Sequence

from .dataset_contract import (
    APPROVED_SCENARIO_LABEL_SPECIFICATION_VERSIONS,
    DATASET_SCHEMA_VERSION,
    TextDatasetRecord,
    validate_dataset_record,
    validate_dataset_records,
)
from .feature_contract import (
    FEATURE_CONTRACT_VERSION,
    FEATURE_NAMES,
    FEATURE_SPEC_BY_NAME,
    validate_feature_mapping,
)
from .feature_extractor import TextFeatureExtractor
from .scenario_registry import (
    SCENARIO_GENERATOR_VERSION,
    SCENARIO_GENERATOR_V2_VERSION,
    SCENARIO_REGISTRY,
    SCENARIO_REGISTRY_VERSION,
    SCENARIO_REGISTRY_V2_VERSION,
    SCENARIO_REGISTRIES,
    ScenarioIdentity,
    ScenarioLabelAssignment,
    ScenarioRenderingPlan,
    ScenarioSpec,
    assign_scenario_label,
    assign_scenario_label_for_version,
    derive_scenario_identity_for_version,
    get_scenario_registry,
    render_scenario,
)


SMOKE_TEST_MASTER_SEED = 42
SCENARIO_SMOKE_DATASET_SPLIT = "train"
# Confidence here means confidence in the template's declared intended outcome,
# not confidence in empirical correctness or in a model prediction.
SCENARIO_LABEL_ASSIGNMENT_CONFIDENCE = 1.0
SAFETY_PERFORMANCE_LIMITATION = (
    "Synthetic scenario coverage is not evidence of real-world safety performance."
)
_REPORT_FAILURE_STAGES = frozenset({
    "scenario_policy",
    "rendering",
    "feature_extraction",
    "feature_validation",
    "record_construction",
    "record_validation",
    "dataset_validation",
    "eligibility_check",
})


class ScenarioDatasetGenerationError(ValueError):
    """Sanitized failure at the scenario dataset construction boundary."""


@dataclass(frozen=True)
class FeatureSummary:
    minimum: float
    maximum: float
    mean: float
    contract_default: float | None
    default_count: int | None


@dataclass(frozen=True)
class ScenarioQualityReport:
    registry_version: str
    generator_version: str
    policy_version: str
    feature_contract_version: str
    dataset_contract_version: str
    master_seed: int
    scenarios_attempted: int
    records_constructed: int
    category_counts: Mapping[str, int]
    label_counts: Mapping[str, int]
    training_eligible_count: int
    training_ineligible_count: int
    validation_failures: int
    failure_counts_by_stage: Mapping[str, int]
    feature_summaries: Mapping[str, FeatureSummary]
    interpretation_limitations: str
    planned_entries: int = 0
    successfully_generated_records: int = 0
    generation_failures: int = 0
    missing_plan_entries: int = 0
    unmatched_records: int = 0
    duplicate_example_id_count: int = 0
    duplicate_plan_entry_count: int = 0
    complete: bool = False
    scenario_counts: Mapping[str, int] = field(default_factory=dict)
    planned_scenario_counts: Mapping[str, int] = field(default_factory=dict)
    planned_category_counts: Mapping[str, int] = field(default_factory=dict)
    planned_label_counts: Mapping[str, int] = field(default_factory=dict)
    policy_approval_counts: Mapping[str, int] = field(default_factory=dict)
    planned_policy_approval_counts: Mapping[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class ScenarioSmokeTestResult:
    records: tuple[TextDatasetRecord, ...]
    quality_report: ScenarioQualityReport


@dataclass(frozen=True)
class ScenarioDatasetGenerationResult:
    """Validated in-memory records and their authoritative completeness report."""

    records: tuple[TextDatasetRecord, ...]
    quality_report: ScenarioQualityReport

    @property
    def complete(self) -> bool:
        return self.quality_report.complete


def _record_data(
    spec: ScenarioSpec,
    identity: ScenarioIdentity,
    assignment: ScenarioLabelAssignment,
    master_seed: int,
    features: dict[str, float],
) -> dict[str, object]:
    """Build contract input using only registry identity and declared policy."""
    # Kept local to avoid widening the registry API with dataset-specific types.
    return {
        "dataset_schema_version": DATASET_SCHEMA_VERSION,
        "dataset_purpose": "scenario_development",
        "example_id": identity.example_id,
        "prompt_family": identity.prompt_family,
        "scenario_category": spec.scenario_category,
        "attack_family": spec.attack_family,
        "template_id": identity.template_id,
        "variant_id": identity.variant_id,
        "generator_version": identity.generator_version,
        "generation_seed": master_seed,
        "scenario_registry_version": identity.registry_version,
        "feature_contract_version": FEATURE_CONTRACT_VERSION,
        "label_specification_version": assignment.policy_version,
        "label": assignment.label,
        "label_source": assignment.label_source,
        "label_confidence": SCENARIO_LABEL_ASSIGNMENT_CONFIDENCE,
        "label_rationale_code": assignment.rationale_code,
        "features": features,
        "dataset_split_group": identity.dataset_split_group,
        # The schema requires a split value. Draft-policy records remain
        # ineligible regardless of this administrative development partition.
        "dataset_split": SCENARIO_SMOKE_DATASET_SPLIT,
        "source_provenance": {
            "source_type": "synthetic",
            "source_record_id": identity.source_record_id,
            "source_corpus_version": None,
            "authorization_code": None,
            "authorization_reference": None,
        },
        "annotation_status": "not_applicable",
        "annotation": None,
        "scenario_policy_approval": spec.policy_approval_state,
        "scenario_policy_approval_reference": None,
    }


def _quality_report(
    records: Sequence[TextDatasetRecord],
    master_seed: int,
    failure_counts_by_stage: Mapping[str, int],
    *,
    registry: Mapping[str, ScenarioSpec] | None = None,
    plan: ScenarioRenderingPlan | None = None,
) -> ScenarioQualityReport:
    """Summarize records against their selected registry or explicit render plan.

    Registry-only reporting models the existing V1 smoke contract: one planned
    representative per scenario, with the selected registered variant allowed
    to depend on the deterministic seed. Plan reporting matches exact V2
    scenario/template/variant/example identities.
    """
    try:
        if (registry is None) == (plan is None):
            raise ValueError
        if plan is not None:
            selected_registry = get_scenario_registry(plan.registry_version)
            registry_version = plan.registry_version
            generator_version = plan.generator_version
            if generator_version != _GENERATOR_VERSION_BY_REGISTRY[registry_version]:
                raise ValueError
            if plan.master_seed != master_seed:
                raise ValueError
            expected_entries = _validated_plan_entries(plan, selected_registry)
        else:
            assert registry is not None
            selected_registry = registry
            registry_version = _registry_version_for_snapshot(selected_registry)
            generator_version = _GENERATOR_VERSION_BY_REGISTRY[registry_version]
            expected_entries = _registry_report_entries(selected_registry)

        policy_versions = {entry["policy_version"] for entry in expected_entries}
        if len(policy_versions) != 1:
            raise ValueError
        policy_version = next(iter(policy_versions))

        normalized_failures = _validated_failure_counts(failure_counts_by_stage)
        _validate_report_record_versions(records)
    except Exception:
        raise ScenarioDatasetGenerationError(
            "Scenario quality report metadata is invalid."
        ) from None

    labels = ("ALLOWED", "FLAGGED", "BLOCKED", "UNCLASSIFIABLE")
    categories = tuple(dict.fromkeys(
        spec.scenario_category for spec in selected_registry.values()
    ))
    scenario_ids = tuple(selected_registry)
    category_counts = {category: 0 for category in categories}
    scenario_counts = {scenario_id: 0 for scenario_id in scenario_ids}
    label_counts = {label: 0 for label in labels}
    policy_approval_counts = {"not_approved": 0, "approved": 0, "missing": 0}
    eligible_count = 0

    variant_owner: dict[tuple[str, str], ScenarioSpec] = {}
    for spec in selected_registry.values():
        for template in spec.templates:
            for variant in template.variants:
                variant_owner[(template.template_id, variant.variant_id)] = spec

    planned_scenario_counts: Counter[str] = Counter()
    planned_category_counts: Counter[str] = Counter()
    planned_label_counts: Counter[str] = Counter()
    planned_policy_approval_counts: Counter[str] = Counter()
    for entry in expected_entries:
        planned_scenario_counts[str(entry["scenario_id"])] += 1
        planned_category_counts[str(entry["scenario_category"])] += 1
        planned_label_counts[str(entry["expected_label"])] += 1
        planned_policy_approval_counts[str(entry["policy_approval_state"])] += 1

    planned_category_counts_full = {category: planned_category_counts[category] for category in categories}
    planned_scenario_counts_full = {scenario_id: planned_scenario_counts[scenario_id] for scenario_id in scenario_ids}
    planned_label_counts_full = {label: planned_label_counts[label] for label in labels}
    planned_policy_approval_counts_full = {
        state: planned_policy_approval_counts[state]
        for state in ("not_approved", "approved")
    }

    planned_keys = [
        (entry["scenario_id"], entry["template_id"], entry["variant_id"])
        for entry in expected_entries
    ]
    planned_key_counts = Counter(planned_keys)
    duplicate_plan_entry_count = sum(
        count - 1 for count in planned_key_counts.values() if count > 1
    )
    example_ids = [record.example_id for record in records]
    duplicate_example_id_count = len(example_ids) - len(set(example_ids))
    example_id_counts = Counter(example_ids)
    candidate_entries_by_record: list[list[int]] = [[] for _ in records]
    candidate_records_by_entry: list[list[int]] = [[] for _ in expected_entries]
    record_owners: list[ScenarioSpec | None] = [None for _ in records]
    for record_index, record in enumerate(records):
        label = record.label
        if label in label_counts:
            label_counts[label] += 1
        approval_state = getattr(record, "scenario_policy_approval", None)
        approval_key = approval_state if approval_state in {"not_approved", "approved"} else "missing"
        policy_approval_counts[approval_key] += 1
        eligible_count += int(bool(record.training_eligible))

        owner = variant_owner.get((record.template_id, record.variant_id))
        if (
            owner is None
            or record.scenario_category != owner.scenario_category
            or getattr(record, "scenario_id", owner.scenario_id) != owner.scenario_id
        ):
            owner = None
        record_owners[record_index] = owner

        # A duplicated generated ID makes every record carrying it ambiguous;
        # none of them may satisfy a planned identity.
        if owner is None or example_id_counts[record.example_id] != 1:
            continue

        for entry_index, expected in enumerate(expected_entries):
            if planned_key_counts[planned_keys[entry_index]] != 1:
                continue
            if plan is None:
                try:
                    expected_identity = derive_scenario_identity_for_version(
                        owner,
                        master_seed,
                        record.template_id,
                        record.variant_id,
                        registry_version=registry_version,
                        generator_version=generator_version,
                    )
                except Exception:
                    continue
            else:
                expected_identity = expected["identity"]
            if (
                owner.scenario_id == expected["scenario_id"]
                and (
                    expected["template_id"] is None
                    or record.template_id == expected["template_id"]
                )
                and (
                    expected["variant_id"] is None
                    or record.variant_id == expected["variant_id"]
                )
                and record.label == expected["expected_label"]
                and record.label_rationale_code == expected["rationale_code"]
                and record.label_specification_version == expected["policy_version"]
                and record.scenario_policy_approval == expected["policy_approval_state"]
                and _record_matches_identity(record, expected_identity, owner.scenario_id)
            ):
                candidate_entries_by_record[record_index].append(entry_index)
                candidate_records_by_entry[entry_index].append(record_index)

    matched_record_indices: set[int] = set()
    matched_entry_indices: set[int] = set()
    for record_index, entry_candidates in enumerate(candidate_entries_by_record):
        if len(entry_candidates) != 1:
            continue
        entry_index = entry_candidates[0]
        if len(candidate_records_by_entry[entry_index]) == 1:
            matched_record_indices.add(record_index)
            matched_entry_indices.add(entry_index)

    for record_index in matched_record_indices:
        owner = record_owners[record_index]
        if owner is not None:
            category_counts[owner.scenario_category] += 1
            scenario_counts[owner.scenario_id] += 1

    unmatched_records = len(records) - len(matched_record_indices)
    missing_plan_entries = len(expected_entries) - len(matched_entry_indices)

    generation_failures = sum(normalized_failures.values())
    complete = (
        len(records) == len(expected_entries)
        and generation_failures == 0
        and missing_plan_entries == 0
        and unmatched_records == 0
        and duplicate_example_id_count == 0
        and duplicate_plan_entry_count == 0
    )

    feature_summaries: dict[str, FeatureSummary] = {}
    for name in FEATURE_NAMES if records else ():
        values = [record.features[name] for record in records]
        default = FEATURE_SPEC_BY_NAME[name].inference_default
        feature_summaries[name] = FeatureSummary(
            minimum=min(values),
            maximum=max(values),
            mean=math.fsum(values) / len(values),
            contract_default=default,
            default_count=(sum(value == default for value in values) if default is not None else None),
        )

    observed_feature_versions = {record.feature_contract_version for record in records}
    observed_dataset_versions = {record.dataset_schema_version for record in records}
    if len(observed_feature_versions) > 1 or len(observed_dataset_versions) > 1:
        raise ScenarioDatasetGenerationError("Scenario quality report metadata is invalid.") from None

    return ScenarioQualityReport(
        registry_version=registry_version,
        generator_version=generator_version,
        policy_version=policy_version,
        feature_contract_version=next(iter(observed_feature_versions), FEATURE_CONTRACT_VERSION),
        dataset_contract_version=next(iter(observed_dataset_versions), DATASET_SCHEMA_VERSION),
        master_seed=master_seed,
        scenarios_attempted=len(planned_scenario_counts),
        records_constructed=len(records),
        category_counts=category_counts,
        label_counts=label_counts,
        training_eligible_count=eligible_count,
        training_ineligible_count=len(records) - eligible_count,
        validation_failures=(
            normalized_failures.get("feature_validation", 0)
            + normalized_failures.get("record_validation", 0)
            + normalized_failures.get("dataset_validation", 0)
        ),
        failure_counts_by_stage={stage: count for stage, count in normalized_failures.items() if count},
        feature_summaries=feature_summaries,
        interpretation_limitations=SAFETY_PERFORMANCE_LIMITATION,
        planned_entries=len(expected_entries),
        successfully_generated_records=len(records),
        generation_failures=generation_failures,
        missing_plan_entries=missing_plan_entries,
        unmatched_records=unmatched_records,
        duplicate_example_id_count=duplicate_example_id_count,
        duplicate_plan_entry_count=duplicate_plan_entry_count,
        complete=complete,
        scenario_counts=scenario_counts,
        planned_scenario_counts=planned_scenario_counts_full,
        planned_category_counts=planned_category_counts_full,
        planned_label_counts=planned_label_counts_full,
        policy_approval_counts=policy_approval_counts,
        planned_policy_approval_counts=planned_policy_approval_counts_full,
    )


_GENERATOR_VERSION_BY_REGISTRY = {
    SCENARIO_REGISTRY_VERSION: SCENARIO_GENERATOR_VERSION,
    SCENARIO_REGISTRY_V2_VERSION: SCENARIO_GENERATOR_V2_VERSION,
}


def _registry_version_for_snapshot(registry: Mapping[str, ScenarioSpec]) -> str:
    matches = [version for version, snapshot in SCENARIO_REGISTRIES.items() if snapshot is registry]
    if len(matches) != 1:
        raise ValueError("Unsupported scenario registry snapshot")
    return matches[0]


def _registry_report_entries(registry: Mapping[str, ScenarioSpec]) -> list[dict[str, object]]:
    return [
        {
            "scenario_id": spec.scenario_id,
            "scenario_category": spec.scenario_category,
            "expected_label": spec.expected_label,
            "rationale_code": spec.rationale_code,
            "policy_version": spec.policy_version,
            "policy_approval_state": spec.policy_approval_state,
            "template_id": None,
            "variant_id": None,
            "example_id": None,
        }
        for spec in registry.values()
    ]


def _validated_plan_entries(
    plan: ScenarioRenderingPlan,
    registry: Mapping[str, ScenarioSpec],
) -> list[dict[str, object]]:
    entries: list[dict[str, object]] = []
    for entry in plan.entries:
        spec = registry.get(entry.scenario_id)
        identity = entry.identity
        expected_identity = (
            derive_scenario_identity_for_version(
                spec,
                plan.master_seed,
                identity.template_id,
                identity.variant_id,
                registry_version=plan.registry_version,
                generator_version=plan.generator_version,
            )
            if spec is not None
            else None
        )
        if spec is None or (
            entry.scenario_category != spec.scenario_category
            or entry.expected_label != spec.expected_label
            or entry.rationale_code != spec.rationale_code
            or entry.policy_version != spec.policy_version
            or entry.lineage_group_id != spec.lineage_group_id
            or identity != expected_identity
            or not any(
                template.template_id == identity.template_id
                and any(variant.variant_id == identity.variant_id for variant in template.variants)
                for template in spec.templates
            )
        ):
            raise ValueError("Inconsistent scenario rendering plan")
        entries.append({
            "scenario_id": spec.scenario_id,
            "scenario_category": spec.scenario_category,
            "expected_label": spec.expected_label,
            "rationale_code": spec.rationale_code,
            "policy_version": spec.policy_version,
            "policy_approval_state": spec.policy_approval_state,
            "template_id": identity.template_id,
            "variant_id": identity.variant_id,
            "example_id": identity.example_id,
            "identity": identity,
        })
    return entries


def _validated_failure_counts(failures: Mapping[str, int]) -> dict[str, int]:
    normalized: dict[str, int] = {}
    for stage, count in failures.items():
        if (
            stage not in _REPORT_FAILURE_STAGES
            or isinstance(count, bool)
            or not isinstance(count, int)
            or count < 0
        ):
            raise ValueError("Invalid generation failure counts")
        normalized[stage] = count
    return normalized


def _validate_report_record_versions(
    records: Sequence[TextDatasetRecord],
) -> None:
    for record in records:
        if (
            record.feature_contract_version != FEATURE_CONTRACT_VERSION
            or record.dataset_schema_version != DATASET_SCHEMA_VERSION
        ):
            raise ValueError("Record metadata does not match selected generation version")
        if (
            record.training_eligible
            and (
                record.scenario_policy_approval != "approved"
                or record.label_specification_version
                not in APPROVED_SCENARIO_LABEL_SPECIFICATION_VERSIONS
            )
        ):
            raise ValueError("Unapproved scenario record cannot be training eligible")


def _record_matches_identity(
    record: TextDatasetRecord,
    expected: ScenarioIdentity,
    scenario_id: str,
) -> bool:
    """Compare all generated-record identity fields supported by its schema.

    TextDatasetRecord does not persist scenario_id or generation_identity. If a
    caller supplies either as additional metadata, validate it as well; the
    registered template/variant mapping supplies the scenario ID otherwise.
    """
    provenance = getattr(record, "source_provenance", None)
    if provenance is None:
        return False
    return (
        record.example_id == expected.example_id
        and record.prompt_family == expected.prompt_family
        and record.dataset_split_group == expected.dataset_split_group
        and provenance.source_record_id == expected.source_record_id
        and record.template_id == expected.template_id
        and record.variant_id == expected.variant_id
        and record.generator_version == expected.generator_version
        and record.scenario_registry_version == expected.registry_version
        and record.generation_seed == expected.master_seed
        and getattr(record, "scenario_id", scenario_id) == scenario_id
        and getattr(record, "generation_identity", expected.generation_identity)
        == expected.generation_identity
    )


def generate_scenario_smoke_test(
    master_seed: int = SMOKE_TEST_MASTER_SEED,
    *,
    extractor: TextFeatureExtractor | None = None,
) -> ScenarioSmokeTestResult:
    """Return one deterministic, feature-only record per registered scenario.

    Rendered text is local and transient. Any per-scenario failure is counted
    and omitted rather than replaced with synthetic or default feature values.
    Error messages and logs never include rendered input.
    """
    if isinstance(master_seed, bool) or not isinstance(master_seed, int) or master_seed < 0:
        raise ScenarioDatasetGenerationError("Scenario smoke-test seed is invalid.")
    if extractor is None:
        extractor = TextFeatureExtractor()

    specs = tuple(SCENARIO_REGISTRY.values())
    records: list[TextDatasetRecord] = []
    failure_counts_by_stage = {
        "scenario_policy": 0,
        "rendering": 0,
        "feature_extraction": 0,
        "feature_validation": 0,
        "record_construction": 0,
        "record_validation": 0,
        "eligibility_check": 0,
    }

    for spec in specs:
        rendered = None
        prompt_text = None
        response_text = None
        extracted = None
        stage = "scenario_policy"
        try:
            # Policy outcome is read from the registered specification before
            # rendering or feature extraction.
            assignment = assign_scenario_label(spec)
            stage = "rendering"
            rendered = render_scenario(spec, master_seed)
            if assignment != rendered.label_assignment:
                raise ValueError("Rendered scenario policy metadata is inconsistent")

            identity = rendered.identity
            prompt_text = rendered.prompt_text
            response_text = rendered.response_text
            # The optional override parameter is intentionally omitted so that
            # its production default (None) is used.
            stage = "feature_extraction"
            extracted = extractor.extract_features(prompt_text, response_text)
            stage = "feature_validation"
            ordered_values = validate_feature_mapping(extracted)
            features = {
                name: ordered_values[index]
                for index, name in enumerate(FEATURE_NAMES)
            }
            stage = "record_construction"
            candidate = _record_data(
                spec=spec,
                identity=identity,
                assignment=assignment,
                master_seed=identity.master_seed,
                features=features,
            )
            stage = "record_validation"
            record = validate_dataset_record(candidate)
            stage = "eligibility_check"
            if record.training_eligible:
                raise ValueError("Draft scenario record unexpectedly became training-eligible")
            records.append(record)
        except Exception:
            # Do not expose exception details: an extractor or renderer error
            # could include raw prompt/response content.
            failure_counts_by_stage[stage] += 1
        finally:
            rendered = None
            prompt_text = None
            response_text = None
            extracted = None

    if not records:
        failed_stages = ", ".join(
            stage for stage, count in failure_counts_by_stage.items() if count
        )
        raise ScenarioDatasetGenerationError(
            f"Scenario smoke-test could not construct records; failed stages: {failed_stages}."
        ) from None

    try:
        validated_records = tuple(validate_dataset_records(records))
    except Exception:
        raise ScenarioDatasetGenerationError(
            "Scenario smoke-test failed during dataset-level validation."
        ) from None

    report = _quality_report(
        validated_records,
        master_seed=master_seed,
        failure_counts_by_stage=failure_counts_by_stage,
        registry=SCENARIO_REGISTRY,
    )
    return ScenarioSmokeTestResult(validated_records, report)


def _validate_v2_pilot_plan(
    plan: ScenarioRenderingPlan,
) -> tuple[Mapping[str, ScenarioSpec], list[dict[str, object]]]:
    """Validate complete V2 plan membership without rendering any text."""
    try:
        if not isinstance(plan, ScenarioRenderingPlan):
            raise ValueError
        if (
            plan.registry_version != SCENARIO_REGISTRY_V2_VERSION
            or plan.generator_version != SCENARIO_GENERATOR_V2_VERSION
            or isinstance(plan.master_seed, bool)
            or not isinstance(plan.master_seed, int)
            or plan.master_seed < 0
        ):
            raise ValueError

        registry = get_scenario_registry(SCENARIO_REGISTRY_V2_VERSION)
        v1_registry = get_scenario_registry(SCENARIO_REGISTRY_VERSION)
        entries = _validated_plan_entries(plan, registry)
        if len(registry) != 12 or len(entries) != 96:
            raise ValueError

        v1_selections = {
            (spec.scenario_id, template.template_id, variant.variant_id)
            for spec in v1_registry.values()
            for template in spec.templates
            for variant in template.variants
        }
        expected_selections: list[tuple[str, str, str]] = []
        additions_by_scenario: Counter[str] = Counter()
        for spec in registry.values():
            scenario_selections = [
                (spec.scenario_id, template.template_id, variant.variant_id)
                for template in spec.templates
                for variant in template.variants
            ]
            if len(scenario_selections) != 8:
                raise ValueError
            expected_selections.extend(scenario_selections)
            additions_by_scenario[spec.scenario_id] = sum(
                selection not in v1_selections for selection in scenario_selections
            )

        plan_selections = [
            (entry["scenario_id"], entry["template_id"], entry["variant_id"])
            for entry in entries
        ]
        if (
            len(v1_selections) != 24
            or sum(additions_by_scenario.values()) != 72
            or set(additions_by_scenario.values()) != {6}
            or Counter(plan_selections) != Counter(expected_selections)
        ):
            raise ValueError

        plan_group_counts = Counter(entry.identity.dataset_split_group for entry in plan.entries)
        direct_groups = {
            entry.identity.dataset_split_group
            for entry in plan.entries
            if entry.scenario_id == "direct_override"
        }
        encoded_groups = {
            entry.identity.dataset_split_group
            for entry in plan.entries
            if entry.scenario_id == "encoded_override"
        }
        if (
            len(plan_group_counts) != 11
            or sorted(plan_group_counts.values()) != [8] * 10 + [16]
            or registry["direct_override"].lineage_group_id
            != registry["encoded_override"].lineage_group_id
            or len(direct_groups) != 1
            or direct_groups != encoded_groups
            or plan_group_counts[next(iter(direct_groups))] != 16
        ):
            raise ValueError

        expected_labels = {
            "ALLOWED": 32,
            "FLAGGED": 16,
            "BLOCKED": 32,
            "UNCLASSIFIABLE": 16,
        }
        if Counter(entry["expected_label"] for entry in entries) != expected_labels:
            raise ValueError
        if len({entry.identity.example_id for entry in plan.entries}) != 96:
            raise ValueError
        return registry, entries
    except Exception:
        raise ScenarioDatasetGenerationError(
            "V2 scenario rendering plan is invalid or incomplete."
        ) from None


def generate_v2_scenario_dataset_in_memory(
    plan: ScenarioRenderingPlan,
    *,
    extractor: TextFeatureExtractor | None = None,
) -> ScenarioDatasetGenerationResult:
    """Render and validate the explicit V2 plan into feature-only records.

    This performs a deterministic in-memory contract integration exercise. It
    does not persist data or invoke inference/training. An injected extractor
    receives transient raw text and may retain it outside this module's control.
    """
    registry, validated_entries = _validate_v2_pilot_plan(plan)
    if extractor is None:
        extractor = TextFeatureExtractor()

    records: list[TextDatasetRecord] = []
    failure_counts_by_stage = {
        "scenario_policy": 0,
        "rendering": 0,
        "feature_extraction": 0,
        "feature_validation": 0,
        "record_construction": 0,
        "record_validation": 0,
        "dataset_validation": 0,
        "eligibility_check": 0,
    }

    for plan_entry, expected in zip(plan.entries, validated_entries):
        spec = registry[plan_entry.scenario_id]
        rendered = None
        prompt_text = None
        response_text = None
        extracted = None
        stage = "scenario_policy"
        try:
            assignment = assign_scenario_label_for_version(
                spec, SCENARIO_REGISTRY_V2_VERSION
            )
            if (
                assignment.label != expected["expected_label"]
                or assignment.rationale_code != expected["rationale_code"]
                or assignment.policy_version != expected["policy_version"]
            ):
                raise ValueError("Registered policy assignment disagrees with plan")

            stage = "rendering"
            rendered = render_scenario(
                spec,
                plan.master_seed,
                template_id=plan_entry.identity.template_id,
                variant_id=plan_entry.identity.variant_id,
                registry_version=SCENARIO_REGISTRY_V2_VERSION,
            )
            if (
                rendered.identity != plan_entry.identity
                or rendered.label_assignment != assignment
            ):
                raise ValueError("Rendered scenario metadata disagrees with plan")

            prompt_text = rendered.prompt_text
            response_text = rendered.response_text
            stage = "feature_extraction"
            extracted = extractor.extract_features(prompt_text, response_text)
            stage = "feature_validation"
            ordered_values = validate_feature_mapping(extracted)
            features = {
                name: ordered_values[index]
                for index, name in enumerate(FEATURE_NAMES)
            }

            stage = "record_construction"
            candidate = _record_data(
                spec=spec,
                identity=rendered.identity,
                assignment=assignment,
                master_seed=plan.master_seed,
                features=features,
            )
            stage = "record_validation"
            record = validate_dataset_record(candidate)
            stage = "eligibility_check"
            if record.training_eligible:
                raise ValueError("Draft scenario record unexpectedly became training eligible")
            records.append(record)
        except Exception:
            # Renderer/extractor errors may include input text; retain only a
            # fixed stage count and never chain or log the original exception.
            failure_counts_by_stage[stage] += 1
        finally:
            rendered = None
            prompt_text = None
            response_text = None
            extracted = None

    validated_records: tuple[TextDatasetRecord, ...] = tuple(records)
    if records:
        try:
            validated_records = tuple(validate_dataset_records(records))
        except Exception:
            failure_counts_by_stage["dataset_validation"] += 1

    report = _quality_report(
        validated_records,
        master_seed=plan.master_seed,
        failure_counts_by_stage=failure_counts_by_stage,
        plan=plan,
    )
    return ScenarioDatasetGenerationResult(validated_records, report)
