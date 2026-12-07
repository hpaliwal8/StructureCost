# Pilot v1 collection report

Collection date: 2026-10-24  
Collection condition: ChatGPT web Chat surface, GPT-6, Medium reasoning, standard generation, fresh unpersonalized temporary chat  
Prompt bank: `prompt-bank-pilot-v1`  
Corpus version: `corpus-pilot-v1`

Acceptance status: **Accepted as a nine-response technical pilot on 2026-11-02.** See [`../pilot-v1-acceptance.md`](../pilot-v1-acceptance.md).

## Outcome

- 10 approved pilot prompts were attempted in the fixed prompt-bank order.
- 9 first complete responses were captured and imported.
- `travel-comparison-01` displayed `This response couldn’t load` during generation.
- The project owner explicitly requested one retry of the exact prompt. Attempt 2 used the same frozen collection condition and displayed the same failure message.
- No regeneration, further retry, or replacement prompt was used.
- Both failed attempts are recorded in `collection-deviations-pilot-v1.jsonl`.

## Validation and audit

- All 9 saved captures passed strict session-capture validation.
- All 9 records were imported in prompt-bank order with matching frozen settings.
- All semantic-capture and derived-response hashes matched.
- All 9 records were analyzed; none produced an integration error.
- All 9 local `human_review` records were approved by Hitansh Paliwal on 2026-11-02.
- After extending the parser and rebuilding on 2026-11-02, all 9 records pass the automated audit; there are no warnings or errors.
- The parser found 47 interactive controls across 4 responses and 1 block quote in 1 response.
- Control labels are now modeled as content/navigation targets, with synthetic role, state, and value announcements. The quote has synthetic entry and exit announcements.

Interactive controls preserved in the semantic captures include buttons, checkboxes, radio buttons, and a slider. These additions improve structural coverage, but the announcements and navigation metrics remain generic synthetic estimates. They have not been validated against NVDA and must not be reported as observed screen-reader behavior.

## Decision gate

The project owner formally accepted the nine successful captures as the completed technical pilot on 2026-11-02. This amends the original ten-capture completion requirement for `corpus-pilot-v1` only. `travel-comparison-01` remains a documented failure and is not replaced in the pilot.

The technical pilot gate is complete. The remaining 90 non-pilot prompts must follow the frozen [`../failure-retry-policy-v1.md`](../failure-retry-policy-v1.md).

Completed:

1. Human privacy and capture-accuracy review for all 9 captured rows.
2. Human review of the 4 interactive-control responses and the block quote.
3. Reimport and audit after approval; all hashes match and no integrity errors remain.
4. Extend the parser and generic simulator for the captured control roles and block-quote form; all 9 rows now pass the automated audit.
5. Formally accept the pilot with nine captured responses while preserving both failed travel/comparison attempts.
6. Freeze the general failure and retry rule: one eligible technical retry, no third attempt, no replacement prompt, and no content-based regeneration.

The realized pilot is not fully balanced: the captured sample lacks the travel/transportation domain and comparison task type. This limitation must be reported anywhere pilot coverage is described.

The separate `corpus-main-v1` settings, 90-prompt bank, capture directory, and output paths were created on 2026-11-03. The settings remain `draft` until a live model-picker preflight confirms GPT-6, Medium reasoning, standard generation, Temporary Chat, and unpersonalized state. Do not reuse the pilot corpus version for the remaining prompts.

The generated audit artifacts are under `outputs/corpus-pilot-v1/`.
