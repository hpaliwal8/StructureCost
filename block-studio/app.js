(function () {
  'use strict';
  const R = window.BlockRenderer;
  const $ = id => document.getElementById(id);
  const editor = $('editor');
  const diagnostics = $('diagnostics');
  const preview = $('preview');
  const example = $('example');
  const storageKey = 'block-studio.draft.v1';
  let filename = 'original.json';
  let undo = null;
  let renderTimer, saveTimer, toastTimer;
  let lastStatus = '';
  let hasPreview = false;
  let storageAvailable = true;
  let documentExample = 'original';

  const style = document.createElement('style');
  style.textContent = R.documentCSS;
  document.head.append(style);
  document.querySelector('.shortcut').textContent = /Mac|iPhone|iPad/.test(navigator.platform) ? '⇧⌘F' : 'Ctrl ⇧ F';

  function toast(message) {
    clearTimeout(toastTimer);
    $('toast').textContent = message;
    toastTimer = setTimeout(() => { $('toast').textContent = ''; }, 3500);
  }

  function syntaxHighlight(source) {
    const fragment = document.createDocumentFragment();
    // Limit decorative highlighting for larger files; the editor still accepts them.
    if (source.length > 120000) { fragment.append(document.createTextNode(source + '\n')); return fragment; }
    const pattern = /"(?:\\[\s\S]|[^"\\])*"\s*:|"(?:\\[\s\S]|[^"\\])*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|\b(?:true|false|null)\b/g;
    let end = 0;
    for (const match of source.matchAll(pattern)) {
      fragment.append(document.createTextNode(source.slice(end, match.index)));
      const token = document.createElement('span');
      token.className = 'token-' + (match[0].startsWith('"') ? (match[0].endsWith(':') ? 'key' : 'string') : /^[-\d]/.test(match[0]) ? 'number' : 'literal');
      token.textContent = match[0];
      fragment.append(token);
      end = match.index + match[0].length;
    }
    fragment.append(document.createTextNode(source.slice(end) + '\n'));
    return fragment;
  }

  function syncScroll() {
    $('highlight').scrollTop = editor.scrollTop;
    $('highlight').scrollLeft = editor.scrollLeft;
    $('line-numbers').scrollTop = editor.scrollTop;
  }
  function updateCursor() {
    const lines = editor.value.slice(0, editor.selectionStart).split('\n');
    $('cursor-position').textContent = `Ln ${lines.length}, Col ${lines.at(-1).length + 1}`;
  }
  function updateEditor() {
    $('highlight').replaceChildren(syntaxHighlight(editor.value));
    const lines = editor.value.split('\n').length;
    $('line-numbers').textContent = Array.from({ length: lines }, (_, i) => i + 1).join('\n') + '\n';
    $('source-size').textContent = `${editor.value.length.toLocaleString()} characters`;
    $('filename').textContent = filename;
    updateCursor();
    syncScroll();
  }
  function queueSave() {
    clearTimeout(saveTimer);
    $('draft-status').textContent = 'Saving draft…';
    saveTimer = setTimeout(saveDraft, 500);
  }
  function saveDraft() {
    try {
      localStorage.setItem(storageKey, JSON.stringify({ source: editor.value, filename, example: documentExample }));
      $('draft-status').textContent = 'Draft saved in this browser';
      storageAvailable = true;
    } catch (_) {
      storageAvailable = false;
      $('draft-status').textContent = 'Browser storage unavailable · use Save JSON';
    }
  }
  function setDiagnostic(className, children, signature) {
    // Avoid repeating the same live-region announcement on every keystroke.
    if (lastStatus === signature) return;
    diagnostics.className = 'diagnostics' + (className ? ` ${className}` : '');
    diagnostics.replaceChildren(...children);
    lastStatus = signature;
  }
  function errorFeedback(result) {
    const title = document.createElement('strong');
    title.textContent = result.kind === 'syntax' ? 'JSON syntax error' : result.kind === 'limit' ? 'Document too large' : `${result.errors.length}${result.errors.length === R.LIMITS.errors ? '+' : ''} structure ${result.errors.length === 1 ? 'issue' : 'issues'}`;
    const list = document.createElement('ul');
    for (const error of result.errors) {
      const li = document.createElement('li');
      const path = document.createElement('code');
      path.textContent = error.line ? `Line ${error.line}, column ${error.column}` : error.path;
      li.append(path, document.createTextNode(` ${error.message}`));
      list.append(li);
    }
    setDiagnostic('error', [title, list], JSON.stringify(result.errors));
    editor.setAttribute('aria-invalid', 'true');
    $('export').disabled = true;
    for (const button of document.querySelectorAll('[data-insert]')) button.disabled = true;
    $('stale-notice').hidden = false;
    $('stale-notice').textContent = hasPreview ? 'Preview paused. Showing the last valid document.' : 'Preview paused. Fix the JSON to render your document.';
  }
  function processSource() {
    clearTimeout(renderTimer);
    const result = R.inspectSource(editor.value);
    if (!result.valid) { errorFeedback(result); return result; }
    const scroll = $('preview-scroll').scrollTop;
    preview.replaceChildren(R.renderBlocks(result.blocks));
    $('empty-preview').hidden = result.blocks.length !== 0;
    $('preview-scroll').scrollTop = scroll;
    hasPreview = true;
    editor.setAttribute('aria-invalid', 'false');
    $('stale-notice').hidden = true;
    $('export').disabled = false;
    for (const button of document.querySelectorAll('[data-insert]')) button.disabled = false;
    const { stats } = result;
    $('preview-summary').textContent = `${stats.blocks} ${stats.blocks === 1 ? 'block' : 'blocks'} · ${stats.words} ${stats.words === 1 ? 'word' : 'words'}`;
    $('read-time').textContent = stats.words === 0 ? '0 min read' : `${Math.max(1, Math.ceil(stats.words / 220))} min read`;
    const icon = document.createElement('span'); icon.className = 'check-icon'; icon.textContent = '✓'; icon.setAttribute('aria-hidden', 'true');
    const title = document.createElement('strong'); title.textContent = 'Valid document';
    const counts = [[stats.paragraphs, 'paragraph'], [stats.headings, 'heading'], [stats.lists, 'list']];
    if (stats.tables) counts.push([stats.tables, 'table']);
    if (stats.controls) counts.push([stats.controls, 'control']);
    const detail = document.createElement('span'); detail.textContent = counts.map(([count, name]) => `${count} ${name}${count === 1 ? '' : 's'}`).join(' · ') + '. All blocks rendered.';
    setDiagnostic('', [icon, title, detail], `valid-${JSON.stringify(stats)}`);
    return result;
  }

  function snapshot() { return { source: editor.value, filename, example: documentExample }; }
  function replaceSource(source, name, exampleName = 'custom', keepUndo = true) {
    if (keepUndo) { undo = snapshot(); $('undo').disabled = false; }
    editor.value = source;
    editor.scrollTop = 0; editor.scrollLeft = 0;
    filename = name;
    example.value = exampleName;
    documentExample = exampleName;
    updateEditor(); processSource(); queueSave();
    $('preview-scroll').scrollTop = 0;
  }
  editor.addEventListener('input', event => {
    example.value = 'custom';
    documentExample = 'custom';
    filename = 'document.json';
    updateEditor(); queueSave();
    clearTimeout(renderTimer);
    $('export').disabled = true;
    editor.setAttribute('aria-invalid', 'false');
    for (const button of document.querySelectorAll('[data-insert]')) button.disabled = true;
    setDiagnostic('pending', [document.createTextNode('Editing… preview updates when you pause.')], 'pending');
    $('stale-notice').hidden = false;
    $('stale-notice').textContent = 'Updating preview…';
    if (!event.isComposing) renderTimer = setTimeout(processSource, 350);
  });
  editor.addEventListener('scroll', syncScroll);
  for (const event of ['keyup', 'click', 'select']) editor.addEventListener(event, updateCursor);
  editor.addEventListener('blur', () => { processSource(); });
  editor.addEventListener('compositionstart', () => { clearTimeout(renderTimer); });
  editor.addEventListener('compositionend', () => { clearTimeout(renderTimer); renderTimer = setTimeout(processSource, 350); });

  function formatSource() {
    const result = R.inspectSource(editor.value);
    if (result.kind === 'syntax' || result.kind === 'limit') { errorFeedback(result); editor.focus(); return; }
    replaceSource(JSON.stringify(result.blocks, null, 2), filename);
    toast('JSON formatted. Undo change restores the previous source.');
  }
  $('format').addEventListener('click', formatSource);
  editor.addEventListener('keydown', event => {
    if (!event.isComposing && (event.metaKey || event.ctrlKey) && event.shiftKey && event.key.toLowerCase() === 'f') {
      event.preventDefault(); formatSource();
    }
  });
  $('load-example').addEventListener('click', () => {
    const selected = example.value;
    const blocks = selected === 'empty' ? [] : window.BLOCK_EXAMPLES[selected];
    if (!blocks) return;
    replaceSource(JSON.stringify(blocks, null, 2), selected === 'original' ? 'original.json' : `${selected}.json`, selected);
    toast('Example loaded. Undo change restores your previous document.');
  });
  $('undo').addEventListener('click', () => {
    if (!undo) return;
    const previous = undo;
    undo = snapshot();
    replaceSource(previous.source, previous.filename, previous.example, false);
    toast('Previous source restored.');
  });

  const paragraph = text => ({ type: 'paragraph', segments: [{ type: 'text', text }] });
  for (const button of document.querySelectorAll('[data-insert]')) button.addEventListener('click', () => {
    const result = processSource();
    if (!result.valid) return;
    const kind = button.dataset.insert;
    const block = kind === 'heading' ? { type: 'heading', level: 2, segments: [{ type: 'text', text: 'A new heading' }] } : kind === 'list' ? { type: 'list', ordered: false, items: [{ blocks: [paragraph('Your first list item.')] }] } : paragraph('Your next idea starts here.');
    replaceSource(JSON.stringify([...result.blocks, block], null, 2), 'document.json');
    editor.scrollTop = editor.scrollHeight;
    editor.setSelectionRange(editor.value.length, editor.value.length);
    syncScroll(); updateCursor();
    $('preview-scroll').scrollTop = $('preview-scroll').scrollHeight;
    toast(`${kind[0].toUpperCase() + kind.slice(1)} added.`);
  });

  $('import').addEventListener('click', () => $('file-input').click());
  $('file-input').addEventListener('change', async event => {
    const file = event.target.files[0];
    if (!file) return;
    try {
      if (file.size > R.LIMITS.characters * 4) throw new Error('File too large. Use up to 1,000,000 source characters.');
      const source = await file.text();
      if (source.length > R.LIMITS.characters) throw new Error('File too large. Use up to 1,000,000 source characters.');
      replaceSource(source, file.name);
      toast('File imported. Undo change restores your previous document.');
    } catch (error) { toast(error.message || 'Could not read this file.'); }
    finally { event.target.value = ''; }
  });
  function download(text, type, name) {
    const url = URL.createObjectURL(new Blob([text], { type }));
    const link = document.createElement('a');
    link.href = url; link.download = name;
    document.body.append(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  $('save').addEventListener('click', () => {
    download(editor.value, 'application/json;charset=utf-8', filename.replace(/\.[^.]+$/, '') + '.json');
    toast('JSON source downloaded.');
  });
  $('export').addEventListener('click', () => {
    const result = processSource();
    if (!result.valid) return;
    download(R.exportHTML(result.blocks), 'text/html;charset=utf-8', 'rendered-document.html');
    toast('Standalone HTML document downloaded.');
  });
  preview.addEventListener('click', event => {
    if (event.target.closest('.captured-control[data-role="button"] button')) toast('This captured button has no action or destination in the JSON.');
  });
  for (const width of ['wide', 'narrow']) $(width).addEventListener('click', () => {
    $('preview-scroll').classList.toggle('is-narrow', width === 'narrow');
    $('wide').setAttribute('aria-pressed', String(width === 'wide'));
    $('narrow').setAttribute('aria-pressed', String(width === 'narrow'));
  });

  let restored = false;
  try {
    const draft = JSON.parse(localStorage.getItem(storageKey));
    if (draft && typeof draft.source === 'string' && draft.source.length <= R.LIMITS.characters) {
      editor.value = draft.source;
      filename = typeof draft.filename === 'string' ? draft.filename : 'document.json';
      example.value = draft.example === 'empty' || Object.hasOwn(window.BLOCK_EXAMPLES, draft.example) ? draft.example : 'custom';
      documentExample = example.value;
      restored = true;
    }
  } catch (_) { storageAvailable = false; }
  if (!restored) editor.value = JSON.stringify(window.BLOCK_EXAMPLES.original, null, 2);
  updateEditor(); processSource();
  if (storageAvailable) saveDraft();
  else $('draft-status').textContent = 'Browser storage unavailable · use Save JSON';
  window.addEventListener('pagehide', saveDraft);
})();
