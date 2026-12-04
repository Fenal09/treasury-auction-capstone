"""Independent check of the Timeline (Decision 62 and 63).

Recomputes the sample and every monthly median with Python's csv and statistics modules,
without pandas and without calc.py, then compares with what calc.py gives the app.
Run from the capstone folder:  python tests/test_timeline.py
"""
import csv
import statistics
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import calc  # noqa: E402  (only used for the comparison, never for the expected values)

results = []


def check(name, ok, detail):
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")


# ---- independent recomputation -------------------------------------------------
rows = list(csv.DictReader(open(calc.DATA_FILE, encoding="utf-8")))
all_dates = [date.fromisoformat(r["auction_date"][:10]) for r in rows]
data_end = max(all_dates)

by_month = defaultdict(lambda: {"gap": [], "dealer": []})
n_sample = 0
for r in rows:
    if r["security_class"] not in ("Nominal note", "Nominal bond"):
        continue
    if r["small_value_test"].strip().lower() == "true":
        continue
    if r["high_yield"] == "" or r["avg_med_yield"] == "":
        continue
    n_sample += 1
    d = date.fromisoformat(r["auction_date"][:10])
    key = f"{d.year}-{d.month:02d}"
    by_month[key]["gap"].append((float(r["high_yield"]) - float(r["avg_med_yield"])) * 100)
    by_month[key]["dealer"].append(float(r["primary_dealer_accepted"]) / float(r["comp_accepted"]) * 100)

expected = {
    k: (len(v["gap"]), statistics.median(v["gap"]), statistics.median(v["dealer"]))
    for k, v in by_month.items()
}

# ---- what the app shows --------------------------------------------------------
all_auctions = calc.load_all()
sample = calc.load_sample(all_auctions)
timeline = calc.monthly_timeline(sample, all_auctions["auction_date"].max())
got = {str(m): (n, g, d) for m, n, g, d in
       timeline[["month", "n", "gap_median_bp", "dealer_median_pct"]].itertuples(index=False)}

# ---- checks ---------------------------------------------------------------------
check("T1 raw file size", len(rows) == 5774, f"{len(rows)} rows (expected 5,774)")
check("T2 sample size", n_sample == 1286 and len(sample) == 1286,
      f"independent {n_sample}, app {len(sample)} (expected 1,286, as in the proposal)")
check("T3 no missing dealer share", sample["dealer_share_pct"].notna().all(),
      f"{int(sample['dealer_share_pct'].isna().sum())} missing")
check("T4 same months", sorted(got) == sorted(expected),
      f"app {len(got)} months, independent {len(expected)}, from {min(expected)} to {max(expected)}")
check("T5 counts add up", sum(v[0] for v in got.values()) == n_sample,
      f"monthly n sums to {sum(v[0] for v in got.values())}")
n_diff = [k for k in expected if got.get(k, (None,))[0] != expected[k][0]]
check("T6 monthly n match", not n_diff, f"{len(n_diff)} months differ")
gap_diff = max(abs(got[k][1] - expected[k][1]) for k in expected)
dealer_diff = max(abs(got[k][2] - expected[k][2]) for k in expected)
check("T7 monthly median gap match", gap_diff < 1e-9, f"largest difference {gap_diff:.2e} bp")
check("T8 monthly median dealer share match", dealer_diff < 1e-9, f"largest difference {dealer_diff:.2e} points")
partial = timeline.loc[timeline["partial"], "month"].astype(str).tolist()
check("T9 only Oct 2026 is partial", partial == ["2026-10"] and data_end == date(2026, 10, 8),
      f"partial months {partial}; data ends {data_end}")
thin = {k: v[0] for k, v in expected.items() if v[0] < 6}
check("T10 thin months", thin == {"2015-10": 5, "2026-10": 3}, f"months with fewer than 6 auctions: {thin}")
all_gap = statistics.median([g for v in by_month.values() for g in v["gap"]])
all_dealer = statistics.median([g for v in by_month.values() for g in v["dealer"]])
check("T11 proposal figures", round(all_gap, 1) == 4.7 and round(all_dealer, 1) == 27.1,
      f"median gap {all_gap:.1f} bp, median dealer share {all_dealer:.1f}% (proposal: 4.7 and 27.1)")

print(f"\n{sum(results)} of {len(results)} checks passed")
sys.exit(0 if all(results) else 1)
