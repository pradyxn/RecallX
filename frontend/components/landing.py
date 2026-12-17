"""Immersive RecallX marketing-style overview, embedded as a self-contained page."""
from __future__ import annotations

import re

import streamlit as st


LANDING_HTML = r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Inter:wght@400;500;600;700&family=Oxanium:wght@400;500;600;700&display=swap');
*{box-sizing:border-box;margin:0}html{scroll-behavior:auto;overflow-x:hidden;scroll-padding-top:88px}body{background:#070816;color:#f4f3ff;font:16px/1.68 'Inter',-apple-system,BlinkMacSystemFont,sans-serif;overflow-x:hidden}body>*:not(#dust){position:relative;z-index:1}
a{color:inherit;text-decoration:none}a:focus-visible{outline:2px solid #a78bfa;outline-offset:3px}
.wrap{max-width:1080px;margin:auto;padding:0 22px}p{color:#aaa9ca}
nav{position:sticky;top:14px;z-index:9;display:flex;justify-content:space-between;align-items:center;gap:18px;margin:14px auto;width:min(860px,calc(100% - 28px));padding:7px 8px 7px 22px;border:1px solid rgba(179,164,255,.28);border-radius:99px;background:rgba(16,18,44,.78);backdrop-filter:blur(22px) saturate(150%);box-shadow:0 10px 40px rgba(5,6,24,.38),inset 0 1px rgba(255,255,255,.09);font-size:14px}
nav b{letter-spacing:.04em}.links{display:flex;gap:26px;color:#aaa9ca}.links a:hover{color:#fff}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:54px;padding:0 27px;border-radius:99px;border:1px solid #34365f;font-weight:650;font-size:15px;letter-spacing:.01em;transition:transform .22s ease,border-color .22s ease,box-shadow .22s ease}.btn:hover{transform:translateY(-2px);box-shadow:0 9px 28px #8876ff22}
.btn.p{background:linear-gradient(115deg,#9b8cff,#67e8f9);border-color:rgba(205,198,255,.72);color:#100d28;font-weight:700;box-shadow:0 8px 30px rgba(132,112,255,.26)}.btn:hover{border-color:#d8d0ff}
.hero{text-align:center;padding:84px 0 0;position:relative}
h1{font-family:'Oxanium','Arial Narrow',sans-serif;font-size:clamp(50px,7.6vw,96px);font-weight:650;text-transform:uppercase;letter-spacing:-.035em;line-height:.98}h1 span{color:#b7a7ff}
.hero p{max-width:56ch;margin:22px auto 30px}.cta{display:flex;gap:12px;justify-content:center;flex-wrap:wrap}
.stage{position:relative;padding-top:190px}
.arc{position:absolute;left:50%;top:175px;width:1580px;height:1580px;transform:translateX(-50%);transform-origin:50% 50%;border-radius:50%;background:#070816;border-top:2px solid #d7ceff;box-shadow:0 -14px 66px #8876ff99,0 -50px 180px #4639bd66,inset 0 30px 80px #6557d944;animation:halo-orbit 48s linear infinite,halo-breathe 7.5s ease-in-out infinite}
.stage{overflow:hidden;margin-top:-90px;padding-top:280px}.hero{z-index:2;pointer-events:auto}
.app{position:relative;display:grid;grid-template-columns:170px 1fr;border:1px solid #2d3059;border-radius:22px;background:#10122a;text-align:left;box-shadow:0 30px 90px #000,inset 0 1px #ffffff18;overflow:hidden}
.side{border-right:1px solid #202343;padding:18px 12px;font-size:13px;color:#aaa9ca}.sideitem{display:block;padding:9px 10px;border-radius:9px;cursor:pointer;color:inherit;text-decoration:none}.sideitem:first-child{background:#1d2040;color:#fff}
.main{padding:22px;display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.tile{border:1px solid #24264a;border-radius:14px;padding:16px;font-size:13px;min-height:96px}.wide{grid-column:span 2;min-height:170px}
.sk{height:8px;border-radius:9px;background:#24264c;margin-top:14px}.note{text-align:center;font-size:12px;padding:10px}
section{padding:68px 0 0}h2{font-family:'Oxanium','Arial Narrow',sans-serif;font-size:clamp(36px,4.8vw,58px);font-weight:600;text-transform:uppercase;letter-spacing:-.03em;text-align:center;margin-bottom:32px;line-height:1.08}
 .bento{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:18px}
.card{grid-column:span 2;min-height:205px;padding:32px;border:1px solid #24264a;border-radius:22px;background:radial-gradient(400px at var(--x,50%) var(--y,-20%),#7665ff2e,transparent 70%),#10122a;box-shadow:inset 0 1px #ffffff10;transition:border-color .25s,transform .25s,box-shadow .25s}.card:hover{border-color:#5b54a1;box-shadow:0 18px 50px #0008,inset 0 1px #ffffff14}
.card.big{grid-column:span 3}.card h3{font-family:'Oxanium','Arial Narrow',sans-serif;font-weight:600;text-transform:uppercase;letter-spacing:.01em;font-size:clamp(22px,2.1vw,27px);margin-bottom:12px}.card p{font-size:15px;line-height:1.75}
.floor{position:relative;padding:32px 0 28px;display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:14px;text-align:center;font-size:14px}
.floor:before{content:"";position:absolute;inset:40% -30% 0;background:linear-gradient(#6256d940 1px,transparent 1px) 0 0/100% 26px,linear-gradient(90deg,#6256d940 1px,transparent 1px) 0 0/60px 100%;transform:perspective(300px) rotateX(55deg);mask:linear-gradient(transparent,#000)}
.step{position:relative;min-width:0;min-height:120px;padding:19px 13px!important;border-radius:16px!important;font:600 14px/1.35 'IBM Plex Mono',monospace!important;letter-spacing:-.015em}.step:before{content:attr(data-number);display:grid!important;place-items:center;width:32px!important;height:32px!important;margin:0 auto 12px!important;border-radius:50%;background:#1b2044;color:#d5caff;font:500 11px 'IBM Plex Mono',monospace!important;box-shadow:0 0 18px #8876ff33}
.end{text-align:center;padding:92px 0 82px;min-height:330px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:22px}.end h2{font-family:'Oxanium','Arial Narrow',sans-serif;font-size:clamp(60px,10vw,126px);font-weight:650;letter-spacing:-.04em;line-height:.98;margin:0}
.reveal{opacity:0;transform:translateY(18px);transition:opacity .6s,transform .6s}.visible{opacity:1;transform:none}
@media(max-width:720px){.links,.side{display:none}.app{grid-template-columns:1fr}.main{grid-template-columns:repeat(2,minmax(0,1fr));padding:15px;gap:11px}.tile{padding:14px;min-height:102px;font-size:13px}.wide{grid-column:span 2}.floor{grid-template-columns:repeat(2,minmax(0,1fr))}.card,.card.big{grid-column:span 6}.card{min-height:180px;padding:25px}.hero{padding-top:54px}.stage{padding-top:210px}.arc{top:125px;width:1360px;height:1360px}.pin{padding-top:58px}.run{padding-top:48px}.end{padding:72px 0 60px;min-height:270px}.end h2{font-size:clamp(48px,13vw,76px)}.pin .step{min-height:96px;padding:15px 10px!important;font-size:12px!important}.pin .step:last-child{grid-column:1/-1;width:calc(50% - 6px);justify-self:center}.workflow-actions{gap:9px}.workflow-actions .btn{min-height:50px;font-size:12px;padding:0 16px}.step-detail{padding:15px 17px}.step-detail p{font-size:13px}nav .btn{min-height:46px;padding:0 18px;font-size:13px}}
@media(prefers-reduced-motion: reduce){html{scroll-behavior:auto}.reveal{opacity:1;transform:none;transition:none}.arc{animation:none!important}}
.end{position:relative;isolation:isolate;overflow:hidden}.end h2{position:relative}
.disc{position:absolute;z-index:-1;width:230px;height:230px;border-radius:50%;background:radial-gradient(circle at 32% 26%,#ffffff55,transparent 22%),conic-gradient(from 210deg,#a78bfa,#211f4a33,#67e8f988,#211f4a22,#a78bfa55,#a78bfa);border:1px solid #d6ceff55;box-shadow:inset 0 0 50px #000a,0 0 60px #8876ff33;animation:float 9s ease-in-out infinite alternate}
.disc:nth-of-type(1){left:8%;top:16px;width:150px;height:150px;opacity:.55}.disc:nth-of-type(2){right:8%;top:38px;width:125px;height:125px;opacity:.45;animation-delay:-4s}
@keyframes float{to{transform:translateY(-34px) rotate(40deg)}}@keyframes halo-orbit{to{transform:translateX(-50%) rotate(360deg)}}@keyframes halo-breathe{0%,100%{filter:brightness(.88);box-shadow:0 -14px 66px #8876ff88,0 -50px 180px #4639bd55,inset 0 30px 80px #6557d944}50%{filter:brightness(1.22);box-shadow:0 -22px 90px #8876ffaa,0 -60px 210px #4639bd77,inset 0 30px 100px #6557d966}}
.run{overflow:hidden;white-space:nowrap;padding-top:52px;font:500 clamp(34px,6vw,82px)/1.15 'Oxanium',sans-serif;color:#b7a7ff}.run div{display:inline-block;animation:run 30s linear infinite}@keyframes run{to{transform:translateX(-50%)}}
#dust{position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:0;opacity:.82}
@media(prefers-reduced-motion: reduce){.disc,.run div{animation:none}#dust{display:none}.arc{animation:none!important}}
.pin{height:auto;padding:68px 0 14px}.hold{position:relative;top:auto;height:auto;min-height:0;display:flex;flex-direction:column;justify-content:center;gap:14px;padding:0}.hold h2{margin:0;font-size:clamp(34px,4.6vw,54px)}
#ring{display:block;width:min(360px,78vw);height:260px;margin:0 auto;transform:rotate(-8deg)}.pin .floor{padding:8px 0 4px;gap:14px}.pin .step{appearance:none;border:1px solid #34365f;background:linear-gradient(150deg,rgba(12,25,18,.96),rgba(5,10,7,.94));color:#c0bfe0;border-radius:16px;padding:20px 14px;min-height:124px;cursor:pointer;opacity:.86;transition:opacity .25s,border-color .25s,background .25s,color .25s,transform .25s,box-shadow .25s;font:600 14px/1.45 'IBM Plex Mono',monospace;letter-spacing:-.02em}.pin .step:before{content:attr(data-number);display:grid;place-items:center;width:34px;height:34px;margin:0 auto 11px;border-radius:50%;background:#1b2044;color:#c4baff;font:500 11px 'IBM Plex Mono',monospace}.pin .step:hover{opacity:1;transform:translateY(-4px);border-color:#a78bfa;box-shadow:0 14px 32px #7665ff27}.pin .step.on,.pin .step[aria-pressed=true]{opacity:1;color:#f7f4ff;border-color:#a78bfa;background:linear-gradient(145deg,#28234f,#0f1027);box-shadow:0 0 30px #8876ff36,inset 0 1px #d6ceff20}.step-detail{display:flex;align-items:center;justify-content:space-between;gap:20px;max-width:1030px;width:100%;margin:0 auto;padding:19px 23px;border:1px solid #3c376e;border-radius:16px;background:linear-gradient(110deg,#141638,#10122a);text-align:left;box-shadow:0 12px 34px #0005}.step-detail strong{display:block;color:#f3eeff;font:600 16px 'Oxanium',sans-serif;letter-spacing:.02em}.step-detail p{margin:5px 0 0;color:#c8c6e8;font-size:14px;line-height:1.6}.workflow-actions{display:flex;justify-content:center;gap:12px;flex-wrap:wrap}.workflow-actions .btn{min-height:54px;padding:0 24px;font-size:14px}
canvas.disc{background:none;border:0;box-shadow:none;animation:none;height:230px}canvas.disc:nth-of-type(2){height:170px}
@media(max-width:720px){.pin .step{font-size:9px;padding:8px 4px}.pin .step:before{display:none}.pin .floor{grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}.pin .step:last-child{grid-column:span 2}.step-detail{padding:11px 13px}.workflow-actions{gap:7px}.workflow-actions .btn{font-size:10px;padding:0 11px}.disc{opacity:.5}}
@media(prefers-reduced-motion: reduce){.pin{height:auto}.hold{position:static;height:auto}.pin .step{opacity:1}.disc,.run div{animation:none!important}.arc{animation:none!important}}
</style></head><body><canvas id="dust" aria-hidden="true"></canvas>
<nav aria-label="Primary"><b>RecallX</b><span class="links"><a href="#top">Overview</a><a href="#memory">Memory</a><a href="#how">How it works</a><a href="#platform">Platform</a></span><a class="btn p" href="/?rx_page=submit" target="_top">Submit incident</a></nav>
<header class="hero wrap" id="top"><h1>Every incident leaves<br>a <span>smarter team</span> behind.</h1><p>Investigate production incidents with AI, recall what your team has already verified, and keep every decision with an engineer.</p>
<div class="cta"><a class="btn p" href="/?rx_page=investigation" target="_top">Open investigation</a><a class="btn" href="/?rx_page=memory" target="_top">Explore memory</a></div></header>
<div class="stage"><div class="arc"></div><div class="wrap"><div class="app" id="stage"><div class="side"><a class="sideitem" href="/?rx_page=overview" target="_top">Overview</a><a class="sideitem" href="/?rx_page=submit" target="_top">Incidents</a><a class="sideitem" href="/?rx_page=investigation" target="_top">Investigation</a><a class="sideitem" href="/?rx_page=memory" target="_top">Memory</a></div>
<div class="main"><div class="tile">Sanitized logs<div class="sk"></div><div class="sk" style="width:60%"></div></div><div class="tile">Recalled history<div class="sk"></div><div class="sk" style="width:75%"></div></div><div class="tile">Engineer outcome<div class="sk"></div><div class="sk" style="width:45%"></div></div>
<div class="tile wide">Possible causes, unconfirmed<div class="sk"></div><div class="sk" style="width:80%"></div><div class="sk" style="width:65%"></div></div><div class="tile">Recommendations<div class="sk"></div><div class="sk" style="width:70%"></div></div></div></div><p class="note">Illustrative preview</p></div></div>
<div class="run" aria-hidden="true"><div>Recall. Investigate. Verify. Learn. Recall. Investigate. Verify. Learn. </div></div>
<div class="wrap">
<section id="how" class="pin"><div class="hold"><h2>How an incident becomes memory</h2><canvas class="gl" id="ring" aria-hidden="true"></canvas><div class="floor" role="group" aria-label="RecallX incident workflow"><button class="step on" type="button" data-stage="0" data-number="01" aria-pressed="true">Incident submitted</button><button class="step" type="button" data-stage="1" data-number="02" aria-pressed="false">AI investigation</button><button class="step" type="button" data-stage="2" data-number="03" aria-pressed="false">Engineer verification</button><button class="step" type="button" data-stage="3" data-number="04" aria-pressed="false">Memory retained</button><button class="step" type="button" data-stage="4" data-number="05" aria-pressed="false">Future recall</button></div><div class="step-detail" aria-live="polite"><div><strong id="stage-title">01 — Incident submitted</strong><p id="stage-copy">An engineer records the affected service, company context and supporting logs. Sensitive values are sanitized before analysis.</p></div></div><div class="workflow-actions"><a class="btn p" href="/?rx_page=submit" target="_top">Submit an incident ↗</a><a class="btn" href="/?rx_page=investigation" target="_top">Explore AI investigation ↗</a><a class="btn" href="/?rx_page=memory" target="_top">Open memory explorer ↗</a></div></div></section>
<section id="platform" class="reveal"><h2>Built so engineers stay in charge</h2><div class="bento">
<div class="card big"><h3>Privacy Guard</h3><p>The backend redacts emails, IP addresses, passwords and API keys before storage or external AI.</p></div>
<div class="card big" id="memory"><h3>Company-isolated memory</h3><p>TechNova and CloudWorks each recall only their own history.</p></div>
<div class="card"><h3>Memory on or off</h3><p>Compare an investigation with and without past experience.</p></div>
<div class="card"><h3>Verified outcomes</h3><p>Record what worked, what failed and why.</p></div>
<div class="card"><h3>Decision support</h3><p>Causes stay unconfirmed until an engineer verifies them.</p></div></div></section>
<div class="end reveal"><canvas class="gl disc" aria-hidden="true"></canvas><canvas class="gl disc" aria-hidden="true"></canvas><h2>Remember. <span style="color:#b7a7ff">Resolve.</span></h2><div class="cta"><a class="btn p" href="/?rx_page=submit" target="_top">Submit incident ↗</a><a class="btn" href="/?rx_page=investigation" target="_top">AI investigation ↗</a><a class="btn" href="/?rx_page=memory" target="_top">Memory explorer ↗</a></div></div></div>
<script>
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
</script></body></html>'''

def _matching_brace(source: str, opening: int) -> int:
    """Return the closing brace for a CSS block."""
    depth = 0
    for index in range(opening, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return index
    raise ValueError("Unbalanced CSS block in RecallX landing styles.")


def _scope_css(source: str) -> str:
    """Scope page styles so the landing page does not restyle Streamlit controls."""
    root = "#recallx-landing-root"
    # The original standalone document-level rules become rules on our wrapper.
    source = source.replace(
        "html{scroll-behavior:auto;overflow-x:hidden;scroll-padding-top:88px}",
        f"{root}{{scroll-behavior:auto;overflow-x:hidden;scroll-padding-top:88px}}",
    )
    source = source.replace(
        "body{background:#070816;color:#f4f3ff;font:16px/1.68 'Inter',-apple-system,BlinkMacSystemFont,sans-serif;overflow-x:hidden}",
        f"{root}{{position:relative;isolation:isolate;min-height:100vh;background:#070816;color:#f4f3ff;font:16px/1.68 'Inter',-apple-system,BlinkMacSystemFont,sans-serif;overflow-x:hidden}}",
    )
    source = source.replace(
        "body>*:not(#dust){position:relative;z-index:1}",
        f"{root}>*:not(#dust){{position:relative;z-index:1}}",
    )

    # Keep @import outside the rule parser, then scope ordinary selectors.
    imports = []
    while source.lstrip().startswith("@import"):
        stripped = source.lstrip()
        end = stripped.find(";")
        if end < 0:
            break
        imports.append(stripped[: end + 1])
        source = stripped[end + 1 :]

    def transform(block: str) -> str:
        output = []
        cursor = 0
        while cursor < len(block):
            opening = block.find("{", cursor)
            if opening < 0:
                output.append(block[cursor:])
                break
            header = block[cursor:opening].strip()
            closing = _matching_brace(block, opening)
            body = block[opening + 1 : closing]
            if header.startswith("@keyframes") or header.startswith("@-webkit-keyframes"):
                output.append(f"{header}{{{body}}}")
            elif header.startswith("@"):
                output.append(f"{header}{{{transform(body)}}}")
            else:
                selectors = []
                for selector in header.split(","):
                    selector = selector.strip()
                    if not selector:
                        continue
                    selectors.append(
                        selector if selector.startswith(root) else f"{root} {selector}"
                    )
                output.append(f"{','.join(selectors)}{{{body}}}")
            cursor = closing + 1
        return "".join(output)

    return "".join(imports) + transform(source)


def _landing_fragment() -> str:
    """Extract the trusted landing styles and body into a safe Streamlit fragment."""
    style_match = re.search(r"<style>(.*?)</style>", LANDING_HTML, flags=re.DOTALL)
    body_match = re.search(r"<body[^>]*>(.*?)</body>", LANDING_HTML, flags=re.DOTALL)
    if not style_match or not body_match:
        raise RuntimeError("RecallX landing HTML is missing its style or body block.")
    css = _scope_css(style_match.group(1))
    return (
        f"<style>{css}</style>"
        '<div id="recallx-landing-root">'
        f"{body_match.group(1)}"
        "</div>"
    )


def render_landing_page() -> None:
    """Render the landing page in the main document, without an iframe sandbox."""
    st.html(_landing_fragment(), unsafe_allow_javascript=True)
