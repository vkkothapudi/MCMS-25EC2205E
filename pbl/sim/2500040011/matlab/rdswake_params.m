%RDSWAKE_PARAMS  Parameters for the Simulink model rdswake_sim.slx.
% The model runs this script before every simulation (InitFcn callback).
% To change a setting, type it in the Command Window before pressing Run,
% for example:   CNR_DB = 12; PERIOD_S = 10;
% Values you have already set are kept; missing ones get the defaults below.

if ~exist('CNR_DB', 'var'),      CNR_DB = 20;               end  % channel CNR in 200 kHz, dB
if ~exist('PERIOD_S', 'var'),    PERIOD_S = 5;              end  % receiver wake period, s
if ~exist('WINDOW_S', 'var'),    WINDOW_S = 0.5;            end  % listen window per wake, s
if ~exist('TX_DISTRICT', 'var'), TX_DISTRICT = hex2dec('0A07'); end  % district in the alert
if ~exist('MY_DISTRICT', 'var'), MY_DISTRICT = hex2dec('0A07'); end  % district of this receiver
if ~exist('ALERT_START', 'var'), ALERT_START = 8;           end  % station starts alert, s
if ~exist('STOP_S', 'var'),      STOP_S = 16;               end  % simulated time, s
if ~exist('I_ON_MA', 'var'),     I_ON_MA = 20;              end  % receiver current awake, mA (from your IC datasheet)
if ~exist('I_SLEEP_UA', 'var'),  I_SLEEP_UA = 10;           end  % current asleep, uA (from your datasheet)

% fixed by the RDS / FM broadcast standards
TS_RF  = 1 / 456000;     % complex RF baseband rate
TS_MPX = 1 / 228000;     % stereo multiplex (MPX) rate
TS_RDS = 1 / 19000;      % RDS baseband rate after decimation (16 samples per bit)
FM_DEV = 75000;          % peak FM deviation, Hz

% noise per I and Q branch: carrier amplitude 1, CNR measured in 200 kHz
NOISE_VAR = 10^(-CNR_DB / 10) * (456000 / 200e3) / 2;

% low-pass FIR filters (Hamming-windowed sinc, unity gain at DC)
firwin_ = @(N, wc) (wc * [ones(1, (N-1)/2), 1, ones(1, (N-1)/2)] ...
    .* (sin(pi * wc * ((0:N-1) - (N-1)/2) + eps) ./ (pi * wc * ((0:N-1) - (N-1)/2) + eps)) ...
    .* (0.54 - 0.46 * cos(2 * pi * (0:N-1) / (N-1))));
H_RDS = firwin_(255, 2400 / 114000);   H_RDS = H_RDS / sum(H_RDS);   % RDS shaping, 2.4 kHz
H_AUD = firwin_(127, 15000 / 114000);  H_AUD = H_AUD / sum(H_AUD);   % programme audio, 15 kHz
H_INT = firwin_(63, 100000 / 228000);  H_INT = H_INT / sum(H_INT);   % 100 kHz at 456 kHz
H_XL  = firwin_(301, 2600 / 114000);   H_XL  = H_XL  / sum(H_XL);    % RDS channel, 2.6 kHz
clear firwin_
