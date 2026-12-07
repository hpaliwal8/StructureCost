# Main corpus amendment 1: technical acceptance

Decision date: 2026-12-06 (America/New_York)  
Status: **Accepted and frozen for instrument development and stimulus preparation**  
Decision recorded by: Codex, executing the project owner's request to complete step 3.  
Capture reviews: the 90 existing approvals by Hitansh Paliwal, preserved unchanged.

## Decision and evidence

Freeze the 90-response `corpus-main-v1-amendment-1` technical corpus, its approved review metadata, and the corrected version `0.3.0` analysis outputs. Membership remains 88 original responses plus the two explicitly authorized supplemental captures. The original 88-response release and four failure records remain unchanged.

- 90 records analyzed; 90 automated passes; zero warnings or blocking errors.
- 90 valid approved capture reviews, exactly matching the source captures.
- 90 distinct response hashes; nine records in every domain and every task type.
- Both original parser findings and the subsequently discovered false-list interpretation are resolved. Details and prior output links are in the [amendment report](main-v1-amendment-1.md).
- The independent automated comparison passes all 90 records for ordered content, heading levels, list ordering/depth/item counts, table dimensions/header rows, link destinations, control names/state/order, quotes, separators, source-span bounds, and node-ID uniqueness.
- All 80 repository tests pass, including regressions for the parser findings and loss/state/order checks in the corpus audit.

The corpus SHA-256 remains:

```text
e0e787437be3c7111a27d47b2e2cb331b6de342d874312dc9a122d7be5b6e236
```

[The machine-readable acceptance record](main-v1-amendment-1-acceptance.json) pins the files and implementation. The [closeout verification](../outputs/corpus-main-v1-amendment-1/verification.json) records the checks and resolved findings. The [per-record preservation results](../outputs/corpus-main-v1-amendment-1/structure-verification.json) state exactly what was compared.

## Scope and limits

This is acceptance of a reviewed capture corpus and a reproducible technical analysis. It permits descriptive work and preparation of manually reviewed answer pairs. It does not establish accessibility, participant benefit, or agreement with NVDA.

The project owner's existing capture approvals are human evidence. The closeout comparisons and regression tests are automated checks prepared by Codex. They are not a new independent human annotation or a replay of the original live pages. The protocol's detailed human parser sample and optional second-reviewer comparison have not been claimed completed by this closeout. Retain that distinction in research reporting and complete the appropriate human review before making parser-accuracy claims.

Whitespace is normalized for prose and accessible names. Code text is preserved exactly. The capture remains authoritative when the Markdown looks like a different structure. A response without a semantic capture uses the limited Markdown parser, so paired stimuli must use a consistent structural input method across conditions.

Speech announcements and time estimates are synthetic. The new separator announcement is a configurable modeling choice. NVDA validation, task-specific target review, and participant evaluation remain later phases. No scoring model or user-performance claim is accepted here.

## Reproduction and future changes

The frozen package is [`../releases/corpus-main-v1-amendment-1-2026-12-06.zip`](../releases/corpus-main-v1-amendment-1-2026-12-06.zip), with a sibling `.sha256` file. It includes the corpus/captures, source, tests, schemas, audit outputs, and acceptance record. Extract it into a new directory and run from the extracted project root:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
PYTHONPATH=src python3 -m structure_costs.corpus_cli \
  data/raw/corpus-main-v1-amendment-1.jsonl \
  --output-dir work/amendment-reproduction
python3 scripts/verify_capture_analysis.py \
  data/raw/corpus-main-v1-amendment-1.jsonl \
  work/amendment-reproduction/analysis.jsonl
```

Expected: 80 passing tests, 90 analyzed records, no warnings/errors, and 90 preservation checks passed. With the frozen code and configuration, `analysis.jsonl`, `audit.jsonl`, and `summary.json` should be byte-identical to their frozen counterparts.

Do not edit this corpus to change responses or approvals. Record future changes in a separately versioned release. Rerun analyses into a new output directory and identify the implementation/configuration used. Do not overwrite the frozen package or its acceptance checksums.
