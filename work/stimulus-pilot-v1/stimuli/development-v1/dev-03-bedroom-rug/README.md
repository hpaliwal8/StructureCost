# Quieter rented bedroom: manual editing template

HP completed the content review after all 7 heading promotions. See the [review outcome](../../../outputs/development-pairs-v1-r2/human-review/review-outcome.md). Codex executed the field-level edits at the project owner's request. All other semantic fields passed exact preservation checks.

Source: `home-improvement-01` from the frozen `corpus-main-v1-amendment-1` corpus. The frozen analyzer counts 656 source words. This is a development case, not a finalized participant stimulus.

## Task and answer

**Participant question:** What approximate price range does this answer give for adding a thick rug and rug pad?

**Answer key:** $50–$150 or more.

**Scoring rule:** Require the $50 lower amount and $150 upper reference; preserve the plus/open-ended qualification. Record answers omitting the plus qualification separately during task piloting.

**Exact target for the tool:** `$50–$150+`

The answer evidence is at `/blocks/18/segments/0`. It is below a section label; the label itself does not contain the answer. Treat the question as finding information in the captured answer, not as current product, price, or software guidance.

## Review the applied structural edits

Open [restructured.manual.json](restructured.manual.json) or its [derived Markdown preview](restructured.md). Each label below now has `"type": "heading"` and `"level": 3` on its enclosing block. The entire `segments` array, including each segment's `"type": "strong"`, is unchanged. All listed peer labels were promoted, including those unrelated to the task.

| Block pointer | Existing label |
| --- | --- |
| `/blocks/5` | 1. Seal gaps around the door |
| `/blocks/11` | 2. Hang heavy curtains |
| `/blocks/16` | 3. Add a thick rug and rug pad |
| `/blocks/21` | 4. Put a full bookcase against a shared wall |
| `/blocks/26` | 5. Use a white-noise machine or fan |
| `/blocks/32` | 6. Try freestanding acoustic panels |
| `/blocks/37` | 7. Rearrange your furniture |

These labels sit beneath the existing h2, **7 renter-friendly ways to quiet your bedroom**. Leave that h2 and every other block unchanged. Keep all words, punctuation, links, controls, and order intact. Changing a segment's type is not the requested edit; change only the enclosing block type and add its heading level.

The baseline is available as [original.semantic.json](original.semantic.json) and [original.md](original.md). The complete task definition is in [task.json](task.json). Its question, answer, source identity, and edit plan are pinned by `selection.json`; review status and review notes can be updated after review.

## Validate

From the development workspace root, run:

```bash
PYTHONPATH=src python3 -m structure_costs.prepare_pilot --check
```

The command checks the source, exact preservation, permitted edits, and target uniqueness. All three cases currently report `ready_for_manual_review`. The pairs are available in `outputs/development-pairs-v1-r2`. The completed sheets accompany the revision 2 export. NVDA validation is pending.
