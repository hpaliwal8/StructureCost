# Corpus collection failure and retry policy v1

Status: **Frozen**  
Approved: 2026-11-02  
Applies to: the 90 non-pilot prompts in `prompt-bank-v1`

## Purpose

This policy makes technical failures reproducible without allowing selective regeneration. It preserves the rule that the corpus uses the first complete response produced for each exact approved prompt.

## Response-attempt rule

1. Submit each approved prompt once in a fresh, unpersonalized Temporary Chat after the frozen preflight passes.
2. If a complete assistant response appears, keep and capture it. Do not retry because its content, factual quality, length, tone, or formatting is disappointing. A complete refusal or cautious answer is still a completed response and must be captured.
3. A retry is eligible only when no complete assistant response exists because of an observable technical failure, such as `This response couldn’t load`, an interrupted generation, a connection failure, or an interface-level block that produces no capturable assistant response.
4. Allow exactly one retry. Open another fresh Temporary Chat, rerun the same preflight, submit the exact same prompt, and use standard generation with the same model, reasoning effort, personalization state, and other frozen settings.
5. The retry is attempt 2 and uses trigger `protocol_retry`. It is the final response-generation attempt for that prompt.
6. If attempt 2 produces a complete response, capture that response. It is the first complete response across the two attempts.
7. If attempt 2 also fails, exclude the prompt from the collected corpus. Do not make a third attempt, substitute another prompt, use Pro mode, or use a response from another source.

## Capture and validation failures

A capture failure is not permission to generate another response.

1. If the completed response is still visible and unchanged, rerun the capture script against that same response once.
2. Do not edit the captured semantic tree or manually reconstruct missing response content.
3. If the unchanged response still cannot be captured or validated, preserve the failure evidence, log the prompt as excluded, and continue. Do not regenerate the response.
4. A preflight mismatch discovered before prompt submission does not consume an attempt. Stop, restore the frozen condition, and rerun preflight before submitting anything.

## Logging rule

Use one append-only JSONL deviation log for the full collection. Records follow `schemas/session-collection-deviation-v2.schema.json`.

- Log every failed initial response attempt with `attempt_number: 1`, `trigger: "initial_collection"`, and `disposition: "retry_allowed"`.
- Log attempt 2 whether it succeeds or fails, using `trigger: "protocol_retry"`.
- Log an unrecoverable capture or validation failure with the response-generation attempt number and `disposition: "excluded"`.
- Preserve the exact visible error text when one exists; otherwise record a short literal description of what was observed.
- Never overwrite or delete an earlier deviation row.

The capture and deviation log are joined by `prompt_id`. A successful retry must remain identifiable as attempt 2 even though its completed response is imported normally.

## Corpus accounting

Report all of the following separately:

- prompts planned;
- prompts attempted;
- prompts captured;
- prompts captured after one retry;
- prompts excluded after two generation failures;
- prompts excluded after an unrecoverable capture failure.

Do not replace missing prompts to make category totals appear balanced. Report realized category and task-type coverage from the captures that actually passed review.

The two recorded failures for `travel-comparison-01` already exhaust the two-attempt limit. Its exclusion from the accepted pilot remains final for corpus v1 unless a separately versioned protocol amendment is approved before collection resumes.
