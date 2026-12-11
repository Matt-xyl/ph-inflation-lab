# Which basket rankings survive rounded CPI inputs?

The public levels put two nearby November 2026 baskets on opposite sides of a tie. At 42.9768% food, 25% transport and 32.0232% housing, the published gap is just above zero. Could the same reported levels support the opposite answer? Under the precision assumption below, yes. The possible gap runs from about −0.16242 to +0.16242 percentage points.

For the wider change from 40% to 50% food, the historical finding is firmer. With transport fixed at 25%, November's first interval is entirely positive and the second entirely negative:

| Food / transport / housing | Gap from published levels | Possible gap in percentage points | Higher inflation throughout the box |
|---|---:|---:|---|
| 40% / 25% / 35% | +0.20266 | [+0.03932, +0.36599] | Baguio City |
| 50% / 25% / 25% | −0.46957 | [−0.62987, −0.30927] | Pangasinan |

The gaps are **Baguio City basket inflation minus Pangasinan basket inflation**. Values in this table are rounded to five decimals; the program compares exact fractions. The sign says which basket grew faster. It says nothing about where it costs more to live.

## Run it

With Python 3.11+ in a source checkout, run:

```text
python precision_envelope.py
python precision_envelope.py --month 2026-11 --weights 0.429768 0.25 0.320232
python precision_envelope.py --all
python precision_envelope.py --verify-release
```

No packages or live data are needed. Weights follow food, transport, housing and must total exactly one. Decimal input and fractions such as `1/4` are accepted. Try `--half-width 0` to recover the calculation with published levels taken as exact. To save exact results, add `--write-new results.csv`; the command refuses to overwrite an existing file. The provided [standard CSV](../outputs/basket-precision.csv) contains both baskets for each of the 95 months. An entry such as `7/30` is an exact number of percentage points, not two separate observations. The verification command checks the input file's recorded hash and rebuilds the CSV byte for byte.

## The calculation

Assume each positive-weight published CPI level can be anywhere in the **closed interval** from its reported value minus 0.05 to its reported value plus 0.05 index points. Treat all such values as separately free to vary inside those limits. The half-width is a sensitivity choice based on one-decimal reporting. We have not verified a PSA midpoint rounding policy; including both endpoints avoids assuming one. There are no draws, probabilities or confidence levels in this calculation. Shared estimation errors, revisions and real household purchasing weights are outside it.

Let A and B be the current and year-earlier *weighted index levels* for Baguio City, and C and D the corresponding levels for Pangasinan. The exact published gap in percentage points is 100(A/B − C/D). Nonnegative weights totaling one move each weighted level by at most the common half-width h. Because all relevant intervals are positive, the smallest and largest gaps are:

```text
lower = 100((A − h)/(B + h) − (C + h)/(D − h))
upper = 100((A + h)/(B − h) − (C − h)/(D + h))
```

For the lower bound, lower every Baguio current and Pangasinan prior component, and raise every Baguio prior and Pangasinan current component. This one choice attains the displayed formula inside the assumed box. Reverse all signs for the upper bound. An interval touching zero cannot certify a *strict* ranking. If both ends equal zero, every allowed input ties. A missing positive-weight component leaves the result missing; a zero-weight component has no effect. The tool refuses a bound that could make a relevant level zero or negative.

## What happens over 95 months?

Of the 95 baseline baskets, 52 favor Baguio City throughout the assumed box, 31 favor Pangasinan and 12 lack a strict ranking. For the food-heavy basket the counts are 61, 29 and 5. All 190 rows use the same snapshot and source geography.

At the published levels, the 40% and 50% food baskets switch the ranking in the original 10 months. In five of those months, both directions hold for *every* allowed set of index levels: March and June 2022, January and February 2023, and November 2026. This check uses the same underlying city and month inputs for both baskets: if one gap stays strictly positive throughout the box and the other stays strictly negative throughout it, the reversal survives. An interval containing zero does not tell us which sign is likely. Do not add monthly intervals together or treat them as independent chances.

The tests compare the analytic endpoints to all 4,096 corner choices of an independent twelve-cell fixture, including separate tests for zero weights, a touch at zero, missing values and the original exact November tie bracket.

**Data credit.** Philippine Statistics Authority, OpenSTAT table 0012M4ACP22 (2018=100), retrieved 9 December 2026. PH Inflation Lab selected and reformatted the index levels and calculated the intervals. See the [source notes, original table, data hash and reuse terms](../data/SOURCES.md). No PSA endorsement.
