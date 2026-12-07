# Corpus collection and audit protocol

This protocol separates response capture, parser auditing, and later screen-reader validation. It uses the existing ChatGPT web session and requires no API key.

## Sampling frame

The v1 bank contains 100 approved prompts across ten everyday domains and ten task types. The pilot bank contains ten balanced prompts in a fixed order. Define and approve prompts before viewing their formal responses. The realized v1 pilot was accepted with nine captured responses after the travel/comparison prompt failed twice; it must not be described as balanced realized coverage. The decision and limitations are recorded in [`../data/pilot-v1-acceptance.md`](../data/pilot-v1-acceptance.md).

Use a new Temporary Chat for every prompt. Confirm that the interface is unpersonalized. Submit only the approved prompt text and use the first displayed complete response. Do not selectively regenerate answers. Record failures and interface changes as deviations.

The frozen [`failure-retry-policy-v1`](../data/failure-retry-policy-v1.md) permits one retry only when an observable technical failure produces no complete response. Attempt 2 uses a new Temporary Chat, the exact prompt, and the same frozen condition. A second failure excludes the prompt: there is no third attempt or replacement. Completed responses, including refusals or low-quality answers, are never retried based on content. Capture failures are retried only against the same unchanged rendered response.

The remaining 90 prompts are materialized in [`prompt-bank-main-v1.jsonl`](../data/prompt-bank-main-v1.jsonl) and use the separate paths in [`main-v1-collection.md`](../data/main-v1-collection.md). Keep `corpus-main-v1` separate from the accepted pilot batch so browser-version and settings provenance are not overwritten.

## Capture procedure

1. Confirm that [`../data/session-collection-settings-v1.json`](../data/session-collection-settings-v1.json) is frozen.
2. Open a fresh Temporary Chat and confirm it is unpersonalized.
3. Open the model picker and run [`../scripts/chatgpt_session_preflight.js`](../scripts/chatgpt_session_preflight.js). It must confirm Chat, GPT-6, Medium reasoning effort, standard generation, Temporary Chat, and unpersonalized. Close the picker without changing it.
4. Submit one exact approved prompt with no added instructions.
5. Wait for the first response to finish.
6. Run [`../scripts/chatgpt_session_capture.js`](../scripts/chatgpt_session_capture.js) against the last assistant response.
7. Save its semantic block tree with the prompt ID, exact prompt, timestamp, model, effort, generation mode, and complete status.
8. Close the chat before the next prompt.
9. Import the capture files with `structure_costs.session_capture_cli`.
10. Review every prompt and response for personal data before marking that review complete.

Do not use ChatGPT's full-response Copy control. Its tested code-block output was not faithful. Do not hand-repair captured responses.

## What is authoritative

`response_semantic_dom` is the authoritative rendered-response capture. It records headings, paragraphs, lists, tables, code blocks, links, and supported inline emphasis. `response_markdown` is generated deterministically from that structure for the existing parser.

Both are hashed. A changed semantic capture fails the corpus integrity gate, and a changed Markdown derivative fails its separate hash gate.

From synthetic traversal version `0.3.0`, captured responses are analyzed directly from their semantic blocks. The Markdown derivative must match the capture exactly and supplies source-line coordinates. Markdown-only inputs retain the subset parser. This prevents numbered paragraph text from acquiring list semantics during a second parse. The [main amendment acceptance record](../data/main-v1-amendment-1-acceptance.md) documents the technical freeze and the limits of its automated checks.

## Provenance values

- `corpus_version`: immutable release label, such as `corpus-pilot-v1`
- `source`: `chatgpt_web_session`
- `model_label`: `GPT-6`, copied from `selected_model` for the common corpus schema
- `reasoning_effort`: `Medium`
- `generation_mode`: `standard`; Pro regenerations are excluded
- `collected_at`: ISO 8601 timestamp with timezone offset
- `prompt_category`: approved prompt-bank domain
- `conversation_context`: `fresh_temporary_unpersonalized_chat`
- `response_selection`: `first_complete_response`
- `capture_method`: `chatgpt_session_semantic_dom_v1`
- `contains_personal_data`: `false`; exclude a record if review finds personal data
- `human_review`: editable local approval state with reviewer, timestamp, privacy, capture-accuracy, interactive-element, and notes fields
- `response_sha256`: SHA-256 of derived `response_markdown`
- `response_semantic_dom_sha256`: SHA-256 of canonical JSON for the preserved semantic capture

## Automated integration

Run:

```bash
PYTHONPATH=src python3 -m structure_costs.corpus_cli \
  data/raw/corpus-pilot-v1.jsonl \
  --output-dir outputs/corpus-pilot-v1
```

Interpret the results as follows:

- `pass`: automated provenance and supported-syntax checks passed; routine human sampling is still required
- `review_required`: analysis exists, but at least one warning needs human review
- `error`: integrity or reliability failed and the row was not analyzed

Generated audit artifacts are rerunnable. Keep human review decisions in a separate versioned file so rerunning the command cannot erase them.

## Manual parser audit

Review every warning and error. Also choose about 25 to 30 clean records across categories and structures. Include all rare headings, nested lists, tables, code blocks, links, and bold labels.

For each selected record, compare the visible response, semantic capture, derived Markdown, and generated tree. Check block kinds, source spans, heading levels, list depth, table dimensions, code language and line boundaries, link text and destination, and target resolution.

When feasible, have a second reviewer independently annotate at least 20 percent of the detailed sample. Report disagreements and every exclusion or parser change.

## Research boundary

This audit validates corpus provenance and structural extraction. It does not validate simulated speech, keyboard navigation, usability, or NVDA behavior. Later NVDA validation must document the browser, NVDA version, settings, commands, and Speech Viewer trace separately.
