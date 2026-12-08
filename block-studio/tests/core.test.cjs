'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const R = require('../renderer.js');
const p = text => ({ type: 'paragraph', segments: [{ type: 'text', text }] });
const read = name => JSON.parse(fs.readFileSync(path.join(__dirname, '../examples', name), 'utf8'));

test('the travel attachment exports all 16 sliders with their captured values and bounds', () => {
  const blocks = read('travel.json');
  const result = R.validateDocument(blocks);
  assert.equal(result.valid, true);
  assert.equal(result.stats.blocks, 81);
  const sliders = blocks.filter(block => block.role === 'slider');
  assert.equal(sliders.length, 16);
  const ranges = [...R.exportHTML(blocks).matchAll(/type="range" min="1" max="5" step="1" value="(\d)"/g)];
  assert.deepEqual(ranges.map(match => match[1]), sliders.map(block => block.value));
});

test('slider validation preserves fractional values and rejects invalid bounds and values', () => {
  const slider = { type: 'control', role: 'slider', name: 'Rating', value_min: 0, value_max: '5', value: '1.5', disabled: true };
  assert.match(R.toHTML([slider]), /min="0" max="5" step="any" value="1\.5" disabled=""/);
  for (const [field, value] of [['value_min', ' '], ['value_min', true], ['value_min', '0x10'], ['value_max', '-1'], ['value', '6']]) {
    assert.equal(R.validateDocument([{ ...slider, [field]: value }]).errors[0].path, `$[0].${field}`);
  }
});

test('the fried rice document validates and exports its inline link', () => {
  const blocks = read('fried-rice.json');
  assert.equal(R.validateDocument(blocks).valid, true);
  assert.equal(R.validateDocument(blocks).stats.blocks, 26);
  const { href, text } = blocks[3].segments[0];
  assert.ok(R.exportHTML(blocks).includes(`<a href="${href}" target="_blank" rel="noopener noreferrer">${text}</a>`));
});

test('inline links require absolute web URLs and escape labels and query parameters', () => {
  const block = href => [{ type: 'paragraph', segments: [{ type: 'link', text: '<recipe>', href }] }];
  for (const href of [undefined, '//example.com', 'ftp://example.com', 'https://']) {
    assert.equal(R.validateDocument(block(href)).errors[0].path, '$[0].segments[0].href');
  }
  assert.match(R.toHTML(block('https://example.com/?a=1&b=2')), /a=1&amp;b=2.*&lt;recipe&gt;<\/a>/);
});

test('the bread dough attachment validates and exports all four unnamed radio options', () => {
  const blocks = read('bread-dough.json');
  const result = R.validateDocument(blocks);
  assert.deepEqual(result.errors, []);
  assert.equal(result.stats.blocks, 28);
  const html = R.exportHTML(blocks);
  assert.deepEqual([...html.matchAll(/type="radio" name="([^"]+)" value="([^"]+)">([^<]+)/g)].map(match => match.slice(1)), [
    ['block-studio-export-radio-1', 'none', 'none'],
    ['block-studio-export-radio-1', 'little', 'little'],
    ['block-studio-export-radio-1', 'collapse', 'collapse'],
    ['block-studio-export-radio-1', 'bake', 'bake']
  ]);
  assert.match(html, /<button type="button" disabled="">Help me troubleshoot my dough<\/button>/);
});

test('the actual attachment validates and retains its 20 root blocks and 9 list items', () => {
  const blocks = read('original.json');
  const result = R.validateDocument(blocks);
  assert.equal(blocks.length, 20);
  assert.equal(result.valid, true);
  assert.equal(result.stats.blocks, 29);
  assert.equal(result.stats.items, 9);
  assert.equal(result.stats.lists, 2);
  const html = R.toHTML(blocks);
  assert.match(html, /<strong>Hidden mold or mildew\.<\/strong>/);
  assert.match(html, /<ol start="1">/);
  assert.match(html, /<ul><li>/);
});
test('mixed nested lists preserve numbering, multiple blocks and strong text', () => {
  const nested = read('nested.json');
  assert.equal(R.validateDocument(nested).valid, true);
  const html = R.toHTML(nested);
  assert.match(html, /<ol start="3"><li><p>Start with the basics\.<\/p>\n<ul>/);
  assert.match(html, /<ol start="1"><li>/);
  assert.match(html, /<strong>important words bold\.<\/strong>/);
});
test('all heading levels render to the corresponding semantic element', () => {
  const blocks = Array.from({ length: 6 }, (_, i) => ({ type: 'heading', level: i + 1, segments: [{ type: 'text', text: `Level ${i + 1}` }] }));
  const html = R.toHTML(blocks);
  for (let i = 1; i <= 6; i++) assert.ok(html.includes(`<h${i}>Level ${i}</h${i}>`));
});
test('list defaults and zero/negative ordered starts follow HTML semantics', () => {
  assert.equal(R.toHTML([{ type: 'list', items: [] }]), '<ul></ul>');
  for (const start of [0, -3, 2147483647, -2147483648]) {
    assert.equal(R.toHTML([{ type: 'list', ordered: true, start, items: [] }]), `<ol start="${start}"></ol>`);
  }
  assert.equal(R.toHTML([{ type: 'list', ordered: false, start: 8, items: [] }]), '<ul></ul>');
});
test('empty documents, segments, lists and item blocks are valid', () => {
  for (const blocks of [[], [{ type: 'paragraph', segments: [] }], [{ type: 'list', items: [{ blocks: [] }] }]]) {
    assert.equal(R.validateDocument(blocks).valid, true);
  }
});
test('adjacent inline segments preserve exact whitespace and count joined words', () => {
  const blocks = [{ type: 'paragraph', segments: [{ type: 'text', text: 'hel' }, { type: 'strong', text: 'lo' }, { type: 'text', text: '  world\nnext' }] }];
  assert.equal(R.validateDocument(blocks).stats.words, 3);
  assert.equal(R.toHTML(blocks), '<p>hel<strong>lo</strong>  world\nnext</p>');
});
test('untrusted text is escaped in exported HTML, including closing tags', () => {
  const attack = '</style><script>window.hacked=true</script><img src=x onerror=alert(1)> & "\'';
  const html = R.exportHTML([p(attack)]);
  assert.ok(html.startsWith('<!doctype html>'));
  assert.equal(html.includes('<script>'), false);
  assert.equal(html.includes('<img'), false);
  assert.match(html, /&lt;\/style&gt;&lt;script&gt;/);
  assert.match(html, /&amp; &quot;&#39;/);
});
test('invalid roots, block types and missing arrays produce paths', () => {
  for (const root of [null, {}, 'text', 42, true]) assert.equal(R.validateDocument(root).errors[0].path, '$');
  assert.equal(R.validateDocument([{ type: 'quote' }]).errors[0].path, '$[0].type');
  assert.equal(R.validateDocument([{ type: 'paragraph' }]).errors[0].path, '$[0].segments');
  assert.equal(R.validateDocument([{ type: 'list', items: [{}] }]).errors[0].path, '$[0].items[0].blocks');
});
test('nested errors identify the exact inline field', () => {
  const blocks = [{ type: 'list', items: [{ blocks: [{ type: 'paragraph', segments: [{ type: 'text', text: 42 }] }] }] }];
  assert.equal(R.validateDocument(blocks).errors[0].path, '$[0].items[0].blocks[0].segments[0].text');
});
test('invalid properties are rejected rather than silently dropped', () => {
  const cases = [
    [{ ...p('Hi'), html: '<em>no</em>' }],
    [{ type: 'heading', level: 7, segments: [] }],
    [{ type: 'heading', level: '2', segments: [] }],
    [{ type: 'paragraph', segments: [{ type: 'em', text: 'no' }] }],
    [{ type: 'paragraph', segments: [null] }],
    [{ type: 'list', ordered: 'true', items: [] }],
    [{ type: 'list', start: 1.5, items: [] }],
    [{ type: 'list', start: 2147483648, items: [] }]
  ];
  for (const blocks of cases) {
    assert.equal(R.validateDocument(blocks).valid, false);
    assert.throws(() => R.toHTML(blocks), TypeError);
  }
});
test('syntax errors are separate from schema errors; BOM input is accepted', () => {
  assert.equal(R.inspectSource('[{').kind, 'syntax');
  const syntax = R.inspectSource('[\n {"type" "paragraph"}]');
  assert.equal(syntax.valid, false);
  assert.equal(syntax.errors[0].line, 2);
  assert.ok(R.inspectSource('[\n {"type": ]').errors[0].message.length > 0);
  assert.equal(R.inspectSource('{}').kind, 'schema');
  assert.equal(R.inspectSource('\uFEFF[]').valid, true);
  assert.equal(R.inspectSource(JSON.stringify([p('Unicode: café 日本語 👋')])).valid, true);
});
test('character, node, depth and error limits fail with feedback, without overflowing', () => {
  assert.equal(R.inspectSource(' '.repeat(R.LIMITS.characters + 1)).kind, 'limit');
  const many = Array.from({ length: R.LIMITS.nodes + 1 }, () => p('x'));
  assert.match(R.validateDocument(many).errors[0].message, /node limit/);
  let deep = [p('leaf')];
  for (let i = 0; i < R.LIMITS.depth; i++) deep = [{ type: 'list', items: [{ blocks: deep }] }];
  assert.equal(R.validateDocument(deep).valid, true);
  deep = [{ type: 'list', items: [{ blocks: deep }] }];
  assert.match(R.validateDocument(deep).errors[0].message, /nest/);
  assert.equal(R.validateDocument(Array(100).fill(null)).errors.length, R.LIMITS.errors);
});
test('API callers receive a controlled error for circular block arrays', () => {
  const blocks = [];
  blocks.push({ type: 'list', items: [{ blocks }] });
  assert.match(R.validateDocument(blocks).errors[0].message, /Circular/);
});
test('the exact apartment attachment renders all 41 blocks, its table, and 13 controls', () => {
  const blocks = read('apartment.json');
  const result = R.validateDocument(blocks);
  assert.equal(result.valid, true);
  assert.equal(result.stats.blocks, 41);
  assert.equal(result.stats.tables, 1);
  assert.equal(result.stats.controls, 13);
  const html = R.toHTML(blocks);
  assert.equal((html.match(/<th scope="col">/g) || []).length, 3);
  assert.equal((html.match(/<td>/g) || []).length, 9);
  assert.equal((html.match(/type="checkbox"/g) || []).length, 4);
  assert.equal((html.match(/<button /g) || []).length, 9);
  assert.match(html, /Button preview · no action supplied/);
});
test('table cell segments, multiple header rows and empty tables are supported', () => {
  const table = { type: 'table', header_rows: 2, rows: [[[ { type: 'strong', text: '<A>' } ]], [[{ type: 'text', text: 'B' }]], [[]]] };
  assert.match(R.toHTML([table]), /<thead><tr><th scope="col"><strong>&lt;A&gt;<\/strong><\/th><\/tr><tr><th scope="col">B<\/th>/);
  assert.match(R.toHTML([{ type: 'table', rows: [] }]), /<table><\/table>/);
});
test('malformed table cells, ragged rows and invalid header counts get precise feedback', () => {
  const cases = [
    [{ type: 'table', rows: 'bad' }, '$[0].rows'],
    [{ type: 'table', header_rows: 2, rows: [[]] }, '$[0].header_rows'],
    [{ type: 'table', header_rows: -1, rows: [] }, '$[0].header_rows'],
    [{ type: 'table', rows: [[[]], []] }, '$[0].rows[1]'],
    [{ type: 'table', rows: [['not segments']] }, '$[0].rows[0][0]'],
    [{ type: 'table', rows: [[[ { type: 'text', text: 1 } ]]] }, '$[0].rows[0][0][0].text']
  ];
  for (const [block, at] of cases) assert.equal(R.validateDocument([block]).errors[0].path, at);
});
test('captured controls preserve booleans and safely escape their names', () => {
  const blocks = [
    { type: 'control', role: 'checkbox', name: '<img src=x>', checked: true, disabled: true, value: null, value_min: null, value_max: null },
    { type: 'control', role: 'button', name: '</button><script>bad()</script>', disabled: true }
  ];
  const html = R.toHTML(blocks);
  assert.match(html, /type="checkbox" checked="" disabled=""/);
  assert.match(html, /type="button" disabled=""/);
  assert.ok(!html.includes('<script>'));
  assert.ok(!html.includes('<img'));
  for (const [field, value] of [['role','switch'], ['name',4], ['checked','false'], ['disabled',null], ['value',{}], ['value_min','0']]) {
    const bad = { type: 'control', role: 'checkbox', name: 'Test', [field]: value };
    assert.equal(R.validateDocument([bad]).errors[0].path, `$[0].${field}`);
  }
});

test('captured input preserves its value and optional name in the exported markup', () => {
  const input = { type: 'control', role: 'input', name: null, value: '800' };
  assert.match(R.toHTML([input]), /<label><input type="text" value="800"><\/label>/);
  assert.match(R.toHTML([{ ...input, name: 'Price', value: '"<', disabled: true }]),
    /value="&quot;&lt;" disabled="">Price/);
});
