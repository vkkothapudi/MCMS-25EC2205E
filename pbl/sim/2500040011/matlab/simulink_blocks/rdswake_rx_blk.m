function [awake, alert, synced_out, i_c, q_c] = rdswake_rx_blk(zi, zq, period_s, window_s, my_district)
%RDSWAKE_RX_BLK  Duty-cycled RDS alert wake-up receiver, one sample per call.
%  zi, zq       RDS baseband I and Q at 19 kHz (16 samples per RDS bit)
%  period_s     wake period, s
%  window_s     listen window each wake, s
%  my_district  district code stored in this receiver (decimal; 65535 = all)
%  awake        1 while the receiver is powered (listening)
%  alert        1 once a matching alert group 9A has been received (latched)
%  synced_out   1 while RDS block sync is held
%  i_c, q_c     phase-corrected baseband (for a scope or XY graph)
%
%  On each wake it re-acquires carrier phase, bit timing and block sync
%  (26-bit checkword/offset search). After sync it stays awake 6 more
%  groups to look for an alert, then sleeps again.
persistent n was_awake extend_until alert_l z2 energy buf cnt last_bit prev_hard ...
    reg nbits synced expect btn bad grp gvalid pend_off pend_nb
FS = 19000;
if isempty(n)
    n = 0; was_awake = false; extend_until = -1; alert_l = false;
    z2 = complex(0, 0); energy = zeros(1, 16); buf = zeros(1, 16); cnt = 0;
    last_bit = -1e9; prev_hard = 0; reg = zeros(1, 26); nbits = 0;
    synced = false; expect = 1; btn = 0; bad = 0;
    grp = zeros(1, 4); gvalid = false(1, 4); pend_off = 0; pend_nb = -1;
end
mf = [1 1 1 1 1 1 1 1 -1 -1 -1 -1 -1 -1 -1 -1];
nxt = [2 3 5 5 1];                % A->B, B->C, C->D, C'->D, D->A
slot = [1 2 3 3 4];

aw = alert_l || n < extend_until || mod(n / FS, period_s) < window_s;
i_c = 0; q_c = 0;
if aw
    if ~was_awake                  % fresh wake-up: forget everything
        was_awake = true;
        z2 = complex(0, 0); energy = zeros(1, 16); buf = zeros(1, 16); cnt = 0;
        last_bit = -1e9; prev_hard = 0; reg = zeros(1, 26); nbits = 0;
        synced = false; bad = 0; pend_off = 0; gvalid = false(1, 4);
    end
    z = complex(zi, zq);
    z2 = 0.9997 * z2 + 0.0003 * z * z;          % squared BPSK -> carrier phase
    zc = z * exp(-1i * 0.5 * angle(z2));
    i_c = real(zc); q_c = imag(zc);
    buf = [buf(2:16), i_c];
    cnt = cnt + 1;
    if cnt >= 16
        y = sum(buf .* mf);                      % biphase matched filter
        gn = n - 15;                             % bit would start at sample gn
        ph = mod(gn, 16) + 1;
        energy = energy * 0.999687;
        energy(ph) = energy(ph) + abs(y);
        [~, p] = max(energy);
        if ph == p && gn - last_bit >= 12        % bit timing: strongest phase
            last_bit = gn;
            hard = double(y > 0);
            d = mod(hard + prev_hard, 2);        % differential decoding
            prev_hard = hard;
            % ---------- block / group level ----------
            reg = [reg(2:26), d];
            nbits = nbits + 1;
            if nbits >= 26
                if ~synced
                    off = blk_offset(reg);
                    if off > 0
                        offc = off; if off == 4, offc = 3; end
                        if pend_off > 0 && pend_nb == nbits - 26 && nxt(pend_off) == offc
                            synced = true; expect = nxt(off); btn = 26; bad = 0;
                            extend_until = max(extend_until, gn + 6 * 104 * 16);
                            [grp, gvalid, alert_l] = store(grp, gvalid, alert_l, off, info_of(reg), my_district, slot);
                        else
                            pend_off = off; pend_nb = nbits;
                        end
                    end
                else
                    btn = btn - 1;
                    if btn == 0
                        btn = 26;
                        off = blk_offset(reg); ex = expect;
                        if off > 0 && (off == ex || (ex == 3 && off == 4))
                            bad = 0;
                            [grp, gvalid, alert_l] = store(grp, gvalid, alert_l, off, info_of(reg), my_district, slot);
                            expect = nxt(off);
                        else
                            bad = bad + 1;
                            gvalid(slot(ex)) = false;
                            if ex == 5, gvalid(:) = false; end
                            expect = nxt(ex);
                            if bad >= 3, synced = false; pend_off = 0; end
                        end
                    end
                end
            end
        end
    end
else
    was_awake = false;
end
n = n + 1;
awake = double(aw);
alert = double(alert_l);
synced_out = double(synced && aw);
end

function v = info_of(reg)
v = 0;
for i = 1:16
    v = v * 2 + reg(i);
end
end

function off = blk_offset(reg)
% 1=A 2=B 3=C 4=C' 5=D, 0 = not a valid block
g = [1 0 1 1 0 1 1 1 0 0 1];
r = reg;
for i = 1:16
    if r(i) == 1
        r(i:i+10) = mod(r(i:i+10) + g, 2);
    end
end
s = 0;
for i = 17:26
    s = s * 2 + r(i);
end
O = [252 408 360 848 436];
off = 0;
for k = 1:5
    if s == O(k), off = k; end
end
end

function [grp, gvalid, alert_l] = store(grp, gvalid, alert_l, off, info, my_district, slot)
key = off; if off == 4, key = 3; end
if key == 1, gvalid(:) = false; end
grp(slot(key)) = info; gvalid(slot(key)) = true;
if key == 5
    if all(gvalid)
        gtype = floor(grp(2) / 4096); ver = mod(floor(grp(2) / 2048), 2);
        if gtype == 9 && ver == 0 && (grp(3) == my_district || grp(3) == 65535)
            alert_l = true;
        end
    end
    gvalid(:) = false;
end
end
