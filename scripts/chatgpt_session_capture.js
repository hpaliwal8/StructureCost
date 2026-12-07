/*
 * Structure Costs: ChatGPT rendered-response capture
 *
 * Run this in the browser context after one ChatGPT response has finished.
 * It returns a JSON-compatible semantic record. It never calls an API.
 * The caller must add prompt_id, prompt, collected_at, and the complete verified
 * preflight condition (surface, selected_model, reasoning_effort,
 * generation_mode, chat_mode, personalization), plus response_status, to form
 * the capture envelope accepted by the importer.
 */
(() => {
  "use strict";

  const VERSION = "chatgpt-session-semantic-dom-v1";
  const ignored = (element) =>
    element.matches(
      "svg, [aria-hidden='true'], [data-markdown-copy='exclude'], .sr-only"
    );

  const parseControl = (element) => {
    const tag = element.tagName.toLowerCase();
    const role = element.getAttribute("role") || (tag === "button" ? "button" : tag);
    const isCheckbox = role === "checkbox" || element.getAttribute("type") === "checkbox";
    const value =
      element.getAttribute("aria-valuenow") ||
      (!isCheckbox && "value" in element && element.value !== ""
        ? String(element.value)
        : null);
    const checked = isCheckbox
      ? element.getAttribute("aria-checked") === "true" ||
        ("checked" in element && Boolean(element.checked))
      : null;
    return {
      type: "control",
      role,
      name:
        element.getAttribute("aria-label") ||
        element.getAttribute("title") ||
        (element.innerText || "").trim() ||
        (isCheckbox && (element.parentElement?.innerText || "").trim()) ||
        null,
      value,
      value_min: element.getAttribute("aria-valuemin"),
      value_max: element.getAttribute("aria-valuemax"),
      disabled: element.matches(":disabled, [aria-disabled='true']"),
      checked,
    };
  };

  const mergeText = (segments) => {
    const merged = [];
    for (const segment of segments) {
      if (
        segment.type === "text" &&
        merged.length > 0 &&
        merged[merged.length - 1].type === "text"
      ) {
        merged[merged.length - 1].text += segment.text;
      } else {
        merged.push(segment);
      }
    }
    return merged.filter(
      (segment) => segment.type === "line_break" || segment.text !== ""
    );
  };

  const inlineSegments = (node) => {
    if (node.nodeType === Node.TEXT_NODE) {
      return [{ type: "text", text: node.nodeValue || "" }];
    }
    if (node.nodeType !== Node.ELEMENT_NODE || ignored(node)) return [];

    const tag = node.tagName.toLowerCase();
    if (tag === "br") return [{ type: "line_break" }];

    const text = node.innerText ?? node.textContent ?? "";
    if (tag === "a") {
      return [{ type: "link", text, href: node.href }];
    }
    if (
      tag === "strong" ||
      tag === "b" ||
      node.hasAttribute("data-d-default-strong")
    ) {
      return [{ type: "strong", text }];
    }
    if (tag === "em" || tag === "i") {
      return [{ type: "emphasis", text }];
    }
    if (tag === "code" && !node.closest("[data-code-block='true']")) {
      return [{ type: "inline_code", text }];
    }

    return mergeText(Array.from(node.childNodes).flatMap(inlineSegments));
  };

  const isBlockElement = (node) =>
    node.nodeType === Node.ELEMENT_NODE &&
    /^(p|ul|ol|table|pre|blockquote|h[1-6]|hr)$/i.test(node.tagName);

  const parseListItem = (item) => {
    const blocks = [];
    let pending = [];
    const flushPending = () => {
      const segments = mergeText(pending.flatMap(inlineSegments));
      if (segments.some((segment) => segment.type !== "text" || segment.text.trim())) {
        blocks.push({ type: "paragraph", segments });
      }
      pending = [];
    };

    for (const child of item.childNodes) {
      if (child.nodeType === Node.ELEMENT_NODE && /^(ul|ol)$/i.test(child.tagName)) {
        flushPending();
        blocks.push(parseList(child));
      } else if (isBlockElement(child)) {
        flushPending();
        blocks.push(...parseElement(child));
      } else {
        pending.push(child);
      }
    }
    flushPending();
    if (blocks.length === 0) {
      throw new Error("A list item did not contain capturable content.");
    }
    return { blocks };
  };

  const parseList = (element) => ({
    type: "list",
    ordered: element.tagName.toLowerCase() === "ol",
    start:
      element.tagName.toLowerCase() === "ol"
        ? Number.parseInt(element.getAttribute("start") || "1", 10)
        : 1,
    items: Array.from(element.children)
      .filter((child) => child.tagName.toLowerCase() === "li")
      .map(parseListItem),
  });

  const parseTable = (element) => {
    const rowElements = Array.from(element.querySelectorAll("tr"));
    const rows = rowElements.map((row) =>
      Array.from(row.children)
        .filter((cell) => /^(th|td)$/i.test(cell.tagName))
        .map((cell) => inlineSegments(cell))
    );
    if (rows.length === 0) throw new Error("A table did not contain rows.");
    const explicitHeaderRows = element.querySelectorAll("thead tr").length;
    const headerRows =
      explicitHeaderRows ||
      rowElements.filter(
        (row) =>
          row.children.length > 0 &&
          Array.from(row.children).every((cell) => cell.tagName.toLowerCase() === "th")
      ).length;
    if (headerRows !== 1) {
      throw new Error(`Expected exactly one table header row; found ${headerRows}.`);
    }
    return { type: "table", header_rows: headerRows, rows };
  };

  const parseCode = (element) => {
    const wrapper = element.matches("[data-code-block='true']")
      ? element
      : element.querySelector("[data-code-block='true']") || element;
    const editor = wrapper.querySelector("[role='textbox'][aria-label='Edit code']");
    const code = editor || wrapper.querySelector("pre code, code");
    if (!code) throw new Error("A code block did not contain a readable code element.");
    return {
      type: "code",
      language:
        code.getAttribute("data-language") ||
        wrapper.getAttribute("data-language") ||
        null,
      // innerText is intentional: it preserves visual/editor line breaks.
      text: (code.innerText ?? code.textContent ?? "").replace(/\n$/, ""),
    };
  };

  const parseElement = (element) => {
    if (ignored(element)) return [];
    if (element.matches("button, input, select, textarea, [role='slider']")) {
      return [parseControl(element)];
    }
    if (
      element.matches("[data-code-block='true']") ||
      element.querySelector(":scope > [data-code-block='true']")
    ) {
      return [parseCode(element)];
    }

    const tag = element.tagName.toLowerCase();
    if (element.querySelector("button, input, select, textarea, [role='slider']")) {
      const childBlocks = Array.from(element.children).flatMap(parseElement);
      if (childBlocks.length > 0) return childBlocks;
    }
    if (/^h[1-6]$/.test(tag)) {
      return [
        { type: "heading", level: Number.parseInt(tag.slice(1), 10), segments: inlineSegments(element) },
      ];
    }
    if (tag === "p") return [{ type: "paragraph", segments: inlineSegments(element) }];
    if (/^(span|label|a|strong|b|em|i|code)$/.test(tag)) {
      return [{ type: "paragraph", segments: inlineSegments(element) }];
    }
    if (tag === "ul" || tag === "ol") return [parseList(element)];
    if (tag === "table") return [parseTable(element)];
    if (tag === "pre") return [parseCode(element)];
    if (tag === "hr") return [{ type: "thematic_break" }];
    if (tag === "blockquote") {
      return [
        { type: "quote", blocks: Array.from(element.children).flatMap(parseElement) },
      ];
    }

    const childBlocks = Array.from(element.children).flatMap(parseElement);
    if (childBlocks.length > 0) return childBlocks;
    const segments = inlineSegments(element);
    if (segments.some((segment) => segment.type !== "text" || segment.text.trim())) {
      return [{ type: "paragraph", segments }];
    }
    return [];
  };

  const candidates = Array.from(
    document.querySelectorAll("[data-markdown-text-style='assistant-message']")
  ).filter((element) => element.getClientRects().length > 0);
  const root = candidates.at(-1);
  if (!root) throw new Error("Could not find a rendered assistant response.");

  const blocks = Array.from(root.children)
    .flatMap(parseElement)
    .filter(
      (block) =>
        block.type !== "paragraph" ||
        block.segments.some(
          (segment) => segment.type !== "text" || segment.text.trim()
        )
    );
  if (blocks.length === 0) throw new Error("The assistant response contained no capturable blocks.");

  return { version: VERSION, blocks };
})();
