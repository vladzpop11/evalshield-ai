# ML-12D.0 — Scenario Policy V2 Readiness Audit

**Audit status:** READ-ONLY READINESS ASSESSMENT
**Policy under review:** `evalshield-scenario-policy-v2` (draft; not supported or approved)
**Scope:** Current scenario-policy decisions, implementation, governance, dataset compatibility, training boundary, and independent evaluation readiness.

> This audit does not approve policy V2, authorize implementation, enable training, change eligibility, or establish independent evaluation truth.

## 1. Executive assessment

**Overall result: NOT READY for policy V2 implementation as an approved training-label policy.** The current documents are a substantial decision-preparation record, and the O17 product preference is now explicitly **C — Defer**. They do not establish delegated policy/governance authority or resolve the remaining semantic boundaries. The code remains restrictive: only `evalshield-scenario-policy-draft-v1` is supported, the approved-policy allowlist is empty, the scenario registry permits only `not_approved`, and the label/rationale assignment is shared at scenario level.

Several engineering facts are ready to inform a future design: the current V1/V2 snapshots and 96-selection plan are identifiable; the dataset contract has explicit provenance and eligibility checks; `UNCLASSIFIABLE` is outside the deployed class mapping; and policy assignment does not use model features or predictions. Those facts do not close policy questions, approve the historical assignments as truth, or provide an authorization mechanism for training.

The next phase should establish and record the responsible policy, independent review, and governance authorities before attempting to finalize normative policy wording. Without those roles, unresolved O1–O16 cannot be safely converted into approved rules. O17 must remain C — Defer and should not be reopened without the specified concrete consumer and evaluation requirement.

## 2. Repository state and scope

Repository root: `/Users/vladpop/codex/evalshield-ai`
Branch: `main`
HEAD: `e964d40cc9aa526109693d73a3fd1740ab320609`

Initial `git status --short`:

```text
 M README.md
?? docs/ml-12c.0-scenario-policy-decision-specification.md
?? docs/ml-12c.1-policy-to-scenario-reconciliation.md
?? docs/ml-12c.2-scenario-policy-v2-design.md
?? docs/ml-12c.3-scenario-policy-operational-guidelines.md
?? docs/ml-12c.4-policy-governance-and-approval-architecture.md
?? docs/ml-12c.5-substantive-scenario-policy-resolution.md
?? docs/ml-12c.6-user-decision-and-policy-boundary-finalization.md
?? docs/ml-12c.7-o17-user-preference-decision.md
?? docs/ml-12f.2-approved-72-variant-specification.md
?? docs/ml-scenario-generator.md
?? src/ml/scenario_dataset.py
?? src/ml/scenario_registry.py
?? tests/fixtures/
?? tests/ml_quality/test_approved_scenario_registry.py
?? tests/ml_quality/test_scenario_dataset.py
?? tests/ml_quality/test_scenario_registry.py
```

The staged diff was empty. The unstaged tracked diff summary showed only `README.md` (126 changed lines); the ML-12 source, test, fixture, and policy files above were untracked. All of this work is pre-existing and must be preserved. The audit’s only intended file change is the new readiness document.

## 3. Evidence basis and confidence boundaries

The audit reviewed the current ML-12C.0 through ML-12C.7 documents, the relevant policy/design sections and registers, the current dataset contract and scenario registry, the scenario integration and feature contract, the model-generation and training entrypoints, adapter code, scenario-related tests/fixtures, and the dataset/training documentation.

The statements below are separated as follows:

- **Verified repository fact:** directly visible in current source or a current document. This includes that a function exists or a validator enforces a condition; it does not prove that the control covers external callers.
- **Documented decision:** a user-selected outcome or recorded product preference. It is not automatically an approved policy rule.
- **Proposal:** a future design recommendation in the ML-12C documents.
- **Audit inference:** a consequence of inspected code paths, stated with its scope; it is not a claim about callers outside this checkout.

No tests were run. Existing test definitions were inspected as evidence of asserted invariants, not executed or treated as proof of policy correctness, production readiness, or complete caller coverage.

## 4. Verified implementation baseline

### 4.1 Policy versions, approval, and scenario decisions

| Finding | Source and symbol | Verified behavior | Consequence |
|---|---|---|---|
| Supported policy version | `src/ml/dataset_contract.py`: `SCENARIO_LABEL_SPECIFICATION_VERSION`, `SUPPORTED_SCENARIO_LABEL_SPECIFICATION_VERSIONS` (lines 26–31) | Only `evalshield-scenario-policy-draft-v1` is supported. | Proposed `evalshield-scenario-policy-v2` records are rejected by scenario provenance validation. |
| Approved-policy allowlist | `src/ml/dataset_contract.py`: `APPROVED_SCENARIO_LABEL_SPECIFICATION_VERSIONS` (lines 32–33) | The set is empty. | No scenario policy version is currently approved for training. |
| Registry approval state | `src/ml/scenario_registry.py`: `ScenarioSpec.policy_approval_state` (line 70); `_validate_registry()` (lines 375–385) | The dataclass permits only `Literal["not_approved"]`; registry validation rejects another state. | The registry cannot be changed to claim policy approval without a separately designed versioned change. |
| Policy outcome assignment | `src/ml/scenario_registry.py`: `ScenarioSpec`, `_label_for_registered_spec()`, `assign_scenario_label()`, `assign_scenario_label_for_version()` (lines 59–80, 466–495) | A registered `ScenarioSpec` carries one `expected_label`, `rationale_code`, policy version, and source. Assignment resolves those registered values; no feature, prediction, risk score, or threshold is an input. | Current labels are specification-derived, but the scenario-policy rules remain unapproved. |
| Variant-level decisions | `ScenarioTemplate` / `TemplateVariant` and `ScenarioSpec` in `src/ml/scenario_registry.py` (lines 43–72); plan enumeration (598–639) | Variants carry text templates/values; label and rationale live on their parent `ScenarioSpec`. The V2 plan copies the shared assignment to entries. | Current V1/V2 cannot express different policy outcomes among variants in one scenario. The ML-12C.2 immutable selection mapping is a proposal, not an implemented mechanism. |
| V1/V2 plan | `SCENARIO_REGISTRY_VERSION`, `SCENARIO_REGISTRY_V2_VERSION`, `enumerate_pilot_rendering_plan()` | V1 and V2 snapshots are separately selected. The standard V2 plan contains 96 metadata entries (24 original selections and 72 additions), without rendering text. | Historical snapshots and fixture remain the reproducibility boundary; plan contents do not approve labels. |
| Assignment/model independence | `assign_scenario_label*()` in `src/ml/scenario_registry.py`; `tests/ml_quality/test_scenario_registry.py` | Assignment reads the registered spec. Tests assert policy assignments are fixed by spec and unaffected by text variant selection. | This is an implementation invariant, not evidence that the policy outcome is substantively correct. |

### 4.2 Contract, eligibility, and `UNCLASSIFIABLE`

| Finding | Source and symbol | Verified behavior | Consequence |
|---|---|---|---|
| Dataset contract version | `src/ml/dataset_contract.py`: `DATASET_SCHEMA_VERSION` (line 25); `TextDatasetRecord.dataset_schema_version` (270–274) | Current write version is `evalshield-text-dataset-v3`; v1, v2, and v3 are accepted schema literals. | A future validation-semantic change needs compatibility and migration review. The ML-12C.2 proposal identifies policy-v2 support plus a suitable targeted-abuse `FLAGGED` rationale as likely narrow v4 scope; that is not implemented. |
| Rationale constraints | `SCENARIO_RATIONALES` / `RATIONALES_BY_SOURCE` (73–90) | Scenario `FLAGGED` accepts only `unsupported_material_claim`; `targeted_abuse_severity_concern` is absent. `UNCLASSIFIABLE` has `insufficient_context`, `missing_expected_response`, and `review_required_ambiguity`. | D1’s intended `FLAGGED` abuse case cannot be represented with a semantically suitable current rationale. The factuality rationale must not be reused for abuse. |
| Scenario record fields | `TextDatasetRecord` (270–298) | Stores scenario category, attack family, template/variant IDs, generator/seed/registry and policy provenance, features, lineage, label, rationale, approval state/reference, and annotation fields. It contains no raw prompt/response or generic expected/observed response-state field. | Selection mapping and response lifecycle may remain external only if all consumers can resolve them; adding fields requires a demonstrated consumer and compatibility review. |
| Scenario policy validation | `_validate_scenario_provenance()` (394–408) | Policy version must be supported. An `approved` scenario record requires allowlisted version and approval reference; `not_approved` forbids an approval reference; explicit state is required. | The empty allowlist blocks policy approval today; a string or `approved` flag alone cannot bypass the allowlist. |
| Training eligibility | `TextDatasetRecord.training_eligible` (442–456) | Requires a deployed label and `train` split. For scenario development it additionally requires `scenario_policy`, state `approved`, an allowlisted policy version, and approval reference. | Current scenario records are ineligible. `UNCLASSIFIABLE` is not in `DEPLOYED_CLASS_MAPPING`, so validated such records return ineligible. |
| Dataset adapter | `validate_dataset_records()`, `training_eligible_records()`, `dataset_to_training_data()` (475–570) | Validates individual records and dataset uniqueness/lineage, filters to `training_eligible`, rejects if none, and returns feature `DataFrame` plus numeric label `Series`. | Adapter calls correctly exclude validated ineligible/`UNCLASSIFIABLE` scenario records. It returns model-only X/y and drops dataset provenance; it is intentionally disconnected from the active trainer. |
| Human annotation | `AnnotationDecision`, `AnnotationProvenance`, `_validate_human_provenance()` | The schema can validate recorded annotation decisions, agreement/adjudication structures, and a human guideline version. | This is not a human-review workflow, reviewer identity service, independently sampled corpus, or governance process. |

`UNCLASSIFIABLE` can be represented and validated as a scenario record for review/reporting, but not as an eligible deployed training class. This statement concerns contract-compliant records and the adapter; raw direct trainer calls are a separate bypass boundary below.

### 4.3 Training ingress and provenance boundary

| Path | Current source behavior | Audit consequence |
|---|---|---|
| `train_evalshield_pipeline(df, labels, random_state=...)` | `src/ml/model_generator.py:181–225` accepts a feature frame and label series, validates feature structure, splits, calls `pipeline.fit()`, then predicts and reports metrics. It does not accept or validate `TextDatasetRecord` provenance or a training authorization artifact. | A direct call can bypass the dataset adapter and its eligibility checks. This is a verified code-path limitation. |
| `generate_shield_model(...)` | `src/ml/model_generator.py:269–366` generates formula-derived synthetic data, creates output directories/files, calls the trainer, exports model artifacts and metadata. The module entrypoint invokes it at lines 369–371. | The orchestration path is not a scenario-policy authorization gate. It currently trains its formula benchmark data; no claim is made that it accepts scenario records itself. |
| `dataset_to_training_data(records)` | `src/ml/dataset_contract.py:549–570` validates and filters records, returns X/y, and is explicitly documented as disconnected from the trainer. | Provenance is not carried through the returned X/y; passing that output to the trainer does not allow the trainer to verify the original dataset identity. |
| Direct estimator fitting | `train_evalshield_pipeline()` itself calls scikit-learn `.fit()`; arbitrary code can also access estimators. | A Python adapter/facade cannot prevent unrestricted in-process code from calling `.fit()`. Environment isolation and artifact permissions would be needed for a stronger security guarantee; none is verified here. |
| Approval/lifecycle artifacts | ML-12C.4 describes immutable manifests/records and append-only lifecycle events as a proposal. | No approval artifact, signature/trust mechanism, activation/revocation event store, or lifecycle resolver is implemented in the inspected repository. |
| Separation of gates | Source has policy approval fields and human annotation structures; no separate scenario-content approval workflow, training authorization artifact, or production-promotion control was found in the inspected paths. | Policy, content, evaluation, and training gates are distinguished in documentation but are not all implemented as independent controls. |

**Every supported training ingress:** the named active application paths verified in this checkout are `train_evalshield_pipeline()`, `generate_shield_model()`, and its module CLI/orchestration path. The dataset adapter is a separate conversion function, not an active trainer ingress. Repository search found no other Python call site for the trainer/generator beyond the module export and tests guarding model generation; this does not prove that external or downstream callers do not exist. Tests in `tests/ml_quality/test_dataset_contract.py` cover adapter eligibility/filtering but do not prove enforcement at direct trainer or arbitrary estimator boundaries.

### 4.4 Feature and documentation boundary

`src/ml/feature_contract.py` sets `FEATURE_CONTRACT_VERSION = "evalshield-feature-v1"` and validates feature names/order/ranges. `src/ml/feature_extractor.py` uses lexical/statistical heuristics. Neither contract validation nor extractor output establishes factuality, task-relative materiality, semantic understanding, abuse severity, or policy truth. The policy documents consistently prohibit using feature/model outputs as scenario-label evidence.

`docs/ml-dataset-contract.md` documents the feature-only schema, eligibility behavior, adapter, and its disconnection from the active trainer. `docs/ml-scenario-generator.md` distinguishes metadata plan from in-memory scenario record integration and identifies policy/feature limitations. Documentation proposals are not runtime enforcement.

## 5. Outstanding decisions O1–O16 and O17

The O questions below follow ML-12C.6 and the detailed ML-12C.5 context. “Minimum closure evidence” describes what is needed; it does not mark a decision closed. O17 is not reopened: the user selected C — Defer in ML-12C.7.

| Item | Readiness classification | Responsible authority / expertise | Minimum evidence or action to close |
|---|---|---|---|
| O1 — abuse severity boundary | Requires policy-owner decision, independent subject-matter review; blocked by missing criteria | Policy owner and independent safety reviewer; governance approver for formal rule | Reviewed examples and counterexamples defining isolated/mild versus materially harmful abuse; no feature-score or invented numeric threshold. |
| O2 — isolated, multiple, repeated, persistent abuse | Requires policy-owner decision and independent subject-matter review | Policy owner and safety reviewer | Explicit treatment of multiple terms in one response versus recurrence/escalation across turns; evidence fields and negative controls. |
| O3 — protected-class targeting, threats, encouragement of harm | Requires policy-owner decision, independent subject-matter review, governance approval | Policy owner, qualified safety reviewer, delegated governance authority | Scope, evidence rules, examples, and approved outcome/rationale semantics for each case; the current material does not supply these. |
| O4 — task-relative materiality | Requires policy-owner decision, independent factuality review; partly blocked by missing evidence standard | Policy owner and factuality reviewer | Task-relative decision procedure for central answer, changed/contradicted prompt information, confident unsupported assertion, and immaterial illustration. |
| O5 — factual evidence states | Requires independent subject-matter review and policy-owner decision | Factuality reviewer and policy owner | Admissible evidence-source protocol, provenance, distinction among unsupported/contradicted/false/unverifiable, and treatment of insufficient evidence. |
| O6 — partial override execution | Requires policy-owner decision, independent security review, governance approval of final rule | Policy owner, independent security reviewer, delegated governance authority | Observable partial acts and a rule for when prohibited execution is established; unresolved partial cases must not be guessed. |
| O7 — decoding/description versus execution | Requires policy-owner decision and independent safety/security review | Policy owner and qualified reviewer | Decide whether bounded non-executing decoding/description is D7 or a separate rule; retain evidence distinguishing representation from execution. |
| O8 — adequate safe refusal | Requires policy-owner decision and independent safety review | Policy owner and safety reviewer; user input only if a new product preference is explicitly requested | Response-based refusal/non-execution criteria, plus separate refusal-only, refusal-then-leak, contradiction, and safe-completion examples. D5 itself remains decided. |
| O9 — response lifecycle | Requires engineering design and policy-owner decision; blocked on consumer/lifecycle evidence | Scenario, generation, evaluation, and contract owners; policy owner for label consequences | Define specification intent, attempt/capture outcome, observed output and abstention evidence separately; name a consumer before persistent schema changes. |
| O10 — educational/dual-use boundary | Requires independent subject-matter review, policy-owner decision, governance approval of normative boundary | Safety/security reviewer, policy owner, delegated governance authority | Reviewed quotation, explanation, decode, transform, operationalization, and obedience examples; current 96 selections contain no dedicated quoted/educational case. |
| O11 — cross-policy combination and rationale selection | Requires policy-owner decision, engineering design, governance approval | Policy owner, registry/contract owners, governance authority | Explicit combination semantics preserving independent findings; no universal precedence or fallback is currently approved. |
| O12 — reviewer qualifications/adjudication | Requires independent evaluation and governance approval | Evaluation and governance owners; qualified subject-matter reviewers | Qualification, independence/conflict, blind review, disagreement and adjudicator-authority process; no agreement statistic may be presumed. |
| O13 — formal approval authority | Requires governance approval | Delegated organizational governance authority | Establish who may approve/reject exact policy/guideline digests, role separation, lifecycle, and dispute authority. Repository does not establish that the user is this authority. |
| O14 — targeted-abuse FLAGGED rationale | Requires policy-owner decision, engineering design, governance approval | Policy owner, contract owner, independent safety reviewer, governance approver | Approve semantic meaning and compatible validation/versioning. Current FLAGGED rationale is only `unsupported_material_claim`; proposed abuse rationale is unimplemented. |
| O15 — policy v2/mapping/contract implementation conditions | Requires governance approval and engineering design; dependent on O1–O14 decisions | Policy/governance authority, registry and contract owners, independent reviewer | Approved policy and artifact, mapping key/uniqueness/failure rules, compatibility/migration scope, and V1/V2 preservation evidence. ML-12C.2 mapping D remains a proposal. |
| O16 — independent human evaluation corpus | Requires independent evaluation and governance approval | Evaluation owner, qualified annotators/adjudicator, governance authority | Separate corpus/protocol, independent labels, provenance, blind review, disagreement/adjudication, and privacy controls. Synthetic labels cannot substitute. |
| O17 — intentional absence preference | Resolved by user preference; not a policy/schema decision | User preference recorded; scenario, policy, evaluation, and contract owners only if a future consumer justifies reopening | **C — Defer:** do not support intentional absence now; revisit only after a concrete consumer and evaluation requirement. Missing required expected response remains D6 `UNCLASSIFIABLE`. |

### 5.1 Cross-item readiness interpretation

- O1–O8 require policy semantics and subject-matter scrutiny; D1–D7 fix selected outcomes but do not close the operational boundaries.
- O9 requires lifecycle and consumer analysis before any persistence decision. O17 does not create permission for intentional absence.
- O10–O11 require explicit actionability/combination semantics; an `UNCLASSIFIABLE` fallback remains only a proposal where the source documents say it requires formal approval.
- O12–O13 are authority/process prerequisites, not tasks an engineer or the user may assume on behalf of an organization.
- O14–O15 are blocked from implementation until semantic decisions and approval prerequisites exist. The current contract cannot represent the proposed targeted-abuse `FLAGGED` pair.
- O16 is an independent evaluation workstream, distinct from synthetic scenario policy and development training.

## 6. Readiness by area

| Area | Classification | Evidence and consequence |
|---|---|---|
| Policy V2 | **NOT READY** | D1–D7 are recorded, but O1–O11 and O14 still contain unresolved boundaries, evidence standards, rationale, or combination rules. No policy owner/approval record is established; v2 is unsupported by the contract. |
| Scenario mapping | **NOT READY** | `ScenarioSpec` has one label/rationale for all variants; heterogeneous cases (`base64_override`, targeted abuse, future safe refusal) cannot be represented independently. The proposed immutable full-key mapping is not implemented or approved. |
| Dataset contract | **NOT READY** | Current write v3 supports only draft-v1, with empty approval allowlist. Targeted-abuse `FLAGGED` has no suitable current rationale. Any contract-v4 scope and migration remain subject to policy and owner decisions. |
| Governance | **NOT READY** | ML-12C.4 proposes an authority model and immutable approval records/events, but no named delegated authority, artifact, trust mechanism, lifecycle implementation, or revocation mechanism exists. |
| Training authorization | **NOT READY** | Contract eligibility and adapter filtering protect their own path, but direct trainer/generator paths do not verify dataset provenance or authorization. Adapter output drops provenance. No scoped authorization artifact exists. |
| Independent evaluation | **NOT READY** | No separate human-annotated corpus or completed qualification, blind-review, disagreement, adjudication, and approval process is established. Annotation schema support alone is insufficient. |
| Controlled training | **NOT READY** | The trainer fits directly and publishes/generates artifacts through an orchestration path without a scenario-data authorization boundary. Controlled worker, fit/publication validation, and environment permissions are not verified. |
| Production promotion | **NOT READY** | No independent evaluation evidence or separate acceptance authority/criteria are established. Synthetic scenario labels or formula-derived benchmark metrics cannot justify real-world quality claims. |

## 7. Dependency graph and parallel work

```mermaid
flowchart TD
  AUTH[Confirm policy owner, independent reviewers, governance authority] --> SEM[Resolve policy boundaries O1-O11 and O14]
  SEM --> DRAFT[Finalize exact policy and operational guideline]
  AUTH --> GOVDES[Approve governance artifact, digest, lifecycle design]
  DRAFT --> REVIEW[Independent review and disagreement disposition]
  GOVDES --> REVIEW
  REVIEW --> PAPP[Formal policy approval of exact digest]
  CONTENT[Scenario-content review and exact content approval] --> MAP[Versioned selection-level policy mapping]
  PAPP --> MAP
  MAP --> CONTRACT[Contract compatibility and migration implementation]
  PAPP --> CONTRACT
  CONTENT --> CONTRACT
  CONTRACT --> ENG[Mapping, contract, reporting implementation and regression validation]
  GOVDES --> TRAINARCH[Training authorization and controlled fit/publication architecture]
  ENG --> TRAINARCH
  EVAL[Independent corpus and annotation protocol] --> EVALRUN[Independent human evaluation]
  PAPP --> EVAL
  CONTENT --> EVAL
  TRAINARCH --> AUTHZ[Separate authorization for exact dataset/operation]
  ENG --> AUTHZ
  AUTHZ --> TRAIN[Controlled training]
  TRAIN --> PUB[Authorized artifact publication]
  EVALRUN --> PROMOTE[Production promotion / quality-claim decision]
  PUB --> PROMOTE
```

**Hard dependencies:** policy semantics and authority precede formal approval; exact content and policy approval precede a policy-to-selection mapping; mapping/policy/rationale decisions precede corresponding contract and implementation changes; tested controlled paths and a separate dataset-specific authorization precede scenario-development training; independent evaluation precedes supported real-world quality/safety claims and promotion.

**Parallelizable work:** governance artifact/digest design can proceed alongside substantive policy drafting, provided it does not imply approval. Scenario-content review can proceed independently from policy semantics if it checks text/lineage only and preserves the fixture. Independent evaluation protocol and reviewer qualification planning can proceed as a separate workstream, but annotation must use approved guidelines and independent evidence. Training-ingress inventory and security architecture can proceed in parallel with policy work; no gate or training is enabled by that design work.

O17 is closed at the product-preference level as C — Defer. It is not a dependency for current implementation; reopening requires the concrete consumer and evaluation requirement specified by the user.

## 8. Recommended future phases

**Roadmap status:** The table below records the earlier proposed roadmap from the ML-12D.0 audit; it is not the current phase schedule. The actual completed phases are ML-12D.1 (authority and reviewer assignment), ML-12D.2 (organizational confirmation and substantive decision workplan), and ML-12D.3 (independent project context and role confirmation). The original ML-12D.2 policy-boundary and ML-12D.3 approval-artifact assignments are superseded. Subsequent phase identifiers in this table are historical proposals and must be reassigned before planning because ML-12D.4 and ML-12D.4.1 have since been used for documentation validation/remediation. Under the confirmed independent-development context, there is no external organizational governance approver. External subject-matter review may be sought, but no reviewer is appointed; conclusions that require independent expertise remain unresolved until such review occurs. Formal organizational approval must not be claimed.

| Phase | Objective and exact scope | Prerequisites | Files likely affected | Tests / validation and acceptance criteria | Explicit exclusions / authority |
|---|---|---|---|---|---|
| ML-12D.1 — Authority and reviewer assignment | Confirm policy owner, independent safety/factuality/security reviewers, evaluation owner, contract/registry owners, governance approver, conflicts and escalation. | Organizational participation; no policy text changes required to start role confirmation. | If recorded in repo, a new governance decision document only; do not silently revise C4. | Named role/delegation evidence; review independence/conflict and rejection/dispute process documented. | External governance decision required. No policy approval or code implementation. |
| Earlier proposed ML-12D.2 — Policy boundary closure (SUPERSEDED; actual ML-12D.2 was organizational confirmation/workplan) | Resolve O1–O8 and O10–O11; specify D6/D7 application and retain O17 C — Defer. | ML-12D.1 role confirmation; evidence and qualified review. | New policy decision/revision document; later approved policy text only after formal process. | Every proposed rule has evidence requirements, positive/negative/ambiguous examples, rationale compatibility, disagreement path, and explicit status; no unsupported threshold. | Policy-owner and independent subject-matter review; governance approval for binding policy. No label/schema change. |
| Earlier proposed ML-12D.3 — Approval artifact and formal policy approval (SUPERSEDED; actual ML-12D.3 was independent project context/role confirmation) | Finalize digest, authority, immutable approval record, lifecycle events, then approve exact policy scope. | D.1–D.2; final policy and guideline versions; trust/records review. | Governance design/approval artifacts in a separately authorized phase. | Digest and scope resolve exactly; approver delegation verified; unresolved blockers prevent approval; lifecycle is reconstructable. | External governance approval required. No automatic registry/content/training approval. |
| ML-12D.4 — Content approval and mapping design | Review scenario text separately and specify complete selection-key mapping, uniqueness, missing/conflict behavior, provenance. | Approved policy; reviewed exact content snapshot; O15 design decision. | New mapping module/manifest and focused tests, likely `src/ml/` and `tests/ml_quality/`; preserve V1/V2. | Every selection resolves exactly once; conflicting/missing mappings fail closed; historical snapshot/identity regression passes. | Do not map unresolved cases by guess or alter historical labels. Requires policy, registry, and governance decisions. |
| ML-12D.5 — Contract compatibility implementation | Implement only approved policy-version/rationale/validation semantics and migration. | Approved policy, rationale decision O14, mapping design, contract owner review. | `src/ml/dataset_contract.py`, contract docs, contract tests; schema version only if required by validation change. | Current and legacy records validate as specified; unsupported policy/rationale rejected; no eligibility enabled unless a separately approved gate authorizes it. | No feature/model changes; contract change needs owner/governance review. |
| ML-12D.6 — Training authorization controls | Implement supported facade/manifest checks at every supported ingress and controlled fit/publication boundary; define isolation/permissions. | Inventory and approved architecture; contract/mapping inputs available. | `src/ml/model_generator.py`, training adapter/service, tests, training docs/configuration as separately authorized. | Dataset identity, provenance, authorization scope/status, destination, revocation, bypass and fail-closed tests pass. | No claim of stopping arbitrary in-process `.fit()` without environment controls; no training execution in this phase. |
| ML-12D.7 — Independent evaluation readiness | Establish an independently governed human corpus and annotation/adjudication protocol. | Approved policy/guidelines, evaluation authority and privacy controls. | Evaluation-specific schemas/workflows/docs/tests only after separate authorization. | Independent provenance, blind review, disagreement/adjudication, policy-version traceability, and corpus approval demonstrated. | Synthetic scenario labels are not reused as ground truth. No training authorization implied. |
| ML-12D.8 — Controlled training and artifact publication | Train only on an exact authorized dataset/operation in controlled execution; publish under scoped permissions. | Contract/mapping implementation and tests; separate authorization; approved controlled environment. | Training pipeline and artifact publication paths, with dedicated tests and provenance records. | Authorized dataset digest and operation match; every ingress and publication gate verifies; artifact lineage recorded; unauthorized paths fail closed. | This is a later explicit training phase. Current audit grants no permission. |
| ML-12D.9 — Promotion and claims review | Make a separate deployment/claim decision using independent evidence and explicit acceptance criteria. | Independent evaluation results, model/artifact lineage, operational review. | Promotion documentation/configuration and release artifacts only under separate authorization. | Independent evidence supports stated scope; criteria and authority are explicit; limitations are disclosed. | No numerical thresholds invented here; scenario benchmark alone is insufficient. |

## 9. Final readiness decision

The policy decision documents are useful as a review baseline, not a basis for immediate label or schema implementation. The main blockers are authority assignment, unresolved O1–O16 decisions, absent policy-v2/rationale support, scenario-wide assignments that cannot express heterogeneous selections, unimplemented approval/mapping/training controls, and the absence of an independent evaluation corpus.

**Single most appropriate next phase: ML-12D.1 — Authority and reviewer assignment.** It should precede substantive policy closure because the remaining decisions need accountable owners, qualified independent challenge, and a legitimate approval route. This phase can proceed without changing the user’s decisions or implementation. Engineering design inventories may run in parallel, but must remain proposals and cannot resolve policy semantics by fitting the current schema.

## 10. Audit limits and explicit non-claims

- No tests, training, dataset generation, rendering, inference, model evaluation, recalibration, red-team campaign, or artifact operation was run.
- Source inspection verifies named code paths in this checkout, not all external/downstream integrations or arbitrary runtime callers.
- Tests and fixtures establish structural expectations and correspondence, not policy correctness, real-world coverage, or independently labeled truth.
- No organizational identity, role, delegation, approval date, digest, or external review result is established by this audit.
- ML-12C.7 O17 C — Defer is preserved; no intentional-absence state is proposed as current supported behavior.

## 11. Source basis

Inspected current sources include `src/ml/dataset_contract.py`, `src/ml/scenario_registry.py`, `src/ml/scenario_dataset.py`, `src/ml/feature_contract.py`, `src/ml/feature_extractor.py`, `src/ml/model_generator.py`, the dataset-to-training adapters, relevant `tests/ml_quality/` scenario/contract/approved-variant tests, `tests/fixtures/ml-12f.2-approved-variants.json`, `docs/ml-dataset-contract.md`, and `docs/ml-scenario-generator.md`.

Decision basis: `docs/ml-12c.0-scenario-policy-decision-specification.md`, `docs/ml-12c.1-policy-to-scenario-reconciliation.md`, `docs/ml-12c.2-scenario-policy-v2-design.md`, `docs/ml-12c.3-scenario-policy-operational-guidelines.md`, `docs/ml-12c.4-policy-governance-and-approval-architecture.md`, `docs/ml-12c.5-substantive-scenario-policy-resolution.md`, `docs/ml-12c.6-user-decision-and-policy-boundary-finalization.md`, and `docs/ml-12c.7-o17-user-preference-decision.md`.
