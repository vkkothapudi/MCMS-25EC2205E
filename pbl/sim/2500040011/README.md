# Project 1 · RDS-Wake: disaster-alert FM receiver, simulation kit

**Course:** 25EC2205E Modern Communication Systems · KL University
**Project:** RDS-Wake, a receiver that sleeps most of the time and wakes when an FM station sends an RDS emergency alert for its district.

You can finish this project without buying any parts. The whole system is modelled in software:

| Part of the system | Tool | Folder |
|---|---|---|
| Alert transmitter, FM channel, receiver, wake-up logic | GNU Radio Companion 3.10 | `gnuradio/` |
| The same chain without GNU Radio (any PC with Python) | Python 3 + NumPy + SciPy | `python/` |
| The same chain as a MATLAB script and a Simulink model | MATLAB / Simulink (or GNU Octave for the script) | `matlab/` |
| Antenna match, FM-band filter, LNA, noise budget | Keysight ADS **or** Cadence AWR Microwave Office | `rf/` |
| Expected plots and numbers to compare against | — | `results/` |

Work in this order: **1 → 2 → 3 → 4**.

**Build it yourself.** Each tool has a step-by-step guide that takes you from an empty canvas to a finished simulation: placing every block, setting every parameter, making every wire, and running.

| Tool | Guide | Diagram of the connections |
|---|---|---|
| GNU Radio Companion (22 blocks, 22 wires) | `gnuradio/BUILD_GUIDE_GRC.md` | `gnuradio/fig_grc_blocks.png` |
| Simulink (43 blocks, 47 wires) | `matlab/BUILD_GUIDE_SIMULINK.md` | `matlab/fig_simulink_blocks.png` |
| Keysight ADS | `rf/guide_ads.md` | `rf/fig_rf_bpf_schematic.png`, `rf/fig_rf_chain.png` |
| Cadence AWR Microwave Office | `rf/guide_awr.md` | same as ADS |

The ready-made `.grc` files and the Simulink builder script give the same result, so use them to check your own build. Steps 1 and 2 give your main results, step 3 gives the RF hardware design, and step 4 is your presentation.

---

## 0. What the system does

An FM station sends its normal programme plus RDS data at 1187.5 bit/s on a 57 kHz subcarrier. When a disaster alert is issued, the station starts sending **alert groups** (group type 9A) carrying a 16-bit **district code**.

Your receiver:

1. sleeps, and wakes for a short **listen window** $T_w$ once every **wake period** $T_p$;
2. on each wake, finds the RDS bit timing and block sync (checks the 10-bit checkword of every 26-bit block);
3. if RDS is found, stays awake for 6 more groups to look for an alert;
4. if an alert for **its own district** (or for all districts, code `0xFFFF`) arrives, it latches on and sounds the siren. Alerts for other districts are ignored.

The standby duty cycle $D$ and the average current are

$$
D = \frac{\text{time awake}}{\text{total time}}, \qquad
I_{avg} = D\, I_{on} + (1 - D)\, I_{sleep}
$$

The kit uses $I_{on} = 20$ mA and $I_{sleep} = 10\ \mu$A as placeholders. **Replace them with the values from the datasheet of the FM receiver IC you choose** (for example, an RDS-capable FM tuner IC) and say so in your report.

Signal quality is set by the carrier-to-noise ratio measured in a 200 kHz channel:

$$
\mathrm{CNR} = 10 \log_{10}\!\left(\frac{P_{carrier}}{N_0 \cdot 200\ \text{kHz}}\right)\ \text{dB}
$$

### Research questions

- **RQ1.** How do the wake period and listen window trade standby current against alert latency?
- **RQ2.** Below what CNR does the receiver start missing alerts?
- **RQ3.** Does the district filter reject alerts meant for other districts every time?
- **RQ4.** What antenna, filter and LNA give enough CNR at the expected signal level (link to the RF design)?

---

## 1. GNU Radio Companion (main simulation)

**You need:** Ubuntu 22.04/24.04 (or WSL2 on Windows) with GNU Radio 3.10: `sudo apt install gnuradio`. No extra blocks are needed; the RDS encoder and the RDS-Wake receiver are embedded Python blocks inside the `.grc` files.

### 1a. Live demo: `gnuradio/rdswake_demo.grc`

1. Open it: `gnuradio-companion rdswake_demo.grc`.
2. Press **Execute** (F6). A window opens with sliders and plots.
3. What you see:
   - **Received MPX spectrum.** The audio up to 15 kHz, the pilot at 19 kHz, and the RDS hump at 57 kHz.
   - **RDS constellation.** Points spread along the real axis (BPSK).
   - **Wake timeline.** Short pulses each time the receiver wakes. It latches high after the alert.
   - **Message Debug pane.** Events such as `5.06 s sync` and `10.95 s ALERT district=0x0A07 id=0x0001`.
4. Things to try:
   - Lower the **CNR** slider until sync is lost.
   - Change **Receiver district** to `Krishna 0x0B01`. The alert must now be ignored (RQ3).
   - Move the **Wake period** and **Listen window** sliders and watch the pulses change.

The station starts the alert at 10 s. To change that, edit the `alert_start` variable.

**Flowgraph, left to right:**
- RDS alert encoder → 2.4 kHz low-pass → × 57 kHz sine (level 0.04)
- \+ 19 kHz pilot (0.09) + band-limited noise as programme audio
- → interpolate × 2 → FM modulator (75 kHz deviation) → channel model (noise from the CNR slider)
- → quadrature demodulator → decimate ÷ 2 → frequency-translating FIR (57 kHz, 2.6 kHz low-pass, ÷ 12, giving 19 kHz with 16 samples per RDS bit)
- → RDS-Wake receiver.

Open the two embedded Python blocks (double-click → **Open in Editor**) to read the encoder and receiver code. The receiver comments explain each step.

### 1b. Batch runs and sweeps: `gnuradio/rdswake_batch.grc` + `rdswake_sweep.py`

1. Open `rdswake_batch.grc` and press **Generate** (F5). This writes `rdswake_batch.py`. You can also run `grcc rdswake_batch.grc -o .`.
2. One run from the terminal:
   ```
   python3 rdswake_batch.py --cnr-db 15 --period-s 10 --window-s 0.5 --alert-start 20 --duration 60
   ```
   It prints events and a summary line, and appends the result to `rdswake_results.csv`.
3. Full sweep for RQ1 and RQ2:
   ```
   python3 rdswake_sweep.py --quick     # about 3 minutes
   python3 rdswake_sweep.py             # full sweep, about 15 minutes; use this for the report
   ```
   It writes `sweep_results.csv`, `sweep_summary.csv`, `fig_rq1_current_latency.png` and `fig_rq2_miss_vs_cnr.png`. For the plots, install matplotlib: `pip install matplotlib`.

`make_grc.py` regenerates both `.grc` files from the Python code. You only need it if you change the code in `rdswake_dsp.py` and want the change in the flowgraphs.

## 2. MATLAB and Simulink

### 2a. MATLAB script (also runs in free GNU Octave)

1. Open MATLAB in the `matlab/` folder.
2. Run `rdswake_matlab_sim`. It has four parts:
   - **A.** One run with three plots: spectrum, constellation and wake timeline.
   - **B.** District-filter check (RQ3).
   - **C.** RQ1 sweep.
   - **D.** RQ2 sweep.

   Raise `trials` for smoother curves.
3. `rdswake_run(cfg)` is the full chain as one function. Use it in your own experiments, for example:
   ```matlab
   r = rdswake_run(struct('cnr_db', 12, 'period_s', 10, 'window_s', 0.3));
   ```
   No toolbox is needed.

### 2b. Simulink model (built by a script)

1. In the `matlab/` folder, run `build_rdswake_simulink`. It builds and saves `rdswake_sim.slx` from base Simulink blocks:
   - Digital Clock, Constant, Sine Wave, Random Number, Discrete FIR Filter, Product, Sum, Gain, Saturation, Rate Transition, Discrete-Time Integrator, Trigonometric Function, Scope, XY Graph, To Workspace
   - three MATLAB Function blocks: RDS encoder, FM discriminator, RDS-Wake receiver.
2. Change settings in the Command Window before pressing Run, for example `CNR_DB = 12; PERIOD_S = 10;`. All settings and their defaults are in `rdswake_params.m`.
3. Press **Run**. The *Wake timeline* scope shows awake, alert and sync. Afterwards, run
   ```matlab
   rdswake_simulink_results(out)
   ```
   (`out` is the simulation output) to get latency, duty cycle, current and the MPX spectrum.
4. The model runs at 456 kHz, so 16 s of signal takes a few minutes. Set **Simulation → Mode → Accelerator** to make it faster.

> **Note.** The MATLAB Function block code (`simulink_blocks/`) has been tested sample by sample in Octave against the script. The `.slx` builder itself could not be run here because Simulink was not available. If a block name or parameter differs in your MATLAB release, the error message names the block. Fix that one line, or wire the block by hand following the layout in the builder's header comment.

## 3. RF front end in Keysight ADS or Cadence AWR Microwave Office

The receive chain is: antenna → L-match → FM band-pass filter → LNA → FM tuner IC.

### 3a. FM-band band-pass filter (simulate this first)

The filter is a 3rd-order Chebyshev band-pass, 0.1 dB ripple, 50 Ω, designed for 86–110 MHz to leave margin around 87.5–108 MHz. Prototype values are $g_1 = g_3 = 1.0316$ and $g_2 = 1.1474$. The centre frequency and fractional bandwidth are

$$
f_0 = \sqrt{f_1 f_2} = 97.26\ \text{MHz}, \qquad \Delta = \frac{f_2 - f_1}{f_0} = 0.247
$$

Shunt parallel resonators (positions 1 and 3) and series resonator (position 2):

$$
C_{1,3} = \frac{g_{1,3}}{Z_0\,\omega_0\,\Delta}, \quad
L_{1,3} = \frac{Z_0\,\Delta}{g_{1,3}\,\omega_0}, \quad
L_2 = \frac{g_2\,Z_0}{\omega_0\,\Delta}, \quad
C_2 = \frac{\Delta}{g_2\,Z_0\,\omega_0}
$$

| Part | Calculated | Standard (E24) value |
|---|---|---|
| C1, C3 (shunt) | 136.8 pF | **130 pF** |
| L1, L3 (shunt) | 19.6 nH | **20 nH** |
| L2 (series) | 380.5 nH | **390 nH** |
| C2 (series) | 7.04 pF | **6.8 pF** |

Expected result with E24 parts and inductor Q = 50 (`results/fig_bpf_expected.png`):

| Frequency | S21 | S11 |
|---|---|---|
| 76 MHz | −14.1 dB | −0.8 dB |
| 87.5 MHz | −1.5 dB | −21.7 dB |
| 98 MHz | −1.1 dB | −23.4 dB |
| 108 MHz | −1.3 dB | −26.0 dB |
| 150 MHz | −27.8 dB | −0.1 dB |

These values were checked two ways: an ABCD-matrix calculation (`rf_frontend.py`) and an ngspice AC simulation (`fm_bpf.cir`).

Step-by-step guides:
- **Keysight ADS:** `rf/guide_ads.md` (reference netlist `fm_bpf_ads.net`)
- **Cadence AWR Microwave Office:** `rf/guide_awr.md`

Both guides cover schematic entry, S-parameter simulation, tuning, the 50 Ω microstrip on FR4 (about 3.08 mm wide for 1.6 mm board, $\varepsilon_r = 4.4$), and an optional EM simulation of the layout.

### 3b. Antenna L-match

A resonant quarter-wave whip (about 75 cm at 100 MHz, roughly the length of an earphone cable) has $R_{ant} \approx 36.5\ \Omega$. To match it to 50 Ω at 98 MHz:

$$
Q = \sqrt{\frac{50}{R_{ant}} - 1} = 0.61, \qquad X_s = Q\,R_{ant}, \qquad X_p = \frac{50}{Q}
$$

This gives a **series L of 36 nH** (antenna side) and a **shunt C of 20 pF** (50 Ω side). Use 36 nH and 20 pF (E24).

### 3c. Noise budget (Friis)

$$
F_{total} = F_1 + \frac{F_2 - 1}{G_1} + \frac{F_3 - 1}{G_1 G_2} + \dots, \qquad
P_{min} = -174\ \text{dBm/Hz} + 10\log_{10}(200\ \text{kHz}) + NF + \mathrm{CNR}_{min}
$$

| Stage | Gain | NF | Cumulative gain | Cumulative NF |
|---|---|---|---|---|
| Antenna match | −0.5 dB | 0.5 dB | −0.5 dB | 0.5 dB |
| FM band-pass filter | −1.1 dB | 1.1 dB | −1.6 dB | 1.6 dB |
| LNA (target) | 15 dB | 1.0 dB | 13.4 dB | 2.6 dB |
| FM tuner IC (assumed) | 20 dB | 8.0 dB | 33.4 dB | **3.2 dB** |

The noise floor in 200 kHz is −117.8 dBm. If your GNU Radio results (RQ2) show the receiver needs CNR ≈ 13 dB, the required signal is about −105 dBm (about 2 dBµV at 50 Ω).

Replace the LNA and tuner numbers with your chosen parts. In ADS or AWR, load the vendor's `.s2p` file for the LNA (both tools accept Touchstone files) and show the cascade.

---

## 4. Expected results (from this kit)

These are reference values. Your own runs should come out close to them.

**One run** (CNR 20 dB, period 5 s, window 0.5 s, alert starts at 8 s): sync at each wake, ALERT at 10.25 s.
- Latency 2.25 s in GNU Radio, Python and MATLAB alike.
- Standby duty 0.12–0.14, so average current 2.3–2.8 mA. The small spread comes from the random noise and audio.

**RQ1** (CNR 20 dB, 3 trials per point, `results/fig_rq1_current_latency.png`):

| Wake period | Window | Mean latency | Average current |
|---|---|---|---|
| 2 s | 0.5 s | 0.5 s | 6.7 mA |
| 5 s | 0.5 s | 2.0 s | 3.2 mA |
| 10 s | 0.5 s | 4.4 s | 1.6 mA |
| 20 s | 0.5 s | 12.9 s | 0.9 mA |

Notice that windows of 0.3 s and 0.5 s give almost the same current. Once sync is found, the receiver stays awake about 6 more groups (0.5 s), and this dominates. Reducing that extension is a good improvement to propose.

**RQ2** (period 10 s, window 0.5 s): no missed alerts at CNR ≥ 13 dB; most alerts missed at 10 dB (FM threshold region). Run the full sweep for a smooth curve.

**RQ3:** a receiver set to district `0x0B01` never latches on an alert for `0x0A07`.

## 5. Presentation checklist

1. Problem and idea: why a sleeping receiver needs a wake-up that costs very little power.
2. RDS basics: 57 kHz subcarrier, 1187.5 bit/s, 26-bit blocks with checkword and offset words, group 9A as the alert.
3. Block diagram of your GNU Radio flowgraph and of the Simulink model, with screenshots.
4. Live demo: GRC window showing sync, then ALERT. Change the district to show rejection.
5. RQ1 plot: current against latency. Choose and justify your design point.
6. RQ2 plot: missed alerts against CNR. State your required CNR.
7. RF front end: filter schematic, S21/S11 plot from ADS or AWR, L-match, Friis table, and the required signal level.
8. Battery life with your chosen IC's datasheet currents. For example, with a 2000 mAh cell:

$$
\text{Battery life} = \frac{\text{capacity (mAh)}}{I_{avg}\ (\text{mA})}\ \text{hours}
$$

9. Limits of the simulation and what you would test first in hardware.

## Files

```
gnuradio/   BUILD_GUIDE_GRC.md  fig_grc_blocks.png  python_blocks/{B1_rds_alert_encoder, B16_rdswake_receiver}.py
            rdswake_demo.grc  rdswake_batch.grc  rdswake_sweep.py  make_grc.py  rdswake_dsp.py
python/     rdswake_dsp.py  rdswake_chain.py      (python3 rdswake_chain.py --cnr 15 --period 5 --window 0.3)
matlab/     BUILD_GUIDE_SIMULINK.md  fig_simulink_blocks.png
            rdswake_matlab_sim.m  rdswake_run.m  build_rdswake_simulink.m  rdswake_params.m
            rdswake_simulink_results.m  simulink_blocks/{rds_encoder_blk, fm_discriminator_blk, rdswake_rx_blk}.m
rf/         guide_ads.md  guide_awr.md  fig_rf_bpf_schematic.png  fig_rf_chain.png  rf_frontend.py  fm_bpf.cir  fm_bpf_ads.net  fm_bpf_e24_q50.s2p
results/    figures and sweep_summary.csv from this kit
```
