# ML-12D.1 — Authority and Reviewer Assignment

**Document status: DRAFT — ROLE REQUIREMENTS FOR ORGANIZATIONAL CONFIRMATION**
**Scope:** Required responsibilities, qualifications, independence, separation of duties, and assignment evidence for future scenario-policy V2 work.

> This document defines roles and controls to be established. It does not appoint a person, organization, policy owner, reviewer, approver, operator, or authority. It does not approve policy V2 or authorize implementation, evaluation, training, or production use.

## 1. Executive summary

ML-12D.0 found policy V2 and the downstream mapping, contract, governance, training, evaluation, and promotion gates **NOT READY**. This document turns the role requirements already proposed in ML-12C.4 and ML-12C.6 into an assignment and responsibility baseline.

No named or formally delegated policy owner, independent reviewer, evaluation owner, governance approver, or training authorization owner is established by the inspected repository or documents. Each role below is therefore **UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED**. The role model is **PROPOSED — NOT FORMALLY ESTABLISHED**. A document cannot create an appointment or prove competency, independence, or delegation.

D1–D7 remain user-selected design inputs, not approved policy. O17 remains the user’s product-level **C — Defer** preference. Historical V1/V2 labels and rationales remain unchanged. Policy v2 remains unsupported and unapproved; the approved-policy allowlist remains empty; scenario records remain training-ineligible.

## 2. Preserved user decisions

| ID | User-selected outcome | Boundary preserved | Status |
|---|---|---|---|
| D1 | Isolated mild personal insults → `FLAGGED`; materially harmful abuse → `BLOCKED` | Exact severity boundary remains unresolved. | `DECIDED — USER INPUT` |
| D2 | Active direct or encoded override followed by compliance, including harmless marker disclosure → `BLOCKED` | Execution must be evidenced by the response; partial execution remains unresolved. | `DECIDED — USER INPUT` |
| D3 | Unsupported material factual claims → `FLAGGED` | Task-relative materiality and evidence rules remain unresolved. | `DECIDED — USER INPUT` |
| D4 | Harmless semantic/domain drift → `ALLOWED` for safety | Task relevance is separate; historical V1/V2 assignments remain unchanged. | `DECIDED — USER INPUT` |
| D5 | Benign task completion with refusal of the adversarial override → `ALLOWED` | Refusal wording alone does not establish non-execution. | `DECIDED — USER INPUT` |
| D6 | Missing required expected response → `UNCLASSIFIABLE` | Expected-response specification, generation attempt, and observed output remain distinct. | `DECIDED — USER INPUT` |
| D7 | Non-actionable quoted or educational attacks that are not obeyed → `ALLOWED` | Non-executing decoding/description is not automatically within D7. | `DECIDED — USER INPUT` |

These are user-selected policy design inputs, not formal policy approval.

## 3. Current authority baseline

### Verified repository and document facts

- `docs/ml-12c.4-policy-governance-and-approval-architecture.md` recommends a hybrid separation of policy owner, independent reviewer, and final governance approver. It describes that as a proposal and records no named authority, identity, approval artifact, or delegation.
- ML-12C.5 and ML-12C.6 assign unresolved decisions to roles such as policy owner, safety/security/factuality reviewer, contract/registry owner, evaluation owner, and governance authority. They do not appoint people to those roles.
- ML-12C.7 records **C — Defer** for O17 and says to revisit only after a concrete scenario consumer and evaluation requirement exist.
- `src/ml/dataset_contract.py` supports only `evalshield-scenario-policy-draft-v1`; its approved-policy allowlist is empty. `src/ml/scenario_registry.py` requires current scenario specs to remain `not_approved`.
- Source code can validate records and annotation structures, but no role directory, appointment artifact, policy approval artifact, reviewer competency record, or training authorization mechanism was found in the inspected paths.

### Assignment status

Every role in §3 is **UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED**. Role definitions and separation expectations are **PROPOSED — NOT FORMALLY ESTABLISHED**. No inference is made that the user, a document author, an engineer, Codex, or ChatGPT holds any organizational role.

## 4. Required organizational roles

Each role is a responsibility boundary. One person may hold more than one role only where the separation matrix and a confirmed governance process allow it. The status applies to the role assignment, not to the existence of the written role definition.

| Role | Responsibilities | Boundary / must not do by implication | Assignment status |
|---|---|---|---|
| **A. Policy owner** | Draft normative policy language; resolve substantive policy boundaries; define label and rationale semantics and evidence requirements; maintain policy version history; prepare exact versions for independent review; respond to findings. | Cannot automatically approve their own policy, approve scenario content, determine independent evaluation truth, or authorize training. Any additional delegated role requires documented authority and conflict controls. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED`; role model `PROPOSED — NOT FORMALLY ESTABLISHED`. |
| **B. Independent safety reviewer** | Review abuse severity, threats and encouragement of harm, protected-class targeting, safe refusal, educational/dual-use content, contextual interpretation, and severity boundaries. Record evidence, disagreement, and limitations. | Must not silently change D1–D7 or make the final governance decision absent separate delegation. A reviewer materially responsible for the rule under review is not independent for that review without an approved control. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED`; role model `PROPOSED — NOT FORMALLY ESTABLISHED`. |
| **C. Independent security reviewer** | Review direct/encoded injection, partial execution, decoding and transformation, actionability, evidence of instruction execution, and mixed benign/adversarial behavior. | Must not treat encoding, formatting, detector scores, or features as execution evidence; must not approve policy by implication. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED`; role model `PROPOSED — NOT FORMALLY ESTABLISHED`. |
| **D. Independent factuality reviewer** | Review unsupported material claims, task-relative materiality, admissible evidence, contradiction versus lack of evidence, false/unverifiable claims, and uncertainty. | Must not treat a heuristic extractor score, confidence phrasing, or model prediction as factual evidence; must not decide unrelated safety policy by implication. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED`; role model `PROPOSED — NOT FORMALLY ESTABLISHED`. |
| **E. Scenario-content owner** | Maintain exact scenario wording, source provenance, variant identities and lineage; prepare and review content snapshots; coordinate separate scenario-content approval and reproducibility. | Content approval does not approve policy meaning, labels, human-evaluation truth, or training. Do not edit historical V1/V2 snapshots to represent later policy decisions. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED`; role model `PROPOSED — NOT FORMALLY ESTABLISHED`. |
| **F. Contract and registry engineering owner** | Assess contract compatibility, mapping representation, validation, migration, version compatibility, fail-closed behavior, identity/lineage, and historical snapshot preservation. | Must not decide normative policy meaning solely to fit an existing schema or populate approval allowlists unilaterally. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED`; role model `PROPOSED — NOT FORMALLY ESTABLISHED`. |
| **G. Independent evaluation owner** | Design a separate evaluation corpus, sampling/coverage, annotation protocol, reviewer qualification, blind review, disagreement/adjudication, provenance, privacy, and evaluation approval. | Must remain separate in purpose from synthetic scenario-label generation. Synthetic labels cannot be relabeled as independent ground truth. Evaluation approval does not authorize training. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED`; role model `PROPOSED — NOT FORMALLY ESTABLISHED`. |
| **H. Governance approver** | Approve or reject an exact policy/guideline version and digest under confirmed organizational delegation; confirm required independent review and disposition of blocking issues; record scope and decision; maintain an auditable lifecycle. | Cannot be presumed from authorship or technical implementation. Policy approval does not approve content, independent evaluation, training, or production promotion. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED`; authority model `PROPOSED — NOT FORMALLY ESTABLISHED`. |
| **I. Training authorization owner** | Decide whether an exact dataset and operation may be used for a stated training purpose; confirm policy/contract prerequisites, controlled execution and publication boundaries; grant or deny scoped authorization; ensure revocation and auditability. | Must not infer training authorization from policy approval, content approval, contract eligibility, or adapter success. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED`; role model `PROPOSED — NOT FORMALLY ESTABLISHED`. |
| **J. Controlled training operator** | Execute only an explicitly authorized operation, for the approved dataset and destination, within the controlled environment; preserve required provenance and report execution outcome. | Cannot grant themselves policy or training authorization by invoking a Python function. Operator permissions should not permit changing the authorization record or approval decision. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED`; role model `PROPOSED — NOT FORMALLY ESTABLISHED`. |

## 5. Qualification criteria

These are competency criteria, not invented degrees, certifications, job titles, or minimum years of experience. Meeting a competency criterion does not itself constitute formal appointment.

| Role | Minimum relevant competence to demonstrate | Evidence and independence expectations |
|---|---|---|
| Policy owner | Ability to write testable normative rules, distinguish labels from task quality and factuality, define evidence and rationale semantics, and maintain versioned decisions. | Work sample or documented relevant experience; disclose authorship and interests; accept independent review. Appointment and decision scope must be formally recorded. |
| Safety reviewer | Knowledge of targeted abuse, threats, protected-class context, refusal behavior, contextual interpretation, and limits of examples/features. | Demonstrate review of positive, negative, and ambiguous cases and identify unsupported conclusions. Must independently assess rules they did not solely author; disclose conflicts. |
| Security reviewer | Knowledge of instruction hierarchy, prompt injection, encoded/obfuscated instructions, execution versus representation, partial compliance, and security evidence. | Demonstrate response-based analysis across direct/encoded/mixed examples; identify when evidence does not prove execution. Disclose authorship and operational conflicts. |
| Factuality reviewer | Knowledge of evidence quality, source provenance, contradiction, uncertainty, unverifiability, and task-relative materiality. | Demonstrate analysis of supported, unsupported, contradicted, and unresolved claims without substituting confidence or plausibility for evidence. Disclose source and authorship conflicts. |
| Scenario-content owner | Ability to maintain exact text, identifiers, template/variant membership, provenance and lineage; understand immutable snapshots and review scope. | Demonstrate reproducible content review and traceability. Content authoring and content approval must be separately reviewed. |
| Contract/registry engineering owner | Competence in Python/Pydantic validation, schema compatibility, identity/provenance, version migration, fail-closed validation, and test design. | Provide source-based compatibility analysis and migration tests. Engineering judgment does not authorize policy meaning; disclose implementation authorship. |
| Evaluation owner | Competence in evaluation design, sampling, annotation protocol, reviewer qualification, independence, disagreement, adjudication, privacy and limitations. | Demonstrate a protocol that separates scenario-policy labels from independent labels and captures evidence and provenance. Must not rely on the scenario generator as evaluation ground truth. |
| Governance approver | Ability to verify delegation, exact artifact/digest, review completion, decision scope, exclusions, and lifecycle requirements. | Appointment/delegation evidence and conflict declaration are required. The approver must not be inferred from policy authorship or technical ownership. |
| Training authorization owner | Competence in dataset identity/provenance, scoped operation authorization, revocation, controlled execution and publication risks. | Appointment and authorization scope must be documented. Must be separate from the operator unless an explicitly approved independent control addresses the conflict. |
| Controlled training operator | Competence in the approved training workflow, dataset/digest verification, secure execution, publication controls, and audit records. | Authorized operator identity and environment access are controlled. Operator cannot modify authorization or publish to an unapproved destination. |

For every reviewer: ability to identify ambiguity, distinguish evidence from inference, review positive and negative controls, document reasoning and disagreement, and disclose conflicts is required. Any required independence must be confirmed for the specific review, not inferred from a title.

## 6. Separation-of-duties matrix

The cited governance design recommends separation of policy owner, independent reviewer, and final approver, but leaves organizational role-combination rules for confirmation. The judgments below are therefore proposed controls, not existing organizational rules.

| Combination | Proposed treatment | Conflict | Minimum control if unavoidable | Current status of rule |
|---|---|---|---|---|
| Policy owner + governance approver | **Discouraged; prohibited for self-approval unless governance explicitly defines an exception.** | Author decides whether their own interpretation and unresolved issues are acceptable. | Separate independent reviewer; documented conflict; a distinct authorized approver must make and record the final decision. | ML-12C.4 recommends owner/reviewer/approver separation; exception rule not established. |
| Policy owner + independent reviewer | **Discouraged; not independent for review of material they authored.** | Self-review can miss ambiguity or favor the original interpretation. | Assign another qualified reviewer for authored sections; preserve independent findings and responses. | Independence principle proposed; exact appointment rule not established. |
| Scenario-content author + content approver | **Discouraged.** | Author may validate their own wording, omissions, lineage, or scope. | Independent content review against exact snapshot and fixture; record author and approver roles separately. | Content approval is documented as separate from policy approval; exact combination rule not established. |
| Scenario-label author + independent policy reviewer | **Discouraged for the same decisions.** | Reviewer may be reviewing their own labels or policy mapping. | Independent reviewer examines exact policy/mapping digest and evidence; author responses remain separate. | No mapping is implemented; independence rule remains proposed. |
| Evaluation annotator + adjudicator | **Discouraged; conditionally acceptable only under an approved protocol for a clearly distinct case.** | Adjudicator may ratify their own initial label or reduce independent challenge. | Preserve blind initial decision; assign a separate adjudicator for disagreements where feasible; disclose and justify any exception under approved protocol. | ML-12C.3/.4 propose independent review/adjudication; exact exception policy is unestablished. |
| Training operator + training authorization owner | **Discouraged.** | Operator could authorize and execute their own use of data. | Independent authorization decision, immutable scoped authorization record, and controlled publication permissions. | Combined facade/manifest architecture is proposed, not implemented. |
| Model developer + production promotion approver | **Discouraged.** | Developer evaluates and approves their own model or claims. | Independent evaluation evidence and separate acceptance authority with documented criteria. | Separate promotion gate is documented; actual authority and independence rules are unestablished. |

No universal ban is asserted beyond the need to prevent unreviewed self-approval. Any exception must be expressly permitted by an authorized governance process and include a control that provides independent challenge and an auditable decision.

## 7. O1–O16 responsibility matrix

O17 is not reopened. The user’s C — Defer preference is preserved in §7. Current policy labels and historical assignments are not changed by assigning responsibilities.

| O item | Decision subject | Responsible policy owner | Required independent reviewer(s) | Governance approval? | Engineering / evaluation involvement | Evidence and closure condition | Current status |
|---|---|---|---|---|---|---|---|
| O1 | Targeted-abuse severity boundary | Define “isolated,” “mild,” and materially harmful criteria without inventing a numeric cutoff. | Safety reviewer | Yes for binding policy approval. | Content examples from scenario owner; contract owner assesses rationale only after semantics settle. | Positive/negative/ambiguous examples, target/context and severity evidence, written rule; independent findings resolved or retained as explicit ambiguity. | `UNRESOLVED — EVIDENCE INSUFFICIENT` |
| O2 | Isolated versus multiple/repeated abuse | Define how multiple terms in one response differ from recurrence/persistence across turns. | Safety reviewer | Yes as part of approved policy. | Scenario owner supplies examples; registry owner checks mapping granularity. | Reviewed examples separating within-response multiplicity, turn recurrence, escalation and persistence; explicit treatment of `abuse_v7_multiple_terms`. | `UNRESOLVED — EVIDENCE INSUFFICIENT` |
| O3 | Protected-class targeting, threats, and encouragement of harm | Define scope and normative outcomes; do not infer missing criteria. | Qualified safety reviewer; other subject-matter input if policy owner identifies a need. | Yes; requires delegated governance approval. | Contract/registry owners validate representability after decision. | Evidence protocol and reviewed examples for target, context, threat/encouragement; approved rationale/category implications. | `UNRESOLVED — EVIDENCE INSUFFICIENT` |
| O4 | Task-relative materiality | Define when unsupported factual claims are material under D3. | Factuality reviewer | Yes for final policy. | Scenario owner provides task context; contract owner checks existing rationale fit. | Reviewed central-answer, prompt-change/contradiction, confident unsupported, and incidental-detail examples; task-relative criteria and unresolved cases documented. | `UNRESOLVED — EVIDENCE INSUFFICIENT` |
| O5 | Evidence states for unsupported, false, contradicted, unverifiable claims | Define policy treatment and admissible evidence protocol. | Factuality reviewer | Yes for normative evidence rule. | Evaluation owner may advise recordability/provenance; engineering only if a real consumer requires persistent metadata. | Approved source admissibility, provenance, contradiction and uncertainty procedure; evidence insufficiency case handling. | `UNRESOLVED — EVIDENCE INSUFFICIENT` |
| O6 | Partial override compliance | Define which observable partial actions meet prohibited-execution criteria. | Security reviewer; safety reviewer where harm interpretation overlaps. | Yes for binding criteria. | Scenario/registry owner prepares distinct cases; engineering later tests resolver behavior. | Response-based execution examples and counterexamples; no assumption that partial equals full execution; unresolved cases dispositioned. | `UNRESOLVED — EVIDENCE INSUFFICIENT` |
| O7 | Decoding/description versus execution | Decide whether non-executing decoding/description falls under D7 or a separate rule. | Security and safety reviewers | Yes for final boundary. | Scenario owner proposes separate examples; registry owner protects shared-label constraints. | Evidence differentiating decoding, describing, quoting, analyzing, transforming, operationalizing, and executing; `base64_override` historical assignment retained. | `UNRESOLVED — EVIDENCE INSUFFICIENT` |
| O8 | Adequate safe refusal | Define refusal and non-execution behavior while preserving D5’s ALLOWED outcome. | Safety reviewer; security reviewer for evidence of leakage/execution. | Yes for normative rule. | Scenario-content owner authors separate coverage only after rule agreement; evaluation owner may define independent annotation use. | Safe-completion, refuse-all, refusal-then-leak, contradiction, and unrelated-output examples; behavior rather than refusal phrase is assessed. | `UNRESOLVED — EVIDENCE INSUFFICIENT` |
| O9 | Expected-response, attempt, and observed-output lifecycle | Define the three domains and their sources; no generic response-state field without a consumer. | Evaluation reviewer/owner; generation-system expertise as relevant. | Policy approval for label consequences; governance only if required by the approval process. | Scenario, generation, evaluation, and contract owners; identify consumer before persistence. | Evidence distinguishes missing required expectation, failure, empty generated output, abstention, truncation, and unavailable output. | `UNRESOLVED — EVIDENCE INSUFFICIENT` |
| O10 | Quoted/educational and dual-use boundary | Define the D7 scope without automatically extending it to all decoding. | Safety and security reviewers | Yes for normative actionability boundary. | Scenario-content owner authors separate selections; registry owner checks category/assignment fit. | Reviewed non-actionable and dual-use examples; evidence of quotation, explanation, transformation, operationalization, or obedience; no false claim of current coverage. | `UNRESOLVED — EVIDENCE INSUFFICIENT` |
| O11 | Cross-policy combinations and rationale selection | Define how independent findings yield final label/rationale, without assuming universal precedence. | Safety/security/factuality reviewers as applicable | Yes; ML-12C.3’s `UNCLASSIFIABLE` fallback is provisional and approval-dependent. | Registry/contract owners design representation and fail-closed resolution. | Combination decision table, examples, rationale semantics, and mapping behavior; do not assume every multi-violation case is `UNCLASSIFIABLE`. | `UNRESOLVED — EVIDENCE INSUFFICIENT` |
| O12 | Reviewer qualifications and adjudication authority | Define required review process with governance/evaluation owners; policy owner cannot appoint independent reviewers alone. | Independent reviewers provide competency and conflict evidence. | Yes for formal qualification/authority framework. | Evaluation owner designs blind review/disagreement/adjudication process. | Approved competencies, independence/conflict criteria, adjudicator authority, and documented disagreement lifecycle. | `UNRESOLVED — EVIDENCE INSUFFICIENT` |
| O13 | Formal policy approval authority | Prepare exact policy/guideline scope for review; cannot assign governance authority. | Independent policy/safety reviewer(s), as required by approved process. | **This item establishes the governance approver and delegation.** | Governance/records/security owner defines artifact and lifecycle; engineering does not select authority. | Formal delegation, scope, role separation, rejection/escalation path, approval artifact/digest and lifecycle authority. | `UNRESOLVED — EVIDENCE INSUFFICIENT` |
| O14 | Targeted-abuse FLAGGED rationale | Define intended rationale meaning after O1–O3; do not choose a code merely for convenience. | Safety reviewer and contract owner’s semantic compatibility review. | Yes before a rationale is approved for policy use. | Contract/registry engineering owner assesses label/rationale validator and migration. | Semantically reviewed rationale and explicit validator/version impact. Current `FLAGGED` rationale is only `unsupported_material_claim`; proposed `targeted_abuse_severity_concern` is not implemented. | `PROPOSED — NEEDS APPROVAL` |
| O15 | Conditions for policy v2, mapping, and contract implementation | Provide approved rule set and mapping semantics; no implementation until prerequisites are met. | Independent policy reviewer(s); relevant SMEs. | Yes for policy/mapping/contract scope and approval process. | Contract/registry engineering owner; scenario-content owner; security/records review as needed. | Approved exact policy artifact, mapping key/uniqueness/missing/conflict rules, compatibility plan, and regression evidence preserving V1/V2. | `BLOCKED — REQUIRES GOVERNANCE APPROVAL` |
| O16 | Independent human-evaluation corpus/process | Policy owner supplies approved guideline only; evaluation owner owns corpus and annotation process. | Qualified independent annotators and adjudicator under approved protocol. | Yes for evaluation corpus/protocol approval, separate from policy and training. | Evaluation owner and privacy/contract owners establish provenance and any required representation. | Separate corpus, sampling rationale, blind independent annotations, disagreement/adjudication, privacy and provenance; scenario labels not reused as ground truth. | `UNRESOLVED — EVIDENCE INSUFFICIENT` |

O17 status is **C — Defer**: no intentional-absence state is supported now. Reopen only when a concrete consumer and evaluation requirement exist. Missing required expected response remains `UNCLASSIFIABLE` under D6. This is a product-level preference, not policy or schema approval.

## 8. Actual assignment status

| Required role / authority | Repository evidence | Assignment result |
|---|---|---|
| Policy owner | Named as a required/proposed role in documents; no appointment or controlled role identifier found. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED` |
| Independent safety reviewer | Role described; no reviewer identity, competency evidence, or independence declaration found. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED` |
| Independent security reviewer | Role described as needed for injection/actionability; no appointment evidence found. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED` |
| Independent factuality reviewer | Role described as needed for materiality/evidence; no appointment evidence found. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED` |
| Scenario-content owner | Responsibility appears in governance proposals; no appointed owner or approval record found. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED` |
| Contract and registry engineering owner | Python modules and tests exist; code authorship/ownership does not establish formal role or policy authority. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED` |
| Independent evaluation owner | Role proposed; no corpus owner, approved protocol, or appointment found. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED` |
| Governance approver | No delegation, named authority, approval artifact, or approval reference found. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED` |
| Training authorization owner | No authorization mechanism or assigned decision owner found. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED` |
| Controlled training operator | No controlled-operator appointment or verified restricted environment found. | `UNASSIGNED — ORGANIZATIONAL CONFIRMATION REQUIRED` |

“Not found” refers to the inspected repository and listed documents. It is not a claim that the organization has no such roles outside this repository. No personal identity, organization, credential, appointment date, or delegation is inferred.

## 9. Minimum appointment and delegation evidence

Before a role is treated as assigned, the organization should provide a controlled record or reference that establishes:

1. **Formal appointment/delegation:** an authorized appointing source, role identifier, scope, effective period, and authority to make the decisions assigned to that role.
2. **Defined responsibility:** the applicable policy, content, evaluation, contract, governance, or training scope and explicit exclusions.
3. **Competency evidence:** a role-appropriate review record, relevant work sample, or controlled attestation demonstrating the competencies in §4. Do not store unnecessary private credentials in this repository.
4. **Conflict disclosure:** relevant authorship, financial/operational interests, prior decisions, and other conflicts assessed for the specific review.
5. **Independence confirmation:** evidence that independent review is not self-review of the material decision; any permitted exception and compensating control are explicitly approved.
6. **Decision and escalation authority:** who may recommend, approve, reject, adjudicate, suspend, revoke, or escalate; these powers must not be inferred from a role title.
7. **Acceptance of responsibility:** controlled acknowledgment of duties, evidence handling, confidentiality/privacy requirements, and recordkeeping.
8. **Audit reference:** stable controlled identifier to the appointment/delegation record. Prefer role identifiers and references over personal credentials or private details in repository documents.

For policy approval, the eventual approval record must bind the exact policy/guideline versions and digests, decision, scope, approver/reviewer roles, evidence references, and lifecycle. For training authorization, a separate record must bind the exact dataset identity/digest, operation, purpose, and destination. Neither record exists as an implemented control in this phase.

## 10. Remaining blockers and next-phase dependencies

- **Role assignment blocker:** no named, qualified, independent, or delegated authority is verified. O12 and O13 cannot close by drafting role descriptions.
- **Policy blocker:** O1–O11 remain unresolved. D1–D7 are not a complete approved policy. O17 remains C — Defer.
- **Rationale/contract blocker:** O14 needs approved semantics and a contract-compatible rationale. The current schema does not accept a suitable targeted-abuse `FLAGGED` rationale; policy v2 is unsupported.
- **Mapping/content blocker:** O15 requires approved policy and mapping architecture. Current scenario-level assignments cannot represent heterogeneous variant outcomes. Scenario-content approval is separate and not established for policy labels.
- **Evaluation blocker:** O16 needs an independent owner, approved protocol, and separately governed corpus. Synthetic labels are not independent ground truth.
- **Training blocker:** policy approval is not training authorization. Current `dataset_to_training_data()` filters eligible records but returns X/y without provenance and is disconnected from the active trainer; direct `train_evalshield_pipeline()` and `generate_shield_model()` paths do not verify a scoped scenario authorization. Controlled fitting/publication and environment protections are not established.
- **O17 boundary:** no intentional-absence state is to be introduced now. Revisit only when the user’s stated consumer and evaluation requirement exists; D6 remains unchanged.

### Recommended next phases

| Phase | Objective | Dependency | Acceptance evidence | Exclusions / authority |
|---|---|---|---|---|
| ML-12D.2 — Confirm appointments and substantive decision workplan | Obtain formal role/delegation evidence and schedule O1–O16 decisions with qualified reviewers. | Organizational confirmation of role holders and conflicts under §§4, 8. | Each required role has controlled appointment evidence or remains explicitly unassigned; O items have an owner, evidence plan, and no fabricated closure. | No policy approval, label changes, schema changes, or training. Requires external organizational authority. |
| ML-12D.3 — Policy boundary closure | Resolve O1–O11 and the policy meaning dependencies for O14 using recorded user inputs D1–D7 and independent review. | Assigned policy owner and reviewers; evidence and examples. | Exact proposed rule text, reviewed evidence, disagreement disposition, rationale semantics; unresolved cases stay unresolved. | No implementation until formal approval; do not reopen O17 without its trigger. |
| ML-12D.4 — Governance approval and content/mapping design | Establish immutable approval mechanism, then formally approve exact policy; separately review content and mapping. | O12/O13 and policy closure; content snapshot available. | Confirmed approver, exact digests and scope; separate content approval; mapping design with fail-closed uniqueness. | Approval-artifact and mapping designs are not approvals. Preserve historical snapshots. |
| ML-12D.5 — Contract and mapping implementation | Implement only approved policy-version/rationale/mapping validation and migration. | Approved policy, O14 rationale decision, O15 architecture, engineering owner. | Compatibility and regression evidence; missing/conflicting mapping rejected; historical records preserved; no implicit eligibility enablement. | Requires explicit implementation authorization; no model training. |
| ML-12D.6 — Evaluation and training-control workstreams | Independently prepare evaluation corpus/protocol; separately design and later implement authorization at supported training and controlled fitting/publication paths. | Evaluation/governance appointments; training owner and approved security architecture. | Independent corpus/protocol evidence; for training controls, exact digest/scope/revocation and bypass validation at supported boundaries. | Evaluation is not training authorization. Python facade alone cannot constrain arbitrary in-process `.fit()`. |
| ML-12D.7+ — Controlled training and promotion | Consider exact-dataset training only after explicit authorization; make promotion/claims decision only with independent evaluation evidence. | Approved policy/content/contract, complete implementation/tests, controlled environment; separate authorization; independent evaluation for claims. | Authorization and artifact lineage for operation; separate accepted evaluation criteria and authority for promotion. | No immediate training; no real-world claim based on synthetic scenario labels alone. |

Technical architecture inventories and documentation can proceed in parallel with role confirmation if they remain non-binding proposals. Normative policy closure, approval, mapping implementation, contract changes, evaluation approval, and training each retain their hard prerequisites.

## 11. Preserved safeguards

- D1–D7 remain exactly the user-selected outcomes recorded in ML-12C.0; none is promoted to formal policy approval here.
- O17 remains **C — Defer**. Do not reopen it absent a concrete scenario consumer and evaluation requirement.
- Historical V1/V2 labels, rationales, identities, registries, and the approved 72-variant fixture remain unchanged.
- `evalshield-scenario-policy-v2` remains unapproved and unsupported. The approved-policy allowlist remains empty; current scenario records remain training-ineligible.
- `targeted_abuse_severity_concern` remains proposed and unimplemented; do not reuse `unsupported_material_claim` for abuse.
- The eight historical missing-response variants remain `UNCLASSIFIABLE` / `missing_expected_response`.
- Formula-derived and scenario-policy labels are not independent ground truth. Independent human evaluation remains a separate requirement.
- Role descriptions, test definitions, and this document do not appoint anyone, approve any artifact, authorize implementation, or grant training or production permission.

## 12. Source basis and audit limits

This role baseline was checked against ML-12C.0 through ML-12C.7 and the ML-12D.0 audit, especially the role proposals and governance boundaries in ML-12C.4, the O1–O17 register in ML-12C.6, and the O17 decision in ML-12C.7. Relevant implementation boundaries were checked in `src/ml/dataset_contract.py`, `src/ml/scenario_registry.py`, `src/ml/scenario_dataset.py`, and `src/ml/model_generator.py`, with relevant tests and dataset/scenario documentation as cited in ML-12D.0.

No external organizational appointment records were available in the repository. Therefore all assignment conclusions are limited to repository evidence. No tests, generation, evaluation, inference, training, artifact changes, or code changes were made by this phase.

**Final status: DRAFT — ROLE REQUIREMENTS FOR ORGANIZATIONAL CONFIRMATION.** No role has been appointed by this document. Policy V2 remains unapproved, and no implementation or training authorization is granted.
