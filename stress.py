"""Harder tests of the plan.   python stress.py   (about half a minute, seed 7). Saves outputs/stress.txt and outputs/best_possible.csv

A  5,000 made-up seasons, some drier than anything on record
B  the best possible plan for those seasons, worked out backwards from October (dynamic programming)
C  a city that reacts the way Chennai did in the past, instead of holding one cut
D  lakes that cannot be drained at full speed when they are low
E  a refinement: plan with the past years most like this one so far
"""
import os
import numpy as np
import pandas as pd
from model import *

df = load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "lakes_daily.csv")); G = gross_inflow(df); n = len(G)
STARTS = list(range(0, H, 30)); LEN = [min(30, H - e) for e in STARTS]; NB = len(STARTS)
GRID = np.r_[0:2000:50, 2000:6000:100, 6000:K + 1:250]


# ---------- A. made-up seasons: nearest-neighbour resampling (Lall and Sharma, 1996)
def next_years(j, i, k=4):
    """The k years most like year i up to month j: closest in rank on this month's inflow and on the running total."""
    m = np.array([[g[e:e + 30].sum() for e in STARTS] for g in G]); c = np.cumsum(m, 1)
    a, b = (pd.Series(x[:, j]).rank().to_numpy() for x in (m, c))
    return np.argsort((a - a[i]) ** 2 + (b - b[i]) ** 2, kind="stable")[:k]


NEXT = [[next_years(j, i) for i in range(n)] for j in range(NB - 1)]


def make_seasons(count=5000, seed=7):
    """Each month is a real month. The next month comes from a year that looked similar so far, so dry spells persist."""
    rng = np.random.default_rng(seed); y = np.empty((count, NB), int); y[:, 0] = rng.integers(0, n, count)
    for j in range(NB - 1): y[:, j + 1] = [NEXT[j][i][c] for i, c in zip(y[:, j], rng.integers(0, 4, count))]
    return y, np.concatenate([np.stack([G[i, e:e + l] for i in y[:, j]]) for j, (e, l) in enumerate(zip(STARTS, LEN))], 1)


# ---------- playing many seasons at once
def play(plan, seasons, limit=None, s0=S0):
    """plan(t, storage, last_draw) -> wanted draw for every season. limit(storage) = most that can be drawn from low lakes."""
    s = np.full(len(seasons), float(s0)); R = np.empty(seasons.shape); w = None
    for t in range(seasons.shape[1]):
        w = plan(t, s, w); R[:, t], s = step(s, seasons[:, t], w if limit is None else np.minimum(w, limit(s)))
    return R


def stats(R):
    dry = (R < .1 * D - 1e-6).sum(1)
    return dict(avg_draw=R.mean(), dry_days=dry.mean(), days_under_half=(R < .5 * D - 1e-6).sum(1).mean(), seasons_no_dry_days_pct=100 * (dry == 0).mean())


def cost(R, w):
    """One yardstick for every plan: the shortage score plus w extra points for each dry day."""
    return float(((1 - R / D) ** 2 + w * (R < .1 * D - 1e-6)).sum(1).mean())


def rule_tables(shares=(.5, .6, .7, .75, .8, .9)):
    r = [[safe_draws(G[:, e:], s) for s in GRID] for e in STARTS]
    return {q: np.array([[best_draw(x, q) for x in row] for row in r]) for q in shares}


def by_table(T, floor=0.0):
    return lambda t, s, w: np.maximum(floor * D, np.interp(s, GRID, T[t // 30])) if t % 30 == 0 else w


hold = lambda t, s, w: np.full(len(s), CURRENT)
spread = lambda t, s, w: np.minimum(D, s / (H - t)) if t % 30 == 0 else w


# ---------- B. best possible plan
def best_plan(w, ds=60.0):
    """Works backwards from October. Knows the storage, the season so far, and the exact odds used in make_seasons."""
    S = np.arange(0, K + ds, ds); A = np.linspace(0, D, 41); V = np.zeros((n, len(S))); P = [None] * NB
    for j in range(NB - 1, -1, -1):
        Q = np.empty((n, len(S), len(A)))
        for i in range(n):
            s = np.repeat(S[:, None], len(A), 1); c = np.zeros_like(s)
            for t in range(STARTS[j], STARTS[j] + LEN[j]):
                r, s = step(s, G[i, t], A[None, :]); c += (1 - r / D) ** 2 + w * (r < .1 * D - 1e-6)
            Q[i] = c + np.interp(s, S, V[i])
        E = np.repeat(Q.mean(0)[None], n, 0) if j == 0 else np.stack([Q[NEXT[j - 1][i]].mean(0) for i in range(n)])
        P[j] = A[E.argmin(2)]; V = E.min(2)
    return lambda years: (lambda t, s, last: P[t // 30][years[:, t // 30 - 1] if t >= 30 else 0, np.clip(np.rint(s / ds).astype(int), 0, len(S) - 1)] if t % 30 == 0 else last)


# ---------- C. a city that reacts, from the recorded draws
def past_habit(skip=None):
    """Median recorded draw at each storage level, as a share of the draw at today's level (3,000 to 4,000 mcft)."""
    q = df[df.draw_mcft_day > 0]
    if skip: q = q[~((q.index >= pd.Timestamp(skip - 1, 12, 26)) & (q.index <= pd.Timestamp(skip, 10, 14)))]
    m = q.groupby(pd.cut(q.storage_mcft, [0, 250, 500, 1000, 2000, 3000, 4000]), observed=True)[["storage_mcft", "draw_mcft_day"]].median()
    share = np.minimum.accumulate((m.draw_mcft_day / m.draw_mcft_day.iloc[-1]).to_numpy()[::-1])[::-1]
    return np.r_[0, m.storage_mcft], np.r_[0, share]


def reacting(skip=None):
    s_, v = past_habit(skip); return lambda t, s, w: CURRENT * np.interp(s, s_, v)


# ---------- D. low lakes: 95% of recorded draws were below this line
def low_lake_limit():
    q = df[df.draw_mcft_day > 0]; b = [0, 100, 250, 500, 750, 1000, 1500, 2000, 3000]
    m = q.groupby(pd.cut(q.storage_mcft, b), observed=True).agg(s=("storage_mcft", "median"), d=("draw_mcft_day", lambda x: x.quantile(.95)))
    x, y = np.r_[0, m.s, 4000], np.r_[0, np.maximum.accumulate(m.d), D]
    return lambda s: np.interp(s, x, y)


# ---------- E. plan with similar years
def similar_rule(train, g, m, sure=.75):
    def plan(t, s, w):
        if t % 30: return w
        T = train if t == 0 else train[np.argsort(np.abs(train[:, :t].sum(1) - g[:t].sum()), kind="stable")[:m]]
        return np.array([min(D, best_draw(safe_draws(T[:, t:], s[0]), sure))])
    return plan


def real(make, **k):
    return np.concatenate([play(make(i), G[i:i + 1], **k) for i in range(n)])


def main():
    years, X = make_seasons(); tot, rt = X.sum(1), G.sum(1)
    print(f"A. {len(X)} MADE-UP SEASONS\n   season inflow, mean and spread: {tot.mean():.0f} and {tot.std():.0f} mcft (real years {rt.mean():.0f} and {rt.std(ddof=1):.0f})")
    print(f"   drier than the driest real year: {100 * (tot < rt.min()).mean():.0f}%")
    T = rule_tables(); b = best_draw(safe_draws(G, S0)) - 1e-3
    for k, v in (("steady 15.1", b), ("steady current draw", CURRENT)): print(f"   {k} lasts in {100 * (play(lambda t, s, w: np.full(len(s), v), X).min(1) >= v - 1e-6).mean():.0f}% of them")
    fam = {"Current cut, held": play(hold, X), "City that reacts": play(reacting(), X), "Storage / days left": play(spread, X), **{f"Monthly review, {q:.0%} sure": play(by_table(T[q]), X) for q in T},
           "75% sure, never planned below half": play(by_table(T[.75], .5), X)}
    print((pd.DataFrame({k: stats(R) for k, R in fam.items()}).T + 1e-9).round(1).to_string())

    print("\nB. BEST POSSIBLE PLAN. Score = shortage score + w points per dry day, lower is better"); rows = []
    for w in (0, .5, 1, 2, 4, 8):
        R = play(best_plan(w)(years), X); o = stats(R); c = {k: cost(v, w) for k, v in fam.items()}; ours, cur = c["Monthly review, 75% sure"], c["Current cut, held"]
        rows.append({"w": w, "best": cost(R, w), "ours": ours, "current": cur, "share_of_possible_gain_pct": 100 * (cur - ours) / (cur - cost(R, w)), "best_simple_rule": min(c, key=c.get),
                     "best_avg_draw": o["avg_draw"], "best_dry_days": o["dry_days"], "best_days_under_half": o["days_under_half"]})
    t = pd.DataFrame(rows).set_index("w"); t.round(2).to_csv("outputs/best_possible.csv"); print(t.round(1).to_string())

    plans = {"Current cut, held": lambda i: hold, "City that reacts": lambda i: reacting(YEARS[i]), "Our plan": lambda i: similar_rule(np.delete(G, i, 0), G[i], n),
             "Our plan, never planned below half": lambda i: (lambda p: (lambda t, s, w: np.maximum(.5 * D, p(t, s, w))))(similar_rule(np.delete(G, i, 0), G[i], n))}
    show = lambda k: print((pd.DataFrame({a: stats(real(f, **k)) for a, f in plans.items()}).T + 1e-9).round(1).to_string())
    x, y = past_habit(); print("\nC. THE 20 REAL YEARS, WITH A CITY THAT REACTS\n   share of today's draw it takes, by storage:", ", ".join(f"{a:.0f} mcft: {v:.0%}" for a, v in zip(x[1:], y[1:]))); show({})
    lim = low_lake_limit(); print("\nD. SAME, WHEN LOW LAKES CANNOT BE DRAINED AT FULL SPEED\n   most that can be drawn:", ", ".join(f"{v} mcft: {lim(v):.1f}" for v in (100, 250, 500, 1000, 2000, 3000))); show(dict(limit=lim))
    print("\nE. PLANNING WITH THE MOST SIMILAR YEARS SO FAR (20 real years, 75% sure)")
    for m in (14, 12, 10, 8, 6):
        o = stats(real(lambda i: similar_rule(np.delete(G, i, 0), G[i], m))); print(f"   {m} years: {o['dry_days'] + 1e-9:.1f} dry days, {o['avg_draw']:.1f} mcft/day, {o['days_under_half']:.0f} days under half")


if __name__ == "__main__":
    import contextlib, sys
    os.makedirs("outputs", exist_ok=True)

    class Both:
        def __init__(self, f): self.f = f
        def write(self, x): self.f.write(x); sys.__stdout__.write(x)
        def flush(self): self.f.flush()
    with open("outputs/stress.txt", "w") as f, contextlib.redirect_stdout(Both(f)): main()
