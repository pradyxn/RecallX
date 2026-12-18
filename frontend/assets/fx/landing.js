
(() => {
  const root = document.getElementById('recallx-landing-root');
  if (!root) return;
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
  const starContext = starCanvas.getContext('2d', { alpha: true });
  const stars = [];
  let viewportWidth = 1;
  let viewportHeight = 1;
  let pixelRatio = Math.min(window.devicePixelRatio || 1, 1.75);

  function resizeStars() {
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

  const modelCanvases = Array.from(root.querySelectorAll('canvas.gl'));
  const modelConfigs = modelCanvases.map((canvas, index) => {
    const configs = [
      { x: 0.46, y: -0.23, z: 0.08, speedX: 0.24, speedY: -0.17, speedZ: 0.11, major: 36, minor: 14 },
      { x: 1.12, y: 0.54, z: -0.28, speedX: -0.18, speedY: 0.13, speedZ: 0.07, major: 25, minor: 10 },
      { x: -0.72, y: 0.92, z: 0.42, speedX: 0.12, speedY: 0.21, speedZ: -0.09, major: 23, minor: 10 }
    ];
    return Object.assign({ canvas: canvas }, configs[Math.min(index, configs.length - 1)]);
  });

  function rotatePoint(u, v, rx, ry, rz) {
    let x = (1 + 0.34 * Math.cos(v)) * Math.cos(u);
    let y = (1 + 0.34 * Math.cos(v)) * Math.sin(u);
    let z = 0.34 * Math.sin(v);
    let temp = y * Math.cos(rx) - z * Math.sin(rx);
    z = y * Math.sin(rx) + z * Math.cos(rx);
    y = temp;
    temp = x * Math.cos(ry) + z * Math.sin(ry);
    z = -x * Math.sin(ry) + z * Math.cos(ry);
    x = temp;
    temp = x * Math.cos(rz) - y * Math.sin(rz);
    y = x * Math.sin(rz) + y * Math.cos(rz);
    x = temp;
    return [x, y, z];
  }

  function drawTorus(model, time) {
    const canvas = model.canvas;
    const rect = canvas.getBoundingClientRect();
    if (rect.width < 2 || rect.height < 2 || rect.bottom < -180 || rect.top > window.innerHeight + 180) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 1.75);
    const width = Math.max(1, Math.round(rect.width * dpr));
    const height = Math.max(1, Math.round(rect.height * dpr));
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    const context = canvas.getContext('2d');
    context.clearRect(0, 0, width, height);
    const scale = Math.min(width, height) * (canvas.id === 'ring' ? 0.365 : 0.34);
    const rx = model.x + time * model.speedX;
    const ry = model.y + time * model.speedY;
    const rz = model.z + time * model.speedZ;
    const faces = [];
    for (let i = 0; i < model.major; i += 1) {
      for (let j = 0; j < model.minor; j += 1) {
        const points = [
          rotatePoint(i * Math.PI * 2 / model.major, j * Math.PI * 2 / model.minor, rx, ry, rz),
          rotatePoint((i + 1) * Math.PI * 2 / model.major, j * Math.PI * 2 / model.minor, rx, ry, rz),
          rotatePoint((i + 1) * Math.PI * 2 / model.major, (j + 1) * Math.PI * 2 / model.minor, rx, ry, rz),
          rotatePoint(i * Math.PI * 2 / model.major, (j + 1) * Math.PI * 2 / model.minor, rx, ry, rz)
        ];
        const a = points[0], b = points[1], d = points[3];
        const e = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
        const f = [d[0] - a[0], d[1] - a[1], d[2] - a[2]];
        const normal = [
          e[1] * f[2] - e[2] * f[1],
          e[2] * f[0] - e[0] * f[2],
          e[0] * f[1] - e[1] * f[0]
        ];
        const length = Math.hypot(normal[0], normal[1], normal[2]) || 1;
        const light = (normal[0] * -0.4 + normal[1] * -0.6 + normal[2] * 0.7) / length;
        const depth = points.reduce((sum, point) => sum + point[2], 0);
        faces.push({ points: points, light: light, depth: depth });
      }
    }
    faces.sort((left, right) => left.depth - right.depth);
    faces.forEach(face => {
      const brightness = Math.abs(face.light);
      const highlight = Math.pow(brightness, 12);
      context.beginPath();
      face.points.forEach((point, index) => {
        const perspective = 3.6 / (3.6 - point[2]);
        const x = width / 2 + point[0] * scale * perspective;
        const y = height / 2 + point[1] * scale * perspective;
        if (index === 0) context.moveTo(x, y);
        else context.lineTo(x, y);
      });
      context.closePath();
      context.fillStyle = 'rgba(' + (20 + highlight * 220) + ',' + (70 + brightness * 160) + ',' + (55 + brightness * 100 + highlight * 80) + ',.84)';
      context.fill();
    });
  }

  function updateStars(delta, time) {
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
      starContext.fillStyle = '#c3bcff';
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
      modelConfigs.forEach(model => drawTorus(model, elapsed));
    }
    animationId = window.requestAnimationFrame(renderFrame);
  }

  function startAnimation() {
    if (reduceMotion) {
      updateStars(0, 0);
      modelConfigs.forEach(model => drawTorus(model, 0));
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

  window.addEventListener('resize', () => {
    resizeStars();
    if (reduceMotion) {
      updateStars(0, 0);
      modelConfigs.forEach(model => drawTorus(model, 0));
    }
  }, { passive: true });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) stopAnimation();
    else startAnimation();
  });
  startAnimation();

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
