# ChatGPT Session Semantic-Capture Test v1

Status: **Passed for the tested structures; formal pilot collection has not started**  
Test date: 2026-10-24  
Environment: ChatGPT web Temporary Chat, Unpersonalized; Chrome 155.0.8059.85; macOS 26.5.2

## Why this test was needed

The earlier full-response Copy control lost a newline inside a two-line Python block and omitted its language label. That control remains disallowed. This test inspected the rendered response structure that the browser and assistive technology receive instead.

## Results

The rendered response exposed real semantic elements for the tested heading, nested list, link, and table, including a table header row. The code editor exposed `data-language="python"` and its `innerText` was exactly:

```text
greeting = 'hello'
print(greeting)
```

The deterministic serializer produced:

```markdown
## Checklist

- First item
- Second item
  - Nested bullet

[Example Website](https://example.com/?utm_source=chatgpt.com)

| Column 1 | Column 2 |
| --- | --- |
| Value 1 | Value 2 |
```

and:

````markdown
```python
greeting = 'hello'
print(greeting)
```
````

## Decision

Use `chatgpt_session_semantic_dom_v1`, not the page's Copy response control. Preserve the normalized semantic block tree as the authoritative capture, derive Markdown deterministically for the existing parser, and hash both forms. This is a capture-method test only. It does not establish behavior for every possible response structure and does not validate the simulator against NVDA.

The disposable code test initially displayed a response-load failure. A regenerated response was acceptable for testing the capture mechanism, but the formal protocol will record such a failure and will not silently substitute the regeneration.

## Frozen collection-condition preflight

On 2026-10-24, a new blank ChatGPT web Temporary Chat was checked directly. The live controls reported:

- surface: Chat
- selected model: GPT-6
- reasoning effort: Medium
- generation mode: standard
- chat mode: Temporary Chat
- personalization: Unpersonalized

The repository preflight reproduced those values from the expanded model picker. Formal captures with a different model, reasoning effort, generation mode, chat mode, or personalization state are rejected.
