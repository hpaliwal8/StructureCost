# Four-reader NVDA pilot assessment

Four distinct volunteers completed the 12-task pilot, two on each schedule. All four had a lower median time to finish a task and a lower median effort rating on passages where existing bold labels became level-three headings. Accuracy was 23/24 in each condition. All 48 attempts are included.

## Results by reader

| Session | Original correct | Edited correct | Original median time | Edited median time | Original median effort | Edited median effort |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A-1 | 6/6 | 6/6 | 117.2 s | 78.2 s | 4 | 3 |
| B-1 | 6/6 | 6/6 | 83.4 s | 55.0 s | 4 | 2 |
| A-2 | 5/6 | 6/6 | 112.9 s | 47.7 s | 4 | 3 |
| B-2 | 6/6 | 5/6 | 115.9 s | 62.2 s | 4 | 3 |

Each reader encountered each question once. Schedule A used the original passage on odd tasks and the edited passage on even tasks. Schedule B reversed those assignments. Passage wording and visual appearance were held constant. Time runs from starting a task through submitting an answer or choosing “Couldn’t find it” and includes answer entry. Effort ranges from 1 (very little) to 5 (very high). [Protocol and schedule assignments](../../stimuli/participant-pilot-v1/README.md)

Comparing the two original times with the two edited times for each question, the edited median was lower on **11 of 12 questions**. Desk stretch showed the largest difference (213.2 s original, 61.8 s edited). Windowsill herbs went the other way (88.7 s original, 99.3 s edited). Each item comparison involves different readers in the two conditions. Four volunteers and 12 selected passages support a descriptive pilot finding. They leave the size of any benefit for other readers and passages uncertain.

## What happened in the two new sessions

**A-2, used monitor, original.** The reader answered “seller reputation” after 99.4 s and rated effort 3. The question asks for a display defect and the key accepts burn-in or an equivalent. Speech Viewer shows NVDA announcing “Five things to check before buying refurbished,” reporting no next level-three heading, and reading a list ending in seller reputation. The reader found a genuine buying consideration in another section. The recorded incorrect score is appropriate. On the original desk-stretch passage, the same reader reported working “description by description” and took 194.0 s. [A-2 transcript, monitor](pilot-A-2.txt#L850) · [A-2 answers and strategies](pilot-A-2.json)

**B-2, work chat, edited.** After 130.1 s the reader selected “Couldn’t find it” and rated effort 5. NVDA announced “Use chat when” as a level-three heading and read the exact target question, “Can you confirm whether the report is ready for review?” The reader described the study question as “framed weird.” This is a valid unsuccessful attempt. For a future run, pretest whether readers understand what this question asks them to report. On the edited monitor task, B-2 correctly identified burn-in and described using subheadings to scan the page. [B-2 transcript, work chat](pilot-B-2.txt#L528) · [B-2 transcript, monitor](pilot-B-2.txt#L818) · [B-2 answers and strategies](pilot-B-2.json)

I checked all 24 new scores against the approved rules. Two full-credit responses included extra detail. A-2 named outdated firmware and also mentioned mesh configuration. B-2 named rent or mortgage and also mentioned insurance. Both supply the required answer, and the rules accept it. No score changes are warranted. [Approved scoring rules](../../stimuli/participant-pilot-v1/review.md)

## Recording and timing checks

- All four JSON exports passed schema validation and have distinct session IDs. Each matches the approved stimulus checksum, task order, and six assignments per condition. All trials contain a strategy and effort rating. Each event sequence begins at task start and ends at submission with the recorded outcome and duration. Start-to-submission timestamps agree with elapsed time to within 1 ms. Both new speech transcripts contain all 12 questions in order and reach “Reading complete.” [Session schema](../../schemas/practice-session.schema.json) · [A-2 transcript](pilot-A-2.txt#L1273) · [B-2 transcript](pilot-B-2.txt#L1307)
- A-2’s attempts totaled **17 min 30 s**. There were **22 min 29 s** between session creation and the first task start, outside the task timers. B-2’s attempts totaled **18 min 04 s**. Its first task started 17 s after setup.
- During B-2’s desk-stretch attempt (task 5), NVDA announced another application window and then the pilot again. During the monitor attempt (task 9), it announced a Teams window-list entry before returning to the passage. The speech log provides no duration for either diversion. Both times are retained as recorded. As a sensitivity check, omitting those two attempts changes B-2’s edited median from 62.2 s to 61.3 s, still below the original median of 115.9 s. [Task 5 speech](pilot-B-2.txt#L361) · [Task 9 speech](pilot-B-2.txt#L828)
- A-2 and B-2 logged 13 and 12 page-delivered key events respectively, with no reload or visibility event in either new session. NVDA can consume commands before they reach the page. Speech Viewer shows what was announced but does not give a time for each command, so these files cannot establish total keystrokes or time to first hearing the answer.

[Earlier A-1 assessment](pilot-A-1-assessment.md) · [Earlier B-1 assessment](pilot-B-1-assessment.md) · [A-1 export](pilot-A-1.json) · [B-1 export](pilot-B-1.json)
