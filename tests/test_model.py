import os
import sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
import numpy as np
from model import *

Z = np.zeros((1, H))
G = gross_inflow(load(os.path.join(ROOT, "data", "lakes_daily.csv")))


def test_no_inflow_no_loss_is_simple_division():
    assert abs(safe_draws(Z, S0, lam=0)[0] - S0 / H) < 0.01

def test_equal_sharing_is_best_when_nothing_arrives():
    assert abs(best_possible(Z[0], lam=0, ds=10, nr=143) - H * (1 - S0 / (H * D)) ** 2) < 0.5

def test_water_is_conserved():
    g = np.full(H, 8.0); R, S = simulate(flat(20.0), g, lam=0)
    assert abs(S0 + g.sum() - R.sum() - S[-1]) < 1e-6

def test_storage_stays_between_empty_and_full():
    R, S = simulate(flat(30.0), np.random.default_rng(1).normal(20, 300, H))
    assert S.min() >= 0 and S.max() <= K and R.min() >= 0

def test_a_smaller_draw_never_leaves_less_water():
    for g in G:
        _, a = simulate(flat(12.0), g); _, b = simulate(flat(18.0), g)
        assert np.all(a >= b - 1e-9)

def test_first_draw_is_the_largest_that_lasts_15_years():
    r = safe_draws(G, S0); b = best_draw(r, .75)
    lasts = lambda x: sum(simulate(flat(x), g)[0].min() >= x - 1e-9 for g in G)
    assert lasts(b - .001) >= 15 and lasts(b + .01) < 15

def test_more_inflow_never_lowers_the_safe_draw():
    assert safe_draws(np.full((1, H), 9.0), S0)[0] > safe_draws(np.full((1, H), 5.0), S0)[0]

def test_no_plan_beats_perfect_foresight():
    for i in range(0, 20, 4):
        R, _ = simulate(rule(np.delete(G, i, 0)), G[i])
        assert harm(R) >= best_possible(G[i]) - 0.5

def test_floor_plan_never_asks_for_less_than_half():
    p = rule(G, floor=.5)
    assert p(0, S0) == .5 * D and p(0, 500.0) == .5 * D and p(200, 9000.0) >= .5 * D

def test_a_stricter_cutoff_never_gives_fewer_bad_days():
    R, _ = simulate(rule(np.delete(G, 0, 0)), G[0])
    d = [dry_days(R, below=c) for c in (.1, .25, .5, .7)]
    assert d == sorted(d)

def test_made_up_seasons_look_like_the_real_ones():
    import stress
    _, X = stress.make_seasons(3000)
    assert abs(X.sum(1).std() / G.sum(1).std(ddof=1) - 1) < .1 and abs(X.sum(1).mean() / G.sum(1).mean() - 1) < .1

def test_best_possible_plan_beats_simple_plans():
    import stress
    y, X = stress.make_seasons(2000)
    b = stress.cost(stress.play(stress.best_plan(2)(y), X), 2)
    assert b < min(stress.cost(stress.play(q, X), 2) for q in (stress.hold, stress.spread))

def test_spreadsheet_matches_python():
    import openpyxl
    m = openpyxl.load_workbook(os.path.join(ROOT, "tap_budget_model.xlsx"), data_only=True)["Model"]
    o = [simulate(flat(round(CURRENT, 2)), g)[0] for g in G]
    assert abs(m["B18"].value - np.mean([dry_days(x) for x in o])) < 1e-6
    assert abs(m["B20"].value - np.mean([x.mean() for x in o])) < 1e-3
    assert abs(m["B22"].value - np.mean([dry_days(x, below=.5) for x in o])) < 1e-6
