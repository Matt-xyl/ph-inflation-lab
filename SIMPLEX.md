# Where can a hypothetical basket change the answer?

In November 2026, holding transport at one quarter of the basket, the ranking switches at about **42.97685% food**. This is a property of the supplied index levels and weights, not a population estimate.

![{Baguio or Pangasinan growth by three-category spending weights in November 2026}](outputs/simplex-atlas.svg)

The figure samples the food/transport/housing triangle at five-percentage-point increments. Circles and diamonds distinguish directions even in grayscale. No household distribution is implied, and the proportion of grid points is not a measure of affected people.

## Why the boundary can curve

Let A and B be the Baguio current and prior-year three-category level vectors, and C and D the Pangasinan vectors in the same order. For a fixed basket w, the sign of the difference in rates is the sign of **(w·A)(w·D) − (w·C)(w·B)**. Both denominators are positive. This is quadratic in w, not generally a straight line. Along a fixed transport share the feasible food interval runs from zero to 1 − transport. Evaluating the quadratic at the endpoints and midpoint determines all three coefficients exactly from the decimal input.

The algorithm splits the line at its turning point, finds endpoint and tangent roots, and bisects every sign-changing monotone piece with rational arithmetic. It treats a whole line of ties separately from a single tied point. Non-point roots are returned as rational lower/upper food-weight bounds no wider than 1e−8. At transport = 100% the slice consists of only one point. The displayed dots don't locate exact boundaries; use the root brackets for that.

## Run

`python simplex_atlas.py` writes the [sampled chart](outputs/simplex-atlas.svg) and [exact slice table](outputs/simplex-slices.csv) for transport weights 0%, 10%, 25%, 50%, 75%, and 100% in each of the 95 paired months. `--month YYYY-MM` changes the figure only. At 25% transport, increasing food from 40% to 50% changes the faster-growing locality in **10 of 95** months. Run `python -m unittest discover -s tests -v` for vertex, two-root, flat, tangent, and missing-prior checks. [Frozen PSA data and attribution](data/SOURCES.md).
