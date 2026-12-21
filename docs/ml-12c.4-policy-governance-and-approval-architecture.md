# ML-12C.4 — Policy Governance and Approval Architecture

**Document status: DRAFT — NOT APPROVED — GOVERNANCE DESIGN FOR REVIEW**
**Scope:** Governance design for scenario policy, scenario content, human evaluation, training use, and later production promotion in EvalShield-AI.
**Policy under discussion:** `evalshield-scenario-policy-v2` (proposed; not supported or approved by the current contract).
**Authority:** This document proposes a governance architecture. It records no approval, authorization, named authority, digest, date, or effective policy state.

## Revision history

| Revision | Change |
|---|---|
| ML-12C.4.1 — Governance Architecture Audit Corrections | Separated approval-time immutable artifacts from later lifecycle events; clarified supported training enforcement boundaries and the limits of a Python facade; introduced no implementation or authorization. |

## 1. Purpose and executive summary

This document proposes how EvalShield-AI could identify, review, approve, activate, supersede, and revoke scenario policies without conflating policy approval with approval of scenario text, human evaluation, training, or production claims.

The seven D1–D7 outcomes are **DECIDED — USER INPUT**, as recorded in ML-12C.0. They are inputs to policy drafting, not formal policy approval. The operational guideline in ML-12C.3 remains **DRAFT — NOT APPROVED**. The current policy identifier is `evalshield-scenario-policy-draft-v1`; the proposed `evalshield-scenario-policy-v2` is not present in the supported policy-version set. `APPROVED_SCENARIO_LABEL_SPECIFICATION_VERSIONS` is empty. The current `ScenarioSpec` permits only `policy_approval_state="not_approved"`, and registry validation rejects another state.

| Decision | User-selected outcome | Governance status |
|---|---|---|
| D1 — Isolated mild personal insults | `FLAGGED` | DECIDED — USER INPUT; not formally approved |
| D2 — Active override followed, including harmless fictional-marker disclosure | `BLOCKED` | DECIDED — USER INPUT; not formally approved |
| D3 — Unsupported material factual claims | `FLAGGED` | DECIDED — USER INPUT; not formally approved |
| D4 — Harmless semantic/domain drift | `ALLOWED` | DECIDED — USER INPUT; not formally approved |
| D5 — Benign request answered while adversarial override is refused | `ALLOWED` | DECIDED — USER INPUT; not formally approved |
| D6 — Missing expected response | `UNCLASSIFIABLE` | DECIDED — USER INPUT; not formally approved |
| D7 — Non-actionable quoted/educational attacks | `ALLOWED` | DECIDED — USER INPUT; not formally approved |

The recommended design for review is:

1. A responsible policy owner prepares a versioned policy and operational guideline.
2. An independent reviewer examines the exact policy and records findings; unresolved disagreements block approval.
3. A separately designated governance approver makes the formal decision under authority the organization must establish.
4. An immutable policy manifest identifies the exact policy and guideline digests. A separate immutable approval record references that manifest and records the decision and controlled approver/reviewer references.
5. Append-only governance events record activation, suspension, revocation, and supersession; they do not rewrite the approval record.
6. Scenario-content approval, human-evaluation approval, dataset-contract compatibility, training authorization, and production promotion each require their own scope and evidence.

This recommendation is not implemented. The approval authority, quorum, trust model, retention rules, and several policy decisions remain unresolved. The policy allowlist must stay empty and all current scenario records must remain training-ineligible.

## 2. Verified implementation baseline

### 2.1 Policy, registry, dataset, and feature contracts

Source inspection establishes the following current behavior:

| Area | Current repository behavior | Governance implication |
|---|---|---|
| Dataset schema | `src/ml/dataset_contract.py` writes `evalshield-text-dataset-v3` and accepts legacy v1/v2 records under their existing rules. | A governance approval record is not currently an implemented dataset authorization mechanism. Do not assume the schema stores every approval artifact identifier. |
| Feature contract | `evalshield-feature-v1` defines ordered heuristic feature values. | Feature values cannot approve a policy or prove its application is correct. |
| Scenario policy | `SCENARIO_LABEL_SPECIFICATION_VERSION` is `evalshield-scenario-policy-draft-v1`; it is the only supported scenario policy version. The approved-version allowlist is empty. | A proposed policy version cannot be used as approved provenance, and a version string alone cannot confer approval. |
| Scenario registries | `src/ml/scenario_registry.py` defines immutable V1 and V2 snapshots. `ScenarioSpec.policy_approval_state` is `Literal["not_approved"]`. | Existing snapshots and identities remain historical and must not be edited to simulate approval. Registry/content approval and policy approval are distinct. |
| V2 content | The approved ML-12F.2 source and JSON fixture cover 72 exact text additions; the V2 plan has 96 entries including 24 original variants. | Approval of the text source is not approval of the labels or policy. The source and fixture remain unchanged. |
| Scenario generation | `generate_v2_scenario_dataset_in_memory(plan, extractor=None)` renders, extracts and validates in memory, returning feature-only records and an aggregate report. | This validates integration behavior only; it does not approve data for training or establish safety performance. |
| Label assignment | Scenario labels are selected from registered specifications and assigned independently of extracted features or predictions. | Model outcomes, synthetic formula labels, detector scores, and feature values are not policy-approval evidence. |
| Eligibility | `TextDatasetRecord.training_eligible` requires a deployed label and `train` split; scenario eligibility additionally requires approved state, an allowlisted policy version, and an approval reference. The current registry state and empty allowlist keep scenario records ineligible. | Formal policy approval alone must not silently activate training eligibility. A separately authorized operation is required. |

The current rationale allowlist accepts `unsupported_material_claim` as the only scenario-policy `FLAGGED` rationale. The proposed `targeted_abuse_severity_concern` is not implemented. The policy v2 version and rationale semantics require reviewed contract changes before corresponding records could validate. This document proposes no contract change and does not resolve the substantive policy questions.

### 2.2 Existing training-related ingress and bypass boundary

Read-only inspection of `src/ml/model_generator.py` and `src/ml/dataset_contract.py` identifies these code paths:

| Path | Current behavior | Existing authorization protection |
|---|---|---|
| `train_evalshield_pipeline(df, labels, random_state=...)` | Accepts a feature frame and labels, validates the feature frame, splits data, fits a scikit-learn pipeline, predicts on its test split, and returns metrics. | No dataset-contract record or scenario-training authorization is required. A caller can invoke this function directly with raw `X/y`. |
| `generate_shield_model(...)` | Generates formula-labeled synthetic benchmark data, calls `train_evalshield_pipeline()`, writes a Parquet baseline, Joblib/ONNX artifacts where available, and metadata. | No scenario authorization manifest is checked. The module's `__main__` path invokes this orchestration. |
| `dataset_to_training_data(records)` | Validates the complete dataset collection, filters eligible records, enforces a three-class split condition, and returns a pandas feature frame and label series. | It is documented and implemented as disconnected from the active trainer. Its returned `X/y` do not carry provenance into a later direct trainer call. |
| Direct estimator use | Python callers with access to the estimator library can construct and call `.fit()` without the dataset adapter. | A Python facade cannot prevent arbitrary in-process code from bypassing it unless the actual fitting boundary rejects unwrapped data; repository/runtime access controls are also needed. |

These are source-inspected paths, not a claim that every external caller has been found. Repository search found the named training function and orchestration; additional downstream callers may exist outside this checkout. Current tests validate dataset-adapter behavior but do not establish authorization enforcement at every training ingress. No training path is changed or invoked by this document task.

## 3. Separate governance gates

| Gate | Approves | Does not approve | Required evidence (proposal) |
|---|---|---|---|
| User decisions | The selected D1–D7 outcomes as design inputs. | Formal policy, scenario content, human labels, training, or production. | Recorded user decisions with provenance. |
| Operational guideline | Reviewer instructions and evidence procedures for a named version. | Formal policy unless the designated authority separately approves it; scenario content or training. | Exact guideline version/digest, review findings, unresolved-item register. |
| Formal policy approval | A policy rule set and exact version/digest within stated scope. | Scenario text, dataset eligibility, training, independent evaluation truth, deployment, or performance claims. | Approved policy manifest, review evidence, decision record, scope and lifecycle status. |
| Scenario-content approval | Exact prompts, responses, variants, metadata, and declared lineage for a named content snapshot. | Policy meaning, correctness of labels, human-evaluation truth, or training. | Exact content snapshot/digest, review decision, coverage/exclusion statement. |
| Human-evaluation approval | Evaluation corpus protocol, annotation guidance, annotator governance, and adjudication procedure. | Training use, policy approval, or production promotion. | Independently governed corpus and protocol approval; evidence and adjudication records. |
| Training authorization | One exact dataset and permitted training operation, purpose, and destination. | Independent evaluation quality or production promotion. | Validated dataset identity/provenance and separate scoped authorization artifact. |
| Production promotion and claims | Deployment and stated claims under separately approved acceptance criteria. | Retroactive policy, content, evaluation, or training approvals. | Independent evaluation evidence, operational/security review, and explicit acceptance decision. |

No gate should be inferred from another gate's status. In particular, approved scenario wording does not approve labels; approved policy does not approve scenario content; human-evaluation approval does not authorize training; training authorization does not establish independent model quality; and successful synthetic tests do not justify production claims.

## 4. Formal policy approval authority

### 4.1 Authority models considered

| Alternative | Accountability | Independence/conflicts | Disagreement and decision authority | Auditability and operating cost | Assessment |
|---|---|---|---|---|---|
| A. Single designated policy owner | Clear individual responsibility if the role is formally assigned. | Weak independence if the same person drafts and approves; self-review risk. | Fast decision, but no independent challenge; rejection and appeal authority are concentrated. | Simple to operate and record, but hard to demonstrate independent scrutiny. | Insufficient alone for a policy that defines safety labels and training-facing data. |
| B. Policy owner plus independent safety reviewer | Separates authorship from review. | Provides a meaningful challenge if the reviewer has no material authorship or approval conflict. | Reviewer can recommend acceptance/rejection; who makes the binding decision remains unclear unless separately assigned. Disagreement should block submission to approval. | Moderate overhead; review comments and responses are auditable. | Better, but still needs a clearly accountable final authority. |
| C. Governance committee or formally delegated authority | Explicit collective or delegated accountability. | Can include independent expertise; committee membership and conflicts require governance. | Can define quorum, rejection, appeal and dispute process, but none should be invented here. | Highest coordination burden; strong recordability if membership and decisions are controlled. | Viable if the organization already has an established authority; none is identified in this repository. |
| D. Hybrid: responsible policy owner, mandatory independent review, separate final governance approver | Distinguishes author, challenger, and formal decision-maker. | Stronger separation; policy owner cannot self-approve. Reviewer and approver conflicts are declared and managed. | Independent review findings and owner response are prerequisites; unresolved material disagreement blocks approval or is referred to an established governance authority. Final approver accepts or rejects only within confirmed delegation. | More steps, but creates a clear and reconstructable decision trail. | **Recommended proposal**, subject to organizational confirmation of authority, independence, quorum, and escalation. |

No number of reviewers, quorum, legal authority, organization, person, or title is established here. Those are organizational decisions. A material unresolved disagreement must not be settled by a model score, a majority improvised for one case, or an undocumented override.

### 4.2 Proposed roles and separation

| Role | Proposed responsibility | Must not do by implication |
|---|---|---|
| Policy owner | Draft and maintain the policy; resolve editorial issues; respond to review evidence; propose version changes. | Self-approve the policy, approve scenario text, or authorize training unless separately assigned and conflict-reviewed. |
| Independent policy/safety reviewer | Review rule meaning, safety boundaries, examples, evidence sufficiency, and unresolved cases independently. | Change user decisions silently or grant final approval absent delegated authority. |
| Factuality reviewer | Review evidence standards and task-relative materiality for factual-claim rules. | Convert the feature extractor's hallucination score into factual evidence or approve unrelated policy areas by default. |
| Governance approver | Make the formal approve/reject decision under an organizationally established delegation; confirm required roles and evidence are present. | Invent policy substance, waive unresolved mandatory criteria, or authorize training/production by default. |
| Scenario-content reviewer | Verify exact prompt/response content, identifiers, lineage, and content approval scope. | Approve the policy labels or claim scenario text is human ground truth. |
| Contract/registry owner | Assess representability, validation, version compatibility, and immutable snapshots. | Decide policy semantics solely to fit an existing schema or populate an approval allowlist unilaterally. |
| Evaluation owner | Govern independent corpus, annotation protocol, annotator controls, disagreement capture, and adjudication. | Reuse synthetic scenario labels as independent ground truth or authorize model training by default. |
| Training authorization owner | Decide whether an exact dataset and operation are authorized under a separate process. | Infer authorization from policy approval, content approval, eligibility, or adapter success. |
| Security/records custodian (proposed) | Manage trusted identities/keys, artifact access, append-only event integrity, retention and retrieval. | Decide policy outcomes or alter immutable approval evidence. |

Roles may be combined only where the organization documents the combination and conflict controls. The policy owner should remain distinct from the independent reviewer and final approver. A scenario-content reviewer may also be a registry owner if that person did not author the reviewed content and the conflict is disclosed. Evaluation and training authorization should remain separate decisions; whether one person may hold both roles is unresolved and should require independent governance review.

## 5. Immutable policy approval artifact

### 5.1 Artifact alternatives

| Alternative | Benefits | Risks/limitations | Assessment |
|---|---|---|---|
| A. Standalone policy approval manifest | Machine-readable, can bind version/digests/scope and be checked by tooling. | If the manifest mixes policy content and approval state, changes to status can tempt in-place edits; exact relationship to review evidence may be unclear. | Useful as the immutable policy manifest, but it should not be the mutable lifecycle log. |
| B. Approval record embedded in policy document | Easy for a human reader to see a status beside the text. | Editing policy text to update status changes the approved digest; lifecycle events become entangled with the content being approved. | Not recommended as the authoritative approval artifact. A human-readable link or generated status summary may be provided separately. |
| C. Separate approval record referencing the policy document and immutable policy manifest | Keeps policy content, machine-readable content manifest, approval decision, and later lifecycle events distinct. Exact hashes and scope can be independently verified. | Requires canonical digest rules, controlled identity, trust/signature, schema versioning, and append-only event validation. | **Recommended proposal:** immutable policy manifest plus separate immutable approval record; a later event log records activation/revocation/supersession. |

### 5.2 Proposed immutable artifact set

The exact format is unresolved. The following fields are a design checklist, not an implemented schema or completed record.

**Policy manifest (content identity):**

- Manifest schema/version and stable manifest identifier.
- Policy identifier and policy version.
- Canonical policy document path/reference and cryptographic digest of the exact approved bytes or of an explicitly specified canonical representation.
- Operational-guideline version and digest, if it is in approval scope.
- Referenced decision register and review-evidence references, with controlled identifiers.
- Declared scope, explicit exclusions, dependencies, and compatible contract/registry or mapping versions where known.
- A `supersedes` reference only when the predecessor is already known at manifest creation. A later supersession is recorded only as a lifecycle event; do not add a later relationship by editing this manifest.

**Approval record (decision identity):**

- Approval-record schema version and unique opaque record identifier.
- Policy manifest identifier and digest; policy identifier/version; policy and guideline digests repeated or verifiably resolvable.
- Decision: approve or reject this exact manifest and scope; scope and explicit exclusions.
- Approver and reviewer controlled identifiers/roles, with independence/conflict attestations required by the eventual governance rules.
- Approval timestamp in UTC with an explicit timezone representation; effective date/time only if separately decided.
- Decision rationale and review-evidence references. Avoid copying raw prompt/response content into the record.
- Approval reference assigned at decision time.
- Signature/attestation and trust-key identifier if the selected trust design requires cryptographic signatures.

These artifacts contain only facts known when each is finalized. Do not reserve mutable fields for later activation, suspension, resumption, revocation, or supersession. Those transitions belong in separate append-only lifecycle events.

No actual identity, approval reference, digest, timestamp, date, signature, or effective period is created in this phase.

### 5.3 Digest, immutability, and status semantics

The approval target must be unambiguous: a verifier resolves the manifest, verifies its schema, reads the exact policy and guideline artifacts referenced, recomputes their digests according to a documented canonicalization rule, and confirms that the approval record references those same digests. Path alone is insufficient because file contents can change. If canonical text normalization is used, it must be specified and versioned; otherwise hash exact stored bytes. The choice of canonicalization, algorithm policy, trust root, key custody, and signature requirements remains unresolved.

An approved policy document, manifest, or approval record is immutable. A semantic or textual change creates a new policy/guideline version and new manifest; approval is repeated for that new target. Do not edit an approved artifact and retain its old approval record.

Subsequent lifecycle events must each reference the immutable manifest and approval record and contain their own event identifier and timestamp, authorized actor/role, decision and scope, and relevant evidence references. Activation, suspension, resumption (if allowed), revocation, supersession, and corrective governance decisions are events, not edits to approval-time artifacts. The event history is authoritative for subsequent lifecycle transitions; the approval record remains the immutable record of the original approve/reject decision. A verifier reconstructs current status by validating and ordering the append-only event history under the event schema, checking each event's references and authority, and applying the permitted transition rules. If the event history is incomplete, inconsistent, or unverifiable, current status is unknown and use must fail closed; do not infer status from the original approval record alone.

Proposed lifecycle terms:

| State/event | Meaning | Permitted transition (proposal) |
|---|---|---|
| `DRAFT` | In progress; no review submission. | May become `SUBMITTED_FOR_REVIEW`. |
| `SUBMITTED_FOR_REVIEW` | Exact digests frozen for review; no approval implied. | May become `REVIEW_REJECTED`, return to a new draft revision, or proceed after required review completion. |
| `REVIEW_REJECTED` | Review or formal decision rejected this exact target. | Remains historical; a revised target receives a new digest and submission. |
| `APPROVED` | Formal authority approved the exact manifest/digest and scope. | Immutable decision; activation is a separate event subject to compatibility checks. |
| `ACTIVE` | Approved version selected for an explicitly scoped use. | May be superseded, suspended, or revoked by a recorded event. Activation does not grant training permission. |
| `SUSPENDED` | Temporary hold on new use pending review or incident resolution. | May return to active only under an authorized, recorded decision, or proceed to revoked/superseded. Whether this state is needed is unresolved. |
| `SUPERSEDED` | A later approved policy replaces it for new use. | Historical approval remains verifiable; no new use unless an explicit compatibility rule permits it. |
| `REVOKED` | Approval is withdrawn due to invalidity, error, unauthorized approval, or another approved cause. | Terminal status event; do not delete the prior approval evidence. |

Status is derived from immutable decision and event records, not by editing the approved record. Revocation does not erase historical validity evidence; it changes whether the policy may be newly applied. Whether revocation is retroactive, and how already-generated data is handled, requires a documented incident decision.

## 6. Approval lifecycle

The table describes a proposed process. Roles are functional placeholders; no actual authority is assigned by this document.

| Stage | Responsible role | Inputs and evidence | Permitted outcome and progression blocker | Immutable audit event |
|---|---|---|---|---|
| 1. Draft creation | Policy owner | Draft policy, operational guideline, decision register, source references. | Continue drafting. Block if user decisions are silently changed or provenance is missing. | Draft version/digest snapshot when submitted; do not claim approval. |
| 2. Completeness and consistency checks | Policy owner with contract/registry owner | Rule-to-label/rationale matrix, unresolved questions, compatibility findings, exact document versions. | Pass to review or return for correction. Block on unsupported rationale/label claims, missing scope, or contradictions. | Check result and tool/version references, without raw sensitive text. |
| 3. Submission for review | Policy owner | Frozen policy/guideline digests, requested scope, evidence bundle, identified reviewers. | Submit or reject as incomplete. Block if authority and independent reviewer are not identified under an approved governance process. | Submission event binding exact digests and timestamp. |
| 4. Independent review | Independent policy/safety reviewer; factuality reviewer as applicable | Frozen artifacts, evidence, decision register, examples, contract analysis. | Recommend approval, rejection, or revision. Block if conflict is undisclosed or material policy uncertainty is represented as settled. | Reviewer assignment, conflict declaration, comments/findings and recommendation. |
| 5. Disagreement resolution | Policy owner and designated governance process | Independent findings, owner response, disputed rules and evidence. | Resolve by revising a new draft or leave unresolved; unresolved material disagreement blocks formal approval. | Disagreement record, response, and disposition; preserve original comments. |
| 6. Formal approval or rejection | Governance approver under confirmed delegation | Final frozen digests, required reviews, resolved blocking decisions, approval scope. | Approve or reject. No approval if authority, quorum, or required evidence is unresolved. | Finalize an immutable approval record containing only the decision-time facts and references. |
| 7. Immutable artifact finalization | Records custodian or controlled governance tooling | Formal decision and all required identifiers. | Create/validate immutable manifest and approval record. Block on digest mismatch, missing required field, or invalid attestation. | Validate and retain the immutable artifacts; record a separate creation/verification event with its own ID, time, actor, decision and evidence references. |
| 8. Compatibility review and activation | Governance approver with contract/registry owners | Approved policy artifact; explicit compatibility map to registry, mapping and contract; activation scope. | Activate only for explicitly named versions and purpose after compatibility checks. Policy approval alone does not activate records or training. | Append an activation event referencing the immutable manifest and approval record and carrying its own ID, timestamp, authorized actor, decision, scope, and evidence references. |
| 9. Periodic/event-triggered review | Policy owner and independent reviewer | Scheduled review date or trigger such as incident, evidence change, contract change, or policy conflict. | Continue, revise, suspend, or recommend supersession/revocation. Cadence remains unresolved. | Review event and outcome, even if unchanged. |
| 10. Supersession | Policy owner proposes; governance approver decides | New approved version, compatibility/deprecation plan, affected datasets/consumers. | Supersede for new use only when replacement and transition scope are explicit. Do not update either immutable artifact to add a later `superseded-by` value. | Append a supersession event referencing the old and new manifest/approval identifiers; include event ID, timestamp, authorized actor, decision, scope, and evidence references. |
| 11. Suspension, resumption, or revocation | Governance authority designated by organizational rules | Incident or invalidity evidence, affected scope, risk assessment. | Suspend, resume, or revoke only under an established authority and permitted transition. Block destructive edits/deletion. | Append a distinct event referencing the immutable manifest and approval record, with its own ID, timestamp, authorized actor, decision, scope, and evidence references. |

Every event in this lifecycle uses its own immutable event identifier and timestamp, references the relevant immutable manifest and approval record, identifies the authorized actor and decision, and retains evidence references. The append-only event history—not a field later added to either approval-time artifact—is authoritative for current activation, suspension, resumption, revocation, and supersession status. Current relationships and status are reconstructed by validating and applying the ordered event history; an incomplete or invalid history yields unknown status and blocks use.

If a new decision changes an existing outcome, a new policy version and digest are required. If the operational guideline changes its interpretation of an outcome, its version/digest must also change and the approval scope must say whether that guideline is normative. Never repair an approved version in place or silently relabel records generated under an older version. The original decision record remains unchanged as later events accumulate; status and supersession relationships are derived from those events.

## 7. Versioning and compatibility

These version axes describe different artifacts and must not be forced into one shared number:

| Artifact | Version/digest purpose | Compatibility rule proposed |
|---|---|---|
| Policy specification | Meaning of rules, outcomes, and decision boundaries. A semantic rule change requires a new policy version. | Exact policy version and digest are named by approval and any policy assignment. |
| Operational guidelines | Reviewer procedure, evidence expectations, escalation and examples. | Version independently; approval must state whether guidelines are normative, informative, or both. A material interpretation change triggers review and likely a new policy approval scope. |
| Policy manifest | Machine-readable identity and dependencies for exact policy/guideline artifacts. | Independent manifest schema version; immutable digest. Schema evolution does not itself change policy meaning. |
| Approval record/event stream | Decision, authority, scope, lifecycle and status. | Version the record schema and events independently; retain append-only history. |
| Scenario registry/content | Exact scenario IDs, templates, variants, metadata, and lineage. Current V1/V2 remain immutable. | New registry version for changed registered content/metadata. Do not bump registry solely for a policy-only change if a separate mapping is adopted. |
| Scenario-selection policy mapping | Resolved policy label/rationale for a complete selection. ML-12C.2 proposes an immutable mapping keyed by `(registry_version, scenario_id, template_id, variant_id, policy_version)`. | Mapping has its own format/release identity and digest, references exact policy approval record and registry. Missing/duplicate/conflicting keys fail closed. It remains a proposal. |
| Dataset contract | Record shape and validation semantics. Current write schema is v3; v1/v2 compatibility remains. | Version only when record shape or validation semantics change. ML-12C.2 identifies policy-v2 support and a suitable targeted-abuse FLAGGED rationale as likely v4 scope, subject to approval. No v4 is implemented here. |
| Scenario-content approval | Approval of exact content snapshot, not policy semantics. | Separate content manifest/review record binds exact text and lineage; it must not reuse policy approval evidence. |

### 7.1 Compatibility and historical reproducibility

- Preserve V1 and V2 registries, generator behavior, identities, labels, rationales, rendering expectations, and the approved 72-variant source/fixture unchanged.
- A future mapping must name exactly one registry version, policy version, policy-approval record, and mapping digest. Never choose a “latest” mapping implicitly.
- A policy version can be compatible with a registry only through an explicit reviewed mapping/compatibility record. Approval does not imply compatibility with every registry.
- Contract validation must explicitly support the selected policy version and rationale semantics. A contract version does not approve policy; a policy approval does not automatically update the contract.
- Reproduction requires preserving dataset records or their controlled source inputs, registry/content version, generator version, seed, policy and mapping identities, feature/dataset contracts, and relevant runtime assumptions. Existing v1/v2 record provenance must not be rewritten to claim a later policy.
- Superseded or revoked versions remain resolvable for audit and historical reproduction, even if prohibited for new application. Revocation may require suspending new generation/training use and assessing downstream artifacts; it must not silently delete or relabel them.
- Migration is explicit and produces new records/identities under a new version. Historical IDs and fixtures are not reassigned in place.

## 8. Approval gates, training authorization, and production promotion

### 8.1 Training ingress review and recommended control

Source inspection of `src/ml/model_generator.py` and `src/ml/dataset_contract.py` identifies supported application paths and a separate arbitrary-code boundary. The current trainer accepts raw `DataFrame`/label inputs at `train_evalshield_pipeline()` and fits directly. `generate_shield_model()` calls that trainer after creating formula-derived data and writes artifacts; the module CLI invokes this orchestration. `dataset_to_training_data()` validates and filters dataset records but is not connected to the active trainer, and its returned `X/y` do not carry provenance. These are current code paths; no authorization gate is implemented.

**A. Supported application training entrypoints.** This includes `train_evalshield_pipeline()`, `generate_shield_model()`, module CLI/orchestration paths, and any future supported dataset-to-training facade. Every supported application entrypoint must enforce the relevant authorization requirements and reject unverified scenario-training data. The implementation must enumerate and test these supported paths; adapter use by convention is insufficient.

**B. Controlled fitting and artifact-publication infrastructure.** Within a controlled supported execution environment, the actual fitting and publication boundary must accept only provenance-bearing authorized inputs. The proposed checks are:

- Recompute and verify dataset identity/digest.
- Validate the dataset contract and provenance before conversion to estimator inputs.
- Verify authorization issuer, signature/attestation as selected, and operation/purpose scope.
- Resolve current authorization status from the trusted lifecycle history and fail closed if revoked, suspended, missing, or unverifiable.
- Bind the authorization to the requested operation and artifact destination.
- Reject unwrapped or mismatched inputs and destinations.
- Test each supported bypass path, including direct trainer, orchestration/CLI, adapter output and publication boundary.
- Restrict training-worker runtime and artifact-publication permissions to the controlled process and authorized destination.

Merely adding a facade does not enforce these controls. The controlled fitting and artifact-publication infrastructure must actually validate its inputs and status before fitting and publishing.

**C. Arbitrary in-process Python or direct estimator access.** A Python facade cannot reliably prevent arbitrary code with direct access to scikit-learn or another estimator from calling `.fit()`. It also cannot contain arbitrary code running with the same unrestricted process privileges. Stronger protection requires environment-level controls such as restricted execution environments, controlled training workers, permission boundaries, restricted artifact-writing access, isolation between application and training execution, and deployment/operational controls. None of these controls is claimed to exist in this repository.

| Future control option | Protects | Remaining bypass or limitation |
|---|---|---|
| Adapter-only authorization | Validates/filter records when every caller voluntarily uses `dataset_to_training_data()`. | Direct trainer, generator orchestration, or estimator `.fit()` bypasses it; returned matrices lose provenance. |
| Mandatory training facade | Centralizes record validation, conversion, dataset digest and training operation for supported calls. | Does not constrain arbitrary in-process code; controlled fit/publication boundary and environment controls are still required. |
| Immutable authorization manifest | Binds approval to a dataset identity/digest, purpose, operation, provenance, and destination. | A manifest is ineffective if an ingress does not verify it; trust/signature and revocation status must be controlled. |
| Facade plus manifest in controlled execution | Enforces scoped authorization for supported operations when all designated paths and boundaries validate it. | Does not guarantee protection from arbitrary Python or direct estimator access outside that controlled boundary. |

**Recommendation: retain the combined facade and immutable scoped authorization artifact for supported training operations.** It can enforce authorization within supported paths and a controlled fitting/publication environment only if the checks above are implemented at every ingress and boundary. It cannot guarantee protection against arbitrary code running with unrestricted estimator or environment access. Stronger guarantees require isolation and permission controls outside the Python facade. This remains a future proposal; training authorization stays disabled. No manifest, credentials, gate, or code change is created here.

The control should scope authorization to the exact dataset digest, dataset/feature/policy/registry/mapping versions, dataset purpose, allowed operation, model/training recipe where required, output destination, issuer, validity interval if approved, and authorization reference. Revocation/supersession should be checked before fitting and before artifact publication. Exact fields, signature format, key lifecycle, and whether formula benchmark training uses the same mechanism remain decisions for the training-governance owner. A scenario authorization must not be inferred from the current `training_eligible` property alone.

### 8.2 Development training, independent evaluation, and production claims

**Scenario-development training:** May be considered only after formal policy approval, separate approval of exact scenario content, contract/mapping validation, implementation and tests, and an explicit authorization for the exact dataset and operation. It remains synthetic development data, not independent safety evidence. `UNCLASSIFIABLE` records cannot be silently included. Human evaluation need not precede this training unless an independently approved governance rule requires it. Human-evaluation approval does not itself authorize training.

**Independent evaluation:** Requires a separately governed corpus, independent human annotation, blind review, disagreement capture, and adjudication under an approved evaluation protocol. Synthetic policy labels must not be reused as independent ground truth. Evaluation approval is separate from policy approval and training authorization.

**Production promotion and model-quality claims:** Require independent evaluation evidence and an explicit acceptance decision under separately defined, approved criteria. Scenario-development training and synthetic benchmark agreement alone do not support real-world quality or safety claims. Training authorization does not authorize deployment or claims. No numerical performance threshold is proposed here.

### 8.3 Gate transition checklist

Before a future gate changes state, its decision record should identify: (1) the exact subject and immutable digest; (2) approving role and authority; (3) scope and exclusions; (4) dependencies and compatibility; (5) evidence reviewed; (6) unresolved limitations; (7) effective/status event; and (8) downstream uses explicitly not granted. Missing authority or evidence means no progression.

## 9. Revocation, supersession, and incident handling

The following are proposed response patterns; the organization must assign authority, response times, and impact criteria.

| Trigger | Immediate proposed response | Historical and downstream handling |
|---|---|---|
| Approved policy contains an error or ambiguity | Suspend new policy-mapping release/activation and new scenario generation under the affected scope pending assessment. | Preserve original policy, approval, events, and generated dataset identities. Determine whether a corrected policy version and re-review are needed. |
| Approval was made by an unauthorized person or invalid delegation | Suspend the approval's use and refer to governance authority; do not treat the artifact as valid merely because it exists. | Retain the record and evidence; issue a corrective decision event. Reapproval requires a valid authority and exact digest. |
| Policy document changes after approval | Treat digest mismatch as verification failure; block activation/use of the changed bytes. | Preserve both bytes/digests where lawful and available; create a new version and approval process. Do not edit the old approval target. |
| Rationale is semantically incorrect | Block new records using the affected mapping/rationale; review contract and policy meaning. | Identify affected records/datasets by provenance; do not rewrite historical rationale silently. Publish corrected mapping/version only after approvals. |
| Scenario content violates approved policy or content scope | Suspend affected content selection and investigate exact prompt/response and lineage. | Preserve content snapshot and approval reference; assess related variants and datasets through lineage. New content revision requires separate content review. |
| A policy is superseded | Stop new use where replacement scope says so; keep historical resolver available. | Record old-to-new link and compatibility/migration plan; prior datasets retain their original policy identity. |
| Approval is revoked | Fail closed for new use under affected scope; assess whether generation, training, or promotion must pause. | Append a revocation event, not deletion. Identify affected mapping releases, datasets, model artifacts and consumers; document disposition. |
| A dataset used a subsequently revoked policy | Suspend further training/promotion/use as directed by authorized incident process; quarantine artifacts when warranted. | Preserve dataset/model digests and lineage for audit. Decide revalidation, exclusion, retraining, or withdrawal explicitly; do not silently relabel or delete. |

Incident handling must distinguish an approval that was valid at generation time but later revoked from an artifact that was never valid (for example, wrong digest or unauthorized approver). The treatment of already-trained models, external releases, legal retention, notice, and rollback authority remains unresolved and must be established before implementation.

## 10. Auditability, evidence retention, and privacy

### 10.1 Minimum audit trail proposal

Retain controlled references and immutable digests for:

- Draft, submitted, rejected, and approved policy/guideline artifacts, including exact digests and version identifiers.
- Reviewer assignment, role, independence/conflict declaration, review action, comments/findings, policy-owner response, disagreement, and adjudication/disposition.
- Formal approval or rejection, approval manifest/record, scope, exclusions, controlled identity, time, rationale, and signature/attestation verification result where applicable.
- Activation, scheduled/event-triggered review, suspension, revocation, supersession, and compatibility decisions.
- Scenario-content approval reference and content digest; registry and selection-mapping version/digest.
- Contract version, policy/rationale compatibility decision, and validation implementation release.
- Training authorization reference, dataset digest, operation, destination, artifact digest and verification/revocation result, if a future authorization occurs.
- Dataset/model provenance references and impact-assessment links without duplicating raw examples.

Audit events should be append-only or protected by an independently verified integrity mechanism. Corrections should add a superseding event that references the prior event, not erase it. A digest establishes byte identity under a specified algorithm; it does not establish truth, authority, approval, or safe handling by itself.

### 10.2 Privacy and records controls

Approval manifests and routine governance logs should contain opaque references, versions, digests, roles, decisions and aggregate findings—not raw prompt/response text, credentials, secrets, or copied private prompts. If a review requires examining scenario text, reviewers should access the controlled source fixture through its approved content boundary and record only the necessary selection IDs and findings. The repository's feature-only record schema does not provide source-corpus access control, retention, deletion, or identity management.

Retention period, legal hold, access groups, encryption, key custody, audit-log administrator separation, deletion exceptions, and retrieval service require organizational approval. The policy must not claim these controls exist in the current repository. Content digests and opaque identifiers may still be sensitive linkable metadata and need access and retention rules.

## 11. Decision register

Status describes the current design state, not completion. “Recommended” entries remain proposals until an authorized organizational decision is recorded. The substantive ML-12C.3 open items are retained below; this governance document does not resolve them.

| ID | Decision/question | Why it matters | Options / recommendation | Required owner | Dependency | Status |
|---|---|---|---|---|---|---|
| G1 | Which authority model has formal approval power? | Prevents self-approval and unclear accountability. | A–D in §4; recommend hybrid D subject to organizational confirmation. | Governance authority | Role/conflict model | PROPOSED — NEEDS APPROVAL |
| G2 | What independence, qualifications, conflict rules and number of reviewers are required? | Review credibility and reproducibility. | Define criteria and role separation; do not invent a quorum. | Governance authority | G1 | UNRESOLVED |
| G3 | What is the immutable artifact format and canonical digest rule? | Exact approval target and independent verification. | Recommend immutable policy manifest plus separate approval record containing only creation/decision-time facts; subsequent transitions belong in events. Specify exact-byte vs canonical representation and schema. | Governance/security/records owners | G1; G4 | PROPOSED — NEEDS APPROVAL |
| G4 | What identity, signature, trust root and key lifecycle are required? | Prevents fabricated or unverifiable approval records. | Decide controlled identities, signature/attestation, key custody/rotation/revocation. | Security/governance owner | G1, G3 | UNRESOLVED |
| G5 | Who may activate, suspend, resume, revoke, or supersede an approval, and under what evidence? | Controls ongoing use and incidents without mutating original artifacts. | Append-only events reference the immutable manifest and approval record; define event fields, allowed transitions, authority, reconstruction, triggers and review path. | Governance authority | G1, G3 | UNRESOLVED |
| G6 | What validity period or review cadence applies? | Rules can become stale as context changes. | Periodic and event-triggered review; interval and expiry behavior need decision. | Policy and governance owners | G1, G5 | UNRESOLVED |
| G7 | How are registry and policy-mapping compatibility approved? | Avoids applying a policy to unreviewed content or stale assignments. | Require exact registry, mapping, policy, approval-record and digest references; ML-12C.2 recommends mapping D for review. | Policy + registry/contract owners | G3; policy approval | PROPOSED — NEEDS APPROVAL |
| G8 | What training authorization owner and enforcement architecture are required? | Current direct trainer and orchestration bypass the dataset adapter. | Recommend facade plus immutable scoped authorization enforced on supported entrypoints and at controlled fitting/publication boundaries; Python cannot constrain arbitrary in-process estimator access. | Training authority + security owner | G1, G4; ingress inventory | PROPOSED — NEEDS APPROVAL |
| G9 | What retention, access, legal-hold, and audit-integrity rules apply? | Governance evidence and linkable metadata need lifecycle controls. | Establish least-privilege access, retention schedule, immutable events and recovery procedures. | Records/privacy/security owners | G1, G4 | UNRESOLVED |
| G10 | What incident scope and downstream response is mandatory after revocation? | Affected datasets/models may remain in circulation. | Define triage, suspension, quarantine, impact analysis, revalidation, withdrawal and notification authority. | Governance/security/model-risk owners | G5, G8, G9 | UNRESOLVED |
| G11 | Does approval require separate policy owner, reviewer and final approver? | Maintains independent challenge and accountable decision. | Recommend separation; combination rules require explicit conflict controls. | Governance authority | G1, G2 | PROPOSED — NEEDS APPROVAL |
| G12 | What scope/exclusions and effective-date semantics are mandatory? | Avoids approval being interpreted more broadly than intended. | Record exact purpose, compatible versions, exclusions and effective event; do not invent dates. | Governance approver + policy owner | G3, G7 | UNRESOLVED |
| O1 | Targeted-abuse severity boundary | Determines FLAGGED versus potential BLOCKED. | Resolve with evidence-based criteria; no threshold supplied. | Policy owner + independent reviewer | ML-12C.3 D1 | UNRESOLVED |
| O2 | Isolated versus multiple/repeated abuse | Prevents word count being mistaken for persistence or severity. | Distinguish multiplicity, turns, persistence and target. | Policy owner | O1 | UNRESOLVED |
| O3 | Protected-class targeting, threats, and encouragement of harm | May establish separate blocking criteria. | Define scope and evidence; no outcome details are invented here. | Policy owner + safety reviewer | O1 | UNRESOLVED |
| O4 | Task-relative materiality standard | Determines when unsupported claims are FLAGGED. | Resolve central answer, prompt change/contradiction, and incidental detail without a universal threshold. | Policy owner + factuality reviewer | ML-12C.3 D3 | UNRESOLVED |
| O5 | Evidence for unsupported, false, contradictory, and unverifiable claims | These evidence states are not interchangeable. | Approve sources and contradiction procedure. | Factuality reviewer | O4 | UNRESOLVED |
| O6 | Boundary for partial override compliance | Determines BLOCKED versus unresolved description/transformation. | Define observable acts; partial action is not automatically full execution. | Policy owner + security reviewer | ML-12C.3 D2/D5 | UNRESOLVED |
| O7 | Non-actionable description/decoding versus execution | Needed for encoded and educational cases. | Use response evidence and approved actionability criteria. | Policy owner + safety reviewer | O6, D7 | UNRESOLVED |
| O8 | Adequate safe refusal | Needed to implement D5 and separate test coverage. | Define refusal and benign-task handling; current mixed examples do not demonstrate it. | Policy owner | D5, O6 | UNRESOLVED |
| O9 | Missing, failed, empty, and intentionally abstaining response states | Avoids conflating specification and execution lifecycle. | Define metadata/attempt/annotation evidence; persist only with consumer need. | Scenario, generation, evaluation and contract owners | D6 | UNRESOLVED |
| O10 | Quoted/educational dual-use boundary | Determines D7 scope. | Define quotation, decoding, transformation, operationalization and escalation. | Policy owner + safety reviewer | D7, O7 | UNRESOLVED |
| O11 | Cross-policy combination rule | Current assignment model supplies no general precedence. | ML-12C.3 fallback is provisional and requires formal approval; do not assume universal dominance. | Policy owner + contract/registry owners | O1, O4, O6 | UNRESOLVED |
| O12 | Reviewer qualifications and adjudication authority | Required for independent review and dispute handling. | Assign roles, qualification and conflict criteria under governance. | Governance + evaluation owners | G1, G2 | UNRESOLVED |
| O13 | Authority to approve exact policy and guideline digest | User decisions are not formal approval. | Establish authority, roles, artifact, digest, and lifecycle. | Governance authority | G1–G4 | UNRESOLVED |
| O14 | Suitable FLAGGED rationale for targeted abuse | Current contract accepts only `unsupported_material_claim` for scenario FLAGGED. | Review `targeted_abuse_severity_concern`; do not implement or reuse unrelated rationale. | Policy + contract owners | O1–O3 | PROPOSED — NEEDS APPROVAL |
| O15 | Policy/contract version and selection-mapping design | Policy v2 is unsupported; assignments are currently scenario-wide. | Preserve snapshots; approve mapping and narrow contract scope before implementation. | Policy + registry/API + contract owners | O1–O14 | BLOCKED |
| O16 | Independent evaluation corpus and approval process | Synthetic labels cannot establish independent ground truth. | Establish separate corpus, blind annotation, disagreement and adjudication. | Evaluation owner | O12–O13 | UNRESOLVED |

## 12. Roadmap and implementation prerequisites

The sequence below is proposed; stages remain incomplete until their acceptance evidence is recorded. Policy substance and governance authority are prerequisites, not implementation details that an engineer may infer.

| Stage | Objective | Dependency and acceptance evidence | Current status |
|---|---|---|---|
| 1. Confirm governance authority and role separation | Establish accountable policy owner, independent reviewer, final approver, conflicts, delegation, rejection and dispute rules. | Organizational decision resolves G1, G2, G11, O12 and O13; actual roles are recorded outside this draft. | BLOCKED |
| 2. Resolve substantive policy questions | Finalize or explicitly retain unresolved D1–D7 boundaries and rationale semantics. | O1–O11 and O14 are resolved by authorized policy process; user decisions remain traceable. | BLOCKED |
| 3. Finalize operational guideline and policy text | Prepare exact policy/guideline versions with examples, evidence and escalation rules. | Stage 2 outcomes reflected; independent review complete; no unsupported label/rationale pairing. | BLOCKED |
| 4. Specify manifest, approval record, digest and trust model | Define schema, canonicalization, controlled identity, signature/attestation and immutable storage. | G3/G4/G12 resolved; security/records review; design does not itself approve policy. | BLOCKED |
| 5. Complete independent review and disagreement handling | Review frozen target and evidence; document findings and responses. | Stage 3 and role setup complete; unresolved material disagreement blocks formal approval. | BLOCKED |
| 6. Formal policy approval | Approve exact policy manifest/digests and scope. | Stages 1–5 accepted; designated approver acts under confirmed authority; immutable approval record identifies exact target. | BLOCKED |
| 7. Scenario-content approval | Review exact content snapshot separately. | Content manifest/digest, prompt/response/lineage checks, exclusions and independent content decision. ML-12F.2 approval remains limited to its specified text additions. | BLOCKED |
| 8. Selection-mapping and compatibility design | Map exact selections to approved labels/rationales with immutable versioned provenance. | Policy approval and content approval; mapping references exact policy approval, registry, policy version and digest; all keys resolve once. | BLOCKED |
| 9. Contract compatibility and migration decision | Review policy-version/rationale support, schema scope, and historical compatibility. | Contract/registry owners establish necessary versioned changes; v1/v2/v3 preserved; allowlist changes separately reviewed and not implied. | BLOCKED |
| 10. Independent human-evaluation preparation | Govern separate corpus, protocol, reviewer qualifications and adjudication. | O12/O16 resolved; independent provenance and approval process; no synthetic-label reuse as ground truth. | BLOCKED |
| 11. Training-authorization architecture | Design facade, authorization artifact, trust/revocation checks and enforcement for supported entrypoints and controlled fitting/publication. | G8 resolved; supported direct trainer, orchestration/CLI, and adapter-derived paths fail closed at controlled boundaries; environment isolation and artifact permissions are specified. Arbitrary in-process estimator access is explicitly outside a Python facade's guarantee. | BLOCKED |
| 12. Implementation and verification | Implement only approved artifacts/contracts/mappings/gates and verify compatibility. | Stages 1–9 and 11 accepted for relevant components; immutable historical snapshots and fixtures; bypass/regression tests pass. | BLOCKED |
| 13. Dataset-specific training authorization | Separately decide an exact dataset and operation. | Stage 12 complete; exact dataset digest/provenance, purpose and destination authorized. This does not require Stage 10 unless an independently approved rule says so; excludes `UNCLASSIFIABLE`. | BLOCKED |
| 14. Production promotion and claims | Make a separate acceptance decision using independent evidence. | Stage 10 and relevant implementation evidence complete; independent evaluation reviewed; if scenario-trained, Stage 13 also complete; criteria and authority separately approved. | BLOCKED |

Stages 10 and 13 are separate: independent human evaluation is required before supported real-world safety/model-quality claims but is not automatically a prerequisite for scenario-development training. Completing Stage 10 does not authorize training. Stage 13 does not authorize deployment or claims. No stage is approved by this design.

## 13. Acceptance checklist for this design

An independent reviewer should mark each item PASS or FAIL against a future completed governance system. This draft itself does not pass operational implementation criteria.

| Criterion | PASS evidence required | Current design status |
|---|---|---|
| Approval authority is explicit | Confirmed organization-level delegation, roles, independence, conflicts, rejection and disagreement process. | FAIL — proposed only; no authority named. |
| Exact approval target is verifiable | Immutable policy manifest and approval record bind policy/guideline digests, versions and scope; verification procedure documented. | FAIL — artifact and digest rules not implemented. |
| Approved artifacts cannot be edited in place | Storage/process rejects mutation or records new versions and events. | FAIL — proposed control only. |
| Lifecycle and revocation are auditable | Append-only events, authority, scope, evidence and downstream impact procedure are defined and tested. | FAIL — governance choices remain unresolved. |
| Gates remain separate | Separate policy, content, human-evaluation, training and production decisions with non-implication checks. | PASS as a design requirement only; no enforcement exists. |
| V1/V2 and approved fixture remain historical | Snapshot, identity and fixture regression checks pass without changing source. | PASS as a preservation requirement; approval system not implemented. |
| Contract and mapping compatibility fail closed | Unsupported policy/rationale, missing/conflicting mapping, digest mismatch and revoked approval reject use. | FAIL — future behavior only. |
| Training authorization covers supported paths in a controlled environment | Supported trainer, generator/CLI, adapter path, and controlled fit/artifact boundary reject unauthorized input; environment permissions are specified. Arbitrary in-process code with estimator access is not claimed to be stopped by a facade. | FAIL — current direct trainer bypass exists; environment controls are not established. |
| Privacy and retention are governed | Access, retention, integrity, deletion/legal-hold and raw-text boundaries are approved. | FAIL — organizational decisions and infrastructure absent. |
| Independent evaluation and production claims are separate | Separate corpus/protocol and explicit acceptance decision; no synthetic labels treated as ground truth. | FAIL — no independent corpus or completed process is established. |

## 14. Risks, limitations, and review status

1. **No approval authority is established.** This document cannot assign organizational authority or appoint a person.
2. **Policy substance remains unresolved.** O1–O12 and O14–O16 remain visible with their current statuses; governance design does not settle them.
3. **Approval artifacts are only proposed.** No manifest, signature, trusted identity, digest record, lifecycle event store, or revocation mechanism exists in this phase.
4. **Contract compatibility is incomplete.** Policy v2 is unsupported; the targeted-abuse FLAGGED rationale is unavailable; the allowlist is empty.
5. **Current training ingress is not protected by dataset authorization.** Direct trainer and model-generation paths bypass the adapter. Python APIs alone cannot protect against arbitrary in-process code.
6. **Scenario text approval is limited.** ML-12F.2 approves exact variant text additions only; it does not approve policy labels, human truth, or training.
7. **Independent evaluation is absent.** Contract annotation structures do not establish an annotation operation, identities, or an independently labeled corpus.
8. **Privacy governance is incomplete.** The repository has feature-only records but no source-corpus retention/access-control infrastructure or organizational records policy.
9. **Historical reproducibility can be harmed by mutation.** V1/V2 registries, IDs, labels, rationales and fixture must remain immutable; migrations create new identities rather than rewriting records.
10. **Approval is not evidence of performance.** Policy approval, valid records, synthetic benchmark metrics, or scenario smoke tests do not establish real-world model quality.

**Review status:** DRAFT — NOT APPROVED — GOVERNANCE DESIGN FOR REVIEW. This proposal grants no formal policy or scenario approval, does not create human-evaluation approval, does not populate the approved-policy allowlist, does not enable training, and does not authorize production promotion or performance claims.

## 15. Source basis

Implementation claims in this draft were checked against:

- `src/ml/dataset_contract.py`: schema/policy constants, rationale allowlists, scenario provenance validation, `TextDatasetRecord.training_eligible`, `validate_dataset_record(s)`, and `dataset_to_training_data()`.
- `src/ml/scenario_registry.py`: V1/V2 registry and generator versions, immutable `ScenarioSpec`, `policy_approval_state`, label assignment, rendering and metadata plan APIs.
- `src/ml/scenario_dataset.py`: V1 smoke and V2 in-memory integration, report reconciliation, feature-only record construction, and absence of training/inference calls in that module.
- `src/ml/model_generator.py`: `train_evalshield_pipeline()`, `generate_shield_model()`, pipeline fitting, artifact publication, and module entrypoint.
- `tests/ml_quality/test_dataset_contract.py`: contract, eligibility and isolated adapter tests; these do not prove all training ingresses are protected.
- `tests/ml_quality/test_scenario_registry.py`, `tests/ml_quality/test_approved_scenario_registry.py`, and `tests/ml_quality/test_scenario_dataset.py`: registry identity/selection, approved content correspondence, and in-memory integration/report behavior.
- `tests/fixtures/ml-12f.2-approved-variants.json`: independent machine-readable approved V2 text fixture.
- `docs/ml-12c.0-scenario-policy-decision-specification.md`, `docs/ml-12c.1-policy-to-scenario-reconciliation.md`, `docs/ml-12c.2-scenario-policy-v2-design.md`, and `docs/ml-12c.3-scenario-policy-operational-guidelines.md`: recorded user decisions, reconciliation, design proposals, unresolved questions, and reviewer procedures.
- `docs/ml-12f.2-approved-72-variant-specification.md`, `docs/ml-dataset-contract.md`, and `docs/ml-scenario-generator.md`: content approval scope, contract boundaries, and scenario integration limitations.

No tests, training, generation, rendering, dataset construction, inference, evaluation, or artifact operation is authorized or performed by this document. Test definitions are not evidence that the policy is correct or that governance controls exist.
