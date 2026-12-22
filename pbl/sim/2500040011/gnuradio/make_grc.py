"""Generates the two GNU Radio Companion flowgraphs for RDS-Wake.
The embedded Python blocks carry the code from rdswake_dsp.py, so each
.grc file is self-contained (no out-of-tree modules needed)."""
import yaml

LIB = open('rdswake_dsp.py').read()

ENC_SRC = LIB + '''

from gnuradio import gr


class blk(gr.sync_block):
    """RDS alert encoder: biphase RDS baseband (+/-1). Normal groups 0A,
    alert groups 9A (district in block C) from alert_start_s onward."""

    def __init__(self, samp_rate=228000, district=0x0A07, alert_id=1,
                 alert_start_s=10.0, alert_every=4):
        gr.sync_block.__init__(self, name='RDS alert encoder',
                               in_sig=None, out_sig=[np.float32])
        self.enc = RdsAlertEncoder(fs=samp_rate, district=int(district),
                                   alert_id=int(alert_id),
                                   alert_start_s=alert_start_s,
                                   alert_every=int(alert_every))

    def work(self, input_items, output_items):
        out = output_items[0]
        out[:] = self.enc.generate(len(out))
        return len(out)
'''

RX_SRC = LIB + '''

import pmt
from gnuradio import gr


class blk(gr.sync_block):
    """RDS-Wake receiver (duty-cycled correlator wake-up).
    In: complex RDS baseband at 19 kHz.  Out 0: phase-corrected baseband,
    out 1: awake flag (0/1), out 2: alert flag (0/1). Message port 'events'."""

    def __init__(self, period_s=10.0, window_s=0.5, my_district=0x0A07,
                 alert_start_s=10.0, csv_path=''):
        gr.sync_block.__init__(self, name='RDS-Wake receiver',
                               in_sig=[np.complex64],
                               out_sig=[np.complex64, np.float32, np.float32])
        self.message_port_register_out(pmt.intern('events'))
        self.rx = RdsWakeReceiver(fs=19000, period_s=period_s,
                                  window_s=window_s, my_district=int(my_district))
        self.alert_start_s = alert_start_s
        self.csv_path = csv_path
        self.nev = 0

    # setters so GUI sliders act while the flowgraph runs
    @property
    def period_s(self):
        return self.rx.period_s

    @period_s.setter
    def period_s(self, v):
        self.rx.period_s = float(v)

    @property
    def window_s(self):
        return self.rx.window_s

    @window_s.setter
    def window_s(self, v):
        self.rx.window_s = float(v)

    @property
    def my_district(self):
        return self.rx.my_district

    @my_district.setter
    def my_district(self, v):
        self.rx.my_district = int(v)
        self.rx.alert = False

    def work(self, input_items, output_items):
        z = input_items[0]
        zc, aw = self.rx.process(z)
        output_items[0][:] = zc
        output_items[1][:] = aw
        output_items[2][:] = 1.0 if self.rx.alert else 0.0
        while self.nev < len(self.rx.events):
            t, txt = self.rx.events[self.nev]
            self.nev += 1
            msg = '%.2f s  %s' % (t, txt)
            print('[RDS-Wake] ' + msg, flush=True)
            self.message_port_pub(pmt.intern('events'), pmt.intern(msg))
        return len(z)

    def stop(self):
        i_ma, duty = self.rx.avg_current_ma()
        lat = '' if self.rx.alert_time is None else '%.3f' % (self.rx.alert_time - self.alert_start_s)
        print('[RDS-Wake] summary: detected=%s latency_s=%s standby_duty=%.4f avg_current_mA=%.4f'
              % (self.rx.alert, lat or 'none', duty, i_ma), flush=True)
        if self.csv_path:
            import os
            new = not os.path.exists(self.csv_path)
            with open(self.csv_path, 'a') as f:
                if new:
                    f.write('period_s,window_s,detected,latency_s,standby_duty,avg_current_mA\\n')
                f.write('%g,%g,%d,%s,%.5f,%.5f\\n' % (self.rx.period_s, self.rx.window_s,
                        int(self.rx.alert), lat, duty, i_ma))
        return True
'''

Y = 0


def B(name, bid, params, x, y, state='enabled'):
    return {'name': name, 'id': bid, 'parameters': params,
            'states': {'coordinate': [x, y], 'rotation': 0, 'state': state}}


def common_chain(blocks, conns, gui):
    s = 'samp_mpx'
    blocks += [
        B('rds_encoder', 'epy_block', {'_source_code': ENC_SRC, 'samp_rate': 'samp_mpx',
          'district': 'tx_district', 'alert_id': '1', 'alert_start_s': 'alert_start',
          'alert_every': '4'}, 16, 240),
        B('rds_shaping_lpf', 'low_pass_filter', {'type': 'fir_filter_fff', 'decim': '1',
          'gain': '1', 'samp_rate': s, 'cutoff_freq': '2400', 'width': '600',
          'win': 'window.WIN_HAMMING', 'beta': '6.76'}, 230, 228),
        B('subcarrier_57k', 'analog_sig_source_x', {'type': 'float', 'samp_rate': s,
          'waveform': 'analog.GR_SIN_WAVE', 'freq': '57000', 'amp': '0.04', 'offset': '0',
          'phase': '0'}, 230, 340),
        B('rds_mixer', 'blocks_multiply_xx', {'type': 'float', 'num_inputs': '2'}, 470, 260),
        B('pilot_19k', 'analog_sig_source_x', {'type': 'float', 'samp_rate': s,
          'waveform': 'analog.GR_SIN_WAVE', 'freq': '19000', 'amp': '0.09', 'offset': '0',
          'phase': '0'}, 470, 380),
        B('programme_audio', 'analog_noise_source_x', {'type': 'float',
          'noise_type': 'analog.GR_GAUSSIAN', 'amp': '1', 'seed': '0'}, 16, 120),
        B('audio_lpf_15k', 'low_pass_filter', {'type': 'fir_filter_fff', 'decim': '1',
          'gain': '0.7', 'samp_rate': s, 'cutoff_freq': '15000', 'width': '2000',
          'win': 'window.WIN_HAMMING', 'beta': '6.76'}, 230, 100),
        B('mpx_sum', 'blocks_add_xx', {'type': 'float', 'num_inputs': '3'}, 680, 200),
        B('interp_x2', 'rational_resampler_xxx', {'type': 'fff', 'interp': '2',
          'decim': '1', 'taps': '[]', 'fbw': '0'}, 800, 200),
        B('fm_modulator', 'analog_frequency_modulator_fc',
          {'sensitivity': '2*math.pi*deviation/samp_rf'}, 1000, 212),
        B('awgn_channel', 'channels_channel_model', {'noise_voltage':
          'math.sqrt(10**(-cnr_db/10.0)*samp_rf/200e3)', 'freq_offset': '0',
          'epsilon': '1.0', 'taps': '[1.0]', 'seed': '0', 'block_tags': 'False'}, 1200, 188),
        B('fm_discriminator', 'analog_quadrature_demod_cf',
          {'gain': 'samp_rf/(2*math.pi*deviation)'}, 16, 520),
        B('decim_x2', 'rational_resampler_xxx', {'type': 'fff', 'interp': '1',
          'decim': '2', 'taps': '[]', 'fbw': '0'}, 230, 500),
        B('rds_downconvert_57k', 'freq_xlating_fir_filter_xxx', {'type': 'fcc',
          'decim': '12', 'taps': 'firdes.low_pass(1.0, samp_mpx, 2600, 1000)',
          'center_freq': '57000', 'samp_rate': s}, 440, 500),
        B('rds_wake_rx', 'epy_block', {'_source_code': RX_SRC, 'period_s': 'period_s',
          'window_s': 'window_s', 'my_district': 'my_district',
          'alert_start_s': 'alert_start', 'csv_path': 'csv_path' if not gui else "''"},
          700, 490),
        B('import_math', 'import', {'imports': 'import math'}, 16, 680),
    ]
    conns += [
        ['rds_encoder', '0', 'rds_shaping_lpf', '0'],
        ['rds_shaping_lpf', '0', 'rds_mixer', '0'],
        ['subcarrier_57k', '0', 'rds_mixer', '1'],
        ['programme_audio', '0', 'audio_lpf_15k', '0'],
        ['audio_lpf_15k', '0', 'mpx_sum', '0'],
        ['pilot_19k', '0', 'mpx_sum', '1'],
        ['rds_mixer', '0', 'mpx_sum', '2'],
        ['interp_x2', '0', 'fm_modulator', '0'],
        ['fm_modulator', '0', 'awgn_channel', '0'],
        ['fm_discriminator', '0', 'decim_x2', '0'],
        ['decim_x2', '0', 'rds_downconvert_57k', '0'],
        ['rds_downconvert_57k', '0', 'rds_wake_rx', '0'],
    ]


def variables(blocks):
    blocks += [
        B('samp_mpx', 'variable', {'value': '228000'}, 200, 12),
        B('samp_rf', 'variable', {'value': '456000'}, 300, 12),
        B('deviation', 'variable', {'value': '75000'}, 400, 12),
        B('tx_district', 'variable', {'value': '0x0A07'}, 500, 12),
    ]


def gui_graph():
    blocks, conns = [], []
    variables(blocks)
    blocks += [
        B('cnr_db', 'variable_qtgui_range', {'label': 'Channel CNR in 200 kHz (dB)',
          'value': '20', 'start': '0', 'stop': '40', 'step': '0.5', 'widget':
          'counter_slider', 'rangeType': 'float', 'gui_hint': '0,0,1,2'}, 620, 12),
        B('period_s', 'variable_qtgui_range', {'label': 'Wake period (s)', 'value': '5',
          'start': '1', 'stop': '60', 'step': '0.5', 'widget': 'counter_slider',
          'rangeType': 'float', 'gui_hint': '1,0,1,1'}, 800, 12),
        B('window_s', 'variable_qtgui_range', {'label': 'Listen window (s)',
          'value': '0.5', 'start': '0.1', 'stop': '5', 'step': '0.05',
          'widget': 'counter_slider', 'rangeType': 'float', 'gui_hint': '1,1,1,1'}, 980, 12),
        B('my_district', 'variable_qtgui_chooser', {'label': 'Receiver district',
          'type': 'int', 'num_opts': '2', 'value': '0x0A07',
          'option0': '0x0A07', 'label0': 'Guntur 0x0A07 (alerted)',
          'option1': '0x0B01', 'label1': 'Krishna 0x0B01 (not alerted)',
          'widget': 'combo_box', 'gui_hint': '2,0,1,2'}, 1160, 12),
        B('alert_start', 'variable', {'value': '10'}, 1350, 12),
        B('throttle', 'blocks_throttle2', {'type': 'complex', 'samples_per_second':
          'samp_rf', 'vlen': '1', 'ignoretag': 'True', 'limit': 'auto',
          'maximum': '0.1'}, 1400, 200),
        B('mpx_spectrum', 'qtgui_freq_sink_x', {'type': 'float', 'name':
          '"Received MPX: audio, 19 kHz pilot, 57 kHz RDS"', 'fftsize': '4096',
          'bw': 'samp_mpx', 'fc': '0', 'average': '0.1', 'ymin': '-120', 'ymax': '0',
          'grid': 'True', 'nconnections': '1', 'gui_hint': '3,0,1,2'}, 440, 600),
        B('rds_symbols', 'qtgui_const_sink_x', {'type': 'complex', 'name':
          '"RDS baseband after phase correction"', 'size': '1024', 'xmin': '-2',
          'xmax': '2', 'ymin': '-2', 'ymax': '2', 'grid': 'True',
          'nconnections': '1', 'gui_hint': '4,0,1,1'}, 1000, 440),
        B('flags_decim', 'blocks_keep_one_in_n', {'type': 'float', 'n': '190', 'vlen': '1'},
          1000, 540),
        B('flags_decim2', 'blocks_keep_one_in_n', {'type': 'float', 'n': '190', 'vlen': '1'},
          1000, 600),
        B('wake_timeline', 'qtgui_time_sink_x', {'type': 'float', 'name':
          '"Receiver awake (1) and alert latched (1), last 30 s"', 'size': '3000',
          'srate': '100', 'ymin': '-0.1', 'ymax': '1.1', 'nconnections': '2',
          'grid': 'True', 'autoscale': 'False', 'label1': 'awake', 'label2': 'alert',
          'width2': '3', 'gui_hint': '4,1,1,1'}, 1200, 560),
        B('event_log', 'blocks_message_debug', {'en_uvec': 'True', 'log_level': 'info'},
          1000, 400),
    ]
    common_chain(blocks, conns, gui=True)
    conns += [
        ['rds_encoder', '0', 'rds_shaping_lpf', '0'],
        ['awgn_channel', '0', 'throttle', '0'],
        ['throttle', '0', 'fm_discriminator', '0'],
        ['mpx_sum', '0', 'interp_x2', '0'],
        ['decim_x2', '0', 'mpx_spectrum', '0'],
        ['rds_wake_rx', '0', 'rds_symbols', '0'],
        ['rds_wake_rx', '1', 'flags_decim', '0'],
        ['rds_wake_rx', '2', 'flags_decim2', '0'],
        ['flags_decim', '0', 'wake_timeline', '0'],
        ['flags_decim2', '0', 'wake_timeline', '1'],
        ['rds_wake_rx', 'events', 'event_log', 'print'],
    ]
    conns = [list(c) for c in {tuple(c) for c in conns}]
    return doc('rdswake_demo', 'RDS-Wake: disaster-alert FM receiver (live demo)',
               'qt_gui', blocks, conns)


def batch_graph():
    blocks, conns = [], []
    variables(blocks)

    def P(name, typ, val, x, label):
        blocks.append(B(name, 'parameter', {'type': typ, 'value': val, 'label': label,
                                            'short_id': '', 'hide': 'none'}, x, 90))
    P('cnr_db', 'eng_float', '15', 620, 'CNR dB')
    P('period_s', 'eng_float', '10', 760, 'wake period s')
    P('window_s', 'eng_float', '0.5', 900, 'listen window s')
    P('alert_start', 'eng_float', '20', 1040, 'alert start s')
    P('duration', 'eng_float', '60', 1180, 'simulated time s')
    P('my_district', 'intx', '0x0A07', 1320, 'receiver district')
    P('csv_path', 'str', 'rdswake_results.csv', 1460, 'results csv')
    common_chain(blocks, conns, gui=False)
    blocks += [
        B('limit_duration', 'blocks_head', {'type': 'float',
          'num_items': 'int(duration*samp_mpx)', 'vlen': '1'}, 680, 120),
        B('sink0', 'blocks_null_sink', {'type': 'complex', 'num_inputs': '1'}, 1000, 470),
        B('sink1', 'blocks_null_sink', {'type': 'float', 'num_inputs': '2'}, 1000, 540),
    ]
    conns += [
        ['mpx_sum', '0', 'limit_duration', '0'],
        ['limit_duration', '0', 'interp_x2', '0'],
        ['awgn_channel', '0', 'fm_discriminator', '0'],
        ['rds_wake_rx', '0', 'sink0', '0'],
        ['rds_wake_rx', '1', 'sink1', '0'],
        ['rds_wake_rx', '2', 'sink1', '1'],
    ]
    conns = [list(c) for c in {tuple(c) for c in conns}]
    return doc('rdswake_batch', 'RDS-Wake: batch run (no GUI) for parameter sweeps',
               'no_gui', blocks, conns)


def doc(fid, title, gen, blocks, conns):
    return {
        'options': {'parameters': {'id': fid, 'title': title, 'author':
                    'MCMS PBL, KL University', 'generate_options': gen,
                    'description': 'RDS-Wake simulation, no hardware needed',
                    'run_options': 'run' if gen == 'no_gui' else 'prompt',
                    'window_size': '(1200,1000)'},
                    'states': {'coordinate': [8, 8], 'rotation': 0, 'state': 'enabled'}},
        'blocks': blocks,
        'connections': sorted(conns),
        'metadata': {'file_format': 1, 'grc_version': '3.10.9.2'},
    }


class Lit(str):
    pass


def lit_rep(d, s):
    return d.represent_scalar('tag:yaml.org,2002:str', s, style='|' if '\n' in s else None)


yaml.add_representer(str, lit_rep)
for g in (gui_graph(), batch_graph()):
    fn = g['options']['parameters']['id'] + '.grc'
    with open(fn, 'w') as f:
        yaml.dump(g, f, sort_keys=False, width=1000)
    print('wrote', fn)
