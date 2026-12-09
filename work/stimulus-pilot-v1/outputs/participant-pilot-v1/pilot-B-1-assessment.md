# Schedule B assessment and two-reader pilot results

The facilitator confirmed that a different reader completed each schedule. The Schedule B reader answered all 12 questions correctly. All 12 answers meet the approved scoring rules, including the home Wi-Fi answer, which identifies outdated firmware. All trials can be included in the descriptive pilot results.

| Reader and schedule | Original correct | Edited correct | Median time, original | Median time, edited | Median effort, original | Median effort, edited |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 6/6 | 6/6 | 117.2 s | 78.2 s | 4 | 3 |
| B | 6/6 | 6/6 | 83.4 s | 55.0 s | 4 | 2 |

Each reader saw six passages in each condition. The edited versions promoted existing labels to level-three headings. Schedule B assigned the edited version to odd-numbered tasks and the original to even-numbered tasks. Schedule A reversed those assignments. Time runs from task start to answer submission and includes reading the question and entering the answer. Readers rated effort from 1 (very little) to 5 (very high).

## What the recordings show

- **Desk stretch.** On the edited passage, B finished in 54.3 s and rated effort 2. NVDA announced four exercises as level-three headings, then read the instruction to clasp the hands behind the back. B reported recognizing the exercise name in its heading. On the original, A heard repeated “No next heading at level 3,” reported moving through the exercises with arrow keys, and finished in 232.3 s with effort 4. [B transcript, lines 852–863](pilot-B-1.txt#L852) · [A assessment](pilot-A-1-assessment.md)
- **Home Wi-Fi.** On the original passage, B heard “No next heading at level 3,” followed by three possible causes before “Router limitations” and the sentence containing “outdated firmware.” B answered correctly in 102.0 s and gave this task the session’s highest effort rating, 5. [B transcript, lines 1428–1442](pilot-B-1.txt#L1428)
- **Entryway.** B described choosing a plausible section, backtracking, and finding the answer under a less expected heading. B took 98.7 s on the edited version and rated effort 4. A took 84.9 s on the original and rated effort 3. This was one of four questions where the reader with the original passage finished sooner. [B strategy and timing](pilot-B-1.json) · [A timing](pilot-A-1.json)

Across schedules, both readers had lower median completion time and lower median reported effort on the edited passages. Matching by question, the edited version had the shorter time on 8 of 12 questions. Accuracy was 24/24 across the two readers. Each question has one observation per version, from different people. These results support further testing. The sample is too small to estimate how much time the heading change would save other readers.

## Schedule B recording checks

- The export passed session-schema validation. Its dataset checksum matches the approved pairs. All 12 unique task IDs appear in the expected order and condition. Every trial has an answer, facilitator score, strategy, effort rating, and start and submit events. Each recorded duration agrees with the start and submission timestamps to within 1 ms.
- The timed trials totaled **15 min 08 s**. The full session spanned **1 h 01 min 26 s**, including **38 min 06 s before the first task started**. The files do not establish the reason for this interval. It falls outside every task timer, so it requires no adjustment to the trial data.
- The NVDA speech transcript contains all 12 questions in order and reaches “Reading complete.” The JSON contains the facilitator scores. The page received 11 keyboard events. NVDA can handle commands before they reach the page, and Speech Viewer has no per-command timestamps. The recordings support checking what NVDA announced and measuring time to submission. They cannot establish total NVDA keystrokes or the exact time a reader first heard a target.

[Schedule B export](pilot-B-1.json) · [Schedule B speech transcript](pilot-B-1.txt) · [Approved scoring rules](../../stimuli/participant-pilot-v1/review.md) · [Session schema](../../schemas/practice-session.schema.json)
