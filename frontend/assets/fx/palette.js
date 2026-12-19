/* Keyboard-first page navigation; safe to initialise once across Streamlit reruns. */
(() => {
  if (window.__rxPalette) return;
  const palette = window.__rxPalette = { open: false, lastKey: '', lastKeyAt: 0 };
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const entries = [
    ['Overview', 'Open incident overview', '/?rx_page=overview', 'G O'],
    ['Submit incident', 'Create a sanitized incident record', '/?rx_page=submit', 'G S'],
    ['AI investigation', 'Review hypotheses and historical context', '/?rx_page=investigation', 'G I'],
    ['Memory explorer', 'Search verified company memory', '/?rx_page=memory', 'G M'],
    ['Home', 'Return to the RecallX landing page', '/', 'G H']
  ];
  const shell = document.createElement('div');
  shell.className = 'rx-command-backdrop';
  shell.hidden = true;
  shell.innerHTML = `
    <section class="rx-command-dialog" role="dialog" aria-modal="true" aria-label="RecallX command palette">
      <div class="rx-command-head">
        <span class="rx-command-eyebrow">RECALLX / COMMAND</span>
        <button type="button" class="rx-command-close" aria-label="Close command palette">ESC</button>
      </div>
      <label class="rx-command-search-label" for="rx-command-search">Jump to a workspace</label>
      <input id="rx-command-search" class="rx-command-search" type="search" placeholder="Search pages and actions…" autocomplete="off" />
      <div class="rx-command-results" role="listbox" aria-label="Available commands"></div>
      <div class="rx-command-foot"><span>↑ ↓ Navigate</span><span>Enter Open</span><span>Ctrl / ⌘ K Close</span></div>
    </section>`;
  document.body.appendChild(shell);
  const input = shell.querySelector('.rx-command-search');
  const results = shell.querySelector('.rx-command-results');
  let active = 0;
  let visible = [];

  const render = () => {
    const query = input.value.trim().toLowerCase();
    visible = entries.filter(item => (item[0] + ' ' + item[1]).toLowerCase().includes(query));
    if (!visible.length) {
      results.innerHTML = '<p class="rx-command-empty">No matching destination.</p>';
      active = 0;
      return;
    }
    active = Math.min(active, visible.length - 1);
    results.innerHTML = '';
    visible.forEach((item, index) => {
      const button = document.createElement('a');
      button.href = item[2];
      button.className = 'rx-command-item' + (index === active ? ' is-active' : '');
      button.setAttribute('role', 'option');
      button.setAttribute('aria-selected', String(index === active));
      const copy = document.createElement('span');
      const title = document.createElement('strong');
      title.textContent = item[0];
      const description = document.createElement('small');
      description.textContent = item[1];
      copy.append(title, description);
      const shortcut = document.createElement('kbd');
      shortcut.textContent = item[3];
      button.append(copy, shortcut);
      button.addEventListener('mouseenter', () => { active = index; render(); });
      results.appendChild(button);
    });
  };

  const open = () => {
    if (palette.open) return;
    palette.open = true;
    shell.hidden = false;
    input.value = '';
    render();
    requestAnimationFrame(() => input.focus());
    document.body.classList.add('rx-command-open');
  };
  const close = () => {
    palette.open = false;
    shell.hidden = true;
    document.body.classList.remove('rx-command-open');
  };
  const move = amount => {
    if (!visible.length) return;
    active = (active + amount + visible.length) % visible.length;
    render();
    const selected = results.querySelector('.is-active');
    if (selected) selected.scrollIntoView({ block: 'nearest' });
  };
  input.addEventListener('input', () => { active = 0; render(); });
  shell.querySelector('.rx-command-close').addEventListener('click', close);
  shell.addEventListener('click', event => { if (event.target === shell) close(); });
  input.addEventListener('keydown', event => {
    if (event.key === 'ArrowDown') { event.preventDefault(); move(1); }
    if (event.key === 'ArrowUp') { event.preventDefault(); move(-1); }
    if (event.key === 'Escape') { event.preventDefault(); close(); }
    if (event.key === 'Enter' && visible[active]) window.location.href = visible[active][2];
  });
  document.addEventListener('keydown', event => {
    const target = event.target;
    const editing = target && (target.matches('input, textarea, select') || target.isContentEditable);
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
      event.preventDefault();
      palette.open ? close() : open();
      return;
    }
    if (palette.open) {
      if (event.key === 'Escape') close();
      return;
    }
    if (event.key === '/' && !editing) {
      event.preventDefault();
      const search = document.querySelector('input[placeholder*="Search"], input[placeholder*="search"], input[type="search"]');
      if (search) search.focus();
      return;
    }
    if (editing) return;
    const now = Date.now();
    if (event.key.toLowerCase() === 'g') {
      palette.lastKey = 'g';
      palette.lastKeyAt = now;
      return;
    }
    if (palette.lastKey === 'g' && now - palette.lastKeyAt < 900) {
      const target = { o: '/?rx_page=overview', s: '/?rx_page=submit', i: '/?rx_page=investigation', m: '/?rx_page=memory', h: '/' }[event.key.toLowerCase()];
      palette.lastKey = '';
      if (target) window.location.href = target;
    } else {
      palette.lastKey = '';
    }
  });
  palette.openPalette = open;
  palette.closePalette = close;
})();
