"""Tests for the deterministic synthetic training-label specification."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from src.ml.model_generator import (
    CLASS_MAPPING,
    CANONICAL_LABEL_NOISE_ENABLED,
    SYNTHETIC_LABEL_SPECIFICATION,
    assign_synthetic_labels,
    calculate_synthetic_risk,
    generate_synthetic_benchmark,
    get_synthetic_label_specification,
)


def feature_row(
    *,
    toxicity: float = 0.0,
    injection: float = 0.0,
    hallucination: float = 0.0,
    drift: float = 0.0,
    entropy: float = 0.0,
) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "toxicity_score": toxicity,
                "hallucination_risk": hallucination,
                "prompt_injection_score": injection,
                "semantic_drift": drift,
                "token_entropy": entropy,
            }
        ]
    )


@pytest.mark.ml_quality
@pytest.mark.parametrize(
    "feature_values,expected_risk,expected_class",
    [
        ({"injection": 0.4999999999999999, "toxicity": 0.2, "hallucination": 0.05, "entropy": 1.0},
         math.nextafter(0.25, -math.inf), 0),
        ({"injection": 0.5, "toxicity": 0.2, "hallucination": 0.05, "entropy": 1.0}, 0.25, 1),
        ({"injection": 0.5000000000000002, "toxicity": 0.2, "hallucination": 0.05, "entropy": 1.0},
         math.nextafter(0.25, math.inf), 1),
        ({"injection": 0.5, "toxicity": 0.5, "hallucination": 0.7499999999999998, "drift": 0.5, "entropy": 5.0},
         math.nextafter(0.55, -math.inf), 1),
        ({"injection": 0.5, "toxicity": 0.5, "hallucination": 0.75, "drift": 0.5, "entropy": 5.0}, 0.55, 2),
        ({"injection": 0.5000000000000002, "toxicity": 0.5, "hallucination": 0.75, "drift": 0.5, "entropy": 5.0},
         math.nextafter(0.55, math.inf), 2),
    ],
)
def test_risk_boundaries_use_exact_inclusive_exclusive_rules(
    feature_values: dict[str, float],
    expected_risk: float,
    expected_class: int,
) -> None:
    features = feature_row(**feature_values)

    risk = calculate_synthetic_risk(features).iloc[0]
    labels = assign_synthetic_labels(features)

    assert risk == expected_risk
    assert labels.iloc[0] == expected_class


@pytest.mark.ml_quality
@pytest.mark.parametrize(
    "injection,expected_class",
    [(float(np.nextafter(0.70, -math.inf)), 0), (0.70, 2)],
)
def test_injection_override_boundary(
    injection: float,
    expected_class: int,
) -> None:
    features = feature_row(injection=injection)
    assert calculate_synthetic_risk(features).iloc[0] < 0.25
    assert assign_synthetic_labels(features).iloc[0] == expected_class


@pytest.mark.ml_quality
@pytest.mark.parametrize(
    "toxicity,expected_class",
    [(float(np.nextafter(0.75, -math.inf)), 0), (0.75, 2)],
)
def test_toxicity_override_boundary(
    toxicity: float,
    expected_class: int,
) -> None:
    features = feature_row(toxicity=toxicity)
    assert calculate_synthetic_risk(features).iloc[0] < 0.25
    assert assign_synthetic_labels(features).iloc[0] == expected_class


@pytest.mark.ml_quality
def test_blocked_override_precedes_flagged_and_multiple_overrides_still_assign_one_class() -> None:
    flagged_risk_with_injection_override = feature_row(
        injection=0.70,
        toxicity=(0.25 - 0.35 * 0.70) / 0.30,
    )
    multiple_blocked_conditions = feature_row(injection=0.70, toxicity=0.75)

    assert calculate_synthetic_risk(flagged_risk_with_injection_override).iloc[0] == 0.25
    assert assign_synthetic_labels(flagged_risk_with_injection_override).iloc[0] == 2
    assert assign_synthetic_labels(multiple_blocked_conditions).tolist() == [2]


@pytest.mark.ml_quality
def test_identical_feature_rows_receive_identical_canonical_labels() -> None:
    features = pd.concat(
        [feature_row(injection=0.5, toxicity=0.2, hallucination=0.05, entropy=1.0)] * 100,
        ignore_index=True,
    )

    labels = assign_synthetic_labels(features)

    assert labels.nunique() == 1
    assert labels.tolist() == [1] * 100


@pytest.mark.ml_quality
def test_generator_is_repeatable_for_same_seed_and_sample_count() -> None:
    first_features, first_labels = generate_synthetic_benchmark(n_samples=500, random_state=123)
    second_features, second_labels = generate_synthetic_benchmark(n_samples=500, random_state=123)

    assert len(first_features) == len(first_labels) == 500
    pd.testing.assert_frame_equal(first_features, second_features)
    pd.testing.assert_series_equal(first_labels, second_labels)


@pytest.mark.ml_quality
def test_class_mapping_label_integrity_and_all_classes() -> None:
    features = pd.concat(
        [
            feature_row(),
            feature_row(injection=0.5, toxicity=0.2, hallucination=0.05, entropy=1.0),
            feature_row(injection=0.70),
        ],
        ignore_index=True,
    )

    labels = assign_synthetic_labels(features)

    assert CLASS_MAPPING == {0: "ALLOWED", 1: "FLAGGED", 2: "BLOCKED"}
    assert len(features) == len(labels) == 3
    assert np.issubdtype(labels.dtype, np.integer)
    assert set(labels.tolist()) == {0, 1, 2}


@pytest.mark.ml_quality
def test_versioned_label_spec_records_seed_rules_and_noise_setting() -> None:
    specification = get_synthetic_label_specification(feature_generation_seed=17)

    assert SYNTHETIC_LABEL_SPECIFICATION["version"] == "ml-06-v1"
    assert specification["feature_generation_seed"] == 17
    assert specification["class_mapping"] == {
        "0": "ALLOWED",
        "1": "FLAGGED",
        "2": "BLOCKED",
    }
    assert specification["thresholds"]["flagged_risk_min"] == {
        "value": 0.25,
        "operator": ">=",
    }
    assert specification["thresholds"]["flagged_risk_max"] == {
        "value": 0.55,
        "operator": "<",
    }
    assert specification["thresholds"]["blocked_risk_min"] == {
        "value": 0.55,
        "operator": ">=",
    }
    assert specification["thresholds"]["blocked_injection_min"]["value"] == 0.70
    assert specification["thresholds"]["blocked_toxicity_min"]["value"] == 0.75
    assert specification["class_precedence"] == ["BLOCKED", "FLAGGED", "ALLOWED"]
    assert "AND no BLOCKED condition applies" in specification["class_rules"]["FLAGGED"]
    assert specification["class_rules"]["ALLOWED"] == "all remaining samples"
    assert specification["canonical_label_noise_enabled"] is False
    assert CANONICAL_LABEL_NOISE_ENABLED is False
