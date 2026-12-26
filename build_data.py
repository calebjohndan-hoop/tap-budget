"""Rebuild data/lakes_daily.csv from the two public sources (needs internet + git).
You do NOT need to run this to reproduce results: the output file is included.

    git clone https://github.com/reclaimchennai/chennai-water            src1
    git clone https://github.com/Thokhir/Reservoir_levels_Chennai        src2
    python build_data.py src1 src2
"""
import sys
import pandas as pd

CFS_DAY_TO_MCFT = 0.0864          # 1 cusec for 86,400 s = 86,400 cft = 0.0864 mcft
KTK = "Kannankottai Thervoy Kandigai"
CORE = ["Poondi", "Cholavaram", "Redhills", "Chembarambakkam"]


def build(src1, src2):
    d = pd.read_csv(f"{src1}/data/chennai_daily.csv", parse_dates=["date"])
    d = d.drop_duplicates(["date", "reservoir"])
    p = d.pivot(index="date", columns="reservoir")
    days = pd.date_range("2004-01-01", d.date.max())
    S = p.storage_mcft.reindex(days)[CORE + [KTK]]
    # Older days where the board printed "-" are filled from the 2004-2019 copy of the same table
    k = pd.read_csv(f"{src2}/chennai_reservoir_levels.csv")
    k.index = pd.to_datetime(k.pop("Date"), dayfirst=True)
    k.columns = ["Poondi", "Cholavaram", "Redhills", "Chembarambakkam"]
    filled = 0
    for c in CORE:
        miss = S[c].isna()
        S[c] = S[c].fillna(k[c].reindex(days))
        filled += int((miss & S[c].notna()).sum())
    # Typing errors: a value > 400 mcft away from its 9-day median (both sides) is replaced
    spikes = 0
    for c in CORE:
        med = S[c].rolling(9, center=True, min_periods=3).median()
        bad = (S[c] - med).abs() > 400
        # a genuine flood keeps its new level; a typo comes back within 4 days
        back = (S[c].shift(4) - S[c].shift(-4)).abs() < 400
        S.loc[bad & back, c] = med[bad & back]
        spikes += int((bad & back).sum())
    S[CORE] = S[CORE].interpolate()
    ktk = S[KTK].interpolate()                       # fifth lake reported from Feb 2020
    first = S[KTK].first_valid_index()
    total = S[CORE].sum(axis=1) + ktk.fillna(0)
    # Water drawn for the city = recorded outflow of the two lakes that feed treatment plants
    out = p.outflow_cusecs.reindex(days)[["Redhills", "Chembarambakkam"]] * CFS_DAY_TO_MCFT
    draw = out.fillna(0).sum(axis=1)
    change = total.shift(-1) - total
    change.loc[first - pd.Timedelta(days=1)] -= ktk.loc[first]   # new lake joining is not inflow
    o = pd.DataFrame({"storage_mcft": total, "draw_mcft_day": draw,
                      "net_inflow_mcft_day": change + draw}).round(3)
    o.index.name = "date"
    print(f"filled {filled} lake-days from source 2, repaired {spikes} typing-error lake-days")
    return o.iloc[:-1]


if __name__ == "__main__":
    build(*sys.argv[1:3]).to_csv("data/lakes_daily.csv")
