# RDS-Wake RF front end in Cadence AWR Microwave Office: step by step

The target result is `../results/fig_bpf_expected.png`. Your S21 and S11 should overlay it closely.

## A. New project and frequencies

1. Start Microwave Office. Choose **File → New Project**, then save it as `rdswake_rf.emp`.
2. Choose **Options → Project Options → Frequencies** and set Start = 50 MHz, Stop = 200 MHz, Step = 0.25 MHz. Press **Apply**.

## B. FM-band band-pass filter (lumped)

1. In the Project Browser, right-click **Circuit Schematics → New Schematic** and name it `fm_bpf`.
2. From the **Elements** browser (Lumped Element), place:
   - **CAP** C = 130 pF, from node *in* to ground (use the **GND** element)
   - **INDQ** L = 20 nH, Q = 50, FQ = 98 MHz, ALPH = 1, from *in* to ground (parallel with the capacitor)
   - **INDQ** L = 390 nH, Q = 50, FQ = 98 MHz, series, from *in* to *n2*
   - **CAP** C = 6.8 pF, series, from *n2* to *out*
   - **CAP** 130 pF and **INDQ** 20 nH (Q = 50) from *out* to ground
3. Place **PORT** elements at both ends (Ports → PORT, Z = 50 Ohm).
4. In the Project Browser, right-click **Graphs → New Graph** and choose *Rectangular*. Add the measurements (**Add Measurement → Port Parameters → S**) `DB(|S(2,1)|)` and `DB(|S(1,1)|)`, with data source `fm_bpf`.
5. Press **Simulate → Analyze** (F8). Add markers at 87.5, 98, 108 and 150 MHz. S21 at 98 MHz should be about −1.1 dB and S11 about −23 dB.
6. **Tuning.** Click the tune tool, select the L and C of the series resonator, then **Simulate → Tune**. Move the sliders and watch the passband. Write down how ±5 % tolerance moves the band edges.
7. Optional, Yield: give the parts a 5 % tolerance (right-click a parameter → *Properties → Statistics*) and run **Simulate → Yield Analysis** with goals S21 > −2 dB from 87.5 to 108 MHz.

## C. Compare with the given Touchstone file

1. Right-click **Data Files → Import Data File** and select `fm_bpf_e24_q50.s2p`.
2. Add the measurement `DB(|S(2,1)|)` with data source `fm_bpf_e24_q50` to the same graph. The curves should overlap.
3. You can also place the data file as a subcircuit (**SUBCKT**) in any schematic.

## D. Antenna L-match

1. Make a new schematic called `ant_match`.
2. Set **PORT 1** to Z = 36.5 Ohm (a quarter-wave whip).
3. Add a series **IND** 36 nH, then a shunt **CAP** 20 pF to ground, then **PORT 2** with Z = 50 Ohm.
4. Add a **Smith Chart** graph with `S(1,1)` and a rectangular graph with `DB(|S(1,1)|)`. Expect a minimum near 98 MHz.
5. Optional: design the match with **Tools → iMatch** (Impedance Matching Wizard) and compare with the values above.

## E. LNA and cascade

1. If you have chosen a real LNA, import the vendor's `.s2p` as a data file and place it as a SUBCKT after the filter. Otherwise, search the Element Browser for a linear amplifier element with gain and noise-figure parameters, and set Gain = 15 dB and NF = 1 dB as the target specification.
2. Build the full schematic `rx_frontend`: PORT (36.5 Ohm) → `ant_match` → `fm_bpf` → LNA → PORT (50 Ohm). Place the first two as SUBCKTs.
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
