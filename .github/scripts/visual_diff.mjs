// Visual regression check: renders BASE and HEAD trees of the site in the same headless
// Chrome and compares screenshots pixel by pixel. Node 22 built-ins only (CDP over WebSocket).
// Usage: node .github/scripts/visual_diff.mjs <baseDir> <headDir> [outDir]
// Env: CHROME (browser binary), VD_MAX_PIXELS (max differing pixels per view, default 100;
// identical trees render with 0 differences, so any real change exceeds this)
import { createServer } from 'node:http';
import { readFile, stat, mkdir, writeFile } from 'node:fs/promises';
import { spawn } from 'node:child_process';
import { join, extname, resolve } from 'node:path';

const [baseDir, headDir, outDir = 'visual-diff'] = process.argv.slice(2).map(p => resolve(p));
const MAX_PX = Number(process.env.VD_MAX_PIXELS ?? 100);
const CHROME = process.env.CHROME || (process.platform === 'darwin'
  ? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' : 'google-chrome');
const TARGETS = [
  { name: 'home', path: '/' }, { name: 'pricing', path: '/pricing/', clip: '#pricing' },
  { name: 'founding-surgeon', path: '/founding-surgeon/' }, { name: 'features', path: '/features/' },
  { name: 'faq', path: '/faq/' }, { name: 'advisory-panel', path: '/advisory-panel/' },
  { name: 'privacy', path: '/privacy.html' }, { name: 'terms', path: '/terms.html' },
  { name: 'account-deletion', path: '/account-deletion.html' },
];
// A page that does not exist on the base side (newly added) is reported as "new" and not compared.
import { existsSync } from 'node:fs';
const existsIn = (dir, path) => existsSync(join(dir, path.endsWith('/') ? path + 'index.html' : path));
const WIDTHS = [390, 1440];
// Elements whose content changes on a timer (not a regression); hidden in both renders, layout kept.
const MASK = ['#discovery'];
const MIME = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.json': 'application/json',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.ico': 'image/x-icon' };
const sleep = ms => new Promise(r => setTimeout(r, ms));

function serve(root) {
  const srv = createServer(async (req, res) => {
    let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    let f = join(root, p);
    if (!f.startsWith(root)) { res.writeHead(403).end(); return; }
    try { if ((await stat(f)).isDirectory()) f = join(f, 'index.html'); }
    catch { if (!extname(f)) f += '.html'; }
    let body;
    try { body = await readFile(f); } catch { res.writeHead(404).end(); return; }
    res.writeHead(200, { 'content-type': MIME[extname(f).toLowerCase()] || 'application/octet-stream' }).end(body);
  });
  return new Promise(r => srv.listen(0, '127.0.0.1', () => r(srv)));
}

async function cdp(port) {
  for (let i = 0; i < 50; i++) { try { await fetch(`http://127.0.0.1:${port}/json/version`); break; } catch { await sleep(200); } }
  const tab = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: 'PUT' })).json();
  const ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
  let id = 0; const pend = {};
  ws.onmessage = e => { const m = JSON.parse(e.data); if (pend[m.id]) { pend[m.id](m); delete pend[m.id]; } };
  const send = (method, params = {}) => new Promise(r => { const i = ++id; pend[i] = r; ws.send(JSON.stringify({ id: i, method, params })); });
  const ev = async x => (await send('Runtime.evaluate', { expression: x, awaitPromise: true, returnByValue: true })).result?.result?.value;
  await send('Page.enable');
  return { send, ev, close: () => ws.close() };
}

const FREEZE = `(async()=>{const s=document.createElement('style');s.textContent='*,*::before,*::after{transition:none!important;animation:none!important;caret-color:transparent!important;scroll-behavior:auto!important}.fade-up{opacity:1!important;transform:none!important}'+${JSON.stringify(MASK.join(','))}+'{visibility:hidden!important}';document.head.appendChild(s);
for(let y=0;y<document.documentElement.scrollHeight;y+=600){scrollTo(0,y);await new Promise(r=>setTimeout(r,30));}
scrollTo(0,0);await Promise.all([...document.images].map(i=>i.complete?0:new Promise(r=>{i.onload=i.onerror=r;})));await document.fonts.ready;await new Promise(r=>setTimeout(r,400));})()`;

async function shot(c, url, w, clipSel) {
  await c.send('Emulation.setDeviceMetricsOverride', { width: w, height: 900, deviceScaleFactor: 1, mobile: w < 600 });
  await c.send('Page.navigate', { url }); await sleep(1500);
  await c.ev(FREEZE);
  const box = JSON.parse(await c.ev(clipSel
    ? `(()=>{const r=document.querySelector(${JSON.stringify(clipSel)}).getBoundingClientRect();return JSON.stringify({y:r.top+scrollY,h:r.height})})()`
    : `JSON.stringify({y:0,h:Math.min(document.documentElement.scrollHeight,16000)})`));
  const r = await c.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true, clip: { x: 0, y: box.y, width: w, height: box.h, scale: 1 } });
  return r.result.data;
}

// Decode both PNGs inside the browser (no npm) and count differing pixels; also return a diff image.
const COMPARE = (a, b) => `(async()=>{const load=s=>new Promise(r=>{const i=new Image();i.onload=()=>r(i);i.src='data:image/png;base64,'+s;});
const [A,B]=await Promise.all([load(${JSON.stringify(a)}),load(${JSON.stringify(b)})]);
if(A.width!==B.width||A.height!==B.height)return JSON.stringify({size:[A.width,A.height,B.width,B.height]});
const w=A.width,h=A.height,cv=n=>{const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d');x.drawImage(n,0,0);return [c,x];};
const [ca,xa]=cv(A),[,xb]=cv(B),da=xa.getImageData(0,0,w,h),db=xb.getImageData(0,0,w,h).data,p=da.data;let n=0;
for(let i=0;i<p.length;i+=4){const d=Math.abs(p[i]-db[i])+Math.abs(p[i+1]-db[i+1])+Math.abs(p[i+2]-db[i+2]);if(d>48){n++;p[i]=255;p[i+1]=0;p[i+2]=0;p[i+3]=255;}else{p[i+3]=60;}}
xa.putImageData(da,0,0);return JSON.stringify({diff:n,total:w*h,png:n?ca.toDataURL('image/png').split(',')[1]:''});})()`;

const [sb, sh] = await Promise.all([serve(baseDir), serve(headDir)]);
const port = 9200 + Math.floor(Math.random() * 500);
const chrome = spawn(CHROME, ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--no-sandbox',
  `--remote-debugging-port=${port}`, `--user-data-dir=${join(outDir, '.profile')}`, 'about:blank'], { stdio: 'ignore' });
await mkdir(outDir, { recursive: true });
let failed = 0;
try {
  const c = await cdp(port);
  for (const t of TARGETS) for (const w of WIDTHS) {
    if (!existsIn(baseDir, t.path)) { console.log(`new  ${t.name}-${w}: page not on base, not compared`); continue; }
    const a = await shot(c, `http://127.0.0.1:${sb.address().port}${t.path}`, w, t.clip);
    const b = await shot(c, `http://127.0.0.1:${sh.address().port}${t.path}`, w, t.clip);
    await c.send('Page.navigate', { url: 'about:blank' }); await sleep(200);
    const r = JSON.parse(await c.ev(COMPARE(a, b)));
    const tag = `${t.name}-${w}`;
    if (r.size) { failed++; console.log(`FAIL ${tag}: size changed ${r.size[0]}x${r.size[1]} -> ${r.size[2]}x${r.size[3]}`); }
    else {
      const frac = r.diff / r.total, bad = r.diff > MAX_PX;
      if (bad) failed++;
      console.log(`${bad ? 'FAIL' : 'ok  '} ${tag}: ${r.diff} px differ (${(frac * 100).toFixed(3)}%)`);
    }
    if (r.size || r.diff) {
      await writeFile(join(outDir, `${tag}-base.png`), Buffer.from(a, 'base64'));
      await writeFile(join(outDir, `${tag}-head.png`), Buffer.from(b, 'base64'));
      if (r.png) await writeFile(join(outDir, `${tag}-diff.png`), Buffer.from(r.png, 'base64'));
    }
  }
  c.close();
} finally { chrome.kill(); sb.close(); sh.close(); }
console.log(failed ? `Visual diff FAILED: ${failed} view(s) changed by more than ${MAX_PX} px.` : 'Visual diff passed.');
process.exit(failed ? 1 : 0);
