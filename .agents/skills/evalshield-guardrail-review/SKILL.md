---
name: evalshield-guardrail-review
description: Review EvalShield-AI changes for regressions in safety decisions, sensitive-data handling, inference, and API boundaries. Use alongside the generic code-review skill when a change touches these areas.
---

# EvalShield Guardrail Review

Review changes against the behavior this repository promises. Use this as a domain checklist alongside `awesome-code-review`; do not repeat generic style or maintainability advice.

## Trace the affected path

- For text evaluation, follow input through `UnicodeSanitizer`, PII detection/redaction, feature extraction, inference, and the response. Check whether offsets and values still refer to the correct text after normalization or masking.
- For model decisions, preserve the relationship among class probabilities, risk score, heuristic violations, and the final `shield_decision`. A severe heuristic violation must not be silently weakened by model output.
- For shadow evaluation, the champion result remains authoritative and returns without waiting for challenger work. Challenger failures, saturation, or latency must not change the client response.
- For streaming and batch routes, check that each item receives the same applicable validation, redaction, limits, and decision behavior as the single-item path.

## Sensitive data and adversarial input

- Verify that PII and credential matches are masked before any response or log that should not contain raw values. Detection metadata should not include matched secrets.
- Check the Unicode canonicalization path for zero-width characters, compatibility forms, and mapped homoglyphs. Changes to canary checks should still compare canonicalized values safely.
- Treat user text as hostile input. Look for bypasses in prompt-injection signals, red-team mutations, validation, and error messages; do not assume normal ASCII input.
- When changing redaction patterns or spans, check overlapping matches, deterministic selection, and whether offsets remain valid for the source string.

## API boundaries and operations

- `/health` is the unauthenticated health route. Other API operations use the central bearer-auth dependency when authentication is enabled; production mode requires a valid configured key.
- Preserve bounded request bodies, admission limits, and bounded expensive work. A rejected or overloaded request must not leave a slot held or a worker queued indefinitely.
- CORS allows only explicitly configured exact origins and is not an authentication mechanism.
- Recalibration, compliance reporting, metrics, and red-team routes can expose sensitive operational capabilities or information; check their authentication and response contents when touched.

## Evidence and reporting

- Read the relevant implementation and tests before raising a finding. Useful suites include `tests/ml_quality/test_unicode_canary.py`, `test_pii_detector.py`, `test_model_behavior.py`, `test_champion_challenger.py`, and `tests/api/test_auth.py`, `test_request_limits.py`, and `test_execution_admission.py`.
- Report only a concrete regression introduced by the diff. Include the affected path, the observable failure, and a specific correction. Phrase uncertain assumptions as questions.
- For risk-boundary changes, identify the behavior that must be covered by an appropriate regression test; do not infer that a test passed unless it was run.
