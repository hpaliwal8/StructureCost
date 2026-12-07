# Roasting vegetables: manual editing template

HP completed the content review after all 4 heading promotions. See the [review outcome](../../../outputs/development-pairs-v1-r2/human-review/review-outcome.md). Codex executed the field-level edits at the project owner's request. All other semantic fields passed exact preservation checks.

Source: `cooking-troubleshooting-01` from the frozen `corpus-main-v1-amendment-1` corpus. The frozen analyzer counts 341 source words. This is a development case, not a finalized participant stimulus.

## Task and answer

**Participant question:** According to the answer, what should you do if one baking sheet cannot hold the vegetables with space between pieces?

**Answer key:** Use two baking sheets.

**Scoring rule:** Accept an answer that explicitly says to use two baking sheets. General advice to avoid crowding alone is insufficient.

**Exact target for the tool:** `Use two baking sheets if necessary.`

The answer evidence is at `/blocks/11/segments/0`. It is below a section label; the label itself does not contain the answer. Treat the question as finding information in the captured answer, not as current product, price, or software guidance.

## Review the applied structural edits

Open [restructured.manual.json](restructured.manual.json) or its [derived Markdown preview](restructured.md). Each label below now has `"type": "heading"` and `"level": 3` on its enclosing block. The entire `segments` array, including each segment's `"type": "strong"`, is unchanged. All listed peer labels were promoted, including those unrelated to the task.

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

The command checks the source, exact preservation, permitted edits, and target uniqueness. All three cases currently report `ready_for_manual_review`. The pairs are available in `outputs/development-pairs-v1-r2`. The completed sheets accompany the revision 2 export. NVDA validation is pending.
