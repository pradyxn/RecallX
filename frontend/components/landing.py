"""Immersive RecallX marketing-style overview, embedded as a self-contained page."""
from __future__ import annotations

import streamlit.components.v1 as components


LANDING_HTML = r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Oswald:wght@400;500;600;700&display=swap');
*{box-sizing:border-box;margin:0}html{scroll-behavior:auto;overflow-x:hidden;scroll-padding-top:88px}body{background:#030504;color:#f3f8f5;font:15px/1.65 'Inter',-apple-system,BlinkMacSystemFont,sans-serif;overflow-x:hidden}
a{color:inherit;text-decoration:none}a:focus-visible{outline:2px solid #5ee6a8;outline-offset:3px}
.wrap{max-width:1080px;margin:auto;padding:0 22px}p{color:#9fb1a8}
nav{position:sticky;top:14px;z-index:9;display:flex;justify-content:space-between;align-items:center;gap:18px;margin:14px auto;width:min(860px,calc(100% - 28px));padding:7px 8px 7px 22px;border:1px solid #1d2a23;border-radius:99px;background:#080d0bf2;font-size:14px}
nav b{letter-spacing:.04em}.links{display:flex;gap:26px;color:#9fb1a8}.links a:hover{color:#fff}
.btn{display:inline-flex;align-items:center;min-height:44px;padding:0 22px;border-radius:99px;border:1px solid #26362d;font-weight:600;font-size:14px}
.btn.p{background:#5ee6a8;border-color:#5ee6a8;color:#02140b;font-weight:700}.btn:hover{border-color:#a5f5cf}
.hero{text-align:center;padding:84px 0 0;position:relative}
h1{font-family:'Oswald','Arial Narrow',sans-serif;font-size:clamp(48px,7.4vw,92px);font-weight:600;text-transform:uppercase;letter-spacing:-.025em;line-height:.98}h1 span{color:#7ff0bd}
.hero p{max-width:56ch;margin:22px auto 30px}.cta{display:flex;gap:12px;justify-content:center;flex-wrap:wrap}
.stage{position:relative;padding-top:190px}
.arc{position:absolute;left:50%;top:175px;width:1500px;height:1500px;transform:translateX(-50%);border-radius:50%;background:#030504;border-top:2px solid #b9ffdc;box-shadow:0 -14px 60px #27c98188,0 -50px 160px #14905a55,inset 0 30px 80px #1fae7044}
.stage{overflow:hidden;margin-top:-90px;padding-top:280px}.hero{z-index:2;pointer-events:auto}
.app{position:relative;display:grid;grid-template-columns:170px 1fr;border:1px solid #24372d;border-radius:22px;background:#080d0b;text-align:left;box-shadow:0 30px 90px #000,inset 0 1px #ffffff18;overflow:hidden}
.side{border-right:1px solid #17221c;padding:18px 12px;font-size:13px;color:#9fb1a8}.sideitem{padding:9px 10px;border-radius:9px;cursor:pointer}.sideitem:first-child{background:#13211a;color:#fff}
.main{padding:22px;display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.tile{border:1px solid #1a2720;border-radius:14px;padding:16px;font-size:13px;min-height:96px}.wide{grid-column:span 2;min-height:170px}
.sk{height:8px;border-radius:9px;background:#18261e;margin-top:14px}.note{text-align:center;font-size:12px;padding:10px}
section{padding:76px 0 0}h2{font-family:'Oswald','Arial Narrow',sans-serif;font-size:clamp(34px,4.6vw,54px);font-weight:500;text-transform:uppercase;letter-spacing:-.018em;text-align:center;margin-bottom:30px;line-height:1.08}
.bento{display:grid;grid-template-columns:repeat(6,1fr);gap:14px}
 .card{grid-column:span 2;min-height:166px;padding:25px;border:1px solid #1a2720;border-radius:20px;background:radial-gradient(400px at var(--x,50%) var(--y,-20%),#1f8f5e2e,transparent 70%),#080d0b;box-shadow:inset 0 1px #ffffff10}
.card.big{grid-column:span 3}.card h3{font-family:'Oswald','Arial Narrow',sans-serif;font-weight:500;text-transform:uppercase;letter-spacing:.01em;font-size:22px;margin-bottom:10px}.card p{font-size:13px;line-height:1.7}
.floor{position:relative;padding:46px 0 70px;display:grid;grid-template-columns:repeat(5,1fr);gap:10px;text-align:center;font-size:14px}
.floor:before{content:"";position:absolute;inset:40% -30% 0;background:linear-gradient(#2a8a6040 1px,transparent 1px) 0 0/100% 26px,linear-gradient(90deg,#2a8a6040 1px,transparent 1px) 0 0/60px 100%;transform:perspective(300px) rotateX(55deg);mask:linear-gradient(transparent,#000)}
.step{position:relative}.step:before{content:"";display:block;width:2px;height:90px;margin:0 auto 14px;background:linear-gradient(transparent,#7ff0bd);box-shadow:0 0 22px 3px #27c98166}
.end{text-align:center;padding:92px 0 82px;min-height:300px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px}.end h2{font-family:'Oswald','Arial Narrow',sans-serif;font-size:clamp(58px,10vw,116px);font-weight:600;letter-spacing:-.025em;line-height:.98;margin:0}
.reveal{opacity:0;transform:translateY(18px);transition:opacity .6s,transform .6s}.visible{opacity:1;transform:none}
@media(max-width:720px){.links,.side{display:none}.app{grid-template-columns:1fr}.main{grid-template-columns:repeat(2,minmax(0,1fr));padding:13px;gap:9px}.tile{padding:12px;min-height:88px}.wide{grid-column:span 2}.floor{grid-template-columns:repeat(2,minmax(0,1fr))}.card,.card.big{grid-column:span 6}.hero{padding-top:54px}.stage{padding-top:210px}.arc{top:125px}.pin{padding-top:52px}.card{min-height:0}.run{padding-top:56px}.end{padding:72px 0 60px;min-height:250px}.end h2{font-size:clamp(48px,13vw,76px)}}
@media(prefers-reduced-motion: reduce){html{scroll-behavior:auto}.reveal{opacity:1;transform:none;transition:none}}
.end{position:relative;isolation:isolate;overflow:hidden}.end h2{position:relative}
.disc{position:absolute;z-index:-1;width:230px;height:230px;border-radius:50%;background:radial-gradient(circle at 32% 26%,#ffffff55,transparent 22%),conic-gradient(from 210deg,#5ee6a8aa,#0a2a1c33,#67e8f988,#0a2a1c22,#a78bfa55,#5ee6a8aa);border:1px solid #c9ffe455;box-shadow:inset 0 0 50px #000a,0 0 60px #27c98133;animation:float 9s ease-in-out infinite alternate}
.disc:nth-of-type(1){left:8%;top:16px;width:150px;height:150px;opacity:.55}.disc:nth-of-type(2){right:8%;top:38px;width:125px;height:125px;opacity:.45;animation-delay:-4s}
@keyframes float{to{transform:translateY(-34px) rotate(40deg)}}
.run{overflow:hidden;white-space:nowrap;padding-top:90px;font-size:clamp(46px,8vw,104px);font-weight:300;color:#7ff0bd}.run div{display:inline-block;animation:run 30s linear infinite}@keyframes run{to{transform:translateX(-50%)}}
#dust{position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:1}
@media(prefers-reduced-motion: reduce){.disc,.run div{animation:none}#dust{display:none}}
.pin{height:auto;padding:68px 0 14px}.hold{position:relative;top:auto;height:auto;min-height:0;display:flex;flex-direction:column;justify-content:center;gap:14px;padding:0}.hold h2{margin:0;font-size:clamp(34px,4.6vw,54px)}
#ring{display:block;width:min(270px,70vw);height:210px;margin:0 auto;transform:rotate(-8deg)}.pin .floor{padding:4px 0 0;gap:10px}.pin .step{appearance:none;border:1px solid #26372e;background:rgba(8,16,12,.82);color:#82968b;border-radius:12px;padding:11px 8px;cursor:pointer;opacity:.62;transition:opacity .25s,border-color .25s,background .25s,color .25s,transform .25s;font:500 11px/1.35 -apple-system,BlinkMacSystemFont,'SF Pro Text',sans-serif}.pin .step:before{content:attr(data-number);display:grid;place-items:center;width:23px;height:23px;margin:0 auto 7px;border-radius:50%;background:#14231a;color:#91dcb5;font-size:10px}.pin .step:hover{opacity:1;transform:translateY(-2px);border-color:#5ee6a8}.pin .step.on,.pin .step[aria-pressed=true]{opacity:1;color:#f3fff8;border-color:#5ee6a8;background:linear-gradient(145deg,#173326,#0b130e);box-shadow:0 0 24px #27c98122} .step-detail{display:flex;align-items:center;justify-content:space-between;gap:20px;max-width:850px;width:100%;margin:0 auto;padding:15px 19px;border:1px solid #21372b;border-radius:14px;background:linear-gradient(110deg,#0d1a12,#080d0a);text-align:left}.step-detail strong{display:block;color:#e9fff1;font-size:13px;font-weight:600}.step-detail p{margin:3px 0 0;color:#9fb1a8;font-size:12px;line-height:1.5}.workflow-actions{display:flex;justify-content:center;gap:10px;flex-wrap:wrap}.workflow-actions .btn{min-height:42px;padding:0 18px;font-size:12px}
canvas.disc{background:none;border:0;box-shadow:none;animation:none;height:230px}canvas.disc:nth-of-type(2){height:170px}
@media(max-width:720px){.pin .step{font-size:9px;padding:8px 4px}.pin .step:before{display:none}.pin .floor{grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}.pin .step:last-child{grid-column:span 2}.step-detail{padding:11px 13px}.workflow-actions{gap:7px}.workflow-actions .btn{font-size:10px;padding:0 11px}.disc{opacity:.5}}
@media(prefers-reduced-motion: reduce){.pin{height:auto}.hold{position:static;height:auto}.pin .step{opacity:1}.disc,.run div{animation:none!important}}
</style></head><body><canvas id="dust" aria-hidden="true"></canvas>
<nav aria-label="Primary"><b>RecallX</b><span class="links"><a href="#top">Overview</a><a href="#memory">Memory</a><a href="#how">How it works</a><a href="#platform">Platform</a></span><a class="btn p" href="/Submit_Incident" target="_top">Submit incident</a></nav>
<header class="hero wrap" id="top"><h1>Every incident leaves<br>a <span>smarter team</span> behind.</h1><p>Investigate production incidents with AI, recall what your team has already verified, and keep every decision with an engineer.</p>
<div class="cta"><a class="btn p" href="/AI_Investigation" target="_top">Open investigation</a><a class="btn" href="/Memory_Explorer" target="_top">Explore memory</a></div></header>
<div class="stage"><div class="arc"></div><div class="wrap"><div class="app" id="stage"><div class="side"><div class="sideitem">Overview</div><div class="sideitem">Incidents</div><div class="sideitem">Investigation</div><div class="sideitem">Memory</div></div>
<div class="main"><div class="tile">Sanitized logs<div class="sk"></div><div class="sk" style="width:60%"></div></div><div class="tile">Recalled history<div class="sk"></div><div class="sk" style="width:75%"></div></div><div class="tile">Engineer outcome<div class="sk"></div><div class="sk" style="width:45%"></div></div>
<div class="tile wide">Possible causes, unconfirmed<div class="sk"></div><div class="sk" style="width:80%"></div><div class="sk" style="width:65%"></div></div><div class="tile">Recommendations<div class="sk"></div><div class="sk" style="width:70%"></div></div></div></div><p class="note">Illustrative preview</p></div></div>
<div class="run" aria-hidden="true"><div>Recall. Investigate. Verify. Learn. Recall. Investigate. Verify. Learn. </div></div>
<div class="wrap">
<section id="how" class="pin"><div class="hold"><h2>How an incident becomes memory</h2><canvas class="gl" id="ring" aria-hidden="true"></canvas><div class="floor" role="group" aria-label="RecallX incident workflow"><button class="step on" type="button" data-stage="0" data-number="01" aria-pressed="true">Incident submitted</button><button class="step" type="button" data-stage="1" data-number="02" aria-pressed="false">AI investigation</button><button class="step" type="button" data-stage="2" data-number="03" aria-pressed="false">Engineer verification</button><button class="step" type="button" data-stage="3" data-number="04" aria-pressed="false">Memory retained</button><button class="step" type="button" data-stage="4" data-number="05" aria-pressed="false">Future recall</button></div><div class="step-detail" aria-live="polite"><div><strong id="stage-title">01 — Incident submitted</strong><p id="stage-copy">An engineer records the affected service, company context and supporting logs. Sensitive values are sanitized before analysis.</p></div></div><div class="workflow-actions"><a class="btn p" href="/Submit_Incident" target="_top">Submit an incident ↗</a><a class="btn" href="/AI_Investigation" target="_top">Explore AI investigation ↗</a><a class="btn" href="/Memory_Explorer" target="_top">Open memory explorer ↗</a></div></div></section>
<section id="platform" class="reveal"><h2>Built so engineers stay in charge</h2><div class="bento">
<div class="card big"><h3>Privacy Guard</h3><p>The backend redacts emails, IP addresses, passwords and API keys before storage or external AI.</p></div>
<div class="card big" id="memory"><h3>Company-isolated memory</h3><p>TechNova and CloudWorks each recall only their own history.</p></div>
<div class="card"><h3>Memory on or off</h3><p>Compare an investigation with and without past experience.</p></div>
<div class="card"><h3>Verified outcomes</h3><p>Record what worked, what failed and why.</p></div>
<div class="card"><h3>Decision support</h3><p>Causes stay unconfirmed until an engineer verifies them.</p></div></div></section>
<div class="end reveal"><canvas class="gl disc" aria-hidden="true"></canvas><canvas class="gl disc" aria-hidden="true"></canvas><h2>Remember. <span style="color:#7ff0bd">Resolve.</span></h2><a class="btn p" href="/Submit_Incident" target="_top">Submit incident</a></div></div>
<script>
const obs=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('visible');obs.unobserve(e.target)}}),{threshold:.12});
document.querySelectorAll('.reveal').forEach(x=>obs.observe(x));
const still=matchMedia('(prefers-reduced-motion: reduce)').matches,stage=document.getElementById('stage');
if(!still){stage.addEventListener('pointermove',e=>{const r=stage.getBoundingClientRect();stage.style.transform=`perspective(1400px) rotateX(${(.5-(e.clientY-r.top)/r.height)*3}deg)`});
document.querySelectorAll('.card').forEach(c=>c.addEventListener('pointermove',e=>{const r=c.getBoundingClientRect();c.style.setProperty('--x',e.clientX-r.left+'px');c.style.setProperty('--y',e.clientY-r.top+'px')}))}
const c=document.getElementById('dust'),g=c.getContext('2d'),d=[...Array(60)].map(()=>[Math.random(),Math.random(),Math.random()*1.6+.3]);
const rings=[...document.querySelectorAll('.gl')];
function torus(cv,a,b){const r=cv.getBoundingClientRect();if(!r.width||!r.height)return;const w=cv.width=Math.round(r.width*devicePixelRatio),h=cv.height=Math.round(r.height*devicePixelRatio),x=cv.getContext('2d'),S=Math.min(w,h)*.34,F=[];x.clearRect(0,0,w,h);
const P=(u,v)=>{let X=(1+.34*Math.cos(v))*Math.cos(u),Y=(1+.34*Math.cos(v))*Math.sin(u),Z=.34*Math.sin(v),t=Y*Math.cos(a)-Z*Math.sin(a);Z=Y*Math.sin(a)+Z*Math.cos(a);Y=t;t=X*Math.cos(b)+Z*Math.sin(b);Z=-X*Math.sin(b)+Z*Math.cos(b);return[t,Y,Z]};
for(let i=0;i<48;i++)for(let j=0;j<20;j++){const q=[[i,j],[i+1,j],[i+1,j+1],[i,j+1]].map(([m,n])=>P(m*Math.PI/24,n*Math.PI/10)),[A,B,,D]=q,e=B.map((v,k)=>v-A[k]),f=D.map((v,k)=>v-A[k]),n=[e[1]*f[2]-e[2]*f[1],e[2]*f[0]-e[0]*f[2],e[0]*f[1]-e[1]*f[0]],l=Math.hypot(...n)||1;F.push([q,(n[0]*-.4+n[1]*-.6+n[2]*.7)/l,q.reduce((sum,p)=>sum+p[2],0)])}
F.sort((m,n)=>m[2]-n[2]);for(const[q,d]of F){const k=Math.abs(d),s=k**12;x.beginPath();q.forEach(([X,Y,Z])=>{const z=3.6/(3.6-Z);x.lineTo(w/2+X*S*z,h/2+Y*S*z)});x.closePath();x.fillStyle=`rgba(${20+s*220},${70+k*160},${55+k*100+s*80},.82)`;x.fill()}}
function drawStars(){const c=document.getElementById('dust'),g=c.getContext('2d'),w=c.width=Math.round(innerWidth*devicePixelRatio),h=c.height=Math.round(innerHeight*devicePixelRatio);g.clearRect(0,0,w,h);g.fillStyle='#9dffd066';for(let i=0;i<64;i++){const x=Math.random()*w,y=Math.random()*h,r=(.45+Math.random()*1.05)*devicePixelRatio;g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.fill()}}
function drawArtwork(){rings.forEach((cv,i)=>torus(cv,i===0?1:1.1,i===0?.35:1.7));drawStars()}
drawArtwork();window.addEventListener('resize',drawArtwork,{passive:true});
function go(route){if(route)window.top.location.assign(route.startsWith('/')?route:'/'+route)}
document.querySelectorAll('a[target="_top"]').forEach(a=>a.addEventListener('click',e=>{e.preventDefault();go(a.getAttribute('href'))}));
const routes={Overview:'Overview',Incidents:'Submit_Incident',Investigation:'AI_Investigation',Memory:'Memory_Explorer'};
document.querySelectorAll('.sideitem').forEach(i=>{const n=i.textContent.replace(/^[^\p{L}\p{N}]*/u,'');if(routes[n]){i.tabIndex=0;i.role='link';i.onclick=()=>go('/'+routes[n]);i.onkeydown=e=>{if(e.key==='Enter'||e.key===' ')go('/'+routes[n])}}});
const stageCopy=[['01 — Incident submitted','An engineer records the affected service, company context and supporting logs. Sensitive values are sanitized before analysis.'],['02 — AI investigation','RecallX analyzes sanitized evidence and can retrieve relevant history from the correct company memory bank.'],['03 — Engineer verification','An engineer reviews the hypotheses, checks the evidence and records whether a recommended action actually worked.'],['04 — Memory retained','Verified outcomes are retained as reusable engineering knowledge. Failed or rejected recommendations remain distinguishable.'],['05 — Future recall','When a similar incident appears, RecallX can surface relevant verified history to help the next investigation start with context.']];
document.querySelectorAll('.step[data-stage]').forEach(button=>button.addEventListener('click',()=>{const i=Number(button.dataset.stage),[title,copy]=stageCopy[i];document.querySelectorAll('.step[data-stage]').forEach((b,j)=>{const active=j===i;b.classList.toggle('on',active);b.setAttribute('aria-pressed',String(active))});document.getElementById('stage-title').textContent=title;document.getElementById('stage-copy').textContent=copy}));
</script></body></html>'''


def render_landing_page(height: int = 920) -> None:
    """Render the full scrollable landing page in an isolated HTML component."""
    components.html(LANDING_HTML, height=height, scrolling=True)
