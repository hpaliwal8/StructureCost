# Roasting vegetables: manual editing template

Status: **Awaiting your structural edits.** The original and manual JSON files currently contain identical semantic blocks.

Source: `cooking-troubleshooting-01` from the frozen `corpus-main-v1-amendment-1` corpus. The frozen analyzer counts 341 source words. This is a development case, not a finalized participant stimulus.

## Task and answer

**Participant question:** According to the answer, what should you do if one baking sheet cannot hold the vegetables with space between pieces?

**Answer key:** Use two baking sheets.

**Scoring rule:** Accept an answer that explicitly says to use two baking sheets. General advice to avoid crowding alone is insufficient.

**Exact target for the tool:** `Use two baking sheets if necessary.`

The answer evidence is at `/blocks/11/segments/0`. It is below a section label; the label itself does not contain the answer. Treat the question as finding information in the captured answer, not as current product, price, or software guidance.

## Make the structural edits

Open [restructured.manual.json](restructured.manual.json). Find each label below and change its enclosing block from `"type": "paragraph"` to `"type": "heading"`, adding `"level": 3` to that same block. Preserve the entire `segments` array, including each segment's `"type": "strong"`. Edit all the peer labels listed here, including those unrelated to the task.

| Block pointer | Existing label |
| --- | --- |
| `/blocks/6` | 1. Roast at 425–450°F (220–230°C) |
| `/blocks/10` | 2. Give vegetables room |
| `/blocks/14` | 3. Dry vegetables thoroughly |
| `/blocks/18` | 4. Use a metal baking sheet |

These labels sit beneath the existing h2, **How to get beautifully browned vegetables**. Leave that h2 and every other block unchanged. Keep all words, punctuation, links, controls, and order intact. Changing a segment's type is not the requested edit; change only the enclosing block type and add its heading level.

The baseline is available as [original.semantic.json](original.semantic.json) and [original.md](original.md). The complete task definition is in [task.json](task.json). Its question, answer, source identity, and edit plan are pinned by `selection.json`; review status and review notes can be updated after review.

## Validate

From the development workspace root, run:

```bash
PYTHONPATH=src python3 -m structure_costs.prepare_pilot --check
```

The command checks the source, exact preservation, permitted edits, and target uniqueness. It reports `awaiting_manual_edit`, `partially_edited`, or `ready_for_manual_review`. Even the last status still requires human review and NVDA validation before participant use. Once all three cases have complete edits, follow the workspace README to export the pairs.
