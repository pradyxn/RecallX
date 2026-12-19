
(() => {
  const root = document.getElementById('recallx-landing-root');
  if (!root || window.__rxLandingRoot === root) return;
  if (typeof window.__rxLandingCleanup === 'function') window.__rxLandingCleanup();
  window.__rxLandingRoot = root;
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const stage = root.querySelector('#stage');
  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.12 });
  root.querySelectorAll('.reveal').forEach(element => observer.observe(element));

  const onPointerMove = event => {
    if (reduceMotion || event.pointerType === 'touch') return;
    root.classList.add('rx-pointer-active');
    root.style.setProperty('--rx-pointer-x', event.clientX + 'px');
    root.style.setProperty('--rx-pointer-y', event.clientY + 'px');
  };
  const onPointerLeave = () => {
    root.classList.remove('rx-pointer-active');
    root.style.removeProperty('--rx-pointer-x');
    root.style.removeProperty('--rx-pointer-y');
  };
  if (!reduceMotion) {
    root.addEventListener('pointermove', onPointerMove, { passive: true });
    root.addEventListener('pointerleave', onPointerLeave, { passive: true });
  }

  if (!reduceMotion && stage) {
    stage.addEventListener('pointermove', event => {
      const rect = stage.getBoundingClientRect();
      const px = (event.clientX - rect.left) / rect.width - 0.5;
      const py = (event.clientY - rect.top) / rect.height - 0.5;
      stage.style.transform = 'perspective(1400px) rotateX(' + (-py * 4).toFixed(2) + 'deg) rotateY(' + (px * 5).toFixed(2) + 'deg)';
    });
    stage.addEventListener('pointerleave', () => { stage.style.transform = ''; });
    root.querySelectorAll('.card').forEach(card => {
      card.addEventListener('pointermove', event => {
        const rect = card.getBoundingClientRect();
        card.style.setProperty('--x', (event.clientX - rect.left) + 'px');
        card.style.setProperty('--y', (event.clientY - rect.top) + 'px');
      });
      card.addEventListener('pointerleave', () => {
        card.style.removeProperty('--x');
        card.style.removeProperty('--y');
      });
    });
  }

  const starCanvas = root.querySelector('#dust');
  const starContext = starCanvas && typeof starCanvas.getContext === 'function'
    ? starCanvas.getContext('2d', { alpha: true })
    : null;
  const stars = [];
  let viewportWidth = 1;
  let viewportHeight = 1;
  let pixelRatio = Math.min(window.devicePixelRatio || 1, 1.75);

  function resizeStars() {
    if (!starCanvas || !starContext) return;
    const oldWidth = viewportWidth;
    const oldHeight = viewportHeight;
    viewportWidth = Math.max(1, window.innerWidth);
    viewportHeight = Math.max(1, window.innerHeight);
    pixelRatio = Math.min(window.devicePixelRatio || 1, 1.75);
    starCanvas.width = Math.round(viewportWidth * pixelRatio);
    starCanvas.height = Math.round(viewportHeight * pixelRatio);
    starContext.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
    if (!stars.length) {
      for (let index = 0; index < 112; index += 1) {
        stars.push({
          x: Math.random() * viewportWidth,
          y: Math.random() * viewportHeight,
          radius: 0.45 + Math.random() * 1.15,
          vx: (Math.random() - 0.5) * (2 + Math.random() * 4),
          vy: -(16 + Math.random() * 20),
          phase: Math.random() * Math.PI * 2,
          pulse: 0.35 + Math.random() * 1.1
        });
      }
    } else {
      const sx = viewportWidth / oldWidth;
      const sy = viewportHeight / oldHeight;
      stars.forEach(star => { star.x *= sx; star.y *= sy; });
    }
  }

  function updateStars(delta, time) {
    if (!starContext) return;
    starContext.clearRect(0, 0, viewportWidth, viewportHeight);
    stars.forEach(star => {
      star.x += star.vx * delta;
      star.y += star.vy * delta;
      if (star.x < -5) star.x = viewportWidth + 5;
      if (star.x > viewportWidth + 5) star.x = -5;
      if (star.y < -8) {
        star.y = viewportHeight + 8;
        star.x = Math.random() * viewportWidth;
      }
      const opacity = 0.22 + (0.46 * (0.5 + 0.5 * Math.sin(time * star.pulse + star.phase)));
      starContext.globalAlpha = opacity;
      starContext.fillStyle = '#b5f58a';
      starContext.beginPath();
      starContext.arc(star.x, star.y, star.radius, 0, Math.PI * 2);
      starContext.fill();
    });
    starContext.globalAlpha = 1;
  }

  resizeStars();
  let lastFrame = 0;
  let elapsed = 0;
  let animationId = 0;
  const frameInterval = 1000 / 30;

  function renderFrame(timestamp) {
    if (document.hidden) {
      animationId = 0;
      return;
    }
    if (timestamp - lastFrame >= frameInterval) {
      const delta = lastFrame ? Math.min((timestamp - lastFrame) / 1000, 0.05) : 0.033;
      lastFrame = timestamp;
      elapsed += delta;
      updateStars(delta, elapsed);
    }
    animationId = window.requestAnimationFrame(renderFrame);
  }

  function startAnimation() {
    if (!starContext) return;
    if (reduceMotion) {
      updateStars(0, 0);
      return;
    }
    if (!document.hidden && !animationId) {
      lastFrame = 0;
      animationId = window.requestAnimationFrame(renderFrame);
    }
  }

  function stopAnimation() {
    if (animationId) window.cancelAnimationFrame(animationId);
    animationId = 0;
  }

  const onResize = () => {
    resizeStars();
    if (reduceMotion) updateStars(0, 0);
  };
  const onVisibilityChange = () => {
    if (document.hidden) stopAnimation();
    else startAnimation();
  };
  window.addEventListener('resize', onResize, { passive: true });
  document.addEventListener('visibilitychange', onVisibilityChange);
  startAnimation();

  const removalObserver = new MutationObserver(() => {
    if (root.isConnected) return;
    if (typeof window.__rxLandingCleanup === 'function') window.__rxLandingCleanup();
  });
  removalObserver.observe(document.body, { childList: true, subtree: true });
  window.__rxLandingCleanup = () => {
    stopAnimation();
    observer.disconnect();
    removalObserver.disconnect();
    root.removeEventListener('pointermove', onPointerMove);
    root.removeEventListener('pointerleave', onPointerLeave);
    window.removeEventListener('resize', onResize);
    document.removeEventListener('visibilitychange', onVisibilityChange);
    if (window.__rxLandingRoot === root) window.__rxLandingRoot = null;
    window.__rxLandingCleanup = null;
  };

  // Section links scroll within the landing page. Product links use ordinary
  // target=_top anchors so the browser performs a real top-level navigation.
  root.querySelectorAll('nav a[href^="#"]').forEach(link => {
    link.addEventListener('click', event => {
      const target = root.querySelector(link.getAttribute('href'));
      if (!target) return;
      event.preventDefault();
      target.scrollIntoView({
        behavior: reduceMotion ? 'auto' : 'smooth',
        block: 'start'
      });
    });
  });

  const stageCopy = [
    ['01 — Incident submitted', 'An engineer records the affected service, company context and supporting logs. Sensitive values are sanitized before analysis.'],
    ['02 — AI investigation', 'RecallX analyzes sanitized evidence and can retrieve relevant history from the correct company memory bank.'],
    ['03 — Engineer verification', 'An engineer reviews the hypotheses, checks the evidence and records whether a recommended action actually worked.'],
    ['04 — Memory retained', 'Verified outcomes are retained as reusable engineering knowledge. Failed or rejected recommendations remain distinguishable.'],
    ['05 — Future recall', 'When a similar incident appears, RecallX can surface relevant verified history to help the next investigation start with context.']
  ];
  root.querySelectorAll('.step[data-stage]').forEach(button => {
    button.addEventListener('click', () => {
      const index = Number(button.dataset.stage);
      const entry = stageCopy[index];
      if (!entry) return;
      root.querySelectorAll('.step[data-stage]').forEach((other, otherIndex) => {
        const active = otherIndex === index;
        other.classList.toggle('on', active);
        other.setAttribute('aria-pressed', String(active));
      });
      root.querySelector('#stage-title').textContent = entry[0];
      root.querySelector('#stage-copy').textContent = entry[1];
    });
  });
})();
