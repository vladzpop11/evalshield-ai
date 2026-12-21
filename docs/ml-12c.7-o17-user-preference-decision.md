# ML-12C.7 — O17 User Preference Decision

**Document status: USER PREFERENCE RECORDED — NOT FORMAL POLICY APPROVAL**
**Scope:** O17 only. No other decision or implementation is changed.

## O17 question

> Should intentionally absent expected responses be permitted as a separately declared scenario-specification state, and if so, what policy governs the resulting evaluation outcome?

## User-selected preference

**Selected option: C — Defer.**

The user directs that intentional absence not be introduced as a supported scenario-specification state at this stage. Keep current behavior unchanged and revisit only when a concrete scenario consumer and evaluation requirement have been identified.

Missing required expected-response content must continue to be classified as `UNCLASSIFIABLE`, in accordance with D6.

This is the user’s product-level preference for O17. It is not formal policy approval, governance approval, a schema decision, or implementation authorization.

## Distinctions preserved

This preference does not collapse separate lifecycle facts:

1. Expected response required but missing or unspecified: under D6, `UNCLASSIFIABLE`.
2. Expected response intentionally absent by design: not introduced as a supported state at this stage.
3. Generation attempt failed: an attempt/report outcome, not proof that expected-response content was intentionally absent.
4. Generation succeeded with an empty output: an observed generation result; it does not prove intentional abstention.
5. Intentional model abstention: requires observable output or independently recorded evaluation evidence; an empty string alone is insufficient.
6. Truncated, lost, or unavailable output: missing evidence in the relevant lifecycle domain, not a fabricated abstention or specification intent.

No new label or rationale follows from an empty expected-response string.

## Consequences and safeguards

- Current scenario specification and dataset-contract behavior remain unchanged; no intentional-absence state or response-state field is added.
- D6 remains in force for missing required expected-response content.
- All eight historical missing-response variants remain `UNCLASSIFIABLE` with their existing `missing_expected_response` rationale. No historical assignment is revised.
- No schema, registry, policy, dataset, fixture, or implementation change is authorized.
- Policy v2 remains unapproved and unsupported. The approved-policy allowlist remains empty, and scenario records remain training-ineligible.
- Any later proposal must identify the concrete consumer and evaluation requirement, distinguish specification intent from generation and observed-output states, and receive separate policy, scenario, contract, and governance review as applicable.

## Remaining authority and next action

The product-level preference is recorded as **defer**. If a concrete consumer and evaluation requirement arise, the policy owner and relevant scenario, evaluation, and contract owners should assess whether a distinct state is needed and define its consequences. Any policy rule or contract change requires its own review and approval. The repository does not establish that the user is the policy owner or governance approver.

**Next action:** retain current behavior; reopen O17 only when the stated consumer and evaluation requirement exist.
