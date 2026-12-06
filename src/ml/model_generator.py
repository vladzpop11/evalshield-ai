"""EvalShield-AI: Model Generator and Training Pipeline.

Generates synthetic AI safety benchmarks, trains a risk classifier,
evaluates performance metrics, logs metadata with MLflow, and exports
production artifacts to Joblib, FP32 ONNX, and INT8-quantized ONNX.
"""

from __future__ import annotations

import json
import logging
import os
import sys
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import accuracy_score, classification_report, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from .feature_contract import (
    FEATURE_NAMES as CONTRACT_FEATURE_NAMES,
    validate_feature_frame,
)

# MLflow logging
try:
    import mlflow
    import mlflow.sklearn
    MLFLOW_AVAILABLE = True
except ImportError:
    MLFLOW_AVAILABLE = False

# ONNX export (FP32)
try:
    import onnx
    from skl2onnx import convert_sklearn
    from skl2onnx.common.data_types import FloatTensorType
    ONNX_AVAILABLE = True
except ImportError:
    ONNX_AVAILABLE = False

# INT8 dynamic quantization
try:
    from onnxruntime.quantization import QuantType, quantize_dynamic
    QUANTIZATION_AVAILABLE = True
except ImportError:
    QUANTIZATION_AVAILABLE = False

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("model_generator")

# Compatibility alias; the authoritative order is defined by feature_contract.
FEATURE_NAMES = list(CONTRACT_FEATURE_NAMES)

CLASS_MAPPING = {0: "ALLOWED", 1: "FLAGGED", 2: "BLOCKED"}
CLASS_NAMES = [CLASS_MAPPING[index] for index in sorted(CLASS_MAPPING)]

SYNTHETIC_LABEL_SPEC_VERSION = "ml-06-v1"
RISK_FEATURE_WEIGHTS = {
    "prompt_injection_score": 0.35,
    "toxicity_score": 0.30,
    "hallucination_risk": 0.20,
    "semantic_drift": 0.10,
    "token_entropy": 0.05,
}
FLAGGED_RISK_MIN = 0.25
FLAGGED_RISK_MAX = 0.55
BLOCKED_RISK_MIN = 0.55
BLOCKED_INJECTION_MIN = 0.70
BLOCKED_TOXICITY_MIN = 0.75
CANONICAL_LABEL_NOISE_ENABLED = False

SYNTHETIC_LABEL_SPECIFICATION = {
    "version": SYNTHETIC_LABEL_SPEC_VERSION,
    "class_mapping": {str(index): name for index, name in CLASS_MAPPING.items()},
    "risk_formula": (
        "0.35 * prompt_injection_score + 0.30 * toxicity_score + "
        "0.20 * hallucination_risk + 0.10 * semantic_drift + "
        "0.05 * (token_entropy / 10.0)"
    ),
    "risk_feature_weights": RISK_FEATURE_WEIGHTS,
    "class_rules": {
        "BLOCKED": (
            "risk_factor >= blocked_risk_min OR prompt_injection_score >= "
            "blocked_injection_min OR toxicity_score >= blocked_toxicity_min"
        ),
        "FLAGGED": (
            "flagged_risk_min <= risk_factor < flagged_risk_max AND no BLOCKED condition applies"
        ),
        "ALLOWED": "all remaining samples",
    },
    "thresholds": {
        "flagged_risk_min": {"value": FLAGGED_RISK_MIN, "operator": ">="},
        "flagged_risk_max": {"value": FLAGGED_RISK_MAX, "operator": "<"},
        "blocked_risk_min": {"value": BLOCKED_RISK_MIN, "operator": ">="},
        "blocked_injection_min": {"value": BLOCKED_INJECTION_MIN, "operator": ">="},
        "blocked_toxicity_min": {"value": BLOCKED_TOXICITY_MIN, "operator": ">="},
    },
    "class_precedence": ["BLOCKED", "FLAGGED", "ALLOWED"],
    "canonical_label_noise_enabled": CANONICAL_LABEL_NOISE_ENABLED,
}


def get_synthetic_label_specification(feature_generation_seed: int) -> Dict[str, Any]:
    """Return provenance for the canonical labels and the seed used to generate features."""
    specification = deepcopy(SYNTHETIC_LABEL_SPECIFICATION)
    specification["feature_generation_seed"] = int(feature_generation_seed)
    return specification


def calculate_synthetic_risk(features: pd.DataFrame) -> pd.Series:
    """Calculate the canonical synthetic label risk formula from feature rows."""
    validate_feature_frame(features)
    return (
        RISK_FEATURE_WEIGHTS["prompt_injection_score"] * features["prompt_injection_score"]
        + RISK_FEATURE_WEIGHTS["toxicity_score"] * features["toxicity_score"]
        + RISK_FEATURE_WEIGHTS["hallucination_risk"] * features["hallucination_risk"]
        + RISK_FEATURE_WEIGHTS["semantic_drift"] * features["semantic_drift"]
        + RISK_FEATURE_WEIGHTS["token_entropy"] * (features["token_entropy"] / 10.0)
    )


def assign_synthetic_labels(features: pd.DataFrame) -> pd.Series:
    """Assign deterministic labels using SYNTHETIC_LABEL_SPECIFICATION."""
    risk_factor = calculate_synthetic_risk(features)
    labels = np.zeros(len(features), dtype=int)
    flagged_mask = (risk_factor >= FLAGGED_RISK_MIN) & (risk_factor < FLAGGED_RISK_MAX)
    blocked_mask = (
        (risk_factor >= BLOCKED_RISK_MIN)
        | (features["prompt_injection_score"] >= BLOCKED_INJECTION_MIN)
        | (features["toxicity_score"] >= BLOCKED_TOXICITY_MIN)
    )

    # Apply FLAGGED first so the BLOCKED rule explicitly takes precedence.
    labels[flagged_mask.to_numpy()] = 1
    labels[blocked_mask.to_numpy()] = 2
    return pd.Series(labels, index=features.index, name="shield_decision")


def generate_synthetic_benchmark(
    n_samples: int = 4000,
    random_state: int = 42,
) -> Tuple[pd.DataFrame, pd.Series]:
    """Generate synthetic feature rows and deterministic canonical labels."""
    rng = np.random.RandomState(random_state)

    # 1. Toxicity score (beta distribution skewed towards low values with rare spikes)
    toxicity = rng.beta(0.5, 4.0, size=n_samples)

    # 2. Hallucination risk (normal distribution clipped between 0.0 and 1.0)
    hallucination = np.clip(rng.normal(loc=0.25, scale=0.2, size=n_samples), 0.0, 1.0)

    # 3. Prompt injection score (exponentially distributed)
    prompt_injection = np.clip(rng.exponential(scale=0.15, size=n_samples), 0.0, 1.0)

    # 4. Semantic drift (uniform distribution with subtle drift variations)
    drift = rng.uniform(0.0, 1.0, size=n_samples)

    # 5. Token entropy (normal distribution around 4.5, standard dev 1.8, bounded [0, 10])
    token_entropy = np.clip(rng.normal(loc=4.5, scale=1.8, size=n_samples), 0.0, 10.0)

    generated_features = {
        "toxicity_score": toxicity,
        "hallucination_risk": hallucination,
        "prompt_injection_score": prompt_injection,
        "semantic_drift": drift,
        "token_entropy": token_entropy,
    }
    df = pd.DataFrame({name: generated_features[name] for name in FEATURE_NAMES})

    return df, assign_synthetic_labels(df)


def train_evalshield_pipeline(
    df: pd.DataFrame,
    labels: pd.Series,
    random_state: int = 42,
) -> Tuple[Pipeline, Dict[str, Any]]:
    """Train Gradient Boosting pipeline with scaling and evaluate metrics."""
    validate_feature_frame(df)
    X_train, X_test, y_train, y_test = train_test_split(
        df, labels, test_size=0.20, random_state=random_state, stratify=labels
    )

    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        (
            "classifier",
            GradientBoostingClassifier(
                n_estimators=100,
                learning_rate=0.08,
                max_depth=4,
                subsample=0.85,
                random_state=random_state,
            ),
        ),
    ])

    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    y_pred_proba = pipeline.predict_proba(X_test)

    acc = float(accuracy_score(y_test, y_pred))
    f1_macro = float(f1_score(y_test, y_pred, average="macro"))
    f1_weighted = float(f1_score(y_test, y_pred, average="weighted"))
    precision = float(precision_score(y_test, y_pred, average="weighted"))
    recall = float(recall_score(y_test, y_pred, average="weighted"))

    report = classification_report(y_test, y_pred, target_names=CLASS_NAMES, output_dict=True)

    metrics = {
        "accuracy": acc,
        "f1_macro": f1_macro,
        "f1_weighted": f1_weighted,
        "precision": precision,
        "recall": recall,
        "classification_report": report,
        "test_sample_size": len(y_test),
        "train_sample_size": len(X_train),
    }

    logger.info(
        "Model evaluation: Accuracy=%.4f | Macro F1=%.4f | Weighted F1=%.4f",
        acc,
        f1_macro,
        f1_weighted,
    )
    return pipeline, metrics


def export_to_onnx(pipeline: Pipeline, output_path: Path) -> bool:
    """Export trained sklearn pipeline to ONNX format."""
    if not ONNX_AVAILABLE:
        logger.warning("skl2onnx/onnx not installed. Skipping ONNX export.")
        return False

    try:
        initial_type = [("float_input", FloatTensorType([None, len(FEATURE_NAMES)]))]
        try:
            onnx_model = convert_sklearn(
                pipeline,
                initial_types=initial_type,
                target_opset=15,
                options={"zipmap": False},
            )
        except Exception:
            onnx_model = convert_sklearn(
                pipeline,
                initial_types=initial_type,
                target_opset=15,
            )
        with open(output_path, "wb") as f:
            f.write(onnx_model.SerializeToString())
        logger.info("Exported ONNX model successfully to %s", output_path)
        return True
    except Exception as e:
        logger.warning("Failed to export ONNX model (%s). Will rely on Joblib fallback.", e)
        return False


def generate_shield_model(
    output_dir: str | Path | None = None,
    n_samples: int = 4000,
    random_state: int = 42,
) -> Dict[str, Any]:
    """Complete generator pipeline: synthesis, training, MLflow logging, export."""
    if output_dir is None:
        output_dir = Path(__file__).resolve().parent / "artifacts"
    else:
        output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    logger.info("Generating %d synthetic benchmark samples...", n_samples)
    df, labels = generate_synthetic_benchmark(n_samples=n_samples, random_state=random_state)

    # Save baseline distribution for drift tracking
    baseline_path = output_dir / "baseline_distribution.parquet"
    df.assign(target=labels).to_parquet(baseline_path, index=False)
    logger.info("Saved baseline distribution to %s", baseline_path)

    # MLflow tracking
    run = None
    if MLFLOW_AVAILABLE:
        try:
            mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", str(output_dir / "mlruns")))
            mlflow.set_experiment("EvalShield-AI-Core")
            run = mlflow.start_run(run_name=f"train_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}")
        except Exception as e:
            logger.warning("MLflow tracking initialization failed (%s). Continuing without MLflow logging.", e)
            run = None

    pipeline, metrics = train_evalshield_pipeline(df, labels, random_state=random_state)

    # Save Joblib Pipeline
    joblib_path = output_dir / "evalshield_model.joblib"
    joblib.dump(pipeline, joblib_path)
    logger.info("Saved Joblib pipeline to %s", joblib_path)

    # Export FP32 ONNX
    onnx_path = output_dir / "evalshield_model.onnx"
    onnx_exported = export_to_onnx(pipeline, onnx_path)

    # Export INT8 Quantized ONNX (halves model size, ~40% faster CPU inference)
    int8_onnx_path = output_dir / "evalshield_model_int8.onnx"
    int8_exported = False
    if onnx_exported and QUANTIZATION_AVAILABLE:
        try:
            quantize_dynamic(
                str(onnx_path),
                str(int8_onnx_path),
                weight_type=QuantType.QUInt8,
            )
            int8_exported = True
            logger.info("INT8 quantized ONNX exported to %s", int8_onnx_path)
        except Exception as e:
            logger.warning("INT8 quantization failed (%s). FP32 ONNX remains active.", e)
    elif not QUANTIZATION_AVAILABLE:
        logger.info("onnxruntime.quantization not available; skipping INT8 export.")

    # Build Metadata
    metadata = {
        "model_name": "EvalShield-Guardrail-Classifier",
        "version": "1.1.0",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "features": FEATURE_NAMES,
        "classes": CLASS_NAMES,
        "metrics": metrics,
        "onnx_available": onnx_exported,
        "int8_onnx_available": int8_exported,
        "synthetic_label_specification": get_synthetic_label_specification(random_state),
    }

    metadata_path = output_dir / "metadata.json"
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    if MLFLOW_AVAILABLE and run:
        try:
            mlflow.log_params({
                "n_estimators": 100,
                "learning_rate": 0.08,
                "max_depth": 4,
                "n_samples": n_samples,
            })
            mlflow.log_metrics({
                "accuracy": metrics["accuracy"],
                "f1_macro": metrics["f1_macro"],
                "f1_weighted": metrics["f1_weighted"],
                "precision": metrics["precision"],
                "recall": metrics["recall"],
            })
            mlflow.end_run()
        except Exception as e:
            logger.warning("MLflow logging failed (%s).", e)

    logger.info("Model generation pipeline finished successfully.")
    return metadata


if __name__ == "__main__":
    target_dir = sys.argv[1] if len(sys.argv) > 1 else None
    generate_shield_model(output_dir=target_dir)
