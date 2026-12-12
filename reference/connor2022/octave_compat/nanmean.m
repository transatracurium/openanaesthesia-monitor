% nanmean - MATLAB-compatible shim for Octave (Octave's statistics 1.6.3 lacks it).
% Mean ignoring NaN along dimension dim (default: first non-singleton). All-NaN -> NaN.
function y = nanmean(x, dim)
  if nargin < 2
    dim = find(size(x) ~= 1, 1); if isempty(dim), dim = 1; end
  end
  ok = ~isnan(x);
  x(~ok) = 0;
  y = sum(x, dim) ./ sum(ok, dim);
end
