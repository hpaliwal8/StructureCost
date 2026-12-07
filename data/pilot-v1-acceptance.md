# Pilot v1 acceptance decision

Decision date: 2026-11-02  
Decision owner: Hitansh Paliwal  
Status: **Accepted with nine captured responses**

## Decision

`corpus-pilot-v1` is accepted as a completed technical pilot with nine usable responses. This decision amends the original requirement that all ten approved pilot prompts produce captures before the pilot could pass.

All ten approved prompts were attempted under the frozen collection condition. Nine first complete responses were captured, human-reviewed, imported, and analyzed. `travel-comparison-01` failed to load on both the initial attempt and the one explicitly authorized retry. It is excluded from the pilot analysis, is not replaced by another prompt, and both failures remain in `raw/collection-deviations-pilot-v1.jsonl`.

## Basis for acceptance

- All nine captures passed semantic-capture validation and hash checks.
- All nine human reviews are approved.
- All nine records pass the automated corpus audit with no warnings or errors.
- The pilot exercised the collection, capture, review, import, parser, simulator, and audit workflow.
- The captured structures include headings, lists, tables, links, interactive controls, and a block quote.

## Scope and limitations

This acceptance applies only to completion of the technical pilot gate. The approved pilot prompt bank still contains ten prompts, and the failed prompt remains part of the approved 100-prompt bank.

The realized pilot contains nine responses and therefore does not cover every domain and task type exactly once: travel/transportation and comparison are absent from the captured pilot. Reports must distinguish the balanced ten-prompt pilot plan from the nine-response realized pilot.

This decision does not authorize silent regeneration, prompt replacement, or unlimited retries. The general rule was frozen on 2026-11-02 in [`failure-retry-policy-v1.md`](failure-retry-policy-v1.md): one retry is allowed only after an observable technical generation failure that produced no complete response.

The simulator results remain synthetic and are not validated measurements of NVDA behavior or participant performance.
