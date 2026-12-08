# Reading practice runner

For the twelve approved participant tasks, open the [pilot runner](../outputs/participant-pilot-v1/index.html) and use the [participant pilot guide](../stimuli/participant-pilot-v1/README.md). Build and browser-check that version with `--pilot`. The three-task practice workflow follows.

Open [the standalone runner](../outputs/study-runner/index.html) in a browser. The HTML file contains the three reviewed passages, the scoring rules, the renderer, and the application. Copy that single file to a Windows machine to use it there. For local HTTP access, run the following from the pilot workspace and open `http://127.0.0.1:4174/`.

```sh
python3 -m http.server 4174 --bind 127.0.0.1 --directory outputs/study-runner
```

## Run a practice session

1. Choose all three tasks or one task and select a schedule. Each session presents one version of each chosen passage. Schedule A presents roasting in its original form, Mac restructured, and bedroom original. Schedule B reverses each assignment. Task order is fixed for these development runs. Choose the same task in two separate sessions with opposite schedules for a controlled display or NVDA comparison.
2. Select **Start task**. Focus moves to the question above the passage. Answer the question or select **Couldn’t find it**. This ends the timer. The time includes reading the question and typing the answer.
3. Record the navigation strategy and rate effort from 1 to 5. A new task starts only when the reader activates **Start task** again.
4. After the last reflection, hand the device to the facilitator. **Open scoring** reveals the recorded responses, answer keys, and revision 2 rubrics. Score each response. The bedroom task has a separate category for both amounts with the open-ended qualifier omitted.
5. Choose **Download session JSON**. Save the file before starting another session. Progress and drafts use the current tab’s session storage. Reloading the same tab restores the last step, including elapsed time during a timed task. Closing the tab can clear that storage. If storage is unavailable, the runner displays a notice and keeps the session in memory.

## Reading an export

The [session schema](../schemas/practice-session.schema.json) describes the download. Each anonymous session records the reviewed dataset checksum, assignment schedule, condition per task, raw response, facilitator score, start and submission timestamps, elapsed milliseconds, reported strategy, and effort. The `development_practice` label identifies this dataset.

Events store milliseconds since the task started. Passage focus, clicks and control changes include a top-level semantic block path where available. Keyboard logging covers browser-delivered navigation keys outside text entry, including Tab, arrows, page keys and common browse keys. Reload and tab visibility events help interpret interrupted trials. Elapsed time continues through interruptions. A click or focus path identifies an event target. Virtual cursor position, speech, and commands consumed by a screen reader require observation on the NVDA machine. Record Speech Viewer output and commands during that check and associate them with the session ID and pair ID.

The app processes responses locally. The scoring interface opens only after all readings. The standalone file contains the answer keys and is intended for supervised practice. Captured checkboxes retain their starting state and can be operated. Captured action buttons retain their labels and keyboard focus behavior in this offline stimulus.

## Rebuild and verify

From the pilot workspace, run:

```sh
python3 study-runner/build.py
```

The builder reads the pinned [reviewed export](../outputs/development-pairs-v1-r2-reviewed/pairs.jsonl) and reuses the parent project's Block Studio renderer. The generated page has no runtime dependencies. The build checks the export checksum before replacing the HTML.

The optional browser check requires Python with Playwright and jsonschema, plus a Chromium browser. Run it with the path to the installed browser or omit the option to use Playwright's installed Chromium.

```sh
python3 study-runner/check_browser.py --chrome "/path/to/chrome"
```

The check runs both conditions for each pair at 1080 and 390 CSS pixels. It compares full-passage screenshots, text and geometry for every top-level block, and the exposed accessibility subtree with the planned heading changes accounted for. It also completes and scores a practice session, reloads the page during tasks, downloads the result, and validates it against the schema. Its responses are scripted software checks. Observed NVDA behavior and participant outcomes require separate sessions.
