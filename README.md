# Tap Budget
**How much water can Chennai draw each day and still reach the October monsoon?**

| | |
|---|---|
| **Try it** | [Interactive model](https://calebjohndan-hoop.github.io/tap-budget/), nothing to install |
| **Read it** | [6-page report](Tap_Budget_Report.pdf), summary on page 1 |
| **Check it** | [Spreadsheet](tap_budget_model.xlsx) with live formulas, or [notebook](Tap_Budget.ipynb) |
| **Track** | Optimization & Decision Science |

## The answer
On 26 December 2026 Chennai's five city lakes held 3,619 million cubic feet (mcft), 31% of capacity. The next big monsoon is 293 days away.

* **Today's cut is a coin flip.** It lasts in 10 of 20 past years.
* **Recommendation:** start at about 15 mcft a day (429 million litres) instead of about 25, and work it out again every 30 days.
* **Effect:** average dry days fall from 35 to 6, for 9% less water. A *dry day* is a day when the lakes supply less than a tenth of normal.
* **Deadline:** start by 24 February. In the ten driest years, waiting until 26 March takes dry days from 6 to 31.

![Safe draw by year](images/1_coin_flip.png)

## The rule in one sentence
Draw as much as possible, as long as that draw would have lasted in at least 15 of the last 20 years, and check again every 30 days.

## The model
```
S[t+1] = min(K, max(0, S[t] + G[t] - lam * S[t]^(2/3) - R[t]))      one step = one day
```
| Symbol | Meaning | Value |
|---|---|---|
| S | water in the five lakes, mcft | starts at 3,619 |
| K | capacity, mcft | 11,757 |
| G | inflow, mcft/day | 20 recorded seasons, 2006 to 2025 |
| lam | loss coefficient (evaporation, seepage), mcft^(1/3)/day | 0.0257, fitted on 118 dry spells |
| D | normal draw, mcft/day | 35.5 |
| R | **draw, the decision**, mcft/day | between 0 and D |

1 mcft = 28.317 million litres. The report has the assumptions, a proof that 15.1 is the right first draw, and one day worked by hand.

## Reproduce a result
**Spreadsheet, 1 minute.** Open `tap_budget_model.xlsx`, sheet `Model`.
1. As shipped, *Years the plan lasts in full* (B16) reads **10** and *Average dry days* (B18) reads **35.25**.
2. Type **15.1** in both draw cells, B6 and B8. B16 becomes **15**.
3. Type **15.2** in both. B16 becomes **14**. So 15.1 is the largest draw that meets the 15-year target.

**Python, about 1 minute** (tested on 3.13, numpy 2.5, pandas 3.0; bootstrap seed 7):
```
pip install -r requirements.txt
python run_all.py            # prints every number in the report
python -m pytest tests
```

## Checks
| Check | Model | Compare with |
|---|---|---|
| No inflow, no loss: safe draw | 12.351 | exact 12.352 |
| No inflow, no loss: lowest shortage score | 124.65 | exact 124.58 |
| Fall in storage, 9 to 24 Dec 2026, not used in fitting | 31.4 mcft/day | 31.0 reported |
| Storage 97 days ahead, average error, each year left out | 659 mcft | 942 ignoring inflow, 1,463 assuming no change |
| Asked to last in 50 / 75 / 90% of years | 45 / 70 / 90% had no dry days | years the rule had not seen |

| Plan, 20 replayed years | Average draw | Dry days | Worst year | Years with dry days |
|---|---|---|---|---|
| No cut (35.5) | 25.7 | 59.9 | 166 | 17 |
| Current cut, held (25.0) | 21.5 | 35.3 | 132 | 10 |
| Fixed deep cut (15.1) | 13.6 | 10.5 | 67 | 5 |
| Monthly review, 50% sure | 22.3 | 26.2 | 83 | 11 |
| **Monthly review, 75% sure** | **19.6** | **6.1** | **40** | **6** |
| Monthly review, 90% sure | 18.3 | 2.0 | 26 | 2 |

## What would change the recommendation
* **More water.** 20% more storage raises the starting draw to 17.3. 20% more inflow raises it to 16.3.
* **A different goal.** Scored on average shortage instead of empty lakes, a milder plan near the current draw does better (60.8 against 75.5, lower is better). This plan is for a city that wants to avoid empty lakes.
* **Bad surprises.** If inflow comes in 25% below plan, the monthly review still has 5.6 dry days, against 44.7 for the current cut.

![Sensitivity](images/5_sensitivity.png)

## Limits
Twenty years is a small sample, and a worse year could come. The lakes are treated as one tank. Canal water from Andhra Pradesh is a political decision. Desalination, groundwater and Veeranam lake are left out, so a dry day means dry lakes, not zero water in the city. Student model, not an official forecast.

## Files
| File | What it does |
|---|---|
| `model.py` | the balance, the safe draw and the rule |
| `run_all.py` | every number in the report, saved to `outputs/` |
| `figures.py`, `build_web.py`, `build_xlsx.py` | make the figures, the page and the spreadsheet |
| `build_data.py`, `data/` | cleaned daily data and how it was made |
| `tests/` | nine checks, including the proof's claim |

## Credit
* Daily lake data, 2003 to June 2026: [Reclaim Chennai, from CMWSSB data](https://github.com/reclaimchennai/chennai-water), CC BY 4.0. Combined and cleaned here. Older gaps filled from a [public copy of the same table](https://github.com/Thokhir/Reservoir_levels_Chennai), originally compiled by Sudalai Rajkumar on Kaggle.
* Storage on 26 Dec and "till April": [ANI](https://www.aninews.in/news/national/general-news/chennai-reservoirs-hold-only-3619-mcft-water-supply-possible-till-april-officials20261226093321/). December lake readings: [ETV Bharat](https://www.etvbharat.com/en/state/chennai-faces-summer-water-supply-challenge-as-reservoir-storage-falls-alternate-day-supply-begins-enn26120906737), [News Today](https://newstodaynet.com/2026/12/26/summar-scare-chennai-reservoirs-fall-to-lowest-levels-since-2019/).
* Supply before and after the cut: [NationPress](https://www.nationpress.com/national/chennai-moves-to-alternate-day-water-supply), [The Hindu via KhanList](https://khanlist.com/story/chennai-metrowater-implements-alternate-day-water-supply-f3748f7a).
* Theory of early rationing: [Draper and Lund, 2004](https://wla.engineering.ucdavis.edu/papers/DraperLund1.pdf); [You and Cai, 2008](https://experts.illinois.edu/en/publications/hedging-rule-for-reservoir-operations-1-a-theoretical-analysis/).

**AI use.** The author built this project with help from Claude (Anthropic). The author chose the challenge and chose to work on Chennai's water, set the goals and directed the revisions. Claude wrote the code, spreadsheet, web page, figures and draft text, and ran the tests and notebook. The author ran the spreadsheet test, changing the draw to 15.1 and 15.2. The AI's work was checked with exact cases, the December readings, automated tests, and agreement between three versions of the model. No earlier project was reused.
