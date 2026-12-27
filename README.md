# MCMS-25EC2205E: Modern Communication Systems

Course pages for **25EC2205E Modern Communication Systems**: lecture notes, derivations, interactive simulations, solved numericals, programs, assessment banks and lab material, one page per module.

| Page | Module | Course outcome |
|---|---|---|
| [`index.html`](index.html) | **M1 Analog Modulation**: AM, AM demodulation, FM, FM demodulation, PM, broadcast contexts, GNU Radio labs. Its LABS tab also contains M2, M3, practicals P1–P13 (Practical 3 has two parts: 3A FM and 3B PM) and WiSpec skilling S1–S24. | CO1 |
| [`m2_digital_modulation.html`](m2_digital_modulation.html) | **M2 Digital Modulation**: why digital, BPSK, QPSK/M-PSK, M-QAM, BER analysis, Gray coding, 5G NR / Wi-Fi modulation, Python BER lab | CO2 |
| [`m3_pulse_shaping_isi.html`](m3_pulse_shaping_isi.html) | **M3 Pulse Shaping and ISI**: ISI, Nyquist criterion, raised cosine, matched filter, eye diagrams, equalization, Python eye-diagram lab | CO3 |
| [`m4_multiplexing.html`](m4_multiplexing.html) | **M4 Multiplexing**: FDM, TDM (T1/E1), OFDM and the FFT, why OFDM won, subcarriers and cyclic prefix (802.11a), CDMA, SC-FDMA, 16-subcarrier OFDM lab | CO4 |
| [`m5_error_control_coding.html`](m5_error_control_coding.html) | **M5 Error Control Coding**: why error control, Hamming (7,4), BCH and Reed–Solomon, convolutional codes and Viterbi, turbo/LDPC/polar, Shannon limit, TSDSI, Hamming lab | CO5 |
| [`m6_5g_nr_modern_systems.html`](m6_5g_nr_modern_systems.html) | **M6 5G NR and Modern Systems**: gNB/AMF/SMF/UPF, numerology and massive MIMO, MIMO and beamforming, network slicing, India's 5G, Open RAN, SDR toolchain, AI-assisted protocol work, ADS-B decoding lab | CO6 |

Each module page has a START tab with a live simulation, one lecture per syllabus topic, the syllabus lab, verified programs, a quiz and assignment bank, a syllabus map with references, and a LABS tab.


## Live pages

- M1 Analog Modulation: https://vkkothapudi.github.io/MCMS-25EC2205E/
- M2 Digital Modulation: https://vkkothapudi.github.io/MCMS-25EC2205E/m2_digital_modulation.html
- M3 Pulse Shaping and ISI: https://vkkothapudi.github.io/MCMS-25EC2205E/m3_pulse_shaping_isi.html
- M4 Multiplexing: https://vkkothapudi.github.io/MCMS-25EC2205E/m4_multiplexing.html
- M5 Error Control Coding: https://vkkothapudi.github.io/MCMS-25EC2205E/m5_error_control_coding.html
- M6 5G NR and Modern Systems: https://vkkothapudi.github.io/MCMS-25EC2205E/m6_5g_nr_modern_systems.html

The six pages link to each other through the "Course modules" line at the top of each page.

## Opening the pages

Open the HTML files in any modern browser. Keep the folder structure as it is: the pages load their figures from `img/` and `labs/`. An internet connection is needed for the equation renderer (MathJax) and fonts.

## Folders

- `img/`: figures, program plots and GNU Radio screenshots
- `labs/prac/`, `labs/wis/`: images for the lab practicals and WiSpec skilling sheets
- `labs/m2/`, `labs/m3/`: images for the M2 and M3 pages shown inside the M1 LABS tab
- `labs/m4/py/`, `labs/m5/py/`, `labs/m6/py/`: the Python programs E1–E7 of Modules 4–6 (the same code as on the pages; plots are saved next to the script)
- `labs/prac/p3a/`, `labs/prac/p3b/`: programs for Practical 3A (FM: Bessel spectrum and Carson's rule) and Practical 3B (PM vs FM and PM demodulation), each as Python, MATLAB/Octave and a GNU Radio flowgraph
- `labs/grc/`: GNU Radio Companion flowgraphs (`.grc`)

### Practical numbering

Practical 3 was added in two parts, so the former P3–P12 are now P4–P13 on the M1 page. The M2 and M3 pages and the separate lab manual and record book still use the old P1–P12 numbering.
