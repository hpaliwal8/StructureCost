# Three edited development pairs

Status: **All declared edits applied and exported; independent human review pending.**

Codex executed the predeclared heading promotions at the project owner's request. The operation changed 15 block types from paragraph to heading and added 15 level-3 fields. Every other semantic field was preserved exactly. The original captures, task questions, answer keys, edit plans, and frozen release remain unchanged.

| Case | Promotions | Headings before → after | Source words in each version |
| --- | ---: | ---: | ---: |
| Roasting vegetables | 4 | 3 → 7 | 341 |
| Bluetooth headphone output | 4 | 7 → 11 | 445 |
| Quieter rented bedroom | 7 | 4 → 11 | 656 |

## Files

- [pairs.jsonl](pairs.jsonl): the three original/edited pairs, semantic blocks, derived Markdown, tasks, answer keys, and provenance.
- [analysis.jsonl](analysis.jsonl): both conditions' analyses, synthetic deltas, lexical checks, and exact semantic-edit checks.
- [validation.json](validation.json): all three pairs passed; every target remains unique in both conditions.
- [Edit receipt](../edit-history/20261206T055312096994Z/edit-receipt.json): actor, authorization, exact changed paths, and before/after hashes. The adjacent `before/` directory preserves the previous draft state.
- [Case guides and previews](../../stimuli/development-v1/README.md): original and edited versions for review.

Both conditions use the preserved semantic structure. Text, punctuation, order, links, accessible names, and control states match exactly. All planned promotions are applied. The content-equivalence review fields remain pending; the assistant's execution and automated checks are not recorded as human review.

The delta values are outputs of the declared synthetic model. They do not establish NVDA behavior, user search strategies, or a benefit to participants. These three development cases remain ineligible for the final study until the separate review and validation work is complete.

To reproduce into a new directory, run from the workspace root:

```bash
PYTHONPATH=src python3 -m structure_costs.prepare_pilot \
  --output-dir outputs/development-pairs-v1-reproduced
```
