# Twelve pilot reading tasks

Open the [offline runner](../../outputs/participant-pilot-v1/index.html) in a browser. Choose one task or **All 12 tasks**, select the assigned schedule, and press **Continue**. Each task starts the timer when the reader selects **Start task**. After the readings, the facilitator scores responses and downloads the session JSON. The same HTML file works on Windows and macOS without installation.

## Which schedule do I assign?

Assign **A to reader 1, B to reader 2**, then continue alternating. Each reader completes one schedule. Both use the same 12 questions in the same order. The schedule determines which version of each passage the reader gets.

| Task numbers | Schedule A | Schedule B |
| --- | --- | --- |
| 1, 3, 5, 7, 9, 11 | Original | Edited |
| 2, 4, 6, 8, 10, 12 | Edited | Original |

For example, reader 1 gets the **original entryway passage** for task 1 and the **edited weekday pasta passage** for task 2. Reader 2 gets the edited entryway passage and the original weekday pasta passage. Each full session contains six originals and six edits. In an edited passage, the designated bold labels become level-three headings with the same text and appearance.

## Run the first participant session

The project owner accepted all 12 task pairs on December 8, 2026. The [worksheet](review.md) records the decisions and scoring rules.

1. Confirm with the study lead that recruitment, consent, and storage of session data are in place under the [project protocol](../../../../README.md#build-sequence).
2. On the Windows NVDA machine, open the offline runner. For the first reader, select **All 12 tasks** and **Schedule A**. Check the schedule announced in the ready-screen heading. Use **Change schedule** to correct it before starting task 1. Let the reader navigate and answer independently.
3. After the last task, use the facilitator scoring screen, download `participant-pilot-schedule-<A-or-B>-<session-id>.json`, and save it to the study’s designated data location. Check the file for mode `participant_pilot`, the assigned `schedule` letter, and 12 scored trials. Keep any notes about confusing questions or navigation problems with the session ID.
4. Assign **Schedule B** to the next reader and continue alternating. Give each reader one schedule.

The single-task selector is for facilitator spot checks. It uses the displayed task number to determine the version, even when the selected task is the only one in the session.

## How the pairs were built

The 12 source responses cover 10 topics in the frozen 90-response amendment. Selection favored sections with at least two peer labels and a fact that can be scored from the text below one of them. This is a purposive pilot sample. The [pinned selection](selection.json) records the source IDs, section and peer indices, exact answer locations, questions, keys, and scoring rules. Its checksum was fixed before computing the modeled differences. Each original comes directly from the corpus. A deterministic edit gives every standalone bold peer label in the chosen section a level-three heading role. The same visual style applies in both versions.

Three other corpus records are reserved for a later simulator check: `home-comparison-01`, `cooking-preparation-01`, and `technology-preparation-01`. They appear in neither the runner nor the pair comparisons. All 15 records are distinct from the three prior development cases. The earlier Windows NVDA dry run covered the Mac headphones development task. NVDA validation for this set and human pilot outcomes remain open.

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
