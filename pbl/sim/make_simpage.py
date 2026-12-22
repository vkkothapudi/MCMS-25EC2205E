"""Builds the portal's Simulation tab data for one project:
   pbl/sim/<reg>/page.json  (HTML sections, equations marked for KaTeX)
   pbl/sim/<reg>/kit.json   (every kit file as text, zipped in the browser)
   pbl/sim/<reg>/fig/*.png  (result figures)"""
import json, os, re, sys, shutil, html, base64
import subprocess

reg, src, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out + '/fig', exist_ok=True)

def mdx(text):
    eqs = []
    def keep(m, disp):
        eqs.append((m.group(1).strip(), disp))
        return '@@EQ%d@@' % (len(eqs) - 1)
    text = re.sub(r'\$\$(.+?)\$\$', lambda m: keep(m, True), text, flags=re.S)
    text = re.sub(r'(?<![\\$])\$([^$\n]+?)\$', lambda m: keep(m, False), text)
    h = subprocess.run(['node', '-e', "const {marked}=require('/tmp/kt/node_modules/marked');let s='';process.stdin.on('data',d=>s+=d).on('end',()=>process.stdout.write(marked.parse(s)))"], input=text, capture_output=True, text=True, check=True).stdout
    def put(m):
        tex, disp = eqs[int(m.group(1))]
        t = html.escape(tex, quote=True)
        return ('<div class="eq" data-tex="%s"></div>' if disp else '<span class="eq il" data-tex="%s"></span>') % t
    h = re.sub(r'<p>\s*@@EQ(\d+)@@\s*</p>', put, h)
    h = re.sub(r'@@EQ(\d+)@@', put, h)
    h = h.replace('<table>', '<div class="tbl"><table class="sv">').replace('</table>', '</table></div>')
    return h

readme = open(os.path.join(src, 'README.md')).read()
parts = re.split(r'^## ', readme, flags=re.M)
head, secs = parts[0], parts[1:]
sections = []
FIGS = {
    '1.': [('fig_rq1_current_latency.png', 'RQ1 from the GNU Radio sweep: average standby current and alert latency against wake period.'),
           ('fig_rq2_miss_vs_cnr.png', 'RQ2 from the GNU Radio quick sweep: fraction of alerts missed against channel CNR.')],
    '2.': [('fig_matlab_one_run.png', 'MATLAB script, Part A (run in GNU Octave): received MPX spectrum, RDS constellation and wake timeline.')],
    '3.': [('fig_bpf_expected.png', 'FM-band filter: expected S21 and S11 (ABCD calculation and ngspice check). Overlay your ADS or AWR result on this.')],
}
for s in secs:
    title, body = s.split('\n', 1)
    title = title.strip()
    if title.startswith('Files'):
        continue
    body = re.sub(r'^---\s*$', '', body, flags=re.M)
    h = mdx(body)
    key = title[:2]
    for f, cap in FIGS.get(key, []):
        h += '<figure><img src="sim/%s/_portal/fig/%s" alt="%s" loading="lazy"><figcaption>%s</figcaption></figure>' % (reg, f, html.escape(cap), html.escape(cap))
    if key == '3.':
        h += '<p><b>Step-by-step ADS and AWR guides</b> (placing parts, wiring every node, simulating): see <i>Build the block diagrams yourself, step by step</i> above.</p>'
    sections.append([re.sub(r'^\d+\.\s*', '', title), h])

BUILD = [('gnuradio/BUILD_GUIDE_GRC.md', 'GNU Radio Companion: 22 blocks, 22 wires, from empty canvas to run', ['fig_grc_blocks.png']),
         ('matlab/BUILD_GUIDE_SIMULINK.md', 'Simulink: 43 blocks, 47 wires, probe points and end-to-end link', ['fig_simulink_blocks.png']),
         ('rf/guide_ads.md', 'Keysight ADS: filter, match, cascade and the end-to-end receiver (antenna to IF, Harmonic Balance)', ['fig_rf_bpf_schematic.png', 'fig_rf_chain.png', 'fig_e2e_chain.png']),
         ('rf/guide_awr.md', 'Cadence AWR Microwave Office / VSS: filter, match, cascade and the end-to-end receiver', ['fig_rf_bpf_schematic.png', 'fig_rf_chain.png', 'fig_e2e_chain.png'])]
bh = '<p>Each guide takes you from an empty canvas to a finished simulation: placing every block, setting every parameter, making every wire (with a tick-off table), running, and what you should see. Open a guide, keep its connection diagram beside it, and build. The ready-made files in the kit give the same result, so use them to check your build.</p>'
for i, (g, label, figs) in enumerate(BUILD):
    gt = open(os.path.join(src, g)).read().split('\n', 1)[1]
    fh = ''.join('<figure><a href="sim/%s/_portal/fig/%s" target="_blank" rel="noopener"><img src="sim/%s/_portal/fig/%s" alt="Connection diagram" loading="lazy"></a><figcaption>Connection diagram (click to enlarge).</figcaption></figure>' % (reg, f, reg, f) for f in figs)
    bh += '<details class="fill"%s><summary>%s</summary><div class="fillx simguide">%s%s</div></details>' % (' open' if i == 0 else '', label, fh, mdx(gt))
sections.insert(1, ['Build the block diagrams yourself, step by step', bh])
pr = open(os.path.join(src, 'probes', 'PROBES.md')).read().split('\n', 1)[1]
PF = {'P1.': ['P01_encoder_output.png'], 'P2.': ['P02_rds_shaping_filter.png'], 'P3.': ['P03_rds_on_57kHz.png'],
      'P4.': ['P04_mpx.png'], 'P5.': ['P05_fm_modulator.png'], 'P6.': ['P06_channel.png'], 'P7.': ['P07_fm_discriminator.png'],
      'P8.': ['P08_rds_downconversion.png'], 'P9.': ['P09_carrier_phase.png'], 'P10': ['P10_matched_filter_timing.png'],
      'P11': ['P11_block_sync.png'], 'P12': ['P12_wake_timeline.png'],
      'RF ': ['fig_e2e_chain.png', 'fig_e2e_levels.png', 'fig_e2e_image.png', 'fig_e2e_link.png']}
chunks = re.split(r'^## ', pr, flags=re.M)
ph = mdx(chunks[0])
for c in chunks[1:]:
    title, body = c.split('\n', 1)
    figs = PF.get(title[:3], [])
    CAP = {'fig_e2e_chain.png': 'End-to-end RF receiver with nodes N0-N6', 'fig_e2e_levels.png': 'Signal, noise, noise figure and SNR at each node',
           'fig_e2e_image.png': 'Image rejection of the front-end filter', 'fig_e2e_link.png': 'Antenna level to CNR to missed alerts'}
    fh = ''.join('<figure><img src="sim/%s/_portal/fig/%s" alt="%s" loading="lazy"><figcaption>%s (click to enlarge)</figcaption></figure>' % (reg, f, html.escape(CAP.get(f, title)), html.escape(CAP.get(f, title))) for f in figs)
    ph += '<details class="fill"%s><summary>%s</summary><div class="fillx simguide">%s%s</div></details>' % (' open' if title.startswith('P1.') else '', html.escape(title), fh, mdx(body))
sections.insert(2, ['Signal at every block: what, where, how and why (P1–P12, RF nodes N0–N6)', ph])
intro = mdx(re.sub(r'^# .*\n', '', head))

for root_, _, fs_ in os.walk(src):
    for f in fs_:
        if f.endswith('.png') and '_portal' not in root_:
            shutil.copy(os.path.join(root_, f), out + '/fig/' + f)

files = {}
for root, _, fs in os.walk(src):
    for f in sorted(fs):
        p = os.path.join(root, f)
        rel = os.path.relpath(p, src)
        if f.endswith('.png'):
            files[rel] = {'b64': base64.b64encode(open(p, 'rb').read()).decode()}
        else:
            files[rel] = open(p).read()
GROUPS = [['Whole kit', ''], ['GNU Radio', 'gnuradio/'], ['Python only', 'python/'],
          ['MATLAB and Simulink', 'matlab/'], ['ADS and AWR (RF)', 'rf/']]
json.dump({'reg': reg, 'files': files}, open(out + '/kit.json', 'w'))
page = {'reg': reg, 'project': 'RDS-Wake: disaster-alert FM receiver', 'updated': '22 Dec 2026',
        'intro': intro, 'sections': sections, 'groups': GROUPS,
        'figs': sorted(f for f in os.listdir(out + '/fig')),
        'list': sorted([k, len(v) if isinstance(v, str) else len(v['b64']) * 3 // 4] for k, v in files.items())}
json.dump(page, open(out + '/page.json', 'w'))
print('sections', [s[0] for s in sections], 'files', len(files))
