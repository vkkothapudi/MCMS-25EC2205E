"""Block-connection diagrams for the build guides, drawn from the real files:
GRC from rdswake_demo.grc, Simulink from build_rdswake_simulink.m, RF with schemdraw."""
import re, subprocess, yaml, sys
OUT = sys.argv[1] if len(sys.argv) > 1 else '.'

# ---------------- GNU Radio ----------------
STEP = {}  # block id -> (step no, title, params, group)
GRC = [
    ('rds_encoder', 'Python Block\n"RDS alert encoder"', 'out: float, 228 kS/s', 'tx'),
    ('rds_shaping_lpf', 'Low Pass Filter', 'cutoff 2400 Hz, width 600', 'tx'),
    ('subcarrier_57k', 'Signal Source', 'float, sine 57000 Hz, amp 0.04', 'tx'),
    ('rds_mixer', 'Multiply', 'float, 2 inputs', 'tx'),
    ('programme_audio', 'Noise Source', 'float, Gaussian, amp 1', 'tx'),
    ('audio_lpf_15k', 'Low Pass Filter', 'gain 0.7, cutoff 15000 Hz', 'tx'),
    ('pilot_19k', 'Signal Source', 'float, sine 19000 Hz, amp 0.09', 'tx'),
    ('mpx_sum', 'Add', 'float, 3 inputs', 'tx'),
    ('interp_x2', 'Rational Resampler', 'fff, interp 2, decim 1', 'ch'),
    ('fm_modulator', 'Frequency Mod', 'sensitivity 2π·75k/456k', 'ch'),
    ('awgn_channel', 'Channel Model', 'noise from cnr_db', 'ch'),
    ('throttle', 'Throttle', 'complex, samp_rf', 'ch'),
    ('fm_discriminator', 'Quadrature Demod', 'gain 456k/(2π·75k)', 'rx'),
    ('decim_x2', 'Rational Resampler', 'fff, interp 1, decim 2', 'rx'),
    ('rds_downconvert_57k', 'Frequency Xlating\nFIR Filter', 'fcc, decim 12, centre 57000', 'rx'),
    ('rds_wake_rx', 'Python Block\n"RDS-Wake receiver"', 'period, window, district', 'rx'),
    ('mpx_spectrum', 'QT GUI Frequency Sink', 'float, bw samp_mpx', 'sink'),
    ('rds_symbols', 'QT GUI Constellation Sink', 'complex', 'sink'),
    ('flags_decim', 'Keep 1 in N', 'float, N 190', 'sink'),
    ('flags_decim2', 'Keep 1 in N', 'float, N 190', 'sink'),
    ('wake_timeline', 'QT GUI Time Sink', 'float, 2 inputs, 100 S/s', 'sink'),
    ('event_log', 'Message Debug', 'print port', 'sink'),
]
COL = {'tx': '#dbeafe', 'ch': '#fef3c7', 'rx': '#dcfce7', 'sink': '#f3e8ff', 'ctl': '#f1f5f9'}
from PIL import Image

def parts(title, nodes, edges, groups, fname, note=None):
    """nodes: {id: (label, group)}; edges: [(a, ap, b, bp)]; groups: [(group, caption)]
    Draws each group as its own left-to-right panel and stacks the panels."""
    imgs = []
    for gi, (grp_, cap) in enumerate(groups):
        ids = [n for n, (_, gg) in nodes.items() if gg == grp_]
        L = ['digraph P { rankdir=LR; nodesep=0.3; ranksep=0.55; node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11]; edge [fontname="Helvetica", fontsize=9, arrowsize=0.7];',
             'labelloc=t; labeljust=l; fontname="Helvetica-Bold"; fontsize=13; label="%s";' % cap]
        for n in ids:
            L.append('%s [label="%s", fillcolor="%s"];' % (n, nodes[n][0], COL[grp_]))
        stub = 0
        for a_, ap, b_, bp in edges:
            sty = ' style=dashed' if not str(ap).isdigit() else ''
            if a_ in ids and b_ in ids:
                L.append('%s -> %s [label="%s→%s"%s];' % (a_, b_, ap, bp, sty))
            elif a_ in ids:
                stub += 1
                L.append('x%d [shape=cds, style=filled, fillcolor="#e2e8f0", label="to %s"]; %s -> x%d [label="%s→%s"%s];' % (stub, nodes[b_][0].split('  ')[0], a_, stub, ap, bp, sty))
            elif b_ in ids:
                stub += 1
                L.append('y%d [shape=cds, style=filled, fillcolor="#e2e8f0", label="from %s"]; y%d -> %s [label="%s→%s"%s];' % (stub, nodes[a_][0].split('  ')[0], stub, b_, ap, bp, sty))
        if gi == 0 and note:
            L.append('note [shape=note, style=filled, fillcolor="%s", label="%s"];' % (COL['ctl'], note))
        L.append('}')
        open('/tmp/p.dot', 'w').write('\n'.join(L))
        subprocess.run(['dot', '-Tpng', '-Gdpi=110', '/tmp/p.dot', '-o', '/tmp/p%d.png' % gi], check=True)
        imgs.append(Image.open('/tmp/p%d.png' % gi).convert('RGB'))
    from PIL import ImageDraw, ImageFont
    W = max(i.width for i in imgs) + 40
    try:
        f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
    except Exception:
        f = None
    H = sum(i.height for i in imgs) + 70 + 20 * len(imgs)
    out = Image.new('RGB', (W, H), 'white')
    ImageDraw.Draw(out).text((20, 18), title, fill='#0f172a', font=f)
    y = 70
    for i in imgs:
        out.paste(i, (20, y)); y += i.height + 20
        ImageDraw.Draw(out).line([(20, y - 10), (W - 20, y - 10)], fill='#cbd5e1', width=2)
    out.save(OUT + '/' + fname)

g = yaml.safe_load(open('rdswake_demo.grc'))
nodes = {}
for i, (bid, t, p, grp_) in enumerate(GRC, 1):
    nodes[bid] = ('B%d  %s\\n%s' % (i, t.replace('\n', '\\n').replace('"', '\\"'), p), grp_)
edges = [tuple(c) for c in g['connections']]
parts('RDS-Wake in GNU Radio Companion: blocks B1-B22 and every connection (output port → input port)', nodes, edges,
      [('tx', 'Part 1. Transmitter: RDS + pilot + audio = MPX (228 kS/s)'), ('ch', 'Part 2. FM modulator and noisy channel (456 kS/s)'),
       ('rx', 'Part 3. Receiver: FM demodulation, 57 kHz down-conversion, RDS-Wake'), ('sink', 'Part 4. Displays')],
      'fig_grc_blocks.png',
      'Variables and controls (no wires):\\nVariable: samp_mpx 228000, samp_rf 456000,\\ndeviation 75000, tx_district 0x0A07, alert_start 10\\nImport: import math\\nQT GUI Range: cnr_db, period_s, window_s\\nQT GUI Chooser: my_district')

# ---------------- Simulink (parsed from the builder) ----------------
src = open('matlab/build_rdswake_simulink.m').read()
blocks = []
for m in re.finditer(r"(?:add\((\w+|'[^']+'), '([^']+)'|mfun\('([^']+)')", src):
    if m.group(3):
        blocks.append((m.group(3), 'MATLAB Function'))
    else:
        lib = m.group(1).strip("'")
        lib = {'FIR': 'Discrete FIR Filter', 'SINE': 'Sine Wave', 'RT': 'Rate Transition', 'CONST': 'Constant'}.get(lib, lib.split('/')[-1])
        blocks.append((m.group(2), lib))
wires = re.findall(r"wire\('([^/]+)/(\d+)', '([^/]+)/(\d+)'\)", src)
names = [b for b, _ in blocks]
def grp(n):
    i = names.index(n)
    return 'tx' if i < 13 else 'ch' if i < 22 else 'rx' if i < 37 else 'sink'
key = {n: 'n%d' % i for i, n in enumerate(names, 1)}
nodes = {key[n]: ('S%d  %s\\n(%s)' % (i, n, lib), grp(n)) for i, (n, lib) in enumerate(blocks, 1)}
edges = [(key[a_], ap, key[b_], bp) for a_, ap, b_, bp in wires]
parts('RDS-Wake in Simulink: blocks S1-S%d and every connection (output port → input port)' % len(blocks), nodes, edges,
      [('tx', 'Part 1. Transmitter (sample time TS_MPX = 1/228000 s)'), ('ch', 'Part 2. FM modulator and noisy channel (TS_RF = 1/456000 s)'),
       ('rx', 'Part 3. Receiver (back to TS_MPX, then TS_RDS = 1/19000 s)'), ('sink', 'Part 4. Scopes, logging and display')],
      'fig_simulink_blocks.png')
open(OUT + '/_simulink_blocks.txt', 'w').write('\n'.join('%s\t%s' % b for b in blocks) + '\n---\n' + '\n'.join('\t'.join(w) for w in wires))

# ---------------- RF schematics ----------------
import schemdraw
import schemdraw.elements as elm
from schemdraw import dsp
schemdraw.config(fontsize=11)
with schemdraw.Drawing(file=OUT + '/fig_rf_bpf_schematic.png', show=False, dpi=130) as d:
    d.config(unit=3)
    d += elm.Label().label('FM-band band-pass filter: 3rd-order Chebyshev, 0.1 dB ripple, 50 Ω', fontsize=12).at((7.5, 4.6))
    # port 1
    d += elm.Dot(open=True).at((0, 3)).label('PORT 1 (50 Ω)', loc='top')
    d += elm.Line().right().length(2).label('node "in"', loc='bottom', ofst=0.15)
    n_in = d.here
    d += elm.Dot()
    d += elm.Capacitor().down().at(n_in).length(3).label('C1\n130 pF', loc='bottom', ofst=0.2)
    d += elm.Ground()
    d += elm.Line().right().at(n_in).length(2)
    t1 = d.here
    d += elm.Dot()
    d += elm.Inductor2().down().at(t1).length(3).label('L1\n20 nH\nQ 50', loc='bottom', ofst=0.2)
    d += elm.Ground()
    d += elm.Inductor2().right().at(t1).length(3).label('L2  390 nH, Q 50', loc='top')
    d += elm.Dot().label('n2', loc='bottom')
    d += elm.Capacitor().right().length(3).label('C2  6.8 pF', loc='top')
    t3 = d.here
    d += elm.Dot()
    d += elm.Inductor2().down().at(t3).length(3).label('L3\n20 nH\nQ 50', loc='bottom', ofst=0.2)
    d += elm.Ground()
    d += elm.Line().right().at(t3).length(2).label('node "out"', loc='bottom', ofst=0.15)
    n_out = d.here
    d += elm.Dot()
    d += elm.Capacitor().down().at(n_out).length(3).label('C3\n130 pF', loc='bottom', ofst=0.2)
    d += elm.Ground()
    d += elm.Line().right().at(n_out).length(2)
    d += elm.Dot(open=True).label('PORT 2 (50 Ω)', loc='top')

with schemdraw.Drawing(file=OUT + '/fig_rf_chain.png', show=False, dpi=130) as d:
    d.config(unit=2.5)
    d += elm.Label().label('Receive chain with antenna L-match (each block is one ADS / AWR schematic or data file)', fontsize=12).at((8, 3.2))
    d += (a := elm.Antenna().at((0, 1)).label('λ/4 whip\n≈ 36.5 Ω', loc='left'))
    d += elm.Inductor2().right().at(a.start).length(3).label('Ls  36 nH', loc='top')
    n = d.here
    d += elm.Dot()
    d += elm.Capacitor().down().at(n).length(2.2).label('Cp 20 pF', loc='bottom', ofst=0.2)
    d += elm.Ground()
    d += elm.Line().right().at(n).length(1.5).label('50 Ω', loc='top')
    d += (bx := dsp.Box(w=3, h=1.4).anchor('W').label('FM band-pass\nfilter (fm_bpf)'))
    d += dsp.Line().right().at(bx.E).length(1.5)
    d += (am := dsp.Amp().anchor('input').label('LNA\n15 dB, NF 1 dB', loc='bottom', ofst=0.3))
    d += dsp.Line().right().at(am.out).length(1.5)
    d += dsp.Box(w=3.4, h=1.4).anchor('W').label('FM tuner IC\n(RDS decoder)')

print('diagrams done')

# ---------------- end-to-end RF receiver with nodes ----------------
with schemdraw.Drawing(file=OUT + '/fig_e2e_chain.png', show=False, dpi=130) as d:
    d.config(unit=2.2, fontsize=10)
    d += elm.Label().label('End-to-end RF receiver for ADS / AWR: nodes N0-N6 (expected levels for −90 dBm at the antenna)', fontsize=11).at((14, 3.4))
    d += (a := elm.Antenna().at((0, 1)).label('N0\n−90.0 dBm\n98 MHz', loc='left'))
    d += (b1 := dsp.Box(w=2.2, h=1.2).anchor('W').at(a.start).label('L-match\n36 nH/20 pF'))
    d += dsp.Line().right().at(b1.E).length(1.9).label('N1\n−90.1', loc='top')
    d += (b2 := dsp.Box(w=2.2, h=1.2).anchor('W').label('BPF\n87.5–108'))
    d += dsp.Line().right().at(b2.E).length(1.9).label('N2\n−91.2', loc='top')
    d += (am := dsp.Amp().anchor('input').label('LNA\n15 dB', loc='bottom', ofst=.2))
    d += dsp.Line().right().at(am.out).length(1.9).label('N3\n−76.2', loc='top')
    d += (mx := dsp.Mixer().anchor('W').label('Mixer', loc='top', ofst=.2))
    d += dsp.Line().down().at(mx.S).length(1.0)
    d += (osc := dsp.Oscillator().anchor('N'))
    d += elm.Label().at((osc.center[0] + 2.4, osc.center[1])).label('LO 108.7 MHz, +7 dBm')
    d += dsp.Line().right().at(mx.E).length(1.9).label('N4  −82.7\n(10.7 MHz)', loc='top')
    d += (b3 := dsp.Box(w=2.4, h=1.2).anchor('W').label('IF filter\n10.7 MHz\n180 kHz'))
    d += dsp.Line().right().at(b3.E).length(1.9).label('N5\n−86.7', loc='top')
    d += (am2 := dsp.Amp().anchor('input').label('IF amp\n40 dB', loc='bottom', ofst=.2))
    d += dsp.Line().right().at(am2.out).length(1.9).label('N6\n−46.7 dBm', loc='top')
    d += dsp.Box(w=2.6, h=1.2).anchor('W').label('FM demod\n→ P7 … P12')
print('e2e diagram done')
