% trimmean - MATLAB-compatible shim for Octave, vector input only (as openibis uses it).
% MATLAB semantics (documented): NaNs are treated as missing and removed; k = n*percent/200
% values are removed from each end, with k rounded to the nearest integer (flag 'round').
function y = trimmean(x, percent)
  x = sort(x(~isnan(x(:))));
  n = numel(x);
  if n == 0, y = NaN; return; end
  k = round(n * percent / 200);
  y = mean(x(k+1:n-k));
end
