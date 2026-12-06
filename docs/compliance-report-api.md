# Compliance-Report API: Current Contract and Migration Note

`GET /model/compliance-report` returns selected implementation facts and
runtime telemetry. It is not a compliance assessment. The report names NIST
AI RMF and the EU AI Act as frameworks, but does not assess alignment with
either framework, assign a regulatory risk tier, or establish legal
compliance. Its `compliance_status` is always `NOT_ASSESSED`; adversarial
robustness and prohibited-practices assessments are also reported as
`NOT_ASSESSED`.

The report does not determine production readiness. It reports model metrics
from artifact metadata when that metadata passes validation; those metrics
identify a synthetic benchmark and stratified held-out test partition. The
checked-in artifacts have not been verified as having `ml-06-v1` label
provenance, so these values must not be interpreted as independently validated
real-world safety performance. The report also states that probability
calibration has not been evaluated and that its feature attribution uses fixed
heuristic weights rather than model-derived attribution. See
[`model_generator.py`](../src/ml/model_generator.py) and the
[dataset contract](ml-dataset-contract.md) for the corresponding limitations.

## Response shape

The response retains these top-level fields:

- `frameworks`
- `report_generated_at`
- `system_identification`
- `risk_classification`
- `model_architecture_and_specs`
- `adversarial_robustness_and_fuzzing`
- `data_governance_and_drift_controls`
- `explainability_and_decision_logic`
- `human_oversight_and_shadow_telemetry`
- `compliance_status`

In the current Pydantic response schema, `model_architecture_and_specs` is a
typed `ModelArchitectureAndSpecsResponse`, rather than an unrestricted
dictionary. It requires `active_inference_backend` (`str`).
`int8_onnx_available` is optional and nullable (`bool | null`, default `null`).
The model allows additional fields, so the route currently includes further
report details without fully typing their nested structure. Consumers should
not assume those additional properties are a stable, strictly validated
schema unless they are added to the formal response model.

The route currently includes these additional model-spec fields:

- Classifier and training-estimator descriptions, estimator provenance, and
  pipeline description.
- Evaluation dataset, metric partition, and metric model descriptions.
- Generated, training, and test sample counts; test support by class; accuracy,
  macro/weighted F1, weighted precision/recall, and per-class test metrics.
- `avg_champion_latency_ms` and a `latency_statistic` description.

Latency behavior changed: the former `latency_p95_ms` value is no longer
returned. `avg_champion_latency_ms` is the arithmetic mean observed by champion
runtime telemetry, and is `null` when there have been no production requests.
It is not a percentile or a service-level guarantee. Challenger mean latency
and decision-agreement telemetry are likewise `null` when no shadow evaluation
has been observed.

The route validates model metadata and shadow telemetry before returning a
report. Invalid or unavailable model-report metadata produces HTTP 503 with a
sanitized detail; invalid or unavailable telemetry also produces HTTP 503.
Request-body validation is not relevant to this GET response. The schema
requires all listed top-level fields and constrains `compliance_status` to the
single literal `NOT_ASSESSED`.

## Consumer migration

This response change is not backward compatible for consumers that expect a
former compliance status (`COMPLIANT`, `PROVISIONALLY_COMPLIANT`, or
`NON_COMPLIANT`), treat the nested model-spec object as the old unrestricted
shape, or read removed fields such as `int8_quantization_enabled` and
`latency_p95_ms`. Consumers should:

1. Accept only `NOT_ASSESSED` as the current compliance status and avoid
   interpreting framework names as an assessment result.
2. Read `active_inference_backend` and nullable `int8_onnx_available` from the
   typed model-spec object.
3. Replace percentile assumptions with `avg_champion_latency_ms`, handling
   `null` as “no observation available”; do not compare this mean to an old
   p95 threshold.
4. Treat the other model-spec fields as report details, not a fully versioned
   nested schema.

The application currently exposes the route at `/model/compliance-report` and
identifies itself as version `1.3.0`; the repository does not establish a
separate API-versioning mechanism for this response change. A versioning or
consumer-migration decision is required before a development release that
promises compatibility to existing external clients. No compatibility claim
is made here.

## Evidence and limits

The implementation is in
[`src/api/main.py`](../src/api/main.py) and the response models are in
[`src/api/schemas.py`](../src/api/schemas.py). The report is an implementation
summary, not certification, legal advice, an independent audit, or evidence of
real-world model performance.
