# When the region and the locality disagree

In 17 of the 95 paired months, the ranking of year-on-year all-items inflation for CAR versus Ilocos ran in the **opposite direction** to the ranking for Baguio City versus Pangasinan. An aggregate is not a substitute for the place where someone lives. This descriptive comparison cannot identify a city's contribution to regional inflation or compare living costs.

## Reproduce

Run `python region_panel.py` and `python -m unittest discover -s tests -v`. The first command validates the normalized snapshot checksum and writes [all 95 paired rates](outputs/region-local.csv). `python region_panel.py --refresh` requests the same historical window from PSA; compare the new snapshot before accepting any revision.

## What is in the panel?

The [frozen extract](data/regional-cpi.csv), retrieved **10 December 2026**, includes two separately published region-level all-items CPI series: the Cordillera Administrative Region and Region I (Ilocos Region), January 2018 to November 2026 (107 monthly rows per region). The city and province still come from the original [local snapshot](data/SOURCES.md), retrieved the preceding day. Year-on-year comparisons require the same calendar month a year earlier. An absent cell is marked unreturned; a reported missing value is marked missing. Neither enters a rate calculation. Opposite rankings are strict; exact ties do not count as reversals.

The [metadata](data/regional-vintage.json) preserve selected OpenSTAT dimension IDs, labels, source URL, and checksum. This branch deliberately follows just the two named regional aggregates that contain the original localities. It does not backcast new regions, equate Pangasinan with the whole Ilocos Region, or impose present-day province membership on older observations. It uses PSA's aggregate indexes as published in this vintage, not the average of all cities and provinces. It is **not an all-regions ranking**.

**Independent check:** calculated from regional index levels for April 2025 and April 2026, the April 2026 year-on-year change rounds to **7.6% for CAR** and **7.3% for Ilocos**. Both appear in separately published PSA regional releases: [CAR, Table 1](https://rssocar.psa.gov.ph/system/files/CAR-SSR-2026-026_April-2026_Inflation-Report-Revised.pdf#page=1) and [Ilocos, Table 1](https://rsso01.psa.gov.ph/system/files/attachment-dir/PR-2026-032%20April%202026%20Summary%20Inflation%20Report%20for%20the%20All%20Income%20Household%20in%20Ilocos%20Region.pdf#page=1). Two checks are not validation of every observation.

Source: Philippine Statistics Authority, OpenSTAT table 0012M4ACP22 (2018=100). Regional observations selected and reformatted; rates and ordering calculated here. Source terms and attribution in [data/SOURCES.md](data/SOURCES.md).
