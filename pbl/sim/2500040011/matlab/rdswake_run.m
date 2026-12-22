function res = rdswake_run(cfg)
%RDSWAKE_RUN  Full RDS-Wake chain: RDS alert transmitter -> FM -> noisy
%channel -> FM receiver -> duty-cycled RDS wake-up receiver.
%
%   res = rdswake_run(cfg)   cfg fields (all optional):
%     cnr_db       channel carrier-to-noise ratio in 200 kHz, dB   (15)
%     period_s     receiver wake period, s                           (10)
%     window_s     listen window per wake, s                         (0.5)
%     duration_s   simulated time, s                                 (30)
%     alert_start_s  time the station starts sending the alert, s    (12)
%     tx_district  district code sent by the station                 (hex2dec('0A07'))
%     my_district  district code stored in the receiver              (hex2dec('0A07'))
%     i_on_ma, i_sleep_ua  receiver current awake / asleep           (20, 10)
%     seed         random seed                                       (1)
%     keep_signals true -> also return a few signals for plotting    (true)
%
%   res fields: detected, latency_s, duty, i_avg_ma, events (cell),
%   and for plotting: mpx_snip, fs_mpx, z_snip, awake_t, awake, alert_flag.
%
%   No toolbox is needed (filters are designed with a windowed sinc).
%   Works in MATLAB R2016b+ and GNU Octave 6+.

if nargin < 1, cfg = struct(); end
d = struct('cnr_db', 15, 'period_s', 10, 'window_s', 0.5, 'duration_s', 30, ...
    'alert_start_s', 12, 'tx_district', hex2dec('0A07'), ...
    'my_district', hex2dec('0A07'), 'i_on_ma', 20, 'i_sleep_ua', 10, ...
    'seed', 1, 'keep_signals', true, 'keep_z', false, 'extend_groups', 6, 'verbose', true);
f = fieldnames(d);
for k = 1:numel(f)
    if ~isfield(cfg, f{k}), cfg.(f{k}) = d.(f{k}); end
end
if exist('rng', 'file') || exist('rng', 'builtin'), rng(cfg.seed); else, randn('seed', cfg.seed); end

FS_MPX = 228000; FS_RF = 456000; DEV = 75000; RATE = 1187.5;
SPB_TX = FS_MPX / RATE;            % 192 samples per bit at 228 kHz

% ---------------- transmitter: RDS bit stream ----------------
nbits = ceil(cfg.duration_s * RATE) + 104;
bits = zeros(1, nbits); nb = 0; g = 0;
while nb < nbits
    t = nb / RATE;
    if t >= cfg.alert_start_s && mod(g, 4) == 0
        gb = group_9a(hex2dec('41A1'), cfg.tx_district, 1);
    else
        gb = group_0a(hex2dec('41A1'), mod(g, 4));
    end
    bits(nb + (1:104)) = gb; nb = nb + 104; g = g + 1;
end
bits = bits(1:nbits);
e = mod(cumsum(bits), 2);                 % differential coding
sym = 2 * e - 1;
half = SPB_TX / 2;                        % biphase: +s then -s
manch = reshape([sym; -sym], 1, []);       % two half-bit symbols per bit

% ---------------- filters ----------------
lp_rds = firwin_h(255, 2400 / (FS_MPX / 2));
lp_aud = firwin_h(127, 15000 / (FS_MPX / 2));
interp = firwin_h(63, 100000 / (FS_RF / 2));
xl     = firwin_h(301, 2600 / (FS_MPX / 2));
zr = zeros(numel(lp_rds) - 1, 1); za = zeros(numel(lp_aud) - 1, 1);
zi = zeros(numel(interp) - 1, 1); zd = zi; zx = zeros(numel(xl) - 1, 1);

% ---------------- receiver state ----------------
rx = rx_init(cfg);
n0 = 10^(-cfg.cnr_db / 10) * (FS_RF / 200e3);  % noise power, carrier amplitude 1
phase = 0; prev = 1;
nch = FS_MPX / 4;                          % 0.25 s chunks (multiple of 24)
total = round(cfg.duration_s * FS_MPX);
res.mpx_snip = []; res.z_snip = []; res.z = complex(zeros(0, 1));
for n_mpx = 0:nch:total - 1
    idx = n_mpx + (0:nch - 1)';
    t = idx / FS_MPX;
    % RDS baseband (biphase), shaped
    hs = floor(idx / half) + 1;
    [bb, zr] = filter(lp_rds, 1, manch(hs)', zr);
    [aud, za] = filter(lp_aud, 1, randn(nch, 1), za);
    aud = 0.75 * max(min(aud / 0.35, 1), -1);
    mpx = aud + 0.09 * sin(2*pi*19000*t) + 0.04 * bb .* sin(2*pi*57000*t);
    % interpolate x2, FM modulate
    up = zeros(2 * nch, 1); up(1:2:end) = 2 * mpx;
    [up, zi] = filter(interp, 1, up, zi);
    ph = phase + cumsum(2*pi*DEV*up / FS_RF);
    phase = mod(ph(end), 2*pi);
    x = exp(1j * ph);
    x = x + sqrt(n0 / 2) * (randn(size(x)) + 1j * randn(size(x)));
    % FM discriminator
    xx = [prev; x];
    dm = angle(xx(2:end) .* conj(xx(1:end-1))) * FS_RF / (2*pi*DEV);
    prev = x(end);
    [dm, zd] = filter(interp, 1, dm, zd);
    mpx_rx = dm(1:2:end);
    % 57 kHz down-conversion, low-pass, decimate by 12 -> 19 kHz
    [y, zx] = filter(xl, 1, mpx_rx .* exp(-2j*pi*57000*t), zx);
    z = y(1:12:end);
    if cfg.keep_signals && isempty(res.mpx_snip) && n_mpx >= FS_MPX
        res.mpx_snip = mpx_rx(1:min(end, 32768));
    end
    if cfg.keep_z, res.z = [res.z; z]; end
    [rx, zc] = rx_process(rx, z);
    if cfg.keep_signals && isempty(res.z_snip) && rx.synced
        res.z_snip = zc;
    end
end

res.fs_mpx = FS_MPX;
res.events = rx.events;
res.detected = rx.alert;
if rx.alert
    res.latency_s = rx.alert_time - cfg.alert_start_s;
else
    res.latency_s = NaN;
end
res.duty = rx.awake_pre / max(rx.n_pre, 1);
res.i_avg_ma = res.duty * cfg.i_on_ma + (1 - res.duty) * cfg.i_sleep_ua / 1000;
res.awake_t = (0:numel(rx.awake_log) - 1)' * 64 / 19000;
res.awake = rx.awake_log(:);
res.alert_flag = rx.alert_log(:);
if cfg.verbose
    for k = 1:numel(rx.events), fprintf('%8.2f s  %s\n', rx.events{k}{1}, rx.events{k}{2}); end
    fprintf('detected=%d  latency=%.3f s  standby duty=%.4f  Iavg=%.3f mA\n', ...
        res.detected, res.latency_s, res.duty, res.i_avg_ma);
end
end

% =====================================================================
% RDS block coding (IEC 62106): 16 info bits + 10-bit CRC xor offset word
% =====================================================================
function c = crc10(info)
POLY = hex2dec('5B9');
reg = info * 1024;
for i = 25:-1:10
    if bitand(reg, 2^i)
        reg = bitxor(reg, POLY * 2^(i - 10));
    end
end
c = bitand(reg, 1023);
end

function w = make_block(info, off)
O = offsets();
w = bitand(info, 65535) * 1024 + bitxor(crc10(info), O(off));
end

function O = offsets()
% A, B, C, C', D
O = [hex2dec('0FC'), hex2dec('198'), hex2dec('168'), hex2dec('350'), hex2dec('1B4')];
end

function b = to_bits(words)
b = zeros(1, 26 * numel(words));
for k = 1:numel(words)
    b((k-1)*26 + (1:26)) = bitget(words(k), 26:-1:1);
end
end

function b = group_0a(pi_code, seg)
ps = 'KLU ALRT';
B = seg;                                  % group 0A, PTY 0, segment address
C = hex2dec('E0CD');
D = double(ps(2*seg + 1)) * 256 + double(ps(2*seg + 2));
b = to_bits([make_block(pi_code, 1), make_block(B, 2), make_block(C, 3), make_block(D, 5)]);
end

function b = group_9a(pi_code, district, alert_id)
B = 9 * 4096 + 0 * 2048 + 1 * 1024 + 31 * 32 + 1;   % 9A, TP, PTY 31 (Alarm)
b = to_bits([make_block(pi_code, 1), make_block(B, 2), ...
    make_block(district, 3), make_block(alert_id, 5)]);
end

% =====================================================================
% Duty-cycled wake-up receiver (19 kHz complex baseband, 16 samples/bit)
% =====================================================================
function rx = rx_init(cfg)
rx.cfg = cfg; rx.fs = 19000; rx.SPB = 16;
rx.n = 0; rx.awake_pre = 0; rx.n_pre = 0;
rx.alert = false; rx.alert_time = NaN; rx.events = {};
rx.was_awake = false; rx.extend_until = -1;
rx.mf = [ones(1, 8), -ones(1, 8)];
% syndrome matrix: syndrome of a 26-bit word = mod(bits * H, 2)
H = zeros(26, 10);
for i = 1:26
    w = 2^(26 - i);
    info = floor(w / 1024); chk = bitand(w, 1023);
    H(i, :) = bitget(bitxor(crc10(info), chk), 10:-1:1);
end
rx.H = H;
O = offsets();
rx.offv = zeros(5, 10);
for k = 1:5, rx.offv(k, :) = bitget(O(k), 10:-1:1); end
rx.awake_log = []; rx.alert_log = [];
rx = rx_reset(rx);
end

function rx = rx_reset(rx)
rx.z2 = 0; rx.energy = zeros(16, 1); rx.tail = zeros(0, 1);
rx.last_bit_n = -1e9; rx.prev_hard = 0;
rx.reg = zeros(1, 26); rx.nbits = 0; rx.synced = false;
rx.expect = 0; rx.bits_to_next = 0; rx.bad = 0;
rx.grp = nan(1, 4); rx.pending = [];
rx.synced = false;
end

function a = rx_is_awake(rx, n)
a = rx.alert || n < rx.extend_until || ...
    mod(n / rx.fs, rx.cfg.period_s) < rx.cfg.window_s;
end

function [rx, zc] = rx_process(rx, z)
nz = numel(z); zc = complex(zeros(nz, 1));
s = 1;
while s <= nz
    e = min(s + 63, nz);                  % decide awake/asleep every 64 samples
    aw = rx_is_awake(rx, rx.n + s - 1);
    if aw
        if ~rx.was_awake, rx = rx_reset(rx); rx.was_awake = true; end
        [rx, zc(s:e)] = rx_run(rx, z(s:e), rx.n + s - 1);
        if ~rx.alert, rx.awake_pre = rx.awake_pre + (e - s + 1); end
    else
        rx.was_awake = false;
    end
    rx.awake_log(end + 1) = aw; rx.alert_log(end + 1) = rx.alert;
    s = e + 1;
end
rx.n = rx.n + nz;
if ~rx.alert, rx.n_pre = rx.n; end
end

function [rx, zc] = rx_run(rx, z, n0)
% carrier phase from squared BPSK (sign ambiguity removed by differential decoding)
rx.z2 = 0.98 * rx.z2 + 0.02 * mean(z .^ 2);
th = 0.5 * angle(rx.z2);
zc = z * exp(-1j * th);
r = real(zc);
buf = [rx.tail; r];
base = n0 - numel(rx.tail);
if numel(buf) < 16, rx.tail = buf; return; end
y = conv(buf, fliplr(rx.mf)', 'valid');   % y(k): bit starting at sample base+k-1
ks = (0:numel(y) - 1)';
ph = mod(base + ks, 16);
rx.energy = rx.energy + accumarray(ph + 1, abs(y), [16 1]);
rx.energy = rx.energy * 0.995^(numel(y) / 16);
[~, p] = max(rx.energy); p = p - 1;
for k = ks(ph == p)'
    gn = base + k;
    if gn - rx.last_bit_n < 12, continue; end
    rx.last_bit_n = gn;
    hard = y(k + 1) > 0;
    d = xor(hard, rx.prev_hard);
    rx.prev_hard = hard;
    rx = rx_bit(rx, d, gn);
end
rx.tail = buf(end - 14:end);
end

function off = blk_offset(rx)
% 1=A 2=B 3=C 4=C' 5=D, 0 = not a valid block
s = mod(rx.reg * rx.H, 2);
off = find(all(rx.offv == repmat(s, 5, 1), 2), 1);
if isempty(off), off = 0; end
end

function nx = next_of(off)
nxt = [2 3 5 5 1];   % A->B, B->C, C->D, C'->D, D->A
nx = nxt(off);
end

function rx = rx_bit(rx, d, n)
rx.reg = [rx.reg(2:end), d];
rx.nbits = rx.nbits + 1;
if rx.nbits < 26, return; end
if ~rx.synced
    off = blk_offset(rx);
    if off == 0, return; end
    offc = off; if off == 4, offc = 3; end
    if ~isempty(rx.pending) && rx.pending(2) == rx.nbits - 26 && next_of(rx.pending(1)) == offc
        rx.synced = true; rx.expect = next_of(off); rx.bits_to_next = 26; rx.bad = 0;
        rx.events{end + 1} = {n / rx.fs, 'sync'};
        rx.extend_until = max(rx.extend_until, n + rx.cfg.extend_groups * 104 * 16);
        rx = rx_store(rx, off, info_of(rx), n);
    else
        rx.pending = [off, rx.nbits];
    end
    return
end
rx.bits_to_next = rx.bits_to_next - 1;
if rx.bits_to_next > 0, return; end
rx.bits_to_next = 26;
off = blk_offset(rx); ex = rx.expect;
ok = off ~= 0 && (off == ex || (ex == 3 && off == 4));
if ok
    rx.bad = 0; rx = rx_store(rx, off, info_of(rx), n);
    rx.expect = next_of(off);
else
    rx.bad = rx.bad + 1; rx = rx_store(rx, ex, NaN, n);
    rx.expect = next_of(ex);
    if rx.bad >= 3, rx.synced = false; rx.pending = []; end
end
end

function v = info_of(rx)
v = sum(rx.reg(1:16) .* 2.^(15:-1:0));
end

function rx = rx_store(rx, off, info, n)
key = off; if off == 4, key = 3; end      % C' stored as C
slot = [1 2 3 3 4]; slot = slot(key);
if key == 1, rx.grp = nan(1, 4); end
rx.grp(slot) = info;
if key == 5
    G = rx.grp;
    if all(~isnan(G))
        gtype = floor(G(2) / 4096); ver = bitand(floor(G(2) / 2048), 1);
        if gtype == 9 && ver == 0
            t = n / rx.fs;
            if G(3) == rx.cfg.my_district || G(3) == 65535
                if ~rx.alert
                    rx.alert = true; rx.alert_time = t;
                    rx.events{end + 1} = {t, sprintf('ALERT district=0x%04X id=0x%04X', G(3), G(4))};
                end
            else
                rx.events{end + 1} = {t, sprintf('alert for other district 0x%04X ignored', G(3))};
            end
        end
    end
    rx.grp = nan(1, 4);
end
end

% =====================================================================
function h = firwin_h(ntaps, wc)
%FIRWIN_H  Low-pass FIR, Hamming window, cutoff wc (1 = Nyquist), unity DC gain.
m = (0:ntaps - 1)' - (ntaps - 1) / 2;
h = wc * sinc_(wc * m) .* (0.54 - 0.46 * cos(2*pi*(0:ntaps - 1)' / (ntaps - 1)));
h = h / sum(h);
end

function y = sinc_(x)
y = ones(size(x)); k = x ~= 0;
y(k) = sin(pi * x(k)) ./ (pi * x(k));
end
