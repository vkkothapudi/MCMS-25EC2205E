# Build the RDS-Wake flowgraph in GNU Radio Companion, step by step

This guide builds `rdswake_demo.grc` by hand, from an empty canvas to a running simulation. The diagram `fig_grc_blocks.png` shows all 22 blocks (B1–B22) and every wire. Keep it open while you work.

**Basic actions in GRC 3.10**

- **Find a block.** Press **Ctrl+F** in the block library on the right and type the block name. Drag the block onto the canvas.
- **Set parameters.** Double-click a block and type each value exactly as given below. Names such as `samp_mpx` are variables you create in Step 2. A value shown in red means it is not valid yet, usually because a variable is missing.
- **Connect two blocks.** Click an **output port** (right side of a block), then click an **input port** (left side of the next block).
- **Port colours tell the data type.** Orange is float, blue is complex, grey is a message. Two ports can only be wired if their colours match.
- **Rotate a block:** select it and press **Ctrl+←** or **Ctrl+→**. **Delete a wire:** click it and press **Delete**.

---

## Step 1. New flowgraph and Options block

1. Start GRC with `gnuradio-companion`, then choose **File → New → QT GUI**.
2. Double-click the **Options** block at the top left and set:

| Parameter | Value |
|---|---|
| Id | `rdswake_demo` |
| Title | `RDS-Wake: disaster-alert FM receiver` |
| Generate Options | QT GUI |
| Run Options | Prompt for Exit |

3. Save with **File → Save As** → `rdswake_demo.grc`.

## Step 2. Variables and the Import block (no wires)

The new flowgraph already has a **Variable** block called `samp_rate`. Change its Id to `samp_mpx`. Then add four more **Variable** blocks and one **Import** block:

| Block | Id | Value |
|---|---|---|
| Variable | `samp_mpx` | `228000` |
| Variable | `samp_rf` | `456000` |
| Variable | `deviation` | `75000` |
| Variable | `tx_district` | `0x0A07` |
| Variable | `alert_start` | `10` |
| Import | — | Import: `import math` |

## Step 3. Controls (sliders and chooser, no wires)

| Block | Id | Parameters |
|---|---|---|
| QT GUI Range | `cnr_db` | Label `Channel CNR in 200 kHz (dB)`, Type float, Default Value 20, Start 0, Stop 40, Step 0.5, Widget Counter + Slider, GUI Hint `0,0,1,2` |
| QT GUI Range | `period_s` | Label `Wake period (s)`, Default 5, Start 1, Stop 60, Step 0.5, GUI Hint `1,0,1,1` |
| QT GUI Range | `window_s` | Label `Listen window (s)`, Default 0.5, Start 0.1, Stop 5, Step 0.05, GUI Hint `1,1,1,1` |
| QT GUI Chooser | `my_district` | Label `Receiver district`, Type Integer, Num Options 2, Default `0x0A07`; Option 0 `0x0A07`, Label 0 `Guntur 0x0A07 (alerted)`; Option 1 `0x0B01`, Label 1 `Krishna 0x0B01 (not alerted)`; Widget Combo Box, GUI Hint `2,0,1,2` |

## Step 4. Transmitter blocks (Part 1 of the diagram)

**B1, the RDS alert encoder, is a Python Block.**

1. Place a **Python Block** (library: Core → Misc). Double-click it and press **Open in Editor**.
2. Delete all the template code. Paste the whole file `python_blocks/B1_rds_alert_encoder.py` in its place, then save and close the editor.
3. The block is renamed **RDS alert encoder** and shows one orange output.
4. Set its parameters: samp_rate `samp_mpx`, district `tx_district`, alert_id `1`, alert_start_s `alert_start`, alert_every `4`.

If the editor does not open, set one under **File → Preferences → Editor** (for example `gedit`), or paste the code straight into the **Code** box of the block.

| No. | Block (search name) | Parameters |
|---|---|---|
| B2 | Low Pass Filter | FIR Type Float→Float (Real Taps), Decimation 1, Gain 1, Sample Rate `samp_mpx`, Cutoff Freq 2400, Transition Width 600, Window Hamming, Beta 6.76 |
| B3 | Signal Source | Output Type Float, Sample Rate `samp_mpx`, Waveform Sine, Frequency 57000, Amplitude 0.04, Offset 0, Initial Phase 0 |
| B4 | Multiply | IO Type Float, Num Inputs 2 |
| B5 | Noise Source | Output Type Float, Noise Type Gaussian, Amplitude 1, Seed 0 |
| B6 | Low Pass Filter | Float→Float, Decimation 1, **Gain 0.7**, Sample Rate `samp_mpx`, Cutoff Freq 15000, Transition Width 2000, Window Hamming |
| B7 | Signal Source | Output Type Float, Sample Rate `samp_mpx`, Sine, Frequency 19000, Amplitude 0.09 |
| B8 | Add | IO Type Float, Num Inputs 3 |

## Step 5. FM modulator and channel blocks (Part 2)

| No. | Block | Parameters |
|---|---|---|
| B9 | Rational Resampler | Type Float→Float (Real Taps), Interpolation 2, Decimation 1, Taps empty, Fractional BW 0 |
| B10 | Frequency Mod | Sensitivity `2*math.pi*deviation/samp_rf` |
| B11 | Channel Model | Noise Voltage `math.sqrt(10**(-cnr_db/10.0)*samp_rf/200e3)`, Frequency Offset 0, Epsilon 1.0, Taps `[1.0]`, Seed 0 |
| B12 | Throttle | Type Complex, Sample Rate `samp_rf` |

The Noise Voltage expression sets the noise so that the carrier-to-noise ratio in a 200 kHz channel equals the `cnr_db` slider.

## Step 6. Receiver blocks (Part 3)

| No. | Block | Parameters |
|---|---|---|
| B13 | Quadrature Demod | Gain `samp_rf/(2*math.pi*deviation)` |
| B14 | Rational Resampler | Float→Float, Interpolation 1, **Decimation 2** |
| B15 | Frequency Xlating FIR Filter | Type Float→Complex (Complex Taps), Decimation 12, Taps `firdes.low_pass(1.0, samp_mpx, 2600, 1000)`, Center Frequency 57000, Sample Rate `samp_mpx` |

**B16, the RDS-Wake receiver, is a Python Block.**

1. Place another **Python Block**, open it in the editor, replace the code with `python_blocks/B16_rdswake_receiver.py`, and save.
2. The block shows one blue input, three outputs (blue, orange, orange) and a grey message port called **events**.
3. Set its parameters: period_s `period_s`, window_s `window_s`, my_district `my_district`, alert_start_s `alert_start`, csv_path `''` (two single quotes).

Its outputs:
- output 0: phase-corrected RDS baseband (complex)
- output 1: awake flag (0 or 1)
- output 2: alert flag (0 or 1)

## Step 7. Display blocks (Part 4)

| No. | Block | Parameters |
|---|---|---|
| B17 | QT GUI Frequency Sink | Type Float, Name `Received MPX`, FFT Size 4096, Center Frequency 0, Bandwidth `samp_mpx`, Y min −120, Y max 0, Number of Inputs 1, GUI Hint `3,0,1,2` |
| B18 | QT GUI Constellation Sink | Type Complex, Name `RDS baseband`, Number of Points 1024, X and Y min −2, max 2, GUI Hint `4,0,1,1` |
| B19 | Keep 1 in N | Type Float, N 190 |
| B20 | Keep 1 in N | Type Float, N 190 |
| B21 | QT GUI Time Sink | Type Float, Name `Awake and alert`, Number of Points 3000, Sample Rate 100, Y min −0.1, Y max 1.1, Autoscale No, Number of Inputs 2, GUI Hint `4,1,1,1`. On the Config tab: Line 1 Label `awake`, Line 2 Label `alert` |
| B22 | Message Debug | (no changes) |

B19 and B20 keep one sample in 190. The 19 kHz flags therefore reach the time sink at 100 samples per second, so 3000 points show the last 30 s.

## Step 8. Connect the blocks (22 wires)

Make the wires in this order. Port numbers start at 0 from the top of each block. Tick each row as you go.

| Wire | From (output) | To (input) | Type |
|---|---|---|---|
| 1 | B1 RDS alert encoder, out 0 | B2 Low Pass Filter (2.4 kHz), in 0 | float |
| 2 | B2, out 0 | B4 Multiply, in 0 | float |
| 3 | B3 Signal Source 57 kHz, out 0 | B4 Multiply, in 1 | float |
| 4 | B5 Noise Source, out 0 | B6 Low Pass Filter (15 kHz), in 0 | float |
| 5 | B6, out 0 | B8 Add, **in 0** | float |
| 6 | B7 Signal Source 19 kHz, out 0 | B8 Add, **in 1** | float |
| 7 | B4 Multiply, out 0 | B8 Add, **in 2** | float |
| 8 | B8 Add, out 0 | B9 Rational Resampler (×2), in 0 | float |
| 9 | B9, out 0 | B10 Frequency Mod, in 0 | float |
| 10 | B10, out 0 | B11 Channel Model, in 0 | complex |
| 11 | B11, out 0 | B12 Throttle, in 0 | complex |
| 12 | B12, out 0 | B13 Quadrature Demod, in 0 | complex |
| 13 | B13, out 0 | B14 Rational Resampler (÷2), in 0 | float |
| 14 | B14, out 0 | B15 Frequency Xlating FIR Filter, in 0 | float |
| 15 | B14, out 0 | B17 QT GUI Frequency Sink, in 0 | float |
| 16 | B15, out 0 | B16 RDS-Wake receiver, in 0 | complex |
| 17 | B16, out 0 | B18 QT GUI Constellation Sink, in 0 | complex |
| 18 | B16, out 1 | B19 Keep 1 in N, in 0 | float |
| 19 | B16, out 2 | B20 Keep 1 in N, in 0 | float |
| 20 | B19, out 0 | B21 QT GUI Time Sink, in 0 | float |
| 21 | B20, out 0 | B21 QT GUI Time Sink, in 1 | float |
| 22 | B16, message port **events** | B22 Message Debug, port **print** | message (dashed grey) |

One output can feed several inputs: B14 out 0 goes to both B15 and B17 (wires 14 and 15).

## Step 9. Check, generate and run

1. Every block title should be black, not red, and every port should be connected. If a block title is red, double-click it: the problem parameter is shown in red.
2. Press **Generate** (F5). GRC writes `rdswake_demo.py`. Errors appear in the console at the bottom.
3. Press **Execute** (F6). The QT window opens.

What you should see:

- **Received MPX.** Audio up to 15 kHz, a sharp line at 19 kHz (pilot) and a hump at 57 kHz (RDS).
- **RDS baseband.** Points spread left and right along the real axis (BPSK).
- **Awake and alert.** A short pulse every 5 s. After the station starts the alert at 10 s, the alert line jumps to 1 at the next wake.
- **Console (Message Debug).** Lines such as `0.07 s sync`, `5.06 s sync`, `10.05 s sync` and `10.95 s ALERT district=0x0A07 id=0x0001`.

Your exact times can differ by a few hundredths of a second.

## Step 10. Experiments to record

1. **District filter (RQ3).** Set the chooser to *Krishna 0x0B01*. The console shows `alert for other district 0x0A07 ignored` and the alert line stays at 0.
2. **Signal quality (RQ2).** Lower the CNR slider from 20 dB in 1 dB steps. Note the CNR at which `sync` stops appearing.
3. **Duty cycle (RQ1).** Change the wake period (2, 5, 10, 20 s) and the window (0.3, 0.5, 1 s), and watch the pulse spacing.
4. For numbers and plots, use the batch flowgraph and `rdswake_sweep.py` (see README, section 1b).
5. Take screenshots of the flowgraph (**File → Screen Capture**) and of the QT window for your report.

## Common problems

| Problem | Fix |
|---|---|
| Wire will not connect | The port colours differ (float and complex). Check the Type parameter of both blocks. |
| `name 'math' is not defined` | The Import block (`import math`) is missing. |
| Python Block keeps the template ports | The code was not saved. Open the editor again, paste, save, and close the editor. |
| GUI is very slow | Close other programs. The Throttle block keeps the speed near real time. |
| No `sync` at all | Check the B15 centre frequency (57000) and decimation (12), and the B13 gain. |
