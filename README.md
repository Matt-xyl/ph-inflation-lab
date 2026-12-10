# Philippine Inflation Lab

**Did prices rise faster in Baguio City or Pangasinan, and would the answer change for a budget that puts more weight on food?** This portfolio project compares monthly all-items consumer price indexes (CPI) and runs a sensitivity check with two hypothetical baskets.

## Branches & Major Variants

| Branch | Finding |
|---|---|
| [Basket-weight flip atlas](https://github.com/Matt-xyl/ph-inflation-lab/tree/variant/simplex-flip-atlas) | With transport fixed at 25%, the November 2026 ranking changes near 42.97685% food. |
| [Regional comparison](https://github.com/Matt-xyl/ph-inflation-lab/tree/variant/regional-panel) | CAR versus Ilocos gave the opposite inflation ranking to Baguio versus Pangasinan in 17 of 95 paired months. |

## One month, a different answer

In November 2026, keep transport at 25% and shift weight from housing to food. At 40% food, Baguio City's hypothetical basket grew **0.20266 percentage points faster** than Pangasinan's. At 50% food it grew **0.46957 points slower**. A tie occurs between **42.9768% and 42.9769% food**: the sign changes there using the published one-decimal indexes. That precision locates the crossover in this calculation; it doesn't estimate a real household's budget. Run `python basket_case.py` to see both sides of it.

## Two different comparisons

- **Official headline series:** year-over-year percentage change in the PSA all-items CPI. This measures a rate of change, not which place is more expensive in pesos.
- **Illustrative baskets:** fixed 2018-base weights on three major CPI groups, not household survey estimates and not official inflation. The baseline weights food / transport / housing and utilities at 40% / 25% / 35%. The food-heavy case moves 10 percentage points from housing and utilities to food (50% / 25% / 25%). Both apply the same weights to both places so the chart isolates sensitivity to the assumed basket.

For a basket, first compute its index as the weighted sum of the three same-base CPI levels. Then take 100 × (index this month / index the same month last year − 1). Averaging the three published inflation rates with fixed weights is not equivalent. Missing inputs stay missing.

The sources and exact data vintage are in [data/SOURCES.md](data/SOURCES.md). The Philippine Statistics Authority publishes these aggregate statistics under [terms allowing reuse with attribution](https://openstat.psa.gov.ph/About). This is an independent analysis, not an official PSA product. Baguio is a city and Pangasinan is a province; the comparison does not control for geography, household composition, or income.

## Reproduce it

From the repository root, with Python 3.11 or later:

```text
python -m unittest discover -s tests -v
python run_analysis.py
python report_assets.py
python summarize.py
```

On Windows, substitute `py -3.11` if `python` opens the Microsoft Store. The analysis runs on the included CSV without an API key. The SQL is in [sql/](sql/), and [outputs/](outputs/) contains the tables, charts, and workbook.

## What the data show

Across the 95 paired months from January 2019 to November 2026, year-over-year **all-items CPI growth** was higher in Baguio in 49 months and higher in Pangasinan in 46. In November 2026, the rates calculated from the published CPI levels were **8.87% for Baguio** and **6.33% for Pangasinan**. CPI levels are published at limited precision, so computed percentages may differ slightly from official rounded inflation rates.

The two illustrative baskets reverse the ranking in **10 of 95 months**. For example, in November 2026 the baseline basket grew about **0.20 percentage points faster in Baguio**, but the food-heavy basket grew about **0.47 points faster in Pangasinan**. This says the comparison can depend on spending weights, not that either basket reflects what households in those places actually buy.

![Year-over-year change in all-items CPI in Baguio City and Pangasinan](outputs/headline.svg)

![Illustrative year-over-year inflation gap with two sets of weights](outputs/basket-gap.svg)

[Download the Excel check](outputs/baguio-yoy-check.xlsx). It reproduces the PSA's **7.4%** April 2026 Baguio figure from a CPI of 124.3 in April 2025 and 133.5 in April 2026. See the [revised PSA bulletin, table 1](https://rssocar.psa.gov.ph/system/files/CAR-SSR-2026-026_April-2026_Inflation-Report-Revised.pdf#page=1).

Run `python verify_build.py` after generating the outputs for an independent numeric cross-check and basic file validation. The optional OpenSTAT refresh is documented in [data/SOURCES.md](data/SOURCES.md).

Built with AI-assisted implementation and testing. The source data, assumptions, and verification steps are public so the results can be checked without relying on the write-up.
