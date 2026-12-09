# Participant pilot facilitator guide

Each reader uses NVDA on Windows to complete **12 information-finding tasks** on one schedule. The project owner accepted all 12 pairs on December 8, 2026. [Review worksheet and scoring rules](review.md)

## 1. Recruit and set up

- Aim for **four people who regularly browse the web with NVDA and can do so independently**. NVDA can be their primary or secondary screen reader. If you can run only two sessions, assign one reader to each schedule. Follow your study’s recruitment, consent, and data-handling procedures. [Project study prerequisites](../../../../README.md#build-sequence)
- Copy the standalone runner HTML to the Windows machine, start NVDA, and open the HTML in the browser. The file runs offline. Confirm that NVDA reads the setup page and that the browser can save a download. [Open or copy the pilot runner](../../outputs/participant-pilot-v1/index.html)
- Use participant codes such as `P01` in your notes. Record the code, assigned schedule, browser and NVDA versions, and any setup changes. Keep the notes and JSON exports in the study’s designated storage.

## 2. Assign a schedule

Assign readers in order **A, B, A, B**. Each reader gets the same 12 questions in the same order and encounters each passage once.

| Tasks | Schedule A (readers 1, 3, …) | Schedule B (readers 2, 4, …) |
| --- | --- | --- |
| Odd-numbered tasks (1, 3, 5, 7, 9, 11) | Original | Edited |
| Even-numbered tasks (2, 4, 6, 8, 10, 12) | Edited | Original |

Each schedule includes six passages of each version. For example, task 1 uses the original entryway passage on A and the edited entryway passage on B. The edited version gives designated bold section labels level-three heading semantics while retaining their text and appearance.

On the setup screen, select **All 12 tasks**, choose the assigned schedule, and select **Continue**. The ready-screen heading shows the schedule. Use **Change schedule** to correct it before starting task 1. The single-task selector is for facilitator spot checks.

## 3. Run the tasks

Keep the runner open in the same tab throughout the session.

Read these instructions to each participant before task 1.

> You’ll get one question at a time. Use NVDA the way you normally browse to find the answer in the passage. Select **Start task** to see the question and passage. When you find the detail, enter it and select **Submit answer**. If you can’t find it, select **Couldn’t find it**. After each task, tell us how you looked for the detail and rate how much effort it took.

1. Let the reader select **Start task** when ready. The timer runs from that action until **Submit answer** or **Couldn’t find it**, so elapsed time includes reading the question and entering the answer.
2. On the reflection screen, have the reader describe what they tried and choose an effort rating from **1 (Very little)** to **5 (Very high)**. They select **Save and continue**, then **Start task** when ready for the next question.
3. Let the reader choose their own navigation strategy. If they need help operating the runner, help with the controls and note the task number and assistance. Log interruptions or technical problems by task number because the timer keeps running during them. If a reader stops early, record the last task completed and any reason they choose to share. JSON download becomes available once all selected tasks are scored.
4. After task 12’s reflection, the **Reading complete** screen prompts the reader to hand the device back to the facilitator.

## 4. Score, download, and verify

1. Select **Open scoring**. For each response, apply the displayed answer key and scoring rule, choose **Full credit** or **No credit**, and select **Save score**. The runner shows **Couldn’t find it · no credit** for an explicit unsuccessful attempt.
2. At **Session complete**, select **Download session JSON**. Save `participant-pilot-schedule-<A-or-B>-<session-id>.json` in the designated study folder. Add the exported `session_id` to the facilitator notes so you can link task observations to the correct file.
3. Open the file and verify `mode` is `participant_pilot`, `schedule` matches the assignment, and `trials` contains 12 scored entries, six `original` and six `restructured`. Confirm the file is saved before selecting **New pilot session** or closing the tab. [Export schema](../../schemas/practice-session.schema.json)

## 5. Check what was recorded

| Record | Where to find it |
| --- | --- |
| Session ID, A/B schedule, stimulus checksum, and session timestamps | Downloaded JSON |
| Task ID and passage version, start and submission times, elapsed milliseconds, answer or “Couldn’t find it,” facilitator score, reported strategy, and effort rating | Each trial in the downloaded JSON |
| Selected navigation keys delivered to the page, passage focus and control interactions, tab visibility changes, and reloads | Each trial’s event log |
| Participant code, NVDA and browser versions, assistance, and interruptions | Facilitator notes linked by session ID and task number |
| NVDA speech, commands handled by NVDA, and where its reading cursor lands | Direct observation, if collected. Speech Viewer can provide the spoken text. |

For each completed session, report correct answers out of six, median elapsed time, and median effort for each condition. Include the reader’s reported navigation strategies. Describe any interrupted or assisted trials and how you handled them in the time summary. Report the number of readers who completed each schedule. Use event counts to describe activity delivered to the browser. Use direct observation for claims about NVDA commands.

## How the pairs were built

The 12 source responses cover 10 topics in the frozen 90-response amendment. Selection favored sections with at least two peer labels and a fact that can be scored from the text below one of them. This is a purposive pilot sample. The [pinned selection](selection.json) records the source IDs, section and peer indices, exact answer locations, questions, keys, and scoring rules. Its checksum was fixed before computing the modeled differences. Each original comes directly from the corpus. A deterministic edit gives every standalone bold peer label in the chosen section a level-three heading role. The same visual style applies in both versions.

Three other corpus records are reserved for a later simulator check: `home-comparison-01`, `cooking-preparation-01`, and `technology-preparation-01`. They appear in neither the runner nor the pair comparisons. All 15 records are distinct from the three prior development cases. The earlier Windows NVDA dry run covered the Mac headphones development task. Four volunteers completed the participant pilot. The separate simulator check on the three reserved cases remains open. [Four-reader pilot results](../../outputs/participant-pilot-v1/four-reader-assessment.md)

## Rebuild and inspect

Run from `work/stimulus-pilot-v1` in the SHA-256 checkout. The builder uses Python 3.9+ and the bundled Block Studio renderer.

```sh
python3 study-runner/build.py --pilot
```

The build verifies the frozen corpus and selection checksums, confirms every declared edit and checks for a single exact target in each condition. It also exports the [paired passages](../../outputs/participant-pilot-v1/pairs.jsonl), [per-task validation](../../outputs/participant-pilot-v1/validation.json), and [modeled differences](../../outputs/participant-pilot-v1/modeled-deltas.json). The simulator estimates how structure changes traversal under its configured policy. The runner records elapsed time, answers, effort, reported strategy, and page-delivered events. NVDA speech and commands consumed by NVDA require separate observation.

To repeat the optional browser checks, install Playwright and jsonschema in a Python environment, then run the commands below. Alternatively, supply an installed Chrome executable with `--chrome`.

```sh
python3 -m playwright install chromium
python3 study-runner/check_browser.py --pilot
```

The browser checks exercise each condition at 390 and 1080 CSS pixels, compare passage screenshots and accessibility trees, complete schedules A and B, and validate both downloaded sessions. Scripted responses are discarded.
