"""Connection diagrams for the IQ-Print build guides (from the real files)."""
import re, subprocess, sys, yaml
import schemdraw, schemdraw.elements as elm
from schemdraw import dsp
from PIL import Image, ImageDraw, ImageFont
PK = sys.argv[1]
COL = {'tx': '#dbeafe', 'ch': '#fef3c7', 'rx': '#dcfce7', 'sink': '#f3e8ff', 'ctl': '#f1f5f9'}


def render(dot, out):
    open('/tmp/d.dot', 'w').write(dot)
    subprocess.run(['dot', '-Tpng', '-Gdpi=110', '/tmp/d.dot', '-o', out], check=True)


# GRC
g = yaml.safe_load(open(PK + '/gnuradio/iqprint_demo.grc'))
GB = [('iqprint_devices', 'B1  Python Block\\n"IQ-Print device bank"', 'device, attack, temp', 'tx'),
      ('channel', 'B2  Channel Model', 'noise from esn0_db,\\nfreq offset from gw_ppm', 'ch'),
      ('throttle', 'B3  Throttle', 'complex, samp_rate', 'ch'),
      ('iqprint_gateway', 'B4  Python Block\\n"IQ-Print gateway"', 'tracking, tau 26', 'rx'),
      ('rx_spectrum', 'B5  QT GUI Frequency Sink', 'complex, 400 kHz', 'sink'),
      ('symbols', 'B6  QT GUI Constellation Sink', 'complex, 256 points', 'sink'),
      ('decision', 'B7  QT GUI Time Sink', 'float, 2 inputs, 40 kS/s', 'sink'),
      ('events', 'B8  Message Debug', 'print port', 'sink')]
L = ['digraph G { rankdir=LR; nodesep=0.35; ranksep=0.6; node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11]; edge [fontname="Helvetica", fontsize=9];',
     'labelloc=t; fontname="Helvetica-Bold"; fontsize=14; label="IQ-Print in GNU Radio Companion: blocks B1-B8 and every connection (output port → input port)";']
for bid, t, p, gr in GB:
    L.append('%s [label="%s\\n%s", fillcolor="%s"];' % (bid, t.replace('"', '\\"'), p, COL[gr]))
for a, ap, b, bp in g['connections']:
    L.append('%s -> %s [label="%s→%s"%s];' % (a, b, ap, bp, ' style=dashed' if ap == 'events' else ''))
L.append('ctl [shape=note, style=filled, fillcolor="%s", label="Variables and controls (no wires):\\nVariable samp_rate 400000, f_carrier 433.92e6; Import: import math\\nQT GUI Chooser: device, attack, tracking\\nQT GUI Range: temp_c, esn0_db, gw_ppm"];' % COL['ctl'])
L.append('}')
render('\n'.join(L), PK + '/gnuradio/fig_grc_blocks.png')

# Simulink
src = open(PK + '/matlab/build_iqprint_simulink.m').read()
blocks = []
for m in re.finditer(r"(?:add\((\w+|'[^']+'), '([^']+)'|mfun\('([^']+)')", src):
    if m.group(3):
        blocks.append((m.group(3), 'MATLAB Function'))
    else:
        lib = m.group(1).strip("'"); lib = {'CONST': 'Constant'}.get(lib, lib.split('/')[-1])
        blocks.append((m.group(2), lib))
wires = re.findall(r"wire\('([^/]+)/(\d+)', '([^/]+)/(\d+)'\)", src)
names = [b for b, _ in blocks]
def grp(n):
    i = names.index(n)
    return 'tx' if i < 8 else 'ch' if i < 11 else 'rx' if i < 19 else 'sink'
key = {n: 'n%d' % i for i, n in enumerate(names, 1)}
imgs = []
for gi, (gname, cap) in enumerate([('tx', 'Part 1. Board (transmitter), one packet frame every 6.4 ms'), ('ch', 'Part 2. Radio channel'),
                                   ('rx', 'Part 3. Gateway front end and classifier'), ('sink', 'Part 4. Displays, scope and logging')]):
    ids = [n for n in names if grp(n) == gname]
    L = ['digraph P { rankdir=LR; nodesep=0.3; ranksep=0.55; node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11]; edge [fontname="Helvetica", fontsize=9];',
         'labelloc=t; labeljust=l; fontname="Helvetica-Bold"; fontsize=13; label="%s";' % cap]
    for n in ids:
        L.append('%s [label="S%d  %s\\n(%s)", fillcolor="%s"];' % (key[n], names.index(n) + 1, n, dict(blocks)[n], COL[gname]))
    st = 0
    for a, ap, b, bp in wires:
        if a in ids and b in ids:
            L.append('%s -> %s [label="%s→%s"];' % (key[a], key[b], ap, bp))
        elif a in ids:
            st += 1; L.append('x%d [shape=cds, style=filled, fillcolor="#e2e8f0", label="to S%d"]; %s -> x%d [label="%s→%s"];' % (st, names.index(b) + 1, key[a], st, ap, bp))
        elif b in ids:
            st += 1; L.append('y%d [shape=cds, style=filled, fillcolor="#e2e8f0", label="from S%d"]; y%d -> %s [label="%s→%s"];' % (st, names.index(a) + 1, st, key[b], ap, bp))
    L.append('}')
    render('\n'.join(L), '/tmp/sp%d.png' % gi); imgs.append(Image.open('/tmp/sp%d.png' % gi).convert('RGB'))
W = max(i.width for i in imgs) + 40; H = sum(i.height for i in imgs) + 90 + 20 * len(imgs)
out = Image.new('RGB', (W, H), 'white'); dr = ImageDraw.Draw(out)
try:
    fnt = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
except Exception:
    fnt = None
dr.text((20, 18), 'IQ-Print in Simulink: blocks S1-S%d and every connection (output port → input port)' % len(blocks), fill='#0f172a', font=fnt)
y = 70
for i in imgs:
    out.paste(i, (20, y)); y += i.height + 20
out.save(PK + '/matlab/fig_simulink_blocks.png')
open('/tmp/sl_blocks.txt', 'w').write('\n'.join('S%d\t%s\t%s' % (k + 1, b, l) for k, (b, l) in enumerate(blocks)) + '\n---\n' + '\n'.join('\t'.join(w) for w in wires))

# RF schematics
schemdraw.config(fontsize=11)
with schemdraw.Drawing(file=PK + '/rf/fig_rf_rccr_schematic.png', show=False, dpi=130) as d:
    d.config(unit=2.6)
    d += elm.Label().label('RC-CR quadrature split of the IQ modulator LO (433.92 MHz)', fontsize=12).at((4.5, 4.4))
    d += elm.Dot(open=True).at((0, 2)).label('PORT 1\nLO 50 Ω', loc='left')
    d += elm.Line().right().length(1.5).label('node lo', loc='bottom')
    n = d.here
    d += elm.Dot()
    d += elm.Line().up().length(1.5)
    d += elm.Resistor().right().label('RI 110 Ω')
    ni = d.here
    d += elm.Dot().label('i', loc='top')
    d += elm.Capacitor().down().at(ni).length(1.6).label('CI\n3.3 pF', loc='bottom'); d += elm.Ground()
    d += elm.Line().right().at(ni).length(2); d += elm.Dot(open=True).label('PORT 2  I out\n1 kΩ', loc='right')
    d += elm.Line().down().at(n).length(1.5)
    d += elm.Capacitor().right().label('CQ 3.3 pF', loc='bottom')
    nq = d.here
    d += elm.Dot().label('q', loc='top')
    d += elm.Resistor().down().at(nq).length(1.6).label('RQ\n110 Ω', loc='bottom'); d += elm.Ground()
    d += elm.Line().right().at(nq).length(2); d += elm.Dot(open=True).label('PORT 3  Q out\n1 kΩ', loc='right')

with schemdraw.Drawing(file=PK + '/rf/fig_rf_bpf_schematic.png', show=False, dpi=130) as d:
    d.config(unit=3)
    d += elm.Label().label('Gateway band-pass filter 390-480 MHz: 3rd-order Chebyshev, 0.1 dB, 50 Ω', fontsize=12).at((7.5, 4.6))
    d += elm.Dot(open=True).at((0, 3)).label('PORT 1 (50 Ω)', loc='top')
    d += elm.Line().right().length(2).label('node "in"', loc='bottom', ofst=0.15)
    n_in = d.here; d += elm.Dot()
    d += elm.Capacitor().down().at(n_in).length(3).label('C1\n36 pF', loc='bottom', ofst=0.2); d += elm.Ground()
    d += elm.Line().right().at(n_in).length(2); t1 = d.here; d += elm.Dot()
    d += elm.Inductor2().down().at(t1).length(3).label('L1\n3.6 nH\nQ 40', loc='bottom', ofst=0.2); d += elm.Ground()
    d += elm.Inductor2().right().at(t1).length(3).label('L2  100 nH, Q 40', loc='top')
    d += elm.Dot().label('n2', loc='bottom')
    d += elm.Capacitor().right().length(3).label('C2  1.3 pF', loc='top')
    t3 = d.here; d += elm.Dot()
    d += elm.Inductor2().down().at(t3).length(3).label('L3\n3.6 nH\nQ 40', loc='bottom', ofst=0.2); d += elm.Ground()
    d += elm.Line().right().at(t3).length(2).label('node "out"', loc='bottom', ofst=0.15)
    n_out = d.here; d += elm.Dot()
    d += elm.Capacitor().down().at(n_out).length(3).label('C3\n36 pF', loc='bottom', ofst=0.2); d += elm.Ground()
    d += elm.Line().right().at(n_out).length(2); d += elm.Dot(open=True).label('PORT 2 (50 Ω)', loc='top')

with schemdraw.Drawing(file=PK + '/rf/fig_rf_chain.png', show=False, dpi=130) as d:
    d.config(unit=2.2, fontsize=10)
    d += elm.Label().label('Gateway receive chain at 433.92 MHz (cumulative NF after each stage)', fontsize=11).at((10, 3.2))
    d += (a := elm.Antenna().at((0, 1)).label('λ/4 whip 17.3 cm\n≈36.5 Ω', loc='left'))
    d += (b1 := dsp.Box(w=2.4, h=1.2).anchor('W').at(a.start).label('L-match\n8.2 nH / 4.3 pF'))
    d += dsp.Line().right().at(b1.E).length(1.8).label('NF 0.1 dB', loc='top')
    d += (b2 := dsp.Box(w=2.4, h=1.2).anchor('W').label('BPF\n390–480 MHz'))
    d += dsp.Line().right().at(b2.E).length(1.8).label('1.81 dB', loc='top')
    d += (am := dsp.Amp().anchor('input').label('LNA\n18 dB, NF 1.2', loc='bottom', ofst=.2))
    d += dsp.Line().right().at(am.out).length(1.8).label('3.01 dB', loc='top')
    d += (b3 := dsp.Box(w=3.0, h=1.2).anchor('W').label('SDR receiver\n(NF 6 dB)'))
    d += dsp.Line().right().at(b3.E).length(1.8).label('3.16 dB', loc='top')
    d += dsp.Box(w=3.0, h=1.2).anchor('W').label('Gateway DSP\nP8 … P12')
print('diagrams ok')
