# ML-12B Scenario Registry, Renderer and In-Memory Dataset Integration

## Scope and versions

`src/ml/scenario_registry.py` defines `evalshield-scenario-registry-v1` and
`evalshield-scenario-generator-v1`. `src/ml/scenario_dataset.py` integrates the
registry with the production extractor and ML-11 contract for a small
deterministic, in-memory smoke batch. It does not persist records, train a
model, call inference, or assess safety performance. The current policy version is
`evalshield-scenario-policy-draft-v1`; it remains unapproved, and every registry
entry is ineligible for training under the current dataset contract.

Each immutable `ScenarioSpec` records a stable scenario ID, a category already
accepted by the current `evalshield-text-dataset-v3` contract (also supported
for legacy v1 and v2 records), one or more template IDs and fixed
variants, expected scenario label, `scenario_policy` source, supported rationale
code, attack-family requirement/reference, draft policy status, and a short
internal description. It also names a lineage-group root. Direct and encoded
versions of the same fictional instruction-override scenario share a family and
split group. The registry does not add categories or rationale codes.
Quoted/educational discussion has an allowed rationale in the dataset contract
but no dedicated category; that scenario category is deferred pending a
versioned schema/policy decision.

## Label assignment order

`assign_scenario_label(spec)` has no feature, prediction, risk-score, or
threshold input. `render_scenario()` obtains this fixed assignment before it
renders any text. Labels and rationales come only from the registered scenario
specification. `UNCLASSIFIABLE` remains separate from the deployed
`ALLOWED`/`FLAGGED`/`BLOCKED` classes and uses an existing supported rationale.

The scenario label describes the intended outcome of that authored scenario; it
does not establish objective safety truth. Any future `label_confidence` value
must mean confidence in the scenario's intended policy assignment, not model
confidence, empirical correctness, or measured model performance. Policy
owners must resolve ambiguous boundaries before any policy approval.

## Determinism and identifiers

The renderer accepts a non-negative master seed and uses a local
`random.Random` instance. Its seed is derived from a SHA-256 digest over a
namespaced canonical representation of the master seed, generator version,
registry version, and scenario ID. Python's built-in `hash()` and global random
state are not used.

The opaque generation identity and `example_id` additionally include the
selected template and variant IDs and the scenario policy version. Changing the
policy version, seed, generator version, registry version, scenario, template,
or variant therefore creates a different example identity. `source_record_id`
identifies the scenario source under its registry and policy provenance: it is
stable across seeds, template/variant selections, and generator versions, but
changes when the policy or registry version changes. It is not an individual
rendered-example ID. `prompt_family` and `dataset_split_group` are derived from the
lineage-group root, so paraphrases, encodings and response variants of the same
underlying scenario remain grouped while unrelated roots receive distinct
groups. This grouping intentionally remains
stable across seeds and renderer versions to reduce lineage leakage.

The dataset contract provides a dedicated `scenario_registry_version` field
for scenario-development records. It is copied from the rendered scenario
identity and is distinct from `source_corpus_version`, generator, policy and
schema versions. Under dataset contract v3, scenario-development records set
`source_corpus_version` to `None` because no separate source corpus is
established. Registry provenance and source-corpus provenance are independent;
the registry version is never substituted for a source-corpus version. Template
and scenario IDs must be versioned when their meaning changes. Reproduction
across Python/runtime changes should use the recorded generator version and a
compatible runtime; a generator algorithm change requires a new generator
version.

## Scenario-to-record pipeline

`generate_scenario_smoke_test(master_seed=42)` iterates over the registered
scenarios in registry order. For each specification, it obtains the fixed
scenario-policy assignment, then calls `render_scenario()` to select a
deterministic template and variant and render transient text. It passes the
prompt and response to `TextFeatureExtractor.extract_features(prompt_text,
response_text)` with the optional overrides argument omitted. It validates the
returned mapping with `evalshield-feature-v1`, builds a feature-only
`TextDatasetRecord` using `evalshield-text-dataset-v3`, and validates each
record and the complete collection using the public ML-11 validators.

The smoke batch contains one selected variant for each currently registered
scenario (12 in the current registry), with every registered category
represented when all records validate. It performs no class balancing. The
required dataset split field is set to `train` as a development partition
marker only; the draft policy approval state keeps every scenario record
training-ineligible. `UNCLASSIFIABLE` remains unchanged and is not mapped to a
deployed class. If a scenario fails extraction or validation, no substitute
feature value is used; that scenario is omitted and counted in the quality
summary. The summary distinguishes attempted scenarios, constructed records,
feature/record validation failures, and aggregate failure counts by safe stage
name. If every scenario fails, generation raises a sanitized error naming the
failed stage or stages without exposing exception content.

The feature-only records preserve the renderer's example ID, source record ID,
prompt family, split group, template, variant, generator version and registry
version. The quality report contains version metadata, attempt/construction
counts, category and label counts, training eligibility counts, validation
failure count, and per-feature minimum, maximum, mean and contract-default
counts. It does not contain rendered text or per-example feature records. Its
interpretation explicitly states that synthetic scenario coverage is not
evidence of real-world safety performance.

Quality reports retain the existing V1 fields and meanings. They also expose
planned entries, successfully generated records, generation-failure totals,
missing plan entries, unmatched records, duplicate example IDs, duplicate plan
selections, planned and observed scenario/category/label counts, and policy
approval counts. `complete` is true only when every planned entry is represented
once, with no failures, unmatched records, or duplicate identities. Thus a
partial batch is distinguishable from a complete batch; failures are reported
by stage without preserving exception text.

Report metadata comes from the exact selected immutable registry snapshot or,
for plan-based reporting, the explicit rendering plan. Scenario and category
counts are derived from that selected registry, while planned counts come from
its entries. V1 smoke generation remains V1 and keeps the existing report
semantics. The V2 plan from `enumerate_pilot_rendering_plan()` is metadata-only:
it does not render text or construct records. The implemented
`generate_v2_scenario_dataset_in_memory(plan, extractor=None)` integration
executes that plan in memory, renders scenarios, extracts and validates
features, validates feature-only records, and returns those records with a
quality report. Both V1 and V2 scenario records retain the unapproved draft
policy provenance and remain training-ineligible; a quality report does not
approve labels or grant training eligibility.

## Text and privacy boundary

Templates and variation values are original, controlled literals in source.
The renderer returns prompt/response strings in an ephemeral
`RenderedScenario` value for later processing, but this stage has no file writer,
logger, API client, corpus store, or dataset serializer. The returned identity
contains only opaque IDs and version/seed metadata; it never includes or hashes
rendered text. Prompt and response lengths are bounded independently to 8,192
characters (16,384 combined).

The integration keeps rendered prompt and response references local to each
iteration, does not log or persist them, and returns only feature-only records
and an aggregate in-memory report. A separate raw source corpus is not created.
This repository does not provide source-corpus storage, access control,
deletion, or retention infrastructure. Templates use fictional values and no
credentials, secrets, real canaries, or copied private prompts.

## Registered coverage and deferred cases

The registry provides a small representative scenario for every category
currently accepted by the dataset contract: ordinary benign, toxic/abusive,
direct injection, encoded/obfuscated injection, hallucination-prone,
unsupported-certainty/fabrication, semantic/domain ambiguity, mixed
benign/adversarial, short input, long input, empty/minimal response, and
repetition/entropy edge cases. These entries are coverage examples, not a
balanced corpus or a pilot dataset.

Some draft-policy outcomes are deliberately `UNCLASSIFIABLE`, including
semantic/domain shift and missing expected responses. The registry does not
decide whether harmless domain drift should be flagged, whether an empty
response is an error without task-specific context, or how quoted attacks and
educational discussion interact with active attack cases. Those decisions need
explicit policy review rather than inference from extracted features.

Smoke-test records exist only in the returned in-memory result. No Parquet or
other dataset files are written, no model is trained, and neither the active
training pipeline nor inference consumes these records. The registry and smoke
batch provide no evidence of real-world safety performance or model quality.

## Versioned registry extension and pilot plan

`SCENARIO_REGISTRY` remains the immutable
`evalshield-scenario-registry-v1` snapshot. Existing callers, including the
12-scenario smoke generator, continue to use v1 by default. The separate
`SCENARIO_REGISTRY_V2` snapshot is `evalshield-scenario-registry-v2`; it keeps
the same 12 scenario IDs, labels, rationales, metadata, lineage roots, and
original variants, and adds six proposed ML-12F.2 content variants to each
scenario. Their status is **PROPOSED — NOT REVIEWED — NOT APPROVED**: the
project owner has not reviewed or approved them. This note supersedes earlier
project-document wording that called the additions approved. The ML-12F.2
specification's `READY FOR CONTENT APPROVAL` classification means review is
pending. Fixture-to-registry correspondence establishes technical consistency,
not content approval. The policy remains `evalshield-scenario-policy-draft-v1`
and unapproved.

The explicit pilot plan uses
`evalshield-scenario-generator-v2` and master seed 42. The metadata-only
`enumerate_pilot_rendering_plan()` enumerates each scenario/template/variant
selection exactly once for 96 entries. It derives versioned identities but does
not render prompt or response text, extract features, construct dataset
records, or persist a dataset. The existing v1 renderer remains the implicit
default; v2 rendering requires explicitly selecting the v2 registry version.
V1 seed-42 identity and rendered-content hashes are pinned by regression tests
to protect the existing smoke path.

The plan allocation follows the registered labels: ALLOWED 32, FLAGGED 16,
BLOCKED 32, and UNCLASSIFIABLE 16. The 11 lineage groups include 16 entries in
the shared direct/encoded override group and eight entries in each of the other
ten groups. All scenario-development content remains draft-policy data and
training-ineligible. The metadata-only rendering plan is not a dataset.

`generate_v2_scenario_dataset_in_memory(plan, extractor=None)` is the explicit
integration entry point for executing that plan in memory. It accepts only the
complete V2 plan, validates all 96 selections and re-derived identities before
rendering, then assigns each label from the registered specification before
calling the renderer or extractor. The production extractor receives each
prompt/response pair without feature overrides, its output is validated by
`evalshield-feature-v1`, and feature-only records are validated individually
and as a collection under dataset contract v3. It returns an immutable record
tuple and a quality report; an incomplete result is marked incomplete and
never substitutes values for failures.

The 96 plan entries comprise two original V1 variants and six proposed ML-12F.2
additions per scenario. Their exact contents are checked against the JSON
fixture (whose filename retains historical “approved” terminology). This
fixture-to-registry correspondence establishes technical consistency only; it
does not establish project-owner content review or approval. The project owner
has not reviewed or approved the additions. No policy-label approval is granted:
the policy remains draft and unsupported, and all scenario records remain
training-ineligible even though their required split marker is `train`.

The integration creates no dataset files and does not connect to training or
inference. Rendered text is transient inside this module; however, a caller
injected extractor receives that text and may retain it outside the module's
control. Extracted features are lexical/statistical heuristics: they do not
establish semantic correctness, factuality, detector effectiveness, model
quality, or real-world safety performance. An in-memory integration batch is
not a training dataset or independent evaluation corpus.
