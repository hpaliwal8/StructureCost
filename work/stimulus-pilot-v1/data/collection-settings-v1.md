# ChatGPT Session Corpus Collection Settings v1

Status: **Frozen for the pilot**  
Prompt bank approved: 2026-10-24  
No API keys or paid API calls are permitted for this corpus.

## Goal

Collect the first displayed complete ChatGPT response to each approved prompt. Use a new Temporary Chat for every prompt. Keep personalization off so earlier conversations, memory, and custom instructions do not shape the answer.

The first 10 approved pilot prompts test the complete collection and audit procedure. Do not collect the remaining 90 until the pilot passes review.

## Why this method is acceptable

ChatGPT's full-response Copy button failed the multiline-code test. It joined two Python lines and omitted the language label. We will not use that button.

The rendered page still contained the correct semantic heading, nested list, link, table, code language, and code line breaks. The browser exposes this same rendered structure to assistive technology. The new method captures that semantic structure, stores it, and then creates canonical Markdown for the existing parser. The canonical Markdown is a derived representation; it is not described as the model's original Markdown source.

Disposable-test evidence is in [`session-capture-test-v1/report.md`](session-capture-test-v1/report.md). The earlier failed Copy-button evidence remains in [`capture-test-v1/report.md`](capture-test-v1/report.md).

## Frozen choices

The machine-readable settings are in [`session-collection-settings-v1.json`](session-collection-settings-v1.json).

| Setting | Value |
| --- | --- |
| Product | ChatGPT web |
| Surface | Chat |
| Model | GPT-6 |
| Reasoning effort | Medium |
| Generation mode | Standard first response; never Pro regeneration |
| Browser | Google Chrome 155.0.8059.85 |
| Operating system | macOS 26.5.2 (25F84) |
| Chat mode | Temporary Chat |
| Personalization | Unpersonalized |
| Conversation context | One new chat per prompt |
| Response rule | First displayed complete response |
| Capture source | Rendered assistant semantic DOM |
| Capture version | `chatgpt_session_semantic_dom_v1` |
| Timezone | America/New_York |

Model and reasoning effort are separate controls. `GPT-6` is the model; `Medium` is the reasoning effort. Before every prompt, the preflight check must confirm both values. The importer also requires each capture to declare `selected_model: "GPT-6"`, `reasoning_effort: "Medium"`, and `generation_mode: "standard"`. If any visible control changes during collection, stop and record the change instead of mixing conditions silently.

## Step-by-step pilot procedure

1. Open a new ChatGPT Temporary Chat.
2. Confirm the interface says the chat is unpersonalized.
3. Open the model picker, run `scripts/chatgpt_session_preflight.js`, and require it to report GPT-6, Medium, standard, Temporary Chat, and unpersonalized. Close the picker without changing it.
4. Paste exactly one prompt from `prompt-bank-pilot-v1.jsonl`. Do not add an introduction or formatting instruction.
5. Wait until the first response is fully displayed.
6. Do not edit the prompt, regenerate the response, or ask a follow-up.
7. Capture the final assistant response with `scripts/chatgpt_session_capture.js` through the shared browser session.
8. Save one capture JSON file named with the prompt ID under `data/raw/session-captures/pilot-v1/`.
9. Record the exact prompt, prompt ID, model, reasoning effort, generation mode, timestamp with timezone, and `response_status: "complete"` in the capture envelope.
10. Close that Temporary Chat and start a fresh one for the next prompt.
11. If a response fails to load, is interrupted, or is blocked, record the event in the deviation log. Do not silently use a regenerated response.
12. After all 10 captures exist, run the importer and then the corpus audit.

Pilot v1 completion amendment: on 2026-11-02, the project owner accepted the pilot with nine validated and reviewed captures after `travel-comparison-01` failed twice under the frozen condition. The original ten-prompt selection remains unchanged, both failures remain in the deviation log, and no replacement response is used. See [`pilot-v1-acceptance.md`](pilot-v1-acceptance.md).

The extractor file returns `response_semantic_dom`. A complete capture envelope follows [`../schemas/session-capture.schema.json`](../schemas/session-capture.schema.json):

```json
{
  "capture_version": "chatgpt-session-semantic-dom-v1",
  "prompt_id": "home-explanation-01",
  "prompt": "Exact approved prompt text",
  "collected_at": "2026-10-24T14:30:00-04:00",
  "surface": "Chat",
  "selected_model": "GPT-6",
  "reasoning_effort": "Medium",
  "generation_mode": "standard",
  "chat_mode": "temporary_chat",
  "personalization": "unpersonalized",
  "response_status": "complete",
  "response_semantic_dom": {
    "version": "chatgpt-session-semantic-dom-v1",
    "blocks": []
  }
}
```

## Import and audit

The importer makes no network request and reads no API key:

```bash
PYTHONPATH=src python3 -m structure_costs.session_capture_cli \
  data/raw/session-captures/pilot-v1/*.json \
  --prompt-bank data/prompt-bank-pilot-v1.jsonl \
  --settings data/session-collection-settings-v1.json \
  --output data/raw/corpus-pilot-v1.jsonl

PYTHONPATH=src python3 -m structure_costs.corpus_cli \
  data/raw/corpus-pilot-v1.jsonl \
  --output-dir outputs/corpus-pilot-v1
```

The importer refuses draft settings, unapproved or changed prompts, duplicate captures, invalid structures, and output overwrites unless `--force` is explicitly used for a reviewed rebuild. It stores and hashes both the semantic capture and the derived Markdown. Every capture begins with `human_review.status: "pending"`.

## Human review after capture

For every pilot row:

1. Compare the visible response with `response_semantic_dom`.
2. Compare the semantic capture with the derived `response_markdown`.
3. Confirm headings, list depth, table cells, links, and code lines.
4. Check the prompt and response for personal data.
5. Edit the capture's top-level `human_review` object. Set `status` to `approved` only when all required review fields pass.
6. Reimport with `--force`, then run the corpus audit with `--force` and resolve every error or warning.

An approved review has this shape:

```json
{
  "status": "approved",
  "reviewer": "Hitansh Paliwal",
  "reviewed_at": "2026-11-02T12:00:00-05:00",
  "personal_data": "none",
  "capture_accuracy": "pass",
  "interactive_elements": "not_applicable",
  "notes": null
}
```

Use `interactive_elements: "pass"` instead of `"not_applicable"` when the response contains controls.

For `corpus-pilot-v1`, the dated acceptance amendment permits the pilot gate to pass with nine captures. Their hashes match, privacy and capture reviews are approved, and the automated audit passes. The general failure rule is frozen in [`failure-retry-policy-v1.md`](failure-retry-policy-v1.md): one eligible technical retry, no third attempt, no replacement, and no content-based regeneration.

These machine-readable settings remain scoped to `corpus-pilot-v1`. The separate main-batch setup is documented in [`main-v1-collection.md`](main-v1-collection.md). Its settings must pass a live preflight and change from `draft` to `frozen` before the first of the remaining 90 prompts is submitted. Do not append main captures to the pilot corpus.

## Research boundary

This method preserves the rendered response structure used by the browser. It does not prove what NVDA announces, how users navigate, or how difficult an answer is. Those claims require the later screen-reader validation and participant study.

## Freeze record

- Prompt bank: `prompt-bank-v1`
- Pilot bank: `prompt-bank-pilot-v1`
- Prompt approval gate: passed 2026-10-24
- Full-response Copy method: excluded 2026-10-24
- Semantic DOM disposable capture test: passed for tested structures 2026-10-24
- Model picker verified live: GPT-6 selected, Medium effort, 2026-10-24
- Session settings status: frozen
- Pilot collection: accepted with 9 captured responses on 2026-11-02; 1 prompt failed twice and remains documented
- Failure and retry policy: frozen 2026-11-02
