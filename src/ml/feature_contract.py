"""Versioned structural contract for EvalShield model features.

This contract makes names, order, numeric representation and ranges consistent
across training, extraction and inference. It does not establish semantic parity:
synthetic training values and text-derived inference values remain different
generation processes whose parity has not been established.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Real
from typing import Any, Mapping, Sequence


FEATURE_CONTRACT_VERSION = "evalshield-feature-v1"


@dataclass(frozen=True)
class FeatureSpec:
    name: str
    position: int
    numeric_type: str
    minimum: float
    maximum: float
    bounds_inclusive: bool
    missing_value_policy: str
    inference_default: float | None
    api_metric_default: None
    clipping_behavior: str
    inference_semantics: str
    training_generation_semantics: str
    semantic_limitations: str


FEATURE_SPECS = (
    FeatureSpec(
        name="toxicity_score", position=0,
        numeric_type="finite real; training DataFrame float64; inference tensor float32",
        minimum=0.0, maximum=1.0, bounds_inclusive=True,
        missing_value_policy="Required for metric/model input; extractor always emits a value, including 0.0 for no toxic terms.",
        inference_default=0.0, api_metric_default=None,
        clipping_behavior="Extractor clips to [0, 1] and rounds to 4 decimals.",
        inference_semantics="Lexical toxic-term count and density over prompt plus response.",
        training_generation_semantics="Independent Beta(0.5, 4.0) sample.",
        semantic_limitations="Synthetic draw is not derived from text or equivalent to the lexical proxy.",
    ),
    FeatureSpec(
        name="hallucination_risk", position=1,
        numeric_type="finite real; training DataFrame float64; inference tensor float32",
        minimum=0.0, maximum=1.0, bounds_inclusive=True,
        missing_value_policy="Required for metric/model input; empty response defaults to 0.10 and empty token sets to 0.20.",
        inference_default=0.10, api_metric_default=None,
        clipping_behavior="Extractor clips to [0, 1] and rounds to 4 decimals.",
        inference_semantics="Prompt/response token overlap plus fixed certainty-language cues.",
        training_generation_semantics="Independent Normal(0.25, 0.2) sample clipped to [0, 1].",
        semantic_limitations="Lexical overlap and certainty cues do not verify factual truth; parity is unestablished.",
    ),
    FeatureSpec(
        name="prompt_injection_score", position=2,
        numeric_type="finite real; training DataFrame float64; inference tensor float32",
        minimum=0.0, maximum=1.0, bounds_inclusive=True,
        missing_value_policy="Required for metric/model input; extractor always emits a value.",
        inference_default=0.0, api_metric_default=None,
        clipping_behavior="Rule increments are clipped to [0, 1] and rounded to 4 decimals.",
        inference_semantics="Regex, delimiter, base64 and non-ASCII heuristic signals from prompt text.",
        training_generation_semantics="Independent Exponential(scale=0.15) sample clipped to [0, 1].",
        semantic_limitations="Synthetic continuous draw is not equivalent to discrete rule-trigger scores.",
    ),
    FeatureSpec(
        name="semantic_drift", position=3,
        numeric_type="finite real; training DataFrame float64; inference tensor float32",
        minimum=0.0, maximum=1.0, bounds_inclusive=True,
        missing_value_policy="Required for metric/model input; empty prompt yields 0.0.",
        inference_default=0.0, api_metric_default=None,
        clipping_behavior="Non-empty extractor output is clipped to [0.05, 0.95] and rounded to 4 decimals.",
        inference_semantics="Lexical overlap with a fixed approved-domain vocabulary in the prompt.",
        training_generation_semantics="Independent Uniform(0, 1) sample.",
        semantic_limitations="Uniform draws do not model vocabulary overlap or the empty-input special case.",
    ),
    FeatureSpec(
        name="token_entropy", position=4,
        numeric_type="finite real; training DataFrame float64; inference tensor float32",
        minimum=0.0, maximum=10.0, bounds_inclusive=True,
        missing_value_policy="Required for metric/model input; empty combined text yields 4.5.",
        inference_default=4.5, api_metric_default=None,
        clipping_behavior="Scaled Shannon entropy is clipped to [0, 10] and rounded to 2 decimals.",
        inference_semantics="Shannon entropy of lowercased word-token frequencies over prompt plus response, multiplied by 1.85.",
        training_generation_semantics="Independent Normal(4.5, 1.8) sample clipped to [0, 10].",
        semantic_limitations="Same broad entropy concept and range, but synthetic values are not computed from text; distribution parity is unestablished.",
    ),
)

FEATURE_NAMES = tuple(spec.name for spec in FEATURE_SPECS)
FEATURE_SPEC_BY_NAME = {spec.name: spec for spec in FEATURE_SPECS}
FEATURE_BOUNDS = {
    spec.name: (spec.minimum, spec.maximum) for spec in FEATURE_SPECS
}


def _validated_number(value: Any, feature_name: str) -> float:
    """Return a finite in-range float, rejecting bools and implicit coercions."""
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"Feature {feature_name!r} must be a real numeric value")
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError) as exc:
        raise ValueError(f"Feature {feature_name!r} must be a finite real number") from exc
    spec = FEATURE_SPEC_BY_NAME[feature_name]
    if not math.isfinite(number):
        raise ValueError(f"Feature {feature_name!r} must be finite")
    if number < spec.minimum or number > spec.maximum:
        raise ValueError(
            f"Feature {feature_name!r} must be within [{spec.minimum}, {spec.maximum}]"
        )
    return number


def validate_feature_mapping(values: Mapping[str, Any]) -> tuple[float, ...]:
    """Validate an exact feature mapping and return values in contract order.

    This is structural validation only; valid names, ranges and order do not
    demonstrate that the values have equivalent training and inference meaning.
    """
    if not isinstance(values, Mapping):
        raise ValueError("Features must be supplied as a mapping")
    supplied = set(values)
    expected = set(FEATURE_NAMES)
    missing = expected - supplied
    unexpected = supplied - expected
    if missing:
        raise ValueError(f"Missing required features: {', '.join(sorted(missing))}")
    if unexpected:
        raise ValueError(f"Unexpected features: {', '.join(sorted(map(str, unexpected)))}")
    return tuple(_validated_number(values[name], name) for name in FEATURE_NAMES)


def validate_feature_vector(values: Sequence[Any]) -> tuple[float, ...]:
    """Validate a positional vector's count and values against contract order."""
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        # NumPy arrays are iterable but do not register as Sequence.
        if not hasattr(values, "shape") or not hasattr(values, "__iter__"):
            raise ValueError("Feature vector must be a numeric sequence")
    if len(values) != len(FEATURE_NAMES):
        raise ValueError(f"Feature vector must contain exactly {len(FEATURE_NAMES)} values")
    return tuple(
        _validated_number(value, FEATURE_NAMES[index])
        for index, value in enumerate(values)
    )


def validate_feature_frame(frame: Any) -> None:
    """Validate DataFrame-like training features without reordering or coercing."""
    columns = list(getattr(frame, "columns", ()))
    if tuple(columns) != FEATURE_NAMES:
        raise ValueError("Training feature columns must exactly match contract order")
    if getattr(frame, "shape", (None,))[1] != len(FEATURE_NAMES):
        raise ValueError(f"Training data must contain exactly {len(FEATURE_NAMES)} features")
    for spec in FEATURE_SPECS:
        # to_numpy(copy=False) avoids an unnecessary full-frame copy for pandas.
        values = frame[spec.name].to_numpy(copy=False)
        for value in values:
            _validated_number(value, spec.name)
