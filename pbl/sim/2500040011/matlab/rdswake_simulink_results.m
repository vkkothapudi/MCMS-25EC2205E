function r = rdswake_simulink_results(simOut)
%RDSWAKE_SIMULINK_RESULTS  Results of one run of rdswake_sim.slx:
%alert latency, standby duty cycle, average current, plus plots.
%   simOut = sim('rdswake_sim');  r = rdswake_simulink_results(simOut);
getv = @(name) local_get(simOut, name);
aw = getv('rx_awake'); al = getv('rx_alert'); mpx = getv('rx_mpx');
ALERT_START = evalin('base', 'ALERT_START');
I_ON_MA = evalin('base', 'I_ON_MA'); I_SLEEP_UA = evalin('base', 'I_SLEEP_UA');
fs = 19000; t = (0:numel(aw) - 1)' / fs;
ka = find(al > 0.5, 1);
r.detected = ~isempty(ka);
if r.detected
    r.latency_s = t(ka) - ALERT_START; pre = 1:ka;
else
    r.latency_s = NaN; pre = 1:numel(aw);
end
r.duty = mean(aw(pre));
r.i_avg_ma = r.duty * I_ON_MA + (1 - r.duty) * I_SLEEP_UA / 1000;
fprintf('alert detected: %d   latency: %.3f s   standby duty: %.4f   average current: %.3f mA\n', ...
    r.detected, r.latency_s, r.duty, r.i_avg_ma);

figure('Name', 'RDS-Wake Simulink results');
subplot(2, 1, 1);
N = numel(mpx); w = 0.5 - 0.5 * cos(2*pi*(0:N-1)'/N);
X = 20*log10(abs(fft(mpx(:) .* w)) / sum(w) + 1e-12); f = (0:N-1) * 228000 / N;
plot(f(1:floor(N/2)) / 1e3, X(1:floor(N/2))); grid on; xlim([0 70]);
xlabel('Frequency (kHz)'); ylabel('Level (dB)'); title('Received MPX spectrum (last 65536 samples)');
subplot(2, 1, 2);
stairs(t, aw); hold on; stairs(t, 1.1 * al, 'r', 'LineWidth', 2);
plot([ALERT_START ALERT_START], [0 1.2], 'k--'); ylim([-0.1 1.3]); grid on;
xlabel('Time (s)'); legend('awake', 'alert latched', 'alert starts');
title(sprintf('Latency %.2f s, standby current %.2f mA', r.latency_s, r.i_avg_ma));
end

function v = local_get(simOut, name)
try
    v = simOut.get(name);
catch
    v = evalin('base', name);
end
if isempty(v), v = evalin('base', name); end
v = double(v(:));
end
