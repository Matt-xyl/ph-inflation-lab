# Consumer prices in Baguio City and Pangasinan

The November 2026 comparison depends on how much of the budget goes to food. With 40% allocated to food, prices in the hypothetical basket rose faster in Baguio City. At 50%, they rose faster in Pangasinan. The analysis compares both baskets with the monthly all-items consumer price index (CPI) for each area.

![November 2026 basket inflation in Baguio City minus Pangasinan: at 40% food, +0.03932 to +0.36599 percentage points; at 50% food, −0.62987 to −0.30927. Neither range includes zero.](outputs/november-rounding.svg)

Transport stays at 25% in both baskets. Each published CPI level can vary independently by ±0.05 index points in this calculation. [Read the chart as a table](docs/precision-envelope.md) or rebuild it with `python plot_november.py`.

<details>
<summary>Exact ranges in percentage points</summary>

At 40% food, Baguio City's basket inflation is higher. The gap runs from `8681000/220755951` to `242391000/662281613` percentage points.

At 50% food, Pangasinan's is higher. The gap runs from `-17231400/27357277` to `-1692200/5471577` percentage points.

</details>

## Spending weights and regional comparisons

| Branch | Finding |
|---|---|
| [Basket weights](https://github.com/Matt-xyl/ph-regional-inflation/tree/variant/simplex-flip-atlas) | With transport fixed at 25%, the November 2026 ranking changes near 42.97685% food. |
| [Regional comparison](https://github.com/Matt-xyl/ph-regional-inflation/tree/variant/regional-panel) | CAR versus Ilocos gave the opposite inflation ranking to Baguio versus Pangasinan in 17 of 95 paired months. |

## Effect of food spending on the comparison

In November 2026, hold transport at 25% and move some of the housing budget to food. At 40% food, Baguio City's hypothetical basket grew 0.20266 percentage points faster than Pangasinan's. At 50% food it grew 0.46957 points slower. The gap changes sign between 42.9768% and 42.9769% food when you use the published one-decimal indexes. Those digits locate the tie for these inputs; they tell us nothing about the precision of a household budget. Run `python basket_case.py` to check the two sides.

## How much does the published precision matter?

The two November rankings still reverse if each reported CPI level can vary independently by 0.05 index points either way. At 40% food the Baguio-minus-Pangasinan gap ranges from +0.03932 to +0.36599 percentage points. At 50% food it ranges from −0.62987 to −0.30927. Near 42.9768% food either sign is possible.

Run `python precision_envelope.py --all` for all 95 months. Five of the ten switches measured from published levels keep both strict rankings throughout the assumed intervals. The [method and examples](docs/precision-envelope.md) explain the assumption; the [190-row CSV](outputs/basket-precision.csv) gives the exact fractions behind the rounded answers.

## Two different comparisons

The official headline series tracks the year-over-year percentage change in the PSA all-items CPI. You need actual prices in pesos to tell which place is more expensive.

The illustrative baskets use fixed 2018-base weights on three major CPI groups. Their weights do not come from a household survey, and neither basket measures official inflation. The baseline weights food / transport / housing and utilities at 40% / 25% / 35%. The food-heavy basket shifts 10 percentage points from housing and utilities to food (50% / 25% / 25%). Each comparison applies the same weights in both places.

To get a basket index, take the weighted sum of the three CPI levels on the same base. Its year-over-year change is 100 × (index this month / index the same month last year − 1). A fixed-weight average of the three published inflation rates gives a different calculation. If an input is missing, the result stays missing.

See [data/SOURCES.md](data/SOURCES.md) for the sources and exact data vintage. The Philippine Statistics Authority publishes these aggregate statistics under [terms allowing reuse with attribution](https://openstat.psa.gov.ph/About). This analysis is independent of the PSA. It compares a city with a province and does not control for geography, household composition or income.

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

The 95 paired months run from January 2019 to November 2026. Year-over-year all-items CPI growth was higher in Baguio in 49 months and higher in Pangasinan in 46. In November 2026 the published CPI levels give rates of 8.87% for Baguio and 6.33% for Pangasinan. The PSA publishes CPI levels at limited precision, so a rate calculated from those levels can differ slightly from the official rounded rate.

Switching between the two hypothetical baskets reverses the ranking in 10 of 95 months. In November 2026, for example, the baseline basket grew about 0.20 percentage points faster in Baguio, while the food-heavy basket grew about 0.47 points faster in Pangasinan. We don't know which weights best describe what households in either place buy.

![Year-over-year change in all-items CPI in Baguio City and Pangasinan](outputs/headline.svg)

![Illustrative year-over-year inflation gap with two sets of weights](outputs/basket-gap.svg)

[Download the Excel check](outputs/baguio-yoy-check.xlsx). It reproduces the PSA's **7.4%** April 2026 Baguio figure from a CPI of 124.3 in April 2025 and 133.5 in April 2026. See the [revised PSA bulletin, table 1](https://rssocar.psa.gov.ph/system/files/CAR-SSR-2026-026_April-2026_Inflation-Report-Revised.pdf#page=1).

After generating the outputs, run `python verify_build.py` to cross-check the numbers independently and check the files. For an optional OpenSTAT refresh, follow [data/SOURCES.md](data/SOURCES.md).

Implementation and testing were AI-assisted. The public data, basket weights and checks let you repeat the calculation.
