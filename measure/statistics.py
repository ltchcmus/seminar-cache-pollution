"""Deterministic evaluation conventions; no rounding before presentation."""
import math


def number(value, *, signed=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite numeric observation")
    if value < 0 and not signed:
        raise ValueError("negative unsigned observation")
    return value


def quantile(values, p):
    """Hyndman–Fan Type 7: h=(n-1)*p, linear interpolation."""
    if not 0 <= p <= 1:
        raise ValueError("invalid quantile")
    x = sorted(number(v, signed=True) for v in values)
    if not x:
        return None
    h = (len(x)-1)*p
    lo, hi = math.floor(h), math.ceil(h)
    return x[lo] + (x[hi]-x[lo])*(h-lo)


def describe(values, *, signed=False):
    values = list(values)
    x = sorted(number(v, signed=signed) for v in values if v is not None)
    q1, q3 = quantile(x, .25), quantile(x, .75)
    return dict(n_total=len(values), n=len(x), n_missing=len(values)-len(x),
                median=quantile(x, .5), minimum=min(x) if x else None,
                maximum=max(x) if x else None, q1=q1, q3=q3,
                iqr=q3-q1 if x else None, spread=max(x)-min(x) if x else None)


def nearest_rank(values, p):
    if not 0 < p <= 1:
        raise ValueError("invalid percentile")
    x = sorted(number(v) for v in values)
    return x[max(0, math.ceil(len(x)*p)-1)] if x else None


def ratio(n, d, scale=1):
    return n/d*scale if d else None


def difference(baseline, change, *, rate=False):
    if baseline is None or change is None:
        return dict(delta=None, percentage_points=None, relative_change_pct=None, reduction_pct=None)
    number(baseline); number(change)
    return dict(delta=change-baseline, percentage_points=100*(change-baseline) if rate else None,
                relative_change_pct=ratio(change-baseline, baseline, 100),
                reduction_pct=ratio(baseline-change, baseline, 100))
