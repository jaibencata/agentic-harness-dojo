#!/usr/bin/env python3
"""Bundle the app and three.js (esbuild), inline the layout and the GLB, and write:
  dist/week_replay.html   the page body to publish (no <html>/<head>: the host adds the skeleton)
  dist/dev.html           the same as a full document, for local testing
  dist/csp_test.html      the same behind a strict CSP like the artifact host's, to catch blocked loads
Placeholders in web/index.html ({{TITLE}}, {{BRAND}}, ...) come from config/client.json.
three.js is bundled into the page, so it loads offline and behind company firewalls (no CDN). It is
read from this folder's own node_modules/ (gitignored), installed there on the first build.
"""
import base64, json, os, re, shutil, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
THREE = '0.170.0'        # pin: the app's addons imports match this version
ESBUILD = 'esbuild@0.24.0'

def node_dir():
    """a directory whose node is >= 18 (an old node earlier on PATH breaks npx/esbuild)"""
    cands = [os.environ.get('NODE_DIR'), os.path.dirname(shutil.which('node') or ''), '/opt/homebrew/bin', '/usr/local/bin', '/usr/bin']
    for d in cands:
        if not d:
            continue
        exe = os.path.join(d, 'node')
        if not os.path.exists(exe):
            continue
        try:
            v = subprocess.run([exe, '-v'], capture_output=True, text=True).stdout.strip()
            if int(v.lstrip('v').split('.')[0]) >= 18:
                return d
        except Exception:
            pass
    sys.exit('need node >= 18 (set NODE_DIR to its folder)')

def ensure_three(nd, env):
    """three.js THREE in ROOT/node_modules, installed there if missing; leaves no package.json behind"""
    mods = os.path.join(ROOT, 'node_modules')
    pkg = os.path.join(mods, 'three', 'package.json')
    if os.path.exists(pkg) and json.load(open(pkg)).get('version') == THREE:
        return mods
    free = shutil.disk_usage(ROOT).free / 1e9
    if free < 2:
        sys.exit(f'only {free:.0f} GB free; need 2 GB before installing three {THREE} (free space, or install it yourself)')
    had = {f: os.path.exists(os.path.join(ROOT, f)) for f in ('package.json', 'package-lock.json')}
    r = subprocess.run([os.path.join(nd, 'npm'), 'install', '--prefix', ROOT, '--no-save', '--no-package-lock', '--no-audit', '--no-fund', f'three@{THREE}'],
                       env=env, capture_output=True, text=True)
    for f, was in had.items():
        if not was and os.path.exists(os.path.join(ROOT, f)):
            os.remove(os.path.join(ROOT, f))
    if r.returncode or not os.path.exists(pkg):
        print(r.stdout, r.stderr)
        sys.exit(f'could not install three {THREE} into {os.path.relpath(mods, ROOT)}/')
    return mods

client = json.load(open(os.path.join(ROOT, 'config', 'client.json')))
nd = node_dir()
env = dict(os.environ, PATH=nd + os.pathsep + os.environ.get('PATH', ''))
env['NODE_PATH'] = ensure_three(nd, env)
os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
bundle = os.path.join(ROOT, 'build', 'app.bundle.js')
cmd = [os.path.join(nd, 'npx'), '-y', ESBUILD, os.path.join(ROOT, 'web', 'src', 'app.js'), '--bundle', '--format=esm', '--target=es2022',
       '--minify', '--legal-comments=eof', '--outfile=' + bundle]
r = subprocess.run(cmd, env=env, capture_output=True, text=True)
if r.returncode:
    print(r.stdout, r.stderr)
    sys.exit(1)
lay_p, glb_p = os.path.join(ROOT, 'build', 'layout.json'), os.path.join(ROOT, 'build', 'world.glb')
if not os.path.exists(glb_p) or os.path.getmtime(glb_p) < os.path.getmtime(lay_p):
    sys.exit('build/world.glb is missing or older than build/layout.json: run the Blender step first')
js = open(bundle).read().replace('</script', '<\\/script')
layout = json.load(open(os.path.join(ROOT, 'build', 'layout.json')))
layout_js = json.dumps(layout, separators=(',', ':')).replace('</', '<\\/')
glb = base64.b64encode(open(os.path.join(ROOT, 'build', 'world.glb'), 'rb').read()).decode()
tpl = open(os.path.join(ROOT, 'web', 'index.html')).read()
steps = re.findall(r"STEPS = \[([^\]]*)\]", open(os.path.join(ROOT, 'web', 'src', 'scenario.js')).read())
plan_step = (re.findall(r"'([^']*)'", steps[0])[1] if steps and len(re.findall(r"'([^']*)'", steps[0])) > 1 else 'Plan')
fill = {'TITLE': client.get('title', 'Week Replay'), 'SHORT': client.get('short', client.get('name', '')),
        'BRAND': client.get('brand', '#1d6b73'), 'BRAND_LIGHT': client.get('brandLight', '#5fa3ab'), 'BRAND_DARK': client.get('brandDark', '#134a50'),
        'PLAN_STEP': plan_step}
for k, v in fill.items():
    tpl = tpl.replace('{{%s}}' % k, v)
left = re.findall(r'\{\{[A-Z_]+\}\}', tpl)
if left:
    sys.exit('unfilled placeholders in web/index.html: %s' % sorted(set(left)))
body = (tpl + '\n<script>window.SIM_LAYOUT=' + layout_js + ';</script>\n'
        + '<script>window.SIM_GLB="' + glb + '";</script>\n'
        + '<script type="module">' + js + '</script>\n')
# a shared page must not carry this machine's paths (a home folder in a source map or a comment)
home = re.search(r'/(Users|home)/[^/\s"\'<>]+/', body.replace(glb, ''))
if home:
    sys.exit(f'the page contains an absolute home path ({home.group(0)}...): find it in web/ or the layout and remove it')
dist = os.path.join(ROOT, 'dist')
os.makedirs(dist, exist_ok=True)
out = os.path.join(dist, 'week_replay.html')
open(out, 'w').write(body)
head = '<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
reset = '<style>:root{color-scheme:light}body{margin:0;font:14px system-ui;background:#fafaf7}img{max-width:100%}[hidden]{display:none!important}</style>'
open(os.path.join(dist, 'dev.html'), 'w').write('<!doctype html><html lang="en"><head>' + head + reset + '</head><body>' + body + '</body></html>')
csp = ("default-src 'none'; script-src 'unsafe-inline' https://cdnjs.cloudflare.com https://cdn.jsdelivr.net/npm/ https://unpkg.com "
       "https://cdn.tailwindcss.com https://code.jquery.com; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
       "img-src data: blob:; connect-src 'none'; worker-src blob:")
open(os.path.join(dist, 'csp_test.html'), 'w').write('<!doctype html><html lang="en"><head>' + head + '<meta http-equiv="Content-Security-Policy" content="' + csp + '">' + reset + '</head><body>' + body + '</body></html>')
mb = len(body) / 1e6
print('wrote', os.path.relpath(out, ROOT), '%.2f MB' % mb, '· bundle with three.js %d kB' % (len(js) / 1e3), '· glb (base64) %.2f MB' % (len(glb) / 1e6))
if mb > 15:
    print('WARNING: over 15 MB; artifact pages must stay at or under 16 MB')
