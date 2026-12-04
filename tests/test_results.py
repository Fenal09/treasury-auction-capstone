"""Independent check of the Results view (Decisions 70-72).

Recomputes every correlation with plain Python (csv, math, its own tie-averaging ranks),
without pandas, numpy or calc.py, and compares with what calc.py gives the app.
Also checks the proposal's verdict rule and that the bootstrap is repeatable.
Run from the capstone folder:  python tests/test_results.py   (takes about half a minute)
"""
import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import calc  # noqa: E402

results = []


def check(name, ok, detail):
    results.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")


def avg_ranks(xs):
    """Tie-averaged ranks written a different way from calc.average_ranks."""
    positions = defaultdict(list)
    for pos, v in enumerate(sorted(xs), start=1):
        positions[v].append(pos)
    mean_pos = {v: sum(p) / len(p) for v, p in positions.items()}
    return [mean_pos[v] for v in xs]


def pearson(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return num / den


def era(year):
    return "2010-14" if year <= 2014 else ("2015-21" if year <= 2021 else "2022-26")


groups = defaultdict(lambda: ([], []))
for r in csv.DictReader(open(calc.DATA_FILE, encoding="utf-8")):
    if r["security_class"] not in ("Nominal note", "Nominal bond"):
        continue
    if r["small_value_test"].strip().lower() == "true" or r["high_yield"] == "" or r["avg_med_yield"] == "":
        continue
    g = (r["maturity_bucket"], era(int(r["auction_date"][:4])))
    groups[g][0].append(round((float(r["high_yield"]) - float(r["avg_med_yield"])) * 100, 6))
    groups[g][1].append(float(r["primary_dealer_accepted"]) / float(r["comp_accepted"]) * 100)

exp_group_rho = {}
all_pg, all_pd = [], []
for g, (gaps, dealers) in groups.items():
    rg, rd = avg_ranks(gaps), avg_ranks(dealers)
    exp_group_rho[g] = pearson(rg, rd)
    all_pg += [x / len(gaps) for x in rg]
    all_pd += [x / len(dealers) for x in rd]
exp_pooled = pearson(all_pg, all_pd)

sample = calc.load_sample(calc.load_all())
res = calc.correlation_results(sample)
table = res["groups"]
got_group = {(str(m), e): rho for m, e, rho in zip(table["maturity"], table["era"], table["rho"])}

check("R1 twelve groups, sizes as in the proposal",
      len(groups) == 12 == len(table) and min(len(v[0]) for v in groups.values()) == 58
      and max(len(v[0]) for v in groups.values()) == 168,
      f"{len(table)} groups, sizes {sorted(len(v[0]) for v in groups.values())}")
check("R2 pooled rho matches", abs(res["pooled"] - exp_pooled) < 1e-9,
      f"app {res['pooled']:.6f}, independent {exp_pooled:.6f}")
worst = max(abs(got_group[g] - exp_group_rho[g]) for g in exp_group_rho)
check("R3 all 12 group rhos match", worst < 1e-9, f"largest difference {worst:.2e}")
check("R4 every auction used once", res["n"] == 1286 == sum(len(v[0]) for v in groups.values()), res["n"])
ties = sum(len(v[0]) - len({x for x in v[0] if v[0].count(x) == 1}) for v in groups.values()) / 1286
check("R5 tie share reported correctly", abs(res["gap_tie_share"] - ties) < 1e-9, f"{res['gap_tie_share']:.1%} of gaps are tied")
check("R6 verdict rule (proposal)",
      calc.verdict(0.10, 0.30) == "Supported" and calc.verdict(0.11, 0.2) == "Supported"
      and calc.verdict(-0.2, 0.099) == "Wrong" and calc.verdict(0.05, 0.10) == "Inconclusive"
      and calc.verdict(-0.05, 0.2) == "Inconclusive",
      "Supported if low >= 0.10; Wrong if high < 0.10; otherwise Inconclusive")
check("R7 verdict follows from the interval", res["verdict"] == calc.verdict(res["low"], res["high"]),
      f"[{res['low']:.3f}, {res['high']:.3f}] -> {res['verdict']}")
a = calc.correlation_results(sample, n_boot=300)
b = calc.correlation_results(sample, n_boot=300)
check("R8 bootstrap repeatable with the fixed seed", a["low"] == b["low"] and a["high"] == b["high"],
      f"[{a['low']:.4f}, {a['high']:.4f}] twice")
check("R9 interval is ordered and contains the estimate's neighbourhood",
      res["low"] < res["pooled"] < res["high"], f"{res['low']:.3f} < {res['pooled']:.3f} < {res['high']:.3f}")
check("R10 10,000 redraws used", len(res["boot_pooled"]) == calc.N_BOOT == 10_000, len(res["boot_pooled"]))

print(f"\nPooled Spearman rho {res['pooled']:.3f}, 95% interval [{res['low']:.3f}, {res['high']:.3f}] -> {res['verdict']}")
print(f"\n{sum(results)} of {len(results)} checks passed")
sys.exit(0 if all(results) else 1)
