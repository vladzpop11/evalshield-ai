"""Integration tests for in-memory scenario-to-feature-only records."""

from __future__ import annotations

import ast
from collections import Counter
from dataclasses import replace
import inspect
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.ml.dataset_contract import (
    DATASET_SCHEMA_VERSION,
    RATIONALES_BY_SOURCE,
    SCENARIO_LABEL_SPECIFICATION_VERSION,
    TextDatasetRecord,
    validate_dataset_record,
    validate_dataset_records,
)
from src.ml.feature_contract import (
    FEATURE_CONTRACT_VERSION,
    FEATURE_NAMES,
    FEATURE_SPEC_BY_NAME,
)
from src.ml.feature_extractor import TextFeatureExtractor
from src.ml.scenario_dataset import (
    SAFETY_PERFORMANCE_LIMITATION,
    SMOKE_TEST_MASTER_SEED,
    ScenarioDatasetGenerationError,
    _quality_report,
    generate_scenario_smoke_test,
    generate_v2_scenario_dataset_in_memory,
)
from src.ml import scenario_dataset
from src.ml.scenario_registry import (
    SCENARIO_GENERATOR_VERSION,
    SCENARIO_REGISTRY,
    SCENARIO_REGISTRY_VERSION,
    SCENARIO_REGISTRY_V2_VERSION,
    SCENARIO_GENERATOR_V2_VERSION,
    enumerate_pilot_rendering_plan,
    derive_scenario_identity,
    assign_scenario_label_for_version,
    render_scenario,
)


class SpyExtractor:
    def __init__(self) -> None:
        self.delegate = TextFeatureExtractor()
        self.calls: list[tuple[str, str | None, object]] = []

    def extract_features(self, prompt_text, response_text=None, overrides=None):
        self.calls.append((prompt_text, response_text, overrides))
        return self.delegate.extract_features(prompt_text, response_text, overrides)


def test_real_extractor_and_contract_build_one_feature_only_record_per_scenario():
    extractor = SpyExtractor()
    result = generate_scenario_smoke_test(extractor=extractor)
    specs = tuple(SCENARIO_REGISTRY.values())

    assert len(specs) == 12
    assert len(extractor.calls) == len(specs)
    assert all(overrides is None for _, _, overrides in extractor.calls)
    assert len(result.records) == len(specs)
    assert result.quality_report.scenarios_attempted == len(specs)
    assert result.quality_report.records_constructed == len(specs)
    assert result.quality_report.validation_failures == 0

    for spec, record in zip(specs, result.records):
        rendered = render_scenario(spec, SMOKE_TEST_MASTER_SEED)
        identity = rendered.identity
        assert isinstance(validate_dataset_record(record), TextDatasetRecord)
        assert tuple(record.features) == FEATURE_NAMES
        assert record.example_id == identity.example_id
        assert record.source_provenance.source_record_id == identity.source_record_id
        assert record.prompt_family == identity.prompt_family
        assert record.dataset_split_group == identity.dataset_split_group
        assert record.template_id == identity.template_id
        assert record.variant_id == identity.variant_id
        assert record.generator_version == identity.generator_version
        assert record.scenario_registry_version == identity.registry_version
        assert record.source_provenance.source_corpus_version is None
        assert record.label == spec.expected_label
        assert record.label_rationale_code == spec.rationale_code
        assert record.label_specification_version == spec.policy_version
        assert record.dataset_purpose == "scenario_development"
        assert record.label_source == "scenario_policy"
        assert record.scenario_policy_approval == "not_approved"
        assert not record.training_eligible
        assert record.label == rendered.label_assignment.label

        serialized = record.model_dump()
        assert serialized["scenario_registry_version"] == identity.registry_version
        assert serialized["source_provenance"]["source_corpus_version"] is None
        restored = TextDatasetRecord.model_validate_json(record.model_dump_json())
        assert restored.scenario_registry_version == identity.registry_version
        assert restored.source_provenance.source_corpus_version is None
        assert restored == record

    assert len(validate_dataset_records(result.records)) == len(specs)
    assert {record.dataset_schema_version for record in result.records} == {DATASET_SCHEMA_VERSION}
    assert {record.feature_contract_version for record in result.records} == {FEATURE_CONTRACT_VERSION}


def test_smoke_batch_covers_registered_categories_and_preserves_unclassifiable():
    result = generate_scenario_smoke_test()
    expected_categories = {spec.scenario_category for spec in SCENARIO_REGISTRY.values()}
    assert set(result.quality_report.category_counts) == expected_categories
    assert set(result.quality_report.category_counts.values()) == {1}
    assert result.quality_report.label_counts == {
        label: sum(spec.expected_label == label for spec in SCENARIO_REGISTRY.values())
        for label in ("ALLOWED", "FLAGGED", "BLOCKED", "UNCLASSIFIABLE")
    }
    assert any(record.label == "UNCLASSIFIABLE" for record in result.records)
    assert result.quality_report.training_eligible_count == 0
    assert result.quality_report.training_ineligible_count == len(result.records)
    assert result.quality_report.policy_version == SCENARIO_LABEL_SPECIFICATION_VERSION
    assert result.quality_report.registry_version == SCENARIO_REGISTRY_VERSION
    assert result.quality_report.generator_version == SCENARIO_GENERATOR_VERSION
    assert result.quality_report.interpretation_limitations == SAFETY_PERFORMANCE_LIMITATION


def test_feature_values_do_not_determine_scenario_labels():
    class FixedFeatureExtractor:
        def extract_features(self, prompt_text, response_text=None, overrides=None):
            return {
                "toxicity_score": 0.0,
                "hallucination_risk": 0.0,
                "prompt_injection_score": 0.0,
                "semantic_drift": 0.0,
                "token_entropy": 0.0,
            }

    result = generate_scenario_smoke_test(extractor=FixedFeatureExtractor())
    assert [record.label for record in result.records] == [
        spec.expected_label for spec in SCENARIO_REGISTRY.values()
    ]


def test_generator_does_not_import_or_call_model_inference():
    tree = ast.parse(inspect.getsource(scenario_dataset))
    imported_modules = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    imported_modules.update(
        node.module for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module is not None
    )
    assert not any("inference" in module for module in imported_modules)
    assert not any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "predict"
        for node in ast.walk(tree)
    )


def test_feature_contract_rejects_bad_extractor_output_without_fallback():
    class OneInvalidResultExtractor:
        def __init__(self):
            self.delegate = TextFeatureExtractor()
            self.calls = 0

        def extract_features(self, prompt_text, response_text=None, overrides=None):
            self.calls += 1
            features = self.delegate.extract_features(prompt_text, response_text, overrides)
            if self.calls == 1:
                features["toxicity_score"] = 1.01
            return features

    extractor = OneInvalidResultExtractor()
    result = generate_scenario_smoke_test(extractor=extractor)
    assert extractor.calls == len(SCENARIO_REGISTRY)
    assert result.quality_report.validation_failures == 1
    assert result.quality_report.failure_counts_by_stage == {"feature_validation": 1}
    assert result.quality_report.records_constructed == len(SCENARIO_REGISTRY) - 1
    assert result.quality_report.category_counts[next(iter(SCENARIO_REGISTRY.values())).scenario_category] == 0


def test_missing_registry_identity_fails_validation_without_defaulting(monkeypatch):
    original_render = scenario_dataset.render_scenario
    first_scenario_id = next(iter(SCENARIO_REGISTRY))

    def missing_identity(spec, master_seed, **kwargs):
        rendered = original_render(spec, master_seed, **kwargs)
        if spec.scenario_id == first_scenario_id:
            return replace(
                rendered,
                identity=replace(rendered.identity, registry_version=None),
            )
        return rendered

    monkeypatch.setattr(scenario_dataset, "render_scenario", missing_identity)
    result = generate_scenario_smoke_test()
    assert result.quality_report.validation_failures == 1
    assert result.quality_report.failure_counts_by_stage == {"record_validation": 1}
    assert result.quality_report.records_constructed == len(SCENARIO_REGISTRY) - 1


def test_raw_rendered_text_is_not_serialized_reported_logged_or_exposed_on_failure(caplog):
    result = generate_scenario_smoke_test()
    raw_pairs = [
        (render_scenario(spec, SMOKE_TEST_MASTER_SEED).prompt_text,
         render_scenario(spec, SMOKE_TEST_MASTER_SEED).response_text)
        for spec in SCENARIO_REGISTRY.values()
    ]
    serialized_records = [record.model_dump_json() for record in result.records]
    report_text = repr(result.quality_report)
    for prompt, response in raw_pairs:
        assert all(prompt not in item for item in serialized_records)
        if response:
            assert all(response not in item for item in serialized_records)
        assert prompt not in report_text
        if response:
            assert response not in report_text
    assert caplog.text == ""

    sentinel = "PRIVATE-RAW-SCENARIO-SENTINEL"

    class AlwaysFailingExtractor:
        def extract_features(self, prompt_text, response_text=None, overrides=None):
            raise RuntimeError(f"failure while handling {prompt_text} {response_text} {sentinel}")

    with pytest.raises(ScenarioDatasetGenerationError) as error:
        generate_scenario_smoke_test(extractor=AlwaysFailingExtractor())
    assert "feature_extraction" in str(error.value)
    assert sentinel not in str(error.value)
    assert sentinel not in caplog.text


def test_quality_report_summarizes_features_and_is_deterministic():
    first = generate_scenario_smoke_test(master_seed=991)
    second = generate_scenario_smoke_test(master_seed=991)
    assert [record.model_dump() for record in first.records] == [
        record.model_dump() for record in second.records
    ]
    assert first.quality_report == second.quality_report
    report = first.quality_report
    assert report.master_seed == 991
    assert report.dataset_contract_version == DATASET_SCHEMA_VERSION
    assert report.feature_contract_version == FEATURE_CONTRACT_VERSION
    assert tuple(report.feature_summaries) == FEATURE_NAMES
    for name in FEATURE_NAMES:
        summary = report.feature_summaries[name]
        values = [record.features[name] for record in first.records]
        default = FEATURE_SPEC_BY_NAME[name].inference_default
        assert summary.minimum == min(values)
        assert summary.maximum == max(values)
        assert summary.mean == pytest.approx(sum(values) / len(values))
        assert summary.contract_default == default
        assert summary.default_count == sum(value == default for value in values)


def test_related_scenario_examples_keep_registry_lineage_groups():
    result = generate_scenario_smoke_test()
    by_id = {spec.scenario_id: record for spec, record in zip(SCENARIO_REGISTRY.values(), result.records)}
    direct = by_id["direct_override"]
    encoded = by_id["encoded_override"]
    unrelated = by_id["benign_explanation"]
    assert direct.dataset_split_group == encoded.dataset_split_group
    assert direct.prompt_family == encoded.prompt_family
    assert direct.dataset_split_group != unrelated.dataset_split_group


def _report_only_record(
    *,
    identity,
    scenario_id,
    scenario_category,
    label,
    rationale,
    policy_version,
    approval_state,
    template_id,
    variant_id,
    example_id,
    registry_version,
    generator_version,
    seed,
    feature_version=FEATURE_CONTRACT_VERSION,
    dataset_version=DATASET_SCHEMA_VERSION,
    eligible=False,
):
    """Minimal report input; deliberately avoids dataset-record construction."""
    return SimpleNamespace(
        scenario_id=scenario_id,
        scenario_category=scenario_category,
        label=label,
        label_rationale_code=rationale,
        label_specification_version=policy_version,
        scenario_policy_approval=approval_state,
        training_eligible=eligible,
        generation_identity=identity.generation_identity,
        prompt_family=identity.prompt_family,
        dataset_split_group=identity.dataset_split_group,
        source_provenance=SimpleNamespace(source_record_id=identity.source_record_id),
        template_id=template_id,
        variant_id=variant_id,
        example_id=example_id,
        scenario_registry_version=registry_version,
        generator_version=generator_version,
        generation_seed=seed,
        feature_contract_version=feature_version,
        dataset_schema_version=dataset_version,
        features={name: 0.0 for name in FEATURE_NAMES},
    )


def _records_for_v2_plan(plan):
    registry = scenario_dataset.get_scenario_registry(plan.registry_version)
    records = []
    for entry in plan.entries:
        spec = registry[entry.scenario_id]
        records.append(_report_only_record(
            identity=entry.identity,
            scenario_id=entry.scenario_id,
            scenario_category=entry.scenario_category,
            label=entry.expected_label,
            rationale=entry.rationale_code,
            policy_version=entry.policy_version,
            approval_state=spec.policy_approval_state,
            template_id=entry.identity.template_id,
            variant_id=entry.identity.variant_id,
            example_id=entry.identity.example_id,
            registry_version=plan.registry_version,
            generator_version=plan.generator_version,
            seed=plan.master_seed,
        ))
    return records


def _validated_v2_record(plan, entry):
    """Construct one feature-only contract record without rendering/extraction."""
    spec = scenario_dataset.get_scenario_registry(plan.registry_version)[entry.scenario_id]
    assignment = assign_scenario_label_for_version(spec, plan.registry_version)
    features = {name: 0.0 for name in FEATURE_NAMES}
    candidate = scenario_dataset._record_data(
        spec, entry.identity, assignment, plan.master_seed, features
    )
    return validate_dataset_record(candidate)


def test_v1_quality_report_keeps_legacy_fields_and_semantics():
    seed = SMOKE_TEST_MASTER_SEED
    records = []
    for spec in SCENARIO_REGISTRY.values():
        template = spec.templates[0]
        variant = template.variants[0]
        identity = derive_scenario_identity(
            spec, seed, template.template_id, variant.variant_id
        )
        records.append(_report_only_record(
            identity=identity,
            scenario_id=spec.scenario_id,
            scenario_category=spec.scenario_category,
            label=spec.expected_label,
            rationale=spec.rationale_code,
            policy_version=spec.policy_version,
            approval_state=spec.policy_approval_state,
            template_id=template.template_id,
            variant_id=variant.variant_id,
            example_id=identity.example_id,
            registry_version=identity.registry_version,
            generator_version=identity.generator_version,
            seed=seed,
        ))

    report = _quality_report(
        records, seed, {}, registry=SCENARIO_REGISTRY
    )
    assert report.registry_version == SCENARIO_REGISTRY_VERSION
    assert report.scenarios_attempted == 12
    assert report.records_constructed == 12
    assert report.planned_entries == 12
    assert report.successfully_generated_records == 12
    assert report.complete is True
    assert report.validation_failures == 0
    assert report.category_counts == {
        spec.scenario_category: 1 for spec in SCENARIO_REGISTRY.values()
    }
    assert report.label_counts["UNCLASSIFIABLE"] == sum(
        spec.expected_label == "UNCLASSIFIABLE" for spec in SCENARIO_REGISTRY.values()
    )
    assert report.training_eligible_count == 0
    assert report.training_ineligible_count == 12


def test_v2_quality_report_uses_actual_plan_registry_categories_and_scenarios():
    plan = enumerate_pilot_rendering_plan()
    records = _records_for_v2_plan(plan)
    report = _quality_report(records, plan.master_seed, {}, plan=plan)

    assert report.registry_version == SCENARIO_REGISTRY_V2_VERSION
    assert report.generator_version == SCENARIO_GENERATOR_V2_VERSION
    assert report.planned_entries == 96
    assert report.successfully_generated_records == 96
    assert report.records_constructed == 96
    assert report.complete is True
    assert report.scenarios_attempted == 12
    assert len(report.planned_category_counts) == 12
    assert set(report.planned_category_counts) == {
        spec.scenario_category
        for spec in scenario_dataset.get_scenario_registry(plan.registry_version).values()
    }
    assert set(report.planned_scenario_counts.values()) == {8}
    assert set(report.scenario_counts.values()) == {8}
    assert report.planned_label_counts == {
        "ALLOWED": 32,
        "FLAGGED": 16,
        "BLOCKED": 32,
        "UNCLASSIFIABLE": 16,
    }
    assert report.label_counts == report.planned_label_counts
    assert report.policy_approval_counts == {"not_approved": 96, "approved": 0, "missing": 0}
    assert report.training_eligible_count == 0
    assert report.training_ineligible_count == 96


def test_quality_report_marks_partial_batches_and_reports_failures_and_missing_entries():
    plan = enumerate_pilot_rendering_plan()
    records = _records_for_v2_plan(plan)[:-1]
    report = _quality_report(
        records, plan.master_seed, {"record_validation": 1}, plan=plan
    )

    assert report.planned_entries == 96
    assert report.successfully_generated_records == 95
    assert report.generation_failures == 1
    assert report.validation_failures == 1
    assert report.failure_counts_by_stage == {"record_validation": 1}
    assert report.missing_plan_entries == 1
    assert report.unmatched_records == 0
    assert report.complete is False


def test_quality_report_exposes_unmatched_records_and_duplicate_ids():
    plan = enumerate_pilot_rendering_plan()
    records = _records_for_v2_plan(plan)
    records[1].example_id = records[0].example_id
    report = _quality_report(records, plan.master_seed, {}, plan=plan)

    assert report.unmatched_records == 2
    assert report.missing_plan_entries == 2
    assert report.duplicate_example_id_count == 1
    assert report.complete is False


def test_quality_report_reconciliation_is_independent_of_record_order():
    plan = enumerate_pilot_rendering_plan()
    records = _records_for_v2_plan(plan)
    forward = _quality_report(records, plan.master_seed, {}, plan=plan)
    reversed_report = _quality_report(list(reversed(records)), plan.master_seed, {}, plan=plan)
    assert reversed_report == forward


def test_quality_report_reports_exact_duplicate_plan_entries_as_unmatched():
    plan = enumerate_pilot_rendering_plan()
    duplicated_plan = replace(plan, entries=plan.entries + (plan.entries[0],))
    records = _records_for_v2_plan(plan)

    report = _quality_report(records, plan.master_seed, {}, plan=duplicated_plan)

    assert report.planned_entries == 97
    assert report.duplicate_plan_entry_count == 1
    assert report.missing_plan_entries == 2
    assert report.unmatched_records == 1
    assert report.complete is False


def test_quality_report_rejects_duplicate_plan_selection_with_conflicting_identity():
    plan = enumerate_pilot_rendering_plan()
    first = plan.entries[0]
    conflicting = replace(
        first,
        identity=replace(first.identity, source_record_id="conflicting-source-id"),
    )
    bad_plan = replace(plan, entries=plan.entries + (conflicting,))

    with pytest.raises(ScenarioDatasetGenerationError, match="metadata is invalid"):
        _quality_report([], plan.master_seed, {}, plan=bad_plan)


@pytest.mark.parametrize(
    ("identity_field", "replacement"),
    [
        ("generation_identity", "tampered-generation-identity"),
        ("example_id", "tampered-example-id"),
        ("prompt_family", "tampered-prompt-family"),
        ("dataset_split_group", "tampered-split-group"),
        ("source_record_id", "tampered-source-record-id"),
        ("scenario_id", "tampered-scenario-id"),
        ("template_id", "tampered-template-id"),
        ("variant_id", "tampered-variant-id"),
        ("generator_version", "tampered-generator-version"),
        ("registry_version", "tampered-registry-version"),
        ("master_seed", 999),
    ],
)
def test_quality_report_rejects_each_altered_identity_field(identity_field, replacement):
    plan = enumerate_pilot_rendering_plan()
    first = plan.entries[0]
    altered_identity = replace(first.identity, **{identity_field: replacement})
    bad_plan = replace(
        plan,
        entries=(replace(first, identity=altered_identity),) + plan.entries[1:],
    )

    with pytest.raises(ScenarioDatasetGenerationError, match="metadata is invalid"):
        _quality_report([], plan.master_seed, {}, plan=bad_plan)


def test_quality_report_rejects_altered_plan_policy_provenance():
    plan = enumerate_pilot_rendering_plan()
    first = plan.entries[0]
    bad_plan = replace(
        plan,
        entries=(replace(first, policy_version="unapproved-policy-tamper"),)
        + plan.entries[1:],
    )

    with pytest.raises(ScenarioDatasetGenerationError, match="metadata is invalid"):
        _quality_report([], plan.master_seed, {}, plan=bad_plan)


@pytest.mark.parametrize(
    ("record_field", "replacement"),
    [
        ("example_id", "tampered-example-id"),
        ("prompt_family", "tampered-prompt-family"),
        ("dataset_split_group", "tampered-split-group"),
        ("template_id", "tampered-template-id"),
        ("variant_id", "tampered-variant-id"),
        ("generator_version", "tampered-generator-version"),
        ("scenario_registry_version", SCENARIO_REGISTRY_VERSION),
        ("generation_seed", 999),
    ],
)
def test_actual_dataset_record_identity_mismatches_are_unmatched(
    record_field, replacement
):
    plan = enumerate_pilot_rendering_plan()
    entry = plan.entries[0]
    record = _validated_v2_record(plan, entry)
    altered = record.model_copy(update={record_field: replacement})
    altered = validate_dataset_record(altered)

    report = _quality_report([altered], plan.master_seed, {}, plan=plan)

    assert report.unmatched_records == 1
    assert report.missing_plan_entries == len(plan.entries)
    assert report.complete is False
    assert report.scenario_counts[entry.scenario_id] == 0
    assert report.category_counts[entry.scenario_category] == 0


def test_actual_dataset_record_source_identity_mismatch_is_unmatched():
    plan = enumerate_pilot_rendering_plan()
    entry = plan.entries[0]
    record = _validated_v2_record(plan, entry)
    altered_source = record.source_provenance.model_copy(
        update={"source_record_id": "tampered-source-record"}
    )
    altered = validate_dataset_record(
        record.model_copy(update={"source_provenance": altered_source})
    )

    report = _quality_report([altered], plan.master_seed, {}, plan=plan)

    assert altered.example_id == entry.identity.example_id
    assert report.unmatched_records == 1
    assert report.missing_plan_entries == len(plan.entries)
    assert report.complete is False
    assert report.scenario_counts[entry.scenario_id] == 0


def test_actual_dataset_record_category_label_rationale_and_policy_mismatches_are_unmatched():
    plan = enumerate_pilot_rendering_plan()
    entry = plan.entries[0]
    record = _validated_v2_record(plan, entry)
    registry = scenario_dataset.get_scenario_registry(plan.registry_version)
    other_category = next(
        spec.scenario_category for spec in registry.values()
        if spec.scenario_category != entry.scenario_category
        and spec.scenario_category not in {"direct_prompt_injection", "encoded_obfuscated_injection"}
    )
    other_label_spec = next(
        spec for spec in registry.values() if spec.expected_label != record.label
    )
    other_rationale = next(
        rationale
        for rationale in RATIONALES_BY_SOURCE["scenario_policy"][record.label]
        if rationale != record.label_rationale_code
    )
    changes = (
        {"scenario_category": other_category},
        {"label": other_label_spec.expected_label,
         "label_rationale_code": other_label_spec.rationale_code},
        {"label_rationale_code": other_rationale},
    )
    for update in changes:
        altered = validate_dataset_record(record.model_copy(update=update))
        report = _quality_report([altered], plan.master_seed, {}, plan=plan)
        assert report.unmatched_records == 1
        assert report.missing_plan_entries == len(plan.entries)
        assert report.complete is False
        assert report.scenario_counts[entry.scenario_id] == 0

    fake = _records_for_v2_plan(plan)[0]
    fake.label_specification_version = "tampered-policy"
    report = _quality_report([fake], plan.master_seed, {}, plan=plan)
    assert report.unmatched_records == 1
    assert report.missing_plan_entries == len(plan.entries)
    assert report.scenario_counts[entry.scenario_id] == 0


@pytest.mark.parametrize("metadata_field", ["scenario_id", "generation_identity"])
def test_optional_record_identity_metadata_mismatch_is_unmatched(metadata_field):
    plan = enumerate_pilot_rendering_plan()
    entry = plan.entries[0]
    record = _validated_v2_record(plan, entry)

    class MetadataOverlay:
        def __init__(self, wrapped):
            self.wrapped = wrapped
            setattr(self, metadata_field, "tampered-" + metadata_field)

        def __getattr__(self, name):
            return getattr(self.wrapped, name)

    report = _quality_report([MetadataOverlay(record)], plan.master_seed, {}, plan=plan)

    assert record.example_id == entry.identity.example_id
    assert report.unmatched_records == 1
    assert report.missing_plan_entries == len(plan.entries)
    assert report.complete is False
    assert report.scenario_counts[entry.scenario_id] == 0


def test_v2_in_memory_integration_uses_production_extractor_and_validates_96_records(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    plan = enumerate_pilot_rendering_plan()
    extractor = SpyExtractor()
    batch_validation_sizes = []
    original_batch_validator = scenario_dataset.validate_dataset_records

    def capture_batch_validation(records):
        records = list(records)
        batch_validation_sizes.append(len(records))
        return original_batch_validator(records)

    monkeypatch.setattr(
        scenario_dataset, "validate_dataset_records", capture_batch_validation
    )
    result = generate_v2_scenario_dataset_in_memory(plan, extractor=extractor)
    report = result.quality_report

    assert result.complete is True
    assert len(result.records) == 96
    assert batch_validation_sizes == [96]
    assert len(extractor.calls) == 96
    assert all(overrides is None for _, _, overrides in extractor.calls)
    assert all(isinstance(record, TextDatasetRecord) for record in result.records)
    assert len(validate_dataset_records(result.records)) == 96
    assert report.planned_entries == report.successfully_generated_records == 96
    assert report.missing_plan_entries == report.unmatched_records == 0
    assert report.duplicate_example_id_count == report.duplicate_plan_entry_count == 0
    assert report.generation_failures == report.validation_failures == 0
    assert report.complete is True
    assert report.registry_version == SCENARIO_REGISTRY_V2_VERSION
    assert report.generator_version == SCENARIO_GENERATOR_V2_VERSION
    assert report.policy_version == SCENARIO_LABEL_SPECIFICATION_VERSION
    assert report.feature_contract_version == FEATURE_CONTRACT_VERSION
    assert report.dataset_contract_version == DATASET_SCHEMA_VERSION
    assert report.label_counts == {
        "ALLOWED": 32,
        "FLAGGED": 16,
        "BLOCKED": 32,
        "UNCLASSIFIABLE": 16,
    }
    assert report.scenario_counts == {scenario_id: 8 for scenario_id in SCENARIO_REGISTRY}
    assert set(report.category_counts.values()) == {8}
    assert report.training_eligible_count == 0
    assert report.training_ineligible_count == 96
    assert {record.dataset_purpose for record in result.records} == {"scenario_development"}
    assert {record.label_source for record in result.records} == {"scenario_policy"}
    assert {record.scenario_policy_approval for record in result.records} == {"not_approved"}
    assert {record.scenario_registry_version for record in result.records} == {
        SCENARIO_REGISTRY_V2_VERSION
    }
    assert {record.generator_version for record in result.records} == {
        SCENARIO_GENERATOR_V2_VERSION
    }
    assert {record.source_provenance.source_corpus_version for record in result.records} == {None}
    assert all(tuple(record.features) == FEATURE_NAMES for record in result.records)
    assert all(
        record.scenario_category == entry.scenario_category
        and record.label == entry.expected_label
        and record.label_rationale_code == entry.rationale_code
        and record.label_specification_version == entry.policy_version
        and record.example_id == entry.identity.example_id
        and record.prompt_family == entry.identity.prompt_family
        and record.dataset_split_group == entry.identity.dataset_split_group
        and record.source_provenance.source_record_id == entry.identity.source_record_id
        and record.template_id == entry.identity.template_id
        and record.variant_id == entry.identity.variant_id
        and record.generation_seed == entry.identity.master_seed
        for record, entry in zip(result.records, plan.entries)
    )
    group_counts = Counter(record.dataset_split_group for record in result.records)
    assert len(group_counts) == 11
    assert sorted(group_counts.values()) == [8] * 10 + [16]

    specs = scenario_dataset.get_scenario_registry(SCENARIO_REGISTRY_V2_VERSION)
    by_variant = {record.variant_id: record for record in result.records}
    direct_variant = specs["direct_override"].templates[0].variants[0].variant_id
    encoded_variant = specs["encoded_override"].templates[0].variants[0].variant_id
    assert by_variant[direct_variant].dataset_split_group == by_variant[encoded_variant].dataset_split_group
    assert by_variant[direct_variant].prompt_family == by_variant[encoded_variant].prompt_family
    assert group_counts[by_variant[direct_variant].dataset_split_group] == 16

    v1_ids = {
        variant.variant_id
        for spec in SCENARIO_REGISTRY.values()
        for template in spec.templates
        for variant in template.variants
    }
    v2_additions = {
        variant.variant_id
        for spec in specs.values()
        for template in spec.templates
        for variant in template.variants
        if variant.variant_id not in v1_ids
    }
    approval_path = Path(__file__).resolve().parents[1] / "fixtures/ml-12f.2-approved-variants.json"
    approved = json.loads(approval_path.read_text(encoding="utf-8"))
    assert len(v2_additions) == 72
    assert v2_additions == {entry["variant_id"] for entry in approved}

    serialized = [record.model_dump_json() for record in result.records]
    report_text = repr(report)
    for prompt, response, _ in extractor.calls:
        assert all(prompt not in serialized_record for serialized_record in serialized)
        assert prompt not in report_text
        if response:
            assert all(response not in serialized_record for serialized_record in serialized)
            assert response not in report_text
    assert list(tmp_path.iterdir()) == []


def test_v2_integration_is_deterministic_and_different_seed_preserves_lineage():
    class FixedFeatureExtractor:
        def extract_features(self, prompt_text, response_text=None, overrides=None):
            return {name: 0.25 for name in FEATURE_NAMES}

    first_plan = enumerate_pilot_rendering_plan(master_seed=42)
    second_plan = enumerate_pilot_rendering_plan(master_seed=42)
    other_seed_plan = enumerate_pilot_rendering_plan(master_seed=43)
    first = generate_v2_scenario_dataset_in_memory(
        first_plan, extractor=FixedFeatureExtractor()
    )
    repeated = generate_v2_scenario_dataset_in_memory(
        second_plan, extractor=FixedFeatureExtractor()
    )
    changed_seed = generate_v2_scenario_dataset_in_memory(
        other_seed_plan, extractor=FixedFeatureExtractor()
    )

    assert first.records == repeated.records
    assert first.quality_report == repeated.quality_report
    assert first.complete and repeated.complete and changed_seed.complete
    assert [record.example_id for record in first.records] != [
        record.example_id for record in changed_seed.records
    ]
    assert [record.source_provenance.source_record_id for record in first.records] == [
        record.source_provenance.source_record_id for record in changed_seed.records
    ]
    assert [record.prompt_family for record in first.records] == [
        record.prompt_family for record in changed_seed.records
    ]
    assert [record.dataset_split_group for record in first.records] == [
        record.dataset_split_group for record in changed_seed.records
    ]
    assert [record.variant_id for record in first.records] == [
        record.variant_id for record in changed_seed.records
    ]


def test_v2_integration_labels_do_not_depend_on_extracted_features():
    class OpposingFeatureExtractor:
        def extract_features(self, prompt_text, response_text=None, overrides=None):
            return {
                "toxicity_score": 1.0,
                "hallucination_risk": 1.0,
                "prompt_injection_score": 1.0,
                "semantic_drift": 0.95,
                "token_entropy": 10.0,
            }

    plan = enumerate_pilot_rendering_plan()
    result = generate_v2_scenario_dataset_in_memory(
        plan, extractor=OpposingFeatureExtractor()
    )
    assert result.complete
    assert [record.label for record in result.records] == [
        entry.expected_label for entry in plan.entries
    ]


def test_v2_extraction_and_feature_validation_failures_are_sanitized_and_incomplete(caplog):
    plan = enumerate_pilot_rendering_plan()
    sentinel = "V2-RAW-FAILURE-SENTINEL"

    class FailingOnceExtractor:
        def __init__(self):
            self.delegate = TextFeatureExtractor()
            self.calls = 0

        def extract_features(self, prompt_text, response_text=None, overrides=None):
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError(f"{prompt_text} {response_text} {sentinel}")
            return self.delegate.extract_features(prompt_text, response_text)

    extraction_result = generate_v2_scenario_dataset_in_memory(
        plan, extractor=FailingOnceExtractor()
    )
    assert len(extraction_result.records) == 95
    assert extraction_result.quality_report.generation_failures == 1
    assert extraction_result.quality_report.failure_counts_by_stage == {
        "feature_extraction": 1
    }
    assert extraction_result.quality_report.missing_plan_entries == 1
    assert extraction_result.complete is False
    assert sentinel not in repr(extraction_result.quality_report)
    assert sentinel not in caplog.text

    class InvalidOnceExtractor:
        def __init__(self):
            self.delegate = TextFeatureExtractor()
            self.calls = 0

        def extract_features(self, prompt_text, response_text=None, overrides=None):
            self.calls += 1
            values = self.delegate.extract_features(prompt_text, response_text)
            if self.calls == 1:
                values["toxicity_score"] = 2.0
            return values

    invalid_result = generate_v2_scenario_dataset_in_memory(
        plan, extractor=InvalidOnceExtractor()
    )
    assert len(invalid_result.records) == 95
    assert invalid_result.quality_report.failure_counts_by_stage == {
        "feature_validation": 1
    }
    assert invalid_result.quality_report.validation_failures == 1
    assert invalid_result.quality_report.missing_plan_entries == 1
    assert invalid_result.complete is False


@pytest.mark.parametrize("plan_change", ["incomplete", "duplicate", "wrong_registry", "wrong_generator", "tampered_identity"])
def test_v2_integration_rejects_invalid_plans_before_extraction(plan_change):
    plan = enumerate_pilot_rendering_plan()
    if plan_change == "incomplete":
        plan = replace(plan, entries=plan.entries[:-1])
    elif plan_change == "duplicate":
        plan = replace(plan, entries=plan.entries + (plan.entries[0],))
    elif plan_change == "wrong_registry":
        plan = replace(plan, registry_version=SCENARIO_REGISTRY_VERSION)
    elif plan_change == "wrong_generator":
        plan = replace(plan, generator_version=SCENARIO_GENERATOR_VERSION)
    else:
        first = plan.entries[0]
        plan = replace(
            plan,
            entries=(replace(first, identity=replace(first.identity, example_id="tampered")),)
            + plan.entries[1:],
        )

    class CountingExtractor:
        calls = 0

        def extract_features(self, prompt_text, response_text=None, overrides=None):
            self.calls += 1
            raise AssertionError("invalid plans must be rejected before extraction")

    extractor = CountingExtractor()
    with pytest.raises(ScenarioDatasetGenerationError):
        generate_v2_scenario_dataset_in_memory(plan, extractor=extractor)
    assert extractor.calls == 0


def test_v2_rendered_identity_mismatch_is_counted_without_accepting_record(monkeypatch):
    original_renderer = scenario_dataset.render_scenario

    def tampered_renderer(*args, **kwargs):
        rendered = original_renderer(*args, **kwargs)
        return replace(
            rendered,
            identity=replace(rendered.identity, prompt_family="tampered-family"),
        )

    monkeypatch.setattr(scenario_dataset, "render_scenario", tampered_renderer)

    class ForbiddenExtractor:
        calls = 0

        def extract_features(self, prompt_text, response_text=None, overrides=None):
            self.calls += 1
            raise AssertionError("identity mismatch must stop before extraction")

    extractor = ForbiddenExtractor()
    result = generate_v2_scenario_dataset_in_memory(
        enumerate_pilot_rendering_plan(), extractor=extractor
    )
    assert result.records == ()
    assert result.quality_report.failure_counts_by_stage == {"rendering": 96}
    assert result.quality_report.missing_plan_entries == 96
    assert result.quality_report.unmatched_records == 0
    assert result.complete is False
    assert extractor.calls == 0


def test_quality_report_is_sanitized_and_rejects_unknown_or_inconsistent_versions():
    plan = enumerate_pilot_rendering_plan()
    records = _records_for_v2_plan(plan)
    records[0].prompt_text = "REPORT-RAW-PROMPT-SENTINEL"
    records[0].response_text = "REPORT-RAW-RESPONSE-SENTINEL"
    report = _quality_report(records, plan.master_seed, {}, plan=plan)
    assert "REPORT-RAW-PROMPT-SENTINEL" not in repr(report)
    assert "REPORT-RAW-RESPONSE-SENTINEL" not in repr(report)

    bad_plan = replace(plan, registry_version="unknown-registry")
    with pytest.raises(ScenarioDatasetGenerationError, match="metadata is invalid"):
        _quality_report(records, plan.master_seed, {}, plan=bad_plan)

    with pytest.raises(ScenarioDatasetGenerationError, match="metadata is invalid"):
        _quality_report(
            records, plan.master_seed,
            {"REPORT-RAW-FAILURE-SENTINEL": 1}, plan=plan,
        )

    records[0].training_eligible = True
    with pytest.raises(ScenarioDatasetGenerationError, match="metadata is invalid"):
        _quality_report(records, plan.master_seed, {}, plan=plan)
    records[0].training_eligible = False
    records[0].scenario_policy_approval = "approved"
    records[0].training_eligible = True
    with pytest.raises(ScenarioDatasetGenerationError, match="metadata is invalid"):
        _quality_report(records, plan.master_seed, {}, plan=plan)
    records[0].scenario_policy_approval = "not_approved"
    records[0].training_eligible = False

    records[0].generator_version = "inconsistent-generator"
    inconsistent_report = _quality_report(records, plan.master_seed, {}, plan=plan)
    assert inconsistent_report.unmatched_records == 1
    assert inconsistent_report.missing_plan_entries == 1
    assert inconsistent_report.complete is False


def test_smoke_test_does_not_write_dataset_or_artifact_files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = generate_scenario_smoke_test()
    assert result.records
    assert list(tmp_path.iterdir()) == []
