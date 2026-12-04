"""Plotly figures for the capstone app. The tests check these figures directly."""
import plotly.graph_objects as go
from plotly.subplots import make_subplots

LINE = "#1f4e79"
PARTIAL = "#8a8a8a"
# Decision 66: Okabe-Ito colour-blind-safe colours, legend in maturity order.
MATURITY_ORDER = ["Notes 2-3 yr", "Notes 5-7 yr", "Notes 10 yr", "Bonds 20-30 yr"]
MATURITY_COLOURS = {
    "Notes 2-3 yr": "#0072B2",
    "Notes 5-7 yr": "#E69F00",
    "Notes 10 yr": "#009E73",
    "Bonds 20-30 yr": "#D55E00",
}
DOT_OPACITY = 0.45  # Decision 65: semi-transparent, no jitter


def timeline_figure(timeline, data_end):
    """View 1 (Decisions 63 and 64): pooled monthly medians, both y-axes from zero."""
    full = timeline[~timeline["partial"]]
    partial = timeline[timeline["partial"]]
    last_two = timeline.tail(2)
    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08,
        subplot_titles=(
            "Monthly median yield gap (high yield minus median accepted yield), basis points",
            "Monthly median dealer share of competitive awards, %",
        ),
    )
    panels = [("gap_median_bp", "Median gap", " bp", 1), ("dealer_median_pct", "Median dealer share", "%", 2)]
    for col, label, unit, row in panels:
        fig.add_trace(go.Scatter(
            x=full["month_start"], y=full[col], mode="lines+markers", line=dict(color=LINE, width=1.6),
            marker=dict(size=6, opacity=0),  # invisible, only so a drag can select months (Decision 68)
            customdata=full[["n"]], showlegend=False, name=f"{label} (full months)",
            hovertemplate=f"%{{x|%b %Y}}<br>{label}: %{{y:.1f}}{unit}<br>Auctions: %{{customdata[0]}}<extra></extra>",
        ), row=row, col=1)
        if len(partial):
            fig.add_trace(go.Scatter(
                x=last_two["month_start"], y=last_two[col], mode="lines", hoverinfo="skip",
                line=dict(color=PARTIAL, width=1.6, dash="dot"), showlegend=False, name="partial link",
            ), row=row, col=1)
            fig.add_trace(go.Scatter(
                x=partial["month_start"], y=partial[col], mode="markers", showlegend=False,
                name=f"{label} (partial month)",
                marker=dict(color="white", size=8, line=dict(color=PARTIAL, width=2)),
                customdata=partial[["n"]],
                hovertemplate=(f"%{{x|%b %Y}} (partial month, data to {data_end:%d %b})"
                               f"<br>{label}: %{{y:.1f}}{unit}<br>Auctions: %{{customdata[0]}}<extra></extra>"),
            ), row=row, col=1)
    fig.update_yaxes(rangemode="tozero", row=1, col=1, title_text="bp")
    fig.update_yaxes(rangemode="tozero", row=2, col=1, title_text="%")
    fig.update_layout(height=620, margin=dict(l=60, r=20, t=50, b=40), hovermode="closest", plot_bgcolor="white",
                      dragmode="select", selectdirection="h")  # drag left-right to pick a period (Decision 68)
    fig.update_xaxes(showgrid=True, gridcolor="#eeeeee")
    fig.update_yaxes(showgrid=True, gridcolor="#eeeeee")
    return fig


def scatter_figure(points):
    """View 2 (Decisions 65-67): one dot per auction, coloured by maturity, both axes from zero."""
    fig = go.Figure()
    for group in MATURITY_ORDER:
        g = points[points["maturity_bucket"] == group]
        fig.add_trace(go.Scatter(
            x=g["dealer_share_pct"], y=g["gap_bp"], mode="markers", name=f"{group} ({len(g)})",
            marker=dict(color=MATURITY_COLOURS[group], size=7, opacity=DOT_OPACITY,
                        line=dict(color="white", width=0.5)),
            customdata=list(zip(g["auction_date"].dt.strftime("%d %b %Y"), g["security_term"], g["cusip"])),
            hovertemplate=("%{customdata[0]}: %{customdata[1]}<br>CUSIP %{customdata[2]}"
                           "<br>Dealer share: %{x:.1f}%<br>Yield gap: %{y:.2f} bp<extra>" + group + "</extra>"),
        ))
    fig.update_xaxes(title_text="Primary dealers' share of competitive awards, %", rangemode="tozero",
                     showgrid=True, gridcolor="#eeeeee")
    fig.update_yaxes(title_text="Yield gap (high minus median accepted yield), bp", rangemode="tozero",
                     showgrid=True, gridcolor="#eeeeee")
    fig.update_layout(height=560, margin=dict(l=60, r=20, t=30, b=50), plot_bgcolor="white",
                      hovermode="closest", legend=dict(title_text="Maturity group (auctions)", traceorder="normal"))
    return fig
