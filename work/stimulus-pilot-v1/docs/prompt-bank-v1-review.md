# Prompt Bank v1 Review

Status: **Approved — all 100 prompts completed human review**  
Created: 2026-10-24  
Data file: [`../data/prompt-bank-v1.jsonl`](../data/prompt-bank-v1.jsonl)  
Pilot file: [`../data/prompt-bank-pilot-v1.jsonl`](../data/prompt-bank-pilot-v1.jsonl)  
Schema: [`../schemas/prompt-bank-record.schema.json`](../schemas/prompt-bank-record.schema.json)

## Design

The bank contains one prompt for every combination of ten everyday domains and ten task types. This produces 100 prompts without treating a subject such as travel as equivalent to a request type such as comparison.

Domains:

- home and daily life
- cooking and food
- travel and transportation
- personal finance
- health and wellness
- education and learning
- work and communication
- consumer technology
- shopping and products
- hobbies and leisure

Task types:

- explanation
- procedure
- comparison
- planning
- troubleshooting
- decision under constraints
- preparation
- improvement
- understanding rules
- responding to a situation

## Balanced pilot

The ten pilot prompts cover every domain and every task type exactly once. The project owner reported completing human review and marked all ten as `approved` on 2026-10-24.

The selected records are materialized in `data/prompt-bank-pilot-v1.jsonl`. Its order is the planned pilot collection order. A test requires every row to match the corresponding `pilot: true` record in the full bank exactly.

| Prompt ID | Domain | Task type | Prompt |
|---|---|---|---|
| `home-explanation-01` | Home and daily life | Explanation | Why does condensation sometimes form on the inside of windows, and what affects how much appears? |
| `cooking-procedure-01` | Cooking and food | Procedure | How can someone safely thaw and cook a frozen chicken breast they forgot to defrost? |
| `travel-comparison-01` | Travel and transportation | Comparison | What are the practical differences between taking a train and renting a car for a weekend trip? |
| `finance-planning-01` | Personal finance | Planning | How can someone plan a monthly budget when their income changes from week to week? |
| `health-troubleshooting-01` | Health and wellness | Troubleshooting | What everyday habits can make it harder to fall asleep, and what changes are reasonable to try? |
| `education-constrained-decision-01` | Education and learning | Decision under constraints | A student has three hours to study two chapters and practice problems. How should they divide the time? |
| `work-preparation-01` | Work and communication | Preparation | How should someone prepare for their first meeting with a new project team? |
| `technology-improvement-01` | Consumer technology | Improvement | How can someone make home Wi-Fi more reliable without immediately buying a new router? |
| `shopping-rules-interpretation-01` | Shopping and products | Understanding rules | What should someone check in a store's return policy before buying an appliance? |
| `hobbies-scenario-response-01` | Hobbies and leisure | Responding to a situation | What should someone do if rain starts halfway through an outdoor group picnic? |

## Human review checklist

Review each prompt before changing its record from `draft` to `approved`. All 100 prompts have now completed this review and are marked `approved`.

For each prompt, confirm that it:

- asks one understandable everyday question
- works without previous conversation context
- does not contain personal information
- does not request a response format
- does not mention the research topic or screen readers
- does not depend on current news, prices, schedules, or laws
- does not request diagnosis, emergency guidance, individualized financial advice, or another high-stakes decision
- fits its assigned domain and task type
- is different enough from the other prompts to produce a distinct response

If wording changes, keep the same `prompt_id`, rerun the prompt-bank tests, and document the change before collection. Once any formal response has been collected, do not alter its prompt. Exclude it or create a new prompt-bank version instead.

## Prompt-writing rules audit

Automated and editorial audit completed: 2026-10-24.

Current results:

- 100 of 100 prompts are unique questions
- every prompt contains 10 to 30 words; the current range is 10 to 22
- no prompt asks for bullets, tables, headings, Markdown, plain text, or another response format
- no prompt mentions accessibility or screen readers
- no prompt uses first- or second-person wording
- no prompt asks for current news, prices, laws, schedules, rates, weather, or nearby results
- no prompt requests diagnosis, emergency guidance, medication dosage, legal advice, tax advice, investment advice, or self-harm guidance
- prompts use generic people and situations rather than personal information

These checks enforce detectable wording rules. They cannot determine whether every question is equally natural, interesting, or likely to produce comparable answers. Human review is complete, and all 100 records are marked `approved`.

## Approval record

- Full review reported complete: 2026-10-24
- Approved records: 100 of 100 prompts
- Approved pilot records: 10 of 10 prompts
- Remaining review: none

## Approval gate

The bank is ready to freeze only when:

- all 100 records have been reviewed
- accepted records have `status: "approved"`
- excluded records have been replaced before collection so the matrix remains complete
- the ten pilot prompts are still balanced across both dimensions
- `PYTHONPATH=src python3 -m unittest tests.test_prompt_bank -v` passes
- `data/collection-settings-v1.md` names `prompt-bank-v1` in its freeze record

Approval gate result: **Passed on 2026-10-24.** The collection settings remain a separate freeze gate.
