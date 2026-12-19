/* Home-only scroll reveals, workflow steps, and pointer interactions. */
(() => {
  const root = document.getElementById('recallx-landing-root');
  if (!root || root.dataset.rxInteractionsReady === 'true') return;
  root.dataset.rxInteractionsReady = 'true';

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;

  // Preserve the active company when a Home CTA switches workspace pages.
  const activeCompany = new URLSearchParams(window.location.search).get('company') || 'cloudworks';
  root.querySelectorAll('a[href^="/?page="]').forEach(link => {
    const destination = new URL(link.getAttribute('href'), window.location.origin);
    if (!destination.searchParams.has('company')) {
      destination.searchParams.set('company', activeCompany);
      link.setAttribute('href', destination.pathname + destination.search);
    }
  });

  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (!entry.isIntersecting) return;
      entry.target.classList.add('visible');
      observer.unobserve(entry.target);
    });
  }, { threshold: 0.12, rootMargin: '0px 0px -5% 0px' });
  root.querySelectorAll('.reveal').forEach(element => observer.observe(element));

  if (finePointer && !reduceMotion) {
    root.querySelectorAll('.card,.rx-principle-grid article,.rx-signal-card,.step').forEach(card => {
      card.addEventListener('pointermove', event => {
        if (event.pointerType === 'touch') return;
        const rect = card.getBoundingClientRect();
        const x = event.clientX - rect.left;
        const y = event.clientY - rect.top;
        const px = x / Math.max(1, rect.width) - .5;
        const py = y / Math.max(1, rect.height) - .5;
        card.style.setProperty('--mx', x + 'px');
        card.style.setProperty('--my', y + 'px');
        card.style.transform =
          'perspective(900px) rotateX(' + (-py * 6).toFixed(2) +
          'deg) rotateY(' + (px * 6).toFixed(2) + 'deg) translateY(-4px)';
      }, { passive: true });
      card.addEventListener('pointerleave', () => {
        card.style.transform = '';
        card.style.removeProperty('--mx');
        card.style.removeProperty('--my');
      }, { passive: true });
    });

    root.querySelectorAll('a.btn').forEach(button => {
      button.addEventListener('pointermove', event => {
        const rect = button.getBoundingClientRect();
        const dx = event.clientX - (rect.left + rect.width / 2);
        const dy = event.clientY - (rect.top + rect.height / 2);
        const distance = Math.hypot(dx, dy);
        if (distance > 80) return;
        const strength = Math.max(0, 1 - distance / 80);
        button.style.transform =
          'translate(' + (dx * .10 * strength).toFixed(1) + 'px,' +
          (dy * .10 * strength).toFixed(1) + 'px) translateY(-2px)';
      }, { passive: true });
      button.addEventListener('pointerleave', () => { button.style.transform = ''; }, { passive: true });
    });
  }

  const stageCopy = [
    ['01 — Incident submitted', 'An engineer records the affected service, company context and supporting logs. Sensitive values are sanitized before analysis.'],
    ['02 — AI investigation', 'RecallX analyzes sanitized evidence and can retrieve relevant history from the correct company memory bank.'],
    ['03 — Engineer verification', 'An engineer reviews the hypotheses, checks the evidence and records whether a recommended action actually worked.'],
    ['04 — Memory retained', 'Verified outcomes are retained as reusable engineering knowledge. Failed or rejected recommendations remain distinguishable.'],
    ['05 — Future recall', 'When a similar incident appears, RecallX can surface relevant verified history to help the next investigation start with context.']
  ];
  const stageButtons = Array.from(root.querySelectorAll('.step[data-stage]'));
  const detail = root.querySelector('.step-detail');
  const progress = root.querySelector('.step-track-progress');
  const updateStepProgress = index => {
    const activeStep = stageButtons[index];
    const track = progress && progress.parentElement;
    if (!activeStep || !track) return;
    const trackRect = track.getBoundingClientRect();
    const stepRect = activeStep.getBoundingClientRect();
    progress.style.left = (stepRect.left - trackRect.left) + 'px';
    progress.style.width = stepRect.width + 'px';
  };

  stageButtons.forEach((button, index) => {
    button.addEventListener('click', () => {
      const entry = stageCopy[index];
      if (!entry) return;
      stageButtons.forEach((other, otherIndex) => {
        const active = otherIndex === index;
        other.classList.toggle('on', active);
        other.setAttribute('aria-pressed', String(active));
      });
      const title = root.querySelector('#stage-title');
      const copy = root.querySelector('#stage-copy');
      const count = root.querySelector('#stage-count');
      if (detail && !reduceMotion) {
        detail.animate(
          [{ opacity: 1, transform: 'translateY(0)' }, { opacity: 0, transform: 'translateY(7px)' }],
          { duration: 120, fill: 'forwards', easing: 'ease-out' }
        ).finished.then(() => {
          title.textContent = entry[0];
          copy.textContent = entry[1];
          if (count) count.textContent = String(index + 1).padStart(2, '0') + ' / 05';
          detail.animate(
            [{ opacity: 0, transform: 'translateY(9px)' }, { opacity: 1, transform: 'translateY(0)' }],
            { duration: 260, fill: 'both', easing: 'cubic-bezier(.22,1,.36,1)' }
          );
        });
      } else {
        title.textContent = entry[0];
        copy.textContent = entry[1];
        if (count) count.textContent = String(index + 1).padStart(2, '0') + ' / 05';
      }
      updateStepProgress(index);
    });
  });
  updateStepProgress(Math.max(0, stageButtons.findIndex(button => button.classList.contains('on'))));
  window.addEventListener('resize', () => {
    const activeIndex = stageButtons.findIndex(button => button.classList.contains('on'));
    updateStepProgress(Math.max(0, activeIndex));
  }, { passive: true });

  const pointerMove = event => {
    if (reduceMotion || event.pointerType === 'touch') return;
    root.style.setProperty('--rx-pointer-x', event.clientX + 'px');
    root.style.setProperty('--rx-pointer-y', event.clientY + 'px');
  };
  root.addEventListener('pointermove', pointerMove, { passive: true });

  const cleanupObserver = new MutationObserver(() => {
    if (root.isConnected) return;
    observer.disconnect();
    cleanupObserver.disconnect();
  });
  cleanupObserver.observe(document.body, { childList: true, subtree: true });
})();
