function build_rdswake_simulink(run_now)
%BUILD_RDSWAKE_SIMULINK  Builds the Simulink model rdswake_sim.slx for
%Project 1 (RDS-Wake). Only base Simulink blocks are used: no DSP System,
%Communications or other toolboxes are needed.
%
%   build_rdswake_simulink        build and save the model, then open it
%   build_rdswake_simulink(true)  build, then run it and show the results
%
% Model layout (left to right):
%   RDS encoder (MATLAB Function) -> 2.4 kHz FIR -> x 57 kHz sine
%   + 19 kHz pilot + band-limited "programme audio"     = MPX at 228 kHz
%   -> Rate Transition to 456 kHz -> FIR -> Discrete-Time Integrator (FM)
%   -> cos / sin -> + Gaussian noise on I and Q           = noisy channel
%   -> FM discriminator (MATLAB Function) -> FIR -> Rate Transition 228 kHz
%   -> x cos/-sin 57 kHz -> 2.6 kHz FIRs -> Rate Transition 19 kHz
%   -> RDS-Wake receiver (MATLAB Function) -> Scope, XY Graph, To Workspace
%
% Settings live in rdswake_params.m (run automatically before each run).

if nargin < 1, run_now = false; end
here = fileparts(mfilename('fullpath'));
addpath(here); addpath(fullfile(here, 'simulink_blocks'));
mdl = 'rdswake_sim';
if bdIsLoaded(mdl), close_system(mdl, 0); end
if exist(fullfile(here, [mdl '.slx']), 'file'), delete(fullfile(here, [mdl '.slx'])); end
new_system(mdl);
evalin('base', 'rdswake_params');

set_param(mdl, 'InitFcn', 'rdswake_params;', 'SolverType', 'Fixed-step', ...
    'Solver', 'FixedStepDiscrete', 'FixedStep', 'auto', 'StopTime', 'STOP_S');
try, set_param(mdl, 'EnableMultiTasking', 'off'); catch, end
try, set_param(mdl, 'ReturnWorkspaceOutputs', 'on'); catch, end

% ---------- helpers ----------
P = @(x, y, w, h) [x, y, x + w, y + h];
    function b = add(lib, name, pos, varargin)
        b = [mdl '/' name];
        add_block(lib, b, 'Position', pos, varargin{:});
    end
    function mfun(name, pos, file)
        add('simulink/User-Defined Functions/MATLAB Function', name, pos);
        ch = find(sfroot, '-isa', 'Stateflow.EMChart', 'Path', [mdl '/' name]);
        ch.Script = fileread(fullfile(here, 'simulink_blocks', file));
    end
    function wire(a, b)
        add_line(mdl, a, b, 'autorouting', 'on');
    end
FIR = 'simulink/Discrete/Discrete FIR Filter';
SINE = 'simulink/Sources/Sine Wave';
RT = 'simulink/Signal Attributes/Rate Transition';
CONST = 'simulink/Sources/Constant';

% ---------- transmitter (228 kHz) ----------
add('simulink/Sources/Digital Clock', 'Clock 228k', P(20, 40, 60, 30), 'SampleTime', 'TS_MPX');
add(CONST, 'TX district', P(20, 90, 80, 30), 'Value', 'TX_DISTRICT');
add(CONST, 'Alert start', P(20, 140, 80, 30), 'Value', 'ALERT_START');
mfun('RDS encoder', P(150, 40, 130, 130), 'rds_encoder_blk.m');
add(FIR, 'RDS shaping 2.4k', P(320, 90, 110, 40), 'Coefficients', 'H_RDS');
add(SINE, 'Subcarrier 57k', P(320, 170, 110, 40), 'SineType', 'Time based', ...
    'Amplitude', '0.04', 'Frequency', '2*pi*57000', 'SampleTime', 'TS_MPX');
add('simulink/Math Operations/Product', 'RDS mixer', P(470, 100, 40, 80));
add(SINE, 'Pilot 19k', P(470, 220, 110, 40), 'SineType', 'Time based', ...
    'Amplitude', '0.09', 'Frequency', '2*pi*19000', 'SampleTime', 'TS_MPX');
add('simulink/Sources/Random Number', 'Programme audio', P(20, 300, 90, 40), ...
    'Mean', '0', 'Variance', '1', 'Seed', '7', 'SampleTime', 'TS_MPX');
add(FIR, 'Audio 15k', P(150, 300, 100, 40), 'Coefficients', 'H_AUD');
add('simulink/Math Operations/Gain', 'Audio level', P(280, 300, 70, 40), 'Gain', '0.75/0.35');
add('simulink/Discontinuities/Saturation', 'Audio limiter', P(380, 300, 70, 40), ...
    'UpperLimit', '0.75', 'LowerLimit', '-0.75');
add('simulink/Math Operations/Sum', 'MPX sum', P(620, 140, 40, 120), 'Inputs', '+++');
wire('Clock 228k/1', 'RDS encoder/1');
wire('TX district/1', 'RDS encoder/2');
wire('Alert start/1', 'RDS encoder/3');
wire('RDS encoder/1', 'RDS shaping 2.4k/1');
wire('RDS shaping 2.4k/1', 'RDS mixer/1');
wire('Subcarrier 57k/1', 'RDS mixer/2');
wire('Programme audio/1', 'Audio 15k/1');
wire('Audio 15k/1', 'Audio level/1');
wire('Audio level/1', 'Audio limiter/1');
wire('Audio limiter/1', 'MPX sum/1');
wire('Pilot 19k/1', 'MPX sum/2');
wire('RDS mixer/1', 'MPX sum/3');

% ---------- FM modulator and channel (456 kHz) ----------
add(RT, 'To 456k', P(700, 180, 50, 40), 'OutPortSampleTime', 'TS_RF');
add(FIR, 'Interp filter', P(780, 180, 90, 40), 'Coefficients', 'H_INT');
add('simulink/Discrete/Discrete-Time Integrator', 'FM integrator', P(900, 180, 80, 40), ...
    'gainval', '2*pi*FM_DEV', 'IntegratorMethod', 'Integration: Forward Euler', ...
    'SampleTime', 'TS_RF');
add('simulink/Math Operations/Trigonometric Function', 'cos', P(1010, 140, 50, 40), 'Operator', 'cos');
add('simulink/Math Operations/Trigonometric Function', 'sin', P(1010, 230, 50, 40), 'Operator', 'sin');
add('simulink/Sources/Random Number', 'Noise I', P(1010, 60, 70, 40), ...
    'Mean', '0', 'Variance', 'NOISE_VAR', 'Seed', '11', 'SampleTime', 'TS_RF');
add('simulink/Sources/Random Number', 'Noise Q', P(1010, 300, 70, 40), ...
    'Mean', '0', 'Variance', 'NOISE_VAR', 'Seed', '12', 'SampleTime', 'TS_RF');
add('simulink/Math Operations/Sum', 'Add noise I', P(1110, 120, 30, 40), 'Inputs', '++');
add('simulink/Math Operations/Sum', 'Add noise Q', P(1110, 250, 30, 40), 'Inputs', '++');
wire('MPX sum/1', 'To 456k/1');
wire('To 456k/1', 'Interp filter/1');
wire('Interp filter/1', 'FM integrator/1');
wire('FM integrator/1', 'cos/1');
wire('FM integrator/1', 'sin/1');
wire('cos/1', 'Add noise I/1');
wire('Noise I/1', 'Add noise I/2');
wire('sin/1', 'Add noise Q/1');
wire('Noise Q/1', 'Add noise Q/2');

% ---------- FM receiver ----------
mfun('FM discriminator', P(1180, 160, 110, 80), 'fm_discriminator_blk.m');
add(FIR, 'Decimation filter', P(1320, 180, 90, 40), 'Coefficients', 'H_INT');
add(RT, 'To 228k', P(1440, 180, 50, 40), 'OutPortSampleTime', 'TS_MPX');
add(SINE, 'LO cos 57k', P(1440, 60, 90, 40), 'SineType', 'Time based', ...
    'Amplitude', '1', 'Frequency', '2*pi*57000', 'Phase', 'pi/2', 'SampleTime', 'TS_MPX');
add(SINE, 'LO -sin 57k', P(1440, 300, 90, 40), 'SineType', 'Time based', ...
    'Amplitude', '-1', 'Frequency', '2*pi*57000', 'SampleTime', 'TS_MPX');
add('simulink/Math Operations/Product', 'Mix I', P(1570, 110, 40, 60));
add('simulink/Math Operations/Product', 'Mix Q', P(1570, 230, 40, 60));
add(FIR, 'RDS filter I', P(1640, 120, 100, 40), 'Coefficients', 'H_XL');
add(FIR, 'RDS filter Q', P(1640, 240, 100, 40), 'Coefficients', 'H_XL');
add(RT, 'To 19k I', P(1770, 120, 50, 40), 'OutPortSampleTime', 'TS_RDS');
add(RT, 'To 19k Q', P(1770, 240, 50, 40), 'OutPortSampleTime', 'TS_RDS');
wire('Add noise I/1', 'FM discriminator/1');
wire('Add noise Q/1', 'FM discriminator/2');
wire('FM discriminator/1', 'Decimation filter/1');
wire('Decimation filter/1', 'To 228k/1');
wire('To 228k/1', 'Mix I/1');
wire('LO cos 57k/1', 'Mix I/2');
wire('To 228k/1', 'Mix Q/1');
wire('LO -sin 57k/1', 'Mix Q/2');
wire('Mix I/1', 'RDS filter I/1');
wire('Mix Q/1', 'RDS filter Q/1');
wire('RDS filter I/1', 'To 19k I/1');
wire('RDS filter Q/1', 'To 19k Q/1');

% ---------- RDS-Wake receiver (19 kHz) ----------
add(CONST, 'Wake period', P(1770, 330, 80, 30), 'Value', 'PERIOD_S');
add(CONST, 'Listen window', P(1770, 380, 80, 30), 'Value', 'WINDOW_S');
add(CONST, 'My district', P(1770, 430, 80, 30), 'Value', 'MY_DISTRICT');
mfun('RDS-Wake receiver', P(1890, 120, 150, 330), 'rdswake_rx_blk.m');
wire('To 19k I/1', 'RDS-Wake receiver/1');
wire('To 19k Q/1', 'RDS-Wake receiver/2');
wire('Wake period/1', 'RDS-Wake receiver/3');
wire('Listen window/1', 'RDS-Wake receiver/4');
wire('My district/1', 'RDS-Wake receiver/5');

add('simulink/Sinks/Scope', 'Wake timeline', P(2120, 120, 50, 120), 'NumInputPorts', '3');
wire('RDS-Wake receiver/1', 'Wake timeline/1');
wire('RDS-Wake receiver/2', 'Wake timeline/2');
wire('RDS-Wake receiver/3', 'Wake timeline/3');
try
    add('simulink/Sinks/XY Graph', 'RDS constellation', P(2120, 300, 60, 60));
    try, set_param([mdl '/RDS constellation'], 'xmin', '-0.05', 'xmax', '0.05', 'ymin', '-0.05', 'ymax', '0.05'); catch, end
    wire('RDS-Wake receiver/4', 'RDS constellation/1');
    wire('RDS-Wake receiver/5', 'RDS constellation/2');
catch err
    warning('XY Graph not added (%s). Connect outputs 4 and 5 to any XY scope.', err.message);
end
add('simulink/Sinks/To Workspace', 'Log awake', P(2220, 100, 90, 30), ...
    'VariableName', 'rx_awake', 'SaveFormat', 'Array', 'MaxDataPoints', 'inf');
add('simulink/Sinks/To Workspace', 'Log alert', P(2220, 160, 90, 30), ...
    'VariableName', 'rx_alert', 'SaveFormat', 'Array', 'MaxDataPoints', 'inf');
add('simulink/Sinks/To Workspace', 'Log MPX', P(1440, 400, 90, 30), ...
    'VariableName', 'rx_mpx', 'SaveFormat', 'Array', 'MaxDataPoints', '65536');
wire('RDS-Wake receiver/1', 'Log awake/1');
wire('RDS-Wake receiver/2', 'Log alert/1');
wire('To 228k/1', 'Log MPX/1');

add('simulink/Sinks/Display', 'Alert lamp', P(2220, 220, 60, 30));
wire('RDS-Wake receiver/2', 'Alert lamp/1');

% short notes on the diagram
try
    add_block('built-in/Note', [mdl '/RDS-Wake: alert FM receiver. Settings in rdswake_params.m'], ...
        'Position', [20 470]);
catch
end

save_system(mdl, fullfile(here, [mdl '.slx']));
open_system(mdl);
fprintf('Saved %s. Press Run (or call build_rdswake_simulink(true)).\n', fullfile(here, [mdl '.slx']));

if run_now
    simOut = sim(mdl);
    rdswake_simulink_results(simOut);
end
end
