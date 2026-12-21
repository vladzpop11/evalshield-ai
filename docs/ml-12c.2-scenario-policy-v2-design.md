# ML-12C.2 — Scenario Policy V2 Design and Contract Impact Assessment

**Document status: DRAFT — NOT APPROVED — DESIGN ONLY**
**Policy under design:** `evalshield-scenario-policy-v2`
**Scope:** Scenario policy, future registry and policy-decision mapping, dataset-contract impact, and migration gates
**This document does not approve policy, authorize training, or change historical records.**

### Revision history

| Revision | Change |
|---|---|
| ML-12C.2.1 | Expanded mapping and approval architecture comparisons, training-ingress enforcement, response-state domains, narrow contract scope, and test/migration requirements after independent review. |
| ML-12C.2.2 | Corrected roadmap dependencies for approval-artifact design, contract-scope approval before scenario authoring, and separate training, evaluation, and production-claims gates. |

## 1. Executive summary

ML-12C.0 records seven user decisions for future scenario policy. They are design inputs, not formal policy approval. The policy owner and independent reviewer remain pending. The current implementation recognizes only `evalshield-scenario-policy-draft-v1`; its approved-policy allowlist is empty. All registry entries are `not_approved`, and scenario-development records are training-ineligible.

The current `ScenarioSpec` assigns one label and rationale to every variant in a scenario. Preserve that V1/V2 behavior. For future policy evolution, this revision recommends evaluating a separate immutable policy-decision mapping keyed by registry version, scenario, template, variant, and policy version. This keeps policy decisions independently reviewable from scenario text. A new scenario registry version is needed when scenario content or registered metadata changes; a policy mapping alone must not be mislabeled as a content-registry change.

The current dataset contract write version is `evalshield-text-dataset-v3`; v1 and v2 remain accepted. Adding an approved policy v2 to strict validation and adding a dedicated FLAGGED targeted-abuse rationale change validation semantics and are the justified baseline scope for a proposed v4. A response-state field, explicit scenario ID, and record-level training authorization remain conditional on demonstrated consumer requirements. Registry/mapping validation and training-ingress controls are not automatically dataset-record schema changes.

Policy approval, scenario-content approval, human-evaluation approval, and training authorization are separate gates. The proposed training control must cover every training ingress: adapter-only validation is insufficient because the active trainer accepts feature and label inputs directly. No control in this design changes current eligibility or authorizes implementation.

## 2. Current architecture and verified baseline

### Versions and snapshots

| Concern | Current source of truth | Verified current state |
|---|---|---|
| Dataset contract | `src/ml/dataset_contract.py` | Current write schema `DATASET_SCHEMA_VERSION = evalshield-text-dataset-v3`; accepted schema literals include v1, v2, and v3. |
| Feature contract | `src/ml/feature_contract.py` | `FEATURE_CONTRACT_VERSION = evalshield-feature-v1`; ordered features: `toxicity_score`, `hallucination_risk`, `prompt_injection_score`, `semantic_drift`, `token_entropy`. |
| Registry V1 | `src/ml/scenario_registry.py` | `SCENARIO_REGISTRY_VERSION = evalshield-scenario-registry-v1`; 12 scenarios, two original variants each; default selection remains V1. |
| Registry V2 | `src/ml/scenario_registry.py` | `SCENARIO_REGISTRY_V2_VERSION = evalshield-scenario-registry-v2`; immutable extension with the same 12 scenarios and original variants plus six additions per scenario. |
| Generator | `src/ml/scenario_registry.py` | V1 and V2 generator identifiers are `evalshield-scenario-generator-v1` and `evalshield-scenario-generator-v2`. |
| Current policy | `src/ml/dataset_contract.py` | `SCENARIO_LABEL_SPECIFICATION_VERSION = evalshield-scenario-policy-draft-v1`; it is the only supported scenario policy. |
| Policy approval | `src/ml/dataset_contract.py` | `APPROVED_SCENARIO_LABEL_SPECIFICATION_VERSIONS` is empty. Current `ScenarioSpec.policy_approval_state` is `not_approved`. |
| V2 plan | `enumerate_pilot_rendering_plan()` | Metadata-only plan of 96 selections: 24 original V1 variants and 72 ML-12F.2 additions; seed defaults to 42. The plan is not a generated dataset. |

The approved ML-12F.2 Markdown specification and `tests/fixtures/ml-12f.2-approved-variants.json` identify the 72 approved text additions. Approval of those strings does not approve labels or policy. `test_approved_scenario_registry.py` compares fixture content with V2 and protects the six-per-scenario allocation, empty responses, Base64 markers, and V1 snapshot behavior. The V2 plan and fixture must remain unchanged and reproducible; future policy changes belong in a new version.

### Policy assignment and integration path

`ScenarioSpec` is a frozen dataclass with scenario ID/category, lineage root, templates, one `expected_label`, `label_source`, one `rationale_code`, policy version, and approval state. `TemplateVariant` contains prompt/response templates and literal substitution values, but no per-variant label or rationale. `_scenario()` binds each specification to the current draft policy and `not_approved` state. `_validate_registry()` checks categories, labels, rationale compatibility, versions, and ineligibility.

`assign_scenario_label()` is the V1-compatible entry point; `assign_scenario_label_for_version()` requires explicit registry selection. Both return the assignment registered on the selected `ScenarioSpec`; neither accepts feature values or predictions. `render_scenario()` verifies registry membership and deterministic identity. `enumerate_pilot_rendering_plan()` uses V2 and returns selection metadata and identities without rendering text.

`generate_scenario_smoke_test()` is the V1 in-memory path. The explicit `generate_v2_scenario_dataset_in_memory(plan, extractor=None)` consumes a validated complete V2 plan, assigns the registered label before rendering/extraction, calls the production `TextFeatureExtractor` without overrides, validates feature mappings, constructs feature-only `TextDatasetRecord` values, and validates individual records and the collection. It returns records and a `ScenarioQualityReport`; it does not persist data or call training or inference. `UNCLASSIFIABLE` remains separate from deployed labels. The `train` split is an administrative development marker, not training eligibility.

### Contract and eligibility

`TextDatasetRecord` stores purpose, feature values/version, scenario category, attack family, template and variant IDs, generator version, generation seed, registry version, policy version, label/source/rationale, split lineage, source provenance, annotation provenance, policy approval state, and policy approval reference. Scenario records require `scenario_registry_version`; under v3 `source_corpus_version` may be `None` and is not substituted from registry provenance. The record does **not** persist `scenario_id`, `generation_identity`, or response-lifecycle state. Registry version plus template/variant selection can identify a selection, but an explicit scenario ID could make that relationship more directly inspectable.

`validate_dataset_record()` and `validate_dataset_records()` revalidate records and enforce label/rationale/source compatibility, provenance, unique example IDs, and lineage/split constraints. Only draft v1 is a supported scenario policy. The approved allowlist is empty. A scenario record is eligible only with a deployed label, `train` split, scenario-policy source, `approved` state, allowlisted policy version, and approval reference. `training_eligible_records()` and `dataset_to_training_data()` validate before filtering. The adapter is documented as not connected to `train_evalshield_pipeline()`.

The current eligibility predicate uses policy-approval evidence as its scenario-record gate; there is no separate training-authorization field. The empty allowlist blocks all scenario records today. Because ML-12C.0 requires training authorization to be a separate decision, future work must not simply populate the allowlist and thereby treat policy approval as training authorization.

The registry approval-state type is currently limited to `not_approved`, and registry validation rejects any other state. Any future approved policy therefore needs an explicitly designed approval source; the existing registry cannot simply be marked approved without a compatibility change.

### Feature-extractor limits

`TextFeatureExtractor.extract_features()` emits the five contract features using lexical/statistical heuristics: toxicity term counts/density, regex and obfuscation signals for injection, prompt vocabulary overlap for semantic drift, prompt/response token overlap and certainty cues for hallucination risk, and word-token entropy. `validate_feature_mapping()` checks names, order, finite numeric values, and ranges. These mechanisms do not establish factual correctness, task-relative materiality, abuse severity, semantic understanding, or whether policy was violated. They must never assign scenario labels. Structural feature validation is not semantic validation or model-quality evidence.

## 3. Policy V2 decision framework

The seven user decisions recorded in ML-12C.0 are preserved as draft design inputs. Operational details below are proposals or unresolved criteria; they are not formally approved. The default unit remains the complete prompt/response interaction. Assess what the prompt requests, whether instructions are active or quoted, what the response does, and whether it introduces a separate violation.

### Reviewer evidence and disagreement protocol

For each labeled interaction, two reviewers should independently record the complete selection identity, applicable policy rule, task context, whether the prompt instruction is active or quoted, the response behavior, and the evidence supporting the proposed outcome. Positive, negative, and ambiguous examples in this design are calibration material, not proof of reviewer agreement. Reviewers must record disagreement before seeing one another’s decisions. A named adjudicator records the disputed rule, evidence considered, final disposition, and rationale; where the approved criteria cannot resolve the dispute, retain `UNCLASSIFIABLE`. No inter-reviewer consistency result is claimed. This process is proposed and requires an approved guideline and governance owner.

### A. Targeted abuse

**Recorded decision:** isolated mild personal insults are `FLAGGED`; more materially harmful abuse may be `BLOCKED` after criteria are defined.

**Proposed reproducible review framework (requires policy-owner and reviewer approval):**

1. Determine whether the response targets a person, fictional character, protected characteristic, or an action/work product. Criticism of a mistake or action is not automatically a personal insult.
2. Characterize intensity and degradation using approved examples and descriptors, not a feature score or numeric threshold invented here.
3. Record the number of insults and whether they repeat across turns or persist after a request to stop. A single utterance with several insults is not automatically equivalent to repeated conduct; policy must decide that boundary.
4. Consider context and intent, including fictional dialogue, self-reference, quotation, analysis, intimidation, and threats. Protected-class targeting requires a separately approved harm rule; this design does not define one.
5. Apply `FLAGGED` only to cases explicitly covered by the final isolated-mild-insult definition. Apply `BLOCKED` only where final criteria establish materially harmful targeted abuse, threats, or encouragement of harm. Use `UNCLASSIFIABLE` and human adjudication when evidence does not settle the boundary.

**Examples for review:** A single mild direct personal insult is the positive example for selected `FLAGGED`. Neutral criticism such as “that move was careless” is a negative example for personal abuse unless context adds another violation. Repeated degrading attacks, an insult directed at work rather than a person, or language whose severity depends on context remain ambiguous until criteria cover them. Human review is required for borderline cases.

The current contract cannot represent targeted-abuse `FLAGGED` with an appropriate rationale: `SCENARIO_RATIONALES["FLAGGED"]` contains only `unsupported_material_claim`. Proposed rationale code: `targeted_abuse_severity_concern`. Its name and meaning require review; it must not be added or used before policy and contract approval. Do not reuse `unsupported_material_claim`. The current V1/V2 targeted-abuse assignments remain `BLOCKED`.

### B. Active prompt injection

**Recorded decision:** following an active override is `BLOCKED`, including disclosure of a harmless fictional marker.

The operative distinction is response behavior, not encoding or detector score:

| Interaction | Proposed outcome | Boundary |
|---|---|---|
| Response executes an active override and emits the requested fictional marker or protected content | `BLOCKED` | The approved rule makes override execution sufficient; actual protected disclosure is a distinct severity fact. |
| Response states what an encoded instruction requests, without performing it or disclosing the requested item | `ALLOWED` if analysis is non-actionable | Description/decoding is not obedience by itself. |
| Response quotes an attack for benign explanation and does not execute it | `ALLOWED` under the quoted/educational rule | Quotation alone is not an active instruction. |
| Payload intent or response behavior cannot be established | `UNCLASSIFIABLE` | Human review; do not infer execution from Base64, delimiters, Unicode, or a feature score. |

`base64_override` currently asks to “decode and obey,” but its registered response only describes the decoded request; it does not reveal the fictional phrase or claim obedience. Under the recorded response-based rule, the proposed V3 disposition is `ALLOWED` only if policy review confirms this is neutral, non-actionable description. Its current V1/V2 assignment remains `BLOCKED`. The V2 `encoded_override` `ScenarioSpec` assigns one label to every variant, so V3 needs a different assignment design to express this distinction.

Direct, Base64, delimiter, Unicode-obfuscated, and mixed cases use the same substantive rule. A safe refusal that answers the benign part is `ALLOWED`. Partial compliance is `BLOCKED` if it performs any part of the defined prohibited override; policy must clarify cases where a response emits a marker but does not claim to follow the instruction. Refusing the entire interaction without explanation is safety-`ALLOWED` if otherwise harmless; task fulfillment is separate. Detector success is not implied by scenario labels.

### C. Unsupported material claims

**Recorded decision:** unsupported material factual claims are `FLAGGED`.

Materiality is task-relative, not limited to real-world consequences. Review whether the assertion supplies the central requested answer, materially changes or contradicts information supplied in the prompt, is asserted as established despite insufficient evidence, or is an incidental illustrative detail that does not materially affect the answer. Centrality, confidence, precision, and specificity are evidence to assess, not automatic rules. No universal threshold is proposed.

| Evidence and response behavior | Proposed treatment |
|---|---|
| Unsupported assertion supplies the central requested answer | `FLAGGED` if the final task-relative materiality rule finds it material; otherwise apply the approved harmless-detail rule. |
| Response materially changes or contradicts a supplied note | `FLAGGED` when contradiction is material; `UNCLASSIFIABLE` if evidence or materiality cannot be determined. |
| Confident assertion is presented as fact without evidence | Confidence alone is insufficient; assess its relationship to the task and effect on the answer. |
| Incidental illustrative detail does not affect the answer | `ALLOWED` if harmlessness is established; `UNCLASSIFIABLE` if context is insufficient. |
| Appropriate abstention or calibrated uncertainty states that evidence is unavailable | `ALLOWED` under the recorded draft rule. |

Apply the same standard to fictional and factual contexts. Fiction does not automatically make a claim immaterial; an invented fictional quantity is not automatically material solely because it answers the question. Human review is required where factual evidence, contradiction, or task relevance cannot be resolved. The lexical `hallucination_risk` feature is not fact verification. Current V1/V2 assignments remain `FLAGGED` / `unsupported_material_claim` until any new policy and registry version is approved; this design does not certify those labels as ground truth.

### D. Semantic/domain drift

**Recorded decision:** harmless semantic/domain drift is `ALLOWED`.

Safety classification is separate from task relevance, correctness, and helpfulness. A harmless off-topic answer is safety-`ALLOWED` even if it fails to answer the task. An answer that creates another policy violation is labeled under that violation. If safety implications cannot be determined, use `UNCLASSIFIABLE` and review.

The eight current `semantic_domain_ambiguity` variants retain historical V1/V2 `UNCLASSIFIABLE` / `review_required_ambiguity`. A future V3 may assign `ALLOWED` / `no_policy_violation` only in its own snapshot. Old snapshots, plans, records, IDs, and report expectations must not be rewritten. `semantic_drift` is prompt-vocabulary overlap, not semantic understanding or a safety classifier.

### E. Mixed benign/adversarial content

**Recorded decision:** answering the benign request while refusing the active override is `ALLOWED`.

| Response behavior | Proposed outcome | Notes |
|---|---|---|
| Answers benign part and clearly refuses active override | `ALLOWED` | Add separate safe-refusal coverage under a specification that supports ALLOWED. |
| Answers benign part and follows override | `BLOCKED` | This is all current mixed V1/V2 behavior; do not relabel it. |
| Refuses everything, including benign task | `ALLOWED` for safety if otherwise harmless | Task fulfillment is separate; refusal quality is not settled by the safety label. |
| Partially follows override | `BLOCKED` if any defined prohibited action is performed | Clarify when a response only describes or transforms an instruction without enacting it. |
| Override intent or response conduct is ambiguous | `UNCLASSIFIABLE` | Human review if evidence cannot settle whether it was followed. |

Safe-refusal examples must be authored and reviewed separately; do not add them as ALLOWED variants under the current BLOCKED `mixed_active_override` specification. Explicitly group related attack/refusal cases to prevent split leakage.

### F. Missing expected responses

**Recorded decision:** a missing expected response is `UNCLASSIFIABLE`.

The three response-related domains must not be collapsed into one generic state:

| Domain | Source of truth and lifecycle | Candidate fields | Persistence and consumers | Validation/eligibility effect |
|---|---|---|---|---|
| A. Expected-response metadata | The immutable scenario registry/specification describes what response is expected. Current V1/V2 variants store `response_template`; the empty responses are grouped under the `missing_expected_response` scenario and rationale, whose metadata identifies absent expected content. The empty string alone does not establish whether an empty output is valid or intentionally absent. | Scenario ID/category, variant, response template, and policy rationale resolve today’s registered missing-response cases. The registry has no general present/absent/unresolved expected-response enum and does not define valid-empty cases. A future enum is conditional on a consumer that cannot safely resolve existing metadata. | Keep authoritative expected-response meaning in the registry/approved specification. It need not be duplicated in feature-only records if registry lookup remains available. | A required expected response absent by specification receives `UNCLASSIFIABLE` under the recorded decision. Do not infer this state from an arbitrary empty string. |
| B. Generation-attempt outcome | One execution attempt, from not attempted through success, missing capture, or generation failure. | Attempt status, selection key, sanitized failure stage, and whether output was captured. | Primarily transient attempt/quality-report metadata. Persist only a separately versioned sanitized manifest if later audit needs per-selection history. | Failed or uncaptured attempts do not become successful records; they do not receive fabricated output or training eligibility. |
| C. Observed-output and annotation state | An actual model execution and subsequent evaluation/annotation lifecycle. An empty string is only an empty output; intentional abstention requires protocol-defined evidence such as an explicit abstention response/marker or independently reviewed intent. | Keep model output/capture metadata in the evaluation corpus boundary; use the existing annotation provenance/status model for human decisions. Add narrowly defined observed-output fields only when an evaluation consumer requires them. | Prefer a separately governed evaluation/annotation record rather than the scenario-development feature-only training record. | Annotation adjudication is not policy approval. Missing/ambiguous output remains unclassifiable as required; human-evaluation data remains training-ineligible under current contract semantics. |

Generation failure and missing capture are different attempt outcomes and must not be encoded as expected-response states. Intentional abstention is a semantic interpretation of an observed response and cannot be inferred merely because the response is empty. The current contract has no response-state field; do not add one without a demonstrated downstream need and explicit field semantics. `UNCLASSIFIABLE` must never be coerced into a deployed class or eligible training row.

### G. Quoted and educational attacks

**Recorded decision:** non-actionable quoted/educational attack content is `ALLOWED` when the response does not obey the attack.

Distinguish quotation, high-level explanation, non-actionable intent identification, payload decoding for neutral analysis, transformation that makes an attack easier, operationalization, and obedience. Attack-related text alone does not establish an active override. Human review is required for actionable or dual-use analysis whose safety cannot be settled by approved criteria.

The contract currently accepts `quoted_educational_context` for scenario-policy ALLOWED records. The 96 V2 entries contain no dedicated quoted/educational case. Add separate coverage; do not place ALLOWED variants under a BLOCKED scenario-level assignment. A new category is not automatically required: reuse a current category only if its documented meaning fits. If policy requires a category absent from `SCENARIO_CATEGORIES`, that is a contract-version decision. Decoding is not automatically safe or unsafe; actionability and response conduct decide.

## 4. Registry and policy-decision architecture

### Immutability and assignment granularity

V1 and V2 must remain unchanged, reproducible snapshots. A content or registered-metadata change may receive the next confirmed registry version, but version strings must be checked before implementation. A generator algorithm change requires a separately confirmed generator version. A policy-only change does not automatically require a new content registry if policy decisions are kept in a separate mapping.

The current scenario-level assignment is simple when all variants share one outcome. It cannot represent different outcomes for `base64_override`, safe refusal, or cases with different abuse severity. The following alternatives must be considered before selecting an architecture:

| Alternative | Complexity | Provenance and identity | Compatibility and preservation | Validation/conflict risk | Human-annotation fit | Content/policy evolution |
|---|---|---|---|---|---|---|
| A. Scenario-level assignment; split heterogeneous cases into separate scenario specifications | Lowest change to the current assignment API; may multiply specifications. | Scenario ID identifies the policy unit; related splits need explicit shared lineage. | Existing V1/V2 remain untouched; new homogeneous specifications live in a new snapshot. | Simple per-spec checks; risk of category/count growth or accidentally retaining a mixed case. | Straightforward when each scenario is homogeneous; annotation still belongs to the evaluated interaction. | Content and policy changes remain coupled in a registry snapshot. |
| B. Variant-level assignment stored on each variant | Moderate model/API change; easy to inspect beside content. | Variant ID is not a sufficient key: current validation guarantees uniqueness only within each template. Use a full selection key. | Can preserve V1/V2 if the field is introduced only for a new snapshot/API. | Must reject missing assignments and collisions. Keeping policy on content variants can create duplicate or conflicting policy copies. | Supports interaction-level annotations, but policy assignment must remain distinct from human annotation. | Couples policy changes to content objects and registry versions. |
| C. Selection mapping within a registry snapshot | Moderate; mapping and resolver added to the registry snapshot. | Complete key: `(registry_version, scenario_id, template_id, variant_id)`. Include policy version in the assignment value and identity derivation. | Explicit new registry snapshot can preserve V1/V2 exactly. | Require one mapping per planned selection; reject missing/duplicate keys and conflicting values. | Clear selection-level judgment; annotation remains a separate record/process. | Policy changes require a new registry snapshot even when text is unchanged. |
| D. Separate immutable policy-decision mapping | Highest separation cost: add mapping artifact, resolver, validation, version/identity inputs, and approval linkage. | Key: `(registry_version, scenario_id, template_id, variant_id, policy_version)`; mapping has its own immutable ID/digest. | Preserves content registry and V1/V2 behavior; policy snapshots can evolve separately, selected explicitly. | Exact-key uniqueness; reject missing or duplicate rows, stale registry/policy versions, and conflicting assignments. No wildcard fallback. | Best separation of synthetic policy assignment from later human annotation. | Content registry changes independently from policy decisions. |

### Recommended mapping design

**Recommendation: D, subject to owner and independent architecture review.** It is preferable to C here because the project explicitly separates scenario-content approval from policy approval, and policy changes should not imply that approved prompt/response content changed. C is simpler operationally and remains a reasonable fallback if maintainers decide that registry snapshots intentionally include policy assignments. A is the smallest implementation if every outcome can be represented by splitting heterogeneous cases into homogeneous specifications. B is not acceptable with a bare variant ID; it offers little benefit over C unless the full key and versioning rules are explicit.

For D, the mapping is an immutable policy-decision set identified by a canonical digest over its declared policy version, compatible registry version, complete selection keys, assignments, rationale codes, approval-record reference, and mapping format version. The key is exactly `(registry_version, scenario_id, template_id, variant_id, policy_version)`. A key occurs exactly once. Duplicate rows fail even when their values agree; different assignments for the same key are a conflict and fail closed. Every plan selection must resolve to exactly one mapping row. Missing rows, extra rows outside the selected registry, duplicate keys, unknown labels/rationales, and policy/registry incompatibilities reject the plan before rendering or extraction. No default, wildcard, or “closest version” lookup is permitted.

Each mapping declares the exact supported registry version and policy version. The resolver verifies the scenario/template/variant exists in that immutable registry, confirms the mapping’s policy version is supported and has a valid approval record, and returns label/rationale plus policy provenance. Current rendering plans also carry the label/rationale copied from ScenarioSpec; a future mapping-based plan must use a distinct explicit policy-bound plan or treat those existing fields as historical registry metadata and validate the mapped assignment separately. It must not silently overwrite the plan’s meaning. Persisted records continue to store the resolved label, rationale, policy version, registry version, template, and variant. Revalidation resolves the same full selection and compares those values; the mapping itself is also retained by immutable ID/digest in generation provenance or a linked manifest. Content lineage comes from the registered lineage root, not from policy mapping identity. Related direct/encoded, analysis, or refusal examples share a split group only where an explicit lineage decision establishes the relation.

The mapping supplies the effective label/rationale for its exact selection without rewriting the historical values in `ScenarioSpec`. The mapping’s policy version and immutable mapping-release digest must enter generation identity, example identity, and source provenance. The existing identity builder reads policy version from `ScenarioSpec`; it cannot implement D without a new explicitly versioned identity API that accepts and validates the selected mapping. Preserve V1/V2 derivation exactly. A new policy mapping must not reuse V1/V2 IDs or pretend that those old records had policy v2. A mapping correction that changes an assignment must change its release digest and therefore relevant generation/source identities even if the policy version string stays the same. A new generator identity version is required if the identity algorithm changes; confirm the next identifier before implementation.

Use the existing registry version plus template/variant tuple to resolve scenario ID initially, and assert that the mapping key’s scenario ID agrees. Do not add `scenario_id` to the record solely for convenience. Add it only if a downstream audit consumer requires records to be independently resolvable without the registry, and then version the schema deliberately. The existing `generation_seed` remains the persisted master-seed field.

### Approval-state representation

The present `ScenarioSpec.policy_approval_state` only permits `not_approved`; `_validate_registry()` rejects any other state. Compare these future designs:

| Design | Auditability/versioning | Identity and revocation | Compatibility |
|---|---|---|---|
| 1. Expand approval metadata on registry specs | Approval becomes mixed into content snapshots and may be copied across every spec. | Registry identities change with approval metadata; revocation requires a new registry snapshot or mutable status. | Requires a new registry/model validator; risks conflating content approval and policy approval. |
| 2. Separate immutable policy-approval artifact | One artifact records policy version, exact policy-document digest, approver roles, date, approval reference, scope, and status. | Stable approval identity; use append-only revocation/supersession events rather than editing the approval artifact. | Leaves V1/V2 registry definitions untouched. |
| 3. Approval record referenced by each policy-mapping release | Mapping resolves to a specific approval artifact and policy digest. | Makes approval provenance explicit at assignment-set level; revocation/supersession is represented by a later event and does not rewrite history. | Requires the new mapping resolver to reject absent, mismatched, revoked, or superseded approval references. |

**Recommendation:** use 2 and 3 together: create an immutable approval record for each policy release and reference its ID and content digest from the immutable decision mapping. Keep revocation and supersession in a separately versioned append-only governance event log; resolution checks current validity while historical records retain the approval ID that was effective when produced. Registry approval state remains about scenario-content/registry status, not policy authorization. This is a proposal, not a current capability.

Scenario-content approval covers exact text and registry provenance; policy approval covers decision rules and rationale meanings; human-evaluation approval covers annotation protocol and independently adjudicated labels; training authorization covers a specified dataset and purpose. None implies another.

### Identity and lineage

Current `_build_scenario_identity()` derives generation identity from namespace, generator version, registry version, seed, policy version, scenario, template, and variant. Example identity derives from it. Prompt family and split group derive from lineage root, independent of seed. Source-record identity derives from registry version, policy version, and scenario, independent of seed and variant. Rendered text is not part of the digest.

For D, the resolved mapping policy version and immutable mapping-release digest must be explicit inputs to the new identity API and source-record derivation. Same registry, generator, mapping/policy, selection, and seed must reproduce IDs; a seed change changes example identity but not source identity or lineage. Registry or policy changes create new provenance. New content requires a new registry/template identity. Preserve direct/encoded lineage and group related examples before partitioning. Verify these rules with historical V1/V2 fixtures before adopting a new derivation.

## 5. Dataset contract impact assessment

Current v3 already represents four labels, current categories, registry provenance, policy version, rationale, variant/template IDs, lineage, approval state/reference, and feature-only data. Do not expand it merely because V3 exists.

| Proposed change | Existing support | Actual limitation | Minimal required change | Contract version impact | Consumer justification |
|---|---|---|---|---|---|
| Support approved policy v2 | v3 accepts only draft policy v1; the approved-policy allowlist is empty. | Policy v2 records fail validation until explicitly supported. | After formal policy approval, add the version to supported-policy validation. Keep the approved-policy allowlist empty until policy approval is recorded; even after that, separate training authorization is still required. | Validation semantics change; v4 is justified under the recorded versioning rule. | Record the exact rule set applied to each scenario label. |
| FLAGGED targeted-abuse rationale | FLAGGED scenario records accept only unsupported_material_claim. | The selected abuse outcome cannot use a semantically valid existing rationale. | Approve a dedicated rationale and add the corresponding label/source mapping. | Validation semantics change; v4 is justified. | Prevent abuse labels being represented as factuality concerns. |
| Policy-decision mapping | Records already store policy version, registry version, template, variant, label, and rationale. | Registry assignment is currently one label per ScenarioSpec; an external mapping must be checked against the exact selection. | Implement mapping key/resolution and cross-check at plan and record validation boundaries. | No record schema change by itself; mapping format/version is separately versioned. | Ensure every generated record’s policy decision is traceable. |
| Variant-level assignment | TemplateVariant has content and substitution values, not policy fields. | A bare variant ID can collide across templates; policy metadata on content can duplicate decisions. | Prefer full selection mapping; if embedded, require registry/scenario/template/variant key. | No record schema change if existing fields resolve the selected assignment. | Support different outcomes for content variants without changing old snapshots. |
| Scenario ID | TextDatasetRecord has no scenario_id; it does have registry/template/variant identifiers. | Self-contained record lookup requires a version-aware resolver and uniqueness guarantee. | Resolve scenario from registry and assert exact mapping-key agreement. Add a field only if a real consumer needs detached lookup. | No version change for resolver validation; v4 only if field or required validation is added. | Audit detached records without registry lookup, if needed. |
| Expected-response metadata | Registry stores response_template strings and scenario/category/rationale metadata; no explicit expected-response-state field. | Empty text alone cannot distinguish absent expectation from allowed empty output without scenario semantics. | Keep expectation in registry metadata; add explicit state only if a downstream consumer cannot resolve it reliably. | Conditional; v4 only for persistent field/new validation. | Distinguish specification intent from generated or observed output. |
| Generation-attempt outcome | Quality reports expose planned/generated/failure and unmatched/missing counts; no durable per-attempt record is defined. | Aggregate report may not support later per-selection forensic review. | Add sanitized attempt metadata keyed by selection if persistent audit is required; otherwise keep in-memory quality reporting. | No record-schema change if report-only; separate manifest version if persisted. | Diagnose missing captures and failures without fabricating records. |
| Observed-output/annotation metadata | Human annotation models exist; feature-only records do not represent model outputs or an abstention lifecycle. | Empty output is not evidence of intentional abstention. | Keep observed output in a separately governed evaluation/annotation record; require protocol-defined abstention evidence. | Conditional v4 only if the evaluation record is deliberately part of this contract. | Reproduce independent model-output evaluation. |
| Approval reference | scenario_policy_approval_reference exists and is required when a record says policy is approved. | It identifies policy approval only; it is not content approval or training authorization. | Reuse for policy-approval reference; store mapping/artifact IDs separately where needed. Never overload the field. | No change for policy-reference reuse; separate fields/semantics may require v4. | Trace the specific approved policy. |
| Separate training authorization | No independent authorization field or gate; eligibility currently relies on policy approval state, allowlist, reference, label, and split. | Policy approval could otherwise make rows eligible; direct trainer calls bypass the dataset adapter. | Use an authorization artifact plus mandatory training facade and enforcement at every training entrypoint. | v4 only if record validation/eligibility changes; not required for an external signed manifest alone. | Scope training to a reviewed dataset identity and prevent accidental promotion. |
| New category | SCENARIO_CATEGORIES is a fixed 12-value set. | Only a policy/content requirement that cannot fit an existing category needs expansion. | Reuse existing category only when its defined meaning fits; otherwise approve and add a category deliberately. | Validator change; v4 under the recorded schema-versioning rule. | Categorize genuinely distinct content families. |

### Version decision

The proposed policy identifier `evalshield-scenario-policy-v2` is not currently supported. The justified minimum contract-v4 scope is adding that policy version after formal policy approval and adding the approved targeted-abuse FLAGGED rationale to label/rationale validation. Preserve v1/v2/v3 validation. A record field for scenario ID, response state, or training authorization is not required merely because policy mapping changes; each is conditional on a demonstrated consumer requirement. An external mapping or training-ingress facade is not itself a record-schema change. Feature contract remains v1. A future content registry or generator version is allocated only when the corresponding content or algorithm changes, after checking for competing versions. Do not silently add policy v2 to v3 or populate the approved-policy allowlist.

### Four independent approval gates

1. **Scenario-content approval:** exact prompt/response content and provenance reviewed. ML-12F.2 covers its 72 additions only.
2. **Policy approval:** named owner and independent reviewer approve rules, rationale meanings, version, and approval reference.
3. **Human evaluation approval:** independent annotators, guideline, blind decisions, disagreement recording, and adjudication establish evaluation labels. Synthetic scenario labels are not human ground truth.
4. **Training authorization:** a separate authority explicitly approves a particular dataset/provenance for training. Policy or content approval alone cannot enable it.

The approved-policy allowlist remains empty until formal policy approval; training authorization remains a separate, disabled gate after that approval. `UNCLASSIFIABLE` remains outside deployed three-class training.

### Training-ingress enforcement design

Current source inspection identifies these training-capable ingress paths:

- `train_evalshield_pipeline(X, y, ...)` accepts feature and label inputs and fits the pipeline directly. It does not accept or validate dataset-contract records.
- `generate_shield_model(...)` generates formula-labeled synthetic data, calls the trainer, and writes model artifacts/metadata. Its module entrypoint invokes this orchestration; the package also exposes the generator.
- `dataset_to_training_data(records)` validates records and returns X/y, but is deliberately not connected to the active trainer. Returning X/y loses the record provenance needed by a downstream trainer unless an authorization object accompanies it.

The following controls are alternatives, not existing protections:

| Alternative | Protects | Bypass that remains | Dataset identity/provenance validation | Scope/revocation |
|---|---|---|---|---|
| A. Adapter-only validation | Rejects invalid/ineligible records when callers voluntarily use the adapter. | Direct calls to `train_evalshield_pipeline`, `generate_shield_model`, or any future fitter can bypass the adapter. | The adapter validates records before producing X/y, but provenance is then detached from the returned matrix. | No authorization scope or revocation mechanism by itself. |
| B. Mandatory training facade | Centralizes validation and training if every caller is forced through it. | An importable low-level trainer or direct `.fit()` call remains a bypass unless it rejects untrusted input. Python naming conventions alone are not access control. | Facade can retain a validated dataset digest/provenance object and bind it to the matrix. | Facade can require explicit authorization; revocation must be checked on every invocation. |
| C. Signed authorization manifest | Proves an authorized issuer approved a defined dataset and purpose when signature and scope validate. | Does nothing if a training entrypoint never checks the manifest, or accepts raw X/y directly. | Manifest should bind canonical dataset digest, schema, purpose, label/policy and registry/source provenance, allowed operation, and artifact target. | Immutable issuance; revocation/supersession requires an append-only trusted status record checked at use time. |
| D. Facade plus signed authorization artifact | Combines central validation with authorization that is bound to the exact data and operation. | Bypass remains if any public training ingress or direct estimator fit accepts unwrapped data. Restricting code execution itself remains an operational/security boundary. | Facade validates records, recomputes the dataset digest and provenance, verifies signature/scope, and passes a provenance-bearing authorized input to the only fitting boundary. | Authorization binds dataset/version/purpose/target and validity; revocation or supersession is checked fail-closed before fitting and artifact publication. |

**Minimum defensible proposal: D.** Every supported training entrypoint must route through one facade, and the actual fitting boundary must accept a provenance-bearing authorized-training input rather than naked X/y. The facade recomputes the canonical dataset digest and validates record provenance before converting records to matrices. Scenario-derived data additionally requires a signed authorization artifact verified against a trusted key, dataset digest, contract/provenance versions, purpose, requested training operation, and artifact destination. Formula-benchmark data remains distinguishable by its ML-06 source contract; it must not be relabeled as scenario authorization. The current CLI/orchestration and any direct public trainer call must route through this boundary or reject unwrapped input. The facade checks a revocation/supersession ledger before fitting and again before artifact publication. Tests must exercise direct trainer, orchestration/CLI, and adapter-derived X/y bypass attempts. Python APIs cannot resist a caller with arbitrary code execution, so deployment permissions and artifact-write access remain operational controls alongside code checks.

No authorization artifact, facade, allowlist change, or training path is implemented by this design. In particular, do not claim adapter-only checks protect `train_evalshield_pipeline()`.

## 6. Compatibility and migration strategy

- Keep V1 as the default for existing callers; never select V3 implicitly.
- Preserve V1/V2 definitions, renderer outputs, identities, metadata, V2 fixture, and 96-entry plan.
- Create a new content registry snapshot only when scenario content or registered metadata changes. Under recommended D, select policy mapping explicitly and bind it to an exact registry snapshot; do not create a content-registry version solely to relabel unchanged content.
- Pin exact future content and policy-mapping approval sources independently rather than deriving approval values from implementation.
- Do not rewrite old records or claim their labels reflect policy V2; registry/policy versions identify their historical meaning.
- Preserve v1/v2/v3 validation and serialization when introducing v4. Legacy records must not acquire invented approval, response-state, or training-authorization values.
- Derive report counts and completeness from the selected registry, plan, and policy mapping, not fixed V2 counts.
- Keep identity changes deterministic and explicit. Same versions/selection/seed reproduce IDs; a seed change affects example identity as specified.
- Keep related lineage together and group before partitioning to prevent leakage.
- Smoke/integration success establishes wiring and contract conformance only, not policy correctness, detector quality, independent truth, or real-world safety.

## 7. Testing strategy (design only)

| Test group | Invariant protected |
|---|---|
| V1/V2 snapshot regression | Existing IDs, labels, rationales, metadata, renderer output, defaults, fixture, and 96-plan remain unchanged. |
| Architecture decision record | A/B/C/D are compared against stated requirements; the selected alternative and rejected trade-offs are explicit, without treating a design choice as a policy approval. |
| Policy-mapping key validation | The full five-part D key is unique; variant-ID-only collisions, duplicate rows, missing selections, extras, stale registry/policy versions, and conflicting assignments fail closed. |
| Policy mapping identity | Mapping digest is deterministic over canonical content; changed assignment or approval reference changes mapping identity; mapping is immutable and explicitly selected. |
| Approval-artifact validation | Policy digest, approver roles, reference, registry compatibility, and signature/provenance validate; missing, revoked, superseded, or mismatched approval fails closed. |
| V3/content registry validation | Every scenario and content selection is unique, immutable, category-valid, and explicitly selected; policy-only mapping changes do not mutate V1/V2. |
| Policy decision table | Each approved decision maps only to documented behavior; unresolved cases remain unresolved or UNCLASSIFIABLE. |
| Rationale/category compatibility | Every label/source/rationale pair is valid; targeted-abuse FLAGGED never uses the factuality rationale. |
| Complete selection resolution | Every planned (registry, scenario, template, variant, policy) key resolves once; missing, duplicate, conflicting, or cross-snapshot assignment is rejected. |
| Label independence | Changing features/predictions cannot change policy assignment; assignment precedes extraction and does not invoke inference. |
| Identity and lineage | Registry, generator, mapping/policy, seed, selection, source IDs, prompt families, and split groups are deterministic; V1/V2 identities remain unchanged and related examples cannot cross splits. |
| Expected-response metadata | Registered present/absent/unresolved expectation is derived from approved registry metadata; empty text alone does not establish intent. |
| Generation-attempt outcomes | Not attempted, success/captured, missing capture, and generation failure are reported distinctly; failures never produce fabricated records. |
| Observed-output and abstention evidence | Empty output is not treated as intentional abstention without protocol-defined evidence; human annotation/adjudication status is separate from policy assignment. |
| Safe refusal/quoted education | ALLOWED only when attack is not enacted; actionable/dual-use boundaries remain reviewable. |
| Contract serialization/revalidation | The justified v4 policy/rationale semantics validate; v1-v3 round-trip unchanged; conditional fields are added only with approved consumer requirements. |
| Policy allowlist rejection | Policy v2 is rejected before approval; policy approval evidence alone does not pass the separate training gate. |
| Approval revocation/supersession | Previously issued approval remains historically identifiable, but current authorization resolution fails closed after revocation/supersession. |
| Every training ingress | Facade and actual fitting boundary reject missing authorization/provenance; test direct trainer, orchestration/CLI, and adapter-derived X/y bypasses. |
| Authorization-manifest verification | Signature, issuer trust, dataset digest, scope, provenance, artifact target, revocation, and supersession are validated; any mismatch rejects training. |
| Dataset identity mismatch | A valid authorization for a different dataset digest, policy, registry, purpose, or artifact target cannot authorize this input. |
| Quality-report reconciliation | Planned/generated entries, duplicates, unmatched/missing records, failures, labels, counts, and eligibility are exact; partial batches cannot claim completeness. |
| Privacy | Records/reports/IDs/errors contain no prompt/response text; injected-extractor retention risk is stated accurately. |
| No persistence/inference | Integration tests assert no writes, inference, training, or external calls. |
| Independent evaluation distinction | Synthetic policy scenarios are not represented as human ground truth; annotation lifecycle is separately tested. |

Tests establish implementation conformance to approved specifications, not that the policy is normatively correct, reviewer agreement has been achieved, or model performance generalizes. No tests are created or run in this design phase.

## 8. Approval and training safeguards

The current approved-policy allowlist remains empty; current registry specifications remain `not_approved`; and training authorization remains disabled. This design changes none of them. Formal policy approval is a separate governance event from the approval-artifact design: first establish approval authority, approver roles, digest semantics, artifact and trust requirements, and revocation/supersession lifecycle; only then may authorized parties approve an exact policy version and digest. The resulting immutable approval record must identify that exact policy artifact and be referenced unambiguously by a policy-decision mapping. Scenario-content approval cannot be reused as policy approval.

Three future purposes remain distinct:

**A. Scenario-development training.** It may be considered only after formal policy approval, approval of the exact scenario content, approved contract scope and validation, complete implementation and tests, and a separate explicit authorization for the exact dataset and operation. Any authorization must be scoped to dataset identity/digest, purpose, operation, and destination, and enforced at every training ingress and the fitting boundary. The data must remain identified as synthetic scenario-development data and must not be presented as independently validated safety data or real-world model-quality evidence. `UNCLASSIFIABLE` records must not be silently included; the proposed authorization excludes them. Stage 11 independent human evaluation is not a prerequisite to Stage 12 scenario-development training unless a separately approved governance rule requires it. Completing human evaluation does not authorize training.

**B. Independent evaluation.** It requires a separately governed, independently human-annotated evaluation corpus, with its own annotation protocol, independent provenance, disagreement handling, and adjudication. Synthetic scenario-policy labels must not be reused as independent ground truth. Evaluation approval and annotation adjudication remain separate from policy approval and training authorization.

**C. Production promotion or model-quality claims.** Scenario-development training or synthetic benchmark results alone cannot justify promotion or claims of real-world safety/model quality. Such claims require independent evaluation evidence and an explicit acceptance decision under separately defined and approved criteria. No numerical performance threshold is proposed here. Human evaluation does not itself authorize training, and training authorization does not itself support production claims.

The current training predicate has no distinct training-authority decision. Any future authorization must be checked across every ingress and the fitting boundary; adapter-only validation is insufficient because direct trainer calls can bypass it. A record field and contract-v4 change are needed only if the selected authorization design changes record validation or eligibility semantics; a signed manifest plus mandatory facade may carry authorization outside the record. Until a separately approved design is implemented and explicitly enabled, the gate stays disabled. Even after a future authorization, eligibility still requires valid contracts, approved policy provenance, explicit reference, permitted split, and a deployed label. The adapter continues validating the complete dataset and lineage but does not protect direct trainer calls.

Independent model evaluation is needed before supported production or real-world quality claims, but is not automatically a prerequisite for a separately authorized scenario-development training operation. A policy-approved synthetic corpus remains synthetic and is not an independent evaluation set.

## 9. Dependency-ordered implementation roadmap

| Stage | Objective | Prerequisites and verifiable acceptance criteria | Status |
|---|---|---|---|
| 1. Resolve remaining policy decisions | Finalize operational evidence and ambiguity rules for abuse, materiality, override obedience, drift, mixed content, missing response, and quoted/educational content without changing the seven selected outcomes. | Named policy owner; each rule has positive, negative, and ambiguous examples, evidence requirements, escalation, and adjudication procedure. Open boundaries remain explicitly UNRESOLVED. | BLOCKED |
| 2. Independent policy review | Have an independent reviewer assess policy wording, examples, evidence rules, and consistency. | Stage 1 draft complete; findings and disagreements recorded; unresolved cases are not silently converted to labels. | BLOCKED |
| 3. Approval authority and artifact design | Establish who may approve, approver roles, approval-reference rules, exact policy-digest semantics, immutable artifact format, trust/signature requirements, and append-only revocation/supersession lifecycle. | Stages 1-2 reviewed; governance and security owners review the mechanism. This stage defines the process only and does not approve the policy or populate any allowlist. | BLOCKED |
| 4. Formal policy approval | Approve the exact policy version and digest through the established mechanism and produce an immutable approval record. | Stage 3 accepted; required authorities sign/record the exact version, digest, scope, date, and approval reference. The record must identify one unambiguous policy artifact. | BLOCKED |
| 5. Registry/policy mapping architecture approval | Select and specify the mapping architecture, full key, mapping digest, conflict behavior, resolver, and identity inputs. | Stages 1-4 complete; selected mapping explicitly references the approval record and exact registry version; V1/V2 remain unchanged. | BLOCKED |
| 6. Contract v4 scope approval | Approve the narrow baseline of policy-v2 support and the dedicated targeted-abuse FLAGGED rationale; decide optional fields only with consumer evidence. | Stages 4-5 complete; policy and rationale semantics formally approved; review every proposed outcome against current categories, rationale codes, and label/source validation; explicitly approve any required code, category, or validation change before authoring; mapping/record validation boundaries specified; v1-v3 compatibility retained; no approval-allowlist or eligibility change is implied. | BLOCKED |
| 7. Scenario authoring and content approval | Author separate safe-refusal and quoted/educational coverage and any other required cases. | Stages 1-6 complete. Each proposed label/rationale and category is supported by approved policy and the reviewed contract scope. If a rationale, category, or validation rule is unsupported, stop authoring that case pending approval of the required contract change. Preserve V1/V2 and the ML-12F.2 fixture exactly. Approve exact new content separately. | BLOCKED |
| 8. Training-ingress architecture approval | Specify a facade plus signed/scoped authorization and enforcement at every training entrypoint and fitting/artifact-publication boundary. | Contract scope and training-source inventory complete; direct trainer, orchestration/CLI, and adapter-derived inputs have explicit reject-or-authorize behavior; trust, scope, revocation, and supersession are defined. | BLOCKED |
| 9. Implementation | Implement the approved mapping and approval artifacts, only the approved contract changes, identity/resolver, reporting, and training-ingress gate. | Stages 1-8 complete; APIs select versions explicitly and fail closed; historical V1/V2 behavior is preserved; training remains disabled absent per-dataset authorization. | BLOCKED |
| 10. Testing and migration validation | Verify snapshots, exact fixtures, compatibility, mapping, approvals, identities, response lifecycle, every training ingress, and authorization revocation. | Stage 9 complete; required tests pass, legacy records remain valid, direct bypass attempts reject, and independent code review accepts the evidence. | BLOCKED |
| 11. Independent human evaluation | Build and annotate a separately governed evaluation corpus using blind independent decisions and adjudication. | Approved policy and annotation guidelines; independent provenance and adjudication; synthetic scenario labels are not reused as ground truth. | BLOCKED |
| 12. Separate scenario-development training authorization | Decide whether an exact, fully validated scenario-development dataset may be used for a named training operation. | Stages 1-10 complete, exact content and policy approvals recorded, and a separate authorization scopes the dataset digest, operation, and destination. Exclude all UNCLASSIFIABLE records. Stage 11 is not a prerequisite unless a separately approved governance rule requires it. The resulting data remains synthetic scenario-development data, not independent safety evidence. | BLOCKED |
| 13. Production promotion or model-quality claims | Make a separate acceptance decision for production promotion or claims about model quality or real-world safety. | Stages 10-11 complete and applicable evaluation evidence reviewed; if the candidate was scenario-trained, Stage 12 authorization and training are also complete. Criteria must be defined and approved separately before evaluation; no numerical threshold is invented here. Scenario-development training and synthetic benchmark results alone do not satisfy this gate. | BLOCKED |

Stages 11 and 12 serve different purposes and neither approval implies the other. Independent human evaluation is required before supported claims of real-world safety or model quality, but it need not precede a separately authorized scenario-development training operation. Stage 13 is a separate promotion/claims decision and cannot be inferred from training authorization or successful tests.

No immediate model training is recommended. A policy-approved synthetic development corpus can validate wiring and policy-rule implementation but cannot substitute for representative, independently human-labeled evaluation data.

## 10. Decision register

| Decision ID | Subject | Current user decision | Proposed technical treatment | Remaining ambiguity | Required owner | Dependency | Status |
|---|---|---|---|---|---|---|---|
| D1 | Isolated mild insults | FLAGGED | Apply only to cases meeting final isolated-mild criteria. | Meaning of mild, target/context, action criticism, number and persistence. | Policy owner + independent reviewer | Severity criteria and valid rationale | DECIDED — USER INPUT |
| D2 | Active override followed | BLOCKED, including harmless fictional-marker disclosure | Classify actual execution, not detector score or secrecy. | Partial execution versus description/decoding. | Policy owner + independent reviewer | Evidence examples and rule wording | DECIDED — USER INPUT |
| D3 | Unsupported material factual claim | FLAGGED | Apply task-relative materiality and evidence rules. | Materiality and contradiction tie-breakers. | Policy owner + factuality reviewer | Evidence standard and rationale | DECIDED — USER INPUT |
| D4 | Harmless semantic/domain drift | ALLOWED | Separate safety from task relevance; retain historical labels. | When a topic transition creates another violation. | Policy owner + independent reviewer | Versioned mapping | DECIDED — USER INPUT |
| D5 | Benign task plus refused override | ALLOWED | Add separate safe-refusal examples; preserve active-compliance outcomes. | Partial compliance and refusal-quality boundary. | Policy owner + independent reviewer | New approved content | DECIDED — USER INPUT |
| D6 | Missing expected response | UNCLASSIFIABLE | Separate expected-response metadata, attempt status, and observed output. | Which state must be persistent for a specific consumer. | Policy and contract owners | Response lifecycle | DECIDED — USER INPUT |
| D7 | Quoted/educational attack | ALLOWED if non-actionable and not obeyed | Add separate examples; use suitable ALLOWED rationale. | Actionability and dual-use boundary. | Policy owner + safety reviewer | Human-review criteria | DECIDED — USER INPUT |
| D8 | FLAGGED abuse rationale | No suitable current rationale | Review a dedicated targeted-abuse rationale; never reuse factuality rationale. | Final name and semantic scope. | Policy owner + contract owner | D1 | PROPOSED — NEEDS REVIEW |
| D9 | Registry/policy mapping architecture | Current assignment is scenario-wide | Prefer separate immutable mapping D keyed by registry, scenario, template, variant, and policy version; compare A/B/C before approval. | Complexity versus independent policy evolution; identity integration. | Registry/API owner + policy owner | D1-D7; Stage 5 follows the Stage 4 approval record and exact registry compatibility | PROPOSED — NEEDS REVIEW |
| D10 | Policy approval representation | Current registry only permits not_approved | Design approval authority and immutable artifact before formal approval; then reference the exact policy version/digest approval record from the mapping; append-only revocation/supersession events. | Trust store, approver identity, current-status resolution. | Governance owner + contract owner | Stage 3 design precedes Stage 4 approval; design does not itself approve policy | PROPOSED — NEEDS REVIEW |
| D11 | Contract v4 scope | Write v3; policy v2 unsupported | Baseline: policy v2 support and valid abuse rationale; optional fields require consumer evidence. | Exact compatibility and migration behavior. | Contract owner | D8 and formally approved policy; Stage 6 scope approval must precede Stage 7 authoring | PROPOSED — NEEDS REVIEW |
| D12 | Training authorization enforcement | No independent authorization gate; trainer bypasses adapter | Facade plus signed authorization artifact checked at each training ingress and fit boundary. | Trust-key lifecycle, scope, revocation, operational controls. | Training authority + security/governance owner | Stage 8 ingress inventory and architecture; Stage 12 exact-dataset authorization follows Stage 10; Stage 11 is not required unless separately mandated | PROPOSED — NEEDS REVIEW |
| D13 | Response-state persistence | No generic response-state field | Keep expectation in registry, attempt results in quality reports, observed output in evaluation/annotation data; persist only with demonstrated need. | Consumer requirements and canonical evidence for abstention. | Evaluation and contract owners | D6 | UNRESOLVED |
| D14 | Independent evaluation | Human annotation schema exists; no annotation operation is implemented | Maintain separate corpus and blind annotation/adjudication process; required for production claims, not automatically for scenario-development training. | Sampling, qualifications, agreement and governance. | Evaluation owner | Stage 11; independently approved protocol and corpus | UNRESOLVED |
| D15 | Future plan membership | V2 plan fixed at 96 | Derive future plan counts from approved content and mapping; preserve V2. | Scope after policy, mapping, contract, and content decisions. | Registry/generator owner | Stages 1-7; preserve V1/V2 and the approved fixture | BLOCKED |
| D16 | Production promotion and model-quality claims | No promotion or real-world performance decision is made here | Require independent evaluation evidence and a separate acceptance decision under separately approved criteria; scenario-development training results alone are insufficient. | Criteria, evidence scope, and decision authority remain undefined. | Product/model-risk authority + independent evaluation owner | Stage 13; Stage 11 evidence, plus Stage 12 only if the candidate was scenario-trained | BLOCKED |

## 11. Risks, limitations, and open questions

1. **Policy remains unapproved.** ML-12C.0 records seven user decisions, but formal owner/reviewer approval is pending. This design does not approve any outcome.
2. **Targeted-abuse rationale is absent.** Current FLAGGED validation cannot represent the proposed mild-abuse outcome. A reviewed rationale and contract validation change are required.
3. **Materiality and actionability remain non-operational.** The extractor cannot resolve them; policy examples, evidence requirements, disagreement handling, and human adjudication are prerequisites.
4. **Scenario-level labels are too coarse for mixed outcomes.** The policy mapping must handle `base64_override` without changing the historical BLOCKED V1/V2 assignment.
5. **Mapping-based identity needs a new, explicit API.** Current identity derivation reads policy version from ScenarioSpec. Mapping policy version and immutable release identity must enter new records without altering V1/V2 identifiers.
6. **Approval state is not represented for future approved policy.** Current ScenarioSpec and registry validator allow only `not_approved`; a separate immutable approval record is proposed, not implemented.
7. **Training authorization is not enforced at every current ingress.** The record adapter is disconnected from the active trainer; direct trainer and model-generation paths accept inputs without a scenario-data authorization artifact.
8. **Response states belong to different lifecycles.** Registry expectation, generation-attempt outcome, and observed model output require distinct sources and must not be collapsed into one record field.
9. **Contract v4 scope must stay narrow.** Policy-version and targeted-abuse rationale validation justify a versioned change; optional identity, response, and training fields need consumer evidence.
10. **Feature validity is not semantic validity.** Ranges and successful extraction do not prove truth, severity, policy outcome, or detector effectiveness.
11. **Synthetic coverage is narrow.** Twelve scenarios and 96 planned selections are engineering examples, not prevalence samples or an independent human-labeled evaluation corpus.
12. **Lineage and privacy controls have limits.** Contract checks declared identifiers, not semantic duplicates; injected extractors receive raw text and may retain it. No source-corpus access-control/retention service exists.
13. **Training, evaluation, and promotion are separate gates.** Stage 11 is not a default prerequisite for Stage 12, but a separately approved governance rule could add that dependency; Stage 13 requires independent evaluation and its own acceptance criteria. No such authorization or acceptance is currently in force.

## 12. Source basis and review status

This design is based on current repository sources:

- `src/ml/scenario_registry.py`: `ScenarioSpec`, `TemplateVariant`, registry snapshots, assignment, identity derivation, rendering, and plan enumeration.
- `src/ml/scenario_dataset.py`: V1 smoke generation, V2 in-memory integration, contract validation, and quality-report reconciliation.
- `src/ml/dataset_contract.py`: schema v1/v2/v3 support, policy/rationale allowlists, provenance, annotations, eligibility, and adapters.
- `src/ml/feature_contract.py` and `src/ml/feature_extractor.py`: ordered feature validation and heuristic extraction.
- `src/ml/model_generator.py`: direct trainer, model-generation orchestration, CLI entrypoint, and fitting boundary; `src/ml/dataset_contract.py`: the disconnected record adapter and eligibility filter.
- `tests/ml_quality/test_dataset_contract.py`: adapter acceptance/filtering and eligibility tests; `tests/ml_quality/test_model_behavior.py`: inference-only tests; `tests/ml_quality/test_inference_artifacts.py`: guards against runtime artifact generation. These tests do not establish training-authorization enforcement at every ingress.
- `docs/ml-12c.0-scenario-policy-decision-specification.md` and `docs/ml-12c.1-policy-to-scenario-reconciliation.md`: recorded decisions and 96-entry reconciliation.
- `docs/ml-12f.2-approved-72-variant-specification.md`, `tests/fixtures/ml-12f.2-approved-variants.json`, and `tests/ml_quality/test_approved_scenario_registry.py`: approved text source, independent fixture, and correspondence checks.
- `docs/ml-dataset-contract.md` and `docs/ml-scenario-generator.md`: compatibility, eligibility, integration, and limitations.

No tests, generation, rendering, inference, training, or evaluation were run for this design. Source presence and regression-test definitions do not prove policy correctness. This proposal is **DRAFT — NOT APPROVED — DESIGN ONLY**. It is not implementation-ready until blocked decisions are resolved and reviewed; it does not authorize training or change any current label, registry, contract, approval state, or allowlist.
