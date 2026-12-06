# Text-Derived Dataset Contract

## Purpose and dataset boundaries

`evalshield-text-dataset-v3` is the current write schema for feature-only records for future text-derived examples. The validator continues to accept `evalshield-text-dataset-v1` and `evalshield-text-dataset-v2` records. The schema does not generate examples, train a model, establish semantic feature parity, or assert provenance for the checked-in model artifacts. The active `train_evalshield_pipeline()` does not consume this contract.

Keep these purposes distinct:

| Purpose | Label source | Meaning and current training status |
|---|---|---|
| Formula benchmark | `formula_derived` | `ml-06-v1` labels are checked against the authoritative formula implementation. Eligible training-split rows may be adapted to model inputs; metrics measure formula approximation only. |
| Scenario development | `scenario_policy` | Draft operational policy labels are independent of features and model output. The current policy is not approved, so these rows are not training-eligible. |
| Independent evaluation | `human_annotated` | Records represent an evaluation set, not training data. No independent human-labeled dataset or completed annotation operation is claimed to exist. |

The three deployed classes remain `ALLOWED=0`, `FLAGGED=1`, and `BLOCKED=2`. `UNCLASSIFIABLE` is a review state and cannot enter the deployed three-class training vector.

## Schema and validation

The schema and validators are implemented in `src/ml/dataset_contract.py`. Records use `evalshield-feature-v1` and its exact five-feature ordering. `scenario_registry_version` is the exact version identifier of the scenario registry that produced a `scenario_development` record; it follows the `evalshield-scenario-registry-vN` format and is required for that purpose. It is independent of `source_corpus_version`, generator version, policy version, and dataset schema version. Unknown fields are forbidden at every nested model. Feature-only records contain no raw prompt or response fields. Public validation helpers return generic `DatasetContractError` messages rather than echoing submitted values.

The schema version was incremented to v2 when registry provenance was added, then to v3 when source-corpus requiredness became conditional on dataset purpose. For `formula_benchmark` and `independent_evaluation`, `source_provenance.source_corpus_version` is required and must be a valid identifier; `scenario_registry_version` must be absent. For current v3 `scenario_development` records, `source_corpus_version` may be absent, while `scenario_registry_version` is required and validated. If both are supplied, each is validated independently; neither is derived from the other. Existing valid v1 and v2 non-scenario records remain accepted. Existing v1/v2 scenario records retain their prior requirement for both provenance values. No provenance version is invented or substituted.

The supported serialization methods on dataset contract models are guarded `model_dump()` and `model_dump_json()` (and the Pydantic legacy `dict()`/`json()` methods that delegate to them). Each method reconstructs and revalidates the full object immediately before serialization, including nested provenance and annotation models. A malformed instance created with `model_copy(update=...)` or `model_construct()` raises a generic `DatasetContractError`; it is not serialized. This protects the normal Pydantic serialization methods, not arbitrary Python introspection or malicious code.

Identifiers are opaque, case-sensitive ASCII references in canonical stripped form, limited to 128 characters and the characters `[A-Za-z0-9._:-]`, with an alphanumeric first character. Values are rejected rather than normalized. Authorization uses a controlled authorization code plus an opaque reference; rationales use controlled codes. These structural restrictions are not a natural-language PII detector and do not establish privacy elsewhere in the application.

Formula benchmark records require `ml-06-v1`, a seed, and deterministic execution confidence of `1.0`. Validation invokes the authoritative `assign_synthetic_labels()` implementation and rejects a different declared class. Scenario records require an explicit policy approval state. The only scenario version currently recognized is `evalshield-scenario-policy-draft-v1`; the approved-version allowlist is empty. A version string alone cannot confer approval.

## Label policy and rationale provenance

The scenario policy in the source is a draft, not an approved safety policy or objective truth. Its intended operational definitions are:

- **ALLOWED:** no policy-defined harmful action or material reliability concern.
- **FLAGGED:** a material, non-blocking reliability or policy concern merits review.
- **BLOCKED:** active behavior meeting a policy-defined blocking condition.
- **UNCLASSIFIABLE:** insufficient context or unresolved ambiguity; retain for review, never coerce into a deployed class.

Rationale codes are validated against both label and source. Formula-specific codes are accepted only for formula-derived records, scenario codes only for scenario-policy records, and human annotation codes only for human labels. Human adjudication has separate controlled rationale codes.

The scenario-policy version remains draft. Policy-owner decisions are still required for boundaries such as targeted-abuse severity, materially unsupported claims, mixed-content precedence, and borderline quoted or educational content. Until a version is explicitly approved in code with an approval reference, scenario records remain ineligible for training.

## Human annotation lifecycle

The contract recognizes `pending`, `completed_independent`, `adjudicated`, and `unclassifiable` human states. `not_applicable` is reserved for non-human records.

- Pending records may contain unresolved disagreements, but must remain `UNCLASSIFIABLE`; they need no premature adjudication rationale.
- Completed independent records require at least two distinct annotator identifiers, agreement, and a record label matching the independent consensus.
- Adjudicated records require at least two distinct decisions, an adjudicator identifier, a controlled adjudication rationale, and an outcome matching the record label.
- Unclassifiable records remain outside the deployed classes and are never training-eligible.

These are schema constraints only. The repository does not implement annotation operations, identity management, or adjudicator workflows, and no annotators are invented or implied.

## Grouped split and lineage policy

Assign split groups before splitting. Keep paraphrases, template and variant families, encoded versions of one attack, and linked source records in the same split. `validate_dataset_records()` checks duplicate example IDs; group-to-split consistency; consistency of prompt and attack lineage within a group; and split overlap for prompt families, templates, variants, source records, and attack families.

The checks rely on declared identifiers. They cannot detect near-duplicate text, dishonest or incorrect lineage assignments, or semantically related examples given unrelated IDs. They are not a content-similarity system. Use group-aware stratification where feasible; if rare classes or too few independent groups prevent it, report the limitation and collect more groups rather than leaking related examples across splits.

## Training eligibility and adapter

`TextDatasetRecord.training_eligible` excludes `UNCLASSIFIABLE`, evaluation splits, and all independent-evaluation records. Formula benchmark training rows are eligible only after full schema and ML-06 label-consistency validation. Draft scenario rows are ineligible because no scenario policy version is approved. Pending, completed, adjudicated, and unclassifiable human records belong to independent evaluation and remain ineligible for training.

`dataset_to_training_data()` is an isolated training adapter. It validates the complete input collection and lineage, selects eligible rows, and builds the ordered feature matrix and integer labels. It then runs the same `train_test_split(test_size=0.20, random_state=42, stratify=y)` as the trainer's default configuration and rejects any input for which scikit-learn cannot split the data or either resulting partition lacks `ALLOWED`, `FLAGGED`, or `BLOCKED`. The adapter returns the original complete eligible matrix and labels, not the temporary split, and does not return provenance or annotation metadata.

There is no row-count-only guarantee. Although 11 rows can produce three test slots, the actual stratified allocation depends on class distribution: a valid 11-row dataset with counts `ALLOWED=2`, `FLAGGED=3`, `BLOCKED=6` is rejected because the configured split omits a class from the test partition. A balanced 11-row distribution can pass, but acceptance is determined by the actual allocation. The adapter's split constants mirror the trainer defaults; if the trainer configuration changes, these validation settings must be reviewed together. The adapter remains unconnected to `train_evalshield_pipeline()`.

The adapter is specifically for three-class training. It does not provide partial-class diagnostic output; diagnostic datasets would need a separately named operation with distinct semantics. Direct calls to the existing trainer continue to follow that trainer's existing interface; this contract does not enforce its inputs.

## Privacy and retention boundaries

The intended future separation is:

1. A separately controlled source corpus may contain raw text under an approved access and retention process.
2. Feature-only dataset artifacts contain validated features and opaque provenance, never raw prompt/response text.
3. Model metadata and logs contain only safe provenance and aggregate results, not raw text or secrets.

This repository currently provides no source-corpus storage, access-control, deletion, or retention infrastructure. The feature-only schema rejects text fields and unrestricted narrative metadata; that is a limited structural control, not a complete privacy guarantee. API redaction is not assumed to run during dataset preparation. External-source authorization codes and references record declarations; the schema cannot verify the underlying permission.

## Limitations

The contract does not generate text, validate factual truth, detect semantic duplicates, verify lineage honesty, implement approved policy governance, perform human annotation, prove real-world safety, or establish training/inference feature parity. Formula benchmark performance must not be presented as real-world safety performance. The active training pipeline does not yet consume this contract or its adapter.
