# Stimulus pilot: three manual comparison pairs

This development workspace adds semantic-aware pair comparison and three manual-edit templates based on the frozen 90-response corpus. It is a separate copy; the parent project's frozen code, corpus, reviews, and release archive remain unchanged.

**Current state:** the tooling is implemented and tested. All three task targets are unique and present. The three `restructured.manual.json` files are still exact copies of their originals, awaiting your edits. No treatment response has been rewritten, no task-condition deltas have been computed for these cases, and no pair is approved for participant use.

## Start here

Open [the three-case guide](stimuli/development-v1/README.md). Each case has a task question, answer key, scoring rule, original response, and the exact labels to edit.

| Case | Guide | Manual file | Labels to promote |
| --- | --- | --- | ---: |
| Roasting vegetables | [Instructions](stimuli/development-v1/dev-01-roasting-space/README.md) | [JSON](stimuli/development-v1/dev-01-roasting-space/restructured.manual.json) | 4 |
| Bluetooth headphone output | [Instructions](stimuli/development-v1/dev-02-headphones-mac/README.md) | [JSON](stimuli/development-v1/dev-02-headphones-mac/restructured.manual.json) | 4 |
| Quieter rented bedroom | [Instructions](stimuli/development-v1/dev-03-bedroom-rug/README.md) | [JSON](stimuli/development-v1/dev-03-bedroom-rug/restructured.manual.json) | 7 |

For each listed label, change only its enclosing block's `type` from `paragraph` to `heading` and add `level: 3`. Keep the existing segments, including `strong`, unchanged. All peer labels in the chosen h2 section receive the same change, so the answer's label is not the only new heading. Keep existing headings, text, punctuation, controls, links, and order intact.

## Run the checks

Python 3.9 or later is sufficient. There are no runtime dependencies to install. Run these commands from this workspace, `work/stimulus-pilot-v1`:

```bash
PYTHONPATH=src python3 -m structure_costs.prepare_pilot --check
```

The check verifies the copied corpus checksum, the original against its frozen record, the pinned task definition, exact preservation outside declared edits, and the unique target in both variants. It does not compute condition deltas. Expected initially: three valid drafts with `awaiting_manual_edit` and zero applied promotions. Partially edited files report `partially_edited`.

When all 15 promotions have been made across the three cases:

```bash
PYTHONPATH=src python3 -m structure_costs.prepare_pilot \
  --output-dir outputs/development-pairs-v1
```

This creates `pairs.jsonl`, `analysis.jsonl`, and `validation.json`. It refuses to export incomplete edits and validates every case before writing. Existing outputs require a new directory or explicit `--force`. It derives Markdown from the edited semantic JSON, so you do not need to maintain a second version by hand.

Successful export means **ready for manual review**, not ready for a participant study. Check the edited structure, task interpretation, answer evidence, and scoring rule, then record your review in each `task.json` under `content_equivalence_review`. Human parser review and NVDA validation remain separate work.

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
  outputs/development-pairs-v1/pairs.jsonl \
  --require-edits --output outputs/development-pairs-v1/rechecked-analysis.jsonl
```

The lower-level pair API can inspect identical or partially edited drafts, but labels them accordingly. The preparation command provides the complete-edit gate for these three cases. Neither command marks content equivalence or study readiness approved automatically.

## Validation and research boundaries

```bash
PYTHONPATH=src python3 -m unittest discover -s tests
```

All 96 tests pass, including semantic input handling, literal numbered paragraphs, text/order/link/control preservation, stale Markdown rejection, incomplete-edit gating, task checksum drift, and protection against overwriting input or replacing an output after failed validation. Completed-pair export is tested with synthetic fixtures; the three actual treatment files remain unedited.

[Template validation](outputs/template-validation.json) records the current checks and target locations. [Workspace provenance](workspace.json) identifies the frozen source archive and corpus. The original acceptance record in `baseline/frozen-acceptance.json` describes that historical release, not the modified development code here.

The complete [baseline release archive](baseline/source-release.zip) is included for provenance and access to the original audit outputs. Copied corpus documents describe that baseline; this README and `stimuli/development-v1/` describe the current development work.

These are purposively selected development cases, not a representative sample or a held-out evaluation. Task questions and answer keys were pinned before modeled condition comparisons. Human editing avoids content regeneration; it still needs checking. A later study renderer must preserve visual styling and control behavior across conditions. Simulator output remains a synthetic estimate, including target-aware navigation assumptions, rather than observed NVDA commands or user performance.
