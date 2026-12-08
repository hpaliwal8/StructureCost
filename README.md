# What the Structure Costs: MVP

This repository is the first research prototype for studying how response structure may affect information finding with a screen reader. It turns ChatGPT-style Markdown into a structural tree, produces a transparent synthetic spoken traversal, reports descriptive cost estimates, and compares manually authored original/restructured stimulus pairs.

The current output is **not a model of NVDA and is not evidence about screen-reader users**. It is a configurable instrument for choosing stimuli, making assumptions explicit, and forming hypotheses that a later study can test.

The [12-task pilot runner](work/stimulus-pilot-v1/outputs/participant-pilot-v1/index.html) pairs captured answers with heading-only edits. The [pilot guide and review materials](work/stimulus-pilot-v1/stimuli/participant-pilot-v1/README.md) cover the two schedules, scoring rules and verification.

## Narrow research-valid scope

The MVP answers three reproducible questions about one response:

1. What structural elements occur, and where?
2. Under a declared generic traversal policy, how much content and structural speech occurs before a target?
3. Under two abstract navigation strategies, how many navigation actions separate the start from that target?

It intentionally does not produce an overall accessibility score. A later scoring model should estimate weights from participant outcomes instead of treating hand-chosen penalties as ground truth.

## Repository map

```text
src/structure_costs/
  parser.py       Markdown subset -> structural tree
  semantic_parser.py  preserved semantic capture -> structural tree
  simulator.py    configurable synthetic speech events
  metrics.py      structural, listening, and target-distance metrics
  pipeline.py     record-level analysis API
  cli.py          JSONL command line pipeline
  audit.py        unsupported/ambiguous Markdown diagnostics
  corpus.py       provenance validation, hashing, integration, summary
  corpus_cli.py   non-overwriting corpus artifact pipeline
  session_capture.py  validate/convert rendered ChatGPT semantic captures
  session_capture_cli.py  no-key capture import command
  comparison.py   paired-condition deltas and content-preservation screen
  pair_cli.py     paired JSONL command line pipeline
schemas/
  input-record.schema.json
  analysis-record.schema.json
  prompt-bank-record.schema.json
  session-collection-settings.schema.json
  session-capture.schema.json
  corpus-record.schema.json
  corpus-audit-record.schema.json
  corpus-summary.schema.json
  pair-input.schema.json
  pair-analysis.schema.json
data/
  collection-settings-v1.md
  session-collection-settings-v1.json
  capture-test-v1/    disposable Markdown copy-fidelity evidence
  session-capture-test-v1/  rendered semantic-capture evidence
  prompt-bank-v1.jsonl
  prompt-bank-pilot-v1.jsonl
  sample_corpus.jsonl
  sample_pairs.jsonl
  sample_responses.jsonl
tests/
scripts/
  chatgpt_session_preflight.js  verify the frozen browser condition
  chatgpt_session_capture.js    capture the rendered assistant structure
```

## Run it

Python 3.9 or newer is enough; the MVP has no runtime dependencies.

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m structure_costs data/sample_responses.jsonl \
  --output outputs/sample_analysis.jsonl

PYTHONPATH=src python3 -m structure_costs.corpus_cli data/sample_corpus.jsonl \
  --output-dir outputs/sample_corpus

# Import already-saved browser captures; this makes no network requests.
PYTHONPATH=src python3 -m structure_costs.session_capture_cli \
  data/raw/session-captures/pilot-v1/*.json \
  --prompt-bank data/prompt-bank-pilot-v1.jsonl \
  --settings data/session-collection-settings-v1.json \
  --output data/raw/corpus-pilot-v1.jsonl

PYTHONPATH=src python3 -m structure_costs.pair_cli data/sample_pairs.jsonl \
  --output outputs/sample_pair_analysis.jsonl
```

Install an editable command if desired:

```bash
python3 -m pip install -e .
structure-costs data/sample_responses.jsonl -o outputs/sample_analysis.jsonl
structure-costs-corpus data/sample_corpus.jsonl -o outputs/sample_corpus
structure-costs-compare data/sample_pairs.jsonl -o outputs/sample_pair_analysis.jsonl
structure-costs-session-import data/raw/session-captures/pilot-v1/*.json \
  --prompt-bank data/prompt-bank-pilot-v1.jsonl \
  --settings data/session-collection-settings-v1.json \
  --output data/raw/corpus-pilot-v1.jsonl
```

## Input data

Each JSONL row follows [`schemas/input-record.schema.json`](schemas/input-record.schema.json):

```json
{
  "record_id": "answer-001",
  "prompt": "What should I pack?",
  "response_markdown": "## Essentials\n\n- Waterproof jacket",
  "target": {
    "target_id": "jacket",
    "exact_text": "Waterproof jacket",
    "occurrence": 1
  },
  "metadata": {"source": "synthetic_fixture"}
}
```

`exact_text` is matched case-insensitively after whitespace normalization. `occurrence` selects among matching content nodes in document order. Records without a target still receive whole-response metrics. Missing targets fail loudly instead of silently producing misleading distances.

The output preserves the raw response and provenance, the complete tree, every speech event, the versioned simulator configuration, and derived metrics. Record IDs must be unique within one CLI run. Keeping intermediate representations makes disagreements traceable to a parse, an assumption, or a calculation.

## Corpus integration and audit

Corpus rows use the stricter [`schemas/corpus-record.schema.json`](schemas/corpus-record.schema.json) profile. Every record declares a corpus version, source, selected model, reasoning effort, generation mode, timezone-aware timestamp, prompt category, conversation context, response-selection policy, capture method, and personal-data flag. A `response_sha256` locks the derived Markdown. Session captures also preserve and separately hash `response_semantic_dom`. Each capture has an editable top-level `human_review` object; records remain `review_required` while its status is `pending`.

## No-key ChatGPT session collection

This repository does not require or accept an API key for corpus collection. Formal prompts are submitted in separate, unpersonalized ChatGPT Temporary Chats. The browser capture records the rendered semantic response—the same kind of heading, list, table, link, and code structure exposed to assistive technology—and the importer deterministically derives Markdown for the existing parser.

The visible full-response Copy control is not used because it failed the disposable multiline-code test. The semantic capture method passed that tested case, including the exact two code lines and `python` language label. The evidence and limitation are documented in [`data/session-capture-test-v1/report.md`](data/session-capture-test-v1/report.md).

Collection is deliberately guarded:

- only approved, exact prompt text can be imported
- one fresh Temporary Chat is used per prompt
- GPT-6, Medium reasoning effort, and standard generation are verified before every prompt
- semantic captures and derived Markdown receive separate hashes
- draft settings, duplicate captures, malformed structure, and output overwrites are rejected
- a failed or interrupted generation is logged and receives at most one protocol-defined technical retry
- completed responses are never regenerated based on content, and failed prompts are not replaced
- every captured row requires a personal-data review

The pilot settings are frozen after a live model-picker check. Follow the step-by-step procedure in [`data/collection-settings-v1.md`](data/collection-settings-v1.md).

The v1 technical pilot is accepted with nine captured and reviewed responses. All ten pilot prompts were attempted, but `travel-comparison-01` failed twice and was not replaced. The scoped acceptance decision and coverage limitation are documented in [`data/pilot-v1-acceptance.md`](data/pilot-v1-acceptance.md).

The remaining collection used the frozen [`data/failure-retry-policy-v1.md`](data/failure-retry-policy-v1.md): one retry only after a technical failure with no complete response, followed by exclusion if the retry also failed. The realized `corpus-main-v1` release contains 88 responses and two documented exclusions. Its frozen settings and dedicated paths are defined in [`data/main-v1-collection.md`](data/main-v1-collection.md); the pilot corpus was not extended in place.

Two later user-directed attempts succeeded and are included only in the separately versioned [`corpus-main-v1-amendment-1`](data/main-v1-amendment-1.md). The original 88-row release and failure history remain preserved. The 90-response amendment is now [accepted as a frozen technical corpus](data/main-v1-amendment-1-acceptance.md), with 90 approved reviews, 90 automated passes, no warnings or errors, and [capture-to-analysis preservation checks](outputs/corpus-main-v1-amendment-1/structure-verification.json) passing for every record.

The closeout corrected horizontal-rule handling, multiline checkbox labels, and false list interpretation in 21 responses. Captured responses now obtain their analysis structure directly from the preserved semantic blocks; the hashed Markdown derivative supplies source-line coordinates. Markdown-only inputs continue through the subset parser. Results identify their `source.structure_source` and use synthetic traversal version `0.3.0`. Use the [release reproduction instructions](data/main-v1-amendment-1-acceptance.md) to regenerate outputs in a new directory without overwriting the frozen artifacts.

One corpus run writes three derived artifacts without changing the input:

```text
output-directory/
  analysis.jsonl   complete analyses for records without blocking errors
  audit.jsonl      one automated audit record for every input row
  summary.json     corpus coverage, distributions, duplicates, and review queue
```

Existing artifacts are not overwritten unless `--force` is supplied. The command exits with status `1` after writing the artifacts when any record has an audit error, and `2` for command or I/O failures. Warnings do not block analysis; they set `automated_status` to `review_required`.

The automated audit checks:

- required provenance and timezone-aware timestamps
- explicit personal-data flags
- declared versus computed response hashes
- duplicate record IDs, exact duplicate responses, and mixed corpus versions
- setext headings, task lists, raw HTML, autolinks, empty blocks, tab indentation, list continuations, ambiguous table pipes, unclosed fences, and semantic control roles outside the modeled set
- loss, reordering, label changes, or state changes in captured controls; missing captured separators
- exact agreement of captured-response Markdown with its deterministic semantic derivative before analysis

Diagnostics identify material requiring review; they are not a CommonMark validator. Edit `human_review` in the per-response capture, never the generated audit. Reimporting copies that review into the corpus, and the generated audit mirrors it as `manual_review`. Manually review every warning/error plus a stratified sample of routine passes. In the detailed sample, compare block kinds, source spans, heading levels, list depth, table shape, code boundaries, inline annotations, and target resolution with a human annotation.

The summary's `manual_review_queue` contains automated warnings and errors only. It does not replace the additional stratified audit of clean records. Parser coverage auditing also does not validate synthetic announcements against NVDA.

The operational sampling, capture, field-convention, and manual annotation procedure is in [`docs/corpus-protocol.md`](docs/corpus-protocol.md).

## Paired stimuli

Each row in `data/sample_pairs.jsonl` contains an `original` response and a manually authored `restructured` response. Both conditions share one exact information-finding target. The pair pipeline analyzes each variant with the same simulator configuration and reports `restructured_minus_original` deltas for whole-response and target-distance metrics.

The content-preservation screen compares normalized token multisets after removing supported Markdown structure. It can flag possible omissions and additions, but it cannot verify meaning, factual equivalence, or acceptable wording. Every pair therefore reports `semantic_equivalence_verified: false` and `manual_review_required: true`. Stimuli should not enter a participant study until a human reviewer has checked them.

Example input:

```json
{
  "pair_id": "travel-pair-001",
  "prompt": "What should I pack?",
  "target": {"target_id": "jacket", "exact_text": "Waterproof jacket"},
  "original": {"response_markdown": "## Essentials\n\n- Waterproof jacket"},
  "restructured": {"response_markdown": "Essentials: waterproof jacket."},
  "metadata": {"content_equivalence_review": "pending"}
}
```

## Parsed structures

The parser recognizes:

- ATX headings (`#` through `######`)
- ordered and unordered lists, with indentation-based nesting
- pipe tables with a Markdown divider row
- fenced code blocks
- block quotes whose lines use the captured `>`-prefixed form
- standalone thematic breaks, represented as separator nodes
- deterministic session-capture control markers for buttons, checkboxes, radio buttons, sliders, inputs, selects, text areas, and related form roles
- paragraphs
- inline Markdown links
- bold spans used as labels when they begin a block or end in a colon

This is an auditable study grammar, not full CommonMark. It does not yet handle HTML, setext headings, task-list semantics, multiline list-item continuations, escaped emphasis edge cases, tables containing complex inline pipes, or arbitrary CommonMark block-quote continuations. Session-capture controls are modeled only when their role is in the declared parser set; an unmodeled semantic role produces an audit warning.

These Markdown limitations apply to Markdown-only inputs. For captured responses, the semantic tree preserves literal paragraph text, list membership and depth, table headers, links, and controls without inferring them again from Markdown punctuation. Capture validity and derivative consistency are checked first.

## Simulator assumptions

Defaults are in `SimulationConfig` and are serialized into every result:

- 180 spoken words per minute
- 250 ms between speech events
- synthetic announcements for heading levels, list type/size, list-item depth, table size/cell coordinates, code blocks, block-quote boundaries, separators, and control role/state/value; link cues are inserted into content speech
- thematic breaks announce `separator` by default; `announce_thematic_breaks=False` disables that synthetic announcement
- bold labels are parsed but not announced by default
- code is read line by line without pronunciation rules
- control labels are content units and may be selected as exact information targets
- navigation units are content events, not DOM nodes or actual key bindings

Estimated listening time is `(spoken words / WPM) + inter-event pauses`. Linear target distance counts prior events plus words before the target inside its content event. Navigation distance reports:

- `sequential_next_unit_actions`: abstract next-content actions from the start
- `heading_then_sequential`: next-heading actions to the nearest preceding heading, then next-content actions
- `best_of_modeled_strategies`: the smaller modeled count, not an observed user strategy

These values are useful for within-corpus comparisons under a fixed configuration. They must not be described as actual NVDA announcements, keystrokes, reading times, difficulty, or accessibility.

Paired deltas inherit the same limitation. A negative delta means only that the restructured condition has a lower synthetic estimate under the declared policy.

## Connection to the later study

For the corpus phase, save raw Markdown and provenance, run this pipeline, and manually audit parser accuracy on a stratified sample. For the study phase, each information-finding task should name an exact target and pair the original response with a content-equivalent restructuring. Record observed completion time, success, commands/keystrokes, strategy, and perceived effort separately from simulator estimates.

Only after participant data exists should a scoring model be fit. Candidate predictors can come from this output: element counts, maximum list depth, structural announcements, spoken distance, and modeled navigation distance. Evaluate on held-out participants or response/task pairs, and report simulation agreement separately from user outcomes. Empirical NVDA traces can later motivate a versioned `nvda-validated` traversal profile; until then the output permanently marks `validated_against_nvda: false`.

## Build sequence

The intended implementation order is:

1. Use the implemented corpus gate to collect, integrate, and manually audit the response corpus.
2. Author and manually review paired stimuli using the implemented pair pipeline.
3. Add a study-event schema and task runner for observed completion time, success, commands, strategy, and perceived effort.
4. Fit and validate a scoring model only after participant data exists.
5. Build the public demo around validated metrics and clearly separated synthetic versus observed results.

IRB materials, consent, recruitment, and data-handling procedures are study prerequisites, not software features. The current repository is suitable for instrument development and synthetic fixture analysis only.
