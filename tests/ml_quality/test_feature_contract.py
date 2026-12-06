"""Integration tests for the shared structural feature contract."""

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from pydantic import ValidationError

from src.api.schemas import EvaluationRequest
from src.ml.feature_contract import (
    FEATURE_CONTRACT_VERSION,
    FEATURE_NAMES,
    FEATURE_SPECS,
    validate_feature_frame,
    validate_feature_mapping,
    validate_feature_vector,
)
from src.ml.feature_extractor import TextFeatureExtractor
from src.ml.inference import EvalShieldEngine
from src.ml.model_generator import generate_synthetic_benchmark
from src.ml import inference as inference_module


def valid_features():
    return {
        "toxicity_score": 0.1,
        "hallucination_risk": 0.2,
        "prompt_injection_score": 0.3,
        "semantic_drift": 0.4,
        "token_entropy": 5.0,
    }


def test_contract_defines_versioned_unique_order_and_feature_metadata():
    assert FEATURE_CONTRACT_VERSION == "evalshield-feature-v1"
    assert FEATURE_NAMES == (
        "toxicity_score",
        "hallucination_risk",
        "prompt_injection_score",
        "semantic_drift",
        "token_entropy",
    )
    assert len(FEATURE_SPECS) == 5
    assert len(set(FEATURE_NAMES)) == 5
    assert [spec.position for spec in FEATURE_SPECS] == list(range(5))
    for spec in FEATURE_SPECS:
        assert "training DataFrame float64" in spec.numeric_type
        assert "inference tensor float32" in spec.numeric_type
        assert spec.bounds_inclusive is True
        assert spec.minimum == 0.0
        assert spec.maximum == (10.0 if spec.name == "token_entropy" else 1.0)
        assert spec.missing_value_policy
        assert spec.inference_default is not None
        assert spec.api_metric_default is None
        assert spec.clipping_behavior
        assert spec.inference_semantics
        assert spec.training_generation_semantics
        assert spec.semantic_limitations
    assert "Independent" in FEATURE_SPECS[0].training_generation_semantics
    assert "not derived from text" in FEATURE_SPECS[0].semantic_limitations


@pytest.mark.parametrize(
    "bad_value",
    [float("nan"), float("inf"), float("-inf"), -0.01, 1.01, True, "0.5", 10**1000],
)
def test_mapping_validation_rejects_nonfinite_wrong_type_and_out_of_range_values(bad_value):
    features = valid_features()
    features["toxicity_score"] = bad_value
    with pytest.raises(ValueError):
        validate_feature_mapping(features)


def test_mapping_validation_rejects_missing_and_unexpected_features():
    features = valid_features()
    features.pop("toxicity_score")
    with pytest.raises(ValueError, match="Missing required features"):
        validate_feature_mapping(features)
    features["toxicity_score"] = 0.1
    features["target"] = 1
    with pytest.raises(ValueError, match="Unexpected features"):
        validate_feature_mapping(features)


def test_vector_validation_checks_count_and_numpy_numeric_values():
    assert validate_feature_vector(np.asarray([0.1, 0.2, 0.3, 0.4, 5.0], dtype=np.float32))
    with pytest.raises(ValueError, match="exactly 5"):
        validate_feature_vector([0.1] * 4)
    with pytest.raises(ValueError, match="finite"):
        validate_feature_vector([0.1, 0.2, 0.3, 0.4, math.nan])


def test_training_frame_validation_enforces_authoritative_column_order():
    frame = pd.DataFrame([valid_features()], columns=FEATURE_NAMES)
    validate_feature_frame(frame)
    with pytest.raises(ValueError, match="exactly match contract order"):
        validate_feature_frame(frame[list(reversed(FEATURE_NAMES))])


def test_generator_uses_contract_order_and_preserves_seeded_output():
    first_features, first_labels = generate_synthetic_benchmark(n_samples=32, random_state=17)
    second_features, second_labels = generate_synthetic_benchmark(n_samples=32, random_state=17)
    assert tuple(first_features.columns) == FEATURE_NAMES
    pd.testing.assert_frame_equal(first_features, second_features)
    pd.testing.assert_series_equal(first_labels, second_labels)


def test_extractor_output_order_ranges_and_empty_defaults_are_preserved():
    extractor = TextFeatureExtractor()
    extracted = extractor.extract_features("", "")
    assert tuple(extracted) == FEATURE_NAMES
    assert extracted == {
        "toxicity_score": 0.0,
        "hallucination_risk": 0.1,
        "prompt_injection_score": 0.0,
        "semantic_drift": 0.0,
        "token_entropy": 4.5,
    }
    assert all(
        FEATURE_SPECS[index].minimum <= extracted[name] <= FEATURE_SPECS[index].maximum
        for index, name in enumerate(FEATURE_NAMES)
    )


def test_inference_vector_uses_contract_order_and_rejects_invalid_mapping():
    engine = object.__new__(EvalShieldEngine)
    engine.feature_names = FEATURE_NAMES
    unordered = dict(reversed(list(valid_features().items())))
    vector = engine._extract_feature_vector(unordered)
    np.testing.assert_array_equal(vector, np.asarray([0.1, 0.2, 0.3, 0.4, 5.0], dtype=np.float32))
    assert vector.dtype == np.float32
    with pytest.raises(ValueError, match="Unexpected features"):
        engine._extract_feature_vector({**valid_features(), "extra": 1.0})


def test_api_schema_keeps_existing_feature_ranges():
    EvaluationRequest(
        toxicity_score=1.0,
        hallucination_risk=0.0,
        prompt_injection_score=0.0,
        semantic_drift=1.0,
        token_entropy=10.0,
    )
    with pytest.raises(ValidationError):
        EvaluationRequest(
            toxicity_score=1.01,
            hallucination_risk=0.0,
            prompt_injection_score=0.0,
            semantic_drift=0.0,
            token_entropy=5.0,
        )


def test_prebuilt_joblib_and_available_onnx_backends_accept_contract_input():
    artifacts_dir = Path(__file__).resolve().parents[2] / "src" / "ml" / "artifacts"
    valid = valid_features()

    joblib_engine = EvalShieldEngine(artifacts_dir=artifacts_dir, preferred_backend="sklearn_joblib")
    joblib_result = joblib_engine.predict(valid)
    assert joblib_engine.backend == "sklearn_joblib"
    assert joblib_result["backend"] == "sklearn_joblib"

    if not inference_module.ORT_AVAILABLE:
        pytest.skip("onnxruntime is not installed")
    for preferred_backend, artifact_name in (
        ("onnx", "evalshield_model.onnx"),
        ("onnx_int8", "evalshield_model_int8.onnx"),
    ):
        if not (artifacts_dir / artifact_name).is_file():
            pytest.skip(f"optional artifact {artifact_name} is unavailable")
        engine = EvalShieldEngine(artifacts_dir=artifacts_dir, preferred_backend=preferred_backend)
        assert engine.backend == preferred_backend
        input_shape = engine.ort_session.get_inputs()[0].shape
        assert input_shape[-1] == len(FEATURE_NAMES)
        result = engine.predict(valid)
        assert result["backend"] == preferred_backend
