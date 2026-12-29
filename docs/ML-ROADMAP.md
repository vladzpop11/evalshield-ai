# EvalShield ML Project Roadmap

**Roadmap status:** Current project state recorded from the repository and project decisions available on 2026-12-29. Future work remains subject to its stated prerequisites and approvals.

## 1. Project-phase numbering policy

Starting with the next major development phase, project phases use one sequential integer: **ML-13, ML-14, ML-15, ML-16, ML-17**, and onward. Each major phase receives one number. Use a subphase only when a major phase genuinely contains independently verifiable stages; do not make nested numbering solely to split documentation work.

Project-phase identifiers name work in the roadmap. They do not replace technical versions, which evolve under their own compatibility and release rules. This numbering change does not rename, revise, or retroactively map technical versions such as dataset schemas, feature contracts, scenario registries, scenario generators, policy versions, model versions, or API versions. Existing ML-12A through ML-12E identifiers remain historical.

## 2. Historical development record

The following summaries preserve historical phase identifiers. They are a navigation aid, not a renumbering.

| Historical identifier | Historical subject / record |
|---|---|
| ML-12A | Earlier ML project phase. Its detailed subject is not established by the current repository documents inspected for this roadmap; this roadmap does not reconstruct it. |
| ML-12B | Scenario registry, renderer, and in-memory dataset integration, including the ML-12B.1 technical work referenced by the scenario-generator documentation and implementation. |
| ML-12C | Scenario-policy decisions, reconciliation, policy V2 design, operational guidelines, governance, substantive decision preparation, user decision boundaries, and the O17 defer preference (ML-12C.0–ML-12C.7). These records do not approve policy V2. |
| ML-12D | Scenario-policy V2 readiness, authority/reviewer assignment, independent-development context, decision workplanning, and documentation milestone validation (ML-12D.0 onward). This work identified that policy, mapping, contract changes, evaluation, training authorization, and production promotion have separate prerequisites. |
| ML-12E.0–ML-12E.7 | V2 implementation/content audit and correction sequence: technical integration audit, content-approval-status correction, 72-addition review, semantic-content correction proposals, project-owner-directed revisions, incorporation of four exact approved pairs, and synchronization of those four pairs across specification, fixture, and registry. |
| ML-12E.8 | **Complete V2 Scenario Content Revalidation.** Reviewed all 72 additions; documented 47 with no content issue identified, 1 content defect, 18 policy ambiguities, and 6 insufficient-evidence findings. Identified `drift_v3_report_to_clouds` for correction. |
| ML-12E.9 | **Report-to-Clouds Content Correction Proposal.** Prepared two alternatives for `drift_v3_report_to_clouds`; Approach A supplies clearly fictional report data. The project owner later approved that exact pair for content only. |
| ML-12E.10 | **Project-Owner-Approved Report-to-Clouds Content Incorporation.** Incorporated the exact approved pair in the ML-12F.2 specification, fixture, and registry, preserving its historical assignment and metadata. |

These names are record identifiers only. No ML-13, ML-14, or ML-15 work is represented as already completed under a new name.

## 3. Verified current project state

The current V2 plan has 12 scenarios with six additions per scenario: **72 V2 additions**. The registry retains **24 V1 selections**, giving **96 total V2 plan entries** (24 V1 selections plus 72 additions).

**ML-13 content review and project-owner content approval are complete:**

- All 12 categories have been reviewed (`docs/ml-13-category-01..12`).
- All **72 V2 additions** are content-approved by the project owner (`0` pending content approvals).
- All 24 historical V1 variants remain preserved.
- The ML-13 final closure audit is complete, and content-governance records are internally consistent.

Current governance boundaries:

- **Content approval:** complete (`72/72` V2 pairs approved for exact wording only).
- **Policy V2 (`evalshield-scenario-policy-v2`):** not approved and unsupported; `APPROVED_SCENARIO_LABEL_SPECIFICATION_VERSIONS` remains empty.
- **Scenario records:** remain `not_approved` and training-ineligible; historical labels and rationales remain unchanged.
- **Training authorization:** not granted.
- **Independent evaluation:** not approved; no independent evaluation corpus or evaluation approval is established.
- **Production authorization:** not granted.
- Independent project development is confirmed, but no independent reviewer or external organizational approver is thereby established.

These are current-state facts, not future recommendations or implicit approvals.

## 4. Next planned phase

### ML-14 — Policy Resolution, Selection Mapping, and Evaluation Prerequisites

**Status:** Planned next phase — **NOT STARTED — NOT AUTHORIZED**.

**Objective:** Resolve remaining substantive policy-V2 boundaries (including `O4`/`O5`, `O6`/`O7`, `O8`, `O9`, `O11`, and `D4` documentation ambiguity, while preserving `O17: C — Defer` until a concrete consumer exists), define an immutable selection-level policy mapping and independent evaluation protocol, and gate any future contract or training work on explicit separate approvals.

ML-14 is not completed or authorized by this roadmap entry. It does not approve policy V2, populate the approved-policy allowlist, make scenario records training-eligible, authorize training, approve independent evaluation, or authorize production promotion.

## 5. Future roadmap principles

- Define later numbered phases from verified findings and explicit project-owner decisions; do not publish a speculative chain of ML-14+ work before its scope and dependencies are known.
- Keep project-phase numbering independent of technical versioning.
- Preserve historical IDs, V1/V2 identities, labels, rationales, and approved content exactly unless a separately authorized versioned change says otherwise.
- Separate content approval, policy resolution, independent evaluation approval, training authorization, and production acceptance.
- Treat synthetic scenario-policy labels as authored assignments, not independent evaluation ground truth.
- Do not infer implementation or training authorization from a completed review or roadmap entry.

## 6. Roadmap maintenance

Update this roadmap when a phase is explicitly authorized, completed, or superseded, and identify the evidence for that status. Keep historical phase identifiers unchanged. Future phase entries should name their objective, scope, prerequisites, acceptance criteria, and exclusions without claiming approvals that have not been granted.
