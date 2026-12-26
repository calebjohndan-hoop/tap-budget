"""Reproduces every number in the report.   python run_all.py   (about two minutes; seed 7 for the bootstrap)"""
import os
import numpy as np
import pandas as pd
from model import *

df = load(); G = gross_inflow(df); n = len(YEARS)
MLD = lambda x: x * ML_PER_MCFT
day = lambda t: (pd.Timestamp("2026-12-26") + pd.Timedelta(days=int(t))).date()


def row(R, d=D):
    return dict({f"b{c}": dry_days(R, d, c / 100) for c in (25, 40, 50, 60, 70)}, dry=dry_days(R, d), avg=R.mean(), harm=harm(R, d), harm1=harm(R, d, 1), harm3=harm(R, d, 3))


def loo(make_policy, G=G, **k):
    """Leave one year out: every year is played by a rule that has only seen the other years."""
    rows = []
    for i in range(len(G)):
        R, S = simulate(make_policy(np.delete(G, i, 0)), G[i], **k); d = k.get("d", D)
        rows.append(row(R, d))
    return pd.DataFrame(rows)


def summ(t):
    return dict(avg_draw=t.avg.mean(), dry_days=t.dry.mean(), days_under_half=t.b50.mean(), worst_dry=t.dry.max(), years_dry=int((t.dry > 0).sum()), shortage_score=t.harm.mean())


def show(title, t, dec=1):
    print(f"\n== {title}"); print((t.astype(float) + 1e-9).round(dec).to_string())   # 1e-9: round 35.25 up, as Excel does


def main():
    print("1. INPUTS TAKEN FROM DATA")
    w = pd.read_csv("data/quiet_spells.csv"); z = w.storage_mcft ** (2 / 3)
    lam = -(w.net_inflow_mcft_day * z).sum() / (z * z).sum()
    print(f"   loss coefficient from {len(w)} ten-day spells without rain or inflow: {lam:.4f} -> {lam*S0**(2/3):.1f} mcft/day now, {lam*K**(2/3):.1f} when full")
    print(f"   normal draw, median Jan-May 2026: {df.draw_mcft_day['2026-01-01':'2026-05-31'].median():.1f} mcft/day")
    st = [season(df, y, 'storage_mcft')[0] for y in YEARS]
    print(f"   correlation of starting storage with inflow to 1 June: {np.corrcoef(st, G[:, :158].sum(1))[0,1]:.2f}")

    Z = np.zeros((1, H))
    print("\n2. KNOWN CASES")
    print(f"   no inflow, no loss: safe draw {safe_draws(Z, S0, lam=0)[0]:.3f}, exact S0/H = {S0/H:.3f}")
    print(f"   no inflow, no loss: lowest shortage score {best_possible(Z[0], lam=0, ds=10, nr=143):.2f}, exact H(1-S0/(HD))^2 = {H*(1-S0/(H*D))**2:.2f}")
    R, S = simulate(flat(CURRENT), Z[0]); t = np.argmax(R < CURRENT - 1e-6)
    print(f"   current draw, no inflow: lakes empty on {day(t)} (officials: 'till April')")
    print(f"   fall 9-24 Dec 2026: model {CURRENT + LAM*((4111+3646)/2)**(2/3):.1f}, reported {(4111-3646)/15:.1f} mcft/day")
    s1 = S0 - LAM * S0 ** (2/3) - 15
    print(f"   one step by hand, no inflow, draw 15: {S0:.0f} - {LAM*S0**(2/3):.1f} - 15 = {s1:.1f}")

    rec = []
    for i, y in enumerate(YEARS):
        s = season(df, y, 'storage_mcft'); r = season(df, y, 'draw_mcft_day'); tr = np.delete(G, i, 0)
        x = np.full(n - 1, s[0]); path = []
        for t in range(160):
            _, x = step(x, tr[:, t], r[t]); path.append(x)
        for h in (60, 97, 158):
            lo, mid, hi = np.quantile(path[h - 1], [.1, .5, .9])
            rec.append(dict(year=y, days=h, actual=s[h], model=mid, lo=lo, hi=hi, no_change=s[0], no_inflow=max(0, s[0] - r[:h].sum())))
    v = pd.DataFrame(rec); v.round(1).to_csv("outputs/forecast_check.csv", index=False)
    e = v.assign(**{c: (v[c] - v.actual).abs() for c in ("model", "no_inflow", "no_change")}, in_80pct_band=v.actual.between(v.lo, v.hi) * 100.)
    show("3. FORECAST TEST: mean error in mcft, each year left out in turn", e.groupby("days")[["model", "no_inflow", "no_change", "in_80pct_band"]].mean(), 0)

    r = safe_draws(G, S0)
    pd.DataFrame(dict(year=YEARS, safe_draw_mcft_day=r.round(3), safe_draw_MLD=MLD(r).round(0))).to_csv("outputs/safe_draw_by_year.csv", index=False)
    print("\n4. THE DECISION\n   safe draw by year, low to high:", ", ".join(f"{YEARS[i]}: {r[i]:.2f}" for i in np.argsort(r)))
    for q in (.5, .75, .9):
        b = best_draw(r, q); print(f"   lasts in {q:.0%} of years: draw {b:.1f} mcft/day = {MLD(b):.0f} MLD; years that last at this draw {(r >= b).sum()}, at 0.1 more {(r >= b + .1).sum()}")
    print(f"   current draw {CURRENT:.1f} mcft/day = {MLD(CURRENT):.0f} MLD; lasts in {(r >= CURRENT).sum()} of {n} years")
    best = best_draw(r)

    runs = {"No cut (35.5)": loo(lambda tr: flat(D)), "Current cut, held (25.0)": loo(lambda tr: flat(CURRENT)),
            "Deep cut, never reviewed": loo(lambda tr: flat(best_draw(safe_draws(tr, S0))))}
    for q in (.5, .75, .9): runs[f"Monthly review, {q:.0%} sure"] = loo(lambda tr, q=q: rule(tr, q))
    runs["Monthly review, 75% sure, never under half"] = loo(lambda tr: rule(tr, floor=.5))
    runs["Storage / days left (simple baseline)"] = loo(lambda tr: spread_evenly())
    t5 = pd.DataFrame({k: summ(t) for k, t in runs.items()}).T; t5.round(2).to_csv("outputs/policies.csv")
    show(f"5. PLANS COMPARED over {n} replayed years, {H} days each", t5)
    print(f"   lowest possible shortage score with perfect foresight: {np.mean([best_possible(g) for g in G]):.1f}")
    for q in (.5, .75, .9): print(f"   promised to last in {q:.0%} of years, no dry days in {100*(runs[f'Monthly review, {q:.0%} sure'].dry == 0).mean():.0f}%")
    A, C = runs["Monthly review, 75% sure"], runs["Current cut, held (25.0)"]
    rng = np.random.default_rng(7); ix = rng.integers(0, n, (10000, n))
    dd = (C.dry - A.dry).to_numpy()[ix].mean(1); da = (C.avg - A.avg).to_numpy()[ix].mean(1)
    print(f"   recommended vs current: {(C.dry-A.dry).mean():.1f} fewer dry days (95% interval {np.quantile(dd,.025):.0f} to {np.quantile(dd,.975):.0f}), {(C.avg-A.avg).mean():.1f} mcft/day less water ({np.quantile(da,.025):.1f} to {np.quantile(da,.975):.1f}), {100*(C.avg-A.avg).mean()/C.avg.mean():.0f}%")
    print("   shortage score by power (1, 2, 3):", {k: [round(float(t[c].mean()), 1) for c in ("harm1", "harm", "harm3")] for k, t in runs.items()})
    ours, cur, half = "Monthly review, 75% sure", "Current cut, held (25.0)", "Monthly review, 75% sure, never under half"
    cut = pd.DataFrame({k: {"10%": runs[k].dry.mean(), **{f"{c}%": runs[k][f"b{c}"].mean() for c in (25, 40, 50, 60, 70)}} for k in (cur, ours, half, "Storage / days left (simple baseline)")}).T
    cut.round(2).to_csv("outputs/cutoffs.csv"); show("5b. THE TRADE: average days on which the lakes give under x% of normal", cut)
    print(f"   water given up {H*(C.avg-A.avg).mean():.0f} mcft over the season = {H*(C.avg-A.avg).mean()/(C.dry-A.dry).mean():.1f} mcft per dry day avoided = {H*(C.avg-A.avg).mean()/(C.dry-A.dry).mean()/D:.2f} of one normal day")
    print(f"   starting cut {CURRENT-best:.1f} mcft/day = {MLD(CURRENT-best):.0f} MLD = {100*(CURRENT-best)/CURRENT:.0f}% of the current draw; city supply 943.68 -> {943.68-MLD(CURRENT-best):.0f} MLD, with the planned extra 215: {943.68-MLD(CURRENT-best)+215:.0f} ({100*(943.68-MLD(CURRENT-best)+215)/943.68:.0f}% of today)")
    seq = lambda mk: np.mean([[b.mean() for b in np.split(simulate(mk(np.delete(G, i, 0)), G[i])[0], range(60, H, 60))] for i in range(n)], 0)
    sq = pd.DataFrame({cur: seq(lambda tr: flat(CURRENT)), ours: seq(lambda tr: rule(tr))}, index=[f"{day(60*j)}" for j in range(5)]).T
    sq.round(2).to_csv("outputs/water_through_season.csv"); show("5c. AVERAGE DRAW IN EACH 60 DAYS (last block 53 days), by start date", sq)
    print(f"   perfect knowledge of each year: a steady draw averaging {r.mean():.1f} mcft/day with no dry days")
    fr = pd.DataFrame({("fixed", q): summ(loo(lambda tr, q=q: flat(q))) for q in np.arange(10, 36, 2.5)} | {("review", q): summ(loo(lambda tr, q=q: rule(tr, q))) for q in (.4, .5, .6, .7, .75, .8, .85, .9, .95)}).T
    fr.round(3).to_csv("outputs/frontier.csv")

    dry = G[np.argsort(G.sum(1))[:10]]
    t6 = pd.DataFrame({day(w_): summ(loo(lambda tr: rule(tr), delay=w_)) | dict(dry_days_10_driest=summ(loo(lambda tr: rule(tr), dry, delay=w_))["dry_days"]) for w_ in (0, 30, 60, 90, 120)}).T
    t6.index.name = "rule_starts"; t6.round(2).to_csv("outputs/waiting.csv"); show("6. COST OF WAITING (current cut first, then the rule)", t6)

    Glong = gross_inflow(df, h=340)
    cases = {"Base case": (G, {}), "Storage 20% lower": (G, dict(s0=.8*S0)), "Storage 20% higher": (G, dict(s0=1.2*S0)),
             "Inflow 20% lower": (.8*G, {}), "Inflow 20% higher": (1.2*G, {}), "Inflow 50% lower": (.5*G, {}),
             "Losses 20% lower": (gross_inflow(df, lam=.8*LAM), dict(lam=.8*LAM)), "Losses 20% higher": (gross_inflow(df, lam=1.2*LAM), dict(lam=1.2*LAM)),
             "Only the 10 driest years": (dry, {}), "Only the last 10 years": (G[10:], {}), "Monsoon late, to 30 Nov": (Glong, {})}
    rows = {}
    for k, (g, kw) in cases.items():
        sk = {q: kw[q] for q in kw if q == "lam"}
        a = summ(loo(lambda tr: rule(tr, **sk), g, **kw)); c = summ(loo(lambda tr: flat(CURRENT), g, **kw)); s_ = best_draw(safe_draws(g, kw.get("s0", S0), **sk))
        rows[k] = dict(start_draw=s_, start_MLD=MLD(s_), dry_days_rule=a["dry_days"], dry_days_current=c["dry_days"], avg_rule=a["avg_draw"], avg_current=c["avg_draw"])
    t7 = pd.DataFrame(rows).T; t7.round(2).to_csv("outputs/sensitivity.csv"); show("7. SENSITIVITY", t7)
    print("   surprise test: plan on normal inflow but receive 25% less:", {k: round(float(v) + 1e-9, 1) for k, v in summ(pd.DataFrame([row(R) for R in (simulate(rule(np.delete(G, i, 0)), .75*G[i])[0] for i in range(n))])).items()})
    print("   same surprise, current cut held:", {k: round(float(v) + 1e-9, 1) for k, v in summ(loo(lambda tr: flat(CURRENT), .75*G)).items()})

    print("\n7b. OTHER TESTS OF THE RULE")
    for d_ in (15, 30, 60, 90):
        x = summ(loo(lambda tr: rule(tr), replan=d_)); print(f"   review every {d_} days: {x['dry_days']+1e-9:.1f} dry days, {x['avg_draw']:.1f} mcft/day")
    early = range(10, n)
    for k, mk in (("rule", lambda i: rule(G[:i])), ("current cut", lambda i: flat(CURRENT))):
        o = [simulate(mk(i), G[i])[0] for i in early]; print(f"   2016-2025, using only earlier years, {k}: {np.mean([dry_days(x) for x in o])+1e-9:.1f} dry days, {np.mean([x.mean() for x in o]):.1f} mcft/day")
    keep = [i for i, y in enumerate(YEARS) if y not in (2017, 2019)]; print(f"   without 2017 and 2019 (blank outflow records): start at {best_draw(r[keep]):.1f}")
    rng = np.random.default_rng(7); bs = [best_draw(r[rng.integers(0, n, n)]) for _ in range(10000)]; print(f"   95% bootstrap interval for the starting draw: {np.quantile(bs,.025):.1f} to {np.quantile(bs,.975):.1f}")
    wq = pd.read_csv("data/quiet_spells.csv"); zq = (wq.storage_mcft ** (2 / 3)).to_numpy(); yq = -wq.net_inflow_mcft_day.to_numpy()
    bl = [(yq[j] * zq[j]).sum() / (zq[j] ** 2).sum() for j in (rng.integers(0, len(zq), len(zq)) for _ in range(10000))]; print(f"   95% bootstrap interval for the loss coefficient: {np.quantile(bl,.025):.4f} to {np.quantile(bl,.975):.4f}")
    lo, hi = S0, K
    for _ in range(14): m = (lo + hi) / 2; lo, hi = (lo, m) if best_draw(safe_draws(G, m)) >= CURRENT else (m, hi)
    print(f"   the current draw would pass the 15-of-20 test with {hi:.0f} mcft in the lakes ({100*hi/K:.0f}% full)")

    st_ = (1000, 1500, 2000, 2500, 3000, 3500, 4000, 5000, 6000); full = rule(G)
    card = pd.DataFrame({day(t): [min(D, full(t, s)) for s in st_] for t in (30, 60, 90, 120, 150, 180)}, index=pd.Index(st_, name="storage_mcft"))
    card.round(2).to_csv("outputs/decision_card.csv"); show("7c. DECISION CARD: draw to set (mcft/day), by storage and review date", card)

    i = YEARS.index(2019); s = season(df, 2019, 'storage_mcft'); act = season(df, 2019, 'draw_mcft_day'); d0 = float(df.draw_mcft_day['2016-01-01':'2016-05-31'].median())
    R, S = simulate(rule(np.delete(G, i, 0)), G[i], s0=s[0], d=d0)
    print(f"\n8. 2019 REPLAY from {s[0]:.0f} mcft, normal draw then {d0:.1f}: recorded draw {dry_days(act,d0)} dry days; rule that never saw 2019 {dry_days(R,d0)}")
    P = np.array([simulate(rule(np.delete(G, i, 0)), G[i])[0][::30] for i in range(n)])
    q = pd.DataFrame(np.quantile(P, [.1, .5, .9], axis=0).T, columns=["dry_10pct", "median", "wet_90pct"], index=[day(30*j) for j in range(P.shape[1])])
    q.round(2).to_csv("outputs/monthly_draws.csv"); show("9. DRAW SET AT EACH REVIEW, mcft/day", q)


if __name__ == "__main__":
    os.makedirs("outputs", exist_ok=True); main()
