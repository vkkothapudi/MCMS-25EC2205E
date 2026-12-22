# RDS-Wake RF front end in Keysight ADS: step by step

The target result is `../results/fig_bpf_expected.png`. Your S21 and S11 should overlay it closely.

## A. Create the workspace

1. Start ADS. Choose **File → New → Workspace**, name it `rdswake_rf_wrk`, and accept the default libraries.
2. Choose **File → New → Schematic** and name the cell `fm_bpf`.

## B. FM-band band-pass filter (lumped)

1. From the **Lumped-Components** palette, place:
   - **C1** = 130 pF, from node *in* to ground
   - **L1**: use **INDQ** (inductor with Q) with L = 20 nH, Q = 50, F = 98 MHz, Mode = proportional to freq. Connect it from *in* to ground, in parallel with C1.
   - **L2** = INDQ, 390 nH (Q = 50, F = 98 MHz), series, from *in* to node *n2*
   - **C2** = 6.8 pF, series, from *n2* to *out*
   - **C3** = 130 pF and **L3** = INDQ 20 nH (Q = 50), both from *out* to ground
2. From the **Simulation-S_Param** palette, place:
   - **Term** at *in*: Num = 1, Z = 50 Ohm
   - **Term** at *out*: Num = 2, Z = 50 Ohm
   - **S-PARAMETERS** controller: Start = 50 MHz, Stop = 200 MHz, Step = 0.25 MHz. Tick *Calculate Noise* if you want NF.
3. Press **Simulate** (F7). In the Data Display window, add a rectangular plot of `dB(S(2,1))` and `dB(S(1,1))`.
4. Place markers at 87.5, 98, 108 and 150 MHz. Compare with the table in the README: S21 at 98 MHz should be about −1.1 dB and S11 about −23 dB.
5. **Tuning.** Choose **Simulate → Tuning**, select L2 and C2, and watch the passband move. Note in your report how ±5 % part tolerance shifts the band edges.

The circuit is also given as a netlist in `fm_bpf_ads.net`. Use it to check node connections. It uses fixed series resistances for the inductor loss instead of INDQ.

## C. Compare with the given Touchstone file

1. Place **Data Items → S2P** (the SnP block) and set File = `fm_bpf_e24_q50.s2p`, which you copy into the workspace `data` folder.
2. Give it its own pair of Terms (Num 3 and 4) and plot `dB(S(4,3))` together with your `dB(S(2,1))`. The two curves should lie on top of each other.

## D. Antenna L-match

1. Make a new schematic called `ant_match`.
2. Set the source port **Term 1** to Z = 36.5 Ohm (a quarter-wave whip).
3. Add a series **L = 36 nH** towards the receiver, then a shunt **C = 20 pF** to ground at the 50 Ohm side, then **Term 2** with Z = 50 Ohm.
4. Simulate from 80 to 120 MHz and plot `dB(S(1,1))` and the Smith chart of `S(1,1)`. Expect a return-loss minimum near 98 MHz.
5. Optional: use the **Smith Chart Utility** (Tools → Smith Chart) to design the match yourself, and compare with the values above.

## E. LNA and cascade

1. If you choose a real LNA, download its S-parameter file from the vendor and place it as an **S2P** block after the filter. Otherwise use **System-Amps & Mixers → Amplifier2** with S21 = dbpolar(15,0) and NF = 1 dB as the target specification.
2. Make the cascade: Term (36.5 Ohm) → L-match → band-pass filter → LNA → Term (50 Ohm).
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
