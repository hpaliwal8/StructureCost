# Main v1 collection setup

Status: **Frozen — response collection complete; human review pending**  
Created: 2026-11-03  
Frozen: 2026-11-03  
Batch: `corpus-main-v1`

## Scope

This batch contains the 90 approved prompts that were not selected for the pilot. The exact ordered subset is frozen in [`prompt-bank-main-v1.jsonl`](prompt-bank-main-v1.jsonl). It contains nine prompts from every domain and nine prompts of every task type.

The accepted pilot remains unchanged under `corpus-pilot-v1`. Main captures must not be appended to the pilot capture directory, pilot corpus JSONL, or pilot output directory.

## Current collection state

Resumed at: 2026-11-04T20:32:13-05:00
Completed at: 2026-11-04T22:18:15-05:00

- `home-procedure-01`: excluded after two `This response couldn’t load` failures.
- `home-comparison-01`: excluded after two `This response couldn’t load` failures.
- `home-planning-01`: captured successfully; human review is pending.
- `home-troubleshooting-01`: captured successfully; human review is pending.
- `home-constrained-decision-01`: captured successfully; human review is pending.
- `home-preparation-01`: captured successfully; human review is pending.
- `home-improvement-01`: captured successfully; human review is pending.
- `home-rules-interpretation-01`: captured successfully; human review is pending.
- `home-scenario-response-01`: captured successfully; human review is pending.
- Cooking category: all nine main prompts captured successfully; human review is pending.
- Travel category: all nine main prompts captured successfully; human review is pending.
- Finance category: all nine main prompts captured successfully; human review is pending.
- Health category: all nine main prompts captured successfully; human review is pending.
- Education category: all nine main prompts captured successfully; human review is pending.
- Work category: all nine main prompts captured successfully; human review is pending.
- Technology category: all nine main prompts captured successfully; human review is pending.
- Shopping category: all nine main prompts captured successfully; human review is pending.
- Hobbies category: all nine main prompts captured successfully; human review is pending.
- Planned prompts: 90.
- Captured main responses: 88.
- Excluded after two technical failures: 2.
- Remaining prompts: 0.
- Imported corpus rows: 88 in `data/raw/corpus-main-v1.jsonl`.
- Human reviews pending: 88.
- A non-corpus GPT-6/Medium health check in a fresh unpersonalized Temporary Chat returned `This response couldn’t load`, while the account showed 99% of its weekly limit remaining.
- A later identical health check reached `Response complete` but produced an empty assistant message with no capturable blocks.
- The next identical health check again rendered `This response couldn’t load`.
- A later identical health check returned the exact non-empty response `OK`; formal collection resumed in a new chat after the frozen preflight passed again.

The health checks are operational evidence only and must not be added to the corpus or deviation log.

## Dedicated paths

| Purpose | Path |
| --- | --- |
| Ordered prompt bank | `data/prompt-bank-main-v1.jsonl` |
| Collection settings | `data/session-collection-settings-main-v1.json` |
| Live preflight evidence | `data/raw/main-v1-preflight-evidence.json` |
| Immutable freeze record | `data/main-v1-freeze-record.json` |
| Per-response captures | `data/raw/session-captures/main-v1/<prompt_id>.json` |
| Append-only deviation log | `data/raw/collection-deviations-main-v1.jsonl` |
| Imported batch corpus | `data/raw/corpus-main-v1.jsonl` |
| Derived audit output | `outputs/corpus-main-v1/` |

Do not create an empty deviation log. Create it only when the first deviation must be appended. Do not create the corpus or output artifacts until captures exist.

## Freeze gate

The local environment was checked on 2026-11-03:

- browser: Google Chrome 156.0.8078.80
- operating system: macOS 26.5.2 (25F84)

Before the first formal prompt:

1. Open a new unpersonalized Temporary Chat.
2. Open the model picker and run `scripts/chatgpt_session_preflight.js`.
3. Require the preflight to confirm Chat, GPT-6, Medium reasoning, standard generation, Temporary Chat, and unpersonalized state.
4. Save the returned JSON object exactly as `data/raw/main-v1-preflight-evidence.json`.
5. Within 30 minutes of the live check, run:

```bash
PYTHONPATH=src python3 -m structure_costs.collection_freeze
```

The freeze command checks the evidence, current Chrome and macOS versions, exact 90-prompt subset, empty formal-capture directory, and draft settings. It then changes only the settings `status` to `frozen` and writes `data/main-v1-freeze-record.json` with the evidence and canonical frozen-settings hash.

If any value differs or the evidence is more than 30 minutes old, the command stops without freezing. Update the draft settings and documentation or repeat the live preflight as appropriate. Do not silently mix conditions within the batch.

## Collection rule

Collect prompts in the order stored in `prompt-bank-main-v1.jsonl`. Use one new Temporary Chat per prompt and preserve the first complete response. Follow [`failure-retry-policy-v1.md`](failure-retry-policy-v1.md): only a technical failure with no complete response receives one retry.

For each completed response, save the capture as:

```text
data/raw/session-captures/main-v1/<prompt_id>.json
```

Do not place pilot captures in this directory.

## Import command

After captures exist and the settings status is `frozen`:

```bash
PYTHONPATH=src python3 -m structure_costs.session_capture_cli \
  data/raw/session-captures/main-v1/*.json \
  --prompt-bank data/prompt-bank-main-v1.jsonl \
  --settings data/session-collection-settings-main-v1.json \
  --output data/raw/corpus-main-v1.jsonl
```

After local human review and a reviewed reimport, run:

```bash
PYTHONPATH=src python3 -m structure_costs.corpus_cli \
  data/raw/corpus-main-v1.jsonl \
  --output-dir outputs/corpus-main-v1
```

Use `--force` only for reviewed rebuilds of generated corpus or audit artifacts. Never use it to replace raw per-response captures.

## Release boundary

`corpus-main-v1` is the 90-prompt collection batch, not the final combined release. The pilot used Chrome 155 and the main batch records Chrome 156, so their provenance must remain distinct. A later release step may combine eligible records while preserving each record's original collection settings and batch identity; it must not relabel the pilot as if it were collected under the main settings.

The original main release remains immutable at 88 captured responses and two exclusions. The two later user-directed captures are incorporated only through the separately versioned [`corpus-main-v1-amendment-1`](main-v1-amendment-1.md), whose manifest preserves the source batch of every record and retains the original failure history.
