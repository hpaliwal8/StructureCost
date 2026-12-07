# Three development stimuli

These cases were chosen for different lengths, domains, and structural profiles before comparing original/reformatted condition deltas. The original ChatGPT formatting is preserved. You will manually promote every bold peer label in one existing section to h3; the answer's label is not singled out as the only new heading.

| Case | Source words | Main structural features | Manual promotions |
| --- | ---: | --- | ---: |
| [Roasting vegetables](dev-01-roasting-space/README.md) | 341 | Headings, one list, a table, 8 controls | 4 |
| [Bluetooth headphone output](dev-02-headphones-mac/README.md) | 445 | Headings, 8 lists, a table, no controls | 4 |
| [Quieter rented bedroom](dev-03-bedroom-rug/README.md) | 656 | Headings, a table, 18 controls, numbered paragraph labels | 7 |

Each folder contains an untouched original, an identical manual-edit file, a task question, answer key, scoring rule, exact target, and editing instructions. None of the treatment files has been reformatted by the assistant. These are development cases, so later held-out validation cases must be different.

The [selection record](selection.json) pins the task definitions and baseline. Questions deliberately say "according to the answer" or "this answer"; the task is to locate a detail in the stimulus. The three cases are not a representative sample of the corpus, and the suggested scoring rules still need human piloting.

In a future study renderer, hold visual styling, controls, content, and interaction behavior constant across conditions while changing the declared heading semantics. Human review, NVDA checks, and participant procedures remain separate milestones.
