/* Persistent RecallX ambient memory core. Pinned Three.js r160; graceful CSS fallback. */
(() => {
  if (window.__rxFx) return;
  const fx = window.__rxFx = { ready: false, renderer: null, frame: 0, disposed: false };
  const reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const mobile = window.matchMedia && window.matchMedia('(max-width: 760px)').matches;
  if (reduceMotion || !window.WebGLRenderingContext) return;

  const boot = () => {
    if (fx.ready || fx.disposed || !window.THREE) return;
    const THREE = window.THREE;
    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ alpha: true, antialias: false, powerPreference: 'low-power' });
    } catch (_) {
      return;
    }
    fx.renderer = renderer;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, mobile ? 1 : 1.5));
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.domElement.setAttribute('aria-hidden', 'true');
    Object.assign(renderer.domElement.style, {
      position: 'fixed', inset: '0', width: '100%', height: '100%',
      zIndex: '0', pointerEvents: 'none', opacity: mobile ? '.18' : '.38'
    });
    document.body.prepend(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, .1, 100);
    camera.position.set(0, 0, 8.8);
    const count = mobile ? 4000 : 14000;
    const positions = new Float32Array(count * 3);
    const targets = new Float32Array(count * 3);
    const sizes = new Float32Array(count);
    const phases = new Float32Array(count);

    const page = (location.pathname + location.search + document.body.innerText.slice(0, 900)).toLowerCase();
    const shape = page.includes('submit') ? 'funnel' :
      page.includes('investigation') ? 'network' :
      page.includes('memory') ? 'cluster' :
      page.includes('overview') ? 'ring' : 'core';
    fx.ready = true;
    fx.pageShape = shape;

    for (let i = 0; i < count; i += 1) {
      const u = Math.random() * Math.PI * 2;
      const v = Math.acos(2 * Math.random() - 1);
      const radius = 1.05 + Math.random() * .72;
      const x = radius * Math.sin(v) * Math.cos(u);
      const y = radius * Math.sin(v) * Math.sin(u);
      const z = radius * Math.cos(v);
      positions.set([x, y, z], i * 3);
      let tx = x, ty = y, tz = z;
      const angle = (i / count) * Math.PI * 2;
      if (shape === 'ring' || shape === 'core') {
        const r = shape === 'ring' ? 1.42 : 1.05 + Math.random() * .46;
        tx = Math.cos(angle) * r;
        ty = Math.sin(angle) * r;
        tz = (Math.random() - .5) * (shape === 'ring' ? .11 : .85);
      } else if (shape === 'funnel') {
        const r = .24 + (i / count) * 1.42;
        tx = Math.cos(angle * 5) * r;
        ty = (i / count - .5) * 2.8;
        tz = Math.sin(angle * 5) * r;
      } else if (shape === 'network') {
        const arm = i % 5;
        const a = (arm / 5) * Math.PI * 2;
        const d = .3 + Math.random() * 1.55;
        tx = Math.cos(a) * d + (Math.random() - .5) * .2;
        ty = Math.sin(a) * d + (Math.random() - .5) * .2;
        tz = (Math.random() - .5) * .65;
      } else {
        const cluster = i % 4;
        const a = cluster * Math.PI / 2;
        const d = .28 + Math.random() * .58;
        tx = Math.cos(a) * 1.08 + Math.cos(angle) * d;
        ty = Math.sin(a) * .72 + Math.sin(angle) * d;
        tz = (Math.random() - .5) * .6;
      }
      targets.set([tx, ty, tz], i * 3);
      sizes[i] = .55 + Math.random() * 1.25;
      phases[i] = Math.random() * Math.PI * 2;
    }

    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    geometry.setAttribute('aTarget', new THREE.BufferAttribute(targets, 3));
    geometry.setAttribute('aSize', new THREE.BufferAttribute(sizes, 1));
    geometry.setAttribute('aPhase', new THREE.BufferAttribute(phases, 1));

    const material = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      uniforms: {
        uTime: { value: 0 },
        uMouse: { value: new THREE.Vector3(5, 5, 0) },
        uTint: { value: new THREE.Color(shape === 'cluster' ? '#55d993' : '#6dc920') }
      },
      vertexShader: `
        uniform float uTime;
        uniform vec3 uMouse;
        attribute vec3 aTarget;
        attribute float aSize;
        attribute float aPhase;
        varying float vAlpha;
        void main() {
          float morph = .72 + .10 * sin(uTime * .17);
          vec3 p = mix(position, aTarget, morph);
          float wave = sin(uTime * .36 + aPhase + p.y * 2.5) * .045;
          p += normalize(p + .001) * wave;
          float distanceToMouse = distance(p.xy, uMouse.xy);
          float force = exp(-distanceToMouse * 2.7) * .18;
          p.xy += normalize(p.xy - uMouse.xy + .0001) * force;
          float rotation = uTime * .055;
          p.xz = mat2(cos(rotation), -sin(rotation), sin(rotation), cos(rotation)) * p.xz;
          vec4 mvPosition = modelViewMatrix * vec4(p, 1.0);
          gl_Position = projectionMatrix * mvPosition;
          gl_PointSize = aSize * (190.0 / max(1.0, -mvPosition.z));
          vAlpha = smoothstep(9.0, 1.2, -mvPosition.z) * (.44 + .34 * sin(aPhase + uTime * .55));
        }`,
      fragmentShader: `
        uniform vec3 uTint;
        varying float vAlpha;
        void main() {
          float d = distance(gl_PointCoord, vec2(.5));
          float glow = smoothstep(.5, .06, d);
          if (glow < .015) discard;
          gl_FragColor = vec4(uTint, glow * vAlpha);
        }`
    });
    const points = new THREE.Points(geometry, material);
    points.position.set(.0, -.15, 0);
    points.scale.setScalar(mobile ? .64 : 1.0);
    scene.add(points);

    let mouseX = 5, mouseY = 5, smoothX = 5, smoothY = 5;
    const onPointer = event => {
      mouseX = (event.clientX / Math.max(1, window.innerWidth) - .5) * 4.8;
      mouseY = -((event.clientY / Math.max(1, window.innerHeight) - .5) * 3.4);
    };
    window.addEventListener('pointermove', onPointer, { passive: true });

    let last = 0;
    const frameMs = 1000 / (navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 4 ? 30 : 30);
    const tick = now => {
      if (fx.disposed || document.hidden) { fx.frame = 0; return; }
      if (now - last >= frameMs) {
        last = now;
        const t = now * .001;
        smoothX += (mouseX - smoothX) * .035;
        smoothY += (mouseY - smoothY) * .035;
        material.uniforms.uTime.value = t;
        material.uniforms.uMouse.value.set(smoothX, smoothY, 0);
        points.rotation.x += (-smoothY * .012 - points.rotation.x) * .018;
        points.rotation.y += (smoothX * .012 - points.rotation.y) * .018;
        renderer.render(scene, camera);
      }
      fx.frame = requestAnimationFrame(tick);
    };
    const resize = () => {
      const w = Math.max(1, window.innerWidth), h = Math.max(1, window.innerHeight);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, w < 760 ? 1 : 1.5));
      renderer.setSize(w, h);
    };
    let resizeQueued = false;
    const onResize = () => {
      if (resizeQueued) return;
      resizeQueued = true;
      requestAnimationFrame(() => { resizeQueued = false; resize(); });
    };
    const onVisibility = () => {
      if (document.hidden) {
        if (fx.frame) cancelAnimationFrame(fx.frame);
        fx.frame = 0;
      } else if (!fx.frame) {
        last = 0;
        fx.frame = requestAnimationFrame(tick);
      }
    };
    window.addEventListener('resize', onResize, { passive: true });
    document.addEventListener('visibilitychange', onVisibility);
    const routeObserver = new MutationObserver(() => {
      const text = (location.pathname + location.search + document.body.innerText.slice(0, 900)).toLowerCase();
      const nextShape = text.includes('investigation') ? 'network' :
        text.includes('memory') ? 'cluster' :
        text.includes('submit') ? 'funnel' :
        text.includes('overview') ? 'ring' : 'core';
      if (fx.pageShape === nextShape) return;
      fx.pageShape = nextShape;
      for (let i = 0; i < count; i += 1) {
        const angle = (i / count) * Math.PI * 2;
        let tx = 0, ty = 0, tz = 0;
        if (nextShape === 'ring') {
          const radius = 1.42 + (Math.random() - .5) * .06;
          tx = Math.cos(angle) * radius; ty = Math.sin(angle) * radius; tz = (Math.random() - .5) * .12;
        } else if (nextShape === 'funnel') {
          const radius = .24 + (i / count) * 1.42;
          tx = Math.cos(angle * 5) * radius; ty = (i / count - .5) * 2.8; tz = Math.sin(angle * 5) * radius;
        } else if (nextShape === 'network') {
          const arm = i % 5, a = arm / 5 * Math.PI * 2, d = .3 + Math.random() * 1.55;
          tx = Math.cos(a) * d; ty = Math.sin(a) * d; tz = (Math.random() - .5) * .65;
        } else if (nextShape === 'cluster') {
          const cluster = i % 4, a = cluster * Math.PI / 2, d = .28 + Math.random() * .58;
          tx = Math.cos(a) * 1.08 + Math.cos(angle) * d; ty = Math.sin(a) * .72 + Math.sin(angle) * d; tz = (Math.random() - .5) * .6;
        } else {
          const radius = 1.05 + Math.random() * .46;
          tx = Math.cos(angle) * radius; ty = Math.sin(angle) * radius; tz = (Math.random() - .5) * .85;
        }
        targets.set([tx, ty, tz], i * 3);
      }
      geometry.attributes.aTarget.needsUpdate = true;
      material.uniforms.uTint.value.set(nextShape === 'cluster' ? '#55d993' : '#6dc920');
    });
    routeObserver.observe(document.body, { childList: true, subtree: true, characterData: true });
    fx.dispose = () => {
      fx.disposed = true;
      if (fx.frame) cancelAnimationFrame(fx.frame);
      window.removeEventListener('pointermove', onPointer);
      window.removeEventListener('resize', onResize);
      document.removeEventListener('visibilitychange', onVisibility);
      routeObserver.disconnect();
      geometry.dispose(); material.dispose(); renderer.dispose();
      renderer.domElement.remove();
    };
    fx.frame = requestAnimationFrame(tick);
  };

  const script = document.createElement('script');
  script.src = 'https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.min.js';
  script.async = true;
  script.onload = boot;
  script.onerror = () => { fx.ready = false; };
  document.head.appendChild(script);

  const motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
  if (motionQuery.addEventListener) {
    motionQuery.addEventListener('change', event => {
      if (event.matches && fx.dispose) fx.dispose();
    });
  }
})();
