# FA550 Capstone — Treasury Auction Analysis

This project looks at whether Treasury auctions where primary dealers receive a larger share of competitive awards also have a wider yield gap.

I built an interactive dashboard using Python, Streamlit, and Plotly.

## Open the dashboard

https://fenal-treasury-auctions.streamlit.app

The Results section can take 15 to 30 seconds the first time it loads because it runs 10,000 bootstrap redraws.

## Data

I used the cleaned Treasury auction dataset from my A4 assignment. The full cleaned file has 5,774 rows and 58 columns. For this project, I selected 1,286 regular nominal Treasury note and bond auctions from January 2010 to October 2026.

The cleaned file was built from public data:

- Treasury Securities Auctions data from Fiscal Data (U.S. Treasury), downloaded on 9 October 2026 (5,777 rows × 114 columns).
- FRED daily series DFF, DGS2, and DGS10 (fed funds rate and 2-year and 10-year Treasury yields), joined on the auction date.

The yield gap is the high accepted yield minus the median accepted yield, measured in basis points. Dealer share is the percentage of competitive awards received by primary dealers.

The four raw files are in `data/raw/`. The three FRED series are public domain (citation requested): Board of Governors of the Federal Reserve System (US), retrieved from FRED, Federal Reserve Bank of St. Louis. `DATA_DICTIONARY.md` explains the columns the dashboard uses.

## How to use the dashboard

1. **Timeline:** View monthly median yield gaps and dealer shares. Drag across the chart to select a period.
2. **Scatter:** See individual auctions, grouped by maturity. Selecting a period on the Timeline filters the Scatter. Click **Show all auctions** to reset.
3. **Results:** See the overall correlation and results for 12 maturity-and-era groups.

## Main finding

The pooled Spearman correlation is approximately +0.27, with a 95% bootstrap interval from +0.21 to +0.33. This meets the +0.10 threshold set in my proposal.

However, not every group has the same result. The relationship is negative for 2–3-year notes in 2010–2014, and some groups have uncertain results.

This is an association, not proof that dealer share causes the yield gap to change.

## Run the project locally

I tested this with Python 3.12 on Windows. Install Python, then download or clone this repository. Open a terminal inside the project folder and run:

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

Each file checks the app's numbers against a separate calculation and ends with a line like `11 of 11 checks passed`. In total, there are 39 checks (11 + 10 + 8 + 10).

## Rebuild the cleaned data

My A3/A4 pipeline notebook, `pipeline/a3_pipeline_revised.ipynb`, builds the cleaned file from the four raw files in `data/raw/`. To rebuild it, run these from the project folder:

```bash
python -m pip install pandas numpy matplotlib nbconvert ipykernel
python -m nbconvert --to notebook --execute pipeline/a3_pipeline_revised.ipynb --output a3_pipeline_rebuilt.ipynb
```

This writes the rebuilt file to `data/clean/auctions_rates_clean.csv`, plus some validation charts in `pipeline/a3_validation_charts/`. It does not change the original notebook or `data/auctions_rates_clean.csv`. To compare the rebuilt file with the one the app uses, run:

```bash
python -c "a=open('data/clean/auctions_rates_clean.csv','rb').read(); b=open('data/auctions_rates_clean.csv','rb').read(); print('Exact same bytes:', a==b); print('Same bytes apart from line endings:', a.replace(b'\r\n',b'\n')==b.replace(b'\r\n',b'\n'))"
```

The second line should print `True`. On Mac or Linux the first line should also be `True`. On Windows it may say `False`, because pandas writes Windows line endings (`\r\n`) and my file uses `\n`. The data itself is the same.

I tested this on Windows with Python 3.12 from a fresh download of this repository on 5 December 2026: the second line printed `True`.

## Check the Timeline filter in the browser

The tests check the filter logic, but not the mouse drag itself. To check it by hand:

1. On the Timeline, drag across February to May 2022.
2. The Scatter heading should say **Showing 28 of 1,286 auctions**.
3. Click **Show all auctions**. The heading should go back to all 1,286 auctions.

## Limitations

- Auctions in the same period can be affected by similar market conditions.
- Many yield gaps have tied values because published yields are rounded.
- Maturity groups do not all show the same relationship.
- The Results view uses the full dataset, even when the Timeline filters the Scatter.
- Some dots sit on top of each other, so a few auctions are hard to hover over.
- There is no detail panel for a single auction. I cut this feature to finish the core views.

This project was developed for the FA550 Data Visualization Applications Capstone at Stevens Institute of Technology.
