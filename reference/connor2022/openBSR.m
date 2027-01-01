% openBSR.m - Connor CW. OpenBSR: an open algorithm for burst suppression rate concordant
% with the BIS monitor. Anesth Analg 2025;140:220-3. doi:10.1213/ANE.0000000000007141.
% Table 1, lines 1-34. Code lines transcribed verbatim from the author manuscript
% (PMC11649468) on 13 Dec 2026, for academic use with citation as the author permits
% (email, 12 Dec 2026). The original comments are omitted; nothing else is changed.
% Published line numbers are in the trailing comments for proof-reading.
% Not covered by this repository's GPL: see NOTICE.md in this folder. Cite the paper above.
function [BSR,BSRmap] = openBSR(eeg)                                            % 1
[Fs,stride] = deal(128,0.5);                                                    % 2
[N,nStride] = nEpochs(eeg,Fs,stride);                                           % 3
[loBand,hiBand,refBand,refTrend] = deal(zeros(N,1));                            % 4
dBref = 20 * log10(5.0);                                                        % 5
for n = 1:N                                                                     % 6
    psd          = powerSpectralDensity(segment(eeg,n+6.5,2,nStride),3);        % 7
    hiBand(n)    = totalPower(psd,31,47,1);                                     % 8
    loBand(n)    = totalPower(psd, 1,30,1);                                     % 9
    refBand(n)   = 19;                                                          % 10
    if loBand(n) - hiBand(n) > 15                                               % 11
        refBand(n) = bound(totalPower(psd,1,20,1),19,23);                       % 12
    end                                                                         % 13
    refTrend(n)  = prctile(refBand(timeRange(1200,n,stride)),95);               % 14
end                                                                             % 15
hiBand = max(hiBand,piecewise(refTrend,[19 23],[-16 -14]));                     % 16
threshold = dBref * piecewise(refTrend,[19 23],[-0.3 -0.1]);                    % 17
BSRmap    = (loBand+hiBand)/2 < threshold;                                      % 18
BSR       = 100 * movmean(BSRmap,[(63/stride)-1,0]);                            % 19

function y = powerSpectralDensity(x,compressions)                               % 20
for n = 1:compressions                                                          % 21
    base = baseline(x); limit = 7.0*std(x,1);                                   % 22
    x = base + ((1-min(max((x-base)/limit,-1),1).^2).^2).*(x-base);             % 23
end                                                                             % 24
f = fft(blackman(length(x)) .* (x - baseline(x)));                              % 25
y = 2*abs(f(1:length(x)/2)').^2 / (length(x)*sum(blackman(length(x)).^2));      % 26

% --- Helper functions. ---

function [N,nStride] = nEpochs(eeg,Fs,stride), nStride = Fs*stride; N=floor((length(eeg)-Fs)/nStride)-10; % 27
function y = totalPower(psd,from,to,bins),     v = psd(:,bandRange(from,to,bins)); y = 10*log10(sum(v(~isnan(v)))); % 28
function y = bandRange(from,to,bins),          y = ((from/bins):(to/bins))+1;   % 29
function y = baseline(x),                      v = (1:length(x))'.^(0:1); y = v * (v\x); % 30
function y = bound(x,lowerBound,upperBound),   y = min(max(x,lowerBound),upperBound); % 31
function y = segment(eeg,from,number,nStride), y = eeg(from*nStride+(1:number*nStride)); % 32
function y = timeRange(seconds,n,stride),      y = max(1,n-(seconds/stride)+1):n; % 33
function y = piecewise(x,xp,yp),               y = interp1(xp,yp,bound(x,xp(1),xp(end))); % 34
