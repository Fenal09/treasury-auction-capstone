"""Calculations for the FA550 capstone. The app shows only what this file computes.

Data: data/auctions_rates_clean.csv, copied unchanged from my A4 project (Decision 60).
"""
from pathlib import Path

import pandas as pd

DATA_FILE = Path(__file__).resolve().parent / "data" / "auctions_rates_clean.csv"
SAMPLE_CLASSES = ["Nominal note", "Nominal bond"]


def load_all(path=DATA_FILE):
    """Read the A4 cleaned file (5,774 auctions x 58 columns)."""
    df = pd.read_csv(path, low_memory=False)
    df["auction_date"] = pd.to_datetime(df["auction_date"])
    return df


def load_sample(all_auctions):
    """The proposal's sample: regular nominal notes and bonds with both yields.

    Leaves out bills, TIPS, FRNs, cash management bills and the small-value test auctions.
    Adds the two measures in the question:
      gap_bp            = (high yield - median accepted yield) x 100, in basis points
      dealer_share_pct  = primary dealers' accepted amount / competitive accepted amount x 100
    """
    s = all_auctions[
        all_auctions["security_class"].isin(SAMPLE_CLASSES)
        & (all_auctions["small_value_test"] != True)  # noqa: E712 (column holds True/False)
        & all_auctions["high_yield"].notna()
        & all_auctions["avg_med_yield"].notna()
    ].copy()
    s["gap_bp"] = (s["high_yield"] - s["avg_med_yield"]) * 100
    s["dealer_share_pct"] = s["primary_dealer_accepted"] / s["comp_accepted"] * 100
    s["month"] = s["auction_date"].dt.to_period("M")
    return s


def monthly_timeline(sample, data_end):
    """Decision 63: pooled monthly median of every sample auction in the month.

    One row per month with n, the median gap and the median dealer share.
    `partial` is True for the month that contains data_end when the data stops
    before that month ends (October 2026: data runs to 8 October).
    """
    t = (
        sample.groupby("month")
        .agg(
            n=("gap_bp", "size"),
            gap_median_bp=("gap_bp", "median"),
            dealer_median_pct=("dealer_share_pct", "median"),
        )
        .reset_index()
    )
    end = pd.Timestamp(data_end)
    t["partial"] = (t["month"] == end.to_period("M")) & (end < t["month"].dt.end_time.dt.normalize())
    t["month_start"] = t["month"].dt.to_timestamp()
    return t


def months_in_selection(points):
    """Link 1 (Decision 68): the first and last month the reader dragged over on the Timeline.

    `points` is Streamlit's list of selected Timeline points; each has an "x" date.
    Returns (first_month, last_month) as pandas Periods, or None when nothing is selected.
    """
    xs = [p["x"] for p in points or [] if p.get("x") is not None]
    if not xs:
        return None
    months = pd.to_datetime(pd.Series(xs)).dt.to_period("M")
    return months.min(), months.max()


def filter_months(sample, first_month, last_month):
    """Auctions held from the start of first_month to the end of last_month."""
    return sample[(sample["month"] >= first_month) & (sample["month"] <= last_month)]


# ---- Results view (Decisions 70-72) ----------------------------------------------
import numpy as np  # noqa: E402

ERA_BINS = [2009, 2014, 2021, 2026]
ERA_LABELS = ["2010-14", "2015-21", "2022-26"]
MIN_EFFECT = 0.10          # the proposal's minimum meaningful effect
N_BOOT = 10_000            # Decision 72
SEED = 550                 # fixed so every run gives the same interval


def add_era(sample):
    out = sample.copy()
    out["era"] = pd.cut(out["auction_date"].dt.year, ERA_BINS, labels=ERA_LABELS).astype(str)
    return out


def average_ranks(values):
    """Ranks 1..n; tied values share the average of their positions (Decision 70)."""
    values = np.asarray(values, dtype=float)
    order = np.argsort(values, kind="mergesort")
    sorted_vals = values[order]
    ranks = np.empty(len(values))
    i = 0
    while i < len(values):
        j = i
        while j + 1 < len(values) and sorted_vals[j + 1] == sorted_vals[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def _corr(a, b):
    a = a - a.mean()
    b = b - b.mean()
    denom = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / denom) if denom > 0 else float("nan")


def _round_gap(gap):
    # gap_bp comes from subtracting yields, so equal gaps can differ in the 12th decimal;
    # round so that truly equal published yields count as ties (Decision 70)
    return np.round(np.asarray(gap, dtype=float), 6)


def pooled_and_group_rho(gap, dealer, group_ids):
    """Decision 71: percentile ranks inside each group, one correlation across all auctions.

    Returns (pooled rho, {group id: within-group Spearman rho}).
    """
    gap = _round_gap(gap)
    dealer = np.asarray(dealer, dtype=float)
    group_ids = np.asarray(group_ids)
    pg = np.empty(len(gap))
    pd_ = np.empty(len(gap))
    groups = {}
    for g in np.unique(group_ids):
        idx = np.flatnonzero(group_ids == g)
        rg, rd = average_ranks(gap[idx]), average_ranks(dealer[idx])
        pg[idx], pd_[idx] = rg / len(idx), rd / len(idx)
        groups[g] = _corr(rg, rd)
    return _corr(pg, pd_), groups


def correlation_results(sample, n_boot=N_BOOT, seed=SEED):
    """Pooled and per-group Spearman rho with 95% month-block bootstrap intervals (Decision 72).

    Each redraw picks, within each era, as many months as the era has, with replacement,
    and keeps every auction of a picked month together.
    """
    s = add_era(sample).reset_index(drop=True)
    s["group"] = s["maturity_bucket"] + " | " + s["era"]
    gap, dealer, gid = s["gap_bp"].to_numpy(), s["dealer_share_pct"].to_numpy(), s["group"].to_numpy()
    pooled, groups = pooled_and_group_rho(gap, dealer, gid)

    month_rows = {}
    for era in ERA_LABELS:
        e = s[s["era"] == era]
        month_rows[era] = [e.index[e["month"] == m].to_numpy() for m in sorted(e["month"].unique())]
    rng = np.random.default_rng(seed)
    boot_pooled = np.empty(n_boot)
    boot_groups = {g: np.empty(n_boot) for g in groups}
    for b in range(n_boot):
        parts = []
        for era in ERA_LABELS:
            months = month_rows[era]
            for k in rng.integers(0, len(months), size=len(months)):
                parts.append(months[k])
        idx = np.concatenate(parts)
        bp, bg = pooled_and_group_rho(gap[idx], dealer[idx], gid[idx])
        boot_pooled[b] = bp
        for g in groups:
            boot_groups[g][b] = bg.get(g, np.nan)

    def interval(x):
        return float(np.nanpercentile(x, 2.5)), float(np.nanpercentile(x, 97.5))

    rows = []
    for g, rho in groups.items():
        lo, hi = interval(boot_groups[g])
        mat, era = g.split(" | ")
        rows.append({"maturity": mat, "era": era, "n": int((gid == g).sum()), "rho": rho, "low": lo, "high": hi})
    table = pd.DataFrame(rows)
    table["maturity"] = pd.Categorical(table["maturity"],
                                       ["Notes 2-3 yr", "Notes 5-7 yr", "Notes 10 yr", "Bonds 20-30 yr"], ordered=True)
    table = table.sort_values(["maturity", "era"]).reset_index(drop=True)
    lo, hi = interval(boot_pooled)
    return {"pooled": pooled, "low": lo, "high": hi, "n": len(s), "groups": table,
            "verdict": verdict(lo, hi), "boot_pooled": boot_pooled,
            "gap_tie_share": float(s.groupby("group")["gap_bp"].transform(
                lambda x: pd.Series(_round_gap(x)).duplicated(keep=False).to_numpy()).mean())}


def verdict(low, high, threshold=MIN_EFFECT):
    """The proposal's rule, fixed on 9 November 2026."""
    if low >= threshold:
        return "Supported"
    if high < threshold:
        return "Wrong"
    return "Inconclusive"
