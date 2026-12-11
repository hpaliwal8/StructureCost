# What the Structure Costs

A research prototype for studying how headings in AI-generated answers affect how quickly screen reader users can find a specific detail. The 12-task pilot compared captured ChatGPT answers with versions that turned selected bold section labels into headings. Four regular NVDA users took part. The Python simulator estimates traversal costs, and the pilot runner records observed completion time, accuracy, and effort.

## Start here

- **Research report and demo** · [Paper (PDF)](docs/What%20the%20Structure%20Costs%20-%20Research%20Report.pdf) · [Overleaf source](docs/What%20the%20Structure%20Costs%20-%20Overleaf.zip) · [Video](docs/Recording.mp4)
- **Block Studio** · Open [`block-studio/index.html`](block-studio/index.html) in a browser to edit block JSON and preview the rendered answer. See the [Block Studio guide](block-studio/README.md) for examples and local server instructions.
- **Participant pilot** · Open the [standalone runner](work/stimulus-pilot-v1/outputs/participant-pilot-v1/index.html) in a browser. Use NVDA on Windows to try the study tasks. See the [facilitator guide](work/stimulus-pilot-v1/stimuli/participant-pilot-v1/README.md) and [four-reader results](work/stimulus-pilot-v1/outputs/participant-pilot-v1/four-reader-assessment.md).

## Repository structure

| Directory | Contents |
| --- | --- |
| [`block-studio/`](block-studio/) | Browser-based JSON editor, renderer, schema, and examples. |
| [`src/structure_costs/`](src/structure_costs/) | Python parsers for captured semantic blocks and Markdown, traversal simulator, metrics, and command-line tools. |
| [`data/`](data/) | Prompt banks, raw captures and corpora, collection settings, and sample inputs. |
| [`outputs/`](outputs/) | Generated analyses and audit results for the frozen corpus. |
| [`releases/`](releases/) | Frozen corpus archive, checksum, and verification record. |
| [`work/stimulus-pilot-v1/`](work/stimulus-pilot-v1/README.md) | Study workspace. [`stimuli/`](work/stimulus-pilot-v1/stimuli/) holds task pairs and review materials, [`study-runner/`](work/stimulus-pilot-v1/study-runner/) holds the runner source, and [`outputs/`](work/stimulus-pilot-v1/outputs/) holds the built runner, session exports, and analysis. |
| [`schemas/`](schemas/) | JSON schemas for captures, corpora, stimulus pairs, and analysis records. |
| [`scripts/`](scripts/) | Browser capture, settings checks, and corpus verification scripts. |
| [`tests/`](tests/) | Tests for the Python parsers, simulator, and corpus tools. |
| [`docs/`](docs/) | Research paper, submission materials, and the [corpus collection protocol](docs/corpus-protocol.md). |

## Run the analysis

From the repository root, use Python 3.9 or newer. The analysis has no runtime dependencies.

```sh
PYTHONPATH=src python3 -m unittest discover -s tests
PYTHONPATH=src python3 -m structure_costs data/sample_responses.jsonl
python3 work/stimulus-pilot-v1/scripts/analyze_pilot.py work/stimulus-pilot-v1
```

To regenerate the frozen 90-response corpus analysis, follow the [release reproduction instructions](data/main-v1-amendment-1-acceptance.md#reproduction-and-future-changes).

<a name="build-sequence"></a>

## Study protocol

Follow your study's recruitment, consent, and data-handling procedures before running participant sessions. The [facilitator guide](work/stimulus-pilot-v1/stimuli/participant-pilot-v1/README.md) covers assignment, task instructions, scoring, and export checks.
