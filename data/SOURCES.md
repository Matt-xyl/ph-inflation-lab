# Where the CPI numbers come from

**Producer:** Philippine Statistics Authority (PSA). **Snapshot retrieved:** 9 December 2026. **Coverage:** January 2018 through November 2026, inclusive. The CSV has 856 observations: 107 consecutive months for each of eight location/category series. Index base: 2018 average = 100. Each observation is an index level, not pesos, a percent change, or an annual average.

**Source:** PSA OpenSTAT, table `0012M4ACP22`, *Consumer Price Index for All Income Households by Commodity Group (2018=100)*. Use the [interactive table](https://openstat.psa.gov.ph/PXWeb/pxweb/en/DB/DB__2M__PI__CPI__2018NEW/0012M4ACP22.px/) or its [PX-Web API metadata](https://openstat.psa.gov.ph/PXWeb/api/v1/en/DB/2M/PI/CPI/2018NEW/0012M4ACP22.px). This is the all-income-household series, not the separate bottom-30% series.

## Selections and changes

| CSV field/value | Definition in the source |
| --- | --- |
| `location` | `Baguio City` = City of Baguio (not Benguet or the whole Cordillera region); `Pangasinan` = Pangasinan (a province, not Dagupan City or the whole Ilocos region). |
| `month` | Calendar year and period Jan-Dec combined as YYYY-MM. The separate period Ave is excluded. |
| `all_items` | 0: All items (headline index). |
| `food` | 01: Food and non-alcoholic beverages. Not the narrower 01.1 Food series. |
| `housing` | 04: Housing, water, electricity, gas, and other fuels. Not rent alone. |
| `transport` | 07: Transport. |
| `cpi` | The source observation, with redundant trailing decimal zeros removed. No adjustment, interpolation, or rebasing. |

Only labels, shape, ordering, and decimal formatting changed. No index values were estimated. December 2026 was outside the published window and was not treated as zero. Indexes compare a basket with its own base year; they do not establish which location has higher peso prices. The three selected groups are not the entire basket; averaging them would not reproduce the headline index.

## Reproduce the extraction

Run this in the project root with Python 3.10+ and an internet connection. The included CSV works offline; `requests` is needed only to fetch it again.

```sh
python -m pip install requests
python scripts/fetch_psa.py --output data/cpi-check.csv
```

The script reads dimension labels from the metadata endpoint above, then sends a PX-Web selection to the **same URL** via POST (`response.format = json`). The API dimensions are Geolocation, Commodity Description, Year, and Period. The code matches labels rather than relying on numeric IDs, excludes annual averages, rejects duplicate/missing/nonpositive observations, sorts by location/month/category, and fixes the time window so a later release cannot silently extend it. Omit `--output` to replace `data/cpi.csv` after validation. Historical values can be revised.

SHA-256 of the included UTF-8, LF-ending `cpi.csv`:
`e0c4c9f95748b18821c5c68d8034ed5c762204023c2038841d3fc9ce9ca5f1ea`.
A matching hash confirms the same bytes. If it changes, compare observations and check for PSA revisions before updating the analysis. A local checkout that converts LF to CRLF may also change the byte hash without changing values.

## External check: Baguio City, April 2026

Headline CPI was **124.3** in April 2025 and **133.5** in April 2026. From those published levels, `100 * (133.5 / 124.3 - 1) = 7.401448...%`, or **7.4%** to one decimal. PSA Cordillera's separately published [April 2026 Summary Inflation Report, revised PDF, Table 1, p. 1](https://rssocar.psa.gov.ph/system/files/CAR-SSR-2026-026_April-2026_Inflation-Report-Revised.pdf#page=1) reports **7.4%** for Baguio City. The whole region was 7.6%; use the city row. The release is dated 12 May 2026, reference SSR 2026-026. This validates one headline year-over-year result, not every output of the analysis.

## Reuse and credit

OpenSTAT allows reuse with [proper attribution](https://openstat.psa.gov.ph/About). The [PSA terms of use](https://psa.gov.ph/terms-of-use) link to [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retain the source and terms links and note changes when redistributing. Suggested credit: **Source: Philippine Statistics Authority, OpenSTAT table 0012M4ACP22 (2018=100), accessed 9 December 2026; selected and reformatted by PH Inflation Lab.** Calculations and charts are the project's own; no PSA endorsement is implied.
