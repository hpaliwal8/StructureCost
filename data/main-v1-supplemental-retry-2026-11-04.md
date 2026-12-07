# Supplemental retries after main v1

Status: **Complete — two supplemental responses captured**  
Started: 2026-11-04T22:34:14-05:00
Completed: 2026-11-04T22:36:28-05:00

## Boundary

The frozen `corpus-main-v1` collection remains complete with 88 captures and two exclusions. Its raw captures, imported corpus, deviation log, and accounting must not be changed by these attempts.

At the project owner's request, one additional attempt will be made for each previously excluded prompt:

- `home-procedure-01`
- `home-comparison-01`

The attempts use the same visible ChatGPT condition: GPT-6, Medium reasoning, standard generation, a fresh unpersonalized Temporary Chat, and the exact approved prompt text. Any completed response is captured under:

```text
data/raw/session-captures/main-v1-supplemental-2026-11-04/<prompt_id>.json
```

These files are supplemental evidence only. They are not replacements for the exhausted attempts, are not imported into `data/raw/corpus-main-v1.jsonl`, and are not counted in the frozen main-v1 coverage totals.

## Results

- `home-procedure-01`: completed and captured on the supplemental attempt; 47 top-level semantic blocks.
- `home-comparison-01`: completed and captured on the supplemental attempt; 43 top-level semantic blocks.

Both captures passed the capture schema, frozen-settings check, exact prompt-bank match, and corpus-record construction check. The frozen main collection remains unchanged at 88 capture files, 88 imported corpus rows, and four original deviation rows.

The captures are included only in the separately versioned [`corpus-main-v1-amendment-1`](main-v1-amendment-1.md) release.
