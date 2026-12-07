# Main corpus amendment 1

Status: **Frozen technical corpus — accepted with documented validation limits**  
Amendment ID: `main-v1-amendment-1`  
Corpus version: `corpus-main-v1-amendment-1`  
Originally created: 2026-11-05T03:54:06.483403Z  
Rebuilt: 2026-12-06T05:10:38.045050Z  
Technical release decision: 2026-12-06; see [acceptance record](main-v1-amendment-1-acceptance.md).

## Purpose

This amendment creates a separately versioned 90-response corpus. It combines the 88 `corpus-main-v1` captures with the two user-directed supplemental captures for `home-procedure-01` and `home-comparison-01`. Captured response content and provenance are preserved; the editable `human_review` objects now contain the completed approvals.

It does not modify or replace:

- `data/raw/corpus-main-v1.jsonl`;
- response content and provenance in `data/raw/session-captures/main-v1`;
- the four original failure rows in `data/raw/collection-deviations-main-v1.jsonl`; or
- the original `corpus-main-v1` coverage report.

## Provenance

Every amended row has:

- `metadata.corpus_version: "corpus-main-v1-amendment-1"`;
- `metadata.release_amendment_id: "main-v1-amendment-1"`;
- `metadata.release_base_corpus_version: "corpus-main-v1"`; and
- `metadata.source_capture_batch`, identifying either the 88-response base batch or the two-response supplemental batch.

The original collection-settings hash is retained because the visible collection condition did not change. The amendment changes the release membership and version; it does not claim that the two supplemental responses were collected inside the original two-attempt window.

## Outputs

- Amended corpus: `data/raw/corpus-main-v1-amendment-1.jsonl`
- Machine-readable manifest: `data/main-v1-amendment-1.json`
- Amended corpus SHA-256: `e0e787437be3c7111a27d47b2e2cb331b6de342d874312dc9a122d7be5b6e236`
- Analyses: [`../outputs/corpus-main-v1-amendment-1/analysis.jsonl`](../outputs/corpus-main-v1-amendment-1/analysis.jsonl)
- Automated audit: [`../outputs/corpus-main-v1-amendment-1/audit.jsonl`](../outputs/corpus-main-v1-amendment-1/audit.jsonl)
- Summary: [`../outputs/corpus-main-v1-amendment-1/summary.json`](../outputs/corpus-main-v1-amendment-1/summary.json)
- Closeout verification: [`../outputs/corpus-main-v1-amendment-1/verification.json`](../outputs/corpus-main-v1-amendment-1/verification.json)
- Independent automated structure comparison: [`../outputs/corpus-main-v1-amendment-1/structure-verification.json`](../outputs/corpus-main-v1-amendment-1/structure-verification.json)
- Acceptance and frozen file hashes: [`main-v1-amendment-1-acceptance.json`](main-v1-amendment-1-acceptance.json)

The manifest records the base corpus, prompt bank, settings, original deviation log, supplemental-attempt record, every capture path, and all relevant hashes.

## Coverage and validation

- 90 records total.
- 88 records from `main-v1`.
- 2 records from `main-v1-supplemental-2026-11-04`.
- 9 records in every domain.
- 9 records for every task type.
- 90 records successfully analyzed in the saved audit run.
- 0 blocking validation errors.
- 90 automated passes; 0 warnings.
- 90 approved human reviews; 0 pending or invalid review objects.
- 90 unique response hashes; no duplicate responses.
- 48 responses contain captured interactive controls, including both supplemental responses.
- Analyses preserve all 495 controls across those 48 responses.
- Captured and analyzed structure agrees on 345 headings, 116 lists, 493 list items, 41 tables, 3 block quotes, and 1 thematic break.
- All 90 records pass the independent automated comparison of ordered content units, heading levels, lists, table dimensions/header rows, links, controls, separators, and source-span bounds.
- Every rebuilt record equals its reviewed input record, including response content, metadata, and approval. Only JSON whitespace formatting changed.
- All manifest input, capture, and output hashes match the current files. The frozen 88-record base corpus, original deviation log, and all source captures were unchanged by the rebuild.

The builder manifest retains `built_human_review_complete`; the separate acceptance record records the technical freeze. The generated analysis remains synthetic and is not validated against NVDA.

## Resolved parser findings

1. `work-procedure-01` (corpus row 56, derived Markdown line 33): the horizontal rule is now a `thematic_break` node. It emits the configurable synthetic announcement `separator`, never literal paragraph content `---`.
2. `technology-planning-01`: all five checkbox controls with blank lines in their labels are preserved, including names, order, and unchecked state. The Markdown fallback also supports these labels, and the corpus audit now checks control identity and state against the source.
3. A wider comparison found 21 records where Markdown reparsing promoted numbered paragraphs into lists. Captured-response analysis now uses the authoritative semantic tree. Actual list totals are 116, rather than the former inferred 257. No captured text, structure, review, or response hash changed.

The prior step-2 outputs are retained under [`../outputs/corpus-main-v1-amendment-1/history/step-2/`](../outputs/corpus-main-v1-amendment-1/history/step-2/). The current results use synthetic traversal `0.3.0`; the old figures should not be mixed with the corrected analyses. All 80 repository tests pass. The technical acceptance does not claim an independent human parser annotation, live-page validation, or NVDA agreement.

## Rebuild input reconciliation

The first rebuild attempt stopped because the prompt bank had one stray leading backslash. Removing that single byte restored the exact prompt-bank SHA-256 from the original manifest (`b580c702b3292e19c38193ed8e91c32e51367eb954b53e3cf0caa297cf59b8cc`). No prompt text changed.

The supplemental-attempt record already had an appended link to this amendment. Its preceding bytes match the original manifest hash exactly. The document was preserved, and the refreshed manifest records its current hash.

## Reproduce without changing the frozen release

```bash
PYTHONPATH=src python3 -m structure_costs.corpus_cli \
  data/raw/corpus-main-v1-amendment-1.jsonl \
  --output-dir work/amendment-reproduction
python3 scripts/verify_capture_analysis.py \
  data/raw/corpus-main-v1-amendment-1.jsonl \
  work/amendment-reproduction/analysis.jsonl
```

The acceptance record pins the corpus, capture files, analysis outputs, and implementation by SHA-256. Keep this release intact; future corpus changes require a separately versioned amendment, and future analysis changes require separately identified outputs. The frozen package includes the implementation needed to reproduce these results.
