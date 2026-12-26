"""Writes tap_budget_model.xlsx: the same daily balance in live spreadsheet formulas, no code needed."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.properties import PageSetupProperties
from model import *
F = lambda **k: Font(name="Arial", size=k.pop("size", 10), **k)
HEAD, INP = PatternFill("solid", fgColor="DCE9FA"), PatternFill("solid", fgColor="FFFF00")
G = gross_inflow(load()); wb = Workbook()
m = wb.active; m.title = "Model"; g = wb.create_sheet("Inflow"); s = wb.create_sheet("Storage"); r = wb.create_sheet("Delivered")
def put(ws, c, v, fmt=None, **k):
    ws[c] = v; ws[c].font = F(**k)
    if fmt: ws[c].number_format = fmt
put(m, "A1", "Tap Budget: test a draw plan for Chennai's five lakes", bold=True, size=14)
put(m, "A2", "Change the yellow cells. All 20 past years replay below, 26 Dec to 14 Oct (293 days). 1 mcft = 28.317 million litres.", color="666666")
rows = [("Storage on 26 Dec 2026", S0, "mcft", "Reported by officials, ANI 26 Dec 2026"),
        ("Draw from day 0", round(CURRENT, 2), "mcft/day", "25.04 = normal 35.5 less the 10 Dec cut of 296 MLD. Try 15.1, then 15.2"),
        ("Review day (0 to 293)", 0, "day", "Example: 60 = 24 Feb 2027"),
        ("Draw after the review day", round(CURRENT, 2), "mcft/day", "Set equal to the first draw for one steady plan"),
        ("Normal draw", D, "mcft/day", "Median recorded, Jan to May 2026"),
        ("Loss coefficient", LAM, "mcft^(1/3)/day", "Loss = coefficient x storage^(2/3), fitted on 118 dry spells"),
        ("Inflow multiplier", 1, "x", "0.75 = every year brings 25% less water"),
        ("Capacity", K, "mcft", "Five lakes combined"),
        ("Shortage score power", 2, "", "Second opinion only. Score = sum over days of (1 - draw/normal)^power, so 0 = no shortage"),
        ("Dry-day cutoff", 0.1, "share of normal", "A day counts as dry when the lakes give less than this share. Try 0.5")]
for j, h in enumerate(("Input", "Value", "Unit", "Source or meaning")): put(m, f"{L(j+1)}4", h, bold=True); m[f"{L(j+1)}4"].fill = HEAD
for i, (a, b, c, d) in enumerate(rows, 5):
    put(m, f"A{i}", a); put(m, f"B{i}", b, "0.0000" if a.startswith("Loss") else "0%" if a.startswith("Dry") else "#,##0.00" if isinstance(b, float) and b < 100 else "#,##0.##" if b == 1 else "#,##0", color="0000FF"); m[f"B{i}"].fill = INP
    put(m, f"C{i}", c); put(m, f"D{i}", d, color="666666")
put(m, "A15", "Result over 20 past years", bold=True); put(m, "B15", "Your plan", bold=True); put(m, "C15", "Unit", bold=True); put(m, "D15", "Check: expected with the original inputs", bold=True)
for c in "ABCD": m[f"{c}15"].fill = HEAD
res = [("Years the plan lasts in full", "=SUM(E24:E43)", "of 20", "10 (with 15.1 in both draw cells: 15. With 15.2: 14)", "0"), ("Years with dry days", '=COUNTIF(C24:C43,">0")', "of 20", "10", "0"), ("Average dry days", "=AVERAGE(C24:C43)", "days of 293", "35.25", "0.00"), ("Worst year", "=MAX(C24:C43)", "dry days", "132", "0"),
       ("Average draw delivered", "=AVERAGE(B24:B43)", "mcft/day", "21.5", "0.0"), ("Shortage score", "=AVERAGE(D24:D43)", "lower is better", "61.6", "0.0"),
       ("Average days under half of normal", "=AVERAGE(F24:F43)", "days of 293", "44.45", "0.00")]
for i, (a, b, c, d, f) in enumerate(res, 16): put(m, f"A{i}", a); put(m, f"B{i}", b, f, bold=True); put(m, f"C{i}", c); put(m, f"D{i}", d, color="666666")
for j, h in enumerate(("Inflow from year", "Average draw (mcft/day)", "Dry days (under the cutoff in B14)", "Shortage score", "Lasts in full? (1 = yes)", "Days under half of normal")): put(m, f"{L(j+1)}23", h, bold=True); m[f"{L(j+1)}23"].fill = HEAD; m[f"{L(j+1)}23"].alignment = Alignment(wrap_text=True)
put(g, "A1", "Gross inflow, mcft/day = recorded storage change + draw + that year's own losses. Derived from CMWSSB data (see README).", bold=True)
put(s, "A1", "Storage at the start of each day, mcft", bold=True); put(r, "A1", "Water delivered from the lakes each day, mcft", bold=True)
for ws in (g, s, r):
    put(ws, "A2", "Day", bold=True); ws.freeze_panes = "B3"
    for j, y in enumerate(YEARS): put(ws, f"{L(j+2)}2", str(y), bold=True)
    for t in range(H + (ws is s)): put(ws, f"A{t+3}", t)
for j, y in enumerate(YEARS):
    c = L(j + 2); i = 24 + j
    put(m, f"A{i}", str(y)); put(m, f"B{i}", f"=AVERAGE(Delivered!{c}3:{c}{H+2})", "0.0"); put(m, f"C{i}", f'=COUNTIF(Delivered!{c}3:{c}{H+2},"<"&($B$14*$B$9))', "0"); put(m, f"F{i}", f'=COUNTIF(Delivered!{c}3:{c}{H+2},"<"&(0.5*$B$9))', "0")
    put(m, f"D{i}", f"=SUMPRODUCT((1-Delivered!{c}3:{c}{H+2}/$B$9)^$B$13)", "0.0"); put(m, f"E{i}", f"=IF(SUM(Delivered!{c}3:{c}{H+2})>=MIN($B$6,$B$9)*MIN($B$7,293)+MIN($B$8,$B$9)*(293-MIN($B$7,293))-0.01,1,0)", "0"); put(s, f"{c}3", "=Model!$B$5", "#,##0")
    for t in range(H):
        n = t + 3; put(g, f"{c}{n}", round(float(G[j, t]), 3), "0.0", color="0000FF")
        av = f"MAX(0,Storage!{c}{n}+Inflow!{c}{n}*Model!$B$11-Model!$B$10*Storage!{c}{n}^(2/3))"
        put(r, f"{c}{n}", f"=MIN({av},Model!$B$9,IF($A{n}<Model!$B$7,Model!$B$6,Model!$B$8))", "0.0")
        put(s, f"{c}{n+1}", f"=MIN(Model!$B$12,{av}-Delivered!{c}{n})", "#,##0")
for c, w in zip("ABCDEF", (34, 17, 22, 74, 16, 16)): m.column_dimensions[c].width = w

for row in m["C5:C43"]:
    if row[0].row < 23 and row[0].row != 15: row[0].alignment = Alignment(indent=1)
k = wb.create_sheet("Decision card", 1); card = pd.read_csv("outputs/decision_card.csv", index_col=0)
put(k, "A1", "Decision card: the draw to set, mcft/day", bold=True, size=14); put(k, "A2", "On a review date, find the water in the five lakes and read across. Between two rows, take the value in between. Values computed by run_all.py from all 20 years (75% sure).", color="666666")
put(k, "A4", "Water in the lakes, mcft", bold=True); k["A4"].fill = HEAD
for j, d in enumerate(card.columns): put(k, f"{L(j+2)}4", pd.Timestamp(d).strftime("%d %b %Y"), bold=True); k[f"{L(j+2)}4"].fill = HEAD; k[f"{L(j+2)}4"].alignment = Alignment(horizontal="right"); k.column_dimensions[L(j+2)].width = 14
for i, (st, row) in enumerate(card.iterrows(), 5):
    put(k, f"A{i}", int(st), "#,##0")
    for j, v in enumerate(row): put(k, f"{L(j+2)}{i}", float(v), "0.0")
k.column_dimensions["A"].width = 26; k.freeze_panes = "B5"; k.sheet_view.showGridLines = False; k.page_setup.orientation = "landscape"
m.page_setup.orientation = "landscape"; m.page_setup.fitToWidth = 1; m.page_setup.fitToHeight = 0; m.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
m.freeze_panes = "A5"; m.sheet_view.showGridLines = False
wb.save("tap_budget_model.xlsx")
