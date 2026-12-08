# Block Studio

A lightweight JSON editor and live renderer for the block structures in **Pasted text (2).txt** and the later apartment and bread dough examples. Supports paragraphs, headings, nested lists, tables, and captured buttons, checkboxes, radio options, sliders, and text inputs. Plain HTML, CSS and JavaScript. No framework, runtime dependencies, build step, API key or external requests.

## Run

**Fastest:** open `index.html` in a modern browser. Keep `styles.css`, `renderer.js`, `examples.js` and `app.js` beside it. Everything works without a server. Browser restrictions can affect local-file draft storage or downloads; if that happens, use the local server below.

**Local server (Node.js 18+):**

```sh
cd /path/to/block-studio
npm start
```

Open **http://127.0.0.1:4173**. No `npm install` is needed. Stop with Ctrl+C. Set `PORT=4174 npm start` if the default port is occupied. The server binds only to your computer.

Alternatively, use Python: `python3 -m http.server 4173 --bind 127.0.0.1` from this folder.

## Use

1. The original attachment opens automatically. Its exact JSON is preserved in `examples/original.json` (20 top-level blocks, plus 9 paragraph blocks inside list items).
2. Edit the left panel. The preview updates after a 350 ms pause. **Format JSON** or **Command/Ctrl+Shift+F** prettifies the source. Tab moves between controls normally.
3. **Example → Nested lists & rich text → Load** demonstrates mixed lists three levels deep, an ordered list starting at 3, multiple blocks in one list item, and literal markup. Loading an example replaces the source; **Undo change** restores the prior document. It also reverses imports, formatting and added blocks. Ordinary typing uses the browser's native undo.
4. **Import JSON** accepts `.json` or `.txt` containing JSON. Invalid files open in the editor so you can repair them. File parsing does not execute text.
5. **Paragraph / Heading / List** appends a block to a valid document. **Wide / Narrow** changes the preview width.
6. **Save JSON** downloads the exact current source, including an incomplete draft. **Export HTML** downloads a complete, styled HTML document from valid current source. It works offline and has no scripts or external assets. Export stays disabled while input is pending or invalid.

Syntax errors show a line and column when the browser's JSON parser provides a location. Structure errors show an exact path such as `$[0].items[1].blocks[0].segments[0].text`. Up to 20 issues appear at once. The preview clearly indicates when it shows the last valid document; fixing the source resumes it automatically. Empty arrays are valid and show a blank state.

Drafts are saved to this browser's local storage, including invalid source. Reloading restores the draft. If storage is blocked or full, the app keeps working and displays a notice to use **Save JSON**. No content is sent to a service. Clearing this site's browser storage removes the saved draft.

**Apartment example:** choose **Apartment · tables & controls → Load** to render the second attachment unchanged: 41 blocks, a four-row table, nine button previews, and four checkboxes. Checkboxes can toggle locally; rendering again restores the `checked` values in JSON. Button records contain labels but no destinations or action definitions, so they show a persistent preview note and clicking them explains the missing action. No application behavior is guessed from labels such as “Reset checklist” or “Add to Favorites.” The example's decision text is captured text and does not recalculate when you toggle a checkbox. Repeated labels and paragraphs are preserved as separate blocks exactly as supplied.

## Schema

The root is an **array of blocks**, not an object containing a `blocks` property. Only documented properties are accepted, so misspellings receive feedback. See `schema.json` for a reusable JSON Schema (Draft 2020-12).

```json
[
  {
    "type": "heading",
    "level": 2,
    "segments": [{ "type": "text", "text": "A heading" }]
  },
  {
    "type": "paragraph",
    "segments": [
      { "type": "text", "text": "Plain text and " },
      { "type": "strong", "text": "bold text." }
    ]
  },
  {
    "type": "list",
    "ordered": true,
    "start": 3,
    "items": [
      {
        "blocks": [
          { "type": "paragraph", "segments": [{ "type": "text", "text": "Third item" }] },
          {
            "type": "list",
            "ordered": false,
            "items": [{ "blocks": [{ "type": "paragraph", "segments": [{ "type": "strong", "text": "Nested item" }] }] }]
          }
        ]
      }
    ]
  }
]
```

- Paragraphs require `type` and `segments`.
- Headings also require integer `level` from 1 to 6, rendered as the matching `h1`–`h6`.
- Each inline segment requires a `type` of `text`, `strong`, or `link` and a string `text`. A `link` segment also requires an absolute HTTP or HTTPS `href`. Links open in a new tab in both the preview and exported HTML. Try **Fried rice · inline link → Load**. Adjacent segments are joined without adding spaces. Include spaces in your text where needed; repeated spaces and newlines are preserved.
- Lists require `type` and `items`. Optional `ordered` defaults to `false`; optional `start` defaults to `1`. Explicit `start` values must be 32-bit signed integers, including zero and negative numbers. `start` is ignored for unordered lists.
- Each item requires a `blocks` array. The same block types work recursively inside it. Multiple paragraphs and mixed ordered/unordered lists are supported.
- Tables require `type: "table"` and `rows`, an array of rows. Each row is an array of cells; each cell is an array of inline segments. Rows must have equal numbers of cells. Optional `header_rows` defaults to 0 and must be an integer between 0 and the number of rows. Header rows use `thead` and `th scope="col"`; other rows use `tbody` and `td`. Tables scroll horizontally in narrow previews.
- Captured controls require `type: "control"`, a `role` of `button`, `checkbox`, `radio`, or `slider`, and a string `name`. Radios also accept `name: null`. Optional `disabled` is boolean and optional `checked` is boolean or null. The snapshot fields `value` (string, number, boolean or null), `value_min` and `value_max` (number or null for other roles) are preserved in JSON. Controls may appear inside list items.
- Sliders require finite `value_min`, `value_max`, and `value` as numbers or numeric strings. The value must lie within the bounds. Whole-number ranges with whole-number initial values use step 1. Fractional inputs use native continuous sliders. Try **Travel planner · sliders → Load**. Slider changes are local, and separately captured scores and button actions remain snapshots.
- Adjacent radio controls within the same block array form one group. A radio with an empty or null `name` displays its `value`, or “Option” if the value is also empty or null. The HTML preview and export use native radio buttons. Selections stay local and rendering again restores the captured state from JSON. Try **Bread dough · radio options → Load** to see the supplied example.
- Empty documents, segment arrays, lists, item block arrays and table rows are valid. Markdown and raw HTML are displayed as plain text.
- Runtime limits: 1,000,000 source characters (JavaScript string units), 20,000 nodes (blocks + items + segments + table rows + cells), and 20 list levels. Decorative syntax highlighting is skipped beyond 120,000 characters. The JSON Schema describes shape; runtime limits and table dimensions are enforced separately. This is intended for small to medium documents, not huge files.

For example, a table and a checkbox use these shapes:

```json
[
  {
    "type": "table", "header_rows": 1,
    "rows": [
      [[{"type":"text","text":"Decision"}], [{"type":"text","text":"Reason"}]],
      [[{"type":"strong","text":"Keep"}], [{"type":"text","text":"Used daily"}]]
    ]
  },
  {"type":"control","role":"checkbox","name":"Keep this item?","checked":false,"disabled":false}
]
```

The original example numbers seven paragraphs using literal text (`"1. "`, etc.). Those remain paragraphs; the renderer does not guess or rewrite them as list blocks.

## Reuse the renderer

Load `renderer.js` as a classic script. It exposes `window.BlockRenderer`; Node.js can use `require('./renderer.js')` for validation and HTML export.

```js
const result = BlockRenderer.inspectSource(jsonText);
if (result.valid) {
  container.replaceChildren(BlockRenderer.renderBlocks(result.blocks));
  const standaloneHTML = BlockRenderer.exportHTML(result.blocks);
} else {
  console.log(result.errors);
}
```

`validateDocument(blocks)` returns `{ valid, errors, stats }`; `inspectSource(text)` also parses JSON and distinguishes syntax, structure and size errors. `renderBlocks(blocks, ownerDocument?)` returns a DOM fragment. `toHTML(blocks)` returns an escaped fragment; `exportHTML(blocks)` returns a complete standalone document. Rendering/export functions reject invalid input. `documentCSS` is the shared typography used by the preview and export.

Text enters the preview only through text nodes or `textContent`. HTML export escapes special characters. Element names are allowlisted, heading levels and list starts are validated, and no input-derived attributes or HTML are evaluated. The development server is for local use only.

## Verify

Run the dependency-free core checks with Node.js 18+:

```sh
npm test
```

With the server running, open **http://127.0.0.1:4173/tests/browser.html** for native DOM checks covering both supplied fixtures, tables, control states, nesting, heading levels, safe literal text, export parity and empty content.

For an interaction check: load the nesting example; remove a comma and confirm syntax feedback plus a paused preview; repair it; set a heading level to 9 and confirm path feedback; test an empty document, narrow preview, import, and both downloads. Resize the browser for the stacked mobile layout.

## Files

`index.html`, `styles.css` and `app.js` form the editor. `renderer.js` contains the reusable renderer and validator. `examples.js` bundles the examples so local-file mode needs no fetch. `examples/` contains their editable JSON. `schema.json` describes the structure. `server.cjs` is an optional local server; `tests/` contains the checks.

Supported target: current Chrome, Edge, Firefox and Safari. No Internet connection is needed once these files are present. The interface uses labeled native controls, visible keyboard focus, polite error announcements and reduced-motion/forced-colors handling. Assistive-technology testing has not been performed.
