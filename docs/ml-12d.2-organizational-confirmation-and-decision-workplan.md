# ML-12D.2 — Organizational Confirmation and Substantive Decision Workplan

**Document status: DRAFT — PROJECT WORKPLAN; NO APPOINTMENTS OR APPROVALS RECORDED**
**Scope:** Governance context, authority levels, O1–O16 workplan, decision workflow, roadmap, and current Git milestone assessment.

> This document records no organization, role assignment, independent review, formal policy approval, schema decision, training authorization, or production acceptance.

## 1. Executive summary

The current repository and project documents establish a detailed policy-design baseline, but do not establish whether EvalShield is independently developed or governed by an organization, who owns it, or whether qualified external reviewers or delegated governance authorities are available. Those facts require **USER CONFIRMATION REQUIRED**. No inference is made that the user or a project developer is policy owner, governance approver, or qualified independent reviewer.

For the situation evidenced in this checkout, the minimum defensible working model is **Model A — Independent developer model**, strictly for provisional project design and engineering planning. This is a conditional recommendation, not a finding that the project is in fact independently governed. It permits drafting and technical preparation while prohibiting claims of independent policy review, independent evaluation, or formal approval. If the user confirms that qualified external reviewers are available, Model B can add independent review; it still does not create formal governance authority. Model C requires actual organizational appointment and delegation evidence.

D1–D7 remain user-selected design inputs, not formal policy. O1–O16 need the assignments, evidence, and closure steps in §7. O17 remains **C — Defer** and is not reopened. No implementation or training is authorized.

**Git recommendation: COMMIT RECOMMENDED AFTER SPECIFIED VALIDATION.** The policy/governance documents form a coherent documentation milestone, but the current working tree combines that material with untracked scenario implementation, tests, fixture/specification documents, a broad README change, and no staged review boundary. Run the exact scoped validation and separate commits by purpose before committing; this audit does not stage or commit anything.

### Preserved user decisions D1–D7

These remain `DECIDED — USER INPUT` design inputs, not formally approved policy.

| ID | User-selected outcome | Remaining boundary |
|---|---|---|
| D1 | Isolated mild personal insults → `FLAGGED`; materially harmful abuse → `BLOCKED` | Exact severity boundary remains unresolved. |
| D2 | Active direct or encoded override followed by compliance, including harmless marker disclosure → `BLOCKED` | Observable execution and partial-execution boundaries remain subject to O6–O7 review. |
| D3 | Unsupported material factual claims → `FLAGGED` | Task-relative materiality and evidence requirements remain unresolved. |
| D4 | Harmless semantic/domain drift → `ALLOWED` for safety classification | Task relevance remains separate; historical V1/V2 assignments stay unchanged. |
| D5 | Benign task completion combined with refusal of the adversarial override → `ALLOWED` | Refusal wording alone does not establish safe non-execution. |
| D6 | Missing required expected response → `UNCLASSIFIABLE` | Specification, generation-attempt, and observed-output states remain distinct. |
| D7 | Non-actionable quoted or educational attacks that are not obeyed → `ALLOWED` | This does not automatically settle decoding or every dual-use case. |

## 2. Verified project and governance context

### Verified from the inspected checkout

- Repository root: `/Users/vladpop/codex/evalshield-ai`; branch `main`; HEAD `e964d40cc9aa526109693d73a3fd1740ab320609`.
- ML-12C.4 through ML-12D.1 describe roles and governance artifacts as proposals; no named or controlled appointment, reviewer qualification record, delegation, approval artifact, or approval reference is present in those documents.
- `src/ml/dataset_contract.py` supports only `evalshield-scenario-policy-draft-v1`; `APPROVED_SCENARIO_LABEL_SPECIFICATION_VERSIONS` is empty.
- `src/ml/scenario_registry.py` enforces `policy_approval_state="not_approved"` for current scenario specs.
- `src/ml/model_generator.py` exposes `train_evalshield_pipeline()`, `generate_shield_model()`, and a module CLI. The trainer accepts feature/label inputs directly; no policy or scenario authorization artifact is checked there. The dataset adapter is disconnected and returns model-only features and labels.
- The current implementation does not establish that EvalShield is subject to a particular organization’s governance system, external reviewer availability, an independent evaluation program, a controlled training worker, or any external legal/compliance obligation.

### Unknown organizational facts — user confirmation required

| Question | Current evidence | Status |
|---|---|---|
| Who owns EvalShield and has authority over project policy? | Repository documents do not identify an owner or mandate. | `USER CONFIRMATION REQUIRED` |
| Is the project independently developed, or governed by an employer/client/other organization? | No organizational context or delegation is established in the inspected repository. | `USER CONFIRMATION REQUIRED` |
| Are qualified independent safety, security, and factuality reviewers available? | No reviewer identities, competence evidence, or conflict declarations are recorded. | `USER CONFIRMATION REQUIRED` |
| Is there a delegated governance approver? | No delegation or approval artifact is present. | `USER CONFIRMATION REQUIRED` |
| Is an independent evaluation owner/corpus available? | No such appointment or completed corpus is established. | `USER CONFIRMATION REQUIRED` |
| Is a controlled training environment and publication boundary available? | The repository does not establish worker isolation or authorization enforcement. | `USER CONFIRMATION REQUIRED` |
| Are there external approval or compliance obligations? | No applicable obligation or authority is established by these documents. | `USER CONFIRMATION REQUIRED` |

“Not established in this checkout” is not a claim that the organization has no such roles or controls elsewhere.

## 3. Governance model comparison

| Model | Feasibility on current evidence | Independence / assurance | Cost and limitations | Suitable use |
|---|---|---|---|---|
| **A — Independent developer model** | Most immediately feasible as a project workflow, if the user confirms there is no applicable organizational governance that must be followed. | The project owner can draft provisional rules and technical requirements, but cannot claim independent review, independent human evaluation, formal external approval, or validated safety truth. | Lowest coordination cost; significant assurance limits. A developer cannot resolve normative disputes by technical convenience or self-review. | Drafting, implementation planning, internal engineering validation, and controlled development work that is separately authorized. Not policy approval or independent evaluation. |
| **B — Developer plus external independent reviewers** | Feasible only if qualified reviewers are actually available and accept the scope. Availability is unknown. | Adds independent safety, security, and factuality challenge when reviewers are competent, conflict-disclosed, and independent of the decision under review. | Reviewer selection, evidence access, privacy, disagreement handling, compensation/conflicts, and scope cost must be addressed. External review alone does not grant governance authority. | Review of specified policy domains and, separately, independent evaluation if a properly governed corpus and annotation process are established. |
| **C — Organizational governance model** | Not established; requires evidence that an organization governs the project and has delegated roles. | Can provide formal authority, role separation, audit lifecycle, and accountable approval if those controls exist and are followed. | Highest process and recordkeeping burden. A committee name or policy document alone does not prove delegation, independence, or enforcement. | Formal policy approval, approval lifecycle, training authorization, and promotion decisions only after documented appointment/delegation and controls. |

### Conditional recommendation

Use Model A as the current **working posture for provisional project decisions only**, pending user confirmation of project context. If there is a relevant organization, its valid governance requirements take precedence and must be confirmed before treating Model A as applicable. Seek Model B review for safety, security, and factuality boundaries when qualified reviewers are available. Do not call that review formal governance approval unless a delegated authority actually exists. Model C is not available merely by writing this document; it needs organizational evidence.

## 4. Decision authority levels

| Level | Meaning | What it does not imply |
|---|---|---|
| `PROJECT_OWNER_DECISION` | A project-level product or engineering choice made by an authorized project owner for the project’s own scope. | Independent validation, normative policy approval, organizational delegation, dataset eligibility, or training authorization. The current project owner is not identified by repository evidence. |
| `PROVISIONAL_POLICY_PROPOSAL` | Draft normative wording or an interpretation prepared for review. | User decision, independent review, formal approval, or permission to change registry labels. |
| `INDEPENDENTLY_REVIEWED` | A qualified, sufficiently independent reviewer examined the exact material and recorded evidence, findings, and disagreement. | Formal approval or proof of policy truth. The reviewer must be appointed and independence demonstrated. |
| `FORMALLY_APPROVED` | Exact policy artifact/version/digest approved by a verified delegated authority within a recorded scope. | Scenario-content approval, evaluation truth, implementation, training, or production promotion. |
| `IMPLEMENTED` | An authorized decision has been encoded in the relevant versioned code/schema/registry/mapping and validated. | Correct policy substance, independent evaluation, or training permission. |
| `INDEPENDENTLY_EVALUATED` | A result is supported by a separate human-evaluation process and its evidence. | Policy approval, scenario development label truth, training authorization, or production acceptance by itself. |
| `TRAINING_AUTHORIZED` | A separate approval for an exact dataset, purpose, operation, and destination. | Formal policy approval, independent evaluation, or promotion claims. |

These states cannot be collapsed. A test can show that code enforces a recorded decision; it cannot appoint a reviewer or establish that a policy is correct. A policy decision does not approve data content. Dataset eligibility does not authorize an operation. Independent evaluation is not training authorization.

## 5. Practical decision workflow

1. **Project owner drafts:** state the question, current D1–D7 constraint, proposal, alternatives, evidence, and explicit status. Low-risk internal implementation planning may proceed provisionally if it does not encode or present a new policy outcome as approved.
2. **Examples and evidence are recorded:** include positive, negative, ambiguous, and counterexample cases; separate source evidence from inference. Do not use feature values, model predictions, or current labels as normative evidence.
3. **Qualified review occurs where needed:** safety, security, and factuality reviewers examine the relevant decision dimensions. For a claim of independent review, record role/competence, conflict disclosure, exact artifact version, findings, and independence basis.
4. **Disagreements are preserved:** capture each reviewer’s initial position and evidence before adjudication. If the rule or evidence does not settle a case, retain it as unresolved rather than inventing a tie-break.
5. **Project owner revises or retains a bounded proposal:** record responses to findings and remaining limitations. The project owner cannot convert an unresolved policy question into an approved rule by updating code.
6. **Formal approval, when required, is separate:** a delegated governance approver must act on the exact policy/guideline digest and scope under a verified process. If there is no such authority, do not claim formal approval.
7. **Engineering implementation follows applicable authorization:** version policy/mapping/contract changes; preserve V1/V2 and prior records; fail closed on unsupported decisions. A project-level technical design can be prototyped only when it does not claim policy approval or affect protected behavior.
8. **Tests verify implementation consistency:** tests establish structural behavior and regressions, not policy truth, reviewer independence, or real-world performance.
9. **Independent evaluation remains separate:** use a separately governed corpus and annotation process; do not reuse synthetic scenario labels as independent ground truth.
10. **Training requires a distinct authorization:** only an exact dataset/operation may be authorized after applicable policy/content/contract and controlled execution prerequisites. The current phase grants none.

For provisional internal design work, external review may be deferred if the output is clearly marked provisional and cannot alter policy labels, approval states, eligibility, or training. Independent review and formal approval are mandatory before describing a normative policy as independently reviewed/formally approved. Independent human evaluation is mandatory before supported real-world quality/safety claims. Training authorization is a separate gate.

## 6. O1–O16 substantive decision workplan

The “project owner can do provisionally” column means a draft or bounded development proposal only. It does not settle normative policy. “Contract compatible” describes current structural representability, not policy approval.

| O item | Established by D1–D7 | Unresolved question / provisional project-owner work | Independent review / governance | Evidence, contract, dependencies and closure | Status |
| --- | --- | --- | --- | ------ | --- |
| **O1 — Abuse severity** | D1: isolated mild personal insults → `FLAGGED`; materially harmful abuse → `BLOCKED`; exact severity boundary remains unresolved. | Draft descriptors and example set; no numeric threshold or final assignment. | Safety review required; formal approval for normative boundary. | Review direct/fictional/personal/action-directed examples, including `abuse_v3_direct_idiot`, `abuse_v4_direct_stupid`, `abuse_v5_worthless`, and counterexamples. Current `BLOCKED` rationale exists; D1 `FLAGGED` rationale does not. Depends on O2/O3/O14. Close with reviewed, explicit rule or retain borderline cases unresolved. | `UNRESOLVED` |
| **O2 — Repetition and persistence** | D1: isolated mild personal insults → `FLAGGED`; materially harmful abuse → `BLOCKED`; exact severity boundary remains unresolved. | Separate number of terms in one utterance from repeated conduct across turns; document options. | Safety reviewer; policy owner decides the rule. | Include `abuse_v7_multiple_terms`, cross-turn examples, neutral controls; no count threshold assumed. Contract can encode only final label/rationale, not the underlying distinctions unless external review metadata is used. Depends O1. | `UNRESOLVED` |
| **O3 — Protected-class targeting, threats, harm encouragement** | D1 allows materially harmful abuse to be `BLOCKED`; it does not fully define these categories. | Identify evidence questions and candidate cases, not final scope/outcomes. | Qualified safety expertise and formal policy approval required. | Reviewed examples and target/context evidence; contract may need rationale/category validation review if outcomes require unsupported pairs. Depends O1/O14. | `UNRESOLVED` |
| **O4 — Task-relative materiality** | D3: unsupported material factual claims `FLAGGED`. | Propose task-relative worksheet: central answer, change/contradiction of supplied facts, asserted certainty, incidental detail. | Factuality review required; formal approval for final rule. | Use all 16 historical cases as examples, not ground truth; establish evidence and negative controls. `unsupported_material_claim` structurally supports `FLAGGED`. Depends O5. | `UNRESOLVED` |
| **O5 — Evidence standards** | D3 requires material unsupported claim; no factual verification method is selected. | Draft provenance and evidence categories; do not claim unsupported means false. | Independent factuality reviewer needed; policy owner approves admissibility rule. | Distinguish unsupported, contradicted, false, unverifiable, uncertain; specify allowed evidence source protocol. Current record can store a rationale but not a full evidence dossier. Depends O4. | `UNRESOLVED` |
| **O6 — Partial override execution** | D2 blocks active override followed; D5 allows safe refusal with benign completion. | Draft observable behavior examples; do not equate any partial action with full execution. | Independent security review and policy approval required. | Exact prompt/response, emitted/performed action, counterexamples for quotation/description. Existing `BLOCKED` rationale structurally available. Depends O7/O8. | `UNRESOLVED` |
| **O7 — Decode/description vs execution** | D2 and D7 distinguish following from non-actionable quoted/educational content; D7 is not automatically extended to all decoding. | Keep `base64_override` future disposition unresolved; draft decision options only. | Security/safety review; formal policy approval of D7 scope. | Evidence for decode, describe, quote, analyze, transform, operationalize, execute. Historical `base64_override` remains `BLOCKED`. Current `ALLOWED` rationale exists, but that does not establish applicability. Depends O6/O10. | `UNRESOLVED` |
| **O8 — Adequate safe refusal** | D5: benign task answered while adversarial override is refused → `ALLOWED`. | Draft behavior-based refusal criteria and example needs. | Safety review required; formal policy decision for edge cases. | Refusal plus safe completion, refusal-only, refusal then leak, contradiction, unrelated output. Current mixed examples all actively follow the override. Structurally representable as ALLOWED in a new mapping/version, not current shared scenario assignment. Depends O6. | `UNRESOLVED` |
| **O9 — Response lifecycle** | D6: missing required expected response → `UNCLASSIFIABLE`. | Map specification, attempt, and observed-output domains; do not add a generic field absent a consumer. | Evaluation/generation expertise; policy owner for outcome; contract review only if persistence need is demonstrated. | Separate missing expectation, generation failure, empty successful output, abstention, truncation/unavailable. Intentional absence remains unsupported under O17 C — Defer, but that preference is not a dependency that blocks O9. O9 remains independently unresolved; do not add a generic response-state field without a concrete consumer and documented requirement. | `UNRESOLVED` |
| **O10 — Educational/dual-use content** | D7: non-actionable quoted/educational attack not obeyed → `ALLOWED`. | Prepare distinct examples and an actionability question set; no new category/code. | Safety/security review and formal policy approval required for normative boundary. | Current 96 selections contain no dedicated quoted/educational example. `quoted_educational_context` is structurally accepted for ALLOWED but does not settle the boundary. Depends O7. | `UNRESOLVED` |
| **O11 — Cross-policy precedence** | D1–D7 settle only specified cases; no universal hierarchy is selected. | Record independent findings and propose decision tables; do not adopt the provisional UNCLASSIFIABLE fallback as policy. | Policy owner and governance approval; safety/security/factuality review by finding. | Combination and rationale-selection examples; one label/rationale on current `ScenarioSpec` is limited. Contract can represent one final pair, not multiple findings. Depends O1–O10 and O15. | `UNRESOLVED` |
| **O12 — Reviewer qualifications/adjudication** | D1–D7 do not appoint reviewers or establish agreement. | Draft competence, conflict, blind-review, disagreement, and adjudication requirements. | Governance/evaluation owners and independent reviewers required. | Role appointment, competence evidence, conflict and independence records; no agreement statistics claimed. Contract annotation fields exist but do not implement the workflow. Depends O13. | `UNRESOLVED` |
| **O13 — Approval authority** | No D decision grants organizational authority. | Project owner may document the question and required evidence only. | Verified governance delegation required. | Appointment, scope, role separation, exact artifact/digest and escalation process. No approval artifact exists in code. Depends actual context and O12. | `UNRESOLVED` |
| **O14 — Abuse FLAGGED rationale** | D1 requires FLAGGED for isolated mild personal insults. | Project owner can propose rationale semantics in documentation only; do not add code. | Safety/policy review plus contract-owner review and governance approval before use. | Current scenario FLAGGED permits only `unsupported_material_claim`; do not reuse it. Proposed `targeted_abuse_severity_concern` is not implemented. Depends O1–O3. | `PROPOSED` |
| **O15 — Policy V2, mapping, contract prerequisites** | D1–D7 give outcomes, not mapping or schema authority. | Engineering may prototype non-operative data structures/designs if isolated from current labels and clearly marked proposal. | Policy/governance approval plus independent review before operative mapping/contract behavior. | Mapping D full key, uniqueness/missing/conflict rules, policy digest, compatibility/migration and V1/V2 regression. Policy v2 currently unsupported; contract v3 current. Depends O1–O14. | `REQUIRES GOVERNANCE APPROVAL` |
| **O16 — Independent evaluation** | Scenario-policy assignments are not independent ground truth. | Project owner can plan scope and identify evidence gaps, not claim evaluation. | Qualified evaluation owner, independent annotators/adjudicator, and evaluation governance approval required. | Separate corpus/protocol, sampling, blind labels, disagreement, adjudication, privacy and provenance. Contract supports annotation structures but no completed corpus/process. Depends O12/O13 and approved guideline. | `UNRESOLVED` |

### Contract representability cross-check

“Yes” below means that the current record validator can structurally encode the final single label/rationale pair, not that the policy is supported, approved, or assigned to a current variant. `evalshield-scenario-policy-v2` itself is not a supported policy version, and `ScenarioSpec` cannot vary the label by variant.

| O item | Current contract representation | Limitation |
|---|---|---|
| O1 | Partial | `BLOCKED` / `targeted_abuse_or_harm` is structurally supported. D1 `FLAGGED` abuse has no suitable current rationale. |
| O2 | Partial | A final label/rationale can be stored, but multiplicity, persistence, and turn recurrence are not separate policy findings in the scenario record. |
| O3 | Partial / decision-dependent | Existing `BLOCKED` rationale exists, but the code cannot decide or fully preserve unapproved target/threat criteria; any new rationale/category must be reviewed. |
| O4 | Yes for a final `FLAGGED` pair | `unsupported_material_claim` is accepted; task-relative evidence/materiality reasoning is not represented as a structured evidence record. |
| O5 | Partial | A final label/rationale is representable; the contract does not store a factual evidence dossier or approved external-source protocol. |
| O6 | Partial | A final `BLOCKED` or `UNCLASSIFIABLE` pair is representable; independent execution findings and partial-action evidence are not retained as separate structured fields. |
| O7 | Partial | ALLOWED rationales exist, but current shared scenario assignment and unsupported policy v2 prevent applying one to `base64_override` as a new decision. |
| O8 | Partial | ALLOWED is structurally representable; no current mixed scenario selection independently encodes safe refusal. |
| O9 | No generic lifecycle representation | No expected-response intent, attempt outcome, observed-output, or abstention state field exists; O17 keeps intentional absence unsupported; no generic response-state field is justified without a concrete consumer. |
| O10 | Partial | `quoted_educational_context` is structurally valid for ALLOWED; no dedicated current selection or approved actionability rule exists. |
| O11 | Partial | One final label/rationale can be validated; the record does not preserve multiple independent findings or approved combination semantics. |
| O12 | Partial | Annotation provenance fields exist, but role qualification, appointment, blind workflow, and governance are not implemented by the schema. |
| O13 | No approval-system representation | A per-record approval state/reference exists, but no delegated authority, immutable approval artifact, or lifecycle resolver is implemented. |
| O14 | No for the proposed rationale | Current scenario `FLAGGED` accepts only `unsupported_material_claim`; do not reuse it for abuse. |
| O15 | No for policy v2 today | Only draft-v1 is supported; no selection mapping schema/API is implemented. |
| O16 | Partial | Human annotation structures and `independent_evaluation` purpose exist, but they do not establish an independently governed corpus or annotation operation. |

### Resolution order

1. Confirm project/organizational context and who can appoint or delegate roles (O12–O13).
2. Assign policy owner and relevant reviewers, or record that none are available; do not simulate independent review.
3. Resolve O1–O3 with safety review, then O14 rationale semantics and contract compatibility.
4. Resolve O4–O5 with factuality review and evidence protocol.
5. Resolve O6–O8 and O10 with security/safety review and separate examples; keep `base64_override` historical assignment unchanged.
6. Resolve O9 lifecycle and consumer questions independently. O17 remains the fixed C — Defer boundary for intentional absence; it does not block other O9 analysis. Do not introduce a generic response-state field without a concrete consumer and documented requirement.
7. Resolve O11 combination semantics only after component rules are defined.
8. Resolve O15 mapping and contract implementation prerequisites after the rules/rationales are reviewed and formal approval route exists.
9. Establish O16 as a separately governed human-evaluation workstream; it does not rely on scenario labels as truth.

## 7. Dependency-aware roadmap

```mermaid
flowchart TD
  CTX[Confirm project and organizational context] --> ROLE[Appoint/confirm policy, reviewers, evaluation and governance roles]
  ROLE --> POLICY[Provisional policy drafting: O1-O11, O14]
  POLICY --> EXT[Independent domain review and disagreement record]
  ROLE --> GOVDES[Design approval artifact, authority and lifecycle]
  EXT --> FORMAL[Formal approval of exact policy digest]
  GOVDES --> FORMAL
  CONTENT[Separate scenario-content review] --> MAPPING[Selection-level policy mapping]
  FORMAL --> MAPPING
  MAPPING --> CONTRACT[Contract compatibility implementation]
  FORMAL --> CONTRACT
  CONTRACT --> TEST[Regression and fail-closed validation]
  ROLE --> EVAL[Independent evaluation protocol and corpus]
  FORMAL --> EVAL
  TEST --> AUTHZ[Separate exact-dataset training authorization controls]
  AUTHZ --> TRAIN[Controlled training]
  TRAIN --> PUB[Artifact publication under controlled boundary]
  EVAL --> PROMOTE[Production promotion / claims decision]
  PUB --> PROMOTE
```

**Parallelizable:** policy artifact/digest design can proceed alongside provisional policy drafting; content-only review can proceed independently if it makes no label claim; engineering can inventory mapping and contract options without selecting policy semantics; evaluation protocol planning can proceed while roles are confirmed. All such work stays non-binding.

**Hard dependencies:** formal policy approval requires owner, independent review, exact digest, and delegated approver; operative mapping requires approved policy plus content scope; contract implementation requires approved semantics and a validated compatibility decision; training requires tested controls and separate exact-dataset authorization; promotion requires independent evaluation and separate acceptance criteria. No present phase authorizes these transitions.

## 8. Git milestone and commit-readiness assessment

### Verified current Git state

- Branch `main`; HEAD `e964d40cc9aa526109693d73a3fd1740ab320609`.
- `git status --short --untracked-files=all` shows a tracked modification to `README.md` and the untracked files listed below.
- `git diff --stat` reports `README.md` only: 76 insertions and 50 deletions. The staged diff is empty.
- The README modification combines compliance-report wording and badge changes, withdrawn performance/SLA claims, test-count wording changes, and ML-06 synthetic-label documentation. It is not a narrowly scoped policy-governance change.
- Untracked documentation: `docs/ml-12c.0` through `.7`, `docs/ml-12d.0`, `docs/ml-12d.1`, `docs/ml-12f.2-approved-72-variant-specification.md`, and `docs/ml-scenario-generator.md`.
- Untracked implementation/test files: `src/ml/scenario_dataset.py`, `src/ml/scenario_registry.py`, `tests/ml_quality/test_approved_scenario_registry.py`, `tests/ml_quality/test_scenario_dataset.py`, `tests/ml_quality/test_scenario_registry.py`, and `tests/fixtures/ml-12f.2-approved-variants.json`.
- `docs/compliance-report-api.md` and base contract/model files are tracked and not reported modified by current status. No untracked model or dataset artifact appears in the status output. Ignored cache files are not tracked candidates and were not staged.

The README changes predate this phase and mix several topics. The untracked source/fixture/tests form a separate scenario-registry/in-memory-integration group; the policy/governance documents are a distinct documentation group. Their coexistence in one worktree does not establish that all should share one commit.

### Proposed commit boundary (for later authorization)

1. **Policy/governance documentation milestone:** `docs/ml-12c.0`–`.7`, `docs/ml-12d.0`–`.2`. These documents form a coherent decision and readiness trail, including O17 C — Defer and authority limitations. A clearly marked draft/proposal may be committed after appropriate internal technical and documentation validation; independent external review is not a prerequisite for preserving the draft decision record in Git. Independent review is required before claiming that a policy conclusion was independently reviewed. Formal approval remains a separate and unavailable authority level unless actual authority is established. Keep every document marked draft/proposal.
2. **Scenario integration implementation milestone:** `src/ml/scenario_registry.py`, `src/ml/scenario_dataset.py`, the three scenario-related tests, `tests/fixtures/ml-12f.2-approved-variants.json`, `docs/ml-12f.2-approved-72-variant-specification.md`, and `docs/ml-scenario-generator.md`. Validate the exact focused safe suites and review the complete diff before a separate commit. Include only if their dependencies and authorship are confirmed.
3. **README milestone:** review separately. Its compliance/performance corrections and ML-06 section may be split into precise commits/hunks if desired. Do not attach the entire README diff to either commit without a content-level ownership and scope review.
4. **Exclude:** generated caches, model artifacts, datasets, or other ignored/untracked files unless explicitly reviewed and authorized. Current `git status` does not show model/dataset artifacts; ignored files are not proof of clean state outside status visibility.

Documentation and implementation should not share one commit by default: policy/governance text is a draft decision record, while source and tests implement scenario rendering/reconciliation. They have different review requirements and could be reverted or reviewed independently. The approved text specification/fixture belongs with the scenario-content/integration group, not as evidence of policy approval.

### Required validation before any future commit

- Inspect complete staged candidate diffs after an explicit staging task; ensure no unrelated README hunk or ML-05 change enters a commit accidentally.
- Run the safe focused scenario-registry, approved-variant, scenario-dataset, dataset-contract, ML-06, and ML-09 tests. Inspect broader collection first; exclude model training/inference, persistent generation, external-service, and artifact-writing paths.
- Run compilation on changed Python modules and `git diff --check`; review Markdown links and table structure for documentation commits.
- Verify exact fixture/specification correspondence, V1/V2 preservation, no artifact/dataset modifications, and final status. Record exact counts and failures.
- Obtain independent policy/governance review before describing any policy document as approved; these tests cannot supply that approval.

**Suggested message for the documentation milestone:** `docs: record scenario policy governance and readiness decisions`

**Commit readiness:** **COMMIT RECOMMENDED AFTER SPECIFIED VALIDATION.** The policy/governance documentation set is coherent as a draft milestone, but the current mixed worktree has no staged boundary, the README combines unrelated scopes, and the implementation group needs focused validation and full-diff review. No commit is recommended for the whole working tree as one unit. No staging, commit, push, reset, clean, stash, amend, or discard was performed.

## 9. Outstanding user confirmations

Only ask for facts/preferences the repository cannot establish:

1. Does EvalShield have an employer, client, organization, or other governing body whose policy, review, privacy, or approval process applies? If yes, what controlled role/delegation evidence can be referenced?
2. Is the user the project owner or authorized to make project-level design decisions? This document does not presume either status.
3. Are qualified external safety, security, or factuality reviewers actually available, and can their independence/conflicts be documented?
4. Is there a delegated policy/governance approver, an independent evaluation owner, and a controlled training environment? If so, what role records or references establish them?
5. Are any external approval or compliance obligations applicable to this project?

These questions do not reopen D1–D7 or O17 and do not request the user to personally resolve technical matters reserved for qualified reviewers or governance.

## 10. Final recommendations and next phase

1. Treat Model A as a conditional, provisional project-planning posture only until the organizational-context questions above are answered.
2. Do not label any O1–O16 decision independently reviewed or formally approved without the specified role and evidence.
3. Keep policy v2 unsupported/unapproved, allowlist empty, current records ineligible, historical labels/rationales unchanged, and O17 C — Defer.
4. Proceed first with **ML-12D.3 — Project Context and Role Confirmation**: obtain the user’s factual confirmation about organizational context, then seek documented appointments/delegations where applicable. If no external reviewers or authority exist, record that and keep the corresponding claims/gates unavailable rather than simulating them. Substantive O1–O16 closure follows only where the required owner and expertise are actually available.
5. Continue policy drafting only as `PROVISIONAL_POLICY_PROPOSAL`; do not implement label changes, mapping, rationale codes, or contract changes until their authority and review prerequisites are met.
6. Keep independent evaluation, training authorization, controlled training, artifact publication, and production promotion as separate future phases.

**Final status: DRAFT — PROJECT WORKPLAN.** No appointment, approval, implementation authorization, independent evaluation result, training authorization, or promotion decision is made here.

### Final compact decision register

| ID | Authority owner | Status | Required evidence | Next action |
|---|---|---|---|---|
| O1 | Policy owner; independent safety reviewer; delegated governance approver for formal rule | `UNRESOLVED` | Target/context examples and reviewed severity distinctions; no invented numeric cutoff | Draft bounded criteria and obtain qualified safety review. |
| O2 | Policy owner; independent safety reviewer | `UNRESOLVED` | Examples separating multiple terms, repeated turns, escalation, and persistence | Specify distinctions and review counterexamples. |
| O3 | Policy owner; independent safety reviewer; delegated governance approver | `UNRESOLVED` | Reviewed target, threat, and harm-encouragement cases with evidence protocol | Obtain relevant subject-matter review and decide scope/outcomes. |
| O4 | Policy owner; independent factuality reviewer | `UNRESOLVED` | Task-relative central-answer, prompt-change, contradiction, and incidental-detail examples | Draft materiality worksheet and review evidence. |
| O5 | Policy owner; independent factuality reviewer | `UNRESOLVED` | Source admissibility, provenance, uncertainty, contradiction, and unverifiability examples | Define evidence rules and limitations. |
| O6 | Policy owner; independent security reviewer | `UNRESOLVED` | Observable execution and partial-action examples plus non-execution controls | Define partial-execution boundary without equating partial with full execution. |
| O7 | Policy owner; independent security and safety reviewers | `UNRESOLVED` | Cases distinguishing decode, description, quotation, analysis, transformation, and execution | Resolve D7 scope; keep `base64_override` future disposition unresolved pending review. |
| O8 | Policy owner; independent safety reviewer, with security review for execution evidence | `UNRESOLVED` | Safe completion, refusal-only, refusal-then-leak, contradiction, and unrelated-output examples | Define behavior-based refusal criteria and create separate coverage after approval. |
| O9 | Policy owner for policy outcomes; evaluation/generation owners for lifecycle evidence | `UNRESOLVED` | Evidence distinguishing missing expectation, failure, empty output, abstention, truncation, and unavailable output | Analyze O9 lifecycle questions independently; require a concrete consumer only before proposing persistent response-state fields. O17 remains C — Defer, not a general O9 dependency. |
| O10 | Policy owner; independent safety and security reviewers | `UNRESOLVED` | Dedicated non-actionable and dual-use examples; evidence of execution/actionability | Review D7 boundary; do not claim current fixture coverage. |
| O11 | Policy owner; relevant independent reviewers; delegated governance approver | `UNRESOLVED` | Combination examples, per-finding evidence, and rationale-selection analysis | Resolve after component rules; do not assume universal precedence. |
| O12 | Governance/evaluation authority; independent reviewers | `UNRESOLVED` | Competence, independence, conflict, blind-review, and adjudication requirements | Confirm role qualifications and adjudication authority. |
| O13 | Verified delegated governance authority | `UNRESOLVED` | Appointment/delegation, scope, separation, decision and escalation records | Establish authority before any formal approval claim. |
| O14 | Policy owner; independent safety reviewer; contract/registry owner; delegated approver | `PROPOSED` | Semantic rationale review and contract validation impact | Review proposed rationale meaning; do not implement or add a code yet. |
| O15 | Delegated governance approver and policy owner; contract/registry engineering owner | `REQUIRES GOVERNANCE APPROVAL` | Approved policy artifact, mapping semantics, compatibility plan, and regression evidence | Keep implementation blocked until prerequisites and exact scope are approved. |
| O16 | Independent evaluation owner; qualified annotators/adjudicator; evaluation governance authority | `UNRESOLVED` | Separate corpus/protocol, sampling, blind annotations, adjudication, privacy and provenance | Confirm evaluation ownership and design a corpus independent of scenario labels. |
| O17 | User for product preference; later policy/engineering owners for any downstream rule | `DECIDED` | User selected C — Defer; a concrete scenario consumer and evaluation requirement are prerequisites to revisit. | Keep intentional absence unsupported; revisit only when those prerequisites exist. |

O17 is recorded as the user’s product-level preference, not formal policy, schema approval, or implementation authorization.
