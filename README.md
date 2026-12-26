# Tap Budget
**How much water can Chennai draw each day and still reach the October monsoon?**

| | |
|---|---|
| **Try it** | [Interactive model](https://calebjohndan-hoop.github.io/tap-budget/), nothing to install |
| **Read it** | [Report](Tap_Budget_Report.pdf), summary on page 1 |
| **Check it** | [Spreadsheet](tap_budget_model.xlsx) with live formulas, or [notebook](Tap_Budget.ipynb) |
| **Track** | Optimization & Decision Science |

## The answer
On 26 December 2026 Chennai's five city lakes held 3,619 million cubic feet (mcft), 31% of capacity. The next big monsoon is 293 days away.

* **Today's cut is a coin flip.** It lasts in 10 of 20 past years.
* **Recommendation:** start at about 15 mcft a day (429 million litres) instead of about 25, and work it out again every 30 days.
* **Deadline:** start by 24 February. In the ten driest years, waiting until 26 March takes dry days from 6 to 31.

| Average of 20 replayed years | Current cut, held | Our plan | Same plan, never planned below half |
|---|---|---|---|
| Dry days (lakes give under 10% of normal) | 35 | **6** | 17 |
| Days under half of normal | 44 | 157 | 21 |
| Water drawn, mcft/day | 21.5 | 19.6 | 20.3 |

**The trade.** Our plan swaps a long period of low supply for far fewer days with almost nothing. It takes 40% less at the start and 9% less over the season, because the draw rises again as water arrives. We recommend it if the city's planned extra supply arrives. If it does not, and the city cannot go below half of normal, the last column is the better plan.

![The trade](images/6_the_trade.png)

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
4. To see the trade, put 25.04 back in both and set the dry-day cutoff (B14) to **50%**.

**Python, about 2 minutes** (tested on 3.13, numpy 2.5, pandas 3.0; bootstrap seed 7):
```
pip install -r requirements.txt
python run_all.py            # prints every number in the report
python stress.py             # harder tests, about half a minute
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

The **shortage score** adds up (1 - draw/normal)² over all days. Zero means no shortage. It is a second opinion only.

| Plan, 20 replayed years | Average draw | Dry days | Days under half | Worst year | Years with dry days |
|---|---|---|---|---|---|
| No cut (35.5) | 25.7 | 59.9 | 85.3 | 166 | 17 |
| Current cut, held (25.0) | 21.5 | 35.3 | 44.4 | 132 | 10 |
| City that reacts as it did in the past | 17.9 | 18.7 | 126.8 | 99 | 6 |
| Fixed deep cut, never reviewed (13.8 or 15.1) | 13.6 | 10.5 | 293 | 67 | 5 |
| Simple rule: storage / days left, monthly | 18.3 | 1.9 | 170.7 | 30 | 2 |
| Monthly review, 50% sure | 22.3 | 26.2 | 66.0 | 83 | 11 |
| **Monthly review, 75% sure (our plan)** | **19.6** | **6.1** | **157.0** | **40** | **6** |
| Monthly review, 90% sure | 18.3 | 2.0 | 180.6 | 26 | 2 |
| 75% sure, never planned below half | 20.3 | 17.3 | 21.2 | 91 | 9 |

More tests, all in `outputs/results.txt`:
* Reviewing every 15, 30, 60 or 90 days gives 5.5, 6.1, 5.9 or 7.5 dry days.
* Planning 2016 to 2025 with only earlier years gives 3.2 dry days, against 33.5 for the current cut.
* Redrawing the 20 years at random puts the starting draw anywhere from 10.7 to 24.2. The first number is rough, so the monthly review matters more.

## Harder tests
All from `stress.py`, saved in `outputs/stress.txt`.
* **5,000 made-up seasons**, some drier than any on record: 5.2 dry days, against 37.0 for the current cut. A steady draw of 15.1 lasts in 73% of them.
* **A city that reacts** by cutting more as the lakes fall, as past records show: 18.7 dry days and 17.9 mcft/day, against 6.1 and 19.6 for our plan. Our plan has 30 more days under half.
* **Low lakes that cannot be drawn at full speed:** 5.6 dry days, against 23.9.
* **The best possible plan**, by dynamic programming: our one-sentence rule gets 63% to 85% of the possible gain when each dry day adds 1 to 4 points to the shortage score. It is good, not optimal.

## Use it: what to draw on a review date
Find the water in the lakes and read across (mcft/day). The full card is in the spreadsheet.

| Water in the lakes, mcft | 25 Jan | 24 Feb | 26 Mar | 25 Apr | 25 May | 24 Jun |
|---|---|---|---|---|---|---|
| 2,000 | 9.6 | 10.6 | 11.8 | 14.6 | 17.8 | 22.1 |
| 2,500 | 11.1 | 12.5 | 14.0 | 17.4 | 20.9 | 26.9 |
| 3,000 | 12.6 | 14.4 | 16.3 | 20.2 | 24.4 | 31.7 |
| 3,500 | 14.2 | 16.4 | 18.6 | 23.0 | 28.0 | 35.5 |
| 4,000 | 16.5 | 18.4 | 21.0 | 25.8 | 31.6 | 35.5 |
| 5,000 | 21.4 | 22.2 | 25.6 | 31.6 | 35.5 | 35.5 |

## What would change the recommendation
| If this is true | Then |
|---|---|
| The city cannot go below half of normal, or the extra supply does not arrive | Same review with a floor of half. Start at 17.8. |
| The lakes hold 6,900 mcft (59% full) or more | Keep the current draw. It passes the 15-year test. |
| Canal water from Andhra Pradesh stops | Plan with the ten driest years. Start at 10.7. |
| Avoiding a dry day is worth less than about half a normal day's water | Keep the current cut. |
| Only the shortage score matters | Use the 50% plan (60.8, against 75.5 for ours). |

**A bad surprise.** If inflow comes in 25% below plan, our plan still has 5.7 dry days, against 44.7 for the current cut.

![Sensitivity](images/5_sensitivity.png)

## Limits
Twenty years is a small sample. The made-up seasons reorder real months, so they cannot contain a month worse than any on record. How a city would react is a guess from past records. The lakes are treated as one tank. Canal water from Andhra Pradesh is a political decision. Desalination, groundwater and Veeranam lake are left out, so a dry day means dry lakes, not zero water in the city. Student model, not an official forecast.

## Files
| File | What it does |
|---|---|
| `model.py` | the balance, the safe draw and the rule |
| `run_all.py` | every number in the report, saved to `outputs/` |
| `stress.py` | made-up seasons, best possible plan, reacting city, low lakes |
| `figures.py`, `build_web.py`, `build_xlsx.py` | make the figures, the page and the spreadsheet |
| `build_data.py`, `data/` | cleaned daily data and how it was made |
| `tests/` | thirteen checks, including the proof's claim |

## Credit
* Daily lake data, 2003 to June 2026: [Reclaim Chennai, from CMWSSB data](https://github.com/reclaimchennai/chennai-water), CC BY 4.0. Combined and cleaned here. Older gaps filled from a [public copy of the same table](https://github.com/Thokhir/Reservoir_levels_Chennai), originally compiled by Sudalai Rajkumar on Kaggle.
* Storage on 26 Dec and "till April": [ANI](https://www.aninews.in/news/national/general-news/chennai-reservoirs-hold-only-3619-mcft-water-supply-possible-till-april-officials20261226093321/). December lake readings: [ETV Bharat](https://www.etvbharat.com/en/state/chennai-faces-summer-water-supply-challenge-as-reservoir-storage-falls-alternate-day-supply-begins-enn26120906737), [News Today](https://newstodaynet.com/2026/12/26/summar-scare-chennai-reservoirs-fall-to-lowest-levels-since-2019/).
* Supply before and after the cut: [NationPress](https://www.nationpress.com/national/chennai-moves-to-alternate-day-water-supply), [The Hindu via KhanList](https://khanlist.com/story/chennai-metrowater-implements-alternate-day-water-supply-f3748f7a).
* Planned extra supply and supply by source: [Live Chennai](https://www.livechennai.com/detailnews.asp?newsid=85677), [DT Next, 12 December](https://www.dtnext.in/news/chennai/chennai-ramps-up-desal-capacity-to-beat-summer), [DT Next, 3 September](https://www.dtnext.in/amp/story/news/chennai/new-desal-plant-to-reduce-chennais-dependence-on-monsoon).
* Made-up seasons: [Lall and Sharma, 1996](https://doi.org/10.1029/95WR02966).
* Theory of early rationing: [Draper and Lund, 2004](https://wla.engineering.ucdavis.edu/papers/DraperLund1.pdf); [You and Cai, 2008](https://experts.illinois.edu/en/publications/hedging-rule-for-reservoir-operations-1-a-theoretical-analysis/).

**AI use.** The author built this project with help from Claude (Anthropic). The author chose the challenge and chose to work on Chennai's water, set the goals and directed the revisions. Claude wrote the code, spreadsheet, web page, figures and draft text, and ran the tests and notebook. The author ran the spreadsheet test, changing the draw to 15.1 and 15.2. The AI's work was checked with exact cases, the December readings, thirteen automated tests, and agreement between three versions of the model. No earlier project was reused.
