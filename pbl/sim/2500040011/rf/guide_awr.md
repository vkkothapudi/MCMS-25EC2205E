# RDS-Wake RF front end in Cadence AWR Microwave Office: step by step

The target result is `../results/fig_bpf_expected.png`. Your S21 and S11 should overlay it closely.

## A. New project and frequencies

1. Start Microwave Office. Choose **File → New Project**, then save it as `rdswake_rf.emp`.
2. Choose **Options → Project Options → Frequencies** and set Start = 50 MHz, Stop = 200 MHz, Step = 0.25 MHz. Press **Apply**.

## B. FM-band band-pass filter: place, wire, simulate

The schematic you are building is in `fig_rf_bpf_schematic.png`.

**Basic actions in a Microwave Office schematic**

- **Place a part.** Open the **Elements** tab (bottom left), expand *Lumped Element → Capacitor* (or *Inductor*), and drag the part onto the schematic. You can also press **Ctrl+L** and type the element name (for example `INDQ`).
- **Rotate while placing:** right-click or press **Ctrl+←/→**.
- **Ground:** click the **Ground** button on the schematic toolbar.
- **Port:** click the **Port** button on the schematic toolbar.
- **Wire:** move the cursor over a node until it becomes a coil symbol. Click, move to the next node, and click again. Unconnected nodes show as small red marks.
- **Edit values:** double-click a part, or double-click a value on the schematic.

**B1. Place the parts.** Place them left to right, as in the figure:

| Step | Element | ID | Parameters | Orientation |
|---|---|---|---|---|
| 1 | PORT | P1 | Z = 50 Ohm | facing right |
| 2 | CAP | C1 | C = 130 pF | vertical |
| 3 | INDQ | L1 | L = 20 nH, Q = 50, FQ = 98 MHz, ALPH = 1 | vertical |
| 4 | INDQ | L2 | L = 390 nH, Q = 50, FQ = 98 MHz, ALPH = 1 | horizontal |
| 5 | CAP | C2 | C = 6.8 pF | horizontal |
| 6 | INDQ | L3 | L = 20 nH, Q = 50, FQ = 98 MHz, ALPH = 1 | vertical |
| 7 | CAP | C3 | C = 130 pF | vertical |
| 8 | PORT | P2 | Z = 50 Ohm | facing left |
| 9 | Ground (toolbar) | — | — | one under each of C1, L1, L3, C3 (4 in total; ports are grounded internally) |

**B2. Wire the nodes.**

| Node | Nodes to wire together |
|---|---|
| in | P1, C1 top, L1 top, L2 left |
| n2 | L2 right, C2 left |
| out | C2 right, L3 top, C3 top, P2 |
| ground | C1 bottom, L1 bottom, L3 bottom, C3 bottom, each to a Ground |

Check: no red unconnected-node marks should remain.

**B3. Simulate.**

1. Confirm the frequencies under **Options → Project Options → Frequencies**: 50 to 200 MHz in 0.25 MHz steps.
2. Right-click **Graphs → New Graph → Rectangular**, and name it `BPF`.
3. Right-click the graph → **Add Measurement** → Port Parameters → S. Choose data source `fm_bpf`, To Port 2, From Port 1, dB ticked. This gives `DB(|S(2,1)|)`. Repeat with To 1, From 1 for `DB(|S(1,1)|)`.
4. Press **Simulate → Analyze** (F8).
5. Right-click the trace → **Add Marker**, and place markers at 87.5, 98, 108 and 150 MHz.
6. Compare with the README table: about −1.1 dB for S21 and −23 dB for S11 at 98 MHz.

**B4. Tune and check yield.**

1. Click the **Tune Tool** on the toolbar, then click the L and C values of L2 and C2 (they turn blue).
2. Choose **Simulate → Tune**, move the sliders and watch the passband.
3. Optional yield check: give each part a 5 % tolerance (right-click a parameter → *Properties → Statistics*, Tolerance 5 %). Then run **Simulate → Yield Analysis** with the goal S21 > −2 dB from 87.5 to 108 MHz.

## C. Compare with the given Touchstone file

1. Right-click **Data Files → Import Data File** and select `fm_bpf_e24_q50.s2p`.
2. Add the measurement `DB(|S(2,1)|)` with data source `fm_bpf_e24_q50` to the same graph. The curves should overlap.
3. You can also place the data file as a subcircuit (**SUBCKT**) in any schematic.

## D. Antenna L-match

1. Make a new schematic called `ant_match`.
2. Set **PORT 1** to Z = 36.5 Ohm (a quarter-wave whip).
3. Place a series **IND** (36 nH), a shunt **CAP** (20 pF) and **PORT 2** (Z = 50 Ohm).
4. Wire the nodes:
   - P1 to the IND left node
   - the IND right node to the CAP top and P2
   - the CAP bottom to Ground
   
   See `fig_rf_chain.png`.
5. Add a **Smith Chart** graph with `S(1,1)` and a rectangular graph with `DB(|S(1,1)|)`. Expect a minimum near 98 MHz.
6. Optional: design the match with **Tools → iMatch** (Impedance Matching Wizard) and compare with the values above.

## E. LNA and cascade

1. If you have chosen a real LNA, import the vendor's `.s2p` as a data file and place it as a SUBCKT after the filter. Otherwise, search the Element Browser for a linear amplifier element with gain and noise-figure parameters, and set Gain = 15 dB and NF = 1 dB as the target specification.
2. Build the full schematic `rx_frontend` (`fig_rf_chain.png`).
   - Keep PORT 1 and PORT 2 in `ant_match` and `fm_bpf`. When a schematic is placed as a subcircuit, its ports become pins 1 and 2, and their impedance is ignored.
   - Press **Ctrl+K**, or use *Subcircuits* in the Elements tab, and place `ant_match`, then `fm_bpf`, then the LNA.
   - Place PORT 1 (Z = 36.5 Ohm) on the left and PORT 2 (Z = 50 Ohm) on the right.
   - Wire each block's pin 2 to the next block's pin 1.
3. Under **Options → Default Circuit Options**, turn on noise. Add the measurements `DB(|S(2,1)|)` and `NF()` (Noise → NF).
4. Optional: build the same chain in **VSS** (Visual System Simulator) and use the **RF Budget Analysis** measurements (cascaded gain and NF per stage). Compare with the Friis table in the README.

## F. Microstrip layout (optional)

1. Add an **MSUB** element with Er = 4.4, H = 1.6 mm, T = 0.035 mm, Rho = 1, Tand = 0.02.
2. Open **Windows → TXLine** (Microstrip tab). For 50 Ohm at 98 MHz it gives W ≈ 3.08 mm. Use **MLIN** sections of this width between the parts.
3. Open the layout view of the schematic. Create an **EM Structure** for the board traces, simulate with **AXIEM**, and place the EM result back in the schematic with the lumped parts. Compare it with the schematic-only result.

## What to put in your report

- the schematic screenshot and the S21/S11 graph with markers
- the overlay of your result with the given `.s2p` file
- the tuning or yield result
- the L-match Smith chart
- the cascade gain and NF
