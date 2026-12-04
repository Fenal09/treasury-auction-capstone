"""Independent check of Link 1 (Decision 68): a Timeline period filters the Scatter.

Expected counts come from Python's csv module, not pandas and not calc.py.
The browser drag itself is tested separately (see README); this file checks the logic.
Run from the capstone folder:  python tests/test_link1.py
"""
import csv
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import pandas as pd  # noqa: E402  (only to build the Period inputs the app uses)

import calc  # noqa: E402
import charts  # noqa: E402

results = []


def check(name, ok, detail):
    results.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")


rows = []
for r in csv.DictReader(open(calc.DATA_FILE, encoding="utf-8")):
    if r["security_class"] not in ("Nominal note", "Nominal bond"):
        continue
    if r["small_value_test"].strip().lower() == "true" or r["high_yield"] == "" or r["avg_med_yield"] == "":
        continue
    rows.append((r["auction_date"][:7], r["maturity_bucket"]))  # ("YYYY-MM", group)


def expected(first, last):
    sel = [g for m, g in rows if first <= m <= last]
    return len(sel), Counter(sel)


sample = calc.load_sample(calc.load_all())

# L1: reading a drag -> first and last month
pts = [{"x": "2020-03-01"}, {"x": "2020-06-01"}, {"x": "2020-04-01"}]
got = calc.months_in_selection(pts)
check("L1 drag over Mar-Jun 2020 gives that period", got == (pd.Period("2020-03", "M"), pd.Period("2020-06", "M")), got)
check("L2 no drag gives no period (show everything)",
      calc.months_in_selection([]) is None and calc.months_in_selection(None) is None, "None")

periods = [("2010-01", "2010-01"), ("2020-03", "2020-06"), ("2022-01", "2022-12"),
           ("2026-09", "2026-10"), ("2010-01", "2026-10")]
for i, (a, b) in enumerate(periods, start=3):
    shown = calc.filter_months(sample, pd.Period(a, "M"), pd.Period(b, "M"))
    n_exp, groups_exp = expected(a, b)
    fig = charts.scatter_figure(shown)
    drawn = {t.name.split(" (")[0]: len(t.x) for t in fig.data}
    ok = len(shown) == n_exp == sum(drawn.values()) and all(drawn[g] == groups_exp.get(g, 0) for g in drawn)
    check(f"L{i} period {a} to {b}", ok,
          f"app {len(shown)}, Scatter draws {sum(drawn.values())}, independent {n_exp}; by group {drawn}")

dates_ok = calc.filter_months(sample, pd.Period("2022-01", "M"), pd.Period("2022-12", "M"))["auction_date"]
check("L8 filtered auctions really are inside the period",
      dates_ok.min() >= pd.Timestamp("2022-01-01") and dates_ok.max() <= pd.Timestamp("2022-12-31"),
      f"{dates_ok.min():%d %b %Y} to {dates_ok.max():%d %b %Y}")

print(f"\n{sum(results)} of {len(results)} checks passed")
sys.exit(0 if all(results) else 1)
