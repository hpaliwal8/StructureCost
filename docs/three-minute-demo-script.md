# Three-minute demo: finding one router detail with NVDA

Record Task 8 twice as the facilitator. Show **Schedule B (original)** first and **Schedule A (edited)** second. The read-aloud lines are in block quotes. The stage directions leave time for NVDA to speak.

## Before you press Record

1. Open the [pilot runner](../work/stimulus-pilot-v1/outputs/participant-pilot-v1/index.html) in two fresh Chrome tabs on Windows. In each tab select **Task 8**. Choose **Schedule B** in the first tab and **Schedule A** in the second. Select **Continue** in each and stop on the ready screen. The single-task progress indicator will say “Task 1 of 1.” Label the two clips **Task 8, B, original** and **Task 8, A, edited**.
2. Open [Block Studio](../block-studio/index.html) in a separate tab and paste the Task 8 excerpt at the bottom of this script into the editor. Rehearse the one-line edit there. The pilot tabs already contain the approved full passages.
3. Enable NVDA in browse mode, open Speech Viewer beside the runner, and test both microphone and computer audio. Have [Table 2 of the report](<What the Structure Costs - Research Report.pdf#page=7>) ready, zoomed to the column headings and Home Wi-Fi row. Record a practice take. If it runs long, trim text entry and tab changes so the two key NVDA announcements play at normal speed.

## Recording script

### 0:00–0:20 — Give the viewer a task

**On screen** — Show the Schedule B ready screen. Select **Start task** and leave the question visible.

> My Wi-Fi speed test looks fine, but pages still feel slow. ChatGPT gave me seven possible causes. I’m looking for the software issue it mentions under routers. Here’s what that search sounds like with NVDA.

### 0:20–0:50 — Try the shortcut on the original

**On screen** — From the question, press the top-row **2** to reach “7 common reasons Wi-Fi feels slow.” Say the first line below, then press **3** once. Keep quiet while NVDA announces “No next heading at level 3.” Press **Down Arrow** to hear the first cause.

> I’m at the list of causes. The names are bold on screen. I’ll press three to move to the next level-three heading.

> I can read down from here. The shortcut just didn’t find any of those seven labels.

### 0:50–1:15 — Show the change in Block Studio

**On screen** — Show the excerpt. Point to the bold “4. Router limitations” in the preview. In the first JSON block, replace `"type":"paragraph"` with `"type":"heading","level":3`. Pause for the preview to update.

> Here’s how that label is stored. “Router limitations” is bold text inside a paragraph. I’m giving the label a heading level. The explanation below it stays exactly where it was. In the study, I applied that edit to all seven cause labels.

### 1:15–1:55 — Let the audience hear the edited route

**On screen** — Switch to the Schedule A ready screen and select **Start task**. From the question press **2**. Say the first line, then press and release **3** four times. Let the headings play. After “4. Router limitations, heading level 3,” press **Down Arrow** until NVDA reads “outdated firmware.” Wait for the sentence before speaking again.

> I’m back in the runner with the edited passage. Same question, same place in the answer. Listen to what that key does now.

> There’s the answer: outdated firmware. I heard the names of the first three causes and went straight to the explanation I needed.

### 1:55–2:25 — Follow the answer through the runner

**On screen** — Enter **outdated firmware** and select **Submit answer**. Enter the strategy you used and your own demo effort rating. Select **Save and continue → Open scoring → Full credit → Save score → Download session JSON**. Cut from the download to the fresh export and show `duration_ms`, `answer`, `effort`, and `score`. Save this recording’s export separately from the volunteer sessions.

> Submitting stops the timer. I record how I found the answer and how much effort it took. Then the facilitator checks my response against the answer key. Here’s the saved trial. It includes my answer and the time through submission.

### 2:25–3:00 — Show what happened in the pilot

**On screen** — Show **Table 2, Home Wi-Fi**. Point to **110.4**, **67.6**, and then **−4** as you discuss them. End on the router heading and its sentence.

> These are the pilot results. Two volunteers saw each version. All four answered correctly. Median time was 110.4 seconds on the original and 67.6 on the edit. That’s about 43 seconds apart.
>
> The simulator estimated four fewer steps. You heard what changed: I could hear the section names, choose “Router limitations,” and go straight to its explanation.

## Block Studio excerpt for the recording

These are the two consecutive original blocks from Task 8. Paste the array as written. Only edit the first block during the demo.

```json
[
  {"type":"paragraph","segments":[{"type":"strong","text":"4. Router limitations"}]},
  {"type":"paragraph","segments":[{"type":"text","text":"Older routers, overloaded hardware, outdated firmware, or poorly configured mesh systems can introduce delays and instability."}]}
]
```

**Rehearsal evidence.** The original transcript contains the failed level-three jump, and the edited transcript contains the fourth heading followed by the target sentence. Task timing includes answering. The two versions were read by different volunteers. [Original speech](../work/stimulus-pilot-v1/outputs/participant-pilot-v1/pilot-B-1.txt#L1428) · [Edited speech](../work/stimulus-pilot-v1/outputs/participant-pilot-v1/pilot-A-2.txt#L739) · [Model output](../work/stimulus-pilot-v1/outputs/participant-pilot-v1/modeled-deltas.json)
