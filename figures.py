"""Draws the figures from outputs/ into images/ (run run_all.py first)."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from model import *
BLUE, ORANGE, INK, SEC = "#257de0", "#f47230", "#191919", "#666666"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": "#bbbbbb", "axes.labelcolor": SEC, "xtick.color": SEC, "ytick.color": SEC,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e6e6", "axes.axisbelow": True, "savefig.dpi": 160})

def new(title, sub, cols=1, left=.085, h=6.4):
    f, a = plt.subplots(1, cols, figsize=(9.6, h), sharey=cols > 1)
    f.text(.06, .955, title, fontsize=15, weight="bold", color=INK, va="top"); f.text(.06, 1 - .64 / h, sub, fontsize=11, color=SEC, va="top")
    f.subplots_adjust(left=left, right=.96, top=1 - 1.15 / h, bottom=.77 / h, wspace=.08); return f, a

G = gross_inflow(load())
t = pd.read_csv("outputs/safe_draw_by_year.csv").sort_values("safe_draw_mcft_day"); b = best_draw(t.safe_draw_mcft_day)
f, a = new("Today's cut is a coin flip: it lasts in 10 of 20 past years", "Largest steady draw that would last from now to 14 October, using each past year's inflow", h=4.6)
a.bar(range(20), t.safe_draw_mcft_day, color=[ORANGE if v < CURRENT else BLUE for v in t.safe_draw_mcft_day], width=.72)
a.set_xticks(range(20), t.year, rotation=45); a.grid(axis="x", visible=False); a.set_ylabel("mcft per day"); a.set_ylim(0, 41); a.set_xlim(-.6, 19.6)
for y, l, s in ((CURRENT, f"Current draw, {CURRENT:.0f}", "-"), (b, f"Our start, {b:.0f}: lasts in 15 of 20", "--")):
    a.axhline(y, color=INK, lw=1.5, ls=s); a.text(-.45, y + .8, l, color=INK)
a.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c, label=l) for c, l in ((ORANGE, "lakes run short at the current draw"), (BLUE, "lakes last"))], frameon=False, loc="upper left")
f.savefig("images/1_coin_flip.png")

fr = pd.read_csv("outputs/frontier.csv", index_col=[0, 1]); fl, ru = fr.loc["fixed"], fr.loc["review"]
f, a = new("For the same water, monthly review means far fewer dry days", "Average of 20 replayed years. Lower and further right is better")
for d, c, l in ((fl, BLUE, "One fixed cut"), (ru, ORANGE, "Monthly review")):
    a.plot(d.avg_draw, d.dry_days, "-o", color=c, lw=2, ms=7, mec="white", mew=1.3, label=l)
q = pd.read_csv("outputs/policies.csv", index_col=0)
for k, l, off in (("Current cut, held (25.0)", "current cut, held", (-125, 6)), ("Monthly review, 75% sure", "75% sure (recommended)", (14, -10)), ("Monthly review, 50% sure", "50% sure", (14, -10)), ("Monthly review, 90% sure", "90% sure", (-72, -12))):
    x, y = q.loc[k, ["avg_draw", "dry_days"]]; a.plot(x, y, "o", ms=12, mfc="none", mec=INK, mew=1.6); a.annotate(l, (x, y), xytext=off, textcoords="offset points", color=INK)
a.set_xlabel("Average water drawn, mcft per day"); a.set_ylabel("Average dry days (of 293)"); a.set_ylim(-6, 64); a.set_xlim(9, 28); a.legend(frameon=False, loc="upper left")
f.savefig("images/2_same_water_fewer_dry_days.png")

f, ax = new("Monthly review keeps water in the lakes through summer", "Lake storage if each past year's inflow came again. Orange years have dry days", cols=2)
days = pd.date_range("2026-12-26", periods=H + 1)
for a, l, k in ((ax[0], "Current cut, held", 0), (ax[1], "Monthly review, 75% sure", 1)):
    for i in range(20):
        R, S = simulate(flat(CURRENT) if k == 0 else rule(np.delete(G, i, 0)), G[i]); d = dry_days(R) > 0
        a.plot(days, S / 1000, color=ORANGE if d else BLUE, lw=1.3, alpha=.7, zorder=3 if d else 2)
    a.set_title(l, loc="left", fontsize=11.5, color=INK); a.set_ylim(0, 6.2); a.xaxis.set_major_locator(matplotlib.dates.MonthLocator(bymonth=[1, 3, 5, 7, 9])); a.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b"))
ax[0].set_ylabel("Water in the lakes, thousand mcft"); f.savefig("images/3_storage_paths.png")

w = pd.read_csv("outputs/waiting.csv", index_col=0); x = [0, 30, 60, 90, 120]
f, a = new("Waiting past February is where it gets expensive", "Average dry days if the city keeps the current cut first, then starts the monthly review")
for c, col, l, dy in (("dry_days_10_driest", ORANGE, "10 driest\nyears", 10), ("dry_days", BLUE, "all 20\nyears", -18)):
    a.plot(x, w[c], "-o", color=col, lw=2, ms=8, mec="white"); a.text(124, w[c].iloc[-1], l, color=INK, va="center")
    for u, v in zip(x, w[c]):
        if u or col == BLUE: a.annotate(f"{v:.0f}", (u, v), xytext=(0, dy), textcoords="offset points", ha="center", color=SEC)
a.set_xticks(x, ["26 Dec", "25 Jan", "24 Feb", "26 Mar", "25 Apr"]); a.set_xlim(-6, 137); a.set_ylim(0, 52); a.set_xlabel("Date the monthly review starts"); a.set_ylabel("Average dry days (of 293)")
f.savefig("images/4_cost_of_waiting.png")

s = pd.read_csv("outputs/sensitivity.csv", index_col=0); base = s.start_draw["Base case"]
f, a = new("Water in the lakes today matters most", "How the recommended starting draw moves when one input changes by 20%", left=.14)
for i, k in enumerate(["Losses", "Inflow", "Storage"]):
    for side, c in (("lower", ORANGE), ("higher", BLUE)):
        v = s.start_draw[f"{k} 20% {side}"]; a.barh(i, v - base, left=base, color=c, height=.5, label=f"input 20% {side}" if i == 0 else None)
        a.annotate(f"{v:.1f}", (v, i), xytext=(6 if v > base else -6, 0), textcoords="offset points", ha="left" if v > base else "right", va="center", color=INK)
a.axvline(base, color=INK, lw=1.4); a.text(base, 2.42, f"base case {base:.1f}", ha="center", color=INK, bbox=dict(fc="white", ec="none", pad=2)); a.set_yticks(range(3), ["Losses", "Inflow", "Storage"], color=INK); a.grid(axis="y", visible=False)
a.set_xlim(12, 18.4); a.set_ylim(-.5, 2.6); a.set_xlabel("Starting draw, mcft per day"); a.legend(frameon=False, loc="lower right"); f.savefig("images/5_sensitivity.png")


c = pd.read_csv("outputs/cutoffs.csv", index_col=0); x = range(6)
f, a = new("The trade: fewer empty lakes, but more days below half of normal", "Average days (of 293) on which the lakes give less than the share shown. Lower is better")
for k, col, l, mk in (("Current cut, held (25.0)", ORANGE, "Current cut", "o"), ("Monthly review, 75% sure", BLUE, "Our plan: monthly review, 75% sure", "s"), ("Monthly review, 75% sure, never under half", "#199e70", "Same plan, never under half", "D")):
    a.plot(x, c.loc[k], "-" + mk, color=col, lw=2, ms=8, mec="white", label=l)
for k, i, off in (("Current cut, held (25.0)", 0, (0, 10)), ("Monthly review, 75% sure", 0, (0, -18)), ("Current cut, held (25.0)", 3, (0, 10)), ("Monthly review, 75% sure", 3, (-16, 8)), ("Monthly review, 75% sure, never under half", 3, (0, -18)), ("Current cut, held (25.0)", 5, (0, -18)), ("Monthly review, 75% sure", 5, (0, -18))):
    a.annotate(f"{c.loc[k].iloc[i] + 1e-9:.0f}", (i, c.loc[k].iloc[i]), xytext=off, textcoords="offset points", ha="center", color=INK)
a.set_xticks(x, ["10%\n(dry day)", "25%", "40%", "50%\n(half)", "60%", "70%"]); a.set_ylim(-14, 262); a.set_xlim(-.3, 5.3); a.set_xlabel("Lakes give less than this share of normal"); a.set_ylabel("Average days"); a.legend(frameon=False, loc="upper left")
f.savefig("images/6_the_trade.png")
