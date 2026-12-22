# RDS-Wake RF front end in Keysight ADS: step by step

The target result is `../results/fig_bpf_expected.png`. Your S21 and S11 should overlay it closely.

## A. Create the workspace

1. Start ADS. Choose **File → New → Workspace**, name it `rdswake_rf_wrk`, and accept the default libraries.
2. Choose **File → New → Schematic** and name the cell `fm_bpf`.

## B. FM-band band-pass filter: place, wire, simulate

The schematic you are building is in `fig_rf_bpf_schematic.png`.

**Basic actions in the ADS Schematic window**

- **Place a part.** Pick the palette from the drop-down list at the top left (for example *Lumped-Components*). Click the part icon, then click on the canvas. You can also type the part name (for example `INDQ`) in the component search box and press Enter.
- **Rotate before placing:** press **Ctrl+R**. Press **Esc** to stop placing.
- **Ground:** use the **GROUND** icon on the toolbar.
- **Wire:** click the **Insert Wire** icon on the toolbar. Click a pin, then click the next pin. Each red pin dot turns blue when it is connected.
- **Edit values:** double-click a part, or click a value on the canvas and type over it.
- **Name a node** (to check connections later): use **Insert → Wire/Pin Label** and click a wire.

**B1. Place the parts.** Place them left to right, as in the figure:

| Step | Part (palette) | Name | Value | Orientation |
|---|---|---|---|---|
| 1 | Term (Simulation-S_Param) | Term1 | Num = 1, Z = 50 Ohm | vertical, minus pin to ground |
| 2 | C (Lumped-Components) | C1 | C = 130 pF | vertical (Ctrl+R) |
| 3 | INDQ (Lumped-Components) | L1 | L = 20 nH, Q = 50, F = 98 MHz, Mode = proportional to freq | vertical |
| 4 | INDQ | L2 | L = 390 nH, Q = 50, F = 98 MHz | horizontal |
| 5 | C | C2 | C = 6.8 pF | horizontal |
| 6 | INDQ | L3 | L = 20 nH, Q = 50, F = 98 MHz | vertical |
| 7 | C | C3 | C = 130 pF | vertical |
| 8 | Term | Term2 | Num = 2, Z = 50 Ohm | vertical, minus pin to ground |
| 9 | GROUND (toolbar) | — | — | one under each of C1, L1, L3, C3, Term1 and Term2 (6 in total) |
| 10 | S-PARAMETERS (Simulation-S_Param) | SP1 | Start = 50 MHz, Stop = 200 MHz, Step = 0.25 MHz | anywhere |

**B2. Wire the nodes.** Every pin listed in a row must be wired together.

| Node | Pins to wire together |
|---|---|
| in | Term1 (+), C1 top, L1 top, L2 left |
| n2 | L2 right, C2 left |
| out | C2 right, L3 top, C3 top, Term2 (+) |
| ground | Term1 (−), C1 bottom, L1 bottom, L3 bottom, C3 bottom, Term2 (−), each to its own GROUND |

Check: no red pin dots should remain. Label the wires `in`, `n2` and `out` (Wire/Pin Label) so you can find them later.

**B3. Simulate.**

1. Press **Simulate → Simulate** (F7). The Data Display window opens.
2. Click the **Rectangular Plot** icon, place it, and add `dB(S(2,1))` and `dB(S(1,1))` (choose *dB* when asked).
3. Use **Marker → New** and place markers at 87.5, 98, 108 and 150 MHz.
4. Compare with the README table: about −1.1 dB for S21 and −23 dB for S11 at 98 MHz, and −27.8 dB for S21 at 150 MHz.
5. Save the data display.

**B4. Tune and check tolerance.**

1. Choose **Simulate → Tuning**, then click the values of L2 and C2 on the schematic to add them.
2. Move the sliders and watch the band shift.
3. Try ±5 % on all parts and note how far the band edges move.

## C. Compare with the given Touchstone file

1. Place **Data Items → S2P** (the SnP block) and set File = `fm_bpf_e24_q50.s2p`, which you copy into the workspace `data` folder.
2. Give it its own pair of Terms (Num 3 and 4) and plot `dB(S(4,3))` together with your `dB(S(2,1))`. The two curves should lie on top of each other.

## D. Antenna L-match

1. Make a new schematic called `ant_match`.
2. Set the source port **Term 1** to Z = 36.5 Ohm (a quarter-wave whip).
3. Place **L** (36 nH, horizontal) and **C** (20 pF, vertical) and **Term 2** (Z = 50 Ohm).
4. Wire the nodes:
   - Term 1 (+) to the L left pin
   - the L right pin to the C top pin and Term 2 (+) (this is the 50 Ohm side)
   - the C bottom pin, Term 1 (−) and Term 2 (−) to GROUND
   
   See `fig_rf_chain.png`.
5. Simulate from 80 to 120 MHz and plot `dB(S(1,1))` and the Smith chart of `S(1,1)`. Expect a return-loss minimum near 98 MHz.
6. Optional: use the **Smith Chart Utility** (Tools → Smith Chart) to design the match yourself, and compare with the values above.

## E. LNA and cascade

1. If you choose a real LNA, download its S-parameter file from the vendor and place it as an **S2P** block after the filter. Otherwise use **System-Amps & Mixers → Amplifier2** with S21 = dbpolar(15,0) and NF = 1 dB as the target specification.
2. Make the cascade (`fig_rf_chain.png`).
   - Turn `ant_match` and `fm_bpf` into blocks:
     - Save a copy of each, then replace Term1 and Term2 with pins (toolbar **Insert Pin**): pin 1 at the input, pin 2 at the output.
     - Remove the S-PARAMETERS controller from these copies.
     - Choose **View → Create/Edit Schematic Symbol** and save.
   - Make a new schematic `rx_frontend` and place, from left to right: Term1 (36.5 Ohm), `ant_match`, `fm_bpf`, the LNA, Term2 (50 Ohm).
   - Wire each block's output pin to the next block's input pin, and ground the Term minus pins.
3. Simulate S-parameters with noise. Plot `dB(S(2,1))` and `NF(2)` against frequency.
4. Optional: use the **Budget** tab of the S-parameter controller (*Budget* analysis) to get the stage-by-stage gain and NF. Compare it with the Friis table in the README.

## F. Microstrip layout (optional)

1. Place an **MSub** with H = 1.6 mm, Er = 4.4, TanD = 0.02, T = 35 um.
2. Open **Tools → LineCalc**. For Z0 = 50 Ohm at 98 MHz it gives W ≈ 3.08 mm. Use MLIN sections of this width between the parts and the SMA connectors.
3. Choose **Layout → Generate/Update Layout**, then run **EM → Momentum** (RF mode) on the layout with the lumped parts as ports or components. Compare the EM result with the schematic result.

## What to put in your report

- the schematic screenshot and the S21/S11 plot with markers
- the overlay of your result with the given `.s2p` file
- the effect of ±5 % tolerance
- the L-match Smith chart
- the cascade gain and NF table
