# Three development stimuli

HP completed the revision 2 review on December 6. All three answers earned full credit. The display comments are recorded with the original decisions in the [review outcome](../../outputs/development-pairs-v1-r2/human-review/review-outcome.md).

These cases were chosen for different lengths, domains, and structural profiles before comparing original/reformatted condition deltas. The original ChatGPT formatting is preserved. At the project owner's request, Codex promoted every declared bold peer label in one existing section to h3 using deterministic field-level edits. The answer's label received the same treatment as its peer labels.

| Case | Source words | Main structural features | Promotions applied |
| --- | ---: | --- | ---: |
| [Roasting vegetables](dev-01-roasting-space/README.md) | 341 | Headings, one list, a table, 8 controls | 4 |
| [Bluetooth headphone output](dev-02-headphones-mac/README.md) | 445 | Headings, 8 lists, a table, no controls | 4 |
| [Quieter rented bedroom](dev-03-bedroom-rug/README.md) | 656 | Headings, a table, 18 controls, numbered paragraph labels | 7 |

Each folder contains an untouched original, the edited semantic JSON and derived Markdown preview, a task question, answer key, scoring rule, exact target, and a record of the intended changes. All 15 promotions are applied, and all other semantic fields are preserved. These are development cases, so later held-out validation cases must be different.

The [selection record](selection.json) pins the task definitions and baseline. Questions deliberately say "according to the answer" or "this answer"; the task is to locate a detail in the stimulus. The three cases are not a representative sample of the corpus, and the suggested scoring rules still need human piloting.

In a future study renderer, hold visual styling, controls, content, and interaction behavior constant across conditions while changing the declared heading semantics. The next check covers visual matching and heading navigation.
