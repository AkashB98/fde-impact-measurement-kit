"""Sustained adoption: the outcome definition.

An account is sustained-adopted in week w if it was active in at least K of
the last M weeks (K=3, M=4), i.e. sustained[w] = sum(active[w-3..w]) >= 3.
Weeks 0..M-2 have no full trailing window and are marked None (not eligible);
every estimator window in this kit starts at week 3 or later. This is
deliberately NOT first-login or any-activity: a single good week never counts.
"""
K = 3
M = 4


def sustained_series(active):
    out = []
    for w in range(len(active)):
        if w < M - 1:
            out.append(None)
        else:
            out.append(sum(1 for x in active[w - M + 1:w + 1] if x) >= K)
    return out


def mean_rate(accounts, weeks, key="sustained"):
    vals = [a[key][w] for a in accounts for w in weeks if a[key][w] is not None]
    return sum(1 for v in vals if v) / len(vals) if vals else 0.0
