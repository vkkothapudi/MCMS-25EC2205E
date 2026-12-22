%% RDS-Wake: disaster-alert FM receiver, MATLAB simulation (no hardware)
% Project 1, 25EC2205E Modern Communication Systems, KL University.
%
% Run this script from the folder that holds rdswake_run.m.
% No toolbox is needed. Tested in GNU Octave 8; written for MATLAB R2016b+.
%
% Part A  one run with plots (spectrum, RDS constellation, wake timeline)
% Part B  district filter check (receiver in another district stays silent)
% Part C  RQ1 sweep: wake period vs average current and alert latency
% Part D  RQ2 sweep: signal quality (CNR) vs missed alerts
% Change the numbers in each part to answer your own questions.

clear; close all; clc;
is_octave = exist('OCTAVE_VERSION', 'builtin') > 0;

%% Part A: one run
cfg = struct('cnr_db', 20, 'period_s', 5, 'window_s', 0.5, ...
             'duration_s', 20, 'alert_start_s', 8);
r = rdswake_run(cfg);

figure('Name', 'RDS-Wake: one run', 'Position', [80 80 1100 750]);
subplot(2, 2, 1);
x = r.mpx_snip; N = numel(x);
w = 0.5 - 0.5 * cos(2*pi*(0:N-1)'/N);
X = 20*log10(abs(fft(x .* w)) / sum(w) + 1e-12);
fx = (0:N-1) * r.fs_mpx / N;
plot(fx(1:N/2) / 1e3, X(1:N/2)); grid on;
xlabel('Frequency (kHz)'); ylabel('Level (dB)');
title('Received MPX: audio, 19 kHz pilot, 57 kHz RDS'); xlim([0 70]);

subplot(2, 2, 2);
z = r.z_snip;
plot(real(z), imag(z), '.', 'MarkerSize', 4); axis equal; grid on;
xlabel('In-phase'); ylabel('Quadrature');
title('RDS baseband after phase correction');

subplot(2, 1, 2);
stairs(r.awake_t, r.awake, 'LineWidth', 1); hold on;
stairs(r.awake_t, 1.1 * r.alert_flag, 'r', 'LineWidth', 2);
plot([cfg.alert_start_s cfg.alert_start_s], [0 1.2], 'k--');
ylim([-0.1 1.3]); grid on; xlabel('Time (s)');
legend('receiver awake', 'alert latched', 'station starts alert', 'Location', 'northwest');
title(sprintf('Wake timeline: latency %.2f s, standby current %.2f mA', r.latency_s, r.i_avg_ma));

%% Part B: district filter (receiver set to another district)
cfgB = cfg; cfgB.my_district = hex2dec('0B01'); cfgB.keep_signals = false;
rB = rdswake_run(cfgB);
fprintf('\nPart B: receiver in district 0x0B01, alert sent to 0x0A07 -> detected = %d (should be 0)\n\n', rB.detected);

%% Part C: RQ1, wake period vs current and latency (CNR 20 dB)
periods = [2 5 10 20];
trials = 3;                      % raise to 10 or more for your report
lat = nan(numel(periods), trials); cur = lat;
for i = 1:numel(periods)
    for k = 1:trials
        c = struct('cnr_db', 20, 'period_s', periods(i), 'window_s', 0.5, ...
                   'keep_signals', false, 'verbose', false, 'seed', 10*i + k);
        c.alert_start_s = 3 + rand * periods(i);   % alert at a random moment
        c.duration_s = c.alert_start_s + 2 * periods(i) + 5;
        q = rdswake_run(c);
        lat(i, k) = q.latency_s; cur(i, k) = q.i_avg_ma;
        fprintf('RQ1 period %4.1f s trial %d: latency %.2f s, Iavg %.2f mA\n', ...
                periods(i), k, q.latency_s, q.i_avg_ma);
    end
end
figure('Name', 'RQ1');
subplot(1, 2, 1); semilogy(periods, mean(cur, 2), 'o-'); grid on;
xlabel('Wake period (s)'); ylabel('Average standby current (mA)'); title('Current vs wake period');
subplot(1, 2, 2); plot(periods, mean(lat, 2, 'omitnan'), 'o-'); grid on;
xlabel('Wake period (s)'); ylabel('Mean alert latency (s)'); title('Latency vs wake period');

%% Part D: RQ2, CNR vs missed alert (period 10 s, window 0.5 s)
cnrs = [8 10 12 14 16 20];
miss = zeros(size(cnrs));
for i = 1:numel(cnrs)
    for k = 1:trials
        c = struct('cnr_db', cnrs(i), 'period_s', 10, 'window_s', 0.5, ...
                   'keep_signals', false, 'verbose', false, 'seed', 100*i + k);
        c.alert_start_s = 3 + rand * 10; c.duration_s = c.alert_start_s + 30;
        q = rdswake_run(c);
        miss(i) = miss(i) + ~q.detected / trials;
    end
    fprintf('RQ2 CNR %4.1f dB: missed-alert fraction %.2f\n', cnrs(i), miss(i));
end
figure('Name', 'RQ2'); plot(cnrs, miss, 'o-'); grid on; ylim([-0.05 1.05]);
xlabel('Channel CNR in 200 kHz (dB)'); ylabel('Fraction of alerts missed');
title('Missed alerts vs signal quality');
