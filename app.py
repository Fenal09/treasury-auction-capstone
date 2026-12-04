
"""FA550 capstone: Visual Analytics System. Views so far: Timeline (View 1), Scatter (View 2), Link 1.

Run from this folder:  .\\.venv\\Scripts\\python.exe -m streamlit run app.py
"""
import streamlit as st

import calc
import charts

st.set_page_config(page_title="FA550 capstone: dealer share and the yield gap", layout="wide")


@st.cache_data
def get_data():
    all_auctions = calc.load_all()
    sample = calc.load_sample(all_auctions)
    data_end = all_auctions["auction_date"].max()
    return sample, calc.monthly_timeline(sample, data_end), data_end


sample, timeline, data_end = get_data()

st.title("Dealer award share and the yield gap at Treasury note and bond auctions")
st.caption(
    f"{len(sample):,} regular nominal note and bond auctions, "
    f"{sample['auction_date'].min():%d %b %Y} to {data_end:%d %b %Y}. "
    "Bills, TIPS, FRNs, cash management bills and the small-value test auctions are left out."
)

# ---- View 1: Timeline ----------------------------------------------------------
st.subheader("1. Timeline")
st.markdown("**Drag left or right across the Timeline to pick a period.** The Scatter below then shows only "
            "the auctions in those months. Double-click the Timeline or press *Show all auctions* to clear it.")
if "timeline_key" not in st.session_state:
    st.session_state["timeline_key"] = 0
event = st.plotly_chart(
    charts.timeline_figure(timeline, data_end), width="stretch",
    on_select="rerun", selection_mode=("box",), key=f"timeline_{st.session_state['timeline_key']}",
)
period = calc.months_in_selection(event.selection.points if event else None)
by_group = sample.groupby("maturity_bucket")["gap_bp"].median()
st.caption(
    f"Each point is the median of the {timeline['n'].min()} to {timeline['n'].max()} auctions held that month "
    f"({len(timeline)} months). Hover to see how many. October 2026 is partial (hollow point, dotted line): "
    f"the data ends on {data_end:%d %B %Y}. The months mix maturities, and bonds have wider gaps than 2 to "
    f"3-year notes (median {by_group['Bonds 20-30 yr']:.1f} bp against {by_group['Notes 2-3 yr']:.1f} bp). "
    "Bonds are a larger part of each month from 2020, when the 20-year bond returned, so part of any later "
    "rise in the gap can come from the mix rather than from the auctions themselves. The correlation in the "
    "Results view ranks within each maturity group and era to remove this."
)

# ---- View 2: Scatter -----------------------------------------------------------
st.subheader("2. Scatter: dealer share against the yield gap, one dot per auction")
if period is None:
    shown = sample
    st.markdown(f"**Showing all {len(shown):,} auctions** (no period picked on the Timeline).")
else:
    first, last = period
    shown = calc.filter_months(sample, first, last)
    n_months = (last - first).n + 1
    st.markdown(f"**Showing {len(shown):,} of {len(sample):,} auctions** held from "
                f"{first.strftime('%b %Y')} to {last.strftime('%b %Y')} ({n_months} months), "
                "the period picked on the Timeline.")
    if st.button("Show all auctions"):
        st.session_state["timeline_key"] += 1  # a fresh Timeline widget has no selection
        st.rerun()
st.plotly_chart(charts.scatter_figure(shown), width="stretch")
st.caption(
    f"Across all {len(sample):,} auctions the yield gap takes only {sample['gap_bp'].round(6).nunique()} different "
    "values because many yields are published with one or two decimals, so the dots form horizontal bands. "
    "Dots are see-through and not moved, so darker spots are where auctions sit close together. "
    "Hover for each auction's exact values. Click a group in the legend to hide or show it."
)

# ---- View 3: Results -------------------------------------------------------------
st.subheader("3. Results: is a larger dealer share linked to a wider yield gap?")


@st.cache_data(show_spinner="Computing 10,000 bootstrap redraws (about 15 to 30 seconds the first time)...")
def get_results(_sample):
    return calc.correlation_results(_sample)


res = get_results(sample)
st.markdown(
    f"**Pooled Spearman correlation: {res['pooled']:+.2f}** "
    f"(95% interval {res['low']:+.2f} to {res['high']:+.2f}), all {res['n']:,} auctions, "
    "each auction ranked only against auctions of the same maturity group and era."
)
st.markdown(
    f"**By the rule set in my proposal: {res['verdict']}.** The minimum meaningful effect is "
    f"{calc.MIN_EFFECT:+.2f}. *Supported* means the whole interval is at or above it, *Wrong* means the whole "
    "interval is below it, and anything in between is *Inconclusive*."
)
tbl = res["groups"].rename(columns={"maturity": "Maturity group", "era": "Era", "n": "Auctions",
                                    "rho": "Spearman rho", "low": "95% low", "high": "95% high"})
st.dataframe(
    tbl.style.format({"Spearman rho": "{:+.2f}", "95% low": "{:+.2f}", "95% high": "{:+.2f}"}),
    hide_index=True, width="stretch",
)
st.caption(
    "How this is computed. Ranks use all auctions (the Timeline selection does not change this view). "
    f"{res['gap_tie_share']:.0%} of yield gaps tie with another auction in the same group because many yields "
    "are published with few decimals; tied auctions share the average of their ranks. The interval comes from "
    f"{calc.N_BOOT:,} redraws of whole months within each era (fixed seed {calc.SEED}), so auctions from the same "
    "month stay together. This is a correlation, not a cause: both measures can rise in volatile markets, and "
    "ranking within maturity and era reduces that but does not remove it. The groups do not all agree, which "
    "the table shows."
)
