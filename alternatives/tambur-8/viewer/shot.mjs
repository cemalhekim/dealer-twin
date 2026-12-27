// node shot.mjs out.png '{"s":"round","t":2,"cam":"genel"}' [w h]  (uses the installed Chromium)
import { spawn } from 'node:child_process'; import fs from 'node:fs';
const [list, w = 1400, h = 860] = process.argv.slice(2), jobs = JSON.parse(list);
const bin = process.env.CHROME || 'google-chrome', port = 9300 + Math.floor(Math.random() * 500), dir = fs.mkdtempSync('/tmp/chr');
const c = spawn(bin, ['--headless=new', '--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', `--remote-debugging-port=${port}`, `--user-data-dir=${dir}`, `--window-size=${w},${h}`, 'about:blank'], { stdio: 'ignore' });
const wait = ms => new Promise(r => setTimeout(r, ms)); let tabs; for (let i = 0; i < 60; i++) { try { tabs = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); if (tabs.length) break; } catch { } await wait(200); }
const ws = new WebSocket(tabs.find(t => t.type === 'page').webSocketDebuggerUrl); await new Promise(r => ws.onopen = r); let id = 0; const P = {};
ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id) P[d.id]?.(d); else if (d.method === 'Runtime.exceptionThrown') console.log('EXC', d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text); else if (d.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(d.params.type)) console.log(d.params.type, d.params.args.map(a => a.value).join(' ').slice(0, 300)); };
const send = (method, params = {}) => new Promise(r => { P[++id] = r; ws.send(JSON.stringify({ id, method, params })); });
await send('Runtime.enable'); await send('Page.enable'); await send('Emulation.setDeviceMetricsOverride', { width: +w, height: +h, deviceScaleFactor: 1, mobile: +w < 600 });
await send('Page.navigate', { url: 'file://' + fs.realpathSync('../dist/TAMBUR-8.html') + '#still' }); for (let i = 0; i < 100; i++) { const r = await send('Runtime.evaluate', { expression: '!!window.__view' }); if (r.result?.result?.value) break; await wait(300); }
for (const j of jobs) { const r = await send('Runtime.evaluate', { expression: j.js || `JSON.stringify(__view(${JSON.stringify(j)}))`, returnByValue: true }); console.log(j.out, r.result?.result?.value ?? JSON.stringify(r.result).slice(0, 300)); await wait(150); const s = await send('Page.captureScreenshot', { format: 'jpeg', quality: 85, captureBeyondViewport: !!j.full }); fs.writeFileSync(j.out, Buffer.from(s.result.data, 'base64')); }
c.kill(); process.exit(0);
