"""Independent check of the Scatter (Decisions 65-67) and the axis rule for both views (64, 67).

Expected values come from Python's csv module, not pandas and not calc.py.
The figure is the one the app draws (charts.scatter_figure), read trace by trace.
Run from the capstone folder:  python tests/test_scatter.py
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import calc  # noqa: E402
import charts  # noqa: E402

results = []


def check(name, ok, detail):
    results.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")


# ---- independent expected values -----------------------------------------------
expected = defaultdict(list)  # maturity group -> list of (dealer share %, gap bp)
for r in csv.DictReader(open(calc.DATA_FILE, encoding="utf-8")):
    if r["security_class"] not in ("Nominal note", "Nominal bond"):
        continue
    if r["small_value_test"].strip().lower() == "true" or r["high_yield"] == "" or r["avg_med_yield"] == "":
        continue
    x = float(r["primary_dealer_accepted"]) / float(r["comp_accepted"]) * 100
    y = (float(r["high_yield"]) - float(r["avg_med_yield"])) * 100
    expected[r["maturity_bucket"]].append((x, y))

# ---- the figure the app draws ---------------------------------------------------
all_auctions = calc.load_all()
sample = calc.load_sample(all_auctions)
fig = charts.scatter_figure(sample)
traces = list(fig.data)

check("S1 one trace per maturity group, in maturity order",
      [t.name.split(" (")[0] for t in traces] == charts.MATURITY_ORDER,
      [t.name for t in traces])
total = sum(len(t.x) for t in traces)
check("S2 every auction drawn once", total == 1286 == sum(len(v) for v in expected.values()),
      f"{total} dots drawn, {sum(len(v) for v in expected.values())} expected")
worst = 0.0
counts_ok = True
for t in traces:
    group = t.name.split(" (")[0]
    got = sorted(zip(t.x, t.y))
    exp = sorted(expected[group])
    counts_ok &= len(got) == len(exp)
    if len(got) == len(exp):
        worst = max([worst] + [max(abs(a[0] - b[0]), abs(a[1] - b[1])) for a, b in zip(got, exp)])
check("S3 group counts match", counts_ok,
      {t.name.split(" (")[0]: len(t.x) for t in traces})
check("S4 every dot at its real values (no jitter)", counts_ok and worst < 1e-9,
      f"largest difference from the independent values {worst:.2e}")
check("S5 dots semi-transparent (Decision 65)",
      all(t.marker.opacity == charts.DOT_OPACITY == 0.45 for t in traces),
      f"opacity {[t.marker.opacity for t in traces]}")
check("S6 Okabe-Ito colours by group (Decision 66)",
      all(t.marker.color == charts.MATURITY_COLOURS[t.name.split(' (')[0]] for t in traces),
      {t.name.split(" (")[0]: t.marker.color for t in traces})
check("S7 Scatter axes start at zero (Decision 67)",
      fig.layout.xaxis.rangemode == "tozero" and fig.layout.yaxis.rangemode == "tozero",
      f"x {fig.layout.xaxis.rangemode}, y {fig.layout.yaxis.rangemode}")
tl = charts.timeline_figure(calc.monthly_timeline(sample, all_auctions["auction_date"].max()),
                            all_auctions["auction_date"].max())
check("S8 Timeline axes start at zero (Decision 64)",
      tl.layout.yaxis.rangemode == "tozero" and tl.layout.yaxis2.rangemode == "tozero",
      f"top {tl.layout.yaxis.rangemode}, bottom {tl.layout.yaxis2.rangemode}")
distinct = len({round(y, 6) for v in expected.values() for _, y in v})
check("S9 distinct gap values quoted in the caption", distinct == sample["gap_bp"].round(6).nunique() == 95,
      f"{distinct} distinct gap values")
pairs = [p for v in expected.values() for p in v]
exact_dupes = len(pairs) - len(set(pairs))
check("S10 no two auctions at exactly the same point", exact_dupes == 0, f"{exact_dupes} exact duplicates")

print(f"\n{sum(results)} of {len(results)} checks passed")
sys.exit(0 if all(results) else 1)
