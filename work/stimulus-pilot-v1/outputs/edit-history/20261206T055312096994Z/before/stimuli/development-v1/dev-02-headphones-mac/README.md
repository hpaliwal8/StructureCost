# Bluetooth headphone output: manual editing template

Status: **Awaiting your structural edits.** The original and manual JSON files currently contain identical semantic blocks.

Source: `technology-troubleshooting-01` from the frozen `corpus-main-v1-amendment-1` corpus. The frozen analyzer counts 445 source words. This is a development case, not a finalized participant stimulus.

## Task and answer

**Participant question:** According to the answer, which Mac settings page should you open to select the headphone output?

**Answer key:** System Settings → Sound.

**Scoring rule:** Accept System Settings, Sound or an equivalent statement naming the Sound page within System Settings. Bluetooth settings alone is incorrect.

**Exact target for the tool:** `Open System Settings → Sound.`

The answer evidence is at `/blocks/13/items/0/blocks/0/segments/0`. It is below a section label; the label itself does not contain the answer. Treat the question as finding information in the captured answer, not as current product, price, or software guidance.

## Make the structural edits

Open [restructured.manual.json](restructured.manual.json). Find each label below and change its enclosing block from `"type": "paragraph"` to `"type": "heading"`, adding `"level": 3` to that same block. Preserve the entire `segments` array, including each segment's `"type": "strong"`. Edit all the peer labels listed here, including those unrelated to the task.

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

The command checks the source, exact preservation, permitted edits, and target uniqueness. It reports `awaiting_manual_edit`, `partially_edited`, or `ready_for_manual_review`. Even the last status still requires human review and NVDA validation before participant use. Once all three cases have complete edits, follow the workspace README to export the pairs.
