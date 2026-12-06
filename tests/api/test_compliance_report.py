"""Regression tests for truthful compliance/model reporting."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient

import src.api.main as api_main


ARTIFACT_METADATA_PATH = (
    Path(__file__).resolve().parents[2] / "src" / "ml" / "artifacts" / "metadata.json"
)
DEFAULT_SHADOW_STATS = object()


def load_artifact_metadata() -> dict[str, Any]:
    return json.loads(ARTIFACT_METADATA_PATH.read_text(encoding="utf-8"))


def make_router_stats(**overrides: Any) -> dict[str, Any]:
    stats = {
        "challenger_active": True,
        "shadow_traffic_rate": 1.0,
        "decision_agreement_rate": 0.9,
        "total_production_requests": 10,
        "shadow_evaluations_run": 10,
        "discrepancy_count": 1,
        "decision_mismatches": 1,
        "avg_champion_latency_ms": 4.25,
        "avg_challenger_latency_ms": 5.5,
    }
    stats.update(overrides)
    return stats


def install_report_dependencies(
    monkeypatch: pytest.MonkeyPatch,
    model_metadata: Any,
    shadow_stats: Any = DEFAULT_SHADOW_STATS,
    backend: str = "onnx_int8",
) -> None:
    engine = SimpleNamespace(
        backend=backend,
        feature_names=[
            "toxicity_score",
            "hallucination_risk",
            "prompt_injection_score",
            "semantic_drift",
            "token_entropy",
        ],
        get_metadata=lambda: {
            "classes": ["ALLOWED", "FLAGGED", "BLOCKED"],
            "model_metadata": model_metadata,
        },
    )
    router = SimpleNamespace(
        get_shadow_stats=lambda: (
            make_router_stats() if shadow_stats is DEFAULT_SHADOW_STATS else shadow_stats
        ),
    )
    monkeypatch.setattr(api_main, "get_engine", lambda: engine)
    monkeypatch.setattr(api_main, "get_router", lambda: router)


@pytest.mark.api
async def test_compliance_report_uses_actual_nested_model_metadata(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    metadata = load_artifact_metadata()
    install_report_dependencies(monkeypatch, metadata)

    async with AsyncClient(
        transport=ASGITransport(app=api_main.app),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/model/compliance-report")

    assert response.status_code == 200
    report = response.json()
    specs = report["model_architecture_and_specs"]
    metrics = metadata["metrics"]

    assert specs["classifier_family"] == "scikit-learn GradientBoostingClassifier"
    assert specs["training_estimator"] == "scikit-learn GradientBoostingClassifier"
    assert specs["active_inference_backend"] == "onnx_int8"
    assert specs["int8_onnx_available"] is True
    assert "int8_quantization_enabled" not in specs
    assert specs["artifact_metadata_estimator_identity"] == "NOT_RECORDED"
    assert "artifact metadata does not store estimator identity" in specs["model_family_source"]
    assert specs["pipeline"] == "StandardScaler followed by GradientBoostingClassifier"
    assert specs["metric_model"] == (
        "Scikit-learn training pipeline before ONNX export or quantization"
    )
    assert specs["total_generated_sample_count"] == 4_000
    assert specs["training_sample_count"] == metrics["train_sample_size"] == 3_200
    assert specs["test_sample_count"] == metrics["test_sample_size"] == 800
    assert specs["accuracy"] == metrics["accuracy"]
    assert specs["macro_f1"] == metrics["f1_macro"]
    assert specs["weighted_f1"] == metrics["f1_weighted"]
    assert specs["weighted_precision"] == metrics["precision"]
    assert specs["weighted_recall"] == metrics["recall"]
    assert specs["test_class_support"] == {
        class_name: int(class_metrics["support"])
        for class_name, class_metrics in metrics["classification_report"].items()
        if class_name in metadata["classes"]
    }
    assert specs["per_class_test_metrics"]["BLOCKED"]["support"] == 12
    assert specs["per_class_test_metrics"]["BLOCKED"]["recall"] == metrics[
        "classification_report"
    ]["BLOCKED"]["recall"]
    assert specs["avg_champion_latency_ms"] == 4.25
    assert "latency_p95_ms" not in specs
    assert report["human_oversight_and_shadow_telemetry"]["avg_challenger_latency_ms"] == 5.5
    assert report["compliance_status"] == "NOT_ASSESSED"
    assert report["adversarial_robustness_and_fuzzing"]["assessment_status"] == "NOT_ASSESSED"
    assert report["adversarial_robustness_and_fuzzing"]["automated_test_results"].startswith(
        "Not determined"
    )
    assert report["data_governance_and_drift_controls"]["population_stability_index"] == (
        "Not implemented in the API drift-check path"
    )
    governance = report["data_governance_and_drift_controls"]
    assert governance["zero_data_retention_policy"] == "NOT_DOCUMENTED"
    assert "default 0.05" in governance["drift_detection_method"]
    assert "0.001 to 0.20" in governance["drift_detection_method"]
    assert governance["baseline_distribution_format"] == (
        "Parquet training-baseline artifact generated from the repository's synthetic dataset"
    )
    assert "preferred_backend can change this order" in report[
        "human_oversight_and_shadow_telemetry"
    ]["failover_architecture"]
    assert report["explainability_and_decision_logic"]["scoring_formula"].find(
        "calibration has not been evaluated"
    ) >= 0
    assert "not model-derived" in report["explainability_and_decision_logic"][
        "explainability_attribution"
    ]
    assert "VERIFIED_PASS" not in response.text
    assert '"compliance_status":"COMPLIANT"' not in response.text


@pytest.mark.api
async def test_compliance_report_separates_int8_availability_from_active_backend(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    install_report_dependencies(
        monkeypatch,
        load_artifact_metadata(),
        backend="onnx",
    )

    async with AsyncClient(
        transport=ASGITransport(app=api_main.app),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/model/compliance-report")

    assert response.status_code == 200
    specs = response.json()["model_architecture_and_specs"]
    assert specs["int8_onnx_available"] is True
    assert specs["active_inference_backend"] == "onnx"


@pytest.mark.api
async def test_compliance_report_marks_unobserved_latency_and_agreement_as_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    install_report_dependencies(
        monkeypatch,
        load_artifact_metadata(),
        make_router_stats(
            total_production_requests=0,
            shadow_evaluations_run=0,
            discrepancy_count=0,
            decision_mismatches=0,
            decision_agreement_rate=1.0,
            avg_champion_latency_ms=0.0,
            avg_challenger_latency_ms=0.0,
        ),
    )

    async with AsyncClient(
        transport=ASGITransport(app=api_main.app),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/model/compliance-report")

    report = response.json()
    assert response.status_code == 200
    assert report["model_architecture_and_specs"]["avg_champion_latency_ms"] is None
    assert report["human_oversight_and_shadow_telemetry"]["decision_agreement_rate"] is None


@pytest.mark.api
@pytest.mark.parametrize("metadata", [None, {}, {"metrics": []}])
async def test_compliance_report_rejects_missing_or_malformed_metadata_safely(
    monkeypatch: pytest.MonkeyPatch,
    metadata: Any,
) -> None:
    install_report_dependencies(monkeypatch, metadata)

    async with AsyncClient(
        transport=ASGITransport(app=api_main.app),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/model/compliance-report")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Model reporting metadata is unavailable or invalid."
    }


@pytest.mark.api
@pytest.mark.parametrize(
    "field,value",
    [
        ("accuracy", float("nan")),
        ("f1_macro", float("inf")),
        ("precision", float("-inf")),
    ],
)
async def test_compliance_report_rejects_nonfinite_required_metrics(
    monkeypatch: pytest.MonkeyPatch,
    field: str,
    value: float,
) -> None:
    metadata = load_artifact_metadata()
    metadata["metrics"][field] = value
    install_report_dependencies(monkeypatch, metadata)

    async with AsyncClient(
        transport=ASGITransport(app=api_main.app),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/model/compliance-report")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Model reporting metadata is unavailable or invalid."
    }


@pytest.mark.api
@pytest.mark.parametrize(
    "field,value",
    [
        ("total_production_requests", -1),
        ("shadow_evaluations_run", -1),
        ("discrepancy_count", -1),
        ("decision_mismatches", -1),
        ("total_production_requests", True),
        ("shadow_evaluations_run", False),
        ("discrepancy_count", True),
        ("decision_mismatches", True),
    ],
)
async def test_compliance_report_rejects_invalid_shadow_counts(
    monkeypatch: pytest.MonkeyPatch,
    field: str,
    value: Any,
) -> None:
    install_report_dependencies(
        monkeypatch,
        load_artifact_metadata(),
        make_router_stats(**{field: value}),
    )

    async with AsyncClient(
        transport=ASGITransport(app=api_main.app),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/model/compliance-report")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Runtime reporting telemetry is unavailable or invalid."
    }


@pytest.mark.api
@pytest.mark.parametrize(
    "field,value",
    [
        ("shadow_traffic_rate", float("nan")),
        ("shadow_traffic_rate", float("inf")),
        ("shadow_traffic_rate", -0.01),
        ("shadow_traffic_rate", 1.01),
        ("decision_agreement_rate", float("nan")),
        ("decision_agreement_rate", float("inf")),
        ("decision_agreement_rate", -0.01),
        ("decision_agreement_rate", 1.01),
    ],
)
async def test_compliance_report_rejects_invalid_shadow_rates(
    monkeypatch: pytest.MonkeyPatch,
    field: str,
    value: float,
) -> None:
    install_report_dependencies(
        monkeypatch,
        load_artifact_metadata(),
        make_router_stats(**{field: value}),
    )

    async with AsyncClient(
        transport=ASGITransport(app=api_main.app),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/model/compliance-report")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Runtime reporting telemetry is unavailable or invalid."
    }


@pytest.mark.api
@pytest.mark.parametrize(
    "field,value",
    [
        ("avg_champion_latency_ms", float("nan")),
        ("avg_champion_latency_ms", float("inf")),
        ("avg_champion_latency_ms", -0.01),
        ("avg_challenger_latency_ms", float("nan")),
        ("avg_challenger_latency_ms", float("inf")),
        ("avg_challenger_latency_ms", -0.01),
    ],
)
async def test_compliance_report_rejects_invalid_shadow_latencies(
    monkeypatch: pytest.MonkeyPatch,
    field: str,
    value: float,
) -> None:
    install_report_dependencies(
        monkeypatch,
        load_artifact_metadata(),
        make_router_stats(**{field: value}),
    )

    async with AsyncClient(
        transport=ASGITransport(app=api_main.app),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/model/compliance-report")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Runtime reporting telemetry is unavailable or invalid."
    }


@pytest.mark.api
@pytest.mark.parametrize("shadow_stats", [None, [], {}])
async def test_compliance_report_rejects_invalid_shadow_telemetry_structure(
    monkeypatch: pytest.MonkeyPatch,
    shadow_stats: Any,
) -> None:
    install_report_dependencies(monkeypatch, load_artifact_metadata(), shadow_stats)

    async with AsyncClient(
        transport=ASGITransport(app=api_main.app),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/model/compliance-report")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Runtime reporting telemetry is unavailable or invalid."
    }


@pytest.mark.api
@pytest.mark.parametrize(
    "stats_overrides",
    [
        {"decision_mismatches": 2},  # More decision mismatches than discrepancies.
        {"discrepancy_count": 11},  # More discrepancies than completed evaluations.
        {"total_production_requests": 9},  # Fewer requests than completed shadow evaluations.
        {"decision_agreement_rate": 0.8},  # Does not match 1 - 1 / 10.
    ],
)
async def test_compliance_report_rejects_inconsistent_shadow_counts_and_agreement(
    monkeypatch: pytest.MonkeyPatch,
    stats_overrides: dict[str, Any],
) -> None:
    install_report_dependencies(
        monkeypatch,
        load_artifact_metadata(),
        make_router_stats(**stats_overrides),
    )

    async with AsyncClient(
        transport=ASGITransport(app=api_main.app),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/model/compliance-report")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Runtime reporting telemetry is unavailable or invalid."
    }


@pytest.mark.api
async def test_compliance_report_accepts_router_rounded_agreement_rate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    install_report_dependencies(
        monkeypatch,
        load_artifact_metadata(),
        make_router_stats(
            total_production_requests=7,
            shadow_evaluations_run=7,
            discrepancy_count=3,
            decision_mismatches=2,
            decision_agreement_rate=round(1.0 - 2 / 7, 4),
        ),
    )

    async with AsyncClient(
        transport=ASGITransport(app=api_main.app),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/model/compliance-report")

    assert response.status_code == 200
    assert response.json()["human_oversight_and_shadow_telemetry"][
        "decision_agreement_rate"
    ] == round(1.0 - 2 / 7, 4)


@pytest.mark.api
@pytest.mark.parametrize("mutation", ["class_list", "extra_class", "support_total"])
async def test_compliance_report_rejects_inconsistent_class_metadata(
    monkeypatch: pytest.MonkeyPatch,
    mutation: str,
) -> None:
    metadata = load_artifact_metadata()
    if mutation == "class_list":
        metadata["classes"] = ["ALLOWED", "FLAGGED"]
    elif mutation == "extra_class":
        metadata["metrics"]["classification_report"]["OTHER"] = {
            "precision": 0.0,
            "recall": 0.0,
            "f1-score": 0.0,
            "support": 0,
        }
    else:
        metadata["metrics"]["classification_report"]["BLOCKED"]["support"] = 11.0
    install_report_dependencies(monkeypatch, metadata)

    async with AsyncClient(
        transport=ASGITransport(app=api_main.app),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/model/compliance-report")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Model reporting metadata is unavailable or invalid."
    }


@pytest.mark.api
@pytest.mark.parametrize(
    "mutation",
    ["zero_training", "zero_test", "partition_support", "declared_generated_total", "optional_flag"],
)
async def test_compliance_report_rejects_invalid_count_relationships_and_optional_metadata(
    monkeypatch: pytest.MonkeyPatch,
    mutation: str,
) -> None:
    metadata = load_artifact_metadata()
    if mutation == "zero_training":
        metadata["metrics"]["train_sample_size"] = 0
    elif mutation == "zero_test":
        metadata["metrics"]["test_sample_size"] = 0
    elif mutation == "partition_support":
        metadata["metrics"]["test_sample_size"] = 799
    elif mutation == "declared_generated_total":
        metadata["total_generated_sample_count"] = 4_001
    else:
        metadata["int8_onnx_available"] = "yes"
    install_report_dependencies(monkeypatch, metadata)

    async with AsyncClient(
        transport=ASGITransport(app=api_main.app),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/model/compliance-report")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Model reporting metadata is unavailable or invalid."
    }


@pytest.mark.api
async def test_compliance_report_handles_absent_optional_artifact_flag(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    metadata = load_artifact_metadata()
    metadata.pop("int8_onnx_available")
    install_report_dependencies(monkeypatch, metadata)

    async with AsyncClient(
        transport=ASGITransport(app=api_main.app),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/model/compliance-report")

    assert response.status_code == 200
    assert response.json()["model_architecture_and_specs"]["int8_onnx_available"] is None


@pytest.mark.api
async def test_compliance_report_returns_the_existing_top_level_contract(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    install_report_dependencies(monkeypatch, load_artifact_metadata())

    async with AsyncClient(
        transport=ASGITransport(app=api_main.app),
        base_url="http://testserver",
    ) as client:
        response = await client.get("/model/compliance-report")

    assert response.status_code == 200
    report = response.json()
    assert {
        "frameworks",
        "report_generated_at",
        "system_identification",
        "risk_classification",
        "model_architecture_and_specs",
        "adversarial_robustness_and_fuzzing",
        "data_governance_and_drift_controls",
        "explainability_and_decision_logic",
        "human_oversight_and_shadow_telemetry",
        "compliance_status",
    } == set(report)
