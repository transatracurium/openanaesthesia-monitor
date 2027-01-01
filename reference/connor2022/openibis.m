% openibis.m - Connor CW. Open reimplementation of the BIS algorithms for depth of
% anesthesia. Anesth Analg 2022;135:855-64. doi:10.1213/ANE.0000000000006119. Table, lines 1-64.
% Code lines transcribed verbatim from the published Table (11/12 Dec 2026) for
% academic use with citation, as the author permits (email, 12 Dec 2026). The original
% line-by-line comments are omitted; nothing else is changed. Line numbers in the
% published Table are given in the trailing comments for checking.
% Not covered by this repository's GPL: see NOTICE.md in this folder. Cite the paper above.
function depthOfAnesthesia = openibis(eeg)                                      % 1
[Fs,stride]       = deal(128,0.5);                                              % 2
[BSRmap,BSR]      = suppression(eeg,Fs,stride);                                 % 3
components        = logPowerRatios(eeg,Fs,stride,BSRmap);                       % 4
depthOfAnesthesia = mixer(components,BSR);                                      % 5

function [BSRmap,BSR] = suppression(eeg,Fs,stride)                             % 6
[N,nStride]     = nEpochs(eeg,Fs,stride);                                       % 7
BSRmap          = zeros(N,1);                                                   % 8
for n = 1:N                                                                     % 9
    x           = segment(eeg,n+6.5,2,nStride);                                 % 10
    BSRmap(n)   = all(abs(x - baseline(x)) <= 5);                               % 11
end                                                                             % 12
BSR             = 100 * movmean(BSRmap,[(63/stride)-1,0]);                      % 13

function components = logPowerRatios(eeg,Fs,stride,BSRmap)                     % 14
[N,nStride]          = nEpochs(eeg,Fs,stride);                                  % 15
[B,A]                = butter(2,0.65/(Fs/2),'high');                            % 16
eegHiPassFiltered    = filter(B,A,eeg);                                         % 17
psd                  = nan(N,4*nStride/2);                                      % 18
suppressionFilter    = piecewise(0:0.5:63.5,[0,3,6],[0,0.25,1]).^2;             % 19
components           = nan(N,3);                                                % 20
for n = 1:N                                                                     % 21
    if isNotBurstSuppressed(BSRmap,n,4)                                         % 22
        psd(n,:) = powerSpectralDensity(segment(eegHiPassFiltered,n+4,4,nStride)); % 23
        if sawtoothDetector(segment(eeg,n+4,4,nStride),nStride)                 % 24
            psd(n,:) = suppressionFilter .* psd(n,:);                           % 25
        end                                                                     % 26
    end                                                                         % 27
    thirtySec       = timeRange(30,n,stride);                                   % 28
    vhighPowerConc  = sqrt(mean(psd(thirtySec,bandRange(39.5,46.5,0.5)).*psd(thirtySec,bandRange(40,47,0.5)),2)); % 29
    wholePowerConc  = sqrt(mean(psd(thirtySec,bandRange( 0.5,46.5,0.5)).*psd(thirtySec,bandRange( 1,47,0.5)),2)); % 30
    midBandPower    = prctmean(nanmean(10*log10(psd(thirtySec,bandRange(11,20,0.5))),1),50,100); % 31
    components(n,1) = meanBandPower(psd(thirtySec,:),30,47,0.5) - midBandPower; % 32
    components(n,2) = trimmean(10*log10(vhighPowerConc./wholePowerConc),50);    % 33
    components(n,3) = meanBandPower(psd(thirtySec,:),0.5,4,0.5) - midBandPower; % 34
end                                                                             % 35

function y = powerSpectralDensity(x)                                            % 36
f = fft(blackman(length(x)) .* (x - baseline(x)));                              % 37
y = 2*abs(f(1:length(x)/2)').^2 / (length(x)*sum(blackman(length(x)).^2));      % 38

function y = sawtoothDetector(eeg,nStride)                                      % 39
saw = [zeros(1,nStride-5) 1:5]'; saw = (saw-mean(saw))/std(saw,1);              % 40
r   = 1:(length(eeg)-length(saw));                                              % 41
v   = movvar(eeg,[0 length(saw)-1],1);                                          % 42
m   = ([conv(eeg,flipud(saw),'valid') conv(eeg,saw,'valid')]/length(saw)).^2;   % 43
y   = max([(v(r)>10).*m(r,1)./v(r) ; (v(r)>10).*m(r,2)./v(r)]) > 0.63;          % 44

function y = mixer(components,BSR)                                              % 45
sedationScore = scurve(components(:,1),104.4,49.4,-13.9,5.29);                  % 46
generalScore  = piecewise(components(:,2),[-60.89,-30],[-40,43.1]);             % 47
generalScore  = generalScore + scurve(components(:,2),61.3,72.6,-24.0,3.55).*(components(:,2)>=-30); % 48
bsrScore      = piecewise(BSR,[0,100],[50,0]);                                  % 49
generalWeight = piecewise(components(:,3),[0,5],[0.5,1]) .* (generalScore<sedationScore); % 50
bsrWeight     = piecewise(BSR,[10,50],[0,1]);                                   % 51
x = (sedationScore .* (1-generalWeight)) + (generalScore .* generalWeight);     % 52
y = piecewise(x,[-40,10,97,110],[0,10,97,100]).*(1-bsrWeight) + bsrScore.*bsrWeight; % 53

% --- Helper functions. ---

function [N,nStride] = nEpochs(eeg,Fs,stride), nStride = Fs*stride; N=floor((length(eeg)-Fs)/nStride)-10; % 54
function y = meanBandPower(psd,from,to,bins),  v = psd(:,bandRange(from,to,bins)); y = mean(10*log10(v(~isnan(v)))); % 55
function y = bandRange(from,to,bins),          y = ((from/bins):(to/bins))+1;   % 56
function y = baseline(x),                      v = (1:length(x))'.^(0:1); y = v * (v\x); % 57
function y = bound(x,lowerBound,upperBound),   y = min(max(x,lowerBound),upperBound); % 58
function y = segment(eeg,from,number,nStride), y = eeg(from*nStride+(1:number*nStride)); % 59
function y = isNotBurstSuppressed(BSRmap,n,p), y = ~((n<p) || any(BSRmap(n+((1-p):0)))); % 60
function y = timeRange(seconds,n,stride),      y = max(1,n-(seconds/stride)+1):n; % 61
function y = prctmean(x,lo,hi),                v = prctile(x,[lo hi]); y = mean(x(x>=v(1) & x<=v(2))); % 62
function y = piecewise(x,xp,yp),               y = interp1(xp,yp,bound(x,xp(1),xp(end))); % 63
function y = scurve(x,Eo,Emax,x50,xwidth),     y = Eo - Emax./(1+exp((x-x50)/xwidth)); % 64
