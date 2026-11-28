"""Corresponding-window matched-control recovery, independent of producer."""
from measure.statistics import describe, number


def recover(windows, control, *, window_size, identity=None, control_identity=None):
    if window_size not in (200, 1000):
        raise ValueError("invalid frozen window size")
    if len(windows) != 30 or any(not 0 <= number(v) <= 1 for v in windows):
        raise ValueError("expected 30 valid post windows")
    if control is None:
        return dict(recovery_requests=None, recovery_censored=None, censor_limit=30*window_size,
                    status="unavailable", zero_control_windows=[], post_window_hit_rate_gaps_pp=[], reason="missing matched control")
    if identity != control_identity or len(control) != 30 or any(not 0 <= number(v) <= 1 for v in control):
        raise ValueError("mismatched control")
    streak = 0
    end = None
    for i, (value, reference) in enumerate(zip(windows, control, strict=True)):
        streak = streak+1 if value >= .95*reference else 0
        if streak == 3:
            end = (i+1)*window_size
            break
    return dict(recovery_requests=end, recovery_censored=end is None, censor_limit=30*window_size,
                status="censored" if end is None else "recovered", zero_control_windows=[i for i,v in enumerate(control) if v == 0],
                post_window_hit_rate_gaps_pp=[100*(v-c) for v,c in zip(windows,control,strict=True)],
                reason="zero control implies trivial zero threshold" if 0 in control else "")


def summarize(rows):
    rows = list(rows)
    recovered = [r['recovery_requests'] for r in rows if r['status'] == 'recovered']
    censored = sum(r['status'] == 'censored' for r in rows)
    available = len(recovered)+censored
    return dict(total_runs=len(rows), recovered_runs=len(recovered), censored_runs=censored,
                unavailable_runs=len(rows)-available, recovery_rate=len(recovered)/available if available else None,
                conditional_recovered=describe(recovered), denominator="runs with matched controls")
