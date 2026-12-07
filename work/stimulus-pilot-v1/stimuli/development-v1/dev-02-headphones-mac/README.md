# Bluetooth headphone output: manual editing template

HP completed the content review after all 4 heading promotions. See the [review outcome](../../../outputs/development-pairs-v1-r2/human-review/review-outcome.md). Codex executed the field-level edits at the project owner's request. All other semantic fields passed exact preservation checks.

Source: `technology-troubleshooting-01` from the frozen `corpus-main-v1-amendment-1` corpus. The frozen analyzer counts 445 source words. This is a development case, not a finalized participant stimulus.

## Task and answer

**Participant question:** According to the answer, which Mac settings page should you open to select the headphone output?

**Answer key:** System Settings → Sound.

**Scoring rule:** Give full credit when the response identifies the Sound page, including “Sound,” “Sound settings,” “System Settings → Sound,” or that path followed by “Output.” Give no credit for “System Settings,” “Output,” or “Bluetooth settings” alone.

**Exact target for the tool:** `Open System Settings → Sound.`

The answer evidence is at `/blocks/13/items/0/blocks/0/segments/0`. It is below a section label; the label itself does not contain the answer. Treat the question as finding information in the captured answer, not as current product, price, or software guidance.

## Review the applied structural edits

Open [restructured.manual.json](restructured.manual.json) or its [derived Markdown preview](restructured.md). Each label below now has `"type": "heading"` and `"level": 3` on its enclosing block. The entire `segments` array, including each segment's `"type": "strong"`, is unchanged. All listed peer labels were promoted, including those unrelated to the task.

| Block pointer | Existing label |
| --- | --- |
| `/blocks/6` | On Windows: |
| `/blocks/8` | On iPhone or iPad: |
| `/blocks/10` | On Android: |
| `/blocks/12` | On Mac: |

These labels sit beneath the existing h2, **2. Verify the audio output device**. Leave that h2 and every other block unchanged. Keep all words, punctuation, links, controls, and order intact. Changing a segment's type is not the requested edit; change only the enclosing block type and add its heading level.

The baseline is available as [original.semantic.json](original.semantic.json) and [original.md](original.md). The complete task definition is in [task.json](task.json). Its question, answer, source identity, and edit plan are pinned by `selection.json`; review status and review notes can be updated after review.

## Validate

From the development workspace root, run:

```bash
PYTHONPATH=src python3 -m structure_costs.prepare_pilot --check
```

The command checks the source, exact preservation, permitted edits, and target uniqueness. All three cases currently report `ready_for_manual_review`. The pairs are available in `outputs/development-pairs-v1-r2`. The completed sheets accompany the revision 2 export. NVDA validation is pending.
