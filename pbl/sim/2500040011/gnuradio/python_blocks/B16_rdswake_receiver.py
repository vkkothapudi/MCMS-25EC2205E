"""
RDS-Wake: core DSP shared by the GNU Radio blocks and the batch sweep.

Signal facts used (IEC 62106 / EN 50067):
  * RDS bit rate 1187.5 bit/s on a 57 kHz subcarrier (3 x 19 kHz pilot)
  * block = 16 information bits + 10-bit checkword; group = 4 blocks (A, B, C, D)
  * checkword = CRC with g(x) = x^10+x^8+x^7+x^5+x^4+x^3+1, XOR offset word
  * differential coding, then biphase (Manchester) symbols
Project-specific choice (not fixed by the standard):
  * the alert uses group 9A (Emergency Warning System). Block C carries a
    16-bit district code, block D an alert ID. 0xFFFF in block C = all districts.
"""
import numpy as np

RDS_BITRATE = 1187.5
POLY = 0x5B9          # x^10+x^8+x^7+x^5+x^4+x^3+1
OFFSETS = {'A': 0x0FC, 'B': 0x198, 'C': 0x168, 'Cp': 0x350, 'D': 0x1B4}
NEXT = {'A': 'B', 'B': 'C', 'C': 'D', 'Cp': 'D', 'D': 'A'}


def crc10(info):
    reg = info << 10
    for i in range(25, 9, -1):
        if reg & (1 << i):
            reg ^= POLY << (i - 10)
    return reg & 0x3FF


def make_block(info, off):
    return ((info & 0xFFFF) << 10) | (crc10(info) ^ OFFSETS[off])


def block_offset(word26):
    """Return the offset name if the 26-bit word is a valid block, else None."""
    info, chk = word26 >> 10, word26 & 0x3FF
    synd = crc10(info) ^ chk
    for k, v in OFFSETS.items():
        if synd == v:
            return k
    return None


def group_bits(blocks):
    out = []
    for b in blocks:
        out.extend((b >> (25 - i)) & 1 for i in range(26))
    return out


def group_0a(pi, seg, ps='KLU ALRT'):
    """Basic tuning group 0A: PI, PTY=0, programme-service name segment."""
    b = (0 << 12) | (0 << 11) | (0 << 10) | (0 << 5) | (seg & 3)
    c = 0xE0CD  # alternative-frequency filler
    d = (ord(ps[2 * seg]) << 8) | ord(ps[2 * seg + 1])
    return group_bits([make_block(pi, 'A'), make_block(b, 'B'),
                       make_block(c, 'C'), make_block(d, 'D')])


def group_9a(pi, district, alert_id):
    """Alert group 9A (EWS). PTY 31 = 'Alarm'."""
    b = (9 << 12) | (0 << 11) | (1 << 10) | (31 << 5) | 0x01
    return group_bits([make_block(pi, 'A'), make_block(b, 'B'),
                       make_block(district, 'C'), make_block(alert_id, 'D')])


class RdsAlertEncoder:
    """Produces the biphase (Manchester) RDS baseband, +/-1, at sample rate fs.

    Normal programme carries 0A groups. From alert_start_s onward every
    `alert_every`-th group is a 9A alert for `district`.
    """

    def __init__(self, fs=228000, pi=0x41A1, district=0x0A07, alert_id=0x0001,
                 alert_start_s=5.0, alert_every=4):
        self.fs = fs
        self.spb = fs / RDS_BITRATE          # samples per bit (192 at 228 kHz)
        self.pi, self.district, self.alert_id = pi, district, alert_id
        self.alert_start_s, self.alert_every = alert_start_s, alert_every
        self.bits = []
        self.prev_e = 0
        self.group_no = 0
        self.n = 0                            # samples produced so far
        self.bit_no = 0

    def _refill(self):
        t = self.bit_no / RDS_BITRATE
        alert_on = t >= self.alert_start_s
        if alert_on and self.group_no % self.alert_every == 0:
            g = group_9a(self.pi, self.district, self.alert_id)
        else:
            g = group_0a(self.pi, self.group_no % 4)
        self.group_no += 1
        self.bits.extend(g)

    def generate(self, nsamp):
        out = np.empty(nsamp, dtype=np.float32)
        i = 0
        while i < nsamp:
            # index of the bit and position inside it for sample self.n
            bit_idx = int(self.n // self.spb)
            while bit_idx >= self.bit_no:
                if not self.bits:
                    self._refill()
                d = self.bits.pop(0)
                self.prev_e ^= d            # differential coding
                self.cur_e = self.prev_e
                self.bit_no += 1
            # how many samples remain in this bit
            end = int(np.ceil((bit_idx + 1) * self.spb))
            k = min(nsamp - i, end - self.n)
            pos = (np.arange(self.n, self.n + k) - bit_idx * self.spb) / self.spb
            sym = 1.0 if self.cur_e else -1.0
            out[i:i + k] = np.where(pos < 0.5, sym, -sym)
            i += k
            self.n += k
        return out


class RdsWakeReceiver:
    """Duty-cycled RDS alert receiver working on complex baseband at 19 kHz
    (16 samples per bit). This is the project's novelty in software form:

      * the receiver is awake for `window_s` every `period_s`;
      * on waking it re-acquires carrier phase, bit timing and block sync
        (correlator search on the 26-bit checkword/offset);
      * if RDS sync is found it stays awake up to `extend_groups` more groups
        to look for a 9A alert; otherwise it goes back to sleep;
      * a 9A group whose district matches `my_district` (or 0xFFFF) latches
        the alert (siren on, full receiver stays on).
    """

    SPB = 16

    def __init__(self, fs=19000, period_s=10.0, window_s=0.5, my_district=0x0A07,
                 extend_groups=6, i_on_ma=20.0, i_sleep_ua=10.0):
        self.fs = fs
        self.period_s, self.window_s = period_s, window_s
        self.my_district = my_district
        self.extend_groups = extend_groups
        self.i_on_ma, self.i_sleep_ua = i_on_ma, i_sleep_ua
        self.n = 0
        self.awake_samples = 0
        self.awake_pre = 0      # awake samples before the alert latched
        self.n_pre = 0
        self.alert = False
        self.alert_time = None
        self.events = []
        self.was_awake = False
        self.extend_until = -1
        self.mf = np.r_[np.ones(8), -np.ones(8)]
        self._reset()

    # ---------- state ----------
    def _reset(self):
        self.z2 = 0j
        self.energy = np.zeros(self.SPB)
        self.tail = np.zeros(0)
        self.last_bit_n = -10**9
        self.prev_hard = 0
        self.reg = 0
        self.nbits = 0
        self.synced = False
        self.expect = None
        self.bits_to_next = 0
        self.bad = 0
        self.group = {}
        self.pending = None

    def _awake(self, n):
        if self.alert or n < self.extend_until:
            return True
        return (n / self.fs) % self.period_s < self.window_s

    # ---------- bit-level ----------
    def _on_bit(self, d, n):
        self.cur_n = n
        self.reg = ((self.reg << 1) | d) & 0x3FFFFFF
        self.nbits += 1
        if self.nbits < 26:
            return
        if not self.synced:
            off = block_offset(self.reg)
            if off is None:
                return
            if self.pending and self.pending[1] == self.nbits - 26 and NEXT[self.pending[0]] == ('C' if off == 'Cp' else off):
                self.synced = True
                self.expect = NEXT[off]
                self.bits_to_next = 26
                self.bad = 0
                self.events.append((n / self.fs, 'sync'))
                # stay awake long enough to see an alert group
                self.extend_until = max(self.extend_until,
                                        n + int(self.extend_groups * 104 * self.SPB))
                self._store(off, self.reg >> 10)
            else:
                self.pending = (off, self.nbits)
            return
        self.bits_to_next -= 1
        if self.bits_to_next:
            return
        self.bits_to_next = 26
        off = block_offset(self.reg)
        exp = self.expect
        ok = off is not None and (off == exp or (exp == 'C' and off == 'Cp'))
        if ok:
            self.bad = 0
            self._store(off, self.reg >> 10)
        else:
            self.bad += 1
            self._store(exp, None)
            if self.bad >= 3:
                self.synced = False
                self.pending = None
        self.expect = NEXT['C' if exp == 'Cp' else exp] if not ok else NEXT[off]

    def _store(self, off, info):
        key = 'C' if off == 'Cp' else off
        if key == 'A':
            self.group = {}
        self.group[key] = info
        if key == 'D':
            g = self.group
            if all(g.get(k) is not None for k in 'ABCD'):
                gtype, ver = g['B'] >> 12, (g['B'] >> 11) & 1
                if gtype == 9 and ver == 0:
                    dist = g['C']
                    t = self.cur_n / self.fs
                    if dist in (self.my_district, 0xFFFF):
                        if not self.alert:
                            self.alert = True
                            self.alert_time = t
                            self.events.append((t, 'ALERT district=0x%04X id=0x%04X' % (dist, g['D'])))
                    else:
                        self.events.append((t, 'alert for other district 0x%04X ignored' % dist))
            self.group = {}

    # ---------- sample-level ----------
    def process(self, z):
        """z: complex baseband at 19 kHz. Returns (corrected, awake_flag) arrays."""
        nz = len(z)
        corr_out = np.zeros(nz, dtype=np.complex64)
        awake = np.zeros(nz, dtype=np.float32)
        # split into awake/asleep runs
        idx = np.arange(self.n, self.n + nz)
        aw = np.array([self._awake(k) for k in idx[::64]])
        aw = np.repeat(aw, 64)[:nz]
        start = 0
        while start < nz:
            state = aw[start]
            stop = start + 1
            while stop < nz and aw[stop] == state:
                stop += 1
            if state:
                if not self.was_awake:
                    self._reset()
                    self.was_awake = True
                corr_out[start:stop] = self._run(z[start:stop], self.n + start)
                awake[start:stop] = 1.0
                self.awake_samples += stop - start
                if not self.alert:
                    self.awake_pre += stop - start
            else:
                if self.was_awake:
                    self.was_awake = False
            start = stop
            # the awake test may change after sync (extension): recompute rest
            if start < nz:
                rest = np.array([self._awake(k) for k in idx[start::64]])
                aw[start:] = np.repeat(rest, 64)[:nz - start]
        self.n += nz
        if not self.alert:
            self.n_pre = self.n
        return corr_out, awake

    def _run(self, z, n0):
        # carrier phase from squared BPSK (slow average), sign ambiguity is
        # removed later by differential decoding
        self.z2 = 0.98 * self.z2 + 0.02 * np.mean(z.astype(np.complex128) ** 2)
        th = 0.5 * np.angle(self.z2)
        r = np.real(z * np.exp(-1j * th))
        buf = np.r_[self.tail, r]
        base = n0 - len(self.tail)
        if len(buf) < 16:
            self.tail = buf
            return z * np.exp(-1j * th)
        y = np.convolve(buf, self.mf[::-1], mode='valid')   # y[k] = bit starting at base+k
        ks = np.arange(len(y))
        ph = (base + ks) % self.SPB
        np.add.at(self.energy, ph, np.abs(y))
        self.energy *= 0.995 ** (len(y) / self.SPB)
        p = int(np.argmax(self.energy))
        for k in ks[ph == p]:
            gn = base + k
            if gn - self.last_bit_n < 12:
                continue
            self.last_bit_n = gn
            hard = 1 if y[k] > 0 else 0
            d = hard ^ self.prev_hard
            self.prev_hard = hard
            self._on_bit(d, gn)
        self.tail = buf[len(y):] if len(y) else buf
        self.tail = buf[-15:]
        return z * np.exp(-1j * th)

    def avg_current_ma(self):
        """Average current while standing by (before any alert)."""
        dfrac = self.awake_pre / max(self.n_pre, 1)
        return dfrac * self.i_on_ma + (1 - dfrac) * self.i_sleep_ua / 1000.0, dfrac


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
                    f.write('period_s,window_s,detected,latency_s,standby_duty,avg_current_mA\n')
                f.write('%g,%g,%d,%s,%.5f,%.5f\n' % (self.rx.period_s, self.rx.window_s,
                        int(self.rx.alert), lat, duty, i_ma))
        return True
