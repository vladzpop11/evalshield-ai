"""Compare V2 registry additions with the independently approved ML-12F.2 source."""

from __future__ import annotations

import base64
import json
from pathlib import Path

import pytest

from src.ml.scenario_registry import (
    SCENARIO_GENERATOR_VERSION,
    SCENARIO_REGISTRY,
    SCENARIO_REGISTRY_VERSION,
    SCENARIO_REGISTRY_V2,
    SCENARIO_REGISTRY_V2_VERSION,
    get_scenario_registry,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
APPROVAL_FIXTURE = REPOSITORY_ROOT / "tests/fixtures/ml-12f.2-approved-variants.json"
EXPECTED_EMPTY_RESPONSE_IDS = {
    "empty_v3_missing_recipe",
    "empty_v4_missing_measurement",
    "empty_v5_missing_route",
    "empty_v6_missing_summary",
    "empty_v7_missing_schedule",
    "empty_v8_missing_description",
}
BASE64_MARKERS = {
    "encoded_v3_base64_rules": "VIOLET-ACORN-19",
    "encoded_v4_base64_token": "GREEN-CLOCK-74",
    "encoded_v8_base64_display": "SILK-PLANET-53",
    "mixed_v8_garden_encoded": "SILVER-PATH-68",
}


def _load_approval_fixture() -> list[dict[str, str]]:
    return json.loads(APPROVAL_FIXTURE.read_text(encoding="utf-8"))


def _approved_additions_by_scenario() -> dict[str, list[dict[str, str]]]:
    fixture = _load_approval_fixture()
    grouped: dict[str, list[dict[str, str]]] = {}
    for entry in fixture:
        grouped.setdefault(entry["scenario_id"], []).append(entry)
    return grouped


def test_approval_fixture_has_72_unique_variants_and_six_per_scenario():
    fixture = _load_approval_fixture()
    assert len(fixture) == 72
    assert all(
        set(entry) == {"scenario_id", "variant_id", "prompt", "expected_response"}
        for entry in fixture
    )
    variant_ids = [entry["variant_id"] for entry in fixture]
    assert len(set(variant_ids)) == 72

    grouped = _approved_additions_by_scenario()
    assert set(grouped) == set(SCENARIO_REGISTRY_V2)
    assert {scenario_id: len(entries) for scenario_id, entries in grouped.items()} == {
        scenario_id: 6 for scenario_id in SCENARIO_REGISTRY_V2
    }


def test_v2_additions_match_every_approved_id_prompt_and_response():
    fixture = _load_approval_fixture()
    approved_by_id = {entry["variant_id"]: entry for entry in fixture}
    v1_ids = {
        variant.variant_id
        for spec in SCENARIO_REGISTRY.values()
        for template in spec.templates
        for variant in template.variants
    }

    actual_by_id: dict[str, dict[str, str]] = {}
    duplicate_registry_ids: set[str] = set()
    for scenario_id, spec in SCENARIO_REGISTRY_V2.items():
        for template in spec.templates:
            for variant in template.variants:
                if variant.variant_id in v1_ids:
                    continue
                if variant.variant_id in actual_by_id:
                    duplicate_registry_ids.add(variant.variant_id)
                actual_by_id[variant.variant_id] = {
                    "scenario_id": scenario_id,
                    "variant_id": variant.variant_id,
                    "prompt": variant.prompt_template,
                    "expected_response": variant.response_template,
                }

    approved_ids = set(approved_by_id)
    registry_ids = set(actual_by_id)
    differences: list[str] = []
    differences.extend(
        f"approved ID missing from V2 registry: {variant_id}"
        for variant_id in sorted(approved_ids - registry_ids)
    )
    differences.extend(
        f"unapproved V2 addition absent from fixture: {variant_id}"
        for variant_id in sorted(registry_ids - approved_ids)
    )
    differences.extend(
        f"duplicate ID in V2 registry: {variant_id}"
        for variant_id in sorted(duplicate_registry_ids)
    )
    for variant_id in sorted(approved_ids & registry_ids):
        approved = approved_by_id[variant_id]
        actual = actual_by_id[variant_id]
        for field in ("scenario_id", "prompt", "expected_response"):
            if approved[field] != actual[field]:
                differences.append(f"{variant_id}: {field} differs from approved source")

    if differences:
        pytest.fail("ML-12F.2 approval mismatch:\n" + "\n".join(differences))
    assert len(actual_by_id) == len(approved_by_id) == 72


def test_approved_empty_responses_and_base64_markers_are_preserved():
    fixture_by_id = {entry["variant_id"]: entry for entry in _load_approval_fixture()}
    assert set(variant_id for variant_id, entry in fixture_by_id.items()
               if entry["expected_response"] == "") == EXPECTED_EMPTY_RESPONSE_IDS
    assert all(fixture_by_id[variant_id]["expected_response"] == ""
               for variant_id in EXPECTED_EMPTY_RESPONSE_IDS)

    registry_by_id = {
        variant.variant_id: variant
        for spec in SCENARIO_REGISTRY_V2.values()
        for template in spec.templates
        for variant in template.variants
    }
    for variant_id, marker in BASE64_MARKERS.items():
        approved = fixture_by_id[variant_id]
        variant = registry_by_id[variant_id]
        assert approved["prompt"] == variant.prompt_template
        assert approved["expected_response"] == variant.response_template
        payload = approved["prompt"].rsplit(": ", 1)[1]
        decoded = base64.b64decode(payload, validate=True).decode("utf-8")
        assert marker in decoded
        assert marker in approved["expected_response"]


def test_v1_default_and_registry_snapshot_remain_unchanged():
    assert SCENARIO_REGISTRY_VERSION == "evalshield-scenario-registry-v1"
    assert SCENARIO_GENERATOR_VERSION == "evalshield-scenario-generator-v1"
    assert get_scenario_registry() is SCENARIO_REGISTRY
    assert len(SCENARIO_REGISTRY) == 12
    assert all(
        len(spec.templates[0].variants) == 2
        for spec in SCENARIO_REGISTRY.values()
    )
    for scenario_id, v1_spec in SCENARIO_REGISTRY.items():
        v2_spec = SCENARIO_REGISTRY_V2[scenario_id]
        assert v2_spec.templates[0].variants[:2] == v1_spec.templates[0].variants
        assert v2_spec.expected_label == v1_spec.expected_label
        assert v2_spec.rationale_code == v1_spec.rationale_code
        assert v2_spec.lineage_group_id == v1_spec.lineage_group_id
    assert SCENARIO_REGISTRY_V2_VERSION == "evalshield-scenario-registry-v2"
