/* Shared route indicator, page transitions, command palette and workspace interactions. */
(() => {
  if (window.__rxPalette && window.__rxPalette.ready) return;
  const runtime = window.__rxPalette = { ready: true, open: false, lastKey: '', lastKeyAt: 0 };
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const company = () => new URLSearchParams(window.location.search).get('company') || 'cloudworks';
  const routeUrl = route => {
    const params = new URLSearchParams();
    params.set('page', route);
    params.set('rx_page', route === 'investigate' ? 'investigation' : route);
    params.set('company', company());
    return '/?' + params.toString();
  };

  const entries = [
    ['Home', 'Return to the RecallX landing page', 'home', 'G H'],
    ['Overview', 'Open the company incident overview', 'overview', 'G O'],
    ['Submit incident', 'Create a sanitized incident record', 'submit', 'G S'],
    ['AI investigation', 'Review hypotheses and historical context', 'investigate', 'G I'],
    ['Memory explorer', 'Search verified company memory', 'memory', 'G M']
  ];

  function updateIndicator() {
    const nav = document.querySelector('.rx-global-nav');
    if (!nav) return;
    const active = nav.querySelector('.rx-nav-link.is-active');
    const indicator = nav.querySelector('.rx-nav-indicator');
    if (!active || !indicator) return;
    const navRect = nav.getBoundingClientRect();
    const activeRect = active.getBoundingClientRect();
    nav.style.setProperty('--nav-left', (activeRect.left - navRect.left) + 'px');
    nav.style.setProperty('--nav-width', activeRect.width + 'px');
    nav.classList.add('rx-indicator-ready');
  }

  function animateRouteChange() {
    const params = new URLSearchParams(window.location.search);
    const route = params.get('page') || window.location.pathname;
    let previous = '';
    try { previous = window.sessionStorage.getItem('rx:last-route') || ''; } catch (_) {}
    try { window.sessionStorage.setItem('rx:last-route', route); } catch (_) {}
    if (!previous || previous === route) return;
    const shell = document.querySelector('.st-key-rx-topbar');
    const main = document.querySelector('[data-testid="stMainBlockContainer"]');
    if (shell && shell.parentElement) {
      const siblings = Array.from(shell.parentElement.children).filter(node => node !== shell);
      siblings.forEach(node => node.classList.add('rx-page-enter'));
    } else if (main) {
      main.classList.add('rx-page-enter');
    }
    window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
  }

  const attachedCards = new WeakSet();
  const attachedButtons = new WeakSet();
  function attachInteractions() {
    if (!reduceMotion && window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
      document.querySelectorAll('.card,.rx-principle-grid article,.rx-signal-card,[data-testid="stVerticalBlockBorderWrapper"]').forEach(card => {
        if (attachedCards.has(card)) return;
        attachedCards.add(card);
        card.addEventListener('pointermove', event => {
          if (event.pointerType === 'touch') return;
          const rect = card.getBoundingClientRect();
          const x = event.clientX - rect.left;
          const y = event.clientY - rect.top;
          const px = x / Math.max(1, rect.width) - .5;
          const py = y / Math.max(1, rect.height) - .5;
          card.style.setProperty('--mx', x + 'px');
          card.style.setProperty('--my', y + 'px');
          if (card.matches('.card,.rx-principle-grid article,.rx-signal-card')) {
            card.style.transform = 'perspective(900px) rotateX(' + (-py * 6).toFixed(2) +
              'deg) rotateY(' + (px * 6).toFixed(2) + 'deg) translateY(-4px)';
          }
        }, { passive: true });
        card.addEventListener('pointerleave', () => {
          card.style.transform = '';
          card.style.removeProperty('--mx');
          card.style.removeProperty('--my');
        }, { passive: true });
      });
    }

    if (!reduceMotion) {
      document.querySelectorAll('.stButton button,.stFormSubmitButton button,.stDownloadButton button').forEach(button => {
        if (attachedButtons.has(button)) return;
        attachedButtons.add(button);
        button.addEventListener('pointermove', event => {
          const rect = button.getBoundingClientRect();
          const dx = event.clientX - (rect.left + rect.width / 2);
          const dy = event.clientY - (rect.top + rect.height / 2);
          const distance = Math.hypot(dx, dy);
          if (distance > 80) return;
          const strength = 1 - distance / 80;
          button.style.transform = 'translate(' + (dx * .08 * strength).toFixed(1) +
            'px,' + (dy * .08 * strength).toFixed(1) + 'px) translateY(-2px)';
        }, { passive: true });
        button.addEventListener('pointerleave', () => { button.style.transform = ''; }, { passive: true });
      });
    }
  }

  const countedMetrics = new WeakSet();
  function animateMetrics() {
    if (reduceMotion) return;
    const observer = new IntersectionObserver(entriesSeen => {
      entriesSeen.forEach(entry => {
        if (!entry.isIntersecting) return;
        const element = entry.target;
        observer.unobserve(element);
        const raw = element.textContent.trim();
        const match = raw.match(/^([0-9,]+)(.*)$/);
        if (!match) return;
        const finalValue = Number(match[1].replace(/,/g, ''));
        if (!Number.isFinite(finalValue) || finalValue <= 0) return;
        const suffix = match[2];
        const duration = 650;
        const start = performance.now();
        const tick = now => {
          const progress = Math.min(1, (now - start) / duration);
          const eased = 1 - Math.pow(1 - progress, 3);
          element.textContent = Math.round(finalValue * eased).toLocaleString() + suffix;
          if (progress < 1) requestAnimationFrame(tick);
        };
        requestAnimationFrame(tick);
      });
    }, { threshold: .35 });
    document.querySelectorAll('[data-testid="stMetricValue"]').forEach(element => {
      if (countedMetrics.has(element)) return;
      countedMetrics.add(element);
      observer.observe(element);
    });
  }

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
      const anchor = document.createElement('a');
      anchor.href = routeUrl(item[2]);
      anchor.className = 'rx-command-item' + (index === active ? ' is-active' : '');
      anchor.setAttribute('role', 'option');
      anchor.setAttribute('aria-selected', String(index === active));
      const copy = document.createElement('span');
      const title = document.createElement('strong');
      title.textContent = item[0];
      const description = document.createElement('small');
      description.textContent = item[1];
      copy.append(title, description);
      const shortcut = document.createElement('kbd');
      shortcut.textContent = item[3];
      anchor.append(copy, shortcut);
      anchor.addEventListener('mouseenter', () => { active = index; render(); });
      results.appendChild(anchor);
    });
  };

  const open = () => {
    if (runtime.open) return;
    runtime.open = true;
    shell.hidden = false;
    input.value = '';
    render();
    requestAnimationFrame(() => input.focus());
    document.body.classList.add('rx-command-open');
  };
  const close = () => {
    runtime.open = false;
    shell.hidden = true;
    document.body.classList.remove('rx-command-open');
  };
  const move = amount => {
    if (!visible.length) return;
    active = (active + amount + visible.length) % visible.length;
    render();
    results.querySelector('.is-active')?.scrollIntoView({ block: 'nearest' });
  };

  input.addEventListener('input', () => { active = 0; render(); });
  shell.querySelector('.rx-command-close').addEventListener('click', close);
  shell.addEventListener('click', event => { if (event.target === shell) close(); });
  input.addEventListener('keydown', event => {
    if (event.key === 'ArrowDown') { event.preventDefault(); move(1); }
    if (event.key === 'ArrowUp') { event.preventDefault(); move(-1); }
    if (event.key === 'Escape') { event.preventDefault(); close(); }
    if (event.key === 'Enter' && visible[active]) window.location.href = routeUrl(visible[active][2]);
  });
  document.addEventListener('keydown', event => {
    const target = event.target;
    const editing = target && (target.matches('input, textarea, select') || target.isContentEditable);
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
      event.preventDefault();
      runtime.open ? close() : open();
      return;
    }
    if (runtime.open) {
      if (event.key === 'Escape') close();
      return;
    }
    if (event.key === '/' && !editing) {
      event.preventDefault();
      document.querySelector('input[placeholder*="Search"],input[type="search"]')?.focus();
      return;
    }
    if (editing) return;
    const now = Date.now();
    if (event.key.toLowerCase() === 'g') {
      runtime.lastKey = 'g';
      runtime.lastKeyAt = now;
      return;
    }
    if (runtime.lastKey === 'g' && now - runtime.lastKeyAt < 900) {
      const route = { h:'home', o:'overview', s:'submit', i:'investigate', m:'memory' }[event.key.toLowerCase()];
      runtime.lastKey = '';
      if (route) window.location.href = routeUrl(route);
    } else {
      runtime.lastKey = '';
    }
  });

  const observer = new MutationObserver(() => {
    updateIndicator();
    attachInteractions();
    animateMetrics();
  });
  observer.observe(document.body, { childList: true, subtree: true });
  window.addEventListener('resize', updateIndicator, { passive: true });
  window.addEventListener('load', () => {
    updateIndicator();
    attachInteractions();
    animateMetrics();
    animateRouteChange();
  }, { once: true });

  requestAnimationFrame(() => {
    updateIndicator();
    attachInteractions();
    animateMetrics();
    animateRouteChange();
  });
  runtime.openPalette = open;
  runtime.closePalette = close;
})();
