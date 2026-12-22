function s = rds_encoder_blk(t, district, alert_start)
%RDS_ENCODER_BLK  RDS alert encoder, one sample per call (MATLAB Function block).
%  t           time from a Digital Clock block at 228 kHz (sets the block rate)
%  district    district code sent in alert groups (decimal, e.g. 2567 = 0x0A07)
%  alert_start time the station starts sending alert groups, s
%  s           biphase (Manchester) RDS symbol, +1 or -1
%
%  Normal programme: group 0A. From alert_start on, every 4th group is the
%  alert group 9A: PTY 31 (Alarm), block C = district, block D = alert ID.
persistent bits bi grp e cur
if isempty(bits)
    bits = zeros(1, 104); bi = 105; grp = 0; e = 0; cur = -1;
end
SPB = 192;                         % 228000 / 1187.5 samples per bit
n = round(t * 228000);
k = mod(n, SPB);
if k == 0
    if bi > 104
        if t >= alert_start && mod(grp, 4) == 0
            bits = rds_group(16801, 9*4096 + 1024 + 31*32 + 1, district, 1);
        else
            seg = mod(grp, 4);
            ps = [75 76 85 32 65 76 82 84];          % 'KLU ALRT'
            bits = rds_group(16801, seg, 57549, ps(2*seg + 1)*256 + ps(2*seg + 2));
        end
        grp = grp + 1; bi = 1;
    end
    e = mod(e + bits(bi), 2);      % differential coding
    bi = bi + 1;
    cur = 2*e - 1;
end
if k < SPB/2
    s = cur;
else
    s = -cur;
end
end

function b = rds_group(A, B, C, D)
% offset words A=252 (0x0FC), B=408 (0x198), C=360 (0x168), D=436 (0x1B4)
b = [rds_block(A, 252), rds_block(B, 408), rds_block(C, 360), rds_block(D, 436)];
end

function blk = rds_block(info, offset)
% 16 info bits + (10-bit CRC, g(x) = x^10+x^8+x^7+x^5+x^4+x^3+1) xor offset
g = [1 0 1 1 0 1 1 1 0 0 1];
blk = zeros(1, 26);
for i = 1:16
    blk(i) = mod(floor(info / 2^(16 - i)), 2);
end
reg = blk;
for i = 1:16
    if reg(i) == 1
        reg(i:i+10) = mod(reg(i:i+10) + g, 2);
    end
end
for i = 1:10
    blk(16 + i) = mod(reg(16 + i) + mod(floor(offset / 2^(10 - i)), 2), 2);
end
end
