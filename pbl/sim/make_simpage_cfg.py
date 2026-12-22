"""Builds the Simulation-tab page data for one project from its kit folder
and the kit's portal.json (figures per README section, build guides, probes).
    python3 make_simpage_cfg.py REG KIT_DIR OUT_DIR"""
import base64, html, json, os, re, shutil, subprocess, sys
reg, src, out = sys.argv[1:4]
cfg = json.load(open(os.path.join(src, 'portal.json')))
os.makedirs(out + '/fig', exist_ok=True)
MARKED = os.environ.get('MARKED', '/tmp/kt/node_modules/marked')


def mdx(text):
    eqs = []
    def keep(m, disp):
        eqs.append((m.group(1).strip(), disp)); return '@@EQ%d@@' % (len(eqs) - 1)
    text = re.sub(r'\$\$(.+?)\$\$', lambda m: keep(m, True), text, flags=re.S)
    text = re.sub(r'(?<![\\$])\$([^$\n]+?)\$', lambda m: keep(m, False), text)
    h = subprocess.run(['node', '-e', "const {marked}=require('%s');let s='';process.stdin.on('data',d=>s+=d).on('end',()=>process.stdout.write(marked.parse(s)))" % MARKED],
                       input=text, capture_output=True, text=True, check=True).stdout
    def put(m):
        tex, disp = eqs[int(m.group(1))]; t = html.escape(tex, quote=True)
        return ('<div class="eq" data-tex="%s"></div>' if disp else '<span class="eq il" data-tex="%s"></span>') % t
    h = re.sub(r'<p>\s*@@EQ(\d+)@@\s*</p>', put, h); h = re.sub(r'@@EQ(\d+)@@', put, h)
    return h.replace('<table>', '<div class="tbl"><table class="sv">').replace('</table>', '</table></div>')


def fig(f, cap):
    return '<figure><img src="sim/%s/_portal/fig/%s" alt="%s" loading="lazy"><figcaption>%s (click to enlarge)</figcaption></figure>' % (reg, f, html.escape(cap), html.escape(cap))


readme = open(os.path.join(src, 'README.md')).read()
parts = re.split(r'^## ', readme, flags=re.M)
head, secs = parts[0], parts[1:]
sections = []
for s in secs:
    title, body = s.split('\n', 1); title = title.strip()
    if title.startswith('Files'):
        continue
    body = re.sub(r'^---\s*$', '', body, flags=re.M)
    h = mdx(body) + ''.join(fig(f, c) for f, c in cfg['section_figs'].get(title[:2], []))
    sections.append([re.sub(r'^\d+\.\s*', '', title), h])
bh = '<p>Each guide takes you from an empty canvas to a finished simulation: placing every block, setting every parameter, making every wire, running, and what you should see. Keep the connection diagram beside the guide while you build. The ready-made files in the kit give the same result, so you can check your build against them.</p>'
for i, (g, label, figs) in enumerate(cfg['build']):
    gt = open(os.path.join(src, g)).read().split('\n', 1)[1]
    bh += '<details class="fill"%s><summary>%s</summary><div class="fillx simguide">%s%s</div></details>' % (' open' if i == 0 else '', html.escape(label), ''.join(fig(f, 'Connection diagram') for f in figs), mdx(gt))
sections.insert(1, ['Build the block diagrams yourself, step by step', bh])
pr = open(os.path.join(src, cfg['probe_file'])).read().split('\n', 1)[1]
chunks = re.split(r'^## ', pr, flags=re.M)
ph = mdx(chunks[0])
for c in chunks[1:]:
    title, body = c.split('\n', 1)
    title = re.sub(r'\s*\(`[^`]*`\)', '', title).strip()
    ph += '<details class="fill"%s><summary>%s</summary><div class="fillx simguide">%s%s</div></details>' % (
        ' open' if title.startswith('P1.') else '', html.escape(title), ''.join(fig(f, title) for f in cfg['probe_figs'].get(title[:3], [])), mdx(body))
sections.insert(2, [cfg['probe_title'], ph])
intro = mdx(re.sub(r'^# .*\n', '', head))
for root_, _, fs_ in os.walk(src):
    for f in fs_:
        if f.endswith('.png'):
            shutil.copy(os.path.join(root_, f), out + '/fig/' + f)
files = {}
for root, dirs, fs in os.walk(src):
    dirs[:] = [d for d in dirs if d != '__pycache__']
    for f in sorted(fs):
        if f == 'portal.json':
            continue
        p = os.path.join(root, f); rel = os.path.relpath(p, src)
        files[rel] = {'b64': base64.b64encode(open(p, 'rb').read()).decode()} if f.endswith('.png') else open(p).read()
GROUPS = [['Whole kit', ''], ['GNU Radio', 'gnuradio/'], ['Python only', 'python/'], ['MATLAB and Simulink', 'matlab/'], ['ADS and AWR (RF)', 'rf/']]
json.dump({'reg': reg, 'files': files}, open(out + '/kit.json', 'w'))
page = {'reg': reg, 'project': cfg['project'], 'updated': cfg['updated'], 'intro': intro, 'sections': sections, 'groups': GROUPS,
        'figs': sorted(os.listdir(out + '/fig')), 'list': sorted([k, len(v) if isinstance(v, str) else len(v['b64']) * 3 // 4] for k, v in files.items())}
json.dump(page, open(out + '/page.json', 'w'))
print('sections', [s[0] for s in sections], 'files', len(files))
