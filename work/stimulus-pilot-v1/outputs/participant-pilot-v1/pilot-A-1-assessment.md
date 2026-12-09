# Participant 1 · Schedule A

The reader answered all 12 questions correctly. Each recorded answer satisfies its approved scoring rule. The edited passages had a lower median completion time and effort rating for this reader. Schedule A assigns different tasks to the two versions, so task difficulty and passage structure could both contribute to the difference.

| Measure | Original (odd tasks) | Edited (even tasks) |
| --- | ---: | ---: |
| Full-credit answers | 6 of 6 | 6 of 6 |
| Median time from start to submission | 117.2 s | 78.2 s |
| Median reported effort (1–5) | 4 | 3 |

All 12 trials are included. Timing covers reading the question, finding the detail, and entering the answer. Timed tasks totaled 21 min 47 s. The session spanned 33 min 1 s from setup to the final facilitator score. On task 3 (city trip), Speech Viewer briefly appears between two readings of the question before the reader uses browser search. The transcript has no timestamps to quantify that interval.

## How the reader found answers

- **Weekday pasta, edited (39.0 s, effort 2).** The reader described finding Thursday’s recipe and reading its ingredients. Speech Viewer shows Thursday announced as a level-three heading, followed by the ingredient list containing Parmesan (lines 166–174).
- **Desk stretch, original (232.3 s, effort 4).** This was the longest task. The reader reported trying subheadings and then using arrow keys to move through exercises. The transcript shows repeated “No next heading at level 3” announcements before the target exercise (lines 749–778).
- **Game day, edited (79.2 s, effort 4).** The reader initially expected the meal advice under “On game day.” Speech Viewer shows a return to “Before game day,” followed by the level-three “Eat and hydrate” label and the answer (lines 2499–2518). This illustrates how a useful subheading can still take effort to find when the reader starts in a different section.

## Recording checks

The session export passed schema validation. Its dataset checksum matches the approved pairs, and its 12 unique task IDs, order, and conditions match Schedule A. Every trial has a strategy, effort rating, score, and ordered start/submit events. Each final event agrees with the saved outcome and duration. Submission time minus start time agrees with the elapsed timer to within 1 ms on every task.

The speech transcript contains all 12 questions in order and reaches the start of scoring. The JSON contains the final scores. The page logged 15 navigation key events and one click, including two Ctrl+F events on the city-trip task. NVDA can consume commands before they reach the browser, and the transcript records speech without per-command timestamps. Total NVDA keystrokes and time to first encounter the target cannot be recovered from these files.

Use the next independent reader on Schedule B to observe the opposite version of each task. Keep each reader’s results identifiable by schedule when summarizing the pilot.

[Session export](pilot-A-1.json) · [Speech transcript](pilot-A-1.txt) · [Approved scoring rules](../../stimuli/participant-pilot-v1/review.md) · [Session schema](../../schemas/practice-session.schema.json)
