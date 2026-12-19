/* One fixed ambient particle canvas shared by Home and every workspace page. */
(() => {
  if (window.__rxParticles && window.__rxParticles.ready) return;

  let doc = document;
  try { doc = window.parent.document; } catch (_) {}
  const existing = doc.getElementById('rx-particle-canvas');
  if (existing) {
    window.__rxParticles = { ready: true, canvas: existing };
    return;
  }

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const canvas = doc.createElement('canvas');
  canvas.id = 'rx-particle-canvas';
  canvas.setAttribute('aria-hidden', 'true');
  Object.assign(canvas.style, {
    position: 'fixed', inset: '0', width: '100vw', height: '100vh',
    zIndex: '0', pointerEvents: 'none'
  });
  doc.body.prepend(canvas);

  const glow = doc.createElement('div');
  glow.id = 'rx-cursor-glow';
  glow.setAttribute('aria-hidden', 'true');
  doc.body.prepend(glow);

  const context = canvas.getContext('2d', { alpha: true });
  const runtime = window.__rxParticles = {
    ready: Boolean(context), canvas, glow, frame: 0, dispose: null
  };
  if (!context) return;

  const count = 120;
  const dots = [];
  let width = Math.max(1, window.innerWidth);
  let height = Math.max(1, window.innerHeight);
  let dpr = Math.min(window.devicePixelRatio || 1, 2);
  let mouseX = -1000, mouseY = -1000;
  let smoothX = mouseX, smoothY = mouseY;
  let scrollOffset = window.scrollY || 0;
  let lastFrame = 0;
  let elapsed = 0;

  const random = (min, max) => min + Math.random() * (max - min);
  function resize() {
    width = Math.max(1, window.innerWidth);
    height = Math.max(1, window.innerHeight);
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    context.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (!dots.length) {
      for (let i = 0; i < count; i += 1) {
        dots.push({
          x: random(0, width), y: random(0, height),
          vx: random(-4.2, 4.2), vy: random(-5.5, 2.5),
          radius: random(.5, 1.8), phase: random(0, Math.PI * 2),
          speed: random(.35, 1.0), green: Math.random() > .28
        });
      }
    }
  }

  function render(delta = 0, time = 0) {
    context.clearRect(0, 0, width, height);
    const px = smoothX;
    const py = smoothY;
    const scrollShift = (scrollOffset % Math.max(1, height)) * -.012;

    for (const dot of dots) {
      if (!reduceMotion) {
        dot.x += dot.vx * delta;
        dot.y += dot.vy * delta;
        if (dot.x < -8) dot.x = width + 8;
        if (dot.x > width + 8) dot.x = -8;
        if (dot.y < -8) dot.y = height + 8;
        if (dot.y > height + 8) dot.y = -8;
      }

      let x = dot.x;
      let y = (dot.y + scrollShift + height) % height;
      const dx = x - px;
      const dy = y - py;
      const distance = Math.hypot(dx, dy);
      if (!reduceMotion && distance < 140) {
        const force = (1 - distance / 140) * 18 * delta;
        x += (dx / (distance || 1)) * force;
        y += (dy / (distance || 1)) * force;
      }

      const twinkle = reduceMotion ? .56 : (.36 + .34 * (0.5 + .5 * Math.sin(time * dot.speed + dot.phase)));
      const proximity = distance < 140 ? (1 - distance / 140) * .42 : 0;
      context.beginPath();
      context.fillStyle = dot.green
        ? 'rgba(124,227,90,' + Math.min(.95, twinkle + proximity) + ')'
        : 'rgba(232,245,234,' + Math.min(.85, twinkle * .8 + proximity * .5) + ')';
      context.shadowColor = dot.green ? 'rgba(124,227,90,.5)' : 'rgba(232,245,234,.3)';
      context.shadowBlur = distance < 140 ? 9 : 3;
      context.arc(x, y, dot.radius + proximity * .7, 0, Math.PI * 2);
      context.fill();
    }

    if (!reduceMotion && px > -500) {
      context.shadowBlur = 0;
      for (let i = 0; i < dots.length; i += 1) {
        const a = dots[i];
        const ax = a.x;
        const ay = (a.y + scrollShift + height) % height;
        const da = Math.hypot(ax - px, ay - py);
        if (da > 140) continue;
        for (let j = i + 1; j < dots.length; j += 1) {
          const b = dots[j];
          const bx = b.x;
          const by = (b.y + scrollShift + height) % height;
          const db = Math.hypot(bx - px, by - py);
          if (db > 140) continue;
          const between = Math.hypot(ax - bx, ay - by);
          if (between < 82) {
            context.strokeStyle = 'rgba(124,227,90,' + ((1 - between / 82) * .10) + ')';
            context.lineWidth = .6;
            context.beginPath();
            context.moveTo(ax, ay);
            context.lineTo(bx, by);
            context.stroke();
          }
        }
      }
    }
    context.shadowBlur = 0;
  }

  function tick(timestamp) {
    if (doc.hidden) { runtime.frame = 0; return; }
    const delta = lastFrame ? Math.min((timestamp - lastFrame) / 1000, .04) : .016;
    lastFrame = timestamp;
    elapsed += delta;
    smoothX += (mouseX - smoothX) * .075;
    smoothY += (mouseY - smoothY) * .075;
    render(delta, elapsed);
    runtime.frame = window.requestAnimationFrame(tick);
  }
  function start() {
    if (reduceMotion) { render(0, 0); return; }
    if (!doc.hidden && !runtime.frame) {
      lastFrame = 0;
      runtime.frame = window.requestAnimationFrame(tick);
    }
  }
  function stop() {
    if (runtime.frame) window.cancelAnimationFrame(runtime.frame);
    runtime.frame = 0;
  }
  const onPointer = event => {
    if (reduceMotion) return;
    mouseX = event.clientX;
    mouseY = event.clientY;
    doc.body.classList.add('rx-pointer-active');
    glow.style.setProperty('--rx-cursor-x', mouseX + 'px');
    glow.style.setProperty('--rx-cursor-y', mouseY + 'px');
  };
  const onPointerLeave = () => {
    mouseX = mouseY = -1000;
    doc.body.classList.remove('rx-pointer-active');
  };
  const onScroll = () => { scrollOffset = window.scrollY || 0; };
  const onResize = () => { resize(); if (reduceMotion) render(0, 0); };
  const onVisibility = () => { if (doc.hidden) stop(); else start(); };

  resize();
  window.addEventListener('pointermove', onPointer, { passive: true });
  window.addEventListener('pointerleave', onPointerLeave, { passive: true });
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onResize, { passive: true });
  doc.addEventListener('visibilitychange', onVisibility);
  start();

  runtime.dispose = () => {
    stop();
    window.removeEventListener('pointermove', onPointer);
    window.removeEventListener('pointerleave', onPointerLeave);
    window.removeEventListener('scroll', onScroll);
    window.removeEventListener('resize', onResize);
    doc.removeEventListener('visibilitychange', onVisibility);
    canvas.remove();
    glow.remove();
    runtime.ready = false;
  };
})();
