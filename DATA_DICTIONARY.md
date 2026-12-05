# Data dictionary

This covers the columns my dashboard uses. The full cleaned file, `data/auctions_rates_clean.csv`, has 5,774 rows (one per auction) and 58 columns. The other columns come straight from the Fiscal Data auction file or from FRED, and the app does not use them.

## Columns from the cleaned file

| Column | What it is | Example |
|---|---|---|
| `auction_date` | Date of the auction | `2010-01-14` |
| `cusip` | The security's ID code. Reopenings repeat it, so `cusip` + `auction_date` is the unique key | `912810QD3` |
| `security_term` | The term as Treasury publishes it (shown on hover) | `29-Year 10-Month` |
| `security_class` | Bill, CMB, FRN, TIPS, Nominal note or Nominal bond. Added in my A4 pipeline | `Nominal bond` |
| `maturity_bucket` | Group based on the years between issue and maturity. My sample uses Notes 2-3 yr, Notes 5-7 yr, Notes 10 yr and Bonds 20-30 yr | `Bonds 20-30 yr` |
| `small_value_test` | `True` for Treasury's $25 million small-value test auctions, where only primary dealers bid. Left out of my sample | `False` |
| `high_yield` | Highest yield Treasury accepted, in percent | `4.64` |
| `avg_med_yield` | Median yield of the accepted bids, in percent | `4.607` |
| `primary_dealer_accepted` | Amount awarded to primary dealers, in dollars | `7058196500` |
| `comp_accepted` | Total competitive amount awarded, in dollars | `12982574200` |
| `DFF`, `DGS2`, `DGS10` | FRED rates on the auction date, in percent. Used in A4, not in this dashboard | |
| `rate_date`, `rate_missing` | The FRED date that was joined, and a flag for the 3 auctions with no same-day rate | |

## Columns the app calculates (`calc.py`)

| Column | Formula | Example (row above) |
|---|---|---|
| `gap_bp` | (`high_yield` − `avg_med_yield`) × 100, in basis points | (4.64 − 4.607) × 100 = 3.3 |
| `dealer_share_pct` | `primary_dealer_accepted` ÷ `comp_accepted` × 100 | 54.4 |
| `era` | 2010-14, 2015-21 or 2022-26, from the auction year | `2010-14` |
| `month` | Calendar month of the auction, used for the Timeline and the bootstrap | `2010-01` |

## The sample

My dashboard uses the 1,286 auctions where `security_class` is Nominal note or Nominal bond, `small_value_test` is not True, and both `high_yield` and `avg_med_yield` are present. That covers 12 Jan 2010 to 8 Oct 2026.
