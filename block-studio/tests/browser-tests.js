'use strict';
const fixture = document.getElementById('fixture');
let passed = 0, failed = 0;
function assert(condition, message) { if (!condition) throw new Error(message); }
function test(name, fn) {
  const li = document.createElement('li');
  try { fn(); passed++; li.className = 'pass'; li.textContent = `PASS — ${name}`; }
  catch (error) { failed++; li.className = 'fail'; li.textContent = `FAIL — ${name}: ${error.message}`; }
  document.getElementById('results').append(li);
}
const R = window.BlockRenderer;
test('The original attachment creates semantic paragraphs, bold text, lists and 4 headings', () => {
  fixture.replaceChildren(R.renderBlocks(window.BLOCK_EXAMPLES.original));
  assert(fixture.querySelectorAll('h2').length === 4, 'Heading count');
  assert(fixture.querySelectorAll('li').length === 9, 'List item count');
  assert(fixture.querySelector('strong').textContent.startsWith('the source of the odor'), 'Strong text');
  assert(fixture.querySelector('ol').start === 1, 'Ordered start');
});
test('Nested mixed lists create ol > li > ul > li > ol, with numbering starting at 3', () => {
  fixture.replaceChildren(R.renderBlocks(window.BLOCK_EXAMPLES.nested));
  assert(fixture.querySelector('ol').start === 3, 'Start at 3');
  assert(fixture.querySelector('ol > li > ul > li > ol'), 'Nested structure');
  assert(fixture.querySelectorAll('ol > li')[1].querySelectorAll(':scope > p').length === 1, 'Nested item paragraph');
});
test('Heading levels 1–6 are preserved', () => {
  fixture.replaceChildren(R.renderBlocks(Array.from({ length: 6 }, (_, i) => ({ type: 'heading', level: i + 1, segments: [{ type: 'text', text: 'Heading' }] }))));
  for (let i = 1; i <= 6; i++) assert(fixture.querySelector(`h${i}`), `Missing h${i}`);
});
test('Malicious text creates no script, image or executable HTML', () => {
  const attack = '<img src=x onerror="window.hacked=1"><script>window.hacked=1</script>';
  fixture.replaceChildren(R.renderBlocks([{ type: 'paragraph', segments: [{ type: 'strong', text: attack }] }]));
  assert(fixture.querySelector('strong').textContent === attack, 'Literal content preserved');
  assert(!fixture.querySelector('script, img'), 'No injected elements');
  assert(!window.hacked, 'No script executed');
});
test('DOM rendering and HTML export produce the same document content', () => {
  fixture.replaceChildren(R.renderBlocks(window.BLOCK_EXAMPLES.original));
  const exported = new DOMParser().parseFromString(R.exportHTML(window.BLOCK_EXAMPLES.original), 'text/html');
  // Inter-block newlines in serialization have no visual effect; compare semantic children.
  assert([...fixture.children].map(node => node.outerHTML).join('') === [...exported.querySelector('main').children].map(node => node.outerHTML).join(''), 'Equivalent markup');
});
test('Invalid documents never reach DOM rendering', () => {
  let threw = false;
  try { R.renderBlocks([{ type: 'script', segments: [] }]); } catch (_) { threw = true; }
  assert(threw, 'Expected validation exception');
});
test('A zero start is kept, and empty arrays render as empty fragments', () => {
  fixture.replaceChildren(R.renderBlocks([{ type: 'list', ordered: true, start: 0, items: [] }]));
  assert(fixture.querySelector('ol').start === 0, 'Zero preserved');
  fixture.replaceChildren(R.renderBlocks([]));
  assert(fixture.childNodes.length === 0, 'Empty fragment');
});
test('The exact apartment fixture renders its table, all controls and original text', () => {
  fixture.replaceChildren(R.renderBlocks(window.BLOCK_EXAMPLES.apartment));
  assert(fixture.children.length === 41, 'All 41 source blocks');
  assert(fixture.querySelectorAll('thead th[scope="col"]').length === 3, 'Three column headers');
  assert(fixture.querySelectorAll('tbody tr').length === 3, 'Three body rows');
  assert(fixture.querySelectorAll('button').length === 9, 'Nine captured buttons');
  assert(fixture.querySelectorAll('input[type="checkbox"]').length === 4, 'Four native checkboxes');
  assert(fixture.textContent.includes('Consider donating it.'), 'Original decision text preserved');
});
test('Control states and literal names are preserved without injecting markup', () => {
  fixture.replaceChildren(R.renderBlocks([
    { type: 'control', role: 'checkbox', name: '<img src=x>', checked: true, disabled: true },
    { type: 'control', role: 'button', name: '<script>bad()</script>', disabled: true }
  ]));
  assert(fixture.querySelector('input').checked, 'Initially checked');
  assert(fixture.querySelector('input').disabled, 'Checkbox disabled');
  assert(fixture.querySelector('button').disabled, 'Button disabled');
  assert(!fixture.querySelector('img, script'), 'Names are literal text');
});
test('Apartment DOM and exported HTML have identical semantic children', () => {
  fixture.replaceChildren(R.renderBlocks(window.BLOCK_EXAMPLES.apartment));
  const exported = new DOMParser().parseFromString(R.exportHTML(window.BLOCK_EXAMPLES.apartment), 'text/html');
  assert([...fixture.children].map(node => node.outerHTML).join('') === [...exported.querySelector('main').children].map(node => node.outerHTML).join(''), 'Table and control export parity');
});
test('Bread dough radio options are labeled, mutually exclusive, and independently scoped across previews', () => {
  const blocks = window.BLOCK_EXAMPLES['bread-dough'];
  fixture.replaceChildren(R.renderBlocks(blocks), R.renderBlocks(blocks));
  const radios = [...fixture.querySelectorAll('input[type="radio"]')];
  assert(radios.length === 8, 'Four radio options per preview');
  assert(radios.slice(0, 4).every(radio => radio.labels[0].textContent === radio.value), 'Supplied values are used as labels');
  assert(radios.every(radio => !radio.checked), 'Captured null states start unchecked');
  radios[0].click();
  radios[4].click();
  radios[1].click();
  assert(radios[1].checked && !radios[0].checked && radios[4].checked, 'Only the same group changes');
  const exported = new DOMParser().parseFromString(R.exportHTML(blocks), 'text/html');
  const exportedRadios = [...exported.querySelectorAll('input[type="radio"]')];
  assert(exportedRadios.length === 4 && exportedRadios.every(radio => radio.name === exportedRadios[0].name), 'Export keeps the same four options grouped');
});
test('Fried rice keeps its inline link in the preview and HTML export', () => {
  const blocks = window.BLOCK_EXAMPLES['fried-rice'];
  fixture.replaceChildren(R.renderBlocks(blocks));
  const previewLink = fixture.querySelector('a');
  const exported = new DOMParser().parseFromString(R.exportHTML(blocks), 'text/html');
  assert(previewLink.textContent === 'qoqa.ch', 'Visible link text');
  assert(previewLink.href === blocks[3].segments[0].href, 'Captured destination');
  assert(previewLink.outerHTML === exported.querySelector('main a').outerHTML, 'Equivalent exported link');
});
test('Travel sliders preserve their values, ranges, and labels in preview and export', () => {
  const blocks = window.BLOCK_EXAMPLES.travel;
  fixture.replaceChildren(R.renderBlocks(blocks));
  const ranges = [...fixture.querySelectorAll('input[type="range"]')];
  const expected = blocks.filter(block => block.role === 'slider');
  assert(ranges.length === 16, 'Sixteen native range inputs');
  assert(ranges.every((input, index) => input.value === expected[index].value && input.min === '1' && input.max === '5' && input.labels[0].textContent === 'Slider'), 'Captured values, bounds and labels');
  const exported = new DOMParser().parseFromString(R.exportHTML(blocks), 'text/html');
  const exportedRanges = [...exported.querySelectorAll('input[type="range"]')];
  assert(ranges.map(input => input.outerHTML).join('') === exportedRanges.map(input => input.outerHTML).join(''), 'Equivalent exported range inputs');
  ranges[0].stepDown();
  assert(ranges[0].valueAsNumber === 3 && ranges[1].valueAsNumber === 5, 'Native adjustment stays local to the selected slider');
});
document.getElementById('summary').textContent = `${passed} passed, ${failed} failed.`;
