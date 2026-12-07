# Capture Test v1

Status: **Failed — do not use this capture method for formal collection**  
Run date: 2026-10-24  
Purpose: Test whether ChatGPT's full-response copy control preserves response Markdown without manual reconstruction.

The three `.md` files contain the clipboard text. The repository adds a terminal newline for text-file storage; that newline is not part of the structure verdict.

## Environment

- product: ChatGPT
- interface: web
- account plan displayed: Pro
- browser: Google Chrome 155.0.8059.85
- operating system: macOS 26.5.2, build 25F84
- chat mode: temporary and unpersonalized
- personalization behavior displayed by the interface: memory, plugins, and custom instructions ignored
- response copy method: the full-response `Copy` control

These were disposable formatting tests, not corpus prompts or corpus responses.

## Trial 1: heading, lists, and link

Prompt:

> This is a disposable Markdown capture test, not research data. Respond with an ATX heading named Packing List, then a two-item bullet list where the second item contains a nested bullet, and finish with a Markdown link to https://example.com.

Captured file: [`test-01.md`](test-01.md)

Result: **Pass for the requested elements.** The copy contained an ATX heading marker, flat and nested list markers with indentation, and Markdown link syntax.

Generation note: the first two response attempts did not load. A Pro-mode retry produced the response. This affects generation reliability but not the formatting found in the copied response.

## Trial 2: Markdown table

Prompt:

> This is a disposable Markdown capture test, not research data. Respond with a three-column Markdown table whose header is Item, Quantity, and Status, followed by exactly two data rows.

Captured file: [`test-02.md`](test-02.md)

Result: **Pass for the requested element.** Header, delimiter, and data-row pipe characters were preserved.

## Trial 3: fenced code block

Prompt:

> This is a disposable Markdown capture test, not research data. Respond with one fenced Python code block containing exactly two lines: greeting = 'hello' and print(greeting).

Captured file: [`test-03.md`](test-03.md)

Result: **Fail.** The rendered response displayed a Python code block with two source lines. The full-response copy output:

- omitted the `python` language label
- merged the two code lines into one line
- retained only generic triple-backtick fences

The code block's separate `Copy code` control preserved the newline, but removed the fences and language label. Combining the two clipboard results would be manual reconstruction and is not allowed by the collection protocol.

## Verdict

The planned full-response copy method is not approved. It preserved four tested structure types but did not preserve the code block exactly. The corpus settings must remain **Draft** until one repeatable capture method preserves all tested structures without reconstruction.

## Next test

Evaluate one alternative that can export the original response Markdown directly. Repeat all three trials with the same prompts. Do not weaken the code-block trial to make the method pass.
