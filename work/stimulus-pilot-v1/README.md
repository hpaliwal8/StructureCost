# Stimulus pilot

The [12-task pilot runner](outputs/participant-pilot-v1/index.html) contains the 12 pairs accepted for the participant pilot on December 8, 2026. The [facilitator guide](stimuli/participant-pilot-v1/README.md) walks through recruitment, A/B assignment, task instructions, scoring, and export checks. The [review worksheet](stimuli/participant-pilot-v1/review.md) records the project owner’s acceptance.

Four volunteers completed the participant pilot, two per schedule. [Results and recording checks for all four sessions](outputs/participant-pilot-v1/four-reader-assessment.md)

## Earlier development pairs

This development workspace contains semantic-aware pair comparison and three completed structural-edit pairs based on the frozen 90-response corpus. It is a separate copy; the parent project's frozen code, corpus, reviews, and release archive remain unchanged.

All three pairs passed the technical checks. HP completed the revision 2 worksheets. Each response earned full credit, and HP reported equivalent content in all three pairs. Two decisions request changes to how the headings appear. [Review outcome](outputs/development-pairs-v1-r2/human-review/review-outcome.md).

The [practice runner](outputs/study-runner/index.html) displays one condition at a time and exports timed responses, navigation events, strategy, effort, and facilitator scores. Chrome checks matched passage pixels across conditions and confirmed all 15 heading promotions in the accessibility tree. The facilitator completed the Mac headphones task under both schedules in Windows NVDA. The shortcut route remains unverified. [Runner instructions](study-runner/README.md) · [Mac dry-run results](outputs/nvda-dry-run/README.md)

## Start here

Open [the three-case guide](stimuli/development-v1/README.md). Each case has a task question, answer key, scoring rule, original response, edited response, and the exact labels changed.

| Case | Guide | Edited semantic file | Promotions applied |
| --- | --- | --- | ---: |
| Roasting vegetables | [Instructions](stimuli/development-v1/dev-01-roasting-space/README.md) | [JSON](stimuli/development-v1/dev-01-roasting-space/restructured.manual.json) | 4 |
| Bluetooth headphone output | [Instructions](stimuli/development-v1/dev-02-headphones-mac/README.md) | [JSON](stimuli/development-v1/dev-02-headphones-mac/restructured.manual.json) | 4 |
| Quieter rented bedroom | [Instructions](stimuli/development-v1/dev-03-bedroom-rug/README.md) | [JSON](stimuli/development-v1/dev-03-bedroom-rug/restructured.manual.json) | 7 |

For each listed label, its enclosing block's `type` changed from `paragraph` to `heading`, and `level: 3` was added. Every existing segment, including `strong`, was preserved. All peer labels in the chosen h2 section received the same change. Existing headings, text, punctuation, controls, links, and order passed exact preservation checks.

## Run the checks

Python 3.9 or later is sufficient. There are no runtime dependencies to install. Run these commands from this workspace, `work/stimulus-pilot-v1`:

```bash
PYTHONPATH=src python3 -m structure_costs.prepare_pilot --check
```

The check verifies the copied corpus checksum, the original against its frozen record, the pinned task definition, exact preservation outside declared edits, and the unique target in both variants. This check-only command does not compute condition deltas. Expected now: three cases with `ready_for_manual_review`, with 4, 4, and 7 promotions applied.

The export including HP’s review metadata is in `outputs/development-pairs-v1-r2-reviewed`. To reproduce them into a new directory:

```bash
PYTHONPATH=src python3 -m structure_costs.prepare_pilot \
  --output-dir outputs/development-pairs-v1-r2-reviewed-reproduced
```

This creates `pairs.jsonl`, `analysis.jsonl`, and `validation.json`. It refuses to export incomplete edits and validates every case before writing. Existing outputs require a new directory or explicit `--force`. It derives Markdown from the edited semantic JSON, so you do not need to maintain a second version by hand.

The validator’s `ready_for_manual_review` describes the technical checks. Each task’s `content_equivalence_review` contains HP’s dated decision and comments. Human parser review and NVDA validation remain separate work.

## Pair-comparison behavior

Pair analysis schema `0.2.0` supports two matched modes: semantic captures in both conditions, or Markdown-only input in both. Mixed modes are rejected. Both metrics and lexical checks use the same analyzed trees. Literal numbered paragraphs therefore retain their captured semantics.

Semantic pairs use an explicit `metadata.allowed_heading_promotions` plan, for example:

```json
{"allowed_heading_promotions": [{"path": "/blocks/10", "level": 3}]}
```

Only those paragraph-to-heading changes are allowed. The validator compares every other field exactly, including segment text and type, punctuation, order, links, accessible names, and control states. A different restructuring experiment will need its own declared edit policy. Token multiset, token sequence, and analyzed-text checks are also reported; these are not substitutes for human judgments about meaning or usefulness.

To analyze an already assembled semantic pair file while requiring all planned edits:

```bash
PYTHONPATH=src python3 -m structure_costs.pair_cli \
  outputs/development-pairs-v1-r2/pairs.jsonl \
  --require-edits --output outputs/development-pairs-v1-r2/rechecked-analysis.jsonl
```

The lower-level pair API can inspect identical or partially edited drafts, but labels them accordingly. The preparation command provides the complete-edit gate for these three cases. Neither command marks content equivalence or study readiness approved automatically.

## Validation and research boundaries

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

The development test suite covers semantic input handling, literal numbered paragraphs, text/order/link/control preservation, stale Markdown rejection, incomplete-edit gating, task checksum drift, and protection against overwriting input or replacing an output after failed validation. All three actual edited pairs also pass the export and exact preservation checks.

[Template validation](outputs/template-validation.json) records the current checks and target locations. [Workspace provenance](workspace.json) identifies the frozen source archive and corpus. The original acceptance record in `baseline/frozen-acceptance.json` describes that historical release, not the modified development code here.

The complete [baseline release archive](baseline/source-release.zip) is included for provenance and access to the original audit outputs. Copied corpus documents describe that baseline; this README and `stimuli/development-v1/` describe the current development work.

These are purposively selected development cases, not a representative sample or a held-out evaluation. Task questions and answer keys were pinned before modeled condition comparisons. The assistant-executed edits changed predefined structural fields, with all answer content preserved exactly. Their execution is recorded separately from human review. A later study renderer must preserve visual styling and control behavior across conditions. Simulator output remains a synthetic estimate, including target-aware navigation assumptions, rather than observed NVDA commands or user performance.
