# Three-minute demo: finding one router detail with NVDA

Record Task 8 twice as the facilitator. Show **Schedule B (original)** first and **Schedule A (edited)** second. The read-aloud lines are in block quotes. The stage directions leave time for NVDA to speak.

## Before you press Record

1. Open the [pilot runner](../work/stimulus-pilot-v1/outputs/participant-pilot-v1/index.html) in two fresh Chrome tabs on Windows. In each tab select **Task 8**. Choose **Schedule B** in the first tab and **Schedule A** in the second. Select **Continue** in each and stop on the ready screen. The single-task progress indicator will say “Task 1 of 1.” Label the two clips **Task 8, B, original** and **Task 8, A, edited**.
2. Open [Block Studio](../block-studio/index.html) in a separate tab and paste the Task 8 excerpt at the bottom of this script into the editor. Rehearse the one-line edit there. The pilot tabs already contain the approved full passages.
3. Enable NVDA in browse mode, open Speech Viewer beside the runner, and test both microphone and computer audio. Have [Table 2 of the report](<What the Structure Costs - Research Report.pdf#page=7>) ready, zoomed to the column headings and Home Wi-Fi row. Record a practice take. If it runs long, trim text entry and tab changes so the two key NVDA announcements play at normal speed.

## Recording script

### 0:00–0:45 | Who the project is for

*Show the Wi-Fi answer and point to its fourth bold label, “Router limitations.”*

> Hi, I'm Hitansh Paliwal. My project, *What the Structure Costs*, is about people who use screen readers to read AI answers, including blind and low-vision readers.
>
> Suppose your Wi-Fi is slow. ChatGPT gives you seven possible causes, but you've already narrowed it down to the router. On screen, “Router limitations” stands out in bold. If you're listening, how do you get to that same spot? I wanted to see whether a small change in how the answer is displayed could let readers choose which explanation to hear.

### 0:45–2:00 | The same answer in two versions

*Open Task 8 under **Schedule B (original)**. From the question, press the top-row **2** to reach the heading above the seven causes.*

> I built a tool to compare two versions of the same answer. Here's the original in NVDA, a screen reader for Windows. I'm looking for a software issue the answer mentions. I'll press three to jump to the next level-three heading.

*Press **3** once. Let NVDA finish saying “No next heading at level 3.”*

> I can read down from here. The seven bold labels just aren't places this shortcut can take me.

*In Block Studio, show the first block of the prepared excerpt. Change `"type":"paragraph"` to `"type":"heading","level":3`.*

> Here's “Router limitations” in Block Studio. It's stored as bold text in a paragraph. I'm making it a heading. In the study I did this for all seven cause labels. The wording, order, and appearance stayed the same.

*Switch to **Schedule A (edited)** and start Task 8. Press **2**, then **3** four times. Let each label play. After “Router limitations,” press **Down Arrow** until NVDA reads “outdated firmware.”*

> There it is. Outdated firmware. I could skip the first three explanations and read the one I came for.

### 2:00–3:00 | What the pilot tells us

*Enter **outdated firmware** and submit. Show the effort rating and scored export, then the Home Wi-Fi row in Table 2 on page 7.*

> Submitting stops the timer. The reader rates the effort, and the facilitator checks the answer against a written key.
>
> Four volunteers who regularly use NVDA each tried twelve questions. On this Wi-Fi task, two saw the original and two saw the edit. All four answered correctly. Median time was about 110 seconds on the original and 68 on the edit. The simulator estimated four fewer navigation steps.
>
> Across the twelve tasks, each reader had a lower median time with the edited answers. It's a small pilot, but it gives teams building chat interfaces something specific to test. When a label introduces its own explanation, making it a heading gives someone using a screen reader the choice to jump there.

## Block Studio excerpt for the recording

These are the two consecutive original blocks from Task 8. Paste the array as written. Only edit the first block during the demo.

```json
[
  {"type":"paragraph","segments":[{"type":"strong","text":"4. Router limitations"}]},
  {"type":"paragraph","segments":[{"type":"text","text":"Older routers, overloaded hardware, outdated firmware, or poorly configured mesh systems can introduce delays and instability."}]}
]
```

**Rehearsal evidence.** The original transcript contains the failed level-three jump, and the edited transcript contains the fourth heading followed by the target sentence. Task timing includes answering. The two versions were read by different volunteers. [Original speech](../work/stimulus-pilot-v1/outputs/participant-pilot-v1/pilot-B-1.txt#L1428) · [Edited speech](../work/stimulus-pilot-v1/outputs/participant-pilot-v1/pilot-A-2.txt#L739) · [Model output](../work/stimulus-pilot-v1/outputs/participant-pilot-v1/modeled-deltas.json)
