# FA550 Capstone — Treasury Auction Analysis

This project looks at whether Treasury auctions where primary dealers receive a larger share of competitive awards also have a wider yield gap.

I built an interactive dashboard using Python, Streamlit, and Plotly.

## Open the dashboard

https://fenal-treasury-auctions.streamlit.app

## Data

I used the cleaned Treasury auction dataset from my A4 assignment. The full file has 5,774 rows and 58 columns. For this project, I selected 1,286 regular nominal Treasury note and bond auctions from January 2010 to October 2026.

The yield gap is the high accepted yield minus the median accepted yield, measured in basis points. Dealer share is the percentage of competitive awards received by primary dealers.

## How to use the dashboard

1. **Timeline:** View monthly median yield gaps and dealer shares. Drag across the chart to select a period.
2. **Scatter:** See individual auctions, grouped by maturity. Selecting a period on the Timeline filters the Scatter. Click **Show all auctions** to reset.
3. **Results:** See the overall correlation and results for 12 maturity-and-era groups.

## Main finding

The pooled Spearman correlation is approximately +0.27, with a 95% bootstrap interval from +0.21 to +0.33. This meets the +0.10 threshold set in my proposal.

However, not every group has the same result. The relationship is negative for 2–3-year notes in 2010–2014, and some groups have uncertain results.

This is an association, not proof that dealer share causes the yield gap to change.

## Run the project locally

Install Python, then download or clone this repository. Open a terminal inside the project folder and run:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The app uses `data/auctions_rates_clean.csv` from this repository.

## Run the tests

From the project folder, run:

```bash
python tests/test_timeline.py
python tests/test_scatter.py
python tests/test_link1.py
python tests/test_results.py
```

## Limitations

- Auctions in the same period can be affected by similar market conditions.
- Many yield gaps have tied values because published yields are rounded.
- Maturity groups do not all show the same relationship.
- The Results view uses the full dataset, even when the Timeline filters the Scatter.
- Clicking an individual auction does not yet open a separate detail panel.

This project was developed for the FA550 Data Visualization Applications Capstone at Stevens Institute of Technology.
