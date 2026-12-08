(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.BlockRenderer = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const LIMITS = Object.freeze({ characters: 1000000, nodes: 20000, depth: 20, errors: 20 });
  const isObject = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  function webLink(href) {
    if (typeof href !== 'string' || !/^https?:\/\//i.test(href)) return null;
    try { return new URL(href).href; }
    catch { return null; }
  }
  const isRadio = block => block.type === 'control' && block.role === 'radio';
  const radioLabel = block => block.name || (block.value == null || block.value === '' ? 'Option' : String(block.value));
  const sliderFields = { min: 'value_min', max: 'value_max', value: 'value' };
  let previewRenderId = 0;

  function sliderNumber(value) {
    if (typeof value === 'string' && /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(value.trim())) value = Number(value);
    return Number.isFinite(value) ? value : null;
  }

  function sliderAttributes(block) {
    const min = sliderNumber(block.value_min);
    const max = sliderNumber(block.value_max);
    const value = sliderNumber(block.value);
    const step = [min, max, value].every(Number.isInteger) ? 1 : 'any';
    return { min, max, step, value };
  }

  function validateDocument(blocks) {
    const errors = [];
    const stats = { blocks: 0, paragraphs: 0, headings: 0, lists: 0, items: 0, tables: 0, controls: 0, segments: 0, words: 0 };
    const words = [];
    let nodes = 0;
    let limitHit = false;
    const ancestors = new WeakSet();
    function error(path, message) {
      if (errors.length < LIMITS.errors) errors.push({ path, message });
    }
    function visit(path) {
      if (limitHit || errors.length >= LIMITS.errors) return false;
      if (++nodes > LIMITS.nodes) {
        limitHit = true;
        error(path, `Document exceeds the ${LIMITS.nodes.toLocaleString('en-US')}-node limit.`);
        return false;
      }
      return true;
    }
    function keys(value, allowed, path) {
      for (const key of Object.keys(value)) {
        if (!allowed.includes(key)) error(`${path}[${JSON.stringify(key)}]`, 'Unknown property. Check its spelling or remove it.');
      }
    }
    function inline(segments, path) {
      if (!Array.isArray(segments)) return error(path, 'Expected an array of inline segments.');
      for (let i = 0; i < segments.length; i++) {
        const segment = segments[i];
        const at = `${path}[${i}]`;
        if (!visit(at)) break;
        if (!isObject(segment)) { error(at, 'Expected an object with type and text.'); continue; }
        keys(segment, segment.type === 'link' ? ['type', 'text', 'href'] : ['type', 'text'], at);
        if (!['text', 'strong', 'link'].includes(segment.type)) error(`${at}.type`, 'Use "text", "strong", or "link".');
        if (segment.type === 'link' && !webLink(segment.href)) error(`${at}.href`, 'Expected an absolute HTTP or HTTPS URL.');
        if (typeof segment.text !== 'string') error(`${at}.text`, 'Expected a string.');
        else words.push(segment.text);
        stats.segments++;
      }
    }
    function walk(value, path, depth) {
      if (!Array.isArray(value)) return error(path, 'Expected an array of blocks.');
      if (depth > LIMITS.depth) return error(path, `Lists may nest at most ${LIMITS.depth} levels deep.`);
      if (ancestors.has(value)) return error(path, 'Circular references are not supported.');
      ancestors.add(value);
      for (let i = 0; i < value.length; i++) {
        const block = value[i];
        const at = `${path}[${i}]`;
        if (!visit(at)) break;
        if (!isObject(block)) { error(at, 'Expected a block object.'); continue; }
        stats.blocks++;
        if (block.type === 'paragraph' || block.type === 'heading') {
          keys(block, block.type === 'heading' ? ['type', 'level', 'segments'] : ['type', 'segments'], at);
          if (block.type === 'heading') {
            stats.headings++;
            if (!Number.isInteger(block.level) || block.level < 1 || block.level > 6) error(`${at}.level`, 'Expected an integer from 1 to 6.');
          } else stats.paragraphs++;
          inline(block.segments, `${at}.segments`);
          words.push(' ');
        } else if (block.type === 'list') {
          stats.lists++;
          keys(block, ['type', 'ordered', 'start', 'items'], at);
          if (block.ordered !== undefined && typeof block.ordered !== 'boolean') error(`${at}.ordered`, 'Expected true or false. Omit it for a bulleted list.');
          if (block.start !== undefined && (!Number.isInteger(block.start) || block.start < -2147483648 || block.start > 2147483647)) error(`${at}.start`, 'Expected an integer from -2147483648 to 2147483647.');
          if (!Array.isArray(block.items)) error(`${at}.items`, 'Expected an array of list items.');
          else for (let j = 0; j < block.items.length; j++) {
            const item = block.items[j];
            const itemPath = `${at}.items[${j}]`;
            if (!visit(itemPath)) break;
            stats.items++;
            if (!isObject(item)) { error(itemPath, 'Expected an object with a blocks array.'); continue; }
            keys(item, ['blocks'], itemPath);
            walk(item.blocks, `${itemPath}.blocks`, depth + 1);
          }
        } else if (block.type === 'table') {
          stats.tables++;
          keys(block, ['type', 'header_rows', 'rows'], at);
          if (!Array.isArray(block.rows)) error(`${at}.rows`, 'Expected an array of rows. Each row is an array of cells, and each cell is an array of inline segments.');
          else {
            if (block.header_rows !== undefined && (!Number.isInteger(block.header_rows) || block.header_rows < 0 || block.header_rows > block.rows.length)) error(`${at}.header_rows`, 'Expected an integer from 0 to the number of rows.');
            let columns;
            for (let rowIndex = 0; rowIndex < block.rows.length; rowIndex++) {
              const row = block.rows[rowIndex];
              const rowPath = `${at}.rows[${rowIndex}]`;
              if (!visit(rowPath)) break;
              if (!Array.isArray(row)) { error(rowPath, 'Expected an array of cells.'); continue; }
              if (columns === undefined) columns = row.length;
              else if (row.length !== columns) error(rowPath, `Expected ${columns} cells to match the first row.`);
              for (let column = 0; column < row.length; column++) {
                const cellPath = `${rowPath}[${column}]`;
                if (!visit(cellPath)) break;
                inline(row[column], cellPath);
                words.push(' ');
              }
            }
          }
        } else if (block.type === 'control') {
          stats.controls++;
          keys(block, ['type', 'role', 'name', 'checked', 'disabled', 'value', 'value_min', 'value_max'], at);
          if (!['button', 'checkbox', 'radio', 'slider', 'input'].includes(block.role)) error(`${at}.role`, 'Supported control roles are "button", "checkbox", "radio", "slider", and "input".');
          const optionalName = isRadio(block) || block.role === 'input';
          if (typeof block.name !== 'string' && !(optionalName && block.name === null)) {
            error(`${at}.name`, optionalName ? 'Expected a control label string or null.' : 'Expected a control label string.');
          } else if (typeof block.name === 'string') words.push(block.name, ' ');
          if (block.disabled !== undefined && typeof block.disabled !== 'boolean') error(`${at}.disabled`, 'Expected true or false.');
          if (block.checked !== undefined && block.checked !== null && typeof block.checked !== 'boolean') error(`${at}.checked`, 'Expected true, false or null.');
          if (block.role === 'slider') {
            const attributes = sliderAttributes(block);
            for (const [attribute, field] of Object.entries(sliderFields)) {
              if (attributes[attribute] === null) error(`${at}.${field}`, 'Expected a finite number or numeric string.');
            }
            const { min, max, value } = attributes;
            if (min !== null && max !== null) {
              if (max < min) error(`${at}.value_max`, 'The maximum must be at least the minimum.');
              else if (value !== null && (value < min || value > max)) error(`${at}.value`, 'The value must be between the minimum and maximum.');
            }
          } else {
            if (block.value !== undefined && block.value !== null && !['string', 'number', 'boolean'].includes(typeof block.value)) error(`${at}.value`, 'Expected a string, number, boolean or null.');
            for (const field of ['value_min', 'value_max']) if (block[field] !== undefined && block[field] !== null && (typeof block[field] !== 'number' || !Number.isFinite(block[field]))) error(`${at}.${field}`, 'Expected a finite number or null.');
          }
        } else error(`${at}.type`, 'Use "paragraph", "heading", "list", "table", or "control".');
      }
      ancestors.delete(value);
    }
    walk(blocks, '$', 0);
    stats.words = (words.join('').trim().match(/\S+/gu) || []).length;
    return { valid: errors.length === 0, errors, stats };
  }

  function inspectSource(source) {
    if (typeof source !== 'string') throw new TypeError('Source must be a string.');
    if (source.length > LIMITS.characters) return {
      valid: false, kind: 'limit', errors: [{ path: '$', message: 'Use a document with at most 1,000,000 characters.' }]
    };
    let blocks;
    try { blocks = JSON.parse(source.replace(/^\uFEFF/, '')); }
    catch (exception) {
      const message = exception.message;
      const position = message.match(/position\s+(\d+)/i);
      const location = message.match(/line\s+(\d+)\s+column\s+(\d+)/i);
      let line, column;
      if (location) { line = Number(location[1]); column = Number(location[2]); }
      else if (position || /end of JSON/i.test(message)) {
        const before = source.slice(0, position ? Number(position[1]) : source.length).split('\n');
        line = before.length; column = before.at(-1).length + 1;
      }
      return { valid: false, kind: 'syntax', errors: [{ path: '$', message, line, column }] };
    }
    return { ...validateDocument(blocks), blocks, kind: 'schema' };
  }

  function assertValid(blocks) {
    const result = validateDocument(blocks);
    if (!result.valid) throw new TypeError(`${result.errors[0].path}: ${result.errors[0].message}`);
    return result;
  }

  // Only allowlisted elements and text nodes are created. Input is never parsed as HTML.
  function renderBlocks(blocks, ownerDocument = document) {
    assertValid(blocks);
    const radioPrefix = `block-studio-preview-${++previewRenderId}-radio`;
    let nextRadioGroup = 0;
    function inline(parent, segments) {
      for (const segment of segments) {
        if (segment.type === 'strong') {
          const strong = ownerDocument.createElement('strong');
          strong.textContent = segment.text;
          parent.append(strong);
        } else if (segment.type === 'link') {
          const link = ownerDocument.createElement('a');
          link.href = webLink(segment.href);
          link.target = '_blank';
          link.rel = 'noopener noreferrer';
          link.textContent = segment.text;
          parent.append(link);
        } else parent.append(ownerDocument.createTextNode(segment.text));
      }
    }
    function walk(values) {
      const fragment = ownerDocument.createDocumentFragment();
      let radioGroup;
      for (const block of values) {
        if (isRadio(block)) radioGroup ??= `${radioPrefix}-${++nextRadioGroup}`;
        else radioGroup = undefined;
        if (block.type === 'table') {
          const wrapper = ownerDocument.createElement('div');
          wrapper.className = 'table-scroll';
          wrapper.tabIndex = 0;
          wrapper.setAttribute('role', 'region');
          wrapper.setAttribute('aria-label', 'Table, scroll horizontally if needed');
          const table = ownerDocument.createElement('table');
          const headerRows = block.header_rows || 0;
          for (const [tag, rows] of [['thead', block.rows.slice(0, headerRows)], ['tbody', block.rows.slice(headerRows)]]) {
            if (!rows.length) continue;
            const group = ownerDocument.createElement(tag);
            for (const row of rows) {
              const tr = ownerDocument.createElement('tr');
              for (const cell of row) {
                const element = ownerDocument.createElement(tag === 'thead' ? 'th' : 'td');
                if (tag === 'thead') element.setAttribute('scope', 'col');
                inline(element, cell);
                tr.append(element);
              }
              group.append(tr);
            }
            table.append(group);
          }
          wrapper.append(table); fragment.append(wrapper); continue;
        }
        if (block.type === 'control') {
          const wrapper = ownerDocument.createElement('div');
          wrapper.className = 'captured-control';
          wrapper.setAttribute('data-role', block.role);
          if (block.role !== 'button') {
            const label = ownerDocument.createElement('label');
            const input = ownerDocument.createElement('input');
            const inputType = { slider: 'range', input: 'text' }[block.role] || block.role;
            input.setAttribute('type', inputType);
            if (block.role === 'slider') {
              for (const [attribute, value] of Object.entries(sliderAttributes(block))) input.setAttribute(attribute, String(value));
            } else if (block.role === 'input') {
              input.setAttribute('value', String(block.value ?? ''));
            } else if (radioGroup) {
              input.name = radioGroup;
              if (block.value != null) input.value = String(block.value);
            }
            if (['radio', 'checkbox'].includes(block.role) && block.checked === true) input.setAttribute('checked', '');
            if (block.disabled) input.setAttribute('disabled', '');
            label.append(input, ownerDocument.createTextNode(radioGroup ? radioLabel(block) : (block.name || '')));
            wrapper.append(label);
          } else {
            const button = ownerDocument.createElement('button');
            button.setAttribute('type', 'button');
            if (block.disabled) button.setAttribute('disabled', '');
            button.textContent = block.name;
            const note = ownerDocument.createElement('small');
            note.textContent = 'Button preview · no action supplied';
            wrapper.append(button, note);
          }
          fragment.append(wrapper); continue;
        }
        const element = ownerDocument.createElement(block.type === 'list' ? (block.ordered ? 'ol' : 'ul') : block.type === 'heading' ? `h${block.level}` : 'p');
        if (block.type === 'list') {
          if (block.ordered && block.start !== undefined) element.setAttribute('start', String(block.start));
          for (const item of block.items) {
            const li = ownerDocument.createElement('li');
            li.append(walk(item.blocks));
            element.append(li);
          }
        } else inline(element, block.segments);
        fragment.append(element);
      }
      return fragment;
    }
    return walk(blocks);
  }

  const escapeHTML = text => text.replace(/[&<>"']/g, character => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[character]);
  function toHTML(blocks) {
    assertValid(blocks);
    let nextRadioGroup = 0;
    function inline(segments) {
      return segments.map(segment => {
        const text = escapeHTML(segment.text);
        if (segment.type === 'strong') return `<strong>${text}</strong>`;
        if (segment.type === 'link') {
          return `<a href="${escapeHTML(webLink(segment.href))}" target="_blank" rel="noopener noreferrer">${text}</a>`;
        }
        return text;
      }).join('');
    }
    function walk(values) {
      let radioGroup;
      return values.map(block => {
        if (isRadio(block)) radioGroup ??= `block-studio-export-radio-${++nextRadioGroup}`;
        else radioGroup = undefined;
        if (block.type === 'table') {
          const headerRows = block.header_rows || 0;
          const groups = [['thead', block.rows.slice(0, headerRows)], ['tbody', block.rows.slice(headerRows)]].map(([tag, rows]) => {
            if (!rows.length) return '';
            const cellTag = tag === 'thead' ? 'th' : 'td';
            const scope = tag === 'thead' ? ' scope="col"' : '';
            return `<${tag}>${rows.map(row => `<tr>${row.map(cell => `<${cellTag}${scope}>${inline(cell)}</${cellTag}>`).join('')}</tr>`).join('')}</${tag}>`;
          }).join('');
          return `<div class="table-scroll" tabindex="0" role="region" aria-label="Table, scroll horizontally if needed"><table>${groups}</table></div>`;
        }
        if (block.type === 'control') {
          const disabled = block.disabled ? ' disabled=""' : '';
          let content;
          if (block.role === 'button') {
            content = `<button type="button"${disabled}>${escapeHTML(block.name)}</button><small>Button preview · no action supplied</small>`;
          } else if (block.role === 'input') {
            content = `<label><input type="text" value="${escapeHTML(String(block.value ?? ''))}"${disabled}>${escapeHTML(block.name || '')}</label>`;
          } else if (block.role === 'slider') {
            const attributes = Object.entries(sliderAttributes(block)).map(([attribute, value]) => ` ${attribute}="${value}"`).join('');
            content = `<label><input type="range"${attributes}${disabled}>${escapeHTML(block.name)}</label>`;
          } else {
            const checked = block.checked === true ? ' checked=""' : '';
            const group = radioGroup ? ` name="${radioGroup}"` : '';
            const value = radioGroup && block.value != null ? ` value="${escapeHTML(String(block.value))}"` : '';
            const label = radioGroup ? radioLabel(block) : block.name;
            content = `<label><input type="${block.role}"${group}${value}${checked}${disabled}>${escapeHTML(label)}</label>`;
          }
          return `<div class="captured-control" data-role="${block.role}">${content}</div>`;
        }
        if (block.type === 'list') {
          const tag = block.ordered ? 'ol' : 'ul';
          const start = block.ordered && block.start !== undefined ? ` start="${block.start}"` : '';
          return `<${tag}${start}>${block.items.map(item => `<li>${walk(item.blocks)}</li>`).join('')}</${tag}>`;
        }
        const tag = block.type === 'heading' ? `h${block.level}` : 'p';
        return `<${tag}>${inline(block.segments)}</${tag}>`;
      }).join('\n');
    }
    return walk(blocks);
  }

  const documentCSS = `
.rendered-document { color: #2e3632; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; font-size: 16px; line-height: 1.8; overflow-wrap: anywhere; }
.rendered-document p { margin: 0 0 1.15em; white-space: pre-wrap; }
.rendered-document strong { font-weight: 650; color: #1b2922; }
.rendered-document a { color: #28503b; text-decoration: underline; text-underline-offset: .15em; }
.rendered-document h1, .rendered-document h2, .rendered-document h3, .rendered-document h4, .rendered-document h5, .rendered-document h6 { color: #1b2922; line-height: 1.35; letter-spacing: -.025em; margin: 1.65em 0 .7em; white-space: pre-wrap; }
.rendered-document h1 { font-size: 2em; } .rendered-document h2 { font-size: 1.4em; } .rendered-document h3 { font-size: 1.2em; } .rendered-document h4 { font-size: 1.05em; } .rendered-document h5 { font-size: .95em; } .rendered-document h6 { font-size: .85em; }
.rendered-document ul, .rendered-document ol { padding-inline-start: 1.6em; margin: .8em 0 1.2em; }
.rendered-document li { padding-inline-start: .3em; margin-block: .65em; }
.rendered-document li::marker { color: #63776b; } .rendered-document li > p { margin-block: 0 .6em; }
.rendered-document li > ul, .rendered-document li > ol { margin-block: .5em .9em; }
.rendered-document .table-scroll { overflow: auto; max-block-size: min(500px, 75vh); margin-block: 1.2em 1.8em; border: 1px solid #d8e0d2; border-radius: 7px; }
.rendered-document table { border-collapse: collapse; width: 100%; min-width: 420px; font-size: .85em; line-height: 1.65; text-align: start; }
.rendered-document th, .rendered-document td { border-block-end: 1px solid #dfe5d9; padding: 12px 15px; min-width: 110px; vertical-align: top; white-space: pre-wrap; }
.rendered-document th { background: #edf3e5; color: #344c32; font-weight: 650; text-align: start; }
.rendered-document thead { position: sticky; inset-block-start: 0; z-index: 1; }
.rendered-document tbody tr:last-child td { border-block-end: 0; }
.rendered-document tbody tr:nth-child(even) { background: #f8faf5; }
.rendered-document .captured-control { margin-block: .8em 1.1em; font-size: .9em; }
.rendered-document .captured-control label { display: flex; align-items: center; gap: 10px; cursor: pointer; min-block-size: 44px; }
.rendered-document .captured-control input { accent-color: #28503b; width: 17px; height: 17px; flex: 0 0 17px; }
.rendered-document .captured-control input[type="range"] { width: 16rem; min-width: 0; height: 2rem; flex: 0 1 16rem; }
.rendered-document .captured-control input:disabled { cursor: not-allowed; opacity: .55; }
.rendered-document .captured-control button { font: inherit; color: #315039; background: #f0f5e9; border: 1px solid #bdcdb1; border-radius: 6px; padding: 9px 13px; text-align: start; cursor: pointer; min-height: 40px; }
.rendered-document .captured-control button:disabled { cursor: not-allowed; opacity: .55; }
.rendered-document .captured-control small { display: block; font-size: 10px; color: #6a7664; margin-block-start: 4px; }
.rendered-document :is(a, button, input, .table-scroll):focus-visible { outline: 3px solid #71902f; outline-offset: 3px; }
.rendered-document > :first-child, .rendered-document li > :first-child { margin-block-start: 0; }
.rendered-document > :last-child, .rendered-document li > :last-child { margin-block-end: 0; }
`;
  function exportHTML(blocks) {
    return `<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>Rendered document</title>\n<style>body{margin:0;background:#fff}main{max-width:760px;margin:48px auto;padding:0 24px}${documentCSS}</style>\n</head>\n<body>\n<main class="rendered-document">\n${toHTML(blocks)}\n</main>\n</body>\n</html>`;
  }
  return Object.freeze({ LIMITS, validateDocument, inspectSource, renderBlocks, toHTML, exportHTML, documentCSS });
});
