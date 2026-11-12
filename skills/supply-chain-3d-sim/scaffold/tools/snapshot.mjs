// Saves one PNG of the end-of-week board with the result card open, for an email or a slide, and
// for anyone whose browser cannot run the replay.
// usage: node tools/snapshot.mjs [out.png]   (needs dist/dev.html from build_web.py; Node 22+)
// The browser is CHROME=path, or else the newest Playwright headless shell in its default cache.
import { spawn } from 'child_process';
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'fs';
import { homedir, tmpdir } from 'os';
import { join } from 'path';
import { fileURLToPath, pathToFileURL } from 'url';

const ROOT = fileURLToPath(new URL('..', import.meta.url));
const OUT = process.argv[2] || join(ROOT, 'dist', 'week_result.png');
const W = 1600, H = 1000, WEEK = 7 * 1440;

// Playwright's default browser cache on each platform, unless PLAYWRIGHT_BROWSERS_PATH moves it.
function playwrightCache() {
  if (process.env.PLAYWRIGHT_BROWSERS_PATH) return process.env.PLAYWRIGHT_BROWSERS_PATH;
  if (process.platform === 'darwin') return join(homedir(), 'Library', 'Caches', 'ms-playwright');
  if (process.platform === 'win32') return join(process.env.LOCALAPPDATA || join(homedir(), 'AppData', 'Local'), 'ms-playwright');
  return join(process.env.XDG_CACHE_HOME || join(homedir(), '.cache'), 'ms-playwright');
}

function findChrome() {
  if (process.env.CHROME) return process.env.CHROME;
  const cache = playwrightCache();
  if (!existsSync(cache)) return null;
  // The shell's folder and file name differ by platform and Playwright version.
  const names = ['chrome-headless-shell', 'chrome-headless-shell.exe', 'headless_shell', 'headless_shell.exe'];
  for (const d of readdirSync(cache).filter((x) => x.startsWith('chromium_headless_shell-')).sort().reverse()) {
    for (const sub of readdirSync(join(cache, d))) {
      const exe = names.map((n) => join(cache, d, sub, n)).find((x) => existsSync(x));
      if (exe) return exe;
    }
  }
  return null;
}
const CHROME = findChrome();
if (!CHROME) { console.error('no browser found: set CHROME to a Chrome or chrome-headless-shell binary'); process.exit(1); }
if (!existsSync(join(ROOT, 'dist', 'dev.html'))) { console.error('dist/dev.html is missing: run python3 tools/build_web.py first'); process.exit(1); }

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
// any free port (read back from the profile), and the browser and its profile are always cleaned up
const PROFILE = mkdtempSync(join(tmpdir(), 'snap-'));
const headless = /headless[-_]shell/.test(CHROME) ? [] : ['--headless=new'];
const proc = spawn(CHROME, [...headless, '--remote-debugging-port=0', `--user-data-dir=${PROFILE}`, '--no-first-run',
  '--hide-scrollbars', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', 'about:blank'], { stdio: 'ignore' });
let ws = null, code = 1, startErr = null;
proc.once('error', (e) => { startErr = e; });     // a wrong CHROME path, reported below instead of crashing
try {
  const portFile = join(PROFILE, 'DevToolsActivePort');
  let port = 0;     // the file can exist before the port is written into it
  for (let i = 0; !(port > 0); i++) {
    if (startErr || proc.exitCode !== null || i > 150) throw new Error('the browser did not start' + (startErr ? ': ' + startErr.message : ''));
    if (existsSync(portFile)) port = parseInt(readFileSync(portFile, 'utf8').split('\n')[0], 10);
    if (!(port > 0)) await sleep(100);
  }
  const http = async (p, method = 'GET') => (await fetch(`http://127.0.0.1:${port}${p}`, { method })).json();
  for (let i = 0; ; i++) { try { await http('/json/version'); break; } catch (e) { if (i > 100) throw e; await sleep(100); } }
  ws = new WebSocket((await http('/json/new?about:blank', 'PUT')).webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = () => rej(new Error('could not connect to the browser')); });
  let id = 0; const pending = new Map(), errors = [];
  ws.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.id && pending.has(d.id)) { pending.get(d.id)(d); pending.delete(d.id); }
    if (d.method === 'Runtime.exceptionThrown') errors.push(d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text);
    if (d.method === 'Runtime.consoleAPICalled' && d.params.type === 'error') errors.push(d.params.args.map((a) => a.value ?? a.description).join(' '));
  };
  const send = (method, params = {}) => new Promise((res) => { const i = ++id; pending.set(i, res); ws.send(JSON.stringify({ id: i, method, params })); });
  const evaluate = async (expression) => (await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })).result?.result?.value;
  await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 2, mobile: false });
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'light' }] });
  await send('Page.navigate', { url: pathToFileURL(join(ROOT, 'dist', 'dev.html')).href });
  let ok = false;
  for (let i = 0; i < 300 && !ok; i++) { await sleep(200); ok = await evaluate("!!(window.SIM_STATE && SIM_STATE.ready && (SIM_STATE.logs.whatif || document.getElementById('b-whatif').hidden))").catch(() => false); }
  if (!ok) throw new Error('the page did not get ready ' + errors.join(' | '));
  await evaluate(`(() => { SIM_API.play(false); SIM_API.seek(${WEEK}); SIM_STATE.ui.ended(); })()`);
  await evaluate('new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, 1500))))');
  const { result } = await send('Page.captureScreenshot', { format: 'png' });
  writeFileSync(OUT, Buffer.from(result.data, 'base64'));
  console.log('saved', OUT, errors.length ? 'console errors: ' + errors.join(' | ') : 'no console errors');
  code = errors.length ? 1 : 0;
} catch (e) {
  console.error(e?.message ?? String(e));
} finally {
  if (ws) ws.close();
  if (proc.exitCode === null && !startErr) await new Promise((r) => { proc.once('exit', r); proc.kill(); setTimeout(() => { proc.kill('SIGKILL'); r(); }, 3000); });
  try { rmSync(PROFILE, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 }); } catch (e) { console.error('could not remove the browser profile', PROFILE); }
}
process.exit(code);
