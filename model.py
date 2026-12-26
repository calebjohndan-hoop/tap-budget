"""Chennai reservoir rationing model.   Units: mcft (million cubic feet) and days.   1 mcft = 28.317 million litres.

Daily water balance     S[t+1] = min(K, max(0, S[t] + G[t] - lam*S[t]^(2/3) - R[t]))
Safe draw of a future   r*     = largest constant R that never empties the lakes in that future
Decision                draw as much as possible, such that the draw would have lasted in at least
                        `sure` (75%) of past years. Solution: rank r* and take the right one. Re-plan every 30 days.
Dry day                 a day on which the lakes deliver under 10% of the normal draw D
"""
import numpy as np
import pandas as pd

ML_PER_MCFT = 28.316847
S0 = 3619.0          # storage in the five city lakes reported 26 Dec 2026, mcft
K = 11757.0          # their combined capacity, mcft
D = 35.5             # normal draw, mcft/day (median Jan-May 2026)
LAM = 0.0257         # loss coefficient, fitted from rain-free, inflow-free spells (run_all.py step 1)
CUT_MLD = 1240 - 943.68                       # city-wide supply cut of 10 Dec 2026
CURRENT = D - CUT_MLD / ML_PER_MCFT           # draw if the lakes absorb that whole cut
START, H = (12, 26), 293                      # 26 Dec -> 14 Oct, eve of the next north-east monsoon
YEARS = list(range(2006, 2026))               # 20 complete seasons


def load(path="data/lakes_daily.csv"):
    return pd.read_csv(path, parse_dates=["date"], index_col="date")


def season(df, y, col, h=H):
    a = pd.Timestamp(y - 1, *START)
    return df[col].loc[a:a + pd.Timedelta(days=h - 1)].to_numpy()


def gross_inflow(df, years=YEARS, h=H, lam=LAM):
    """Net inflow from the balance, with that year's own evaporation/seepage added back."""
    g = df.net_inflow_mcft_day + lam * df.storage_mcft ** (2 / 3)
    t = df.assign(g=g)
    return np.array([season(t, y, "g", h) for y in years])


def step(s, g, want, lam=LAM, cap=K):
    avail = np.maximum(0.0, s + g - lam * s ** (2 / 3))
    r = np.minimum(want, avail)
    return r, np.minimum(cap, avail - r)


def simulate(policy, G, s0=S0, d=D, lam=LAM, delay=0, before=CURRENT, replan=30):
    """Run one inflow year. policy(t, S) -> wanted draw. Returns draw per day and storage."""
    n = len(G); S = np.empty(n + 1); R = np.empty(n); S[0] = s0; want = before
    for t in range(n):
        if t >= delay and (t - delay) % replan == 0:
            want = float(np.clip(policy(t, S[t]), 0, d))
        R[t], S[t + 1] = step(S[t], G[t], want, lam)
    return R, S


def safe_draws(G, s, lam=LAM, d=D, reserve=0.0):
    """r* for every row of G, by bisection (all rows at once)."""
    lo = np.zeros(len(G)); hi = np.full(len(G), d)
    for _ in range(16):
        r = (lo + hi) / 2; x = np.full(len(G), float(s)); ok = np.ones(len(G), bool)
        for t in range(G.shape[1]):
            got, x = step(x, G[:, t], r, lam)
            ok &= got >= r - 1e-9
        ok &= x >= reserve
        lo = np.where(ok, r, lo); hi = np.where(ok, hi, r)
    return lo


def flat(r):
    return lambda t, s: r


def best_draw(r_star, sure=0.75):
    """Largest draw that lasts in at least `sure` of the years. A year lasts exactly when draw <= its r*,
    so with n years, ceil(sure*n) must have r* >= draw: take the (n - ceil(sure*n) + 1)-th smallest r*."""
    r = np.sort(r_star); need = int(np.ceil(sure * len(r) - 1e-9))
    return float(r[len(r) - need])


def rule(train, sure=0.75, floor=0.0, **k):
    """At each review: best_draw for the days that are left and the storage that is left.
    floor: never plan to draw less than this share of the normal draw D (0 = no floor)."""
    return lambda t, s: max(floor * D, best_draw(safe_draws(train[:, t:], s, **k), sure))


def spread_evenly():
    """Simple baseline: divide the water in the lakes by the days left. Ignores inflow and losses."""
    return lambda t, s: s / (H - t)


def harm(R, d=D, p=2):
    """Shortage score = sum over days of (1 - R/D)^p. 0 = no shortage, H = no water at all. A second opinion only."""
    return float(np.sum(np.clip(1 - R / d, 0, 1) ** p))


def dry_days(R, d=D, below=0.10):
    """Days on which the lakes deliver under `below` (10% unless stated) of normal."""
    return int(np.sum(R < below * d - 1e-6))


def best_possible(G, s0=S0, d=D, lam=LAM, p=2, ds=40, nr=36):
    """Least harm with perfect knowledge of the year (dynamic program on a storage grid)."""
    grid = np.arange(0, K + ds, ds); V = np.zeros(len(grid)); w = np.linspace(0, d, nr)
    for g in G[::-1]:
        avail = np.maximum(0.0, grid + g - lam * grid ** (2 / 3))
        r = np.minimum(w[:, None], avail)
        V = (np.clip(1 - r / d, 0, 1) ** p + np.interp(np.minimum(K, avail - r), grid, V)).min(0)
    return float(np.interp(s0, grid, V))
