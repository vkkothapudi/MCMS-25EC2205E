# Build the RDS-Wake model in Simulink, step by step

This guide builds `rdswake_sim.slx` by hand, from an empty model to a finished simulation. It is the same model that `build_rdswake_simulink.m` creates automatically, so if your hand-built model fails, compare it with the script's model. The diagram `fig_simulink_blocks.png` shows all 43 blocks (S1–S43) and every wire. Keep it open while you work.

Only base Simulink blocks are used, so no toolbox is needed.

**Basic actions in Simulink**

- **Find a block.** Click on an empty part of the canvas and type the block name (quick insert). You can also open the **Library Browser** and drag the block from the library given in the tables below.
- **Set parameters.** Double-click a block and type each value exactly as given below. Names such as `TS_MPX` come from `rdswake_params.m`.
- **Rename a block.** Double-click the name under the block. Use the names given here; the wiring table uses them.
- **Connect two blocks.** Drag from an output port (`>` on the right) to an input port (left).
- **Branch a line** (one output to several inputs): hold **Ctrl** and drag from an existing line, or right-click and drag from it.
- **Port numbers** count from 1, top to bottom.
- **Rotate or flip a block:** Ctrl+R or Ctrl+I.

---

## Step 1. Prepare the folder and parameters

1. Copy the whole `matlab/` folder of the kit to your PC and make it MATLAB's **Current Folder**.
2. In the Command Window, run `rdswake_params`. This creates the variables `TS_MPX`, `TS_RF`, `TS_RDS`, `FM_DEV`, `NOISE_VAR`, the filter coefficients `H_RDS`, `H_AUD`, `H_INT`, `H_XL`, and the settings `CNR_DB`, `PERIOD_S`, `WINDOW_S`, `TX_DISTRICT`, `MY_DISTRICT`, `ALERT_START` and `STOP_S`.

## Step 2. New model and model settings

1. Choose **Home → New → Blank Model**, then save it as `rdswake_sim.slx` in the same folder.
2. Open **Modeling → Model Settings → Solver** and set:
   - Stop time: `STOP_S`
   - Type: **Fixed-step**
   - Solver: **discrete (no continuous states)**
   - Fixed-step size: `auto`
   - Untick *Treat each discrete rate as a separate task*
3. Open **Modeling → Model Properties → Callbacks → InitFcn** and type `rdswake_params;`. The parameters are then refreshed before every run.

## Step 3. Transmitter blocks S1–S13 (Part 1, all at 228 kHz)

| No. | Name | Block (library) | Parameters |
|---|---|---|---|
| S1 | Clock 228k | Digital Clock (Sources) | Sample time `TS_MPX` |
| S2 | TX district | Constant (Sources) | Constant value `TX_DISTRICT` |
| S3 | Alert start | Constant (Sources) | Constant value `ALERT_START` |
| S4 | RDS encoder | MATLAB Function (User-Defined Functions) | See below |
| S5 | RDS shaping 2.4k | Discrete FIR Filter (Discrete) | Coefficients `H_RDS`, Sample time −1 |
| S6 | Subcarrier 57k | Sine Wave (Sources) | Sine type Time based, Amplitude 0.04, Bias 0, Frequency `2*pi*57000`, Phase 0, Sample time `TS_MPX` |
| S7 | RDS mixer | Product (Math Operations) | Number of inputs 2 |
| S8 | Pilot 19k | Sine Wave | Time based, Amplitude 0.09, Frequency `2*pi*19000`, Sample time `TS_MPX` |
| S9 | Programme audio | Random Number (Sources) | Mean 0, Variance 1, Seed 7, Sample time `TS_MPX` |
| S10 | Audio 15k | Discrete FIR Filter | Coefficients `H_AUD` |
| S11 | Audio level | Gain (Math Operations) | Gain `0.75/0.35` |
| S12 | Audio limiter | Saturation (Discontinuities) | Upper limit 0.75, Lower limit −0.75 |
| S13 | MPX sum | Sum (Math Operations) | List of signs `+++` |

**Code for the MATLAB Function block S4**

1. Double-click S4. The MATLAB Function editor opens with a template.
2. Select all the template text and delete it.
3. Open `simulink_blocks/rds_encoder_blk.m`, copy all of it, and paste it into the editor.
4. Press **Save** and close the editor.
5. The block now has three inputs (t, district, alert_start) and one output (s).

## Step 4. FM modulator and channel blocks S14–S22 (Part 2, 456 kHz)

| No. | Name | Block (library) | Parameters |
|---|---|---|---|
| S14 | To 456k | Rate Transition (Signal Attributes) | Output port sample time `TS_RF` |
| S15 | Interp filter | Discrete FIR Filter | Coefficients `H_INT` |
| S16 | FM integrator | Discrete-Time Integrator (Discrete) | Integrator method Forward Euler, Gain value `2*pi*FM_DEV`, Sample time `TS_RF` |
| S17 | cos | Trigonometric Function (Math Operations) | Function `cos` |
| S18 | sin | Trigonometric Function | Function `sin` |
| S19 | Noise I | Random Number | Mean 0, Variance `NOISE_VAR`, Seed 11, Sample time `TS_RF` |
| S20 | Noise Q | Random Number | Mean 0, Variance `NOISE_VAR`, Seed 12, Sample time `TS_RF` |
| S21 | Add noise I | Sum | List of signs `++` |
| S22 | Add noise Q | Sum | List of signs `++` |

S16, S17 and S18 together make the FM modulator. The integrator turns the MPX signal into phase. cos(phase) and sin(phase) are the I and Q of the FM carrier. S19 to S22 add Gaussian noise; its power `NOISE_VAR` is set by `CNR_DB`.

## Step 5. Receiver blocks S23–S37 (Part 3)

| No. | Name | Block (library) | Parameters |
|---|---|---|---|
| S23 | FM discriminator | MATLAB Function | Code `simulink_blocks/fm_discriminator_blk.m` (2 inputs, 1 output) |
| S24 | Decimation filter | Discrete FIR Filter | Coefficients `H_INT` |
| S25 | To 228k | Rate Transition | Output port sample time `TS_MPX` |
| S26 | LO cos 57k | Sine Wave | Time based, Amplitude 1, Frequency `2*pi*57000`, Phase `pi/2`, Sample time `TS_MPX` |
| S27 | LO -sin 57k | Sine Wave | Time based, Amplitude −1, Frequency `2*pi*57000`, Phase 0, Sample time `TS_MPX` |
| S28 | Mix I | Product | 2 inputs |
| S29 | Mix Q | Product | 2 inputs |
| S30 | RDS filter I | Discrete FIR Filter | Coefficients `H_XL` |
| S31 | RDS filter Q | Discrete FIR Filter | Coefficients `H_XL` |
| S32 | To 19k I | Rate Transition | Output port sample time `TS_RDS` |
| S33 | To 19k Q | Rate Transition | Output port sample time `TS_RDS` |
| S34 | Wake period | Constant | `PERIOD_S` |
| S35 | Listen window | Constant | `WINDOW_S` |
| S36 | My district | Constant | `MY_DISTRICT` |
| S37 | RDS-Wake receiver | MATLAB Function | Code `simulink_blocks/rdswake_rx_blk.m` |

Paste the code into S23 and S37 the same way as for S4.

S37 has 5 inputs:
1. zi
2. zq
3. period_s
4. window_s
5. my_district

and 5 outputs:
1. awake
2. alert
3. synced
4. i_c
5. q_c

## Step 6. Scopes, logging and display S38–S43 (Part 4)

| No. | Name | Block (library) | Parameters |
|---|---|---|---|
| S38 | Wake timeline | Scope (Sinks) | Number of input ports 3 (in the Scope window: File → Number of Input Ports → 3) |
| S39 | RDS constellation | XY Graph (Sinks) | X and Y limits −0.05 to 0.05 |
| S40 | Log awake | To Workspace (Sinks) | Variable name `rx_awake`, Save format Array, Limit data points to last `inf` |
| S41 | Log alert | To Workspace | Variable name `rx_alert`, Array, `inf` |
| S42 | Log MPX | To Workspace | Variable name `rx_mpx`, Array, Limit data points to last `65536` |
| S43 | Alert lamp | Display (Sinks) | — |

## Step 7. Connect the blocks (47 wires)

"S4 in 2" means input port 2 of block S4. Tick each row as you go.

**Transmitter**

| Wire | From (output) | To (input) |
|---|---|---|
| 1 | S1 Clock 228k, out 1 | S4 RDS encoder, in 1 |
| 2 | S2 TX district, out 1 | S4, in 2 |
| 3 | S3 Alert start, out 1 | S4, in 3 |
| 4 | S4, out 1 | S5 RDS shaping 2.4k, in 1 |
| 5 | S5, out 1 | S7 RDS mixer, in 1 |
| 6 | S6 Subcarrier 57k, out 1 | S7, in 2 |
| 7 | S9 Programme audio, out 1 | S10 Audio 15k, in 1 |
| 8 | S10, out 1 | S11 Audio level, in 1 |
| 9 | S11, out 1 | S12 Audio limiter, in 1 |
| 10 | S12, out 1 | S13 MPX sum, **in 1** |
| 11 | S8 Pilot 19k, out 1 | S13, **in 2** |
| 12 | S7 RDS mixer, out 1 | S13, **in 3** |

**FM modulator and channel**

| Wire | From (output) | To (input) |
|---|---|---|
| 13 | S13 MPX sum, out 1 | S14 To 456k, in 1 |
| 14 | S14, out 1 | S15 Interp filter, in 1 |
| 15 | S15, out 1 | S16 FM integrator, in 1 |
| 16 | S16, out 1 | S17 cos, in 1 |
| 17 | S16, out 1 (branch) | S18 sin, in 1 |
| 18 | S17 cos, out 1 | S21 Add noise I, in 1 |
| 19 | S19 Noise I, out 1 | S21, in 2 |
| 20 | S18 sin, out 1 | S22 Add noise Q, in 1 |
| 21 | S20 Noise Q, out 1 | S22, in 2 |

**Receiver**

| Wire | From (output) | To (input) |
|---|---|---|
| 22 | S21 Add noise I, out 1 | S23 FM discriminator, in 1 |
| 23 | S22 Add noise Q, out 1 | S23, in 2 |
| 24 | S23, out 1 | S24 Decimation filter, in 1 |
| 25 | S24, out 1 | S25 To 228k, in 1 |
| 26 | S25, out 1 | S28 Mix I, in 1 |
| 27 | S26 LO cos 57k, out 1 | S28, in 2 |
| 28 | S25, out 1 (branch) | S29 Mix Q, in 1 |
| 29 | S27 LO -sin 57k, out 1 | S29, in 2 |
| 30 | S28, out 1 | S30 RDS filter I, in 1 |
| 31 | S29, out 1 | S31 RDS filter Q, in 1 |
| 32 | S30, out 1 | S32 To 19k I, in 1 |
| 33 | S31, out 1 | S33 To 19k Q, in 1 |
| 34 | S32, out 1 | S37 RDS-Wake receiver, in 1 |
| 35 | S33, out 1 | S37, in 2 |
| 36 | S34 Wake period, out 1 | S37, in 3 |
| 37 | S35 Listen window, out 1 | S37, in 4 |
| 38 | S36 My district, out 1 | S37, in 5 |

**Scopes, logging and display**

| Wire | From (output) | To (input) |
|---|---|---|
| 39 | S37 out 1 (awake) | S38 Wake timeline, in 1 |
| 40 | S37 out 2 (alert) | S38, in 2 |
| 41 | S37 out 3 (synced) | S38, in 3 |
| 42 | S37 out 4 (i_c) | S39 RDS constellation, in 1 (X) |
| 43 | S37 out 5 (q_c) | S39, in 2 (Y) |
| 44 | S37 out 1 (branch) | S40 Log awake, in 1 |
| 45 | S37 out 2 (branch) | S41 Log alert, in 1 |
| 46 | S25 To 228k, out 1 (branch) | S42 Log MPX, in 1 |
| 47 | S37 out 2 (branch) | S43 Alert lamp, in 1 |

## Step 8. Check and run

1. Press **Ctrl+D** (Update Diagram). If Simulink reports an error, it highlights the block concerned.
   - "Undefined variable" means `rdswake_params` has not been run or InitFcn is empty.
   - "Sample time" errors usually mean one Rate Transition or Sine Wave has the wrong sample time.
2. Optional: **Debug → Information Overlays → Colors** shows each sample rate in a different colour. You should see three rates: the transmitter and the 57 kHz mixer at 228 kHz, the channel at 456 kHz, and the RDS-Wake receiver at 19 kHz.
3. Set **Simulation mode** to **Accelerator** (it is faster), then press **Run**. 16 s of signal takes a few minutes.
4. While it runs, open **Wake timeline**. Trace 1 pulses every 5 s. Trace 3 (sync) goes high during each wake. Trace 2 (alert) jumps to 1 shortly after 8 s (the default `ALERT_START`), at the next wake after the alert starts. The **Alert lamp** shows 1.
5. After the run, type in the Command Window:
   ```matlab
   r = rdswake_simulink_results(out)
   ```
   It prints the alert latency, standby duty cycle and average current, and plots the received MPX spectrum and the wake timeline.

## Step 9. Experiments

Change a setting in the Command Window, then press Run again:

```matlab
CNR_DB = 12;              % signal quality (RQ2)
PERIOD_S = 10; WINDOW_S = 0.3;   % duty cycle (RQ1)
MY_DISTRICT = hex2dec('0B01');   % other district: alert must be ignored (RQ3)
```

To run many cases quickly, use the MATLAB script `rdswake_matlab_sim.m`. It runs the same chain without Simulink.

## Common problems

| Problem | Fix |
|---|---|
| MATLAB Function block shows the wrong number of ports | The code was not saved. Open the block again, paste the code, and save. |
| "Persistent variable … must be initialized" | You pasted only part of the code. Paste the whole file. |
| Very slow run | Use Accelerator mode, close the scopes while running, or set `STOP_S = 12` with `ALERT_START = 6`. |
| No sync on the scope | Check the S26 and S27 LO frequencies (`2*pi*57000`) and the S32/S33 sample time (`TS_RDS`). |
